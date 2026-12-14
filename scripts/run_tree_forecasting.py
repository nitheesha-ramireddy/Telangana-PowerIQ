#!/usr/bin/env python3
"""Phase 7.3: Tree-based forecasting (Random Forest, HistGradientBoosting) on ML feature dataset."""

from __future__ import annotations

import csv
import json
import time
from datetime import date
from pathlib import Path
from itertools import product

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from poweriq.forecasting.metrics import compute_all_metrics
from poweriq.forecasting.ml_models import FEATURE_COLS_DEFAULT, load_ml_feature_dataset
from poweriq.forecasting.tree_models import fit_predict_hgb, fit_predict_rf


ROOT = Path(__file__).resolve().parents[1]
ML_DIR = ROOT / "reports" / "forecasting" / "ml"
OUT_DIR = ML_DIR / "tree"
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


def compute_metrics_dict(y_true: list[float], y_pred: list[float]) -> dict:
    m = compute_all_metrics(y_true, y_pred)
    return {
        "MAE": m["MAE"].value,
        "RMSE": m["RMSE"].value,
        "WAPE": m["WAPE"].value,
        "n": m["MAE"].n,
    }


def main() -> int:
    t0 = time.time()
    df = load_ml_feature_dataset(ML_DIR / "feature_dataset.csv")
    df_elig = df[df["eligible"] == True].copy()  # noqa: E712

    train_df = df_elig[df_elig["split"] == "train"].sort_values("target_date").reset_index(drop=True)
    val_df = df_elig[df_elig["split"] == "validation"].sort_values("target_date").reset_index(drop=True)
    test_df = df_elig[df_elig["split"] == "test"].sort_values("target_date").reset_index(drop=True)

    feature_cols = FEATURE_COLS_DEFAULT
    X_train = train_df[feature_cols].values
    y_train = train_df["target_actual"].values.astype(float)
    X_val = val_df[feature_cols].values
    y_val = val_df["target_actual"].values.astype(float)
    X_test = test_df[feature_cols].values
    y_test = test_df["target_actual"].values.astype(float)

    hp_rows = []

    # Random Forest grid
    rf_grid = {
        "n_estimators": [100, 200, 300],
        "max_depth": [5, 10, 15, None],
        "min_samples_leaf": [2, 5, 10],
        "max_features": [0.7, 1.0],
    }
    rf_results = {}
    for n_est, max_d, min_leaf, max_feat in product(
        rf_grid["n_estimators"], rf_grid["max_depth"], rf_grid["min_samples_leaf"], rf_grid["max_features"]
    ):
        model, val_pred = fit_predict_rf(
            X_train, y_train, X_val,
            n_estimators=n_est, max_depth=max_d, min_samples_leaf=min_leaf, max_features=max_feat, random_state=42
        )
        mval = compute_metrics_dict(y_val.tolist(), val_pred.tolist())
        key = ("RF", n_est, max_d, min_leaf, max_feat)
        rf_results[key] = (model, val_pred, mval)
        hp_rows.append({
            "model": "RandomForest", "n_estimators": n_est, "max_depth": str(max_d),
            "min_samples_leaf": min_leaf, "max_features": max_feat, "learning_rate": "", "max_iter": "",
            "max_leaf_nodes": "", "l2_regularization": "",
            "split": "validation", **mval
        })

    # HistGradientBoosting grid
    hgb_grid = {
        "learning_rate": [0.03, 0.05, 0.1],
        "max_iter": [100, 200],
        "max_leaf_nodes": [7, 15],
        "min_samples_leaf": [10, 20],
        "l2_regularization": [0.0, 1.0],
    }
    hgb_results = {}
    for lr, mi, mln, msl, l2 in product(
        hgb_grid["learning_rate"], hgb_grid["max_iter"], hgb_grid["max_leaf_nodes"], hgb_grid["min_samples_leaf"], hgb_grid["l2_regularization"]
    ):
        model, val_pred = fit_predict_hgb(
            X_train, y_train, X_val,
            learning_rate=lr, max_iter=mi, max_leaf_nodes=mln, min_samples_leaf=msl, l2_regularization=l2, random_state=42
        )
        mval = compute_metrics_dict(y_val.tolist(), val_pred.tolist())
        key = ("HGB", lr, mi, mln, msl, l2)
        hgb_results[key] = (model, val_pred, mval)
        hp_rows.append({
            "model": "HistGB", "n_estimators": "", "max_depth": "",
            "min_samples_leaf": msl, "max_features": "",
            "learning_rate": lr, "max_iter": mi, "max_leaf_nodes": mln, "l2_regularization": l2,
            "split": "validation", **mval
        })

    best_rf_key = min(rf_results.keys(), key=lambda k: rf_results[k][2]["MAE"])
    best_hgb_key = min(hgb_results.keys(), key=lambda k: hgb_results[k][2]["MAE"])

    rf_best_model, rf_val_pred, rf_val_m = rf_results[best_rf_key]
    hgb_best_model, hgb_val_pred, hgb_val_m = hgb_results[best_hgb_key]

    rf_test_pred = rf_best_model.predict(X_test)
    hgb_test_pred = hgb_best_model.predict(X_test)

    pd.DataFrame(hp_rows).to_csv(OUT_DIR / "hyperparameter_results.csv", index=False)

    val_results = []
    val_results.append({"model": "RandomForest_best", "n_estimators": best_rf_key[1], "max_depth": str(best_rf_key[2]), "min_samples_leaf": best_rf_key[3], "max_features": best_rf_key[4], **rf_val_m})
    val_results.append({"model": "HistGB_best", "learning_rate": best_hgb_key[1], "max_iter": best_hgb_key[2], "max_leaf_nodes": best_hgb_key[3], "min_samples_leaf": best_hgb_key[4], "l2_regularization": best_hgb_key[5], **hgb_val_m})
    pd.DataFrame(val_results).to_csv(OUT_DIR / "validation_results.csv", index=False)

    test_results = []
    test_results.append({"model": "RandomForest_best", "n_estimators": best_rf_key[1], "max_depth": str(best_rf_key[2]), "min_samples_leaf": best_rf_key[3], "max_features": best_rf_key[4], **compute_metrics_dict(y_test.tolist(), rf_test_pred.tolist())})
    test_results.append({"model": "HistGB_best", "learning_rate": best_hgb_key[1], "max_iter": best_hgb_key[2], "max_leaf_nodes": best_hgb_key[3], "min_samples_leaf": best_hgb_key[4], "l2_regularization": best_hgb_key[5], **compute_metrics_dict(y_test.tolist(), hgb_test_pred.tolist())})
    pd.DataFrame(test_results).to_csv(OUT_DIR / "test_results.csv", index=False)

    # Predictions
    pred_val_rows = []
    for i, r in val_df.iterrows():
        pred_val_rows.append({
            "target_date": r["target_date"].isoformat(),
            "forecast_origin_date": r["forecast_origin_date"].isoformat(),
            "actual": float(r["target_actual"]),
            "pred_rf_best": float(rf_val_pred[i]),
            "pred_hgb_best": float(hgb_val_pred[i]),
        })
    pd.DataFrame(pred_val_rows).to_csv(OUT_DIR / "predictions_validation.csv", index=False)

    pred_test_rows = []
    for i, r in test_df.iterrows():
        pred_test_rows.append({
            "target_date": r["target_date"].isoformat(),
            "forecast_origin_date": r["forecast_origin_date"].isoformat(),
            "actual": float(r["target_actual"]),
            "pred_rf_best": float(rf_test_pred[i]),
            "pred_hgb_best": float(hgb_test_pred[i]),
        })
    pd.DataFrame(pred_test_rows).to_csv(OUT_DIR / "predictions_test.csv", index=False)

    # RF feature importance
    fi = rf_best_model.feature_importances_
    fi_rows = [{"feature": fn, "importance": float(fi[j])} for j, fn in enumerate(feature_cols)]
    fi_rows.sort(key=lambda x: x["importance"], reverse=True)
    pd.DataFrame(fi_rows).to_csv(OUT_DIR / "random_forest_feature_importance.csv", index=False)

    # Plots
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(test_df["target_date"].values, y_test, label="Actual", alpha=0.8)
    ax.plot(test_df["target_date"].values, rf_test_pred, label="RF best", alpha=0.8)
    ax.plot(test_df["target_date"].values, hgb_test_pred, label="HGB best", alpha=0.8)
    ax.set_title("Test: Actual vs Tree model predictions")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "actual_vs_predicted.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, metric in zip(axes, ["MAE", "RMSE", "WAPE"]):
        ax.bar(test_results[0]["model"][:15], [test_results[0][metric]], label="RF")
    # simpler grouped bar
    pass
    # rebuild comparison plot
    fig, axes = plt.subplots(1, 3, figsize=(10, 4))
    labels = [r["model"] for r in test_results]
    for ax, metric in zip(axes, ["MAE", "RMSE", "WAPE"]):
        ax.bar(labels, [r[metric] for r in test_results])
        ax.set_title(metric)
        ax.tick_params(axis="x", rotation=15)
    fig.suptitle("Test metrics (Tree models)")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "model_comparison.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(test_df["target_date"].values, y_test - rf_test_pred, label="RF residuals", alpha=0.5)
    ax.plot(test_df["target_date"].values, y_test - hgb_test_pred, label="HGB residuals", alpha=0.5)
    ax.axhline(0, color="k", linewidth=0.5)
    ax.set_title("Test residuals (actual - pred), tree models")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "residual_comparison.png", dpi=150)
    plt.close(fig)

    # Common-date comparison including Phase 7.2 linear models
    comparison = {"validation": {}, "test": {}, "notes": "Common dates = intersection of ML eligible dates with naive/SARIMA eligible dates per split."}
    # Load Phase 7.2 preds
    lin_val_preds = pd.read_csv(ML_DIR / "linear" / "predictions_validation.csv")
    lin_test_preds = pd.read_csv(ML_DIR / "linear" / "predictions_test.csv")
    for split_name, ml_df_split, rf_pred_arr, hgb_pred_arr, lin_preds_df in [
        ("validation", val_df, rf_val_pred, hgb_val_pred, lin_val_preds),
        ("test", test_df, rf_test_pred, hgb_test_pred, lin_test_preds),
    ]:
        naive_map = load_naive_preds(split_name)
        sarima_map = load_sarima_preds(split_name)
        ml_dates = set(ml_df_split["target_date"].tolist())
        common_dates = sorted(ml_dates & set(naive_map.keys()) & set(sarima_map.keys()))
        y_ml = []
        y_naive = []
        y_sarima = []
        for d in common_dates:
            row = ml_df_split[ml_df_split["target_date"] == d].iloc[0]
            y_ml.append(float(row["target_actual"]))
            y_naive.append(float(naive_map[d]))
            y_sarima.append(float(sarima_map[d]))
        # align tree preds
        date_to_rf = {ml_df_split.iloc[i]["target_date"]: float(rf_pred_arr[i]) for i in range(len(ml_df_split))}
        date_to_hgb = {ml_df_split.iloc[i]["target_date"]: float(hgb_pred_arr[i]) for i in range(len(ml_df_split))}
        y_rf = [date_to_rf[d] for d in common_dates]
        y_hgb = [date_to_hgb[d] for d in common_dates]
        # align linear preds
        lin_preds_df2 = lin_preds_df.copy()
        lin_preds_df2["target_date"] = pd.to_datetime(lin_preds_df2["target_date"]).dt.date
        lin_map = {r["target_date"]: r for _, r in lin_preds_df2.iterrows()}
        y_lr = [float(lin_map[d]["pred_lr"]) for d in common_dates]
        y_ridge = [float(lin_map[d]["pred_ridge_best"]) for d in common_dates]
        y_lasso = [float(lin_map[d]["pred_lasso_best"]) for d in common_dates]
        comp_metrics = {}
        comp_metrics["naive"] = compute_metrics_dict(y_ml, y_naive)
        comp_metrics["SARIMA_1_1_1_1_0_0_7"] = compute_metrics_dict(y_ml, y_sarima)
        comp_metrics["LinearRegression"] = compute_metrics_dict(y_ml, y_lr)
        comp_metrics["Ridge_best"] = compute_metrics_dict(y_ml, y_ridge)
        comp_metrics["Lasso_best"] = compute_metrics_dict(y_ml, y_lasso)
        comp_metrics["RandomForest_best"] = compute_metrics_dict(y_ml, y_rf)
        comp_metrics["HistGB_best"] = compute_metrics_dict(y_ml, y_hgb)
        comparison[split_name] = {"n_common_dates": len(common_dates), "metrics": comp_metrics}

    (OUT_DIR / "model_comparison.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    elapsed = time.time() - t0
    print(json.dumps({"elapsed_sec": round(elapsed, 2), "best_rf": str(best_rf_key), "best_hgb": str(best_hgb_key)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
