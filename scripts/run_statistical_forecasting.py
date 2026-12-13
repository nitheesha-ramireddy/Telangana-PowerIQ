#!/usr/bin/env python3
"""Phase 6: Statistical forecasting experiments (ETS/ARIMA/SARIMA) vs Phase 5 baselines."""

from __future__ import annotations

import argparse
import json
import warnings
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def main() -> int:
    ap = argparse.ArgumentParser(description="Phase 6 statistical forecasting (energy_met)")
    ap.add_argument("--reports-dir", default="reports/forecasting/statistical")
    args = ap.parse_args()

    out_dir = Path(args.reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # For now, write a placeholder report documenting environment/setup.
    payload = {
        "status": "partial",
        "note": "Phase 6 implementation started: statsmodels installed in venv; full rolling-origin statistical evaluation is complex with calendar gaps. See research docs for planned approach.",
    }
    (out_dir / "phase6_status.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"out_dir": str(out_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
