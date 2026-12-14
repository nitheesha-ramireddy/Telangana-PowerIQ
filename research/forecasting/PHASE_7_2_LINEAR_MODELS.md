# Phase 7.2 — Linear, Ridge, and Lasso Forecasting (energy_met, MU)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** Implemented and evaluated using leakage-safe ML feature dataset from Phase 7.1. No model tuning on test. No DB/schema changes.

## 1. Data and splits (from Phase 7.1)
- Dataset: `reports/forecasting/ml/feature_dataset.csv` (eligible rows only for modeling).
- Splits (by `target_date`): train 2020-01-01–2023-12-31 (1375 eligible), validation 2024-01-01–2025-12-31 (731), test 2026-01-01–2026-12-10 (344).
- Features (27): lags `lag_1,lag_2,lag_3,lag_7,lag_14,lag_21,lag_28`; rolling means `rolling_mean_3,7,14,28`; rolling stds `rolling_std_7,14`; calendar `dow,dow_sin,dow_cos,dom,month,month_sin,month_cos,quarter,doy,doy_sin,doy_cos,is_weekend`; trend `time_index`. Target `target_actual` (MU).

## 2. Preprocessing
- Implemented via scikit-learn `Pipeline(StandardScaler(), estimator)` (see `src/poweriq/forecasting/ml_models.py`, runner `scripts/run_linear_forecasting.py`).
- **Scaler fit on training data only**; applied to validation and test using the fitted scaler (no refit on val/test).
- All feature columns standardized (including cyclical sin/cos and integers encoded as numeric). Target not scaled.
- Feature names preserved in coefficient outputs (`reports/forecasting/ml/linear/model_coefficients.csv`).

## 3. Models
- **Linear Regression** (unregularized reference).
- **Ridge Regression** (L2), alphas tested: `[0.001, 0.01, 0.1, 1.0, 10.0, 100.0]`, selected by validation MAE → **best alpha = 0.1**.
- **Lasso Regression** (L1), same alpha grid, selected by validation MAE → **best alpha = 0.001** (24 non-zero coefficients at best alpha in this run).

Hyperparameter sweep results (validation): see `reports/forecasting/ml/linear/hyperparameter_results.csv`.

## 4. Validation results (ML feature-dataset dates)
From `validation_results.csv` (n=731):
- LinearRegression: MAE 6.083 MU, RMSE 8.991 MU, WAPE 2.548%
- Ridge (α=0.1): MAE 5.980 MU, RMSE 8.968 MU, WAPE 2.505%
- Lasso (α=0.001): MAE 5.970 MU, RMSE 8.967 MU, WAPE 2.501% (24/27 non-zero)

## 5. Test results (ML feature-dataset dates)
From `test_results.csv` (n=344):
- LinearRegression: MAE 6.911 MU, RMSE 9.936 MU, WAPE 2.509%
- Ridge (α=0.1): MAE 6.758 MU, RMSE 9.826 MU, WAPE 2.454%
- Lasso (α=0.001): MAE 6.744 MU, RMSE 9.819 MU, WAPE 2.448% (24/27 non-zero)

## 6. Comparison vs Naive and SARIMA (same common dates)
Computed on intersection of ML eligible dates with naive/SARIMA eligible dates (`model_comparison.json`). Common dates: validation n=731, test n=344.

**Validation (common dates):**
- LinearRegression: MAE 6.083, RMSE 8.991, WAPE 2.548%
- Ridge (best): MAE 5.980, RMSE 8.968, WAPE 2.505%
- Lasso (best): MAE 5.970, RMSE 8.967, WAPE 2.501%
- naive: MAE 7.330, RMSE 10.492, WAPE 3.071%
- SARIMA(1,1,1)(1,0,0,7): MAE 6.860, RMSE 9.986, WAPE 2.874%

**Test (common dates):**
- LinearRegression: MAE 6.911, RMSE 9.936, WAPE 2.509%
- Ridge (best): MAE 6.758, RMSE 9.826, WAPE 2.454%
- Lasso (best): MAE 6.744, RMSE 9.819, WAPE 2.448%
- naive: MAE 7.869, RMSE 10.795, WAPE 2.857%
- SARIMA(1,1,1)(1,0,0,7): MAE 7.624, RMSE 10.726, WAPE 2.768%

On these common ML-eval dates, all three ML models outperform naive and SARIMA in validation and test by MAE/RMSE/WAPE in this run.

## 7. Feature interpretation (cautions)
- Coefficients are in standardized-feature space (after `StandardScaler` fit on train). Magnitude comparisons are more meaningful than raw unscaled units, but **coefficients do not imply causality**. See `model_coefficients.csv`.
- Lasso (α=0.001) kept 24 of 27 features non-zero in this run (small regularization). Strongest drivers should be read alongside scaling and multicollinearity (lags/rolling features are correlated by design).

## 8. Artifacts
- `reports/forecasting/ml/linear/validation_results.csv`
- `reports/forecasting/ml/linear/test_results.csv`
- `reports/forecasting/ml/linear/hyperparameter_results.csv`
- `reports/forecasting/ml/linear/model_comparison.json`
- `reports/forecasting/ml/linear/model_coefficients.csv`
- `reports/forecasting/ml/linear/predictions_validation.csv`
- `reports/forecasting/ml/linear/predictions_test.csv`
- `reports/forecasting/ml/linear/actual_vs_predicted.png`
- `reports/forecasting/ml/linear/model_comparison.png`
- `reports/forecasting/ml/linear/residual_comparison.png`

## 9. Limitations
- Linear models assume linear relationships in the engineered feature space; regime shifts, nonlinear effects, and exogenous drivers (weather, outages context not in data) are not captured.
- Test period is a single short window (to 2026-12-10) — results are indicative, not definitive.
- Feature set is intentionally limited to calendar + lag/rolling from observed series (no external covariates).
- Comparisons to Phase 6 SARIMA are on **ML-dataset eligible dates** (intersection) to be fair; they may differ slightly from earlier full-evaluation date sets depending on eligibility.

## 10. Reproducibility
```bash
PYTHONPATH=src .venv/bin/python scripts/run_linear_forecasting.py
PYTHONPATH=src .venv/bin/pytest -v
git diff --check
```
