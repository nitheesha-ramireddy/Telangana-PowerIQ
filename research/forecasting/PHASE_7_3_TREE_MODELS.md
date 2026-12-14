# Phase 7.3 — Tree-Based Forecasting (Random Forest, HistGradientBoosting)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** Implemented and evaluated on leakage-safe ML feature dataset (Phase 7.1). No test-based tuning. No DB/schema changes.

## 1. Experimental setup
- Dataset: `reports/forecasting/ml/feature_dataset.csv` (eligible rows only).
- Splits (by `target_date`): train 2020-01-01–2023-12-31 (1375), validation 2024-01-01–2025-12-31 (731), test 2026-01-01–2026-12-10 (344).
- Features: same 27 columns as Phase 7.2 (lags, rolling means/stds, calendar cyclical/flags, `time_index`). Target `energy_met` (MU), one-day-ahead.
- No feature scaling for tree models (not required). No imputation. No random shuffles. Fixed seeds (`random_state=42`) where applicable.
- Code: `src/poweriq/forecasting/tree_models.py`, runner `scripts/run_tree_forecasting.py`, outputs in `reports/forecasting/ml/tree/`.

## 2. Models and hyperparameter search (validation MAE)
**RandomForestRegressor** grid (72 configs): `n_estimators ∈ {100,200,300}`, `max_depth ∈ {5,10,15,None}`, `min_samples_leaf ∈ {2,5,10}`, `max_features ∈ {0.7,1.0}`.  
**Best (val MAE):** `n_estimators=200, max_depth=10, min_samples_leaf=5, max_features=1.0` (val MAE 8.778 MU).

**HistGradientBoostingRegressor** grid (48 configs): `learning_rate ∈ {0.03,0.05,0.1}`, `max_iter ∈ {100,200}`, `max_leaf_nodes ∈ {7,15}`, `min_samples_leaf ∈ {10,20}`, `l2_regularization ∈ {0.0,1.0}`.  
**Best (val MAE):** `learning_rate=0.03, max_iter=200, max_leaf_nodes=15, min_samples_leaf=10, l2_regularization=0.0` (val MAE 8.465 MU).

All evaluated configs recorded in `hyperparameter_results.csv`. No search space reductions applied.

## 3. Validation results (ML eligible dates)
From `validation_results.csv`:
- RandomForest_best: MAE 8.778, RMSE 12.469, WAPE 3.677% (n=731)
- HistGB_best: MAE 8.465, RMSE 12.326, WAPE 3.546% (n=731)

## 4. Test results (ML eligible dates)
From `test_results.csv`:
- RandomForest_best: MAE 15.259, RMSE 20.570, WAPE 5.540% (n=344)
- HistGB_best: MAE 17.367, RMSE 23.386, WAPE 6.305% (n=344)

## 5. Common-date comparison (vs Naive, SARIMA, Phase 7.2 linear)
From `model_comparison.json` (intersection of ML eligible dates with naive/SARIMA eligible dates per split; n_common 731/344):

**Validation:** Naive 7.330/10.492/3.071; SARIMA(1,1,1)(1,0,0,7) 6.860/9.986/2.874; LR 6.083/8.991/2.548; Ridge_best 5.980/8.968/2.505; Lasso_best 5.970/8.967/2.501; RF_best 8.778/12.469/3.677; HGB_best 8.465/12.326/3.546.

**Test:** Naive 7.869/10.795/2.857; SARIMA 7.624/10.726/2.768; LR 6.911/9.936/2.509; Ridge_best 6.758/9.826/2.454; Lasso_best 6.744/9.819/2.448; RF_best 15.259/20.570/5.540; HGB_best 17.367/23.386/6.305.

Tree models underperformed baselines and linear models on this dataset/split protocol in this run (especially on test), suggesting overfitting risk or mismatch between tree inductive bias and this feature set without further regularization/tuning strategy changes.

## 6. Feature importance (Random Forest) and interpretation limits
- `random_forest_feature_importance.csv` (top by impurity importance): `lag_1` dominates (~0.97), followed by small contributions from other lags/calendar/rolling features. This reflects high short-term autocorrelation in the series but **impurity-based importance is biased** toward high-cardinality/noisy splits in general and can be unstable; it does **not** imply causality.
- **HistGradientBoostingRegressor (this sklearn version):** does not expose a standard `feature_importances_` attribute in the checked environment; no importance values were fabricated. Interpretation for HGB is limited to prediction behavior in this experiment.

## 7. Runtime and hardware observations
- Tree grid run (`scripts/run_tree_forecasting.py`) completed in **~68 seconds** on the development machine (CPU). Grids were as specified (no reductions). RF used `n_jobs=-1`.

## 8. Artifacts
- `reports/forecasting/ml/tree/validation_results.csv`, `test_results.csv`, `hyperparameter_results.csv`, `model_comparison.json`
- `predictions_validation.csv`, `predictions_test.csv`
- `random_forest_feature_importance.csv`
- `actual_vs_predicted.png`, `model_comparison.png`, `residual_comparison.png`

## 9. Limitations
- Tree ensembles on this small tabular daily series with strong lag-1 structure can overfit; validation-selected configs still generalized poorly to test here.
- No exogenous/weather features; results are dataset-limited.
- HGB feature importance not available from the estimator API used.

## 10. Reproducibility
```bash
PYTHONPATH=src .venv/bin/python scripts/run_tree_forecasting.py
PYTHONPATH=src .venv/bin/python -m pytest -v
git diff --check
```