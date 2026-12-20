"""AWS Lambda handlers for Frost Alert (API Gateway HTTP API v2 + EventBridge)."""

from __future__ import annotations

import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any

from .advice import build_advice
from .audio import generate_audio_alert
from .config_loader import (
    find_location,
    is_crop_enabled,
    load_crops,
    load_locations,
    load_thresholds,
)
from .risk import evaluate_frost_risk
from .storage import (
    get_user_history,
    list_subscriptions,
    save_alert,
    save_feedback,
    save_subscription,
)
from .telegram_bot import send_telegram_alert
from .weather import fetch_forecast, load_demo_forecast, validate_coordinates

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def _cors_headers() -> dict[str, str]:
    origin = os.getenv("ALLOWED_ORIGIN", "*")
    return {
        "Content-Type": "application/json; charset=utf-8",
        "Access-Control-Allow-Origin": origin,
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type,Authorization",
    }


def _response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": _cors_headers(),
        "body": json.dumps(body, ensure_ascii=False),
    }


def _parse_body(event: dict[str, Any]) -> dict[str, Any]:
    raw = event.get("body")
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        return json.loads(raw)
    return {}


def _resolve_location(payload: dict[str, Any]) -> tuple[str, str, float, float]:
    """Resolve either a configured town/village ID or manual lat/lon coordinates."""
    location_id = str(payload.get("location_id") or "").strip()
    if location_id and location_id != "manual":
        loc = find_location(location_id)
        if loc is None:
            raise ValueError(f"Unknown location_id '{location_id}'.")
        return loc["id"], loc["name_en"], float(loc["latitude"]), float(loc["longitude"])

    if "latitude" not in payload or "longitude" not in payload:
        raise ValueError("Provide either a valid location_id or both latitude and longitude.")
    lat, lon = validate_coordinates(payload["latitude"], payload["longitude"])
    label = str(payload.get("location_name") or f"{lat}, {lon}").strip()[:80]
    return "manual", label, lat, lon


def _handle_options(event: dict[str, Any]) -> dict[str, Any] | None:
    method = (
        event.get("requestContext", {}).get("http", {}).get("method")
        or event.get("httpMethod")
        or ""
    ).upper()
    if method == "OPTIONS":
        return _response(200, {"ok": True})
    return None


