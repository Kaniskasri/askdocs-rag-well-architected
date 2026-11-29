# AskDocs: RAG Knowledge Assistant on AWS

AskDocs lets employees ask plain-English questions about company documents and get answers with citations (document name and page). It uses an Amazon Bedrock Knowledge Base (retrieve, then generate) backed by S3 Vectors, a Lambda query handler, and API Gateway. All sample data is fictional ("Nimbus Dynamics").

This is the v1 baseline for the "Let the Agent Review You" hackathon. It has no auth, WAF, guardrails, throttling, or alarms by design. See `docs/`.

## Architecture

```
Browser/curl -> API Gateway (REST) -> Lambda (query_handler)
                                         | bedrock-agent-runtime: RetrieveAndGenerate
                                         v
                              Bedrock Knowledge Base -> answer model
                                 |               |
                           S3 docs bucket   S3 Vectors index

Frontend: built React app in a private S3 bucket behind CloudFront (Origin Access Control)
```

## Prerequisites

- AWS account; AWS CLI configured (`aws sts get-caller-identity` works). AWS CloudShell works well.
- Python 3.11+ and Node.js, plus the CDK CLI: `npm install -g aws-cdk` (in CloudShell, set an npm prefix in your home directory first).
- Bedrock models usable in your region: Titan Text Embeddings V2 and your answer model. (Anthropic models need a one-time use-case form in the Bedrock console.)
- The answer model ID or inference profile ID, for example `us.amazon.nova-pro-v1:0`.

**Never commit AWS keys or `.env` files.** `.gitignore` blocks common credential files, but do not rely on it alone.

## Deploy

Build the React UI first. CDK uploads the `frontend/dist` folder and stops with an error if it is missing.

```bash
cd frontend
npm install
npm run build
cd ../cdk
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cdk bootstrap aws://<account-id>/<region> -c answerModelId=<model-or-inference-profile-id>   # first time only
cdk deploy -c answerModelId=<model-or-inference-profile-id> [-c region=us-east-1]
```

In AWS CloudShell, also run `export JSII_RUNTIME_PACKAGE_CACHE=disabled` before any `cdk` command.

Outputs: `ApiUrl` (the full `/ask` endpoint), `KnowledgeBaseId`, `DataSourceId`, `DocsBucketName`, `FrontendUrl`.

`answerModelId` is required and is never hardcoded. Cross-region inference profile IDs (such as `us.amazon.nova-pro-v1:0`) and plain model IDs are both accepted.

## Ingest sample documents

```bash
pip install reportlab
python scripts/generate_sample_docs.py

BUCKET=$(aws cloudformation describe-stacks --stack-name AskDocsStack \
  --query "Stacks[0].Outputs[?OutputKey=='DocsBucketName'].OutputValue" --output text)
aws s3 cp sample_docs/ "s3://$BUCKET/" --recursive --exclude "*" --include "*.pdf"

./scripts/sync_kb.sh     # starts the ingestion job and waits for COMPLETE
```

`sync_kb.sh` reads `KB_ID` and `DS_ID` from the environment, or looks them up from the stack outputs. Run it again whenever you upload new PDFs.

## Test

```bash
API_URL=<ApiUrl> python scripts/smoke_test.py
```

Or use the chat page at the `FrontendUrl` output. To run the UI locally, create `frontend/.env.local` with `VITE_API_URL=<ApiUrl>`, then run `npm run dev` in `frontend/`. Demo queries are in `scripts/demo_queries.md`.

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
frontend/   React (Vite) chat UI; `npm run build` produces frontend/dist
scripts/    sample doc generator, KB sync, smoke test, demo queries
docs/       review_before.md, review_after.md
```
