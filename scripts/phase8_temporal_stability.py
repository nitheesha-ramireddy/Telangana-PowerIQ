#!/usr/bin/env python3
"""Phase 8 temporal stability analysis for Lasso vs Naive vs SARIMA."""

from __future__ import annotations
import json

import csv
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ML_DIR = ROOT / "reports" / "forecasting" / "ml"
OUT_DIR = ML_DIR / "robustness"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_naive_preds(split: str) -> dict[date, float]:
    path = ROOT / "reports" / "forecasting" / f"forecast_table_{split}.csv"
    out: dict[date, float] = {}
    with path.open() as f:
        r = csv.DictReader(f)
        for row in r:
            if row.get("method") != "naive":
                continue
            if row.get("eligible") != "True":
                continue
            if not row.get("predicted_value"):
                continue
            out[date.fromisoformat(row["forecast_date"])] = float(row["predicted_value"])
    return out


def load_sarima_preds(split: str) -> dict[date, float]:
    if split == "validation":
        path = ROOT / "reports" / "forecasting" / "statistical" / "sarimax_validation_SARIMA1_1_11_0_0_7.csv"
    else:
        path = ROOT / "reports" / "forecasting" / "statistical" / "sarimax_test_SARIMA1_1_11_0_0_7.csv"
    out: dict[date, float] = {}
    with path.open() as f:
        r = csv.DictReader(f)
        for row in r:
            if row.get("eligible") != "True":
                continue
            if not row.get("predicted_value"):
                continue
            out[date.fromisoformat(row["forecast_date"])] = float(row["predicted_value"])
    return out


def main() -> int:
    lin_val = pd.read_csv(ML_DIR / "linear" / "predictions_validation.csv")
    lin_test = pd.read_csv(ML_DIR / "linear" / "predictions_test.csv")
    for df in [lin_val, lin_test]:
        df["target_date"] = pd.to_datetime(df["target_date"]).dt.date

    rows = []
    for split_name, lin_df in [("validation", lin_val), ("test", lin_test)]:
        naive_map = load_naive_preds(split_name)
        sarima_map = load_sarima_preds(split_name)
        for _, r in lin_df.iterrows():
            d = r["target_date"]
            if d not in naive_map or d not in sarima_map:
                continue
            actual = float(r["actual"])
            p_lasso = float(r["pred_lasso_best"])
            p_naive = float(naive_map[d])
            p_sarima = float(sarima_map[d])
            ae_l = abs(actual - p_lasso)
            ae_n = abs(actual - p_naive)
            ae_s = abs(actual - p_sarima)
            month = d.strftime("%Y-%m")
            q = f"{d.year}-Q{(d.month-1)//3+1}"
            best = "Lasso" if (ae_l <= ae_n and ae_l <= ae_s) else ("Naive" if ae_n <= ae_s else "SARIMA")
            rows.append({
                "split": split_name, "target_date": d.isoformat(), "month": month, "quarter": q,
                "actual": actual, "pred_lasso": p_lasso, "pred_naive": p_naive, "pred_sarima": p_sarima,
                "ae_lasso": ae_l, "ae_naive": ae_n, "ae_sarima": ae_s,
                "d_lasso_vs_naive": ae_n - ae_l,  # positive favors lasso
                "d_lasso_vs_sarima": ae_s - ae_l,  # positive favors lasso
                "best_model_ae": best,
            })
    df = pd.DataFrame(rows)
    df.to_csv(OUT_DIR / "temporal_detail_rows.csv", index=False)

    # Monthly performance
    monthly = df.groupby(["split", "month"], as_index=False).agg(
        mae_lasso=("ae_lasso", "mean"), mae_naive=("ae_naive", "mean"), mae_sarima=("ae_sarima", "mean"),
        mean_d_lasso_vs_naive=("d_lasso_vs_naive", "mean"), mean_d_lasso_vs_sarima=("d_lasso_vs_sarima", "mean"),
        n=("ae_lasso", "count")
    )
    monthly.to_csv(OUT_DIR / "monthly_performance.csv", index=False)

    # Quarterly
    quarterly = df.groupby(["split", "quarter"], as_index=False).agg(
        mae_lasso=("ae_lasso", "mean"), mae_naive=("ae_naive", "mean"), mae_sarima=("ae_sarima", "mean"),
        mean_d_lasso_vs_naive=("d_lasso_vs_naive", "mean"), mean_d_lasso_vs_sarima=("d_lasso_vs_sarima", "mean"),
        n=("ae_lasso", "count")
    )
    quarterly.to_csv(OUT_DIR / "quarterly_performance.csv", index=False)

    # Plot
    df_test = monthly[monthly["split"] == "test"].sort_values("month")
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(df_test["month"], df_test["mae_lasso"], marker="o", label="Lasso")
    ax.plot(df_test["month"], df_test["mae_naive"], marker="o", label="Naive")
    ax.plot(df_test["month"], df_test["mae_sarima"], marker="o", label="SARIMA")
    ax.set_title("Test monthly MAE: Lasso vs Naive vs SARIMA")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "temporal_stability.png", dpi=150)
    plt.close(fig)

    # best model counts
    best_counts = df.groupby(["split", "best_model_ae"], as_index=False).size().rename(columns={"size": "count"})
    best_counts.to_csv(OUT_DIR / "best_model_counts_by_split.csv", index=False)

    print(json.dumps({"ok": True}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