def get_config_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Return configured locations, crops, and threshold metadata (no secrets)."""
    opt = _handle_options(event)
    if opt:
        return opt
    thresholds = load_thresholds()
    return _response(
        200,
        {
            "locations": load_locations(),
            "crops": load_crops(),
            "thresholds_version": thresholds.get("version"),
            "thresholds_status": thresholds.get("_source_status"),
            "night_window": thresholds.get("night_window"),
        },
    )


def check_risk_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Evaluate tonight's frost risk, generate advice, and store alert history."""
    opt = _handle_options(event)
    if opt:
        return opt

    try:
        payload = _parse_body(event)
        crop = str(payload.get("crop") or "potato").strip().lower()
        if not is_crop_enabled(crop):
            enabled_names = [c["id"] for c in load_crops().get("crops", []) if c.get("enabled")]
            raise ValueError(
                f"Crop '{crop}' is not enabled yet. Active crops: {', '.join(enabled_names)}."
            )
        language = str(payload.get("language") or "hi").strip().lower()
        if language not in ("hi", "en"):
            language = "hi"
        user_id = str(payload.get("user_id") or "demo-farmer").strip()[:80]
        use_demo = bool(payload.get("demo", False))
        include_audio = bool(payload.get("include_audio", False))

        location_id, location_name, lat, lon = _resolve_location(payload)
        loc_obj = find_location(location_id) if location_id != "manual" else None
        location_name_hi = loc_obj["name_hi"] if loc_obj else location_name

        if use_demo:
            forecast = load_demo_forecast()
        else:
            forecast = fetch_forecast(lat, lon)

        risk = evaluate_frost_risk(forecast, crop=crop)
        advice = build_advice(risk, crop=crop, language=language, allow_ai_rephrase=True)

        alert_id = f"alert-{uuid.uuid4().hex[:12]}"
        now_iso = datetime.now(timezone.utc).isoformat()

        audio_info: dict[str, Any] | None = None
        if include_audio:
            spoken = advice["spoken_hi"] if language == "hi" else advice["text_en"]
            audio_info = generate_audio_alert(spoken, language=language, alert_id=alert_id)

        alert_record = save_alert(
            {
                "alert_id": alert_id,
                "user_id": user_id,
                "timestamp": now_iso,
                "risk_level": risk["level"],
                "crop": crop,
                "location_name": location_name,
                "latitude": lat,
                "longitude": lon,
                "is_demo": risk["is_demo"],
                "forecast_summary": {
                    "min_temp_c": risk["min_temp_c"],
                    "min_temp_hour": risk["min_temp_hour"],
                    "min_temp_hour_hi": risk["min_temp_hour_hi"],
                    "score": risk["score"],
                    "source": risk["source"],
                    "location_name_hi": location_name_hi,
                },
            }
        )

        return _response(
            200,
            {
                "alert_id": alert_record["alert_id"],
                "user_id": user_id,
                "location": {
                    "id": location_id,
                    "name_en": location_name,
                    "name_hi": location_name_hi,
                    "latitude": lat,
                    "longitude": lon,
                },
                "risk": risk,
                "advice": advice,
                "audio": audio_info,
            },
        )
    except ValueError as exc:
        return _response(400, {"error": str(exc)})
    except RuntimeError as exc:
        return _response(502, {"error": str(exc)})
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unhandled error in check_risk_handler")
        return _response(500, {"error": f"Internal error: {exc}"})


def generate_audio_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Generate MP3 via Amazon Polly and return a presigned S3 URL (or speech fallback)."""
    opt = _handle_options(event)
    if opt:
        return opt

    try:
        payload = _parse_body(event)
        text = str(payload.get("text") or "").strip()
        language = str(payload.get("language") or "hi").strip().lower()
        alert_id = str(payload.get("alert_id") or "").strip() or None
        if not text:
            return _response(400, {"error": "Field 'text' is required."})
        result = generate_audio_alert(text, language=language, alert_id=alert_id)
        return _response(200, result)
    except ValueError as exc:
        return _response(400, {"error": str(exc)})
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unhandled error in generate_audio_handler")
        return _response(500, {"error": f"Internal error: {exc}"})


def submit_feedback_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Store farmer's next-morning feedback ('frost' or 'no frost') for an alert."""
    opt = _handle_options(event)
    if opt:
        return opt

    try:
        payload = _parse_body(event)
        alert_id = str(payload.get("alert_id") or "").strip()
        outcome = str(payload.get("outcome") or "").strip()
        user_id = str(payload.get("user_id") or "demo-farmer").strip()
        notes = payload.get("notes")
        if not alert_id:
            return _response(400, {"error": "Field 'alert_id' is required."})
        record = save_feedback(alert_id=alert_id, outcome=outcome, user_id=user_id, notes=notes)
        return _response(201, {"saved": True, "feedback": record})
    except ValueError as exc:
        return _response(400, {"error": str(exc)})
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unhandled error in submit_feedback_handler")
        return _response(500, {"error": f"Internal error: {exc}"})


