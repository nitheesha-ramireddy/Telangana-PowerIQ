# Phase 6 — Statistical Forecasting (Validation Results)

**Date:** 2026-12-14  
**Repository:** `/home/nitheesha/Telangana-PowerIQ` (branch `feat/phase-3-2-historical-eda`)  
**Status:** **Validation experiment completed** for implemented SARIMAX and constrained ETS configs (validation-only). **Test (2026) was NOT run** in this step (per instructions).

## 1. Data and integrity
- `energy_met`, state-level (`geography_level='state'`, `district_id IS NULL`), MU, verified 2534 rows 2020-01-01–2026-12-10, no duplicate dates, no zeros/negatives in verified snapshot; global gaps **2022-02-14, 2022-07-23** absent (not imputed). No DB/schema changes.

## 2. Splits
- Train 2020-01-01–2023-12-31, **Validation 2024-01-01–2025-12-31 (evaluated)**, Test 2026-01-01–2026-12-10 (**not evaluated**).

## 3. Missing-date handling
### SARIMAX (ARIMA/SARIMA via statsmodels SARIMAX)
- Daily calendar `DatetimeIndex` series built from observed data; missing calendar dates set to **NaN** (no value imputation). Rolling-origin 1-step: fit on history up to `t-1`, forecast `t`. **Refit at every forecast origin** per config (expanding). Records `fit_ok`, warnings, eligibility.

### ETS (constrained)
- At each origin `t-1`, use **only the latest contiguous observed calendar segment ending at `t-1`**. No bridging across gaps, no interpolation. If origin missing or segment too short (<10 in runner) → unavailable. Configs: `ETS(A,N,N)`, `ETS(A,A,N)`, `ETS(A,Ad,N)`.

## 4. Configurations run (validation-only)
- SARIMAX: `ARIMA(1,1,1)`, `ARIMA(2,1,1)`, `ARIMA(1,1,2)`, `SARIMA(1,1,1)(1,0,0,7)` (seasonal period 7).
- ETS: `ETS(A,N,N)`, `ETS(A,A,N)`, `ETS(A,Ad,N)`.

## 5. Validation results (from `reports/forecasting/statistical/phase6_results.json`, validation-only run)
Baselines (recomputed in same run, validation): naive MAE **7.3297 MU** (n_eligible 731), weekly seasonal 19.8037, annual 22.6361, MA7 13.0408.

**SARIMAX (validation, n_target 731, n_eligible 731, fit failures 0):**
- `ARIMA(1,1,1)`: elapsed **~169.1 s**, MAE **7.0257 MU**, RMSE/WAPE in JSON.
- `ARIMA(2,1,1)`: elapsed **~295.2 s**, MAE **7.0333 MU**.
- `ARIMA(1,1,2)`: elapsed **~379.1 s**, MAE **7.0129 MU**.
- `SARIMA(1,1,1)(1,0,0,7)`: elapsed **~305.6 s**, MAE **6.8600 MU** (best among tested).

**ETS (validation, n_target 731, n_eligible 731, fit failures 0):**
- `ETS(A,N,N)`: elapsed **~6.0 s**, MAE **7.3297 MU** (effectively matches naive behavior in this run).
- `ETS(A,A,N)`: elapsed **~49.8 s**, MAE **7.3209 MU**.
- `ETS(A,Ad,N)`: elapsed **~58.9 s**, MAE **7.3299 MU**.

(Full metrics including RMSE/WAPE/MAPE/sMAPE and per-forecast CSVs are in `reports/forecasting/statistical/phase6_results.json` and `sarimax_validation_*.csv`, `ets_validation_*.csv`.)

## 6. Notes on runtime
- SARIMAX used **refit-at-every-origin** (expanding). Wall times above are from a single validation-only run on the development machine (CPU); they are indicative, not benchmarks.
- ETS is much faster under the constrained segment approach.

## 7. Limitations
- **Test set not evaluated.** No test metrics or test-based selection performed.
- SARIMAX-with-NaN calendar approach is implemented as tested in code paths; full residual-diagnostic deep dive not completed here.
- ETS constrained to contiguous segments may underperform in other regimes; weekly ETS seasonality not enabled in this config set.

## 8. Artifacts
- `reports/forecasting/statistical/phase6_results.json` (validation-only run snapshot)
- `reports/forecasting/statistical/sarimax_validation_*.csv`, `ets_validation_*.csv`, baseline context in JSON
- Code: `src/poweriq/forecasting/statistical.py`, `scripts/run_statistical_forecasting.py`; tests: `tests/forecasting/test_statistical.py`