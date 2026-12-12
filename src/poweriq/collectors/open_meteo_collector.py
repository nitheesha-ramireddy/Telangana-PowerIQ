"""Open-Meteo Historical Weather API collector (archive endpoint).

Collects hourly data for a location/date range. Caches raw JSON responses.
Data are model/reanalysis-derived (e.g. ERA5 family per Open-Meteo); not district station measurements.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests


DEFAULT_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
DEFAULT_TIMEZONE = "Asia/Kolkata"
DEFAULT_HOURLY = "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,wind_speed_10m"


def _cache_key(params: dict[str, Any]) -> str:
    raw = json.dumps(params, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def fetch_open_meteo_archive(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    out_dir: str | Path,
    hourly: str = DEFAULT_HOURLY,
    timezone_name: str = DEFAULT_TIMEZONE,
    timeout_s: int = 60,
    max_retries: int = 3,
    base_url: str = DEFAULT_ARCHIVE_URL,
) -> dict[str, Any]:
    """Fetch archive data with simple file cache. Returns dict with meta and data (parsed JSON)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    params: dict[str, Any] = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": hourly,
        "timezone": timezone_name,
    }
    ck = _cache_key(params)
    cache_path = out_dir / f"openmeteo_{ck}_{start_date}_{end_date}.json"

    if cache_path.exists():
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return {
            "cached": True,
            "cache_path": str(cache_path),
            "request_params": params,
            "fetched_at_utc": None,
            "data": data,
        }

    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            resp = requests.get(base_url, params=params, timeout=timeout_s, headers={"User-Agent": "Telangana-PowerIQ-Research/0.1"})
            resp.raise_for_status()
            data = resp.json()
            fetched_at = datetime.now(timezone.utc).isoformat()
            payload = {
                "_provenance": {
                    "provider": "open-meteo",
                    "endpoint": base_url,
                    "request_params": params,
                    "fetched_at_utc": fetched_at,
                    "model_note": "Model/reanalysis-derived via Open-Meteo Archive API (e.g. ERA5-family depending on dataset); not direct district weather-station observations.",
                },
                "response": data,
            }
            cache_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            return {
                "cached": False,
                "cache_path": str(cache_path),
                "request_params": params,
                "fetched_at_utc": fetched_at,
                "data": payload,
            }
        except Exception as e:
            last_err = e
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            continue
    raise RuntimeError(f"Open-Meteo fetch failed after {max_retries} attempts: {last_err}")
