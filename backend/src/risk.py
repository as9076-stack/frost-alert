"""Pure, deterministic frost risk evaluation rules.

All numeric thresholds come from backend/config/thresholds.json and are marked
as assumptions to be verified against IMD or ICAR potato advisories.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from .config_loader import get_crop_thresholds, load_thresholds

DISCLAIMER_EN = (
    "This is a weather-based risk estimate, not a guarantee or an official IMD warning."
)
DISCLAIMER_HI = (
    "यह मौसम डेटा पर आधारित एक जोखिम अनुमान है, गारंटी या आधिकारिक IMD चेतावनी नहीं है।"
)


def _parse_local_hour(ts: str) -> datetime | None:
    """Parse an Open-Meteo local timestamp like '2025-01-12T23:00'."""
    if not ts:
        return None
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(cleaned)
        return dt.replace(tzinfo=None)
    except ValueError:
        return None


def select_tonight_hours(
    hours: list[dict[str, Any]],
    start_hour: int = 20,
    end_hour: int = 8,
    reference_time: datetime | None = None,
) -> list[dict[str, Any]]:
    """Select the upcoming night window (default 20:00 to 08:00 local time).

    If `reference_time` is provided, anchors to the night starting on that date
    (or the morning still in progress if before `end_hour`). Otherwise anchors
    to the first timestamp in the forecast series.
    """
    parsed: list[tuple[datetime, dict[str, Any]]] = []
    for row in hours:
        dt = _parse_local_hour(str(row.get("time", "")))
        if dt is not None:
            parsed.append((dt, row))

    if not parsed:
        return []

    parsed.sort(key=lambda item: item[0])
    anchor = reference_time.replace(tzinfo=None) if reference_time else parsed[0][0]

    # If it is already late night/early morning (00:00..end_hour), look at tonight's remaining hours
    # unless the caller is looking at a forecast starting in the afternoon.
    if anchor.hour < end_hour:
        window_start = (anchor - timedelta(days=1)).replace(
            hour=start_hour, minute=0, second=0, microsecond=0
        )
        window_end = anchor.replace(hour=end_hour, minute=0, second=0, microsecond=0)
    else:
        window_start = anchor.replace(hour=start_hour, minute=0, second=0, microsecond=0)
        window_end = (anchor + timedelta(days=1)).replace(
            hour=end_hour, minute=0, second=0, microsecond=0
        )

    selected = [row for dt, row in parsed if window_start <= dt <= window_end]
    if selected:
        return selected

    # Fallback: take any hours whose clock hour falls inside the overnight window
    overnight = [
        row for dt, row in parsed if dt.hour >= start_hour or dt.hour <= end_hour
    ]
    return overnight[:13] if overnight else [row for _, row in parsed[:13]]


def _avg(values: list[float]) -> float | None:
    if not values:
        return None
    return sum(values) / len(values)


def _format_hour_label(ts: str) -> str:
    dt = _parse_local_hour(ts)
    if dt is None:
        return ts
    hour_12 = dt.hour % 12 or 12
    ampm = "AM" if dt.hour < 12 else "PM"
    return f"{hour_12}:00 {ampm}"


def _format_hour_hi(ts: str) -> str:
    dt = _parse_local_hour(ts)
    if dt is None:
        return ts
    hour_12 = dt.hour % 12 or 12
    if dt.hour >= 20 or dt.hour < 4:
        period = "रात"
    elif dt.hour < 12:
        period = "सुबह"
    else:
        period = "शाम"
    return f"{period} {hour_12} बजे"


def evaluate_frost_risk(
    forecast: dict[str, Any],
    crop: str = "potato",
    thresholds_override: dict[str, Any] | None = None,
    reference_time: datetime | None = None,
) -> dict[str, Any]:
    """Evaluate frost risk level (LOW, MEDIUM, HIGH) from a normalized forecast dict.

    This function is pure and side-effect free for easy unit testing.
    """
    global_cfg = load_thresholds()
    night_cfg = global_cfg.get("night_window", {})
    start_hour = int(night_cfg.get("start_hour_local", 20))
    end_hour = int(night_cfg.get("end_hour_local", 8))

    crop_cfg = thresholds_override if thresholds_override is not None else get_crop_thresholds(crop)
    temp_cfg = crop_cfg["temperature_c"]
    dew_cfg = crop_cfg["dew_point_depression_c"]
    wind_cfg = crop_cfg["wind_speed_kmh"]
    cloud_cfg = crop_cfg["cloud_cover_pct"]
    soil_cfg = crop_cfg.get("soil_temperature_0cm_c", {})
    score_cfg = crop_cfg["scoring"]

    hours = forecast.get("hours") or []
    night_hours = select_tonight_hours(
        hours,
        start_hour=start_hour,
        end_hour=end_hour,
        reference_time=reference_time,
    )

    valid_temp_rows = [r for r in night_hours if r.get("temperature_2m") is not None]
    if not valid_temp_rows:
        raise ValueError("No valid hourly temperature_2m data available for tonight's window.")

    coldest_row = min(valid_temp_rows, key=lambda r: float(r["temperature_2m"]))
    min_temp = round(float(coldest_row["temperature_2m"]), 1)
    min_temp_iso = str(coldest_row["time"])

    # Compute overnight metrics (around the coldest period and overnight average)
    # Focus wind, cloud, and dew point depression on the coldest 3 hours if available
    coldest_sorted = sorted(valid_temp_rows, key=lambda r: float(r["temperature_2m"]))[:3]

    dew_spreads = [
        float(r["temperature_2m"]) - float(r["dew_point_2m"])
        for r in coldest_sorted
        if r.get("dew_point_2m") is not None
    ]
    wind_values = [
        float(r["wind_speed_10m"])
        for r in coldest_sorted
        if r.get("wind_speed_10m") is not None
    ]
    cloud_values = [
        float(r["cloud_cover"])
        for r in coldest_sorted
        if r.get("cloud_cover") is not None
    ]
    soil_values = [
        float(r["soil_temperature_0cm"])
        for r in night_hours
        if r.get("soil_temperature_0cm") is not None
    ]
    humidity_values = [
        float(r["relative_humidity_2m"])
        for r in coldest_sorted
        if r.get("relative_humidity_2m") is not None
    ]

    min_dew_spread = round(min(dew_spreads), 1) if dew_spreads else None
    avg_wind = round(_avg(wind_values), 1) if wind_values else None
    avg_cloud = round(_avg(cloud_values), 0) if cloud_values else None
    min_soil = round(min(soil_values), 1) if soil_values else None
    avg_humidity = round(_avg(humidity_values), 0) if humidity_values else None

    score = 0
    reasons_en: list[str] = []
    reasons_hi: list[str] = []
    factors: list[dict[str, Any]] = []

    # 1. Minimum air temperature
    if min_temp <= float(temp_cfg["high_risk_max_c"]):
        pts = int(score_cfg["temp_high_points"])
        score += pts
        reasons_en.append(
            f"Very cold forecast: minimum {min_temp}°C around {_format_hour_label(min_temp_iso)}."
        )
        reasons_hi.append(
            f"बहुत ठंड का अनुमान: {_format_hour_hi(min_temp_iso)} के आसपास तापमान {min_temp}°C तक गिर सकता है।"
        )
        factors.append({"factor": "temperature", "value": min_temp, "points": pts})
    elif min_temp <= float(temp_cfg["medium_risk_max_c"]):
        pts = int(score_cfg["temp_medium_points"])
        score += pts
        reasons_en.append(
            f"Cold night forecast: minimum {min_temp}°C around {_format_hour_label(min_temp_iso)}."
        )
        reasons_hi.append(
            f"ठंडी रात का अनुमान: {_format_hour_hi(min_temp_iso)} के आसपास तापमान {min_temp}°C रह सकता है।"
        )
        factors.append({"factor": "temperature", "value": min_temp, "points": pts})
    elif min_temp <= float(temp_cfg["cool_watch_max_c"]):
        pts = int(score_cfg["temp_watch_points"])
        score += pts
        reasons_en.append(
            f"Cool night: minimum {min_temp}°C around {_format_hour_label(min_temp_iso)}."
        )
        reasons_hi.append(
            f"हल्की ठंड: {_format_hour_hi(min_temp_iso)} के आसपास न्यूनतम तापमान {min_temp}°C रह सकता है।"
        )
        factors.append({"factor": "temperature", "value": min_temp, "points": pts})
    else:
        reasons_en.append(
            f"Night stays relatively mild: minimum {min_temp}°C around {_format_hour_label(min_temp_iso)}."
        )
        reasons_hi.append(
            f"रात अपेक्षाकृत सामान्य रहेगी: न्यूनतम तापमान {min_temp}°C अनुमानित है।"
        )
        factors.append({"factor": "temperature", "value": min_temp, "points": 0})

    # 2. Dew point closeness (smaller spread = higher chance of dew freezing / frost formation)
    if min_dew_spread is not None:
        if min_dew_spread <= float(dew_cfg["close_max_c"]):
            pts = int(score_cfg["dew_close_points"])
            score += pts
            reasons_en.append(
                f"Air is very close to dew point ({min_dew_spread}°C gap), so moisture can condense and freeze."
            )
            reasons_hi.append(
                f"हवा ओस बिंदु के बहुत करीब है (अंतर {min_dew_spread}°C), जिससे नमी पाले के रूप में जम सकती है।"
            )
            factors.append({"factor": "dew_point_spread", "value": min_dew_spread, "points": pts})
        elif min_dew_spread <= float(dew_cfg["moderate_max_c"]):
            pts = int(score_cfg["dew_moderate_points"])
            score += pts
            reasons_en.append(
                f"Moderate moisture near dew point ({min_dew_spread}°C gap)."
            )
            reasons_hi.append(
                f"हवा में मध्यम नमी है (ओस बिंदु से अंतर {min_dew_spread}°C)।"
            )
            factors.append({"factor": "dew_point_spread", "value": min_dew_spread, "points": pts})

    # 3. Wind speed (calm increases radiative frost risk)
    if avg_wind is not None:
        if avg_wind <= float(wind_cfg["calm_max_kmh"]):
            pts = int(score_cfg["wind_calm_points"])
            score += pts
            reasons_en.append(f"Calm wind ({avg_wind} km/h) lets cold air settle near crops.")
            reasons_hi.append(f"हवा बहुत शांत है ({avg_wind} किमी/घंटा), जिससे ठंडी हवा फसल के पास ठहर सकती है।")
            factors.append({"factor": "wind_speed", "value": avg_wind, "points": pts})
        elif avg_wind <= float(wind_cfg["light_max_kmh"]):
            pts = int(score_cfg["wind_light_points"])
            score += pts
            reasons_en.append(f"Light wind ({avg_wind} km/h) allows some ground cooling.")
            reasons_hi.append(f"हल्की हवा ({avg_wind} किमी/घंटा) में ज़मीन थोड़ी तेज़ी से ठंडी हो सकती है।")
            factors.append({"factor": "wind_speed", "value": avg_wind, "points": pts})
        else:
            reasons_en.append(f"Breezy wind ({avg_wind} km/h) mixes air and reduces frost risk.")
            reasons_hi.append(f"तेज़ हवा ({avg_wind} किमी/घंटा) पाला जमने की संभावना कम करती है।")
            factors.append({"factor": "wind_speed", "value": avg_wind, "points": 0})

    # 4. Cloud cover (clear sky increases radiative cooling)
    if avg_cloud is not None:
        if avg_cloud <= float(cloud_cfg["clear_max_pct"]):
            pts = int(score_cfg["sky_clear_points"])
            score += pts
            reasons_en.append(f"Clear sky ({int(avg_cloud)}% cloud) lets ground heat escape fast.")
            reasons_hi.append(f"आसमान साफ है ({int(avg_cloud)}% बादल), जिससे रात में ज़मीन की गर्मी तेज़ी से निकल जाती है।")
            factors.append({"factor": "cloud_cover", "value": avg_cloud, "points": pts})
        elif avg_cloud <= float(cloud_cfg["partly_cloudy_max_pct"]):
            pts = int(score_cfg["sky_partly_cloudy_points"])
            score += pts
            reasons_en.append(f"Partly cloudy sky ({int(avg_cloud)}% cloud).")
            reasons_hi.append(f"आंशिक बादल हैं ({int(avg_cloud)}%)।")
            factors.append({"factor": "cloud_cover", "value": avg_cloud, "points": pts})
        else:
            reasons_en.append(f"Cloudy sky ({int(avg_cloud)}% cloud) traps heat and lowers frost risk.")
            reasons_hi.append(f"बादल छाए हैं ({int(avg_cloud)}%), जिससे गर्मी बनी रहती है और पाले का खतरा घटता है।")
            factors.append({"factor": "cloud_cover", "value": avg_cloud, "points": 0})

    # Optional supporting reason from surface soil temperature if Open-Meteo returned it
    if min_soil is not None and min_soil <= float(soil_cfg.get("frost_watch_max_c", 2.0)):
        reasons_en.append(f"Surface soil temperature forecast dips to {min_soil}°C.")
        reasons_hi.append(f"ज़मीन की सतह का तापमान भी {min_soil}°C तक गिरने का अनुमान है।")

    # Determine risk level with sensible hard safety bounds
    if min_temp <= float(score_cfg["hard_high_temp_max_c"]):
        level = "HIGH"
    elif min_temp >= float(score_cfg["hard_low_temp_min_c"]):
        # Even if calm, clear, and humid, >= 8°C air temp is unlikely to cause ground frost
        level = "LOW"
    elif score >= int(score_cfg["level_high_min_score"]):
        level = "HIGH"
    elif score >= int(score_cfg["level_medium_min_score"]):
        level = "MEDIUM"
    else:
        level = "LOW"

    return {
        "level": level,
        "crop": crop,
        "score": score,
        "min_temp_c": min_temp,
        "min_temp_hour": _format_hour_label(min_temp_iso),
        "min_temp_hour_hi": _format_hour_hi(min_temp_iso),
        "min_temp_time": min_temp_iso,
        "reasons": reasons_en,
        "reasons_hi": reasons_hi,
        "factors": factors,
        "metrics": {
            "min_dew_point_spread_c": min_dew_spread,
            "avg_wind_kmh": avg_wind,
            "avg_cloud_pct": int(avg_cloud) if avg_cloud is not None else None,
            "avg_humidity_pct": int(avg_humidity) if avg_humidity is not None else None,
            "min_soil_temp_0cm_c": min_soil,
            "night_hours_checked": len(night_hours),
        },
        "data_timestamp": forecast.get("data_timestamp"),
        "source": forecast.get("source", "open-meteo"),
        "is_demo": bool(forecast.get("is_demo", False)),
        "demo_label": forecast.get("demo_label"),
        "thresholds_version": global_cfg.get("version", "unknown"),
        "thresholds_status": crop_cfg.get(
            "_source_status",
            global_cfg.get("_source_status", "to be verified against IMD or ICAR advisories"),
        ),
        "disclaimer_en": DISCLAIMER_EN,
        "disclaimer_hi": DISCLAIMER_HI,
    }
