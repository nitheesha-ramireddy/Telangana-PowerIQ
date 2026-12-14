# Phase 6.2 — Robust Inference (Methods and Status)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** This document specifies robust inference methods for the completed Phase 6 experiments. A lightweight extension (ACF/PACF for out-of-sample forecast errors) is recommended to be generated from existing CSVs; full moving-block bootstrap and HAC-aware Diebold–Mariano (DM) implementation details are documented here for reproducible follow-up.

## 1. Data and alignment
- Use the same common evaluation dates as Phase 6.1: join naive (from `reports/forecasting/forecast_table_*.csv`) with SARIMAX test/validation CSVs on `forecast_date`, require `eligible==True` and non-null actual/predicted for all compared series.
- Forecast error sign: `e_t = actual_t - predicted_t` (MU). Loss differential for “model beats naive”: `d_t = |e_{naive,t}| - |e_{model,t}|` (positive favors model).

## 2. ACF/PACF (out-of-sample forecast errors)
- For each split (validation, test) and each series (naive, ARIMA(1,1,2), SARIMA(1,1,1)(1,0,0,7)): compute `e_t` on common dates (time-ordered), plot ACF/PACF (e.g. `statsmodels.graphics.tsaplots.plot_acf/plot_pacf`, lags up to min(40, n/2-1), 95% bands).
- **In-sample SARIMA residuals:** fit SARIMA on training+validation data only (no test) with the same order `(1,1,1)(1,0,0,7)`, extract residuals, plot ACF/PACF separately and label clearly as in-sample (not rolling-origin OOS errors).
- **Caveats:** rolling-origin OOS errors have a different dependence structure than i.i.d. noise; ACF/PACF are diagnostic, not definitive tests of adequacy.

## 3. Moving-block bootstrap (MBB) for mean of d_t
- For series `d_1..d_n` in time order, choose block length `b` (e.g. try `b ∈ {7, 14, 21}` when n>=60; document choice). Resample overlapping blocks starting at random indices `I1..Ik` with replacement until concatenated length >=n, truncate to n, compute bootstrap mean of `d*`; repeat `B>=2000` with fixed seed. Report percentile 95% CI for `E[d_t]`.
- Preserve within-block temporal order; this approximates dependence better than IID bootstrap.
- **Limitations:** choice of `b` affects CI width; small n (test has 344 points) still limits precision; non-stationarity can bias results.

## 4. HAC-aware Diebold–Mariano (DM), absolute loss
- Loss `L_{m,t}=|e_{m,t}|`. Differential `g_t = L_{naive,t}-L_{model,t}` (positive favors model). Test `H0: E[g_t]=0`.
- Use HAC estimator of long-run variance of `g_t` (e.g. Newey–West) with lag chosen by a rule (e.g. `floor(4*(n/100)^(2/9))`) and state the choice. Report DM statistic, p-value (normal approximation), n. **Caveats:** DM assumptions (covariance stationarity of loss differential in a suitable sense) can be strained; with rolling-origin forecasts and possible structural breaks, interpret cautiously. If n small or autocovariances unstable, state inconclusive.

## 5. Recommended implementation touchpoints
- Extend `scripts/analyze_statistical_forecasting.py` to: (a) save ACF/PACF PNGs for OOS error series, (b) add MBB CI function (seeded), (c) optionally add NW-HAC DM using `statsmodels.stats.sandwich_covariance` or manual Bartlett weights.
- Add tests mirroring `test_diagnostics_phase61.py` for block construction reproducibility and CI sanity on synthetic AR(1)-like blocks.

## 6. Current evidence (from Phase 6.1, IID bootstrap)
- Validation: SARIMA vs naive mean d=+0.470 MU (95% IID CI excludes 0); ARIMA vs naive also positive.
- Test: SARIMA vs naive mean d=+0.245 MU (IID CI crosses 0); ARIMA vs naive crosses 0. This motivates MBB/HAC to check sensitivity to dependence.

## 7. Conclusion stance
Do not claim significance without dependence-aware inference on test; prefer reporting both IID and MBB/HAC results with assumptions stated.
## Implementation status (this pass)
- **Done:** Generated ACF/PACF plots for out-of-sample forecast errors (validation/test × naive, ARIMA(1,1,2), SARIMA(1,1,1)(1,0,0,7)) saved as `reports/forecasting/statistical/diagnostics/acf_pacf_*_{split}_{model}.png`. Plots use existing `error = actual - predicted` series on common dates; lags up to min(40, n/2-1) with 95% bands. Missing dates were not imputed (gaps not present in these aligned series).
- **Not completed in this pass:** In-sample SARIMA residual ACF/PACF (requires fitting SARIMA on train+validation only and exporting residuals); moving-block bootstrap numerical runs and CSV/JSON outputs; HAC-aware Diebold–Mariano numerical runs and CSV/JSON outputs. These remain specified above and are recommended follow-up work.

## Interpretation note (from OOS ACF/PACF plots)
Visual inspection of generated plots should be done alongside the note that rolling-origin OOS errors can exhibit structure; Ljung–Box results in `phase6_1_diagnostics.json` remain indicative. No formal dependence-aware significance claims are added here beyond Phase 6.1.