def get_history_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Return recent alert history (with feedback status) for a user_id."""
    opt = _handle_options(event)
    if opt:
        return opt

    try:
        params = event.get("queryStringParameters") or {}
        user_id = str(params.get("user_id") or "demo-farmer").strip()
        limit = int(params.get("limit") or 10)
        items = get_user_history(user_id=user_id, limit=limit)
        return _response(200, {"user_id": user_id, "alerts": items})
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unhandled error in get_history_handler")
        return _response(500, {"error": f"Internal error: {exc}"})


def save_subscription_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Save or update a farmer's location/crop/language subscription."""
    opt = _handle_options(event)
    if opt:
        return opt

    try:
        payload = _parse_body(event)
        user_id = str(payload.get("user_id") or "").strip()
        if not user_id:
            return _response(400, {"error": "Field 'user_id' is required."})
        crop = str(payload.get("crop") or "potato").strip().lower()
        if not is_crop_enabled(crop):
            raise ValueError(f"Crop '{crop}' is not enabled yet.")
        location_id, location_name, lat, lon = _resolve_location(payload)
        saved = save_subscription(
            {
                "user_id": user_id,
                "location_id": location_id,
                "location_name": location_name,
                "latitude": lat,
                "longitude": lon,
                "crop": crop,
                "language": str(payload.get("language") or "hi").strip().lower(),
                "telegram_chat_id": payload.get("telegram_chat_id"),
            }
        )
        return _response(201, {"saved": True, "subscription": saved})
    except ValueError as exc:
        return _response(400, {"error": str(exc)})
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unhandled error in save_subscription_handler")
        return _response(500, {"error": f"Internal error: {exc}"})


def daily_check_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Scheduled EventBridge job (approx. 4 PM IST daily).

    Checks tonight's forecast for every saved subscription, stores alerts for
    MEDIUM/HIGH risk (and records run summary), generates Polly audio, and
    optionally dispatches Telegram alerts if configured.
    """
    subscriptions = list_subscriptions()
    checked = 0
    alerted = 0
    errors: list[dict[str, str]] = []
    results: list[dict[str, Any]] = []

    for sub in subscriptions:
        user_id = str(sub.get("user_id", "unknown"))
        try:
            lat = float(sub["latitude"])
            lon = float(sub["longitude"])
            crop = str(sub.get("crop", "potato"))
            language = str(sub.get("language", "hi"))
            location_name = str(sub.get("location_name") or f"{lat}, {lon}")

            forecast = fetch_forecast(lat, lon)
            risk = evaluate_frost_risk(forecast, crop=crop)
            checked += 1

            summary = {
                "user_id": user_id,
                "location_name": location_name,
                "risk_level": risk["level"],
                "min_temp_c": risk["min_temp_c"],
                "telegram_sent": False,
            }

            if risk["level"] in ("MEDIUM", "HIGH"):
                advice = build_advice(risk, crop=crop, language=language, allow_ai_rephrase=True)
                alert_id = f"daily-{uuid.uuid4().hex[:12]}"
                audio = generate_audio_alert(advice["spoken_hi"], language=language, alert_id=alert_id)
                save_alert(
                    {
                        "alert_id": alert_id,
                        "user_id": user_id,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "risk_level": risk["level"],
                        "crop": crop,
                        "location_name": location_name,
                        "latitude": lat,
                        "longitude": lon,
                        "is_demo": False,
                        "forecast_summary": {
                            "min_temp_c": risk["min_temp_c"],
                            "min_temp_hour": risk["min_temp_hour"],
                            "min_temp_hour_hi": risk["min_temp_hour_hi"],
                            "score": risk["score"],
                            "source": "daily_check",
                            "audio_available": bool(audio.get("available")),
                        },
                    }
                )
                tg = send_telegram_alert(
                    risk_result=risk,
                    advice=advice,
                    location_name=location_name,
                    audio_url=audio.get("audio_url"),
                    chat_id=sub.get("telegram_chat_id"),
                )
                summary["telegram_sent"] = bool(tg.get("sent"))
                alerted += 1

            results.append(summary)
        except Exception as exc:  # noqa: BLE001
            logger.exception("daily_check failed for user %s", user_id)
            errors.append({"user_id": user_id, "error": str(exc)})

    return {
        "ok": True,
        "subscriptions_found": len(subscriptions),
        "checked": checked,
        "alerts_created": alerted,
        "errors": errors,
        "results": results,
    }
