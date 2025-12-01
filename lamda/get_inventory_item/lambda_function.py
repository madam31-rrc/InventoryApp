import json
import os
from decimal import Decimal
from typing import Any, Dict, Optional

import boto3
from boto3.dynamodb.conditions import Key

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
    GET /item/{id}
    - Optional query string: ?location_id=123
    """
    item_id = _get_path_id(event)
    if not item_id:
        return _build_response(400, {"message": "Path parameter 'id' is required."})

    location_id = _get_location_id(event)

    try:
        # If a location_id is supplied, fetch exactly one record
        if location_id is not None:
            db_response = table.get_item(
                Key={"item_id": item_id, "location_id": location_id}
            )
            item = db_response.get("Item")
            if not item:
                return _build_response(
                    404,
                    {
                        "message": "Item not found.",
                        "item_id": item_id,
                        "location_id": location_id,
                    },
                )

            return _build_response(200, item)

        # Otherwise, query all locations with that item_id
        query_response = table.query(
            KeyConditionExpression=Key("item_id").eq(item_id)
        )
        items = query_response.get("Items", [])

        if not items:
            return _build_response(
                404,
                {
                    "message": "No items found for this item_id.",
                    "item_id": item_id,
                },
            )

        # If there is exactly one, return it directly; otherwise wrap in a list
        if len(items) == 1:
            return _build_response(200, items[0])

        return _build_response(200, {"items": items})
    except Exception as exc:  # pylint: disable=broad-except
        return _build_response(
            500,
            {
                "message": "Error fetching item.",
                "error": str(exc),
            },
        )
