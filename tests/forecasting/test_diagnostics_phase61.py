"""Minimal tests for Phase 6.1 diagnostic logic (synthetic)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

# Allow importing from scripts
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.analyze_statistical_forecasting import error_stats, paired_bootstrap_mean_diff


def test_error_sign_convention():
    errors = [10.0 - 8.0, 5.0 - 7.0]
    st = error_stats(errors, [10.0, 5.0])
    assert st["mean_error"] == 0.0
    assert st["mae"] == 2.0


def test_paired_bootstrap_reproducible():
    d = np.array([1.0, 2.0, 3.0, 4.0])
    r1 = paired_bootstrap_mean_diff(d, n_boot=100, seed=42)
    r2 = paired_bootstrap_mean_diff(d, n_boot=100, seed=42)
    assert r1["mean"] == r2["mean"]
    assert r1["ci_lo"] == r2["ci_lo"]
    assert r1["ci_hi"] == r2["ci_hi"]
