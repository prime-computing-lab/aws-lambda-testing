# AWS Lambda Testing Demo

This project demonstrates **unit testing AWS Lambda functions locally** using **Moto** - no AWS account needed for running tests

Part of the AWS Lambda video tutorial series. This code accompanies **Part 9: Testing**.

## Overview

Learn how to write testable Lambda functions and test them locally without deploying to AWS. We cover:

1. **The Testing Pyramid** - Why unit tests are your best friend in serverless
2. **Lazy Initialization Pattern** - Design functions that are easy to test
3. **Moto Library** - Mock AWS services locally
4. **CDK Watch** - Fast iteration for integration testing

### The Lambda Function

A simple order processor that:
- Receives order details (quantity, price)
- Calculates total with discount logic (10% off for 10+ items)
- Saves to DynamoDB
- Returns a formatted response

### Key Testing Patterns Demonstrated

| Pattern | Why It Matters |
|---------|----------------|
| **Lazy Initialization** | Allows imports without AWS credentials |
| **Pure Functions** | Test business logic without mocking |
| **Environment Variables** | Configure table names without hardcoding |
| **Moto Mocking** | Test DynamoDB operations in milliseconds |

## Prerequisites

- Python 3.12+
- AWS CLI configured (for deployment only)
- AWS CDK CLI (`npm install -g aws-cdk`)
- Node.js 18+ (for CDK)

## Project Structure

```
.
├── app.py                      # CDK app entry point
├── cdk.json                    # CDK configuration
├── requirements.txt            # CDK dependencies
├── requirements-dev.txt        # Test dependencies (pytest, moto)
├── stacks/
│   └── order_processor_stack.py   # Infrastructure definition
├── lambda/
│   └── function/
│       └── order_processor.py     # Lambda function code
└── tests/
    └── unit/
        └── test_order_processor.py  # Unit tests with Moto
```

## Setup

### 1. Create and Activate Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Install Dependencies

```bash
# Install CDK dependencies
pip install -r requirements.txt

# Install test dependencies
pip install -r requirements-dev.txt
```

## Running Tests Locally (No AWS Needed!)

This is the main learning objective - testing Lambda functions without deploying.

```bash
# Run all tests
pytest tests/ -v

# Run with output showing
pytest tests/ -v -s
```

### Expected Output

```
tests/unit/test_order_processor.py::test_calculate_total_no_discount PASSED
tests/unit/test_order_processor.py::test_calculate_total_with_discount PASSED
tests/unit/test_order_processor.py::test_handler_creates_order PASSED
tests/unit/test_order_processor.py::test_handler_rejects_invalid_quantity PASSED
```

## Understanding the Test Patterns

### Pattern 1: Testing Pure Functions (No Mocking Needed)

```python
def test_calculate_total_no_discount():
    """Pure function - no AWS, no mocking required"""
    from order_processor import calculate_total
    assert calculate_total(5, 100) == 500  # 5 items * $100 = $500
```

### Pattern 2: Testing with Moto (Mock AWS Services)

```python
@mock_aws
def test_handler_creates_order():
    # 1. Set environment variables BEFORE importing
    os.environ['TABLE_NAME'] = 'test-orders'

    # 2. Create mock DynamoDB table
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.create_table(...)

    # 3. Import AFTER mock is active
    import order_processor as app
    app._table = None  # Reset cached state

    # 4. Test!
    response = app.lambda_handler(event, None)
    assert response['statusCode'] == 200
```

### The Three Critical Rules

1. **Set environment variables BEFORE importing** the Lambda module
2. **Import the module AFTER** the `@mock_aws` decorator activates
3. **Reset cached state** (`app._table = None`) between tests

## Deploying to AWS (Optional)

If you want to test against real AWS services:

### Deploy the Stack

```bash
cdk bootstrap  # First time only
cdk deploy
```

### Test the Deployed Function

```bash
# Using AWS CLI
aws lambda invoke \
  --function-name OrderProcessorFunction \
  --payload '{"quantity": 5, "price": 100}' \
  --cli-binary-format raw-in-base64-out \
  response.json

cat response.json
```

### CDK Watch (Fast Iteration)

For rapid development cycles:

```bash
cdk watch
```

This enables hot-swapping - code changes deploy in ~5 seconds instead of ~30 seconds.

**Note:** Only use `cdk watch` in development. It bypasses CloudFormation and can cause drift.

## Cleanup

**Important:** Remember to destroy resources when done to avoid charges.

```bash
cdk destroy
```

## Key Takeaways

1. **Design for Testability** - Use lazy initialization and pure functions
2. **Unit Tests are Fast** - Run in milliseconds, no AWS costs
3. **Moto is Powerful** - Supports DynamoDB, S3, SQS, and 100+ AWS services
4. **Test Locally First** - Only deploy when you need integration testing

## Learn More

- [Moto Documentation](https://docs.getmoto.org/)
- [AWS Lambda Powertools Testing](https://docs.powertools.aws.dev/lambda/python/latest/utilities/testing/)
- [AWS CDK Workshop](https://cdkworkshop.com/)
