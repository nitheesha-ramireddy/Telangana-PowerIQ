"""Minimal synthetic tests for Phase 7.3 tree models."""

from __future__ import annotations

import numpy as np

from poweriq.forecasting.tree_models import fit_predict_hgb, fit_predict_rf


def test_rf_fit_predict_deterministic():
    rng = np.random.default_rng(0)
    X_train = rng.normal(size=(80, 5))
    y_train = X_train[:, 0] * 3.0 + 1.0
    X_eval = rng.normal(size=(10, 5))
    m1, p1 = fit_predict_rf(X_train, y_train, X_eval, n_estimators=50, max_depth=5, random_state=42)
    m2, p2 = fit_predict_rf(X_train, y_train, X_eval, n_estimators=50, max_depth=5, random_state=42)
    assert p1.shape == (10,)
    np.testing.assert_allclose(p1, p2)


def test_hgb_fit_predict_deterministic():
    rng = np.random.default_rng(1)
    X_train = rng.normal(size=(80, 5))
    y_train = X_train[:, 0] * 2.0 - 0.5
    X_eval = rng.normal(size=(10, 5))
    m1, p1 = fit_predict_hgb(X_train, y_train, X_eval, max_iter=50, random_state=42)
    m2, p2 = fit_predict_hgb(X_train, y_train, X_eval, max_iter=50, random_state=42)
    assert p1.shape == (10,)
    np.testing.assert_allclose(p1, p2)


def test_tree_models_basic_shapes():
    rng = np.random.default_rng(2)
    X_train = rng.normal(size=(30, 4))
    y_train = rng.normal(size=30)
    X_eval = rng.normal(size=(5, 4))
    _, prf = fit_predict_rf(X_train, y_train, X_eval, n_estimators=10, random_state=0)
    _, phgb = fit_predict_hgb(X_train, y_train, X_eval, max_iter=10, random_state=0)
    assert prf.shape == (5,)
    assert phgb.shape == (5,)
