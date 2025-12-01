import json
import os
from decimal import Decimal
from typing import Any, Dict, Optional

import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
TABLE_NAME = os.environ.get("TABLE_NAME", "Inventory")
table = dynamodb.Table(TABLE_NAME)

GSI_NAME = os.environ.get("LOCATION_GSI_NAME", "LocationIndex")


def _decimal_default(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def _build_response(status_code: int, body_dict: Dict[str, Any]):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body_dict, default=_decimal_default),
    }


def _get_location_id(event: Dict[str, Any]) -> Optional[int]:
    path_params = event.get("pathParameters") or {}
    loc = path_params.get("id")
    if loc is None:
        return None
    try:
        return int(loc)
    except ValueError:
        return None


def lambda_handler(event, context):
    """
    GET /location/{id}
    Return all items in a particular location (using GSI).
    """
    location_id = _get_location_id(event)
    if location_id is None:
        return _build_response(
            400, {"message": "Path parameter 'id' must be a valid integer."}
        )

    try:
        query_response = table.query(
            IndexName=GSI_NAME,
            KeyConditionExpression=Key("location_id").eq(location_id),
        )
        items = query_response.get("Items", [])

        return _build_response(200, {"items": items})
    except Exception as exc:  # pylint: disable=broad-except
        return _build_response(
            500,
            {
                "message": "Error fetching items for this location.",
                "error": str(exc),
            },
        )
