"""Weather client for Open-Meteo forecast API plus clearly labelled demo data loader."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
DEMO_DATA_PATH = Path(__file__).resolve().parent / "data" / "demo_frost_night.json"

HOURLY_VARIABLES = [
    "temperature_2m",
    "dew_point_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "cloud_cover",
    "soil_temperature_0cm",
]


def validate_coordinates(latitude: float, longitude: float) -> tuple[float, float]:
    lat = float(latitude)
    lon = float(longitude)
    if not (-90.0 <= lat <= 90.0):
        raise ValueError("Latitude must be between -90 and 90.")
    if not (-180.0 <= lon <= 180.0):
        raise ValueError("Longitude must be between -180 and 180.")
    return round(lat, 5), round(lon, 5)


def fetch_forecast(
    latitude: float,
    longitude: float,
    timezone_name: str = "Asia/Kolkata",
    forecast_days: int = 2,
    timeout_s: float = 10.0,
    max_attempts: int = 2,
    retry_delay_s: float = 0.6,
) -> dict[str, Any]:
    """Fetch next ~36–48h hourly weather forecast from Open-Meteo (no API key required).

    Retries transient network/HTTP 5xx/429 failures up to `max_attempts` (default 2 attempts).
    """
    lat, lon = validate_coordinates(latitude, longitude)
    params = {
        "latitude": str(lat),
        "longitude": str(lon),
        "hourly": ",".join(HOURLY_VARIABLES),
        "forecast_days": str(max(1, min(3, int(forecast_days)))),
        "timezone": timezone_name,
        "wind_speed_unit": "kmh",
    }

    def _request(hourly_vars: list[str]) -> dict[str, Any]:
        req_params = {**params, "hourly": ",".join(hourly_vars)}
        url = f"{OPEN_METEO_URL}?{urllib.parse.urlencode(req_params)}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "FrostAlertHackathon/1.0 (Open-Meteo client)"},
        )
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8"))

    attempts = max(1, int(max_attempts))
    last_error: Exception | None = None
    payload: dict[str, Any] | None = None

    for attempt in range(1, attempts + 1):
        try:
            payload = _request(HOURLY_VARIABLES)
            break
        except urllib.error.HTTPError as exc:
            # Some grids or future API changes may omit soil_temperature_0cm; retry without it
            if exc.code == 400:
                fallback_vars = [v for v in HOURLY_VARIABLES if v != "soil_temperature_0cm"]
                try:
                    payload = _request(fallback_vars)
                    break
                except (urllib.error.URLError, TimeoutError, OSError) as fb_exc:
                    last_error = fb_exc
            elif exc.code in (429, 500, 502, 503, 504):
                last_error = exc
            else:
                raise RuntimeError(f"Open-Meteo API returned HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc

        if attempt < attempts and retry_delay_s > 0:
            time.sleep(retry_delay_s)

    if payload is None:
        if isinstance(last_error, urllib.error.HTTPError):
            raise RuntimeError(
                f"Open-Meteo API returned HTTP {last_error.code} after {attempts} attempts."
            ) from last_error
        reason = getattr(last_error, "reason", str(last_error)) if last_error else "unknown error"
        raise RuntimeError(
            f"Could not reach Open-Meteo API after {attempts} attempts: {reason}"
        ) from last_error

    return normalize_forecast(payload, is_demo=False)


def load_demo_forecast() -> dict[str, Any]:
    """Load the saved frosty-night demo dataset, clearly flagged as DEMO DATA."""
    with DEMO_DATA_PATH.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    return normalize_forecast(payload, is_demo=True)


def normalize_forecast(raw: dict[str, Any], is_demo: bool = False) -> dict[str, Any]:
    """Convert Open-Meteo columnar hourly JSON into a clean list of hourly records."""
    hourly = raw.get("hourly") or {}
    times = hourly.get("time") or []
    if not times:
        raise ValueError("Forecast payload contains no hourly timestamps.")

    def _get_val(key: str, idx: int) -> float | None:
        arr = hourly.get(key)
        if not isinstance(arr, list) or idx >= len(arr):
            return None
        val = arr[idx]
        if val is None:
            return None
        try:
            return float(val)
        except (TypeError, ValueError):
            return None

    records: list[dict[str, Any]] = []
    for i, ts in enumerate(times):
        records.append(
            {
                "time": ts,
                "temperature_2m": _get_val("temperature_2m", i),
                "dew_point_2m": _get_val("dew_point_2m", i),
                "relative_humidity_2m": _get_val("relative_humidity_2m", i),
                "wind_speed_10m": _get_val("wind_speed_10m", i),
                "cloud_cover": _get_val("cloud_cover", i),
                "soil_temperature_0cm": _get_val("soil_temperature_0cm", i),
            }
        )

    fetched_at = raw.get("generated_at") or datetime.now(timezone.utc).isoformat()
    return {
        "latitude": raw.get("latitude"),
        "longitude": raw.get("longitude"),
        "timezone": raw.get("timezone", "Asia/Kolkata"),
        "data_timestamp": fetched_at,
        "is_demo": is_demo or bool(raw.get("is_demo", False)),
        "demo_label": raw.get("demo_label") if (is_demo or raw.get("is_demo")) else None,
        "source": "demo_frost_night" if (is_demo or raw.get("is_demo")) else "open-meteo",
        "hours": records,
    }
