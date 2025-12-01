import json
import os
from decimal import Decimal
from typing import Any, Dict, Optional

import boto3

dynamodb = boto3.resource("dynamodb")
TABLE_NAME = os.environ.get("TABLE_NAME", "Inventory")
table = dynamodb.Table(TABLE_NAME)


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


def _get_path_id(event: Dict[str, Any]) -> Optional[str]:
    path_params = event.get("pathParameters") or {}
    return path_params.get("id")


def _get_location_id(event: Dict[str, Any]) -> Optional[int]:
    query_params = event.get("queryStringParameters") or {}
    location_str = query_params.get("location_id")
    if location_str is None:
        return None
    try:
        return int(location_str)
    except ValueError:
        return None


def lambda_handler(event, context):
    """
    DELETE /item/{id}?location_id=1
    """
    item_id = _get_path_id(event)
    if not item_id:
        return _build_response(400, {"message": "Path parameter 'id' is required."})

    location_id = _get_location_id(event)
    if location_id is None:
        return _build_response(
            400, {"message": "Query parameter 'location_id' is required."}
        )

    try:
        # First check if item exists
        get_response = table.get_item(
            Key={"item_id": item_id, "location_id": location_id}
        )
        if "Item" not in get_response:
            return _build_response(
                404,
                {
                    "message": "Item not found.",
                    "item_id": item_id,
                    "location_id": location_id,
                },
            )

        table.delete_item(Key={"item_id": item_id, "location_id": location_id})

        return _build_response(
            200,
            {
                "message": "Item deleted.",
                "item_id": item_id,
                "location_id": location_id,
            },
        )
    except Exception as exc:  # pylint: disable=broad-except
        return _build_response(
            500,
            {
                "message": "Error deleting inventory item.",
                "error": str(exc),
            },
        )
