"""Service for on-demand TGSLDC data refresh (safe/idempotent)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import and_

from poweriq.collectors.tgsldc_collector import download_tgsldc_xlsx
from poweriq.parsers.tgsldc_parser import parse_tgsldc_xlsx
from poweriq.storage.db import SessionLocal, get_engine
from poweriq.storage.ingest_tgsldc import ingest_tgsldc_range
from poweriq.storage.models import ElectricityObservation
from poweriq.validation.tgsldc_validation import validate_tgsldc_rows

TZ_ASIA_KOLKATA = ZoneInfo("Asia/Kolkata")


def _latest_energy_met_date(session) -> date | None:
    row = (
        session.query(ElectricityObservation.observation_date)
        .filter(
            and_(
                ElectricityObservation.metric_name == "energy_met",
                ElectricityObservation.geography_level == "state",
                ElectricityObservation.district_id.is_(None),
            )
        )
        .order_by(ElectricityObservation.observation_date.desc())
        .limit(1)
        .first()
    )
    return row[0] if row else None


def run_tgsldc_refresh(
    from_date: str | None = None,
    to_date: str | None = None,
    raw_dir: str = "data/raw/electricity/tgsldc",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Download/validate/ingest TGSLDC data. Idempotent. No fabricated values."""
    engine = get_engine()
    session = SessionLocal(bind=engine)
    try:
        latest_before = _latest_energy_met_date(session)
        today_ist = datetime.now(TZ_ASIA_KOLKATA).date()
        to_d = date.fromisoformat(to_date) if to_date else today_ist
        if from_date:
            from_d = date.fromisoformat(from_date)
        elif latest_before:
            from_d = latest_before + timedelta(days=1)
        else:
            from_d = to_d - timedelta(days=6)

        if from_d > to_d:
            return {
                "status": "up_to_date",
                "message": "No new date range to refresh (latest actual already covers requested end date).",
                "requested_from": from_d.isoformat(),
                "requested_to": to_d.isoformat(),
                "latest_energy_met_before": latest_before.isoformat() if latest_before else None,
                "latest_energy_met_after": latest_before.isoformat() if latest_before else None,
                "rows_parsed": 0,
                "accepted_inserts_attempted": 0,
                "missing_dates_in_source": [],
                "dry_run": dry_run,
            }

        meta = download_tgsldc_xlsx(from_d.isoformat(), to_d.isoformat(), raw_dir)
        parsed = parse_tgsldc_xlsx(meta["path"])
        validation = validate_tgsldc_rows(parsed.rows, requested_from=from_d.isoformat(), requested_to=to_d.isoformat())

        parsed_dates = set()
        for row in parsed.rows:
            try:
                parsed_dates.add(date.fromisoformat(str(row.get("observation_date"))))
            except Exception:
                pass
        missing = []
        cur = from_d
        while cur <= to_d:
            if cur not in parsed_dates:
                missing.append(cur.isoformat())
            cur += timedelta(days=1)

        if dry_run:
            latest_after = _latest_energy_met_date(session)
            return {
                "status": "dry_run",
                "message": "Dry run completed (no DB writes).",
                "requested_from": from_d.isoformat(),
                "requested_to": to_d.isoformat(),
                "latest_energy_met_before": latest_before.isoformat() if latest_before else None,
                "latest_energy_met_after": latest_after.isoformat() if latest_after else None,
                "rows_parsed": len(parsed.rows),
                "accepted_inserts_attempted": 0,
                "missing_dates_in_source": missing,
                "validation_issues": validation.get("issues", []),
                "dry_run": True,
            }

        res = ingest_tgsldc_range(
            session,
            from_d.isoformat(),
            to_d.isoformat(),
            raw_dir=raw_dir,
            download_meta=meta,
            parsed_rows=parsed.rows,
            validation=validation,
        )
        latest_after = _latest_energy_met_date(session)

        status = res.get("status", "unknown")
        msg = "Refresh completed."
        if not parsed.rows:
            msg = "Refresh completed but source returned no rows for requested range."
        elif missing:
            msg = f"Refresh completed; some requested dates were missing from source: {missing[:5]}"
        if latest_after == latest_before:
            if missing and set(missing) == {d.isoformat() for d in [from_d + timedelta(days=i) for i in range((to_d-from_d).days+1)]}:
                msg = "No newer source data was available for the requested range."

        return {
            "status": status,
            "message": msg,
            "requested_from": from_d.isoformat(),
            "requested_to": to_d.isoformat(),
            "latest_energy_met_before": latest_before.isoformat() if latest_before else None,
            "latest_energy_met_after": latest_after.isoformat() if latest_after else None,
            "rows_parsed": len(parsed.rows),
            "accepted_inserts_attempted": res.get("accepted_inserts_attempted", 0),
            "missing_dates_in_source": missing,
            "validation_issues": validation.get("issues", []),
            "dry_run": False,
        }
    finally:
        session.close()
