"""Phase 8 robustness/pipeline tests (synthetic)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from scripts.run_phase8_robustness import moving_block_bootstrap_mean_ci, hac_nw_variance_mean, dm_test
from scripts.predict_with_final_lasso import predict_from_dict


def test_mbb_reproducible():
    rng = np.random.default_rng(123)
    d = rng.normal(size=200)
    r1 = moving_block_bootstrap_mean_ci(d, block_len=7, n_boot=500, seed=42)
    r2 = moving_block_bootstrap_mean_ci(d, block_len=7, n_boot=500, seed=42)
    assert r1["ci_lo"] == r2["ci_lo"]
    assert r1["ci_hi"] == r2["ci_hi"]


def test_mbb_ci_order():
    rng = np.random.default_rng(0)
    d = rng.normal(size=100)
    r = moving_block_bootstrap_mean_ci(d, block_len=14, n_boot=200, seed=1)
    assert r["ci_lo"] <= r["mean"] <= r["ci_hi"]


def test_hac_dm_outputs_valid():
    rng = np.random.default_rng(5)
    g = rng.normal(loc=0.5, scale=1.0, size=300)  # favors positive mean
    out = dm_test(g)
    assert out["n"] == 300
    assert out["dm_stat"] is not None
    assert out["p_value"] is not None
    assert 0.0 <= out["p_value"] <= 1.0


def test_predict_rejects_missing_features():
    # Load meta to know required keys
    meta_path = Path(__file__).resolve().parents[2] / "models" / "forecasting" / "lasso_energy_met_pipeline_metadata.json"
    meta = json.loads(meta_path.read_text())
    cols = meta["feature_columns_in_order"]
    bad = {c: 0.0 for c in cols[:-1]}  # missing last
    with pytest.raises(ValueError):
        predict_from_dict(bad)
