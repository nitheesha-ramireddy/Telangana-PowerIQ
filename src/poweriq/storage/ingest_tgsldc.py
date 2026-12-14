"""TGSLDC end-to-end ingestion into Postgres (download -> parse -> validate -> persist)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from poweriq.collectors.tgsldc_collector import download_tgsldc_xlsx
from poweriq.parsers.tgsldc_parser import parse_tgsldc_xlsx
from poweriq.storage.models import DataSource, ElectricityObservation, IngestionRun
from poweriq.validation.tgsldc_validation import validate_tgsldc_rows


METRIC_MAP = [
    ("energy_required_mu", "energy_required", "MU"),
    ("energy_met_mu", "energy_met", "MU"),
    ("energy_diff_mu", "energy_diff", "MU"),
    ("genco_thermal_mu", "genco_thermal", "MU"),
    ("genco_hydel_mu", "genco_hydel", "MU"),
    ("genco_total_mu", "genco_total", "MU"),
    ("src_singareni_mu", "src_singareni", "MU"),
    ("src_cgs_purchased_mu", "src_cgs_purchased", "MU"),
    ("src_ipps_gas_mu", "src_ipps_gas", "MU"),
    ("src_nces_others_mu", "src_nces_others", "MU"),
    ("src_tg_share_apists_mu", "src_tg_share_apists", "MU"),
    ("grand_total_mu", "grand_total", "MU"),
    ("reversible_pump_consumption_mu", "reversible_pump_consumption", "MU"),
    ("demand_unrestricted_peak_mw", "demand_unrestricted_peak", "MW"),
    ("demand_deficit_surplus_mw", "demand_deficit_surplus", "MW"),
]


def ingest_tgsldc_range(
    session: Session,
    from_date: str,
    to_date: str,
    raw_dir: str | Path = "data/raw/electricity/tgsldc",
    *,
    download_meta: dict[str, Any] | None = None,
    parsed_rows: list[dict[str, Any]] | None = None,
    validation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    # Ensure data source
    ds = session.query(DataSource).filter_by(name="tgslcc_psp").first()
    if ds is None:
        ds = DataSource(
            name="tgslcc_psp",
            source_type="tgsldc",
            base_url="https://tgsldc.in/power-supply-position/download",
            notes="TGSLDC Power Supply Position daily XLSX export",
        )
        session.add(ds)
        session.flush()

    run = IngestionRun(data_source_id=ds.id, status="running", parameters_json=json.dumps({"from": from_date, "to": to_date}))
    session.add(run)
    session.flush()

    try:
        if download_meta is not None and parsed_rows is not None and validation is not None:
            meta = download_meta
            rows = parsed_rows
            val = validation
        else:
            meta = download_tgsldc_xlsx(from_date, to_date, raw_dir)
            parsed = parse_tgsldc_xlsx(meta["path"])
            rows = parsed.rows
            val = validate_tgsldc_rows(rows, requested_from=from_date, requested_to=to_date)

        accepted = 0
        from datetime import date as ddate

        for row in rows:
            obs_date = row["observation_date"]
            for src_key, metric_name, unit in METRIC_MAP:
                valcell = row.get(src_key)
                if valcell is None:
                    continue
                try:
                    obs_d = ddate.fromisoformat(obs_date)
                except ValueError:
                    continue
                existing = (
                    session.query(ElectricityObservation)
                    .filter_by(
                        data_source_id=ds.id,
                        observation_date=obs_d,
                        metric_name=metric_name,
                        district_id=None,
                    )
                    .first()
                )
                if existing:
                    continue
                eo = ElectricityObservation(
                    ingestion_run_id=run.id,
                    data_source_id=ds.id,
                    observation_date=obs_d,
                    geography_level="state",
                    district_id=None,
                    metric_name=metric_name,
                    value=float(valcell),
                    unit=unit,
                    raw_source_ref=meta.get("path"),
                    raw_file_checksum=meta.get("sha256_sha256"),
                )
                try:
                    with session.begin_nested():
                        session.add(eo)
                        session.flush()
                    accepted += 1
                except IntegrityError:
                    session.rollback()  # rollback savepoint
                    continue

        run.status = "success" if val.get("passed") else "partial"
        run.finished_at = datetime.now(timezone.utc)
        run.notes = json.dumps({"validation": val, "download": {k: meta.get(k) for k in ["source_url", "retrieved_at_utc", "http_status", "sha256_sha256"]}})
        session.commit()
        return {
            "run_id": run.id,
            "status": run.status,
            "download": meta,
            "parsed_rows": len(rows),
            "accepted_inserts_attempted": accepted,
            "validation": val,
        }
    except Exception as e:
        session.rollback()
        run.status = "failed"
        run.finished_at = datetime.now(timezone.utc)
        run.notes = f"error: {e!s}"
        session.commit()
        raise
