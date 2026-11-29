"""AskDocs stack: Bedrock Knowledge Base (S3 Vectors) + Lambda + API Gateway + static frontend."""
from __future__ import annotations

import os
from typing import List, Tuple

from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigw,
    aws_bedrock as bedrock,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_iam as iam,
    aws_lambda as _lambda,
    aws_s3 as s3,
    aws_s3_deployment as s3deploy,
    aws_s3vectors as s3vectors,
)
from constructs import Construct

# Titan Text Embeddings V2 produces 1024-dimension vectors by default.
EMBEDDING_DIMENSIONS = 1024

# Prefixes used by Bedrock cross-region inference profile IDs (e.g. "us.amazon.nova-pro-v1:0").
INFERENCE_PROFILE_PREFIXES = ("us.", "eu.", "apac.", "global.", "jp.", "au.", "ca.", "us-gov.")

ROOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def _base_model_id(model_id: str) -> str:
    """Strip a cross-region inference profile prefix (such as ``us.``) from a model ID."""
    for prefix in INFERENCE_PROFILE_PREFIXES:
        if model_id.startswith(prefix):
            return model_id[len(prefix):]
    return model_id


def resolve_answer_model(model_id: str, region: str, account: str) -> Tuple[str, List[str]]:
    """Build the model ARN for RetrieveAndGenerate and the ARNs InvokeModel must be allowed on.

    Accepts a foundation model ID, a cross-region inference profile ID, or a full ARN.
    Inference profiles route to foundation models in several regions, so for those the IAM
    resources also include the underlying foundation model in any region.
    """
    if model_id.startswith("arn:"):
        model_arn = model_id
        tail = model_id.split("/")[-1]
        is_profile = "inference-profile" in model_id
    else:
        tail = model_id
        is_profile = model_id.startswith(INFERENCE_PROFILE_PREFIXES)
        if is_profile:
            model_arn = f"arn:aws:bedrock:{region}:{account}:inference-profile/{model_id}"
        else:
            model_arn = f"arn:aws:bedrock:{region}::foundation-model/{model_id}"

    resources = [model_arn]
    if is_profile:
        resources.append(f"arn:aws:bedrock:*::foundation-model/{_base_model_id(tail)}")
    return model_arn, resources


