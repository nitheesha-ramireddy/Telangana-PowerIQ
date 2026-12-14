#!/usr/bin/env python3
"""Phase 8: Robust paired comparisons (MBB + HAC-DM) for Lasso vs Naive and Lasso vs SARIMA."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sp_stats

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


def dm_test(g: np.ndarray) -> dict:
    n = len(g)
    gbar = float(np.mean(g))
    hac = hac_nw_variance_mean(g)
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
        "note": "H0: E[d_t]=0 where d_t=|e_baseline|-|e_lasso|; g_mean>0 favors Lasso. Normal approx; HAC assumptions caution.",
    }


def main() -> int:
    summary = {"notes": "Phase 8 robustness: d_t = |e_baseline| - |e_lasso|, positive favors Lasso."}
    for split_name in ["validation", "test"]:
        lin = pd.read_csv(ML_DIR / "linear" / f"predictions_{split_name}.csv")
        lin["target_date"] = pd.to_datetime(lin["target_date"]).dt.date
        naive_map = load_naive_preds(split_name)
        sarima_map = load_sarima_preds(split_name)
        common_dates = sorted(set(lin["target_date"].tolist()) & set(naive_map.keys()) & set(sarima_map.keys()))
        # build errors
        e_naive = []
        e_sarima = []
        e_lasso = []
        for d in common_dates:
            row = lin[lin["target_date"] == d].iloc[0]
            a = float(row["actual"])
            e_naive.append(a - naive_map[d])
            e_sarima.append(a - sarima_map[d])
            e_lasso.append(a - float(row["pred_lasso_best"]))
        e_naive = np.array(e_naive)
        e_sarima = np.array(e_sarima)
        e_lasso = np.array(e_lasso)
        d_nv = np.abs(e_naive) - np.abs(e_lasso)  # favors lasso if >0
        d_sv = np.abs(e_sarima) - np.abs(e_lasso)
        # MBB
        mbb_nv_rows = []
        mbb_sv_rows = []
        for bl in [7, 14, 21]:
            if bl > len(d_nv):
                continue
            res_nv = moving_block_bootstrap_mean_ci(d_nv, bl, n_boot=5000, seed=42)
            res_sv = moving_block_bootstrap_mean_ci(d_sv, bl, n_boot=5000, seed=42)
            mbb_nv_rows.append({"split": split_name, "comparison": "Lasso_vs_Naive", **res_nv})
            mbb_sv_rows.append({"split": split_name, "comparison": "Lasso_vs_SARIMA", **res_sv})
        pd.DataFrame(mbb_nv_rows).to_csv(OUT_DIR / f"lasso_vs_naive_mbb_{split_name}.csv", index=False) if False else None
        # write combined per comparison
        # append to files
        # easier: collect all and write
        summary[split_name] = {"n_common": len(common_dates), "d_nv_mean": float(np.mean(d_nv)), "d_sv_mean": float(np.mean(d_sv))}

    # rewrite clean MBB files
    all_mbb_nv = []
    all_mbb_sv = []
    for split_name in ["validation", "test"]:
        lin = pd.read_csv(ML_DIR / "linear" / f"predictions_{split_name}.csv")
        lin["target_date"] = pd.to_datetime(lin["target_date"]).dt.date
        naive_map = load_naive_preds(split_name)
        sarima_map = load_sarima_preds(split_name)
        common_dates = sorted(set(lin["target_date"].tolist()) & set(naive_map.keys()) & set(sarima_map.keys()))
        e_naive = np.array([float(lin[lin["target_date"] == d].iloc[0]["actual"]) - naive_map[d] for d in common_dates])
        e_sarima = np.array([float(lin[lin["target_date"] == d].iloc[0]["actual"]) - sarima_map[d] for d in common_dates])
        e_lasso = np.array([float(lin[lin["target_date"] == d].iloc[0]["actual"]) - float(lin[lin["target_date"] == d].iloc[0]["pred_lasso_best"]) for d in common_dates])
        d_nv = np.abs(e_naive) - np.abs(e_lasso)
        d_sv = np.abs(e_sarima) - np.abs(e_lasso)
        for bl in [7, 14, 21]:
            if bl > len(d_nv):
                continue
            res_nv = moving_block_bootstrap_mean_ci(d_nv, bl, n_boot=5000, seed=42)
            res_sv = moving_block_bootstrap_mean_ci(d_sv, bl, n_boot=5000, seed=42)
            all_mbb_nv.append({"split": split_name, **res_nv})
            all_mbb_sv.append({"split": split_name, **res_sv})
    pd.DataFrame(all_mbb_nv).to_csv(OUT_DIR / "lasso_vs_naive_mbb.csv", index=False)
    pd.DataFrame(all_mbb_sv).to_csv(OUT_DIR / "lasso_vs_sarima_mbb.csv", index=False)

    # HAC-DM
    dm_rows_nv = []
    dm_rows_sv = []
    for split_name in ["validation", "test"]:
        lin = pd.read_csv(ML_DIR / "linear" / f"predictions_{split_name}.csv")
        lin["target_date"] = pd.to_datetime(lin["target_date"]).dt.date
        naive_map = load_naive_preds(split_name)
        sarima_map = load_sarima_preds(split_name)
        common_dates = sorted(set(lin["target_date"].tolist()) & set(naive_map.keys()) & set(sarima_map.keys()))
        e_naive = np.array([float(lin[lin["target_date"] == d].iloc[0]["actual"]) - naive_map[d] for d in common_dates])
        e_sarima = np.array([float(lin[lin["target_date"] == d].iloc[0]["actual"]) - sarima_map[d] for d in common_dates])
        e_lasso = np.array([float(lin[lin["target_date"] == d].iloc[0]["actual"]) - float(lin[lin["target_date"] == d].iloc[0]["pred_lasso_best"]) for d in common_dates])
        d_nv = np.abs(e_naive) - np.abs(e_lasso)
        d_sv = np.abs(e_sarima) - np.abs(e_lasso)
        dm_nv = dm_test(d_nv)
        dm_sv = dm_test(d_sv)
        dm_rows_nv.append({"split": split_name, **dm_nv})
        dm_rows_sv.append({"split": split_name, **dm_sv})
    pd.DataFrame(dm_rows_nv).to_csv(OUT_DIR / "lasso_vs_naive_hac_dm.csv", index=False)
    pd.DataFrame(dm_rows_sv).to_csv(OUT_DIR / "lasso_vs_sarima_hac_dm.csv", index=False)

    (OUT_DIR / "robustness_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "out": str(OUT_DIR)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
