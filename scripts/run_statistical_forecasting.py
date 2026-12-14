#!/usr/bin/env python3
"""Phase 6: Statistical forecasting (ARIMA/SARIMA via SARIMAX, constrained ETS) vs Phase 5 baselines."""

from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def daterange_inclusive(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def _stat_rec_to_dict(r) -> dict:
    return {
        "method": r.method,
        "config": r.config,
        "forecast_date": r.forecast_date.isoformat(),
        "forecast_origin_date": r.forecast_origin_date.isoformat() if r.forecast_origin_date else None,
        "predicted_value": r.predicted_value,
        "actual_value": r.actual_value,
        "eligible": r.eligible,
        "unavailable_reason": r.unavailable_reason,
        "fit_ok": r.fit_ok,
        "fit_warning": r.fit_warning,
    }


def _ets_rec_to_dict(r) -> dict:
    d = _stat_rec_to_dict(r)
    d["segment_start"] = r.segment_start.isoformat() if r.segment_start else None
    d["segment_length"] = r.segment_length
    return d


def main() -> int:
    ap = argparse.ArgumentParser(description="Phase 6 statistical forecasting")
    ap.add_argument("--reports-dir", default="reports/forecasting/statistical")
    ap.add_argument("--max-val-days", type=int, default=0, help="If >0, limit validation to first N target days (debug)")
    ap.add_argument("--validation-only", action="store_true", help="Run only validation split (skip train/test)")
    ap.add_argument("--test-only", action="store_true", help="Run only test split")
    ap.add_argument("--sarimax-configs", action="append", default=[], help="SARIMAX config name to run (repeatable); empty = all")
    ap.add_argument("--skip-ets", action="store_true", help="Skip ETS runs")
    ap.add_argument("--output-json", default="phase6_results.json", help="Output JSON filename under reports dir")
    args = ap.parse_args()

    out_dir = Path(args.reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    from poweriq.forecasting.data import load_energy_met_state_series, validate_energy_met_series
    from poweriq.forecasting.evaluate import DEFAULT_SPLITS, run_baselines_for_window
    from poweriq.forecasting.metrics import compute_all_metrics
    from poweriq.forecasting.statistical import rolling_origin_ets, rolling_origin_sarimax
    from poweriq.storage.db import SessionLocal, get_engine

    engine = get_engine()
    session = SessionLocal(bind=engine)
    try:
        points = load_energy_met_state_series(session)
    finally:
        session.close()

    validation_info = validate_energy_met_series(points)
    obs = {p.observation_date: p.value for p in points}
    series_start = date(2020, 1, 1)

    results: dict = {
        "dataset_verification": validation_info,
        "splits": DEFAULT_SPLITS,
        "notes": [
            "ARIMA/SARIMA: SARIMAX on daily calendar index with NaN for missing calendar dates (2022-02-14, 2022-07-23). No value imputation.",
            "ETS: constrained to latest contiguous observed calendar segment ending at origin; no gaps bridged.",
            "Refit strategy: refit SARIMAX at each forecast origin for each config (computationally expensive; documented). ETS refit per origin on segment.",
        ],
        "sarimax": {},
        "ets": {},
    }

    # --- SARIMAX configs (small set) ---
    sarimax_configs_all = [
        ("ARIMA(1,1,1)", (1, 1, 1), (0, 0, 0, 0)),
        ("ARIMA(2,1,1)", (2, 1, 1), (0, 0, 0, 0)),
        ("ARIMA(1,1,2)", (1, 1, 2), (0, 0, 0, 0)),
        ("SARIMA(1,1,1)(1,0,0,7)", (1, 1, 1), (1, 0, 0, 7)),
    ]
    if args.sarimax_configs:
        wanted = set(args.sarimax_configs)
        sarimax_configs = [c for c in sarimax_configs_all if c[0] in wanted]
    else:
        sarimax_configs = sarimax_configs_all

    if args.test_only:
        splits_to_run = {"test": DEFAULT_SPLITS["test"]}
    elif args.validation_only:
        splits_to_run = {"validation": DEFAULT_SPLITS["validation"]}
    else:
        splits_to_run = DEFAULT_SPLITS
    for split_name, (sstart, send) in splits_to_run.items():
        target_dates = list(daterange_inclusive(sstart, send))
        if args.max_val_days > 0 and split_name == "validation":
            target_dates = target_dates[: args.max_val_days]
        results["sarimax"].setdefault(split_name, {})
        for cfg_name, order, seasonal_order in sarimax_configs:
            t0 = time.time()
            recs = rolling_origin_sarimax(obs, target_dates, order, seasonal_order, cfg_name, series_start)
            elapsed = time.time() - t0
            elig = [r for r in recs if r.eligible]
            actuals = [r.actual_value for r in elig]
            preds = [r.predicted_value for r in elig]
            m = compute_all_metrics(actuals, preds)
            fit_fails = sum(1 for r in recs if not r.fit_ok)
            results["sarimax"][split_name][cfg_name] = {
                "elapsed_sec": elapsed,
                "n_target_dates": len(recs),
                "n_eligible": len(elig),
                "n_fit_failures": fit_fails,
                "metrics": {k: {"value": v.value, "n": v.n, "note": v.note} for k, v in m.items()},
                "records_sample_unavailable_reasons": {},
            }
            # save full records CSV
            csv_path = out_dir / f"sarimax_{split_name}_{cfg_name.replace('(','').replace(')','').replace(',','_').replace(' ','_')}.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["method", "config", "forecast_date", "forecast_origin_date", "predicted_value", "actual_value", "eligible", "unavailable_reason", "fit_ok", "fit_warning"])
                for r in recs:
                    w.writerow([r.method, r.config, r.forecast_date.isoformat(), r.forecast_origin_date.isoformat() if r.forecast_origin_date else "", r.predicted_value, r.actual_value, r.eligible, r.unavailable_reason or "", r.fit_ok, r.fit_warning or ""])
        # also save baselines for this split for convenience
        base_recs = run_baselines_for_window(obs, sstart, send)
        if args.max_val_days > 0 and split_name == "validation":
            # filter
            allowed = set(target_dates)
            base_recs = {k: [r for r in v if r.forecast_date in allowed] for k, v in base_recs.items()}
        results.setdefault("baselines", {})[split_name] = {}
        for mname, recs in base_recs.items():
            elig = [r for r in recs if r.eligible]
            actuals = [r.actual_value for r in elig]
            preds = [r.predicted_value for r in elig]
            met = compute_all_metrics(actuals, preds)
            results["baselines"][split_name][mname] = {
                "n_eligible": len(elig),
                "metrics": {k: {"value": v.value, "n": v.n, "note": v.note} for k, v in met.items()},
            }

    # --- ETS configs (constrained) ---
    if not args.skip_ets:
        ets_configs = [
            ("ETS(A,N,N)", None, False, None, None, 10),
            ("ETS(A,A,N)", "add", False, None, None, 10),
            ("ETS(A,Ad,N)", "add", True, None, None, 10),
        ]
        for split_name, (sstart, send) in splits_to_run.items():
            target_dates = list(daterange_inclusive(sstart, send))
            if args.max_val_days > 0 and split_name == "validation":
                target_dates = target_dates[: args.max_val_days]
            results["ets"].setdefault(split_name, {})
            for cfg_name, trend, damped, seasonal, speriods, minlen in ets_configs:
                t0 = time.time()
                recs = rolling_origin_ets(obs, target_dates, cfg_name, trend, damped, seasonal, speriods, minlen)
                elapsed = time.time() - t0
                elig = [r for r in recs if r.eligible]
                actuals = [r.actual_value for r in elig]
                preds = [r.predicted_value for r in elig]
                m = compute_all_metrics(actuals, preds)
                fit_fails = sum(1 for r in recs if not r.fit_ok)
                results["ets"][split_name][cfg_name] = {
                    "elapsed_sec": elapsed,
                    "n_target_dates": len(recs),
                    "n_eligible": len(elig),
                    "n_fit_failures": fit_fails,
                    "metrics": {k: {"value": v.value, "n": v.n, "note": v.note} for k, v in m.items()},
                }
                csv_path = out_dir / f"ets_{split_name}_{cfg_name.replace('(','').replace(')','').replace(',','_').replace(' ','_')}.csv"
                with csv_path.open("w", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    w.writerow(["method", "config", "forecast_date", "forecast_origin_date", "segment_start", "segment_length", "predicted_value", "actual_value", "eligible", "unavailable_reason", "fit_ok", "fit_warning"])
                    for r in recs:
                        w.writerow([r.method, r.config, r.forecast_date.isoformat(), r.forecast_origin_date.isoformat() if r.forecast_origin_date else "", r.segment_start.isoformat() if r.segment_start else "", r.segment_length, r.predicted_value, r.actual_value, r.eligible, r.unavailable_reason or "", r.fit_ok, r.fit_warning or ""])

    out_json = out_dir / args.output_json
    out_json.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"out_dir": str(out_dir), "results": str(out_json)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
