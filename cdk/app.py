#!/usr/bin/env python3
"""CDK entry point for AskDocs."""
import os

import aws_cdk as cdk

from askdocs_stack import AskDocsStack

app = cdk.App()

region = app.node.try_get_context("region") or "us-east-1"

AskDocsStack(
    app,
    "AskDocsStack",
    env=cdk.Environment(account=os.environ.get("CDK_DEFAULT_ACCOUNT"), region=region),
)

app.synth()
