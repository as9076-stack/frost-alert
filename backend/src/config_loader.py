"""Configuration loader for Frost Alert locations, crops, and thresholds."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

# Base directory is backend/ (contains src/ and config/)
BACKEND_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BACKEND_DIR / "config"


def _load_json(filename: str) -> dict[str, Any]:
    path = CONFIG_DIR / filename
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def load_thresholds() -> dict[str, Any]:
    return _load_json("thresholds.json")


@lru_cache(maxsize=1)
def load_locations() -> dict[str, Any]:
    return _load_json("locations.json")


@lru_cache(maxsize=1)
def load_crops() -> dict[str, Any]:
    return _load_json("crops.json")


@lru_cache(maxsize=1)
def load_advice() -> dict[str, Any]:
    return _load_json("advice.json")


def find_location(location_id: str) -> dict[str, Any] | None:
    data = load_locations()
    for loc in data.get("locations", []):
        if loc.get("id") == location_id:
            return loc
    return None


def get_crop_thresholds(crop_id: str) -> dict[str, Any]:
    thresholds = load_thresholds()
    crops = thresholds.get("crops", {})
    if crop_id not in crops:
        raise ValueError(f"Unsupported crop '{crop_id}'. Implemented crops: {list(crops.keys())}")
    return crops[crop_id]


def is_crop_enabled(crop_id: str) -> bool:
    for crop in load_crops().get("crops", []):
        if crop.get("id") == crop_id:
            return bool(crop.get("enabled"))
    return False
