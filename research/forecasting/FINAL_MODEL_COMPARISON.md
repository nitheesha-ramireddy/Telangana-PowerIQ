# Final Model Comparison (Phases 5–7.3)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Scope:** Telangana daily `energy_met` (MU), one-day-ahead forecasting. Analysis only (no retraining/tuning in this phase).

## 1. Model families and configurations
- **Baselines (Phase 5):** naive (t-1), weekly seasonal naive (lag 7), annual seasonal naive (lag 365, imperfect leap-year alignment noted), 7-day trailing moving average (calendar-aware, no imputation). Evaluated on split windows with eligibility rules.
- **Statistical (Phase 6):** SARIMAX/ETS experiments; highlighted here: ARIMA(1,1,2) and SARIMA(1,1,1)(1,0,0,7) (refit per origin in evaluation runs as documented). ETS(A,N,N) was effectively naive-like in validation and not emphasized in test runs.
- **ML linear (Phase 7.2):** LinearRegression, Ridge (α selected on val MAE = 0.1), Lasso (α selected on val MAE = 0.001), using leakage-safe features from Phase 7.1 with `Pipeline(StandardScaler(), model)`, scalers fit on train only.
- **ML trees (Phase 7.3):** RandomForestRegressor and HistGradientBoostingRegressor with grids searched by validation MAE; best configs recorded in `reports/forecasting/ml/tree/`.

## 2. Comparison methodology (important)
- **Primary leaderboard (`FINAL_MODEL_LEADERBOARD.csv`):** consolidates published metrics from Phase 5/6 result JSONs and from Phase 7.2/7.3 “common-date” comparison outputs (intersection of ML eligible dates with naive/SARIMA eligible dates per split) where those were used to compare ML vs benchmarks fairly. Sample counts shown are the n reported in those sources (731 validation, 344 test in the aligned splits used).
- Metrics: MAE (primary), RMSE, WAPE (%), same units/definitions as in `src/poweriq/forecasting/metrics.py`.
- **Caveat:** Some phases reported metrics on slightly different eligible-date constructions in intermediate steps; this document treats the aligned/common-date comparisons from Phases 7.2/7.3 as the fairest cross-family comparison for ML models and uses Phase 5/6 published split metrics for baselines/statistical where directly comparable to the same split windows (n matches). Readers should consult raw JSON/CSV files listed below for full detail.

## 3. Key results (summary)
- **Validation:** Best by MAE among listed is **Lasso (best)** (5.970 MU), followed closely by Ridge and Linear; SARIMA(1,1,1)(1,0,0,7) (6.860) beats naive (7.330) and other baselines; tree models (RF/HGB) were worse than linear and worse than naive/SARIMA on validation in this run.
- **Test:** **Lasso (best)** lowest MAE (6.744 MU), then Ridge, Linear, SARIMA (7.624), naive (7.869); tree models degraded sharply (RF ~15.26, HGB ~17.37 MAE), far worse than baselines.
- **Overall (observed):** Linear regularized models (especially Lasso) performed best on both validation and test in the aligned comparisons; statistical SARIMA improved over naive but not over the best linear ML models here; trees did not generalize well under this setup.

## 4. Artifacts (sources)
- Baselines: `reports/forecasting/baseline_forecasting_results.json`
- Statistical: `reports/forecasting/statistical/phase6_results.json`, `phase6_test_results.json`
- ML linear: `reports/forecasting/ml/linear/model_comparison.json`, `validation_results.csv`, `test_results.csv`
- ML trees: `reports/forecasting/ml/tree/model_comparison.json`, `validation_results.csv`, `test_results.csv`
- Leaderboard: `reports/forecasting/FINAL_MODEL_LEADERBOARD.csv`

## 5. Limitations
- Single-region (Telangana state), daily MU only, no exogenous/weather features.
- Test window is short (to 2026-12-10); results are indicative.
- Tree underperformance may reflect overfitting, feature/temporal shift, or insufficient tuning strategy—not proven by this analysis alone.
- ETS not included in test comparison due to missing test artifacts in the established test run.
