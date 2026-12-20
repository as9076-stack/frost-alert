"""Optional Stage 5 Telegram alert sender (text + audio for MEDIUM/HIGH risk)."""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from typing import Any

logger = logging.getLogger(__name__)


def _post_json(url: str, payload: dict[str, Any], timeout_s: float = 10.0) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_telegram_alert(
    risk_result: dict[str, Any],
    advice: dict[str, Any],
    location_name: str,
    audio_url: str | None = None,
    chat_id: str | None = None,
    bot_token: str | None = None,
) -> dict[str, Any]:
    """Send a Telegram alert ONLY when frost risk is MEDIUM or HIGH.

    Reads TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID from environment variables by default.
    Never raises on missing config; returns a structured status dict.
    """
    level = str(risk_result.get("level", "LOW")).upper()
    if level not in ("MEDIUM", "HIGH"):
        return {"sent": False, "reason": f"Skipped because risk level is {level}."}

    token = (bot_token if bot_token is not None else os.getenv("TELEGRAM_BOT_TOKEN", "")).strip()
    target_chat = (chat_id if chat_id is not None else os.getenv("TELEGRAM_CHAT_ID", "")).strip()
    if not token or token.lower() == "none" or not target_chat or target_chat.lower() == "none":
        return {
            "sent": False,
            "skipped": True,
            "reason": "TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not configured.",
        }

    icon = "🔴" if level == "HIGH" else "🟠"
    demo_banner = "\n⚠️ DEMO DATA (illustrative replay)" if risk_result.get("is_demo") else ""
    min_temp = risk_result.get("min_temp_c")
    hour_hi = risk_result.get("min_temp_hour_hi") or risk_result.get("min_temp_hour")
    message = (
        f"{icon} फ्रॉस्ट अलर्ट — {location_name} ({advice.get('title_hi', level)}){demo_banner}\n"
        f"न्यूनतम अनुमानित तापमान: {min_temp}°C ({hour_hi})\n\n"
        f"{advice.get('text_hi', '')}\n\n"
        f"ℹ️ {risk_result.get('disclaimer_hi', '')}"
    )

    api_base = f"https://api.telegram.org/bot{token}"
    try:
        text_resp = _post_json(
            f"{api_base}/sendMessage",
            {"chat_id": target_chat, "text": message},
        )
        audio_sent = False
        if audio_url:
            try:
                _post_json(
                    f"{api_base}/sendAudio",
                    {
                        "chat_id": target_chat,
                        "audio": audio_url,
                        "title": f"Frost Alert - {location_name}",
                    },
                )
                audio_sent = True
            except Exception as audio_exc:  # noqa: BLE001
                logger.warning("Telegram audio send failed (%s); text alert still sent.", audio_exc)
        return {
            "sent": bool(text_resp.get("ok")),
            "audio_sent": audio_sent,
            "chat_id": target_chat,
        }
    except urllib.error.URLError as exc:
        logger.warning("Telegram alert failed: %s", exc)
        return {"sent": False, "reason": str(exc)}
    except Exception as exc:  # noqa: BLE001
        logger.warning("Unexpected Telegram error: %s", exc)
        return {"sent": False, "reason": str(exc)}
