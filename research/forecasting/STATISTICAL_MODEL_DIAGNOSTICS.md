# Statistical Model Diagnostics (Phase 6, in progress)

## Scope
Diagnostics are planned for selected SARIMAX/ETS models after full rolling-origin runs: residual summaries, ACF/PACF plots, Ljung–Box tests (where appropriate), and forecast error plots saved under `reports/forecasting/statistical/`.

## Current state
- No full-run diagnostic artifacts generated in this session (no completed multi-split statistical evaluation run).
- Unit/synthetic tests cover basic structural behavior (`tests/forecasting/test_statistical.py`) but not statistical residual diagnostics of fitted production models.

## Guidance (to apply when results exist)
- Report residual mean/variance, ACF of residuals, and Ljung–Box p-values with caution: passing tests does not prove correctness; failures suggest remaining autocorrelation or misspecification.
- Distinguish **in-sample fit diagnostics** from **rolling-origin out-of-sample error** analysis; prefer out-of-sample error charts for forecasting decisions.
- Document convergence warnings and failed fits from the runner logs/CSVs.

## Notes on SARIMAX with NaN
Using a calendar series with NaN for missing dates is a deliberate representation (not imputation). Diagnostic interpretation should account for gaps in the observation pattern; full treatment requires inspection of actual fitted runs.