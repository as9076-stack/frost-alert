"""End-to-end handler tests using a temporary local JSON store (no AWS needed)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from src.handlers import (
    check_risk_handler,
    daily_check_handler,
    generate_audio_handler,
    get_config_handler,
    get_history_handler,
    save_subscription_handler,
    submit_feedback_handler,
)
from src.weather import load_demo_forecast


class TestHandlers(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.store_file = Path(self.tmpdir.name) / "store.json"
        self.env_patch = patch.dict(
            os.environ,
            {
                "LOCAL_MODE": "true",
                "LOCAL_DATA_FILE": str(self.store_file),
                "ENABLE_BEDROCK_REPHRASE": "false",
            },
            clear=False,
        )
        self.env_patch.start()

    def tearDown(self) -> None:
        self.env_patch.stop()
        self.tmpdir.cleanup()

    def test_get_config_returns_8_locations_and_enabled_crops(self) -> None:
        resp = get_config_handler({"httpMethod": "GET"})
        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertEqual(len(body["locations"]["locations"]), 8)
        enabled = [c["id"] for c in body["crops"]["crops"] if c["enabled"]]
        self.assertEqual(enabled, ["potato", "mustard"])

    def test_mustard_check_risk_includes_verification_note(self) -> None:
        resp = check_risk_handler(
            {
                "httpMethod": "POST",
                "body": json.dumps(
                    {
                        "user_id": "farmer-mustard",
                        "location_id": "agra",
                        "crop": "mustard",
                        "language": "hi",
                        "demo": True,
                    }
                ),
            }
        )
        self.assertEqual(resp["statusCode"], 200)
        data = json.loads(resp["body"])
        self.assertEqual(data["risk"]["crop"], "mustard")
        self.assertEqual(data["risk"]["level"], "HIGH")
        self.assertIn("to be verified against IMD/ICAR", data["risk"]["thresholds_status"])
        self.assertIn("हल्की सिंचाई", data["advice"]["text_hi"])
        self.assertIn("to be verified against IMD/ICAR", data["advice"]["verification_note_en"])

    def test_demo_check_risk_feedback_and_history_flow(self) -> None:
        resp = check_risk_handler(
            {
                "httpMethod": "POST",
                "body": json.dumps(
                    {
                        "user_id": "farmer-1",
                        "location_id": "agra",
                        "crop": "potato",
                        "language": "hi",
                        "demo": True,
                        "include_audio": True,
                    }
                ),
            }
        )
        self.assertEqual(resp["statusCode"], 200)
        data = json.loads(resp["body"])
        self.assertEqual(data["risk"]["level"], "HIGH")
        self.assertTrue(data["risk"]["is_demo"])
        self.assertIn("हल्की सिंचाई", data["advice"]["text_hi"])
        self.assertEqual(data["audio"]["fallback"], "browser_speech")
        alert_id = data["alert_id"]

        fb_resp = submit_feedback_handler(
            {
                "httpMethod": "POST",
                "body": json.dumps(
                    {
                        "user_id": "farmer-1",
                        "alert_id": alert_id,
                        "outcome": "frost",
                    }
                ),
            }
        )
        self.assertEqual(fb_resp["statusCode"], 201)

        hist_resp = get_history_handler(
            {"httpMethod": "GET", "queryStringParameters": {"user_id": "farmer-1", "limit": "5"}}
        )
        self.assertEqual(hist_resp["statusCode"], 200)
        alerts = json.loads(hist_resp["body"])["alerts"]
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["feedback"], "frost")

    def test_manual_coordinates_and_unenabled_crop_validation(self) -> None:
        bad_crop = check_risk_handler(
            {
                "httpMethod": "POST",
                "body": json.dumps(
                    {"latitude": 27.2, "longitude": 78.0, "crop": "wheat", "demo": True}
                ),
            }
        )
        self.assertEqual(bad_crop["statusCode"], 400)

        manual_ok = check_risk_handler(
            {
                "httpMethod": "POST",
                "body": json.dumps(
                    {
                        "user_id": "farmer-manual",
                        "latitude": 28.98,
                        "longitude": 77.71,
                        "crop": "potato",
                        "demo": True,
                    }
                ),
            }
        )
        self.assertEqual(manual_ok["statusCode"], 200)
        body = json.loads(manual_ok["body"])
        self.assertEqual(body["location"]["id"], "manual")
        self.assertEqual(body["location"]["latitude"], 28.98)

    def test_generate_audio_handler_validation_and_fallback(self) -> None:
        bad = generate_audio_handler({"httpMethod": "POST", "body": json.dumps({})})
        self.assertEqual(bad["statusCode"], 400)
        ok = generate_audio_handler(
            {"httpMethod": "POST", "body": json.dumps({"text": "नमस्ते किसान भाई", "language": "hi"})}
        )
        self.assertEqual(ok["statusCode"], 200)
        self.assertEqual(json.loads(ok["body"])["fallback"], "browser_speech")

    @patch("src.handlers.fetch_forecast")
    def test_subscription_and_daily_check(self, mock_fetch) -> None:
        mock_fetch.return_value = load_demo_forecast()
        sub_resp = save_subscription_handler(
            {
                "httpMethod": "POST",
                "body": json.dumps(
                    {
                        "user_id": "farmer-sub",
                        "location_id": "meerut",
                        "crop": "potato",
                        "language": "hi",
                    }
                ),
            }
        )
        self.assertEqual(sub_resp["statusCode"], 201)

        daily = daily_check_handler({"source": "eventbridge-test"})
        self.assertTrue(daily["ok"])
        self.assertEqual(daily["subscriptions_found"], 1)
        self.assertEqual(daily["checked"], 1)
        self.assertEqual(daily["alerts_created"], 1)


if __name__ == "__main__":
    unittest.main()
