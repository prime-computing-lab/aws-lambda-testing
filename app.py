#!/usr/bin/env python3
"""
AWS Lambda Testing Demo - CDK App Entry Point

This CDK application deploys a simple order processor Lambda function
that demonstrates testable Lambda patterns.
"""
import aws_cdk as cdk

from stacks.order_processor_stack import OrderProcessorStack

app = cdk.App()

OrderProcessorStack(
    app,
    "OrderProcessorStack",
    description="Lambda Testing Demo - Order Processor with DynamoDB"
)

app.synth()
