# Phase 6.1 — Diagnostic Analysis (Statistical Forecasting)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Scope:** Post-hoc diagnostics on existing rolling-origin forecast outputs (no refitting, no model re-selection using test results).

## 1. Inputs (verified)
- Validation forecasts: `reports/forecasting/statistical/sarimax_validation_ARIMA1_1_2.csv`, `sarimax_validation_SARIMA1_1_11_0_0_7.csv`; naive from `reports/forecasting/forecast_table_validation.csv`.
- Test forecasts: `reports/forecasting/statistical/sarimax_test_ARIMA1_1_2.csv`, `sarimax_test_SARIMA1_1_11_0_0_7.csv`; naive from `reports/forecasting/forecast_table_test.csv`.
- Summary artifacts: `reports/forecasting/statistical/phase6_results.json`, `phase6_test_results.json`, `diagnostics/phase6_1_diagnostics.json`.

## 2. Forecast error definition
- `error_t = actual_t - predicted_t` (MU). Positive error means actual exceeded forecast; negative means forecast exceeded actual. Diagnostics use out-of-sample rolling-origin forecast errors from saved CSVs.

## 3. Error distribution summaries (from diagnostics JSON)
**Validation (common n=731):**
- naive: mean error +0.036 MU, median +0.245 MU, std 11.40 MU, MAE 7.33 MU, RMSE 11.40 MU; %pos 51.7%, %neg 48.2%, %zero 0.1%.
- ARIMA(1,1,2): mean +0.065 MU, median +0.075 MU, std 10.90 MU, MAE 7.013 MU, RMSE 10.90 MU; %pos 50.5%, %neg 49.5%.
- SARIMA(1,1,1)(1,0,0,7): mean +0.030 MU, median +0.010 MU, std 10.72 MU, MAE 6.860 MU, RMSE 10.72 MU; %pos 50.1%, %neg 49.9%.

**Test (common n=344):**
- naive: mean +0.0095 MU, median +0.108 MU, std 12.14 MU, MAE 7.869 MU, RMSE 12.141 MU; %pos 51.7%, %neg 48.3%.
- ARIMA(1,1,2): mean +0.030 MU, median −0.002 MU, std 10.76 MU, MAE 7.742 MU, RMSE 10.757 MU; %pos 49.7%, %neg 50.3%.
- SARIMA(1,1,1)(1,0,0,7): mean +0.0058 MU, median +0.053 MU, std 10.73 MU, MAE 7.624 MU, RMSE 10.726 MU; %pos 50.3%, %neg 49.7%.

**Interpretation:** Both statistical models show lower dispersion (std/RMSE) than naive on these windows and MAE improvements. Error signs are roughly balanced. Means remain small relative to scale.

## 4. Out-of-sample error autocorrelation (Ljung–Box, from diagnostics JSON)
Validation Ljung–Box on forecast error series (illustrative lags): reported in `diagnostics/phase6_1_diagnostics.json` under each model’s `ljung_box`. Test similarly recorded. **Caveat:** Ljung–Box tests residual/innovation autocorrelation assumptions in specific model forms; applied to rolling-origin one-step forecast errors they are indicative, not definitive proof of misspecification. Full ACF/PACF plots were not regenerated in this pass beyond what existing artifacts imply; see `STATISTICAL_MODEL_DIAGNOSTICS.md`.

## 5. Monthly stability
Monthly MAE tables and charts: `diagnostics/monthly_mae_validation.csv/.png`, `diagnostics/monthly_mae_test.csv/.png`. These show month-by-month MAE for naive/ARIMA/SARIMA on common dates. Interpretation should note small-n months cautiously.

## 6. Paired comparison (loss differential)
Defined `d_t = |error_naive_t| - |error_model_t|` (positive favors the model), IID bootstrap (2000 draws, seed 123) CIs over common dates (diagnostics JSON):
- **Validation:** ARIMA(1,1,2) mean +0.317 MU (95% CI ~[0.126, 0.505]); SARIMA mean +0.470 MU (95% CI ~[0.272, 0.662]). CIs exclude 0 under this bootstrap.
- **Test:** ARIMA(1,1,2) mean +0.127 MU (CI ~[−0.157, 0.401]); SARIMA mean +0.245 MU (CI ~[−0.047, 0.541]). CIs cross 0 under IID bootstrap (serial dependence not fully modeled) — evidence of improvement is weaker/unresolved statistically by this method alone.

**Limitations:** IID bootstrap ignores serial correlation in forecast errors; block/bootstrap HAC or formal Diebold–Mariano with HAC is not implemented here. Results are indicative only.

## 7. Computational cost (from recorded runs)
Validation (refit-every-origin, dev machine): ARIMA(1,1,1) ~169 s, ARIMA(2,1,1) ~295 s, ARIMA(1,1,2) ~379 s, SARIMA(1,1,1)(1,0,0,7) ~306 s, ETS variants 6–59 s. Test (selected): ARIMA(1,1,2) ~222 s, SARIMA(1,1,1)(1,0,0,7) ~192 s. These are environment-specific.

## 8. Honest conclusion (this phase)
SARIMA showed lower MAE and error dispersion than naive in both windows and outperformed ARIMA in test MAE in this evaluation; however, paired test-period CIs under IID bootstrap cross zero, so statistical certainty is limited. The improvement is modest in absolute MU terms. Recommend treating SARIMA as the best-performing candidate among those tested pending stronger inferential analysis or longer out-of-sample validation, while acknowledging naive’s simplicity and the small test sample.