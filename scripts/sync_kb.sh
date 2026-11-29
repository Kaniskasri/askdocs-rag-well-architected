#!/usr/bin/env bash
# Start a Knowledge Base ingestion job and wait until it finishes.
#
# KB_ID and DS_ID are read from the environment. If unset, they are looked up from the
# outputs of the AskDocsStack CloudFormation stack.
set -euo pipefail

STACK_NAME="${STACK_NAME:-AskDocsStack}"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"

stack_output() {
  aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}

KB_ID="${KB_ID:-$(stack_output KnowledgeBaseId)}"
DS_ID="${DS_ID:-$(stack_output DataSourceId)}"

echo "Knowledge Base: $KB_ID"
echo "Data source:    $DS_ID"

JOB_ID=$(aws bedrock-agent start-ingestion-job \
  --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" --region "$REGION" \
  --query 'ingestionJob.ingestionJobId' --output text)
echo "Started ingestion job: $JOB_ID"

while true; do
  STATUS=$(aws bedrock-agent get-ingestion-job \
    --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" --ingestion-job-id "$JOB_ID" \
    --region "$REGION" --query 'ingestionJob.status' --output text)
  echo "Status: $STATUS"
  case "$STATUS" in
    COMPLETE)
      aws bedrock-agent get-ingestion-job \
        --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" --ingestion-job-id "$JOB_ID" \
        --region "$REGION" --query 'ingestionJob.statistics' --output json
      break
      ;;
    FAILED|STOPPED)
      aws bedrock-agent get-ingestion-job \
        --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" --ingestion-job-id "$JOB_ID" \
        --region "$REGION" --query 'ingestionJob.failureReasons' --output json
      echo "Ingestion did not complete." >&2
      exit 1
      ;;
  esac
  sleep 10
done

echo
echo "API URL:           $(stack_output ApiUrl 2>/dev/null || echo 'n/a')"
echo "Knowledge Base ID: $KB_ID"
