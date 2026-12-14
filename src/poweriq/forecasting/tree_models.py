"""Tree-based ML forecasting helpers (no scaling required)."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor


def fit_predict_rf(
    X_train,
    y_train,
    X_eval,
    n_estimators: int = 200,
    max_depth: int | None = 10,
    min_samples_leaf: int = 5,
    max_features: float | str | None = 0.7,
    random_state: int = 42,
):
    model = RandomForestRegressor(
        n_estimators=n_estimators,
        max_depth=max_depth,
        min_samples_leaf=min_samples_leaf,
        max_features=max_features,
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    pred = model.predict(X_eval)
    return model, pred


def fit_predict_hgb(
    X_train,
    y_train,
    X_eval,
    learning_rate: float = 0.05,
    max_iter: int = 200,
    max_leaf_nodes: int = 15,
    min_samples_leaf: int = 20,
    l2_regularization: float = 0.0,
    random_state: int = 42,
):
    model = HistGradientBoostingRegressor(
        learning_rate=learning_rate,
        max_iter=max_iter,
        max_leaf_nodes=max_leaf_nodes,
        min_samples_leaf=min_samples_leaf,
        l2_regularization=l2_regularization,
        random_state=random_state,
    )
    model.fit(X_train, y_train)
    pred = model.predict(X_eval)
    return model, pred
