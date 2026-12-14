"""Minimal synthetic tests for Phase 7.2 linear ML helpers."""

from __future__ import annotations

import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, Ridge, Lasso


def test_linear_pipeline_fit_on_train_predict():
    rng = np.random.default_rng(0)
    X_train = rng.normal(size=(50, 3))
    y_train = X_train[:, 0] * 2.0 + 1.0
    X_test = rng.normal(size=(10, 3))
    pipe = Pipeline([("scaler", StandardScaler()), ("lr", LinearRegression())])
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    assert pred.shape == (10,)


def test_scaler_fit_only_on_train_means():
    rng = np.random.default_rng(1)
    X_train = rng.normal(loc=10.0, scale=2.0, size=(40, 2))
    y_train = np.ones(40)
    X_val = rng.normal(loc=100.0, scale=2.0, size=(5, 2))  # different distribution
    pipe = Pipeline([("scaler", StandardScaler()), ("lr", LinearRegression())])
    pipe.fit(X_train, y_train)
    # scaler mean_ should be close to train means, not val means
    assert abs(float(pipe.named_steps["scaler"].mean_[0]) - 10.0) < 2.0
    pred = pipe.predict(X_val)
    assert pred.shape == (5,)


def test_ridge_lasso_trainable():
    rng = np.random.default_rng(2)
    X_train = rng.normal(size=(30, 4))
    y_train = X_train.sum(axis=1)
    pipe_r = Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=1.0))])
    pipe_l = Pipeline([("scaler", StandardScaler()), ("lasso", Lasso(alpha=0.01, max_iter=5000))])
    pipe_r.fit(X_train, y_train)
    pipe_l.fit(X_train, y_train)
    assert pipe_r.predict(X_train[:2]).shape == (2,)
    assert pipe_l.predict(X_train[:2]).shape == (2,)
