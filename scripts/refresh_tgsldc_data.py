#!/usr/bin/env python3
"""Refresh TGSLDC Power Supply Position (state-level daily) data into PostgreSQL.

Phase 11.2: safe, idempotent refresh workflow for demo readiness.

Examples:
  PYTHONPATH=src python scripts/refresh_tgsldc_data.py --from 2026-12-15 --to 2026-12-20
  PYTHONPATH=src python scripts/refresh_tgsldc_data.py --to 2026-12-20
  PYTHONPATH=src python scripts/refresh_tgsldc_data.py --from 2026-12-18 --to 2026-12-20 --dry-run
"""

from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

TZ_ASIA_KOLKATA = ZoneInfo("Asia/Kolkata")

# Must match storage.ingest_tgsldc.METRIC_MAP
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


def _default_to_date() -> str:
    return datetime.now(TZ_ASIA_KOLKATA).date().isoformat()


def _fetch_latest_energy_met_info(session) -> dict[str, Any]:
    from sqlalchemy import and_

    from poweriq.storage.models import ElectricityObservation

    q = (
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
    )
    row = q.first()
    latest = row[0] if row else None
    # count
    total_q = (
        session.query(ElectricityObservation)
        .filter(
            and_(
                ElectricityObservation.metric_name == "energy_met",
                ElectricityObservation.geography_level == "state",
                ElectricityObservation.district_id.is_(None),
            )
        )
    )
    total = total_q.count()
    return {"latest_energy_met_date": latest.isoformat() if latest else None, "total_energy_met_rows": total}


