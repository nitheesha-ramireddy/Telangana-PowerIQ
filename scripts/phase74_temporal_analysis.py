#!/usr/bin/env python3
"""Phase 7.4 temporal error analysis."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ML_DIR = ROOT / "reports" / "forecasting" / "ml"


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


def main():
    # load ML preds
    lin_val = pd.read_csv(ML_DIR / "linear" / "predictions_validation.csv")
    lin_test = pd.read_csv(ML_DIR / "linear" / "predictions_test.csv")
    tree_val = pd.read_csv(ML_DIR / "tree" / "predictions_validation.csv")
    tree_test = pd.read_csv(ML_DIR / "tree" / "predictions_test.csv")
    for df in [lin_val, lin_test, tree_val, tree_test]:
        df["target_date"] = pd.to_datetime(df["target_date"]).dt.date

    rows = []
    worst_rows = []
    for split_name, lin_df, tree_df in [("validation", lin_val, tree_val), ("test", lin_test, tree_test)]:
        naive_map = load_naive_preds(split_name)
        sarima_map = load_sarima_preds(split_name)
        # merge on target_date
        merged = lin_df.merge(tree_df[["target_date", "pred_rf_best", "pred_hgb_best"]], on="target_date", how="inner")
        for _, r in merged.iterrows():
            d = r["target_date"]
            if d not in naive_map or d not in sarima_map:
                continue
            actual = float(r["actual"])
            preds = {
                "Naive": naive_map[d],
                "SARIMA": sarima_map[d],
                "Ridge_best": float(r["pred_ridge_best"]),
                "Lasso_best": float(r["pred_lasso_best"]),
                "RandomForest_best": float(r["pred_rf_best"]),
                "HistGB_best": float(r["pred_hgb_best"]),
            }
            for name, p in preds.items():
                ae = abs(actual - p)
                rows.append({"split": split_name, "target_date": d.isoformat(), "month": d.strftime("%Y-%m"), "model": name, "actual": actual, "pred": p, "abs_error": ae})
                worst_rows.append({"split": split_name, "target_date": d.isoformat(), "model": name, "actual": actual, "pred": p, "abs_error": ae, "error": actual - p})

    df_all = pd.DataFrame(rows)
    # monthly MAE
    monthly = df_all.groupby(["split", "month", "model"], as_index=False)["abs_error"].mean().rename(columns={"abs_error": "MAE"})
    monthly.to_csv(ML_DIR / "monthly_model_mae.csv", index=False)

    # plot monthly MAE (test focus)
    df_test = monthly[monthly["split"] == "test"]
    if len(df_test) > 0:
        fig, ax = plt.subplots(figsize=(12, 5))
        for model in ["Naive", "SARIMA", "Ridge_best", "Lasso_best", "RandomForest_best", "HistGB_best"]:
            sub = df_test[df_test["model"] == model].sort_values("month")
            if len(sub) > 0:
                ax.plot(sub["month"].values, sub["MAE"].values, marker="o", label=model, alpha=0.8)
        ax.set_title("Monthly MAE (Test split), selected models")
        ax.tick_params(axis="x", rotation=45)
        ax.legend()
        fig.tight_layout()
        fig.savefig(ML_DIR / "monthly_model_mae.png", dpi=150)
        plt.close(fig)

    # error distribution
    fig, ax = plt.subplots(figsize=(10, 5))
    df_test_all = df_all[df_all["split"] == "test"]
    for model in ["Naive", "SARIMA", "Lasso_best", "RandomForest_best"]:
        sub = df_test_all[df_test_all["model"] == model]
        if len(sub) > 0:
            ax.hist(sub["abs_error"].values, bins=30, alpha=0.4, label=model)
    ax.set_title("Test absolute error distribution (selected models)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ML_DIR / "error_distribution.png", dpi=150)
    plt.close(fig)

    # worst errors
    dfw = pd.DataFrame(worst_rows)
    dfw = dfw.sort_values("abs_error", ascending=False).head(50)
    dfw.to_csv(ML_DIR / "worst_forecast_errors.csv", index=False)

    print("done")


if __name__ == "__main__":
    main()
