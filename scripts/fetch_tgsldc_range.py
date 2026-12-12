#!/usr/bin/env python3
"""Fetch TGSLDC PSP XLSX for a date range, parse, validate, and write reports."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from poweriq.collectors.tgsldc_collector import download_tgsldc_xlsx
from poweriq.parsers.tgsldc_parser import parse_tgsldc_xlsx
from poweriq.validation.tgsldc_validation import validate_tgsldc_rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="from_date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--to", dest="to_date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--out", dest="out_dir", default="data/raw/electricity/tgsldc", help="Raw output dir")
    ap.add_argument("--reports-dir", dest="reports_dir", default="data/reports", help="Reports output dir")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    reports_dir = Path(args.reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)

    meta = download_tgsldc_xlsx(args.from_date, args.to_date, out_dir)
    print("Downloaded:", meta)

    parsed = parse_tgsldc_xlsx(meta["path"])
    validation = validate_tgsldc_rows(parsed.rows, requested_from=args.from_date, requested_to=args.to_date)

    report = {
        "source": "TGSLDC Power Supply Position",
        "download": meta,
        "sheet_name": parsed.sheet_name,
        "parsed_row_count": len(parsed.rows),
        "validation": validation,
        "rows_sample": parsed.rows[:5],
    }
    report_path = reports_dir / f"tgsldc_{args.from_date}_to_{args.to_date}_report.json"
    report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print("Wrote report:", report_path)
    print("Validation passed:", validation["passed"])
    if validation["issues"]:
        print("Issues:", validation["issues"])
    if validation["warnings"]:
        print("Warnings:", validation["warnings"])


if __name__ == "__main__":
    main()
