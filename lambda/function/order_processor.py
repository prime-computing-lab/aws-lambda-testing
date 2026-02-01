"""
Order Processor Lambda Function

Demonstrates testable Lambda patterns:
1. Lazy initialization - DynamoDB client created on first use, not at import
2. Pure functions - Business logic separated from AWS calls
3. Environment variables - Configuration externalized
"""
import os
import json
import uuid
from datetime import datetime, timezone

import boto3

# Lazy initialization: Global variable holds the table reference
# Initialized to None - actual connection happens on first request
_table = None


def get_table():
    """
    Lazy initialization pattern for DynamoDB table.

    Why lazy?
    - Module can be imported without AWS credentials (for testing)
    - Connection is reused across Lambda invocations (warm starts)
    - Tests can mock this before any real AWS calls happen
    """
    global _table
    if _table is None:
        dynamodb = boto3.resource("dynamodb")
        table_name = os.environ.get("TABLE_NAME", "orders-demo-table")
        _table = dynamodb.Table(table_name)
    return _table


def calculate_total(quantity: int, price: float) -> float:
    """
    Pure function: Calculate order total with discount logic.

    Business rule: 10% discount for orders with 10+ items.

    Why pure function?
    - No AWS dependencies - can test without mocking
    - Deterministic - same inputs always give same outputs
    - Easy to understand and maintain
    """
    total = quantity * price

    # Apply 10% discount for bulk orders
    if quantity >= 10:
        total = total * 0.9

    return total


def save_order(order_id: str, quantity: int, price: float, total: float) -> dict:
    """
    Save order to DynamoDB.

    Separated from handler to make testing easier -
    you can test the handler logic and DynamoDB operations independently.
    """
    table = get_table()

    item = {
        "order_id": order_id,
        "quantity": quantity,
        "price": str(price),  # DynamoDB stores decimals as strings
        "total": str(total),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "CREATED"
    }

    table.put_item(Item=item)
    return item


def lambda_handler(event, context):
    """
    Main Lambda handler - orchestrates the order processing.

    Expected event format:
    {
        "quantity": 5,
        "price": 100.00
    }
    """
    # Validate input
    quantity = event.get("quantity")
    price = event.get("price")

    if not quantity or quantity < 1:
        return {
            "statusCode": 400,
            "body": json.dumps({
                "error": "Invalid quantity. Must be at least 1."
            })
        }

    if not price or price <= 0:
        return {
            "statusCode": 400,
            "body": json.dumps({
                "error": "Invalid price. Must be greater than 0."
            })
        }

    # Generate order ID
    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"

    # Calculate total (pure function - easy to test!)
    total = calculate_total(quantity, price)

    # Save to DynamoDB
    order = save_order(order_id, quantity, price, total)

    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": "Order created successfully",
            "order_id": order_id,
            "quantity": quantity,
            "price": price,
            "total": total,
            "discount_applied": quantity >= 10
        })
    }
