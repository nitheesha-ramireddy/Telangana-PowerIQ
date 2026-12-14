#!/usr/bin/env python3
"""Phase 8: Lasso alpha sensitivity around Phase 7.2 choice."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import Lasso
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from poweriq.forecasting.metrics import compute_all_metrics
from poweriq.forecasting.ml_models import FEATURE_COLS_DEFAULT, load_ml_feature_dataset


ROOT = Path(__file__).resolve().parents[1]
ML_DIR = ROOT / "reports" / "forecasting" / "ml"
OUT_DIR = ML_DIR / "robustness"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def metrics_dict(y_true, y_pred):
    m = compute_all_metrics(list(y_true), list(y_pred))
    return {"MAE": m["MAE"].value, "RMSE": m["RMSE"].value, "WAPE": m["WAPE"].value, "n": m["MAE"].n}


def main() -> int:
    df = load_ml_feature_dataset(ML_DIR / "feature_dataset.csv")
    df_elig = df[df["eligible"] == True].copy()  # noqa: E712
    train_df = df_elig[df_elig["split"] == "train"].sort_values("target_date").reset_index(drop=True)
    val_df = df_elig[df_elig["split"] == "validation"].sort_values("target_date").reset_index(drop=True)
    test_df = df_elig[df_elig["split"] == "test"].sort_values("target_date").reset_index(drop=True)

    X_train = train_df[FEATURE_COLS_DEFAULT].values
    y_train = train_df["target_actual"].values.astype(float)
    X_val = val_df[FEATURE_COLS_DEFAULT].values
    y_val = val_df["target_actual"].values.astype(float)
    X_test = test_df[FEATURE_COLS_DEFAULT].values
    y_test = test_df["target_actual"].values.astype(float)

    alphas = [0.0001, 0.0005, 0.001, 0.005, 0.01, 0.05, 0.1, 1.0, 10.0]
    rows = []
    for a in alphas:
        pipe = Pipeline([("scaler", StandardScaler()), ("lasso", Lasso(alpha=a, random_state=42, max_iter=20000))])
        pipe.fit(X_train, y_train)
        vp = pipe.predict(X_val)
        mv = metrics_dict(y_val, vp)
        n_nz = int(np.sum(np.abs(pipe.named_steps["lasso"].coef_) > 1e-12))
        rows.append({"alpha": a, "split": "validation", **mv, "n_nonzero_coefs": n_nz})

    # select best by val MAE
    best = min(rows, key=lambda r: r["MAE"])
    best_alpha = best["alpha"]
    # refit best and eval on test
    pipe_best = Pipeline([("scaler", StandardScaler()), ("lasso", Lasso(alpha=best_alpha, random_state=42, max_iter=20000))])
    pipe_best.fit(X_train, y_train)
    tp = pipe_best.predict(X_test)
    mt = metrics_dict(y_test, tp)
    n_nz_test = int(np.sum(np.abs(pipe_best.named_steps["lasso"].coef_) > 1e-12))
    rows.append({"alpha": best_alpha, "split": "test", "MAE": mt["MAE"], "RMSE": mt["RMSE"], "WAPE": mt["WAPE"], "n": mt["n"], "n_nonzero_coefs": n_nz_test})

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_DIR / "lasso_alpha_sensitivity.csv", index=False)

    # plot
    val_dfp = out_df[out_df["split"] == "validation"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.semilogx(val_dfp["alpha"], val_dfp["MAE"], marker="o")
    ax.set_xlabel("alpha (log scale)")
    ax.set_ylabel("Validation MAE (MU)")
    ax.set_title("Lasso alpha sensitivity (validation MAE)")
    ax.axvline(0.001, color="red", linestyle="--", label="Phase 7.2 choice (0.001)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "lasso_alpha_sensitivity.png", dpi=150)
    plt.close(fig)

    print(json.dumps({"best_alpha_val": best_alpha, "val_best_mae": best["MAE"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
