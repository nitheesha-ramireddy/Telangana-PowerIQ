#!/usr/bin/env python3
"""Phase 6.2: Moving-block bootstrap and HAC-DM for paired forecast comparisons."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sp_stats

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


def moving_block_bootstrap_mean_ci(d: np.ndarray, block_len: int, n_boot: int = 5000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    d = np.asarray(d, dtype=float)
    n = len(d)
    if n < 2 or block_len < 1:
        return {"mean": float(np.mean(d)) if n >= 1 else None, "ci_lo": None, "ci_hi": None, "n": n, "error": "insufficient data"}
    if block_len > n:
        block_len = n
    n_blocks = int(np.ceil(n / block_len))
    max_start = n - block_len
    if max_start < 0:
        max_start = 0
    boots = []
    for _ in range(n_boot):
        starts = rng.integers(0, max_start + 1, size=n_blocks)
        samples = []
        for s in starts:
            end = min(s + block_len, n)
            samples.extend(d[s:end])
        samples = np.array(samples[:n])
        boots.append(float(np.mean(samples)))
    boots = np.array(boots)
    return {
        "mean": float(np.mean(d)),
        "ci_lo": float(np.quantile(boots, 0.025)),
        "ci_hi": float(np.quantile(boots, 0.975)),
        "n": int(n),
        "block_len": int(block_len),
        "n_boot": int(n_boot),
        "seed": int(seed),
        "method": "non-circular moving block bootstrap (percentile 95% CI)",
    }


def hac_nw_variance_mean(g: np.ndarray, lag: int | None = None) -> dict:
    g = np.asarray(g, dtype=float)
    n = len(g)
    if n < 2:
        return {"nw_var_mean": None, "lag": lag, "error": "n<2"}
    gbar = float(np.mean(g))
    gm = g - gbar
    if lag is None:
        lag = int(np.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    lag = max(0, min(lag, n - 1))
    gamma0 = float(np.sum(gm * gm) / n)
    var_sum = gamma0
    for k in range(1, lag + 1):
        gamma_k = float(np.sum(gm[k:] * gm[:-k]) / n)
        w = 1.0 - k / (lag + 1.0)
        var_sum += 2.0 * w * gamma_k
    nw_var_mean = var_sum / n
    return {"nw_var_mean": float(nw_var_mean), "lag": int(lag), "gamma0": float(gamma0)}


def dm_test_absolute_errors(err_naive: list[float], err_model: list[float], lag: int | None = None) -> dict:
    e_n = np.asarray(err_naive, dtype=float)
    e_m = np.asarray(err_model, dtype=float)
    if len(e_n) != len(e_m) or len(e_n) < 2:
        return {"error": "length mismatch or insufficient data", "n": min(len(e_n), len(e_m))}
    g = np.abs(e_n) - np.abs(e_m)
    n = len(g)
    gbar = float(np.mean(g))
    hac = hac_nw_variance_mean(g, lag=lag)
    if hac.get("nw_var_mean") is None or hac["nw_var_mean"] <= 0:
        dm_stat = None
        pval = None
    else:
        dm_stat = gbar / np.sqrt(hac["nw_var_mean"])
        pval = float(2.0 * (1.0 - sp_stats.norm.cdf(abs(dm_stat))))
    return {
        "loss": "absolute_error",
        "n": n,
        "mean_g": gbar,
        "hac_lag": hac.get("lag"),
        "nw_var_mean": hac.get("nw_var_mean"),
        "dm_stat": float(dm_stat) if dm_stat is not None else None,
        "p_value": pval,
        "note": "H0: E[|e_naive|-|e_model|]=0; g_mean>0 favors model. Normal approx; HAC assumptions caution.",
    }


def main():
    results = {"notes": "Phase 6.2 robust inference; positive g_mean = |e_naive|-|e_model| favors model (absolute loss)."}
    for split in ["validation", "test"]:
        naive = load_naive_from_phase5(split)
        if split == "validation":
            arima = load_sarimax_csv(STAT_DIR / "sarimax_validation_ARIMA1_1_2.csv")
            sarima = load_sarimax_csv(STAT_DIR / "sarimax_validation_SARIMA1_1_11_0_0_7.csv")
        else:
            arima = load_sarimax_csv(STAT_DIR / "sarimax_test_ARIMA1_1_2.csv")
            sarima = load_sarimax_csv(STAT_DIR / "sarimax_test_SARIMA1_1_11_0_0_7.csv")
        common = sorted(set(naive.keys()) & set(arima.keys()) & set(sarima.keys()))
        e_naive = np.array([arima[d][0] - naive[d] for d in common])
        e_arima = np.array([arima[d][0] - arima[d][1] for d in common])
        e_sarima = np.array([arima[d][0] - sarima[d][1] for d in common])
        split_res = {"n_common": len(common), "mbb": {}, "dm": {}}
        block_lengths = [7, 14, 21]
        for bl in block_lengths:
            if bl > len(common):
                continue
            d_an = np.abs(e_naive) - np.abs(e_arima)
            d_sn = np.abs(e_naive) - np.abs(e_sarima)
            d_sa = np.abs(e_arima) - np.abs(e_sarima)
            split_res["mbb"][f"bl{bl}_ARIMA_vs_naive"] = moving_block_bootstrap_mean_ci(d_an, bl, n_boot=5000, seed=42)
            split_res["mbb"][f"bl{bl}_SARIMA_vs_naive"] = moving_block_bootstrap_mean_ci(d_sn, bl, n_boot=5000, seed=42)
            split_res["mbb"][f"bl{bl}_SARIMA_vs_ARIMA"] = moving_block_bootstrap_mean_ci(d_sa, bl, n_boot=5000, seed=42)
        split_res["dm"]["ARIMA_vs_naive"] = dm_test_absolute_errors(e_naive.tolist(), e_arima.tolist())
        split_res["dm"]["SARIMA_vs_naive"] = dm_test_absolute_errors(e_naive.tolist(), e_sarima.tolist())
        split_res["dm"]["SARIMA_vs_ARIMA"] = dm_test_absolute_errors(e_arima.tolist(), e_sarima.tolist())
        results[split] = split_res
        # write MBB CSV
        mbb_rows = []
        for key, v in split_res["mbb"].items():
            mbb_rows.append({"split": split, "comparison": key, **{k: v.get(k) for k in ["mean","ci_lo","ci_hi","n","block_len","n_boot","seed","method"]}})
        csv_path = OUT_DIR / "phase6_2_mbb_results.csv"
        write_header = not csv_path.exists()
        with csv_path.open("a" if csv_path.exists() and split == "test" else "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["split","comparison","mean","ci_lo","ci_hi","n","block_len","n_boot","seed","method"])
            if not (csv_path.exists() and split == "validation"):
                pass  # handle below
        # simpler: rewrite both
    # rewrite MBB CSV cleanly
    all_mbb = []
    for split in ["validation", "test"]:
        for key, v in results[split]["mbb"].items():
            all_mbb.append({"split": split, "comparison": key, **{k: v.get(k) for k in ["mean","ci_lo","ci_hi","n","block_len","n_boot","seed","method"]}})
    with (OUT_DIR / "phase6_2_mbb_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["split","comparison","mean","ci_lo","ci_hi","n","block_len","n_boot","seed","method"])
        w.writeheader()
        w.writerows(all_mbb)
    # DM CSV
    dm_rows = []
    for split in ["validation", "test"]:
        for comp, v in results[split]["dm"].items():
            dm_rows.append({"split": split, "comparison": comp, **v})
    with (OUT_DIR / "phase6_2_hac_dm_results.csv").open("w", newline="") as f:
        if dm_rows:
            w = csv.DictWriter(f, fieldnames=list(dm_rows[0].keys()))
            w.writeheader()
            w.writerows(dm_rows)
    (OUT_DIR / "phase6_2_robust_inference.json").write_text(json.dumps(results, indent=2, default=str))
    print(json.dumps({"ok": True}, indent=2))


if __name__ == "__main__":
    main()
