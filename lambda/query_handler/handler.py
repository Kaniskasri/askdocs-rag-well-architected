"""AskDocs query handler.

Receives a question from API Gateway, calls Bedrock ``RetrieveAndGenerate`` against the
Knowledge Base, and returns the answer with citations.
"""
import json
import logging
import os
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

KB_ID = os.environ["KB_ID"]
MODEL_ARN = os.environ["MODEL_ARN"]
REGION = os.environ.get("REGION", "us-east-1")
MAX_Q_LEN = 1000
SNIPPET_LEN = 300
PAGE_KEY = "x-amz-bedrock-kb-document-page-number"

client = boto3.client("bedrock-agent-runtime", region_name=REGION)

CORS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "POST,OPTIONS",
}


def _resp(status: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Build an API Gateway proxy response with CORS headers."""
    return {
        "statusCode": status,
        "headers": {**CORS, "Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def _parse_citations(citations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flatten Bedrock citations into ``{source, page, snippet}`` items.

    Returns an empty list when the model used no retrieved references.
    """
    out: List[Dict[str, Any]] = []
    for citation in citations or []:
        for ref in citation.get("retrievedReferences", []):
            uri = ref.get("location", {}).get("s3Location", {}).get("uri", "")
            meta = ref.get("metadata", {}) or {}
            page = meta.get(PAGE_KEY)
            if isinstance(page, float) and page.is_integer():
                page = int(page)
            out.append(
                {
                    "source": uri.split("/")[-1] if uri else "unknown",
                    "page": page,
                    "snippet": ref.get("content", {}).get("text", "")[:SNIPPET_LEN],
                }
            )
    return out


def _parse_body(event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Return the JSON request body as a dict, or None if it is missing or invalid."""
    raw = event.get("body")
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Handle ``POST /ask``."""
    body = _parse_body(event)
    question = body.get("question") if body else None
    if not isinstance(question, str) or not question.strip():
        return _resp(400, {"error": "question is required"})
    question = question.strip()
    if len(question) > MAX_Q_LEN:
        return _resp(400, {"error": f"question must be at most {MAX_Q_LEN} characters"})

    session_id = body.get("sessionId")
    if session_id is not None and not isinstance(session_id, str):
        return _resp(400, {"error": "sessionId must be a string"})

    request: Dict[str, Any] = {
        "input": {"text": question},
        "retrieveAndGenerateConfiguration": {
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": KB_ID,
                "modelArn": MODEL_ARN,
            },
        },
    }
    if session_id:
        request["sessionId"] = session_id

    try:
        result = client.retrieve_and_generate(**request)
    except (ClientError, BotoCoreError):
        logger.exception("Bedrock retrieve_and_generate failed")
        return _resp(502, {"error": "The assistant is unavailable. Please try again."})

    return _resp(
        200,
        {
            "answer": result.get("output", {}).get("text", ""),
            "sessionId": result.get("sessionId"),
            "citations": _parse_citations(result.get("citations", [])),
        },
    )
