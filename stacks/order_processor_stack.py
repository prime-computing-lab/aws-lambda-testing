"""
Order Processor Stack

Deploys:
- DynamoDB table for storing orders
- Lambda function for processing orders
"""
from aws_cdk import (
    Stack,
    RemovalPolicy,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
)
from constructs import Construct


class OrderProcessorStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # DynamoDB table for orders
        orders_table = dynamodb.Table(
            self,
            "OrdersTable",
            table_name="orders-demo-table",
            partition_key=dynamodb.Attribute(
                name="order_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,  # For demo purposes only
        )

        # Lambda function
        order_processor = _lambda.Function(
            self,
            "OrderProcessorFunction",
            function_name="OrderProcessorFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="order_processor.lambda_handler",
            code=_lambda.Code.from_asset("lambda/function"),
            environment={
                "TABLE_NAME": orders_table.table_name,
            },
        )

        # Grant Lambda permission to write to DynamoDB
        orders_table.grant_read_write_data(order_processor)
