"""
Unit Tests for Order Processor Lambda

Demonstrates key testing patterns:
1. Testing pure functions - No mocking needed
2. Testing with Moto - Mock AWS services locally
3. The three critical rules for Lambda testing with mocks

Run tests: pytest tests/ -v
"""
import os
import sys
import json

import boto3
import pytest
from moto import mock_aws

# Add lambda function to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../lambda/function"))


# =============================================================================
# PATTERN 1: Testing Pure Functions (No Mocking Required)
# =============================================================================

def test_calculate_total_no_discount():
    """
    Test calculate_total without discount.

    Pure function test - no AWS, no mocking, runs in microseconds.
    This is the ideal type of test: fast, reliable, easy to understand.
    """
    # Import just the pure function
    from order_processor import calculate_total

    # 5 items at $100 each = $500 (no discount, under 10 items)
    result = calculate_total(quantity=5, price=100)

    assert result == 500


def test_calculate_total_with_discount():
    """
    Test calculate_total with bulk discount.

    Business rule: 10% discount for 10+ items.
    10 items at $100 = $1000, minus 10% = $900
    """
    from order_processor import calculate_total

    result = calculate_total(quantity=10, price=100)

    assert result == 900  # $1000 - 10% discount


def test_calculate_total_large_order():
    """
    Test discount applies to larger orders too.

    20 items at $50 = $1000, minus 10% = $900
    """
    from order_processor import calculate_total

    result = calculate_total(quantity=20, price=50)

    assert result == 900


# =============================================================================
# PATTERN 2: Testing with Moto (Mock AWS Services)
# =============================================================================

# CRITICAL: Set environment variables BEFORE importing the Lambda module
# This must happen before any test that uses the handler
os.environ["TABLE_NAME"] = "test-orders-table"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@mock_aws
def test_handler_creates_order():
    """
    Test the full handler with mocked DynamoDB.

    The Three Critical Rules:
    1. Environment variables set BEFORE importing (done above)
    2. Import module AFTER @mock_aws decorator activates
    3. Reset cached state (app._table = None)
    """
    # Rule 2: Import INSIDE the test, after @mock_aws is active
    import order_processor as app

    # Rule 3: Reset the cached DynamoDB table reference
    # Without this, the function might use a real connection from a previous test
    app._table = None

    # Create mock DynamoDB table (Moto intercepts this)
    dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
    dynamodb.create_table(
        TableName="test-orders-table",
        KeySchema=[{"AttributeName": "order_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "order_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )

    # Create test event
    event = {
        "quantity": 5,
        "price": 100.00
    }

    # Invoke the handler
    response = app.lambda_handler(event, None)

    # Verify response
    assert response["statusCode"] == 200

    body = json.loads(response["body"])
    assert body["message"] == "Order created successfully"
    assert body["quantity"] == 5
    assert body["price"] == 100.00
    assert body["total"] == 500  # No discount (under 10 items)
    assert body["discount_applied"] is False
    assert body["order_id"].startswith("ORD-")


@mock_aws
def test_handler_applies_discount():
    """
    Test that bulk discount is applied correctly through the handler.
    """
    import order_processor as app
    app._table = None

    # Create mock table
    dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
    dynamodb.create_table(
        TableName="test-orders-table",
        KeySchema=[{"AttributeName": "order_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "order_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )

    # Order with 10+ items should get discount
    event = {
        "quantity": 10,
        "price": 100.00
    }

    response = app.lambda_handler(event, None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["total"] == 900  # 10% discount applied
    assert body["discount_applied"] is True


@mock_aws
def test_handler_rejects_invalid_quantity():
    """
    Test validation: quantity must be at least 1.
    """
    import order_processor as app
    app._table = None

    # Create mock table
    dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
    dynamodb.create_table(
        TableName="test-orders-table",
        KeySchema=[{"AttributeName": "order_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "order_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )

    # Invalid quantity
    event = {
        "quantity": 0,
        "price": 100.00
    }

    response = app.lambda_handler(event, None)

    assert response["statusCode"] == 400
    body = json.loads(response["body"])
    assert "Invalid quantity" in body["error"]


@mock_aws
def test_handler_rejects_invalid_price():
    """
    Test validation: price must be greater than 0.
    """
    import order_processor as app
    app._table = None

    # Create mock table
    dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
    dynamodb.create_table(
        TableName="test-orders-table",
        KeySchema=[{"AttributeName": "order_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "order_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )

    # Invalid price
    event = {
        "quantity": 5,
        "price": -10
    }

    response = app.lambda_handler(event, None)

    assert response["statusCode"] == 400
    body = json.loads(response["body"])
    assert "Invalid price" in body["error"]


@mock_aws
def test_order_saved_to_dynamodb():
    """
    Test that the order is actually persisted to DynamoDB.

    This verifies the integration between the handler and DynamoDB,
    even though DynamoDB is mocked.
    """
    import order_processor as app
    app._table = None

    # Create mock table
    dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
    table = dynamodb.create_table(
        TableName="test-orders-table",
        KeySchema=[{"AttributeName": "order_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "order_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )

    event = {
        "quantity": 3,
        "price": 50.00
    }

    response = app.lambda_handler(event, None)
    body = json.loads(response["body"])
    order_id = body["order_id"]

    # Verify the order was saved to DynamoDB
    saved_item = table.get_item(Key={"order_id": order_id})

    assert "Item" in saved_item
    assert saved_item["Item"]["quantity"] == 3
    assert saved_item["Item"]["status"] == "CREATED"
