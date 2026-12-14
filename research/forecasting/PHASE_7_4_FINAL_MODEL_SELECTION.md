# Phase 7.4 — Final Model Selection and Consolidated Evaluation

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** Analysis/consolidation only. No new models trained, no tuning, no split/feature changes.

## 1. Best baseline model (observed)
- **Naive (t-1)** is the strongest simple baseline in the published split evaluations (validation MAE 7.330 MU, test MAE 7.869 MU on the aligned split sets). Weekly/annual seasonal naive and MA(7) performed worse in these runs.

## 2. Best statistical model (observed)
- **SARIMA(1,1,1)(1,0,0,7)** (Phase 6): validation MAE 6.860 MU, test MAE 7.624 MU, improving over naive in both split evaluations reported. ARIMA(1,1,2) was close but slightly worse than this SARIMA on validation/test in the recorded runs.

## 3. Best linear ML model (observed)
- **Lasso (α=0.001, standardized features)** is the best among linear ML models on both validation (MAE 5.970 MU) and test (MAE 6.744 MU) in the Phase 7.2 common-date comparisons, with Ridge very close and Linear Regression slightly behind. Lasso retained 24/27 features at best α.

## 4. Best tree-based model (observed)
- On validation, **HistGradientBoosting (best grid)** was slightly better than Random Forest (MAE 8.465 vs 8.778). On test, **RandomForest (best grid)** was better than HGB (MAE 15.259 vs 17.367). **Both performed substantially worse than naive, SARIMA, and all linear ML models** in these experiments.

## 5. Overall leading candidate (current research evidence)
- **Current leading candidate (observed, not “universal”): Lasso (α=0.001)** achieves the lowest MAE/RMSE/WAPE among evaluated models on the aligned validation and test comparisons in this repository state (see `reports/forecasting/FINAL_MODEL_LEADERBOARD.csv`). This is an empirical observation on a single state, daily MU series, short test window, and no exogenous features.

## 6. Validation vs test performance
- Linear models show moderate generalization gap (Test MAE − Val MAE: Lasso +0.773 MU / +12.95%, Ridge +0.779 / +13.02%, Linear +0.828 / +13.61%). SARIMA gap +0.764 / +11.13%; naive +0.540 / +7.36%. Tree models show large gaps (RF +6.48 / +73.8%, HGB +8.90 / +105.2%) indicating poor generalization under this setup.

## 7. Generalization and temporal stability
- See `reports/forecasting/ml/generalization_gap.csv`. Monthly MAE plots/tables: `reports/forecasting/ml/monthly_model_mae.csv`, `monthly_model_mae.png`. Error distributions: `reports/forecasting/ml/error_distribution.png`, worst cases: `reports/forecasting/ml/worst_forecast_errors.csv`.
- Qualitatively, linear models and SARIMA remain closer to naive-level stability than trees; trees exhibit much larger errors in the test period in this run. Relative ranking can vary by month (inspect monthly CSV/plot); no month-by-month guarantee of dominance is claimed.

## 8. Statistical evidence and uncertainty (robustness)
- Phase 6.2 provided MBB/HAC-DM style dependence-aware checks for naive/ARIMA/SARIMA pairs (see `research/forecasting/PHASE_6_2_ROBUST_INFERENCE.md`); test-period evidence for SARIMA vs naive was not strong under those checks in that analysis.
- For **Lasso vs Naive/SARIMA** on the ML-common-date aligned sets (descriptive paired absolute-error differences `d_t = |e_baseline| - |e_lasso|`, positive favors Lasso): validation n=731, mean d (Lasso vs Naive)=+1.359 (64.6% days Lasso better), mean d (Lasso vs SARIMA)=+0.890 (60.6% days better); test n=344, mean d (vs Naive)=+1.126 (63.4%), mean d (vs SARIMA)=+0.880 (64.0%). These are **descriptive** summaries from aligned prediction files; formal MBB/HAC-DM was not re-run here for these ML pairs in this phase (documented scope). Do **not** claim formal statistical significance without those procedures applied carefully to the same aligned series.

## 9. Computational cost and practical suitability (qualitative)
- Naive/SARIMA/ARIMA: cheap at inference conceptually; SARIMAX rolling refits in evaluation were computationally expensive in Phase 6 runs (documented there). Linear models: very fast to train/predict after feature engineering. Trees (grids of 72+48 fits) took ~68 seconds in Phase 7.3 on this dataset—moderate but more than linear; their poor test performance reduces practical appeal here.

## 10. Research limitations
- Single geography and metric (state energy_met, MU), no weather/exogenous drivers, short test horizon (through 2026-12-10 in available data), missing calendar dates handled by strict eligibility (no imputation). Tree results may be sensitive to feature scaling choices (none used) and temporal shift; not exhaustively tuned beyond documented grids. Causality must not be inferred from coefficients/importances.

## Distinctions (required)
- **Best validation result:** Lasso (best) by MAE in aligned comparisons.
- **Best observed test result:** Lasso (best) by MAE in aligned comparisons (also best among all listed).
- **Current research candidate:** Lasso (α=0.001) with the documented feature pipeline, pending longer OOS validation and/or formal robust tests for ML-vs-baseline pairs if stronger claims are needed. This is **not** claimed universally superior.

## Key artifacts
- `reports/forecasting/FINAL_MODEL_LEADERBOARD.csv`
- `research/forecasting/FINAL_MODEL_COMPARISON.md`
- `reports/forecasting/ml/generalization_gap.csv`
- `reports/forecasting/ml/monthly_model_mae.csv`, `monthly_model_mae.png`, `error_distribution.png`, `worst_forecast_errors.csv`
