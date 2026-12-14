#!/usr/bin/env python3
"""Phase 7.2: Linear/Ridge/Lasso forecasting using leakage-safe ML feature dataset."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from poweriq.forecasting.metrics import compute_all_metrics
from poweriq.forecasting.ml_models import (
    FEATURE_COLS_DEFAULT,
    load_ml_feature_dataset,
)


ROOT = Path(__file__).resolve().parents[1]
ML_DIR = ROOT / "reports" / "forecasting" / "ml"
OUT_DIR = ML_DIR / "linear"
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

    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LinearRegression, Ridge, Lasso

    # Linear
    lr_pipe = Pipeline([("scaler", StandardScaler()), ("lr", LinearRegression())])
    lr_pipe.fit(X_train, y_train)
    val_pred_lr = lr_pipe.predict(X_val)
    test_pred_lr = lr_pipe.predict(X_test)

    # Ridge/Lasso grids
    alphas = [0.001, 0.01, 0.1, 1.0, 10.0, 100.0]
    hp_rows = []
    ridge_models = {}
    lasso_models = {}
    for a in alphas:
        rp = Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=a, random_state=42))])
        rp.fit(X_train, y_train)
        vp = rp.predict(X_val)
        ridge_models[a] = (rp, vp)
        mval = compute_metrics_dict(y_val.tolist(), vp.tolist())
        hp_rows.append({"model": "Ridge", "alpha": a, "split": "validation", **mval})
        lp = Pipeline([("scaler", StandardScaler()), ("lasso", Lasso(alpha=a, random_state=42, max_iter=10000))])
        lp.fit(X_train, y_train)
        vp2 = lp.predict(X_val)
        lasso_models[a] = (lp, vp2)
        mval2 = compute_metrics_dict(y_val.tolist(), vp2.tolist())
        n_nonzero = int(np.sum(np.abs(lp.named_steps["lasso"].coef_) > 1e-12))
        hp_rows.append({"model": "Lasso", "alpha": a, "split": "validation", **mval2, "n_nonzero_coefs": n_nonzero})

    ridge_best_a = min(alphas, key=lambda a: compute_metrics_dict(y_val.tolist(), ridge_models[a][1].tolist())["MAE"])
    lasso_best_a = min(alphas, key=lambda a: compute_metrics_dict(y_val.tolist(), lasso_models[a][1].tolist())["MAE"])

    val_results = []
    val_results.append({"model": "LinearRegression", "alpha": "", **compute_metrics_dict(y_val.tolist(), val_pred_lr.tolist())})
    rp_best, vp_best = ridge_models[ridge_best_a]
    val_results.append({"model": "Ridge", "alpha": ridge_best_a, **compute_metrics_dict(y_val.tolist(), vp_best.tolist())})
    lp_best, vp2_best = lasso_models[lasso_best_a]
    n_nz = int(np.sum(np.abs(lp_best.named_steps["lasso"].coef_) > 1e-12))
    val_results.append({"model": "Lasso", "alpha": lasso_best_a, **compute_metrics_dict(y_val.tolist(), vp2_best.tolist()), "n_nonzero_coefs": n_nz})

    test_pred_ridge_best = rp_best.predict(X_test)
    test_pred_lasso_best = lp_best.predict(X_test)

    test_results = []
    test_results.append({"model": "LinearRegression", "alpha": "", **compute_metrics_dict(y_test.tolist(), test_pred_lr.tolist())})
    test_results.append({"model": "Ridge", "alpha": ridge_best_a, **compute_metrics_dict(y_test.tolist(), test_pred_ridge_best.tolist())})
    test_results.append({"model": "Lasso", "alpha": lasso_best_a, **compute_metrics_dict(y_test.tolist(), test_pred_lasso_best.tolist()), "n_nonzero_coefs": n_nz})

    # Save predictions
    pred_val_rows = []
    for i, r in val_df.iterrows():
        pred_val_rows.append({
            "target_date": r["target_date"].isoformat(),
            "forecast_origin_date": r["forecast_origin_date"].isoformat(),
            "actual": float(r["target_actual"]),
            "pred_lr": float(val_pred_lr[i]),
            "pred_ridge_best": float(vp_best[i]),
            "pred_lasso_best": float(vp2_best[i]),
        })
    pd.DataFrame(pred_val_rows).to_csv(OUT_DIR / "predictions_validation.csv", index=False)

    pred_test_rows = []
    for i, r in test_df.iterrows():
        pred_test_rows.append({
            "target_date": r["target_date"].isoformat(),
            "forecast_origin_date": r["forecast_origin_date"].isoformat(),
            "actual": float(r["target_actual"]),
            "pred_lr": float(test_pred_lr[i]),
            "pred_ridge_best": float(test_pred_ridge_best[i]),
            "pred_lasso_best": float(test_pred_lasso_best[i]),
        })
    pd.DataFrame(pred_test_rows).to_csv(OUT_DIR / "predictions_test.csv", index=False)

    # Coefficients
    coef_rows = []
    lr_coefs = lr_pipe.named_steps["lr"].coef_
    for j, fn in enumerate(feature_cols):
        coef_rows.append({"model": "LinearRegression", "alpha": "", "feature": fn, "coef": float(lr_coefs[j])})
    ridge_coefs = rp_best.named_steps["ridge"].coef_
    for j, fn in enumerate(feature_cols):
        coef_rows.append({"model": "Ridge", "alpha": ridge_best_a, "feature": fn, "coef": float(ridge_coefs[j])})
    lasso_coefs = lp_best.named_steps["lasso"].coef_
    for j, fn in enumerate(feature_cols):
        coef_rows.append({"model": "Lasso", "alpha": lasso_best_a, "feature": fn, "coef": float(lasso_coefs[j])})
    pd.DataFrame(coef_rows).to_csv(OUT_DIR / "model_coefficients.csv", index=False)

    pd.DataFrame(val_results).to_csv(OUT_DIR / "validation_results.csv", index=False)
    pd.DataFrame(test_results).to_csv(OUT_DIR / "test_results.csv", index=False)
    pd.DataFrame(hp_rows).to_csv(OUT_DIR / "hyperparameter_results.csv", index=False)

    # Plots
    # actual_vs_predicted (test, best model = Lasso by val MAE typically)
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(test_df["target_date"].values, y_test, label="Actual", alpha=0.8)
    ax.plot(test_df["target_date"].values, test_pred_lasso_best, label="Lasso (best)", alpha=0.8)
    ax.set_title("Test: Actual vs Lasso (best) predictions")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "actual_vs_predicted.png", dpi=150)
    plt.close(fig)

    # model_comparison bar (test MAE/RMSE/WAPE for ML models)
    comp_df = pd.DataFrame(test_results)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, metric in zip(axes, ["MAE", "RMSE", "WAPE"]):
        ax.bar(comp_df["model"] + "\n" + comp_df["alpha"].astype(str), comp_df[metric])
        ax.set_title(metric)
        ax.tick_params(axis="x", rotation=20)
    fig.suptitle("Test metrics (ML models)")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "model_comparison.png", dpi=150)
    plt.close(fig)

    # residual_comparison (test residuals)
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(test_df["target_date"].values, y_test - test_pred_lr, label="LR residuals", alpha=0.5)
    ax.plot(test_df["target_date"].values, y_test - test_pred_ridge_best, label="Ridge best residuals", alpha=0.5)
    ax.plot(test_df["target_date"].values, y_test - test_pred_lasso_best, label="Lasso best residuals", alpha=0.5)
    ax.axhline(0, color="k", linewidth=0.5)
    ax.set_title("Test residuals (actual - pred)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "residual_comparison.png", dpi=150)
    plt.close(fig)

    # Baseline comparison on common ML dates
    comparison = {"validation": {}, "test": {}, "notes": "Metrics computed on intersection of ML eligible dates with naive/SARIMA eligible dates for that split."}
    for split_name, ml_df_split, ml_preds_dict in [
        ("validation", val_df, {"LinearRegression": val_pred_lr, "Ridge_best": vp_best, "Lasso_best": vp2_best}),
        ("test", test_df, {"LinearRegression": test_pred_lr, "Ridge_best": test_pred_ridge_best, "Lasso_best": test_pred_lasso_best}),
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
        comp_metrics = {}
        for model_name, preds_arr in ml_preds_dict.items():
            date_to_pred = {ml_df_split.iloc[i]["target_date"]: float(preds_arr[i]) for i in range(len(ml_df_split))}
            y_mlp = [date_to_pred[d] for d in common_dates]
            comp_metrics[model_name] = compute_metrics_dict(y_ml, y_mlp)
        comp_metrics["naive"] = compute_metrics_dict(y_ml, y_naive)
        comp_metrics["SARIMA_1_1_1_1_0_0_7"] = compute_metrics_dict(y_ml, y_sarima)
        comparison[split_name] = {"n_common_dates": len(common_dates), "metrics": comp_metrics}

    (OUT_DIR / "model_comparison.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    print(json.dumps({"out_dir": str(OUT_DIR), "ridge_best_alpha": ridge_best_a, "lasso_best_alpha": lasso_best_a}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
