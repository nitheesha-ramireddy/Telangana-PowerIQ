#!/usr/bin/env python3
"""Run Phase 5 baseline forecasting experiment for energy_met (read-only DB)."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _serialize_record(r) -> dict:
    return {
        "method": r.method,
        "forecast_date": r.forecast_date.isoformat(),
        "forecast_origin_date": r.forecast_origin_date.isoformat() if r.forecast_origin_date else None,
        "source_dates": [d.isoformat() for d in r.source_dates],
        "predicted_value": r.predicted_value,
        "actual_value": r.actual_value,
        "eligible": r.eligible,
        "unavailable_reason": r.unavailable_reason,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Phase 5 baseline forecasting (energy_met, MU, state-level)")
    ap.add_argument("--reports-dir", default="reports/forecasting", help="Output directory for reports/charts")
    args = ap.parse_args()

    out_dir = Path(args.reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    from poweriq.forecasting.data import load_energy_met_state_series, validate_energy_met_series
    from poweriq.forecasting.evaluate import DEFAULT_SPLITS, evaluate_splits, run_baselines_for_window
    from poweriq.storage.db import SessionLocal, get_engine

    # Read-only access
    engine = get_engine()
    session = SessionLocal(bind=engine)
    try:
        points = load_energy_met_state_series(session)
    finally:
        session.close()

    validation = validate_energy_met_series(points)
    obs = {p.observation_date: p.value for p in points}

    # Recheck coverage facts (do not hardcode as truth without verifying)
    all_dates = sorted(obs.keys())
    # Check for known global gaps
    known_gaps = [date(2022, 2, 14), date(2022, 7, 23)]
    gaps_present = {d.isoformat(): (d in obs) for d in known_gaps}

    # Sanity: recheck "no zero observations" for energy_met per prior audit
    zeros = [d.isoformat() for d, v in obs.items() if v == 0.0]
    negatives = [d.isoformat() for d, v in obs.items() if v < 0.0]

    eval_results = evaluate_splits(obs, DEFAULT_SPLITS)

    payload = {
        "dataset_verification": {
            "source": "PostgreSQL electricity_observations (read-only query via existing project config)",
            "metric_name": "energy_met",
            "geography": "state (district_id NULL, geography_level='state')",
            "unit_expected": "MU",
            "validation": validation,
            "count_rows": len(points),
            "min_date_db": validation["min_date"],
            "max_date_db": validation["max_date"],
            "known_global_gaps_expected_absent": gaps_present,
            "zero_values_count": len(zeros),
            "zero_value_dates_sample": zeros[:20],
            "negative_values_count": len(negatives),
            "negative_value_dates_sample": negatives[:20],
        },
        "splits_requested": {
            k: {"start": v[0].isoformat(), "end": v[1].isoformat()} for k, v in DEFAULT_SPLITS.items()
        },
        "evaluation": eval_results,
        "notes": [
            "No imputation/filling of missing calendar dates was performed.",
            "Annual baseline uses fixed 365-day lag; leap-year alignment is imperfect (documented in method notes).",
            "Test split results should not be used to choose models/methods; validation is for comparison only.",
        ],
    }

    results_path = out_dir / "baseline_forecasting_results.json"
    results_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    # Write per-split forecast tables (CSV) for transparency
    for split_name, (start, end) in DEFAULT_SPLITS.items():
        recs_by_method = run_baselines_for_window(obs, start, end)
        csv_path = out_dir / f"forecast_table_{split_name}.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow([
                "split", "method", "forecast_date", "forecast_origin_date",
                "source_dates", "predicted_value", "actual_value", "eligible", "unavailable_reason"
            ])
            for method, recs in recs_by_method.items():
                for r in recs:
                    w.writerow([
                        split_name,
                        r.method,
                        r.forecast_date.isoformat(),
                        r.forecast_origin_date.isoformat() if r.forecast_origin_date else "",
                        "|".join(d.isoformat() for d in r.source_dates),
                        "" if r.predicted_value is None else f"{r.predicted_value}",
                        "" if r.actual_value is None else f"{r.actual_value}",
                        str(r.eligible),
                        r.unavailable_reason or "",
                    ])

    # Generate simple charts (matplotlib)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        # Chart 1: Validation actual vs naive and weekly seasonal naive
        from poweriq.forecasting.evaluate import run_baselines_for_window
        val_start, val_end = DEFAULT_SPLITS["validation"]
        val_recs = run_baselines_for_window(obs, val_start, val_end)
        # build series for plotting eligible points
        def eligible_series(recs):
            xs, ys_true, ys_pred = [], [], []
            for r in sorted(recs, key=lambda x: x.forecast_date):
                if r.eligible and r.predicted_value is not None and r.actual_value is not None:
                    xs.append(r.forecast_date)
                    ys_true.append(r.actual_value)
                    ys_pred.append(r.predicted_value)
            return xs, ys_true, ys_pred

        fig, ax = plt.subplots(figsize=(12, 4))
        # plot actual from obs in range
        val_dates = [d for d in sorted(obs.keys()) if val_start <= d <= val_end]
        ax.plot(val_dates, [obs[d] for d in val_dates], label="actual (energy_met MU)", linewidth=0.8)
        xs_n, _, ys_pn = eligible_series(val_recs["naive"])
        if xs_n:
            ax.plot(xs_n, ys_pn, label="naive pred", alpha=0.7, linewidth=0.6)
        ax.set_title("Validation period: actual vs naive forecast (eligible points)")
        ax.legend()
        ax.tick_params(axis="x", rotation=30)
        fig.tight_layout()
        fig.savefig(out_dir / "validation_actual_vs_naive.png", dpi=150)
        plt.close(fig)

        # Chart 2: residuals (errors) over time for naive in validation (eligible only)
        fig, ax = plt.subplots(figsize=(12, 3))
        xs_n, ys_tn, ys_pn = eligible_series(val_recs["naive"])
        if xs_n:
            errs = [t - p for t, p in zip(ys_tn, ys_pn)]
            ax.plot(xs_n, errs, label="error (actual-pred), naive", linewidth=0.6)
            ax.axhline(0.0, color="black", linewidth=0.5)
        ax.set_title("Validation naive residuals (actual - predicted)")
        ax.legend()
        ax.tick_params(axis="x", rotation=30)
        fig.tight_layout()
        fig.savefig(out_dir / "validation_naive_residuals.png", dpi=150)
        plt.close(fig)

    except Exception as e:
        # Don't fail the whole run if plotting fails
        (out_dir / "chart_generation_error.txt").write_text(str(e), encoding="utf-8")

    print(json.dumps({"results_json": str(results_path), "reports_dir": str(out_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
