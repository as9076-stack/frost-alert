"""Storage layer using Amazon DynamoDB with a local JSON file fallback for local dev/demo."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

_LOCAL_LOCK = threading.Lock()


def _to_dynamodb_value(obj: Any) -> Any:
    """Recursively convert floats to Decimal for boto3 DynamoDB compatibility."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamodb_value(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        return [_to_dynamodb_value(v) for v in obj]
    return obj


def _from_dynamodb_value(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    if isinstance(obj, dict):
        return {k: _from_dynamodb_value(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_dynamodb_value(v) for v in obj]
    return obj


def _is_local_mode() -> bool:
    return os.getenv("LOCAL_MODE", "").lower() in ("1", "true", "yes") or not (
        os.getenv("ALERTS_TABLE_NAME") and os.getenv("FEEDBACK_TABLE_NAME")
    )


def _local_store_path() -> Path:
    custom = os.getenv("LOCAL_DATA_FILE")
    if custom:
        return Path(custom)
    return Path(__file__).resolve().parent.parent / ".local_store.json"


def _load_local_store() -> dict[str, Any]:
    path = _local_store_path()
    if not path.exists():
        return {"subscriptions": {}, "alerts": [], "feedback": []}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _save_local_store(data: dict[str, Any]) -> None:
    path = _local_store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def _dynamodb_resource() -> Any:
    import boto3  # type: ignore[import-not-found]

    region = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))
    return boto3.resource("dynamodb", region_name=region)


def save_subscription(subscription: dict[str, Any]) -> dict[str, Any]:
    record = {
        "user_id": str(subscription["user_id"]),
        "location_id": subscription.get("location_id"),
        "location_name": subscription.get("location_name"),
        "latitude": float(subscription["latitude"]),
        "longitude": float(subscription["longitude"]),
        "crop": str(subscription.get("crop", "potato")),
        "language": str(subscription.get("language", "hi")),
        "telegram_chat_id": subscription.get("telegram_chat_id"),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    if _is_local_mode():
        with _LOCAL_LOCK:
            data = _load_local_store()
            data["subscriptions"][record["user_id"]] = record
            _save_local_store(data)
        return record

    table = _dynamodb_resource().Table(os.environ["SUBSCRIPTIONS_TABLE_NAME"])
    table.put_item(Item=_to_dynamodb_value(record))
    return record


def list_subscriptions() -> list[dict[str, Any]]:
    if _is_local_mode():
        with _LOCAL_LOCK:
            return list(_load_local_store().get("subscriptions", {}).values())

    table = _dynamodb_resource().Table(os.environ["SUBSCRIPTIONS_TABLE_NAME"])
    resp = table.scan()
    items = resp.get("Items", [])
    return [_from_dynamodb_value(item) for item in items]


def save_alert(alert: dict[str, Any]) -> dict[str, Any]:
    record = {
        "alert_id": str(alert["alert_id"]),
        "user_id": str(alert["user_id"]),
        "timestamp": alert.get("timestamp") or datetime.now(timezone.utc).isoformat(),
        "risk_level": str(alert["risk_level"]),
        "crop": str(alert.get("crop", "potato")),
        "location_name": str(alert.get("location_name", "")),
        "latitude": float(alert["latitude"]) if alert.get("latitude") is not None else None,
        "longitude": float(alert["longitude"]) if alert.get("longitude") is not None else None,
        "is_demo": bool(alert.get("is_demo", False)),
        "forecast_summary": alert.get("forecast_summary", {}),
    }

    if _is_local_mode():
        with _LOCAL_LOCK:
            data = _load_local_store()
            data["alerts"].append(record)
            # Keep local file compact
            data["alerts"] = data["alerts"][-200:]
            _save_local_store(data)
        return record

    table = _dynamodb_resource().Table(os.environ["ALERTS_TABLE_NAME"])
    table.put_item(Item=_to_dynamodb_value(record))
    return record


def save_feedback(alert_id: str, outcome: str, user_id: str | None = None, notes: str | None = None) -> dict[str, Any]:
    normalized = outcome.strip().lower()
    if normalized not in ("frost", "no frost"):
        raise ValueError("outcome must be 'frost' or 'no frost'.")

    record = {
        "alert_id": str(alert_id),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "outcome": normalized,
        "user_id": str(user_id) if user_id else "anonymous",
        "notes": (notes or "").strip()[:300] or None,
    }

    if _is_local_mode():
        with _LOCAL_LOCK:
            data = _load_local_store()
            data["feedback"].append(record)
            _save_local_store(data)
        return record

    table = _dynamodb_resource().Table(os.environ["FEEDBACK_TABLE_NAME"])
    table.put_item(Item=_to_dynamodb_value(record))
    return record


def get_user_history(user_id: str, limit: int = 10) -> list[dict[str, Any]]:
    limit = max(1, min(50, int(limit)))
    if _is_local_mode():
        with _LOCAL_LOCK:
            data = _load_local_store()
            alerts = [a for a in data.get("alerts", []) if a.get("user_id") == user_id]
            alerts.sort(key=lambda a: a.get("timestamp", ""), reverse=True)
            alerts = alerts[:limit]
            fb_by_alert: dict[str, dict[str, Any]] = {}
            for fb in data.get("feedback", []):
                fb_by_alert[fb["alert_id"]] = fb
            for alert in alerts:
                fb = fb_by_alert.get(alert["alert_id"])
                alert["feedback"] = fb["outcome"] if fb else None
                alert["feedback_timestamp"] = fb["timestamp"] if fb else None
            return alerts

    from boto3.dynamodb.conditions import Key  # type: ignore[import-not-found]

    ddb = _dynamodb_resource()
    alerts_table = ddb.Table(os.environ["ALERTS_TABLE_NAME"])
    resp = alerts_table.query(
        IndexName="user_id-timestamp-index",
        KeyConditionExpression=Key("user_id").eq(user_id),
        ScanIndexForward=False,
        Limit=limit,
    )
    alerts = [_from_dynamodb_value(item) for item in resp.get("Items", [])]

    fb_table = ddb.Table(os.environ["FEEDBACK_TABLE_NAME"])
    for alert in alerts:
        fb_resp = fb_table.query(
            KeyConditionExpression=Key("alert_id").eq(alert["alert_id"]),
            ScanIndexForward=False,
            Limit=1,
        )
        fb_items = fb_resp.get("Items", [])
        if fb_items:
            alert["feedback"] = fb_items[0].get("outcome")
            alert["feedback_timestamp"] = fb_items[0].get("timestamp")
        else:
            alert["feedback"] = None
            alert["feedback_timestamp"] = None
    return alerts
