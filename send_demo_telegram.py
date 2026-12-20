"""Optional CLI helper to send a clearly labelled DEMO DATA alert to Telegram.

Usage:
  $env:TELEGRAM_BOT_TOKEN="<your-bot-token>"
  $env:TELEGRAM_CHAT_ID="<your-chat-id>"
  python send_demo_telegram.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

from src.advice import build_advice
from src.risk import evaluate_frost_risk
from src.telegram_bot import send_telegram_alert
from src.weather import load_demo_forecast


def main() -> None:
    forecast = load_demo_forecast()
    risk = evaluate_frost_risk(forecast, crop="potato")
    advice = build_advice(risk, crop="potato", language="hi", allow_ai_rephrase=False)
    result = send_telegram_alert(
        risk_result=risk,
        advice=advice,
        location_name="Agra (Demo)",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
