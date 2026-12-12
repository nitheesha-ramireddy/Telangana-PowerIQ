#!/usr/bin/env python3
"""Simple repeatable ingestion CLI (TGSLDC state-level daily, Open-Meteo Hyderabad only)."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def cmd_tgsldc(args: argparse.Namespace) -> int:
    from poweriq.storage.db import SessionLocal, get_engine
    from poweriq.storage.ingest_tgsldc import ingest_tgsldc_range

    s = SessionLocal(bind=get_engine())
    try:
        res = ingest_tgsldc_range(s, args.from_date, args.to_date, raw_dir=args.raw_dir)
        report = {
            "kind": "tgsldc",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "params": {"from": args.from_date, "to": args.to_date},
            "result": res,
        }
        out = Path(args.reports_dir)
        out.mkdir(parents=True, exist_ok=True)
        rp = out / f"ingest_tgsldc_{args.from_date}_{args.to_date}.json"
        rp.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        print(json.dumps({"report": str(rp), "status": res.get("status")}, indent=2))
        return 0
    finally:
        s.close()


def cmd_openmeteo_hyderabad(args: argparse.Namespace) -> int:
    from poweriq.storage.db import SessionLocal, get_engine
    from poweriq.storage.ingest_open_meteo import ingest_open_meteo_hyderabad

    s = SessionLocal(bind=get_engine())
    try:
        res = ingest_open_meteo_hyderabad(s, args.start, args.end, raw_dir=args.raw_dir)
        report = {
            "kind": "openmeteo_hyderabad",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "params": {"start": args.start, "end": args.end},
            "result": res,
        }
        out = Path(args.reports_dir)
        out.mkdir(parents=True, exist_ok=True)
        rp = out / f"ingest_openmeteo_hyderabad_{args.start}_{args.end}.json"
        rp.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        print(json.dumps({"report": str(rp), "status": res.get("status")}, indent=2))
        return 0
    finally:
        s.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Telangana PowerIQ ingestion CLI (Phase 2)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("tgsldc", help="Ingest TGSLDC daily state data for a date range")
    p1.add_argument("--from", dest="from_date", required=True)
    p1.add_argument("--to", dest="to_date", required=True)
    p1.add_argument("--raw-dir", default="data/raw/electricity/tgsldc")
    p1.add_argument("--reports-dir", default="data/reports")
    p1.set_defaults(func=cmd_tgsldc)

    p2 = sub.add_parser("openmeteo-hyderabad", help="Ingest Open-Meteo for Hyderabad (verified coords only)")
    p2.add_argument("--start", required=True, help="YYYY-MM-DD")
    p2.add_argument("--end", required=True, help="YYYY-MM-DD")
    p2.add_argument("--raw-dir", default="data/raw/weather/open-meteo")
    p2.add_argument("--reports-dir", default="data/reports")
    p2.set_defaults(func=cmd_openmeteo_hyderabad)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
