# AskDocs: RAG Knowledge Assistant on AWS

AskDocs lets employees ask plain-English questions about company documents and get answers with citations (document name and page). It uses an Amazon Bedrock Knowledge Base (retrieve, then generate), a Lambda query handler, and API Gateway. All sample data is fictional ("Nimbus Dynamics").

This is the v1 baseline for the "Let the Agent Review You" hackathon. It has no auth, WAF, guardrails, throttling, or alarms by design. See `docs/`.

## Prerequisites

- AWS account and AWS CLI configured (`aws sts get-caller-identity` works)
- Python 3.11+ and Node.js (for the CDK CLI)
- AWS CDK CLI: `npm install -g aws-cdk`
- Bedrock model access enabled in your region for Titan Text Embeddings V2 and your chosen answer model
- The exact answer model ID or inference profile ID (passed as `-c answerModelId=...`)

## Deploy

```bash
cd cdk
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cdk bootstrap            # first time per account/region
cdk deploy -c answerModelId=<model-or-inference-profile-id> [-c region=us-east-1]
```

Note the outputs: `ApiUrl`, `KnowledgeBaseId`, `DataSourceId`, `DocsBucketName`, `FrontendUrl`.

## Ingest sample documents

```bash
pip install reportlab
python scripts/generate_sample_docs.py
aws s3 cp sample_docs/ s3://<DocsBucketName>/ --recursive --exclude "*" --include "*.pdf"
KB_ID=<KnowledgeBaseId> DS_ID=<DataSourceId> ./scripts/sync_kb.sh
```

## Test

```bash
API_URL=<ApiUrl> python scripts/smoke_test.py
```

Or open `frontend/index.html` (set `API_URL` at the top) or use the `FrontendUrl` output. Demo queries are in `scripts/demo_queries.md`.

## Destroy

```bash
cd cdk
cdk destroy -c answerModelId=<model-or-inference-profile-id>
```

Then confirm in the console that the Knowledge Base, vector bucket, S3 buckets, and CloudFront distribution are gone.

## Layout

```
cdk/        CDK app (Python), stack AskDocsStack
lambda/     query_handler: calls Bedrock RetrieveAndGenerate
frontend/   single-file static chat UI
scripts/    sample doc generator, KB sync, smoke test, demo queries
docs/       review_before.md, review_after.md
```
