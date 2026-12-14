#!/usr/bin/env python3
"""Build leakage-safe ML feature dataset for energy_met one-day-ahead forecasting."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def main() -> int:
    ap = argparse.ArgumentParser(description="Build forecasting feature dataset (energy_met, MU)")
    ap.add_argument("--out-dir", default="reports/forecasting/ml")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    from poweriq.forecasting.data import load_energy_met_state_series, validate_energy_met_series
    from poweriq.forecasting.evaluate import DEFAULT_SPLITS
    from poweriq.forecasting.features import LAG_DAYS, ROLLING_STD_WINDOWS, ROLLING_WINDOWS, build_feature_rows
    from poweriq.storage.db import SessionLocal, get_engine

    engine = get_engine()
    session = SessionLocal(bind=engine)
    try:
        points = load_energy_met_state_series(session)
    finally:
        session.close()

    validation = validate_energy_met_series(points)
    obs = {p.observation_date: p.value for p in points}
    rows = build_feature_rows(obs, DEFAULT_SPLITS)

    # Write CSV
    csv_path = out_dir / "feature_dataset.csv"
    fieldnames = [
        "forecast_origin_date",
        "target_date",
        "target_actual",
        "split",
        "eligible",
        "ineligible_reason",
    ]
    # collect all feature keys from first eligible or any row
    all_feat_keys = sorted({k for r in rows for k in r.features.keys()})
    fieldnames.extend(all_feat_keys)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fieldnames)
        for r in rows:
            row_out = [
                r.forecast_origin_date.isoformat(),
                r.target_date.isoformat(),
                "" if r.target_actual is None else f"{r.target_actual}",
                r.split or "",
                str(r.eligible),
                r.ineligible_reason or "",
            ]
            for k in all_feat_keys:
                v = r.features.get(k)
                row_out.append("" if v is None else str(v))
            w.writerow(row_out)

    # Metadata + summaries
    eligible_rows = [r for r in rows if r.eligible]
    ineligible_rows = [r for r in rows if not r.eligible]
    split_counts: dict[str, dict[str, int]] = {}
    for sname in list(DEFAULT_SPLITS.keys()) + ["outside"]:
        key = sname
        in_split = [r for r in rows if (r.split == sname if sname != "outside" else r.split is None)]
        split_counts[key] = {
            "total_rows": len(in_split),
            "eligible": sum(1 for r in in_split if r.eligible),
            "ineligible": sum(1 for r in in_split if not r.eligible),
        }

    reason_counter: Counter[str] = Counter()
    for r in ineligible_rows:
        if r.ineligible_reason:
            # count primary reason fragments loosely
            for part in r.ineligible_reason.split("; "):
                reason_counter[part[:120]] += 1

    feature_dict = {
        "lag_features": [f"lag_{d}" for d in LAG_DAYS],
        "rolling_mean_features": [f"rolling_mean_{w}" for w in ROLLING_WINDOWS],
        "rolling_std_features": [f"rolling_std_{w}" for w in ROLLING_STD_WINDOWS],
        "calendar_features": [
            "dow",
            "dow_sin",
            "dow_cos",
            "dom",
            "month",
            "month_sin",
            "month_cos",
            "quarter",
            "doy",
            "doy_sin",
            "doy_cos",
            "is_weekend",
        ],
        "trend_features": ["time_index"],
    }

    metadata = {
        "target": {"name": "energy_met", "unit": "MU", "horizon": "1 calendar day ahead (predict target_date using origin = target_date-1)"},
        "source_validation": validation,
        "splits": {k: {"start": v[0].isoformat(), "end": v[1].isoformat()} for k, v in DEFAULT_SPLITS.items()},
        "total_candidate_rows": len(rows),
        "eligible_rows": len(eligible_rows),
        "ineligible_rows": len(ineligible_rows),
        "split_counts": split_counts,
        "ineligible_reason_counts_top": dict(reason_counter.most_common(30)),
        "feature_dictionary": feature_dict,
        "missing_date_policy": {
            "no_imputation": True,
            "lag_rule": "Exact calendar date must exist for each lag (e.g. lag_1 requires target_date-1 in observed set).",
            "rolling_rule": "All calendar dates in the trailing window ending at origin must exist (complete consecutive calendar window).",
        },
    }
    (out_dir / "feature_dataset_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    # Feature eligibility report (summary)
    elig_report = {
        "eligible_rows": len(eligible_rows),
        "ineligible_rows": len(ineligible_rows),
        "by_split": split_counts,
        "top_ineligible_reasons": dict(reason_counter.most_common(50)),
    }
    (out_dir / "feature_eligibility_report.json").write_text(json.dumps(elig_report, indent=2), encoding="utf-8")

    # Missingness summary (for eligible rows)
    import pandas as pd

    df = pd.read_csv(csv_path)
    miss = {}
    for col in all_feat_keys + ["target_actual"]:
        if col in df.columns:
            miss[col] = int(df[col].isna().sum()) if col != "target_actual" else int((df["target_actual"].astype(str) == "").sum())
    (out_dir / "feature_missingness_summary.json").write_text(json.dumps(miss, indent=2), encoding="utf-8")

    print(json.dumps({"csv": str(csv_path), "metadata": str(out_dir / "feature_dataset_metadata.json")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
