"""Unit tests for the Open-Meteo weather client and normalization."""

from __future__ import annotations

import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from src.weather import fetch_forecast, load_demo_forecast, normalize_forecast, validate_coordinates


class TestWeatherModule(unittest.TestCase):
    def test_validate_coordinates(self) -> None:
        self.assertEqual(validate_coordinates(27.1767, 78.0081), (27.1767, 78.0081))
        with self.assertRaises(ValueError):
            validate_coordinates(95.0, 78.0)
        with self.assertRaises(ValueError):
            validate_coordinates(27.0, 190.0)

    def test_normalize_forecast_handles_missing_soil_temp(self) -> None:
        raw = {
            "latitude": 27.17,
            "longitude": 78.0,
            "timezone": "Asia/Kolkata",
            "hourly": {
                "time": ["2025-01-12T22:00", "2025-01-13T04:00"],
                "temperature_2m": [5.5, 1.8],
                "dew_point_2m": [3.0, 0.9],
                "relative_humidity_2m": [82, 92],
                "wind_speed_10m": [4.0, 2.5],
                "cloud_cover": [10, 5],
            },
        }
        norm = normalize_forecast(raw, is_demo=False)
        self.assertFalse(norm["is_demo"])
        self.assertEqual(norm["source"], "open-meteo")
        self.assertEqual(len(norm["hours"]), 2)
        self.assertIsNone(norm["hours"][0]["soil_temperature_0cm"])
        self.assertEqual(norm["hours"][1]["temperature_2m"], 1.8)

    @patch("src.weather.urllib.request.urlopen")
    def test_fetch_forecast_mocked(self, mock_urlopen: MagicMock) -> None:
        sample = {
            "latitude": 28.98,
            "longitude": 77.71,
            "timezone": "Asia/Kolkata",
            "hourly": {
                "time": ["2025-01-12T20:00", "2025-01-13T05:00"],
                "temperature_2m": [6.5, 2.2],
                "dew_point_2m": [4.0, 1.1],
                "relative_humidity_2m": [80, 91],
                "wind_speed_10m": [5.0, 3.0],
                "cloud_cover": [10, 0],
                "soil_temperature_0cm": [5.0, 1.0],
            },
        }
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(sample).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        result = fetch_forecast(28.9845, 77.7064)
        self.assertEqual(result["source"], "open-meteo")
        self.assertFalse(result["is_demo"])
        self.assertEqual(len(result["hours"]), 2)
        called_url = mock_urlopen.call_args[0][0].full_url
        self.assertIn("soil_temperature_0cm", called_url)
        self.assertIn("dew_point_2m", called_url)

    @patch("src.weather.time.sleep")
    @patch("src.weather.urllib.request.urlopen")
    def test_fetch_forecast_retries_once_and_succeeds(self, mock_urlopen: MagicMock, mock_sleep: MagicMock) -> None:
        sample = {
            "latitude": 28.98,
            "longitude": 77.71,
            "timezone": "Asia/Kolkata",
            "hourly": {
                "time": ["2025-01-12T20:00", "2025-01-13T05:00"],
                "temperature_2m": [6.5, 2.2],
                "dew_point_2m": [4.0, 1.1],
                "relative_humidity_2m": [80, 91],
                "wind_speed_10m": [5.0, 3.0],
                "cloud_cover": [10, 0],
                "soil_temperature_0cm": [5.0, 1.0],
            },
        }
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(sample).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.side_effect = [urllib.error.URLError("temporary timeout"), mock_resp]

        result = fetch_forecast(28.9845, 77.7064, max_attempts=2, retry_delay_s=0.1)
        self.assertEqual(mock_urlopen.call_count, 2)
        mock_sleep.assert_called_once()
        self.assertEqual(result["source"], "open-meteo")

    @patch("src.weather.time.sleep")
    @patch("src.weather.urllib.request.urlopen")
    def test_fetch_forecast_raises_after_2_failed_attempts(self, mock_urlopen: MagicMock, mock_sleep: MagicMock) -> None:
        mock_urlopen.side_effect = urllib.error.URLError("connection reset")
        with self.assertRaises(RuntimeError) as ctx:
            fetch_forecast(28.9845, 77.7064, max_attempts=2, retry_delay_s=0.1)
        self.assertEqual(mock_urlopen.call_count, 2)
        self.assertIn("2 attempts", str(ctx.exception))

    def test_demo_forecast_flagged_clearly(self) -> None:
        demo = load_demo_forecast()
        self.assertTrue(demo["is_demo"])
        self.assertIn("DEMO DATA", demo["demo_label"])
        self.assertGreaterEqual(len(demo["hours"]), 24)


if __name__ == "__main__":
    unittest.main()