def main() -> int:
    ap = argparse.ArgumentParser(description="Refresh TGSLDC data (fetch + validate + idempotent ingest).")
    ap.add_argument("--from", dest="from_date", default=None, help="YYYY-MM-DD (default: latest energy_met date + 1 day if DB available, else 7 days before --to)")
    ap.add_argument("--to", dest="to_date", default=None, help="YYYY-MM-DD (default: today in Asia/Kolkata)")
    ap.add_argument("--raw-dir", default="data/raw/electricity/tgsldc")
    ap.add_argument("--reports-dir", default="data/reports")
    ap.add_argument("--dry-run", action="store_true", help="Download/parse/validate and report what would change; do not write to DB.")
    args = ap.parse_args()

    to_date = args.to_date or _default_to_date()

    from poweriq.collectors.tgsldc_collector import download_tgsldc_xlsx
    from poweriq.parsers.tgsldc_parser import parse_tgsldc_xlsx
    from poweriq.validation.tgsldc_validation import validate_tgsldc_rows
    from poweriq.storage.db import SessionLocal, get_engine
    from poweriq.storage.models import DataSource, ElectricityObservation, IngestionRun

    session = SessionLocal(bind=get_engine())
    try:
        latest_info = _fetch_latest_energy_met_info(session)
        if args.from_date:
            from_date = args.from_date
        else:
            if latest_info["latest_energy_met_date"]:
                # default: day after latest
                ld = date.fromisoformat(latest_info["latest_energy_met_date"])
                from_date = (ld + timedelta(days=1)).isoformat()
            else:
                # fallback: last 7 days ending at to_date
                td = date.fromisoformat(to_date)
                from_date = (td - timedelta(days=6)).isoformat()

        print(f"[refresh] requested range: {from_date} .. {to_date} (Asia/Kolkata today={_default_to_date()})")
        print(f"[refresh] latest energy_met in DB before run: {latest_info['latest_energy_met_date']} (total rows={latest_info['total_energy_met_rows']})")
        if args.dry_run:
            print("[refresh] DRY RUN: no database writes will be performed.")

        # Download
        meta = download_tgsldc_xlsx(from_date, to_date, args.raw_dir)
        print(f"[refresh] downloaded: {Path(meta['path']).name} ({meta.get('bytes', 0)} bytes, http {meta.get('http_status')})")

        parsed = parse_tgsldc_xlsx(meta["path"])
        validation = validate_tgsldc_rows(parsed.rows, requested_from=from_date, requested_to=to_date)

        print(f"[refresh] parsed rows: {len(parsed.rows)}, distinct dates: {validation.get('distinct_dates')}")
        if validation.get("issues"):
            print(f"[refresh] validation issues ({len(validation['issues'])}): {validation['issues'][:10]}")
        if validation.get("warnings"):
            print(f"[refresh] validation warnings ({len(validation['warnings'])}): {validation['warnings'][:5]}")

        # Compute insert/skip counts
        ds = session.query(DataSource).filter_by(name="tgslcc_psp").first()
        if ds is None and not args.dry_run:
            # will be created by ingest path; but for dry-run we can note
            pass

        newly_inserted = 0
        skipped_existing = 0
        would_flag = len(validation.get("issues", [])) + len(validation.get("warnings", []))

        for row in parsed.rows:
            obs_date_str = row.get("observation_date")
            if not obs_date_str:
                continue
            try:
                obs_d = date.fromisoformat(str(obs_date_str))
            except ValueError:
                continue
            for src_key, metric_name, unit in METRIC_MAP:
                val = row.get(src_key)
                if val is None:
                    continue
                if ds is None:
                    # cannot check existing without ds id in practice; treat as would-insert in dry-run context if ds missing
                    newly_inserted += 1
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
                    skipped_existing += 1
                else:
                    newly_inserted += 1

        print(f"[refresh] planned new metric-observations (non-null cells): {newly_inserted}")
        print(f"[refresh] planned skipped (already exist): {skipped_existing}")

        if args.dry_run:
            # still report latest after hypothetical? no changes
            latest_after = _fetch_latest_energy_met_info(session)
            print(f"[refresh] latest energy_met in DB (unchanged, dry-run): {latest_after['latest_energy_met_date']}")
            # missing dates in requested range (based on parsed dates present)
            parsed_dates = set()
            for row in parsed.rows:
                try:
                    parsed_dates.add(date.fromisoformat(str(row.get('observation_date'))))
                except Exception:
                    pass
            try:
                rf = date.fromisoformat(from_date)
                rt = date.fromisoformat(to_date)
                missing = []
                cur = rf
                while cur <= rt:
                    if cur not in parsed_dates:
                        missing.append(cur.isoformat())
                    cur += timedelta(days=1)
                if missing:
                    print(f"[refresh] missing dates in requested range (from downloaded file): {missing[:60]}{'...' if len(missing)>60 else ''}")
            except Exception:
                pass
            # write report
            reports_dir = Path(args.reports_dir)
            reports_dir.mkdir(parents=True, exist_ok=True)
            rep = {
                "mode": "dry_run",
                "requested_from": from_date,
                "requested_to": to_date,
                "download": {k: meta.get(k) for k in ["source_url", "retrieved_at_utc", "http_status", "sha256_sha256", "path", "bytes"]},
                "parsed_rows": len(parsed.rows),
                "validation": validation,
                "planned_new_metric_observations": newly_inserted,
                "planned_skipped_existing": skipped_existing,
                "latest_energy_met_before": latest_info,
            }
            rp = reports_dir / f"refresh_tgsldc_dryrun_{from_date}_{to_date}.json"
            rp.write_text(json.dumps(rep, indent=2, default=str), encoding="utf-8")
            print(f"[refresh] wrote dry-run report: {rp}")
            print("[refresh] DB updated: no (dry-run)")
            return 0

        # Real ingest: use existing ingest_tgsldc_range logic by calling it? Or do inline.
        # We'll call ingest_tgsldc_range for consistency, then summarize.
        from poweriq.storage.ingest_tgsldc import ingest_tgsldc_range

        res = ingest_tgsldc_range(session, from_date, to_date, raw_dir=args.raw_dir)
        latest_after = _fetch_latest_energy_met_info(session)
        print(f"[refresh] ingest status: {res.get('status')}, run_id: {res.get('run_id')}")
        print(f"[refresh] newly inserted metric observations (accepted): {res.get('accepted_inserts_attempted')}")
        print(f"[refresh] skipped existing (not counted explicitly by ingest): {skipped_existing} (estimated from pre-check) — note: ingest skips existing rows")
        print(f"[refresh] latest energy_met in DB after run: {latest_after['latest_energy_met_date']}")

        reports_dir = Path(args.reports_dir)
        reports_dir.mkdir(parents=True, exist_ok=True)
        rep = {
            "mode": "ingest",
            "requested_from": from_date,
            "requested_to": to_date,
            "ingest_result": res,
            "latest_energy_met_before": latest_info,
            "latest_energy_met_after": latest_after,
        }
        rp = reports_dir / f"refresh_tgsldc_{from_date}_{to_date}.json"
        rp.write_text(json.dumps(rep, indent=2, default=str), encoding="utf-8")
        print(f"[refresh] wrote report: {rp}")
        print("[refresh] DB updated: yes" if res.get("status") in ("success", "partial") else "[refresh] DB updated: no (failed)")
        return 0 if res.get("status") != "failed" else 1
    finally:
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
