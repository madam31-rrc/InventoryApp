import json
import os
from decimal import Decimal

import boto3

dynamodb = boto3.resource("dynamodb")
TABLE_NAME = os.environ.get("TABLE_NAME", "Inventory")
table = dynamodb.Table(TABLE_NAME)


def _decimal_default(obj):
    """Helper for json.dumps so it can handle Decimal values from DynamoDB."""
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def _build_response(status_code, body_dict):
    """Return a standard API Gateway proxy response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body_dict, default=_decimal_default),
    }


def lambda_handler(event, context):
    """
    GET /item
    Return all inventory items in the table.
    """
    try:
        scan_response = table.scan()
        items = scan_response.get("Items", [])

        return _build_response(200, {"items": items})
    except Exception as exc:  # pylint: disable=broad-except
        return _build_response(
            500,
            {
                "message": "Error fetching inventory items.",
                "error": str(exc),
            },
        )
