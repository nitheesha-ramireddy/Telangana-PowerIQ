# Statistical Model Diagnostics (Phase 6 — Validation)

## What was done
- Synthetic structural tests: `tests/forecasting/test_statistical.py` (calendar NaN mapping, contiguous segment breaks, ETS origin-missing behavior, SARIMAX alignment smoke). All passing in full suite.
- Full validation rolling-origin runs completed for all 7 configs with `fit_ok`/warnings recorded per forecast in CSVs under `reports/forecasting/statistical/` (`sarimax_validation_*.csv`, `ets_validation_*.csv`). In this validation run, **no fit failures** were recorded for any SARIMAX or ETS config (per `phase6_results.json`: `n_fit_failures` 0).

## Not done (yet)
- No aggregated residual ACF/PACF plots or Ljung–Box summaries generated into reports for the fitted validation runs (beyond per-row warnings in CSVs). No in-sample-vs-out-of-sample diagnostic report file produced.

## Interpretation notes
- SARIMAX used a calendar series with **NaN for missing dates** (not imputed); residual/diagnostic interpretation should be done carefully if/when extracted from fitted states.
- ETS used **contiguous segments only** at each origin, so “model state” restarts across gaps by construction (documented limitation).
- Prefer out-of-sample error (MAE/RMSE/WAPE on validation, and later test) for model choice over in-sample fit statistics.

## Recommendations
If continuing Phase 6 evaluation, add a post-hoc diagnostic step that samples origins (or aggregates) to compute residual ACF/Ljung–Box on rolling-origin one-step errors and saves plots/tables under `reports/forecasting/statistical/`.
## Test (2026) diagnostics artifacts
- Plots: `reports/forecasting/statistical/test_actual_vs_predicted_sarima.png`, `test_residuals_sarima.png` (and generic copies). These show out-of-sample forecast errors for the selected SARIMA on test dates.
- No in-sample parameter re-selection used test data; test used only for final evaluation.

## Phase 6.1 additions
See `research/forecasting/PHASE_6_1_DIAGNOSTIC_ANALYSIS.md`, `research/forecasting/FORECAST_ERROR_STABILITY.md`, and `reports/forecasting/statistical/diagnostics/*` for error distributions, monthly stability, paired bootstrap results, and diagnostic JSON/plots.

## Phase 6.2 (robust inference)
See `research/forecasting/PHASE_6_2_ROBUST_INFERENCE.md` for planned/defined methods (ACF/PACF of OOS errors, moving-block bootstrap, HAC-aware DM) and caveats. Phase 6.1 used IID bootstrap; dependence-aware reanalysis is recommended before strong causal/statistical claims on the test period.

### Phase 6.2 additions (OOS ACF/PACF)
ACF/PACF plots for out-of-sample forecast errors (validation/test for naive, ARIMA(1,1,2), SARIMA(1,1,1)(1,0,0,7)) are in `reports/forecasting/statistical/diagnostics/acf_pacf_*.png`. In-sample SARIMA residual ACF/PACF (train+validation fit) not yet generated in this pass.

### Phase 6.2 robust inference outputs
`phase6_2_robust_inference.json`, `phase6_2_mbb_results.csv`, `phase6_2_hac_dm_results.csv` contain MBB (bl7/14/21, B=5000) and HAC-NW DM (abs loss) results for validation and test comparisons.

### Phase 6.3 (in-sample SARIMA residuals)
`reports/forecasting/statistical/diagnostics/acf_pacf_insample_sarima.png` and `insample_sarima_residual_diagnostics.json` (fit 2020-01-01–2025-12-31, test excluded). Ljung–Box reported at lags 7/14/21 in JSON; interpret cautiously given calendar NaN handling.
