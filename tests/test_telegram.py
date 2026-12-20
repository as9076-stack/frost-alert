"""Unit tests for optional Stage 5 Telegram alert sender."""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from src.advice import build_advice
from src.telegram_bot import send_telegram_alert


class TestTelegramBot(unittest.TestCase):
    def test_skips_low_risk(self) -> None:
        res = send_telegram_alert(
            risk_result={"level": "LOW"},
            advice={"text_hi": "कम खतरा"},
            location_name="Agra",
            bot_token="fake-token",
            chat_id="12345",
        )
        self.assertFalse(res["sent"])
        self.assertIn("LOW", res["reason"])

    def test_skips_when_token_or_chat_missing(self) -> None:
        res = send_telegram_alert(
            risk_result={"level": "HIGH"},
            advice={"text_hi": "अधिक खतरा"},
            location_name="Agra",
            bot_token="",
            chat_id="",
        )
        self.assertFalse(res["sent"])
        self.assertTrue(res.get("skipped"))
        self.assertIn("not configured", res["reason"])

    @patch("src.telegram_bot._post_json")
    @patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "none", "TELEGRAM_CHAT_ID": "12345"}, clear=False)
    def test_skips_silently_when_token_is_none_literal(self, mock_post: MagicMock) -> None:
        res = send_telegram_alert(
            risk_result={"level": "HIGH"},
            advice={"text_hi": "अधिक खतरा"},
            location_name="Agra",
        )
        self.assertFalse(res["sent"])
        self.assertTrue(res.get("skipped"))
        mock_post.assert_not_called()

    @patch("src.telegram_bot._post_json")
    def test_sends_text_and_audio_for_high_risk(self, mock_post: MagicMock) -> None:
        mock_post.return_value = {"ok": True}
        risk = {
            "level": "HIGH",
            "min_temp_c": 1.1,
            "min_temp_hour_hi": "सुबह 5 बजे",
            "is_demo": True,
            "disclaimer_hi": "यह केवल अनुमान है।",
        }
        advice = build_advice(risk, crop="potato", language="hi", allow_ai_rephrase=False)
        res = send_telegram_alert(
            risk_result=risk,
            advice=advice,
            location_name="Agra",
            audio_url="https://example.com/alert.mp3",
            bot_token="fake-token",
            chat_id="999",
        )
        self.assertTrue(res["sent"])
        self.assertTrue(res["audio_sent"])
        self.assertEqual(mock_post.call_count, 2)
        text_url, text_payload = mock_post.call_args_list[0][0]
        self.assertIn("/sendMessage", text_url)
        self.assertIn("DEMO DATA", text_payload["text"])
        self.assertIn("हल्की सिंचाई", text_payload["text"])
        audio_url, audio_payload = mock_post.call_args_list[1][0]
        self.assertIn("/sendAudio", audio_url)
        self.assertEqual(audio_payload["audio"], "https://example.com/alert.mp3")

    @patch("src.telegram_bot._post_json")
    def test_audio_failure_keeps_text_success(self, mock_post: MagicMock) -> None:
        mock_post.side_effect = [{"ok": True}, RuntimeError("audio fetch failed")]
        risk = {"level": "MEDIUM", "min_temp_c": 3.8, "min_temp_hour_hi": "सुबह 4 बजे", "disclaimer_hi": "अनुमान"}
        advice = build_advice(risk, crop="potato", language="hi", allow_ai_rephrase=False)
        res = send_telegram_alert(
            risk_result=risk,
            advice=advice,
            location_name="Meerut",
            audio_url="https://example.com/bad.mp3",
            bot_token="fake-token",
            chat_id="999",
        )
        self.assertTrue(res["sent"])
        self.assertFalse(res["audio_sent"])


if __name__ == "__main__":
    unittest.main()