class AskDocsStack(Stack):
    """Single stack holding every AskDocs resource."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        answer_model_id = self.node.try_get_context("answerModelId")
        if not answer_model_id:
            raise ValueError(
                "Missing CDK context 'answerModelId'. Deploy with: "
                "cdk deploy -c answerModelId=<model-or-inference-profile-id>"
            )
        embedding_model_id = (
            self.node.try_get_context("embeddingModelId") or "amazon.titan-embed-text-v2:0"
        )

        model_arn, model_resources = resolve_answer_model(answer_model_id, self.region, self.account)
        embedding_model_arn = f"arn:aws:bedrock:{self.region}::foundation-model/{embedding_model_id}"

        # 1. Docs bucket -------------------------------------------------------------------
        docs_bucket = s3.Bucket(
            self,
            "DocsBucket",
            bucket_name=f"askdocs-docs-{self.account}-{self.region}",
            versioned=False,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        # 2. Vector store (S3 Vectors) -----------------------------------------------------
        vector_bucket = s3vectors.CfnVectorBucket(
            self,
            "VectorBucket",
            vector_bucket_name=f"askdocs-vectors-{self.account}-{self.region}",
        )
        vector_index = s3vectors.CfnIndex(
            self,
            "VectorIndex",
            vector_bucket_arn=vector_bucket.attr_vector_bucket_arn,
            index_name="askdocs-index",
            data_type="float32",
            dimension=EMBEDDING_DIMENSIONS,
            distance_metric="cosine",
            # Bedrock stores chunk text and metadata as vector metadata. Mark them
            # non-filterable so they do not count against the filterable metadata size limit.
            metadata_configuration=s3vectors.CfnIndex.MetadataConfigurationProperty(
                non_filterable_metadata_keys=["AMAZON_BEDROCK_TEXT", "AMAZON_BEDROCK_METADATA"],
            ),
        )
        vector_index.add_dependency(vector_bucket)

        # 3. IAM role for the Knowledge Base -----------------------------------------------
        kb_role = iam.Role(
            self,
            "KnowledgeBaseRole",
            assumed_by=iam.ServicePrincipal(
                "bedrock.amazonaws.com",
                conditions={"StringEquals": {"aws:SourceAccount": self.account}},
            ),
        )
        kb_role.add_to_policy(
            iam.PolicyStatement(
                actions=["s3:GetObject", "s3:ListBucket"],
                resources=[docs_bucket.bucket_arn, docs_bucket.arn_for_objects("*")],
                conditions={"StringEquals": {"aws:ResourceAccount": self.account}},
            )
        )
        kb_role.add_to_policy(
            iam.PolicyStatement(actions=["bedrock:InvokeModel"], resources=[embedding_model_arn])
        )
        kb_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "s3vectors:GetIndex",
                    "s3vectors:QueryVectors",
                    "s3vectors:PutVectors",
                    "s3vectors:GetVectors",
                    "s3vectors:DeleteVectors",
                    "s3vectors:ListVectors",
                ],
                resources=[vector_index.attr_index_arn],
            )
        )

        # 4. Knowledge Base ----------------------------------------------------------------
        knowledge_base = bedrock.CfnKnowledgeBase(
            self,
            "KnowledgeBase",
            name="askdocs-kb",
            description="AskDocs company document knowledge base",
            role_arn=kb_role.role_arn,
            knowledge_base_configuration=bedrock.CfnKnowledgeBase.KnowledgeBaseConfigurationProperty(
                type="VECTOR",
                vector_knowledge_base_configuration=bedrock.CfnKnowledgeBase.VectorKnowledgeBaseConfigurationProperty(
                    embedding_model_arn=embedding_model_arn,
                    embedding_model_configuration=bedrock.CfnKnowledgeBase.EmbeddingModelConfigurationProperty(
                        bedrock_embedding_model_configuration=bedrock.CfnKnowledgeBase.BedrockEmbeddingModelConfigurationProperty(
                            dimensions=EMBEDDING_DIMENSIONS,
                            embedding_data_type="FLOAT32",
                        )
                    ),
                ),
            ),
            storage_configuration=bedrock.CfnKnowledgeBase.StorageConfigurationProperty(
                type="S3_VECTORS",
                s3_vectors_configuration=bedrock.CfnKnowledgeBase.S3VectorsConfigurationProperty(
                    index_arn=vector_index.attr_index_arn,
                ),
            ),
        )
        # Depending on the role construct also waits for its inline policy.
        knowledge_base.node.add_dependency(kb_role)
        knowledge_base.node.add_dependency(vector_index)

        # 5. Data source -------------------------------------------------------------------
        data_source = bedrock.CfnDataSource(
            self,
            "DataSource",
            name="askdocs-docs",
            knowledge_base_id=knowledge_base.attr_knowledge_base_id,
            # RETAIN avoids a failed stack delete when the vector index is removed first.
            data_deletion_policy="RETAIN",
            data_source_configuration=bedrock.CfnDataSource.DataSourceConfigurationProperty(
                type="S3",
                s3_configuration=bedrock.CfnDataSource.S3DataSourceConfigurationProperty(
                    bucket_arn=docs_bucket.bucket_arn,
                ),
            ),
            vector_ingestion_configuration=bedrock.CfnDataSource.VectorIngestionConfigurationProperty(
                chunking_configuration=bedrock.CfnDataSource.ChunkingConfigurationProperty(
                    chunking_strategy="FIXED_SIZE",
                    fixed_size_chunking_configuration=bedrock.CfnDataSource.FixedSizeChunkingConfigurationProperty(
                        max_tokens=300,
                        overlap_percentage=20,
                    ),
                )
            ),
        )

        # 6. Lambda query handler ----------------------------------------------------------
        query_fn = _lambda.Function(
            self,
            "QueryHandler",
            function_name="askdocs-query-handler",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="handler.lambda_handler",
            code=_lambda.Code.from_asset(os.path.join(ROOT_DIR, "lambda", "query_handler")),
            timeout=Duration.seconds(30),
            memory_size=512,
            environment={
                "KB_ID": knowledge_base.attr_knowledge_base_id,
                "MODEL_ARN": model_arn,
                "REGION": self.region,
            },
        )
        # RetrieveAndGenerate does not support resource-level permissions.
        query_fn.add_to_role_policy(
            iam.PolicyStatement(actions=["bedrock:RetrieveAndGenerate"], resources=["*"])
        )
        query_fn.add_to_role_policy(
            iam.PolicyStatement(
                actions=["bedrock:Retrieve"], resources=[knowledge_base.attr_knowledge_base_arn]
            )
        )
        query_fn.add_to_role_policy(
            iam.PolicyStatement(actions=["bedrock:InvokeModel"], resources=model_resources)
        )
        if ":inference-profile/" in model_arn:
            # RetrieveAndGenerate looks up the profile before invoking the model.
            query_fn.add_to_role_policy(
                iam.PolicyStatement(actions=["bedrock:GetInferenceProfile"], resources=[model_arn])
            )

        # 7. API Gateway -------------------------------------------------------------------
        api = apigw.RestApi(
            self,
            "AskDocsApi",
            rest_api_name="askdocs-api",
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=["POST", "OPTIONS"],
                allow_headers=["Content-Type"],
            ),
        )
        ask = api.root.add_resource("ask")
        ask.add_method("POST", apigw.LambdaIntegration(query_fn))
        ask_url = api.url_for_path("/ask")

        # 8. Frontend hosting (private S3 + CloudFront with OAC) ---------------------------
        frontend_bucket = s3.Bucket(
            self,
            "FrontendBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )
        distribution = cloudfront.Distribution(
            self,
            "FrontendDistribution",
            default_root_object="index.html",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(frontend_bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
            ),
        )
        frontend_dist = os.path.join(ROOT_DIR, "frontend", "dist")
        if not os.path.isfile(os.path.join(frontend_dist, "index.html")):
            raise ValueError(
                "frontend/dist not found. Build the UI first: "
                "cd frontend && npm install && npm run build"
            )
        s3deploy.BucketDeployment(
            self,
            "FrontendDeployment",
            sources=[
                s3deploy.Source.asset(frontend_dist),
                # Overwrites the placeholder config.js so the hosted page finds the API.
                s3deploy.Source.data("config.js", f'window.ASKDOCS_API_URL = "{ask_url}";\n'),
            ],
            destination_bucket=frontend_bucket,
            distribution=distribution,
            distribution_paths=["/*"],
        )

        # 9. Outputs -----------------------------------------------------------------------
        CfnOutput(self, "ApiUrl", value=ask_url, description="POST endpoint for questions")
        CfnOutput(self, "KnowledgeBaseId", value=knowledge_base.attr_knowledge_base_id)
        CfnOutput(self, "DataSourceId", value=data_source.attr_data_source_id)
        CfnOutput(self, "DocsBucketName", value=docs_bucket.bucket_name)
        CfnOutput(
            self,
            "FrontendUrl",
            value=f"https://{distribution.distribution_domain_name}",
        )
