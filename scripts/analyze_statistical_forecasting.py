#!/usr/bin/env python3
"""Phase 6.1: Compute diagnostic analyses from existing forecast outputs (no refitting)."""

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
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf

ROOT = Path(__file__).resolve().parents[1]
STAT_DIR = ROOT / "reports" / "forecasting" / "statistical"
OUT_DIR = STAT_DIR / "diagnostics"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_naive_from_phase5(split: str) -> dict[date, float]:
    path = ROOT / "reports" / "forecasting" / f"forecast_table_{split}.csv"
    out: dict[date, float] = {}
    with path.open() as f:
        r = csv.DictReader(f)
        for row in r:
            if row["method"] != "naive":
                continue
            if row["eligible"] != "True":
                continue
            if not row["predicted_value"]:
                continue
            out[date.fromisoformat(row["forecast_date"])] = float(row["predicted_value"])
    return out


def load_sarimax_csv(path: Path) -> dict[date, tuple[float, float]]:
    out: dict[date, tuple[float, float]] = {}
    with path.open() as f:
        r = csv.DictReader(f)
        for row in r:
            if row.get("eligible") != "True":
                continue
            if not row.get("actual_value") or not row.get("predicted_value"):
                continue
            out[date.fromisoformat(row["forecast_date"])] = (float(row["actual_value"]), float(row["predicted_value"]))
    return out


def error_stats(errors: list[float], actuals: list[float] | None = None) -> dict:
    if not errors:
        return {"n": 0}
    arr = np.array(errors, dtype=float)
    abs_arr = np.abs(arr)
    wape = float(np.sum(abs_arr) / np.sum(np.abs(np.array(actuals)))) if actuals and np.sum(np.abs(np.array(actuals))) > 0 else None
    return {
        "n": int(len(arr)),
        "mean_error": float(np.mean(arr)),
        "median_error": float(np.median(arr)),
        "std_error": float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0,
        "var_error": float(np.var(arr, ddof=1)) if len(arr) > 1 else 0.0,
        "q05": float(np.quantile(arr, 0.05)),
        "q25": float(np.quantile(arr, 0.25)),
        "q50": float(np.quantile(arr, 0.50)),
        "q75": float(np.quantile(arr, 0.75)),
        "q95": float(np.quantile(arr, 0.95)),
        "mae": float(np.mean(abs_arr)),
        "rmse": float(np.sqrt(np.mean(arr**2))),
        "wape": wape,
        "pct_pos_error": float(np.mean(arr > 0) * 100.0),
        "pct_neg_error": float(np.mean(arr < 0) * 100.0),
        "pct_zero_error": float(np.mean(arr == 0) * 100.0),
    }
def paired_bootstrap_mean_diff(d: np.ndarray, n_boot: int = 2000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    n = len(d)
    if n < 2:
        return {"mean": float(np.mean(d)) if n == 1 else None, "ci_lo": None, "ci_hi": None, "n": n}
    boots = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        boots.append(float(np.mean(d[idx])))
    boots = np.array(boots)
    return {
        "mean": float(np.mean(d)),
        "ci_lo": float(np.quantile(boots, 0.025)),
        "ci_hi": float(np.quantile(boots, 0.975)),
        "n": int(n),
        "n_boot": n_boot,
        "seed": seed,
        "note": "IID bootstrap over paired forecast dates (ignores some serial dependence); interpret cautiously.",
    }


def analyze_split(split: str, sarimax_files: dict[str, Path]) -> dict:
    naive_pred = load_naive_from_phase5(split)
    results = {"split": split, "models": {}}
    # load model preds
    model_preds: dict[str, dict[date, tuple[float, float]]] = {}
    for name, p in sarimax_files.items():
        model_preds[name] = load_sarimax_csv(p)
    # common dates: intersection of naive and all selected models that have actuals
    common = set(naive_pred.keys())
    for name, mp in model_preds.items():
        common &= set(mp.keys())
    common = sorted(common)
    # also need actuals (from any model file)
    actuals_map = {}
    if model_preds:
        first = next(iter(model_preds.values()))
        for d in common:
            actuals_map[d] = first[d][0]
    # compute per model
    series_for_plots = {}
    for model_name in ["naive"] + list(model_preds.keys()):
        errs = []
        acts = []
        dates_list = []
        for d in common:
            if model_name == "naive":
                # need actual
                if d not in actuals_map:
                    continue
                pred = naive_pred[d]
                act = actuals_map[d]
            else:
                act, pred = model_preds[model_name][d]
            errs.append(act - pred)
            acts.append(act)
            dates_list.append(d)
        st = error_stats(errs, acts)
        # Ljung-Box on errors (up to lag 14 or n/5)
        lb = None
        if len(errs) >= 20:
            try:
                lb_res = acorr_ljungbox(np.array(errs), lags=[7, 14], return_df=True)
                lb = {f"lag{int(r.name)}": {"lb_stat": float(r['lb_stat']), "pvalue": float(r['lb_pvalue'])} for _, r in lb_res.iterrows()}
            except Exception as e:
                lb = {"error": str(e)[:200]}
        results["models"][model_name] = {"stats": st, "ljung_box": lb, "n_common": len(dates_list)}
        series_for_plots[model_name] = (dates_list, np.array(errs), np.array(acts), np.array([naive_pred[d] if model_name != 'naive' else None for d in dates_list], dtype=object))
    # paired: naive vs each model
    paired = {}
    for model_name in model_preds.keys():
        dlist = []
        for d in common:
            act = actuals_map[d]
            e_naive = act - naive_pred[d]
            _, pred_m = model_preds[model_name][d]
            e_m = act - pred_m
            # loss diff: |e_naive| - |e_m| positive favors model
            dlist.append(abs(e_naive) - abs(e_m))
        paired[model_name] = paired_bootstrap_mean_diff(np.array(dlist), n_boot=2000, seed=123)
    results["paired_vs_naive"] = paired
    results["common_n"] = len(common)
    results["common_start"] = common[0].isoformat() if common else None
    results["common_end"] = common[-1].isoformat() if common else None
    return results

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Validation
    val_sarimax = {
        "ARIMA(1,1,2)": STAT_DIR / "sarimax_validation_ARIMA1_1_2.csv",
        "SARIMA(1,1,1)(1,0,0,7)": STAT_DIR / "sarimax_validation_SARIMA1_1_11_0_0_7.csv",
    }
    val_res = analyze_split("validation", val_sarimax)
    # Test
    test_sarimax = {
        "ARIMA(1,1,2)": STAT_DIR / "sarimax_test_ARIMA1_1_2.csv",
        "SARIMA(1,1,1)(1,0,0,7)": STAT_DIR / "sarimax_test_SARIMA1_1_11_0_0_7.csv",
    }
    test_res = analyze_split("test", test_sarimax)
    out = {"validation": val_res, "test": test_res}
    (OUT_DIR / "phase6_1_diagnostics.json").write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps({"out": str(OUT_DIR / 'phase6_1_diagnostics.json')}, indent=2))


if __name__ == "__main__":
    main()
