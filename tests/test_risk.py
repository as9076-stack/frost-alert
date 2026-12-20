"""Unit tests for the deterministic frost risk engine."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from src.risk import evaluate_frost_risk, select_tonight_hours
from src.weather import load_demo_forecast


def _make_forecast(
    temp: float,
    dew_point: float | None = None,
    wind: float | None = 5.0,
    cloud: float | None = 10.0,
    soil: float | None = None,
    humidity: float | None = 85.0,
    start_iso: str = "2025-01-12T16:00",
) -> dict:
    base = datetime.fromisoformat(start_iso)
    hours = []
    for offset in range(20):
        hour_dt = base.replace(hour=(base.hour + offset) % 24)
        day_add = (base.hour + offset) // 24
        ts = hour_dt.replace(day=base.day + day_add).isoformat(timespec="minutes")
        # Make daytime warmer and 03:00-05:00 coldest at `temp`
        t = temp if hour_dt.hour in (3, 4, 5) else temp + 6.0
        dp = (dew_point if dew_point is not None else t - 1.5)
        hours.append(
            {
                "time": ts,
                "temperature_2m": t,
                "dew_point_2m": dp,
                "relative_humidity_2m": humidity,
                "wind_speed_10m": wind,
                "cloud_cover": cloud,
                "soil_temperature_0cm": soil,
            }
        )
    return {
        "timezone": "Asia/Kolkata",
        "data_timestamp": "2025-01-12T16:00:00+05:30",
        "source": "unit-test",
        "is_demo": False,
        "hours": hours,
    }


class TestFrostRiskRules(unittest.TestCase):
    def test_demo_cold_night_is_high_risk(self) -> None:
        forecast = load_demo_forecast()
        result = evaluate_frost_risk(forecast, crop="potato")
        self.assertEqual(result["level"], "HIGH")
        self.assertEqual(result["min_temp_c"], 1.1)
        self.assertTrue(result["is_demo"])
        self.assertEqual(result["min_temp_hour"], "5:00 AM")
        self.assertIn("to be verified", result["thresholds_status"])
        self.assertTrue(result["disclaimer_hi"])
        self.assertTrue(result["reasons_hi"])
        self.assertEqual(result["metrics"]["min_soil_temp_0cm_c"], 0.0)

    def test_warm_calm_clear_night_is_low_risk(self) -> None:
        forecast = _make_forecast(temp=10.5, dew_point=9.5, wind=2.0, cloud=0.0)
        result = evaluate_frost_risk(forecast, crop="potato")
        self.assertEqual(result["level"], "LOW")
        self.assertEqual(result["min_temp_c"], 10.5)

    def test_hard_low_bound_at_8c_even_when_calm_clear_moist(self) -> None:
        forecast = _make_forecast(temp=8.0, dew_point=7.5, wind=1.0, cloud=0.0)
        result = evaluate_frost_risk(forecast, crop="potato")
        self.assertEqual(result["level"], "LOW")

    def test_subzero_hard_high_even_if_windy_and_cloudy(self) -> None:
        forecast = _make_forecast(temp=0.4, dew_point=-5.0, wind=25.0, cloud=95.0)
        result = evaluate_frost_risk(forecast, crop="potato")
        self.assertEqual(result["level"], "HIGH")

    def test_medium_risk_cool_calm_clear_night(self) -> None:
        forecast = _make_forecast(temp=4.0, dew_point=1.0, wind=5.0, cloud=15.0)
        result = evaluate_frost_risk(forecast, crop="potato")
        self.assertEqual(result["level"], "MEDIUM")
        self.assertEqual(result["min_temp_c"], 4.0)

    def test_windy_cloudy_reduces_3c_night_below_high(self) -> None:
        forecast = _make_forecast(temp=3.0, dew_point=-4.0, wind=20.0, cloud=90.0)
        result = evaluate_frost_risk(forecast, crop="potato")
        self.assertNotEqual(result["level"], "HIGH")
        self.assertEqual(result["level"], "LOW")

    def test_missing_optional_fields_handled_gracefully(self) -> None:
        forecast = _make_forecast(
            temp=1.5, dew_point=None, wind=None, cloud=None, soil=None, humidity=None
        )
        # Strip dew_point_2m explicitly so it is None
        for h in forecast["hours"]:
            h["dew_point_2m"] = None
        result = evaluate_frost_risk(forecast, crop="potato")
        self.assertEqual(result["level"], "MEDIUM")
        self.assertIsNone(result["metrics"]["min_dew_point_spread_c"])
        self.assertIsNone(result["metrics"]["avg_wind_kmh"])
        self.assertIsNone(result["metrics"]["min_soil_temp_0cm_c"])

    def test_soil_temp_note_added_when_cold(self) -> None:
        forecast = _make_forecast(temp=3.5, dew_point=2.0, wind=4.0, cloud=10.0, soil=1.2)
        result = evaluate_frost_risk(forecast, crop="potato")
        self.assertTrue(any("soil temperature" in r.lower() for r in result["reasons"]))
        self.assertTrue(any("सतह का तापमान" in r for r in result["reasons_hi"]))

    def test_no_temperature_data_raises_value_error(self) -> None:
        forecast = {
            "timezone": "Asia/Kolkata",
            "data_timestamp": "2025-01-12T16:00:00+05:30",
            "hours": [{"time": "2025-01-12T22:00", "temperature_2m": None}],
        }
        with self.assertRaises(ValueError):
            evaluate_frost_risk(forecast, crop="potato")

    def test_unsupported_crop_raises_value_error(self) -> None:
        forecast = load_demo_forecast()
        with self.assertRaises(ValueError):
            evaluate_frost_risk(forecast, crop="mango")

    def test_select_tonight_window_anchors_properly(self) -> None:
        hours = [{"time": f"2025-01-12T{h:02d}:00", "temperature_2m": 5.0} for h in range(16, 24)]
        hours += [{"time": f"2025-01-13T{h:02d}:00", "temperature_2m": 2.0} for h in range(0, 12)]
        selected = select_tonight_hours(hours, start_hour=20, end_hour=8)
        self.assertEqual(len(selected), 13)
        self.assertEqual(selected[0]["time"], "2025-01-12T20:00")
        self.assertEqual(selected[-1]["time"], "2025-01-13T08:00")


if __name__ == "__main__":
    unittest.main()
