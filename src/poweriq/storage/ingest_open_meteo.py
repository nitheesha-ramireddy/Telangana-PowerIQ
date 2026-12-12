"""Open-Meteo ingestion into Postgres (Hyderabad only, verified coords)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from poweriq.collectors.open_meteo_collector import fetch_open_meteo_archive
from poweriq.config.districts import TELANGANA_DISTRICTS_33
from poweriq.storage.models import DataSource, District, IngestionRun, WeatherObservation


UNIT_MAP = {
    "temperature_2m": "°C",
    "apparent_temperature": "°C",
    "relative_humidity_2m": "%",
    "precipitation": "mm",
    "wind_speed_10m": "km/h",
}


def ingest_open_meteo_hyderabad(
    session: Session,
    start_date: str,
    end_date: str,
    raw_dir: str | Path = "data/raw/weather/open-meteo",
) -> dict[str, Any]:
    hy = next((d for d in TELANGANA_DISTRICTS_33 if d["slug"] == "hyderabad"), None)
    if not hy or hy.get("latitude") is None:
        raise ValueError("Hyderabad coordinates not verified in config; refusing to ingest.")

    ds = session.query(DataSource).filter_by(name="open_meteo_archive").first()
    if ds is None:
        ds = DataSource(
            name="open_meteo_archive",
            source_type="open_meteo",
            base_url="https://archive-api.open-meteo.com/v1/archive",
            notes="Open-Meteo Historical Weather API (model/reanalysis-derived)",
        )
        session.add(ds)
        session.flush()

    district = session.query(District).filter_by(slug="hyderabad").first()
    if district is None:
        district = District(
            slug=hy["slug"],
            name=hy["name"],
            latitude=hy["latitude"],
            longitude=hy["longitude"],
            coordinate_source=hy.get("coordinate_source"),
            active=True,
        )
        session.add(district)
        session.flush()
    else:
        # update coords if missing
        if district.latitude is None:
            district.latitude = hy["latitude"]
            district.longitude = hy["longitude"]
            district.coordinate_source = hy.get("coordinate_source")

    run = IngestionRun(data_source_id=ds.id, status="running", parameters_json=json.dumps({"start": start_date, "end": end_date, "district": "hyderabad"}))
    session.add(run)
    session.flush()

    try:
        result = fetch_open_meteo_archive(
            latitude=float(hy["latitude"]),
            longitude=float(hy["longitude"]),
            start_date=start_date,
            end_date=end_date,
            out_dir=raw_dir,
        )
        payload = result["data"]
        resp = payload.get("response", payload) if isinstance(payload, dict) else payload
        hourly = resp.get("hourly", {})
        times = hourly.get("time", [])
        model_note = (payload.get("_provenance") or {}).get("model_note") if isinstance(payload, dict) else None

        inserted = 0
        for var_name, unit in UNIT_MAP.items():
            arr = hourly.get(var_name)
            if not arr:
                continue
            for i, t in enumerate(times):
                if i >= len(arr):
                    break
                val = arr[i]
                if val is None:
                    continue
                # parse time
                from datetime import datetime as dt

                try:
                    obs_time = dt.fromisoformat(str(t))
                except ValueError:
                    continue
                existing = (
                    session.query(WeatherObservation)
                    .filter_by(
                        district_id=district.id,
                        observation_time=obs_time,
                        variable_name=var_name,
                        provider="open-meteo",
                    )
                    .first()
                )
                if existing:
                    continue
                wo = WeatherObservation(
                    ingestion_run_id=run.id,
                    district_id=district.id,
                    observation_time=obs_time,
                    latitude=float(hy["latitude"]),
                    longitude=float(hy["longitude"]),
                    variable_name=var_name,
                    value=float(val),
                    unit=unit,
                    provider="open-meteo",
                    model_provenance=model_note,
                    raw_response_ref=result.get("cache_path"),
                )
                session.add(wo)
                inserted += 1

        run.status = "success"
        run.finished_at = datetime.now(timezone.utc)
        run.notes = json.dumps({"cache_path": result.get("cache_path"), "cached": result.get("cached"), "inserted": inserted})
        session.commit()
        return {"run_id": run.id, "status": run.status, "inserted": inserted, "cache_path": result.get("cache_path")}
    except Exception as e:
        session.rollback()
        run.status = "failed"
        run.finished_at = datetime.now(timezone.utc)
        run.notes = f"error: {e!s}"
        session.commit()
        raise
