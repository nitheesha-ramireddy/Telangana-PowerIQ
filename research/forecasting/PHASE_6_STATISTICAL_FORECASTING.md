# Phase 6 — Statistical Forecasting (Implementation Notes)

**Date:** 2026-12-14 (implementation in progress)  
**Repository:** `/home/nitheesha/Telangana-PowerIQ` (branch `feat/phase-3-2-historical-eda`)  
**Status:** Code and tests implemented for Option B (ARIMA/SARIMA first, constrained ETS). A **limited smoke run** (validation limited to 2 calendar target dates) was executed to validate the pipeline; **full rolling-origin evaluation over all train/validation/test splits was not completed in this session** due to computational cost of refitting SARIMAX at every forecast origin for multiple configs.

## 1. Objective
Compare statistical approaches (SARIMAX-based ARIMA/SARIMA, and constrained ETS) against Phase 5 baselines for daily state-level `energy_met` (MU), one-day-ahead, with chronological splits unchanged. Primary benchmark: **naive** (`ŷ(t)=y(t-1)`).

## 2. Data and integrity (verified)
- Source: PostgreSQL `electricity_observations` via existing project config (read-only), `metric_name='energy_met'`, `geography_level='state'`, `district_id IS NULL`, MU. Verified in prior phases: 2534 rows, 2020-01-01–2026-12-10, no duplicate dates, no zeros/negatives in verified snapshot; global gaps **2022-02-14, 2022-07-23** absent (not imputed).
- **No historical data modified. No imputation/filling.**

## 3. Splits (unchanged)
| Split | Window |
|-------|--------|
| Train | 2020-01-01–2023-12-31 |
| Validation | 2024-01-01–2025-12-31 |
| Test | 2026-01-01–2026-12-10 |

## 4. Missing-date handling
### 4.1 ARIMA/SARIMA (SARIMAX)
- Implemented in `src/poweriq/forecasting/statistical.py` (`build_calendar_series`, `rolling_origin_sarimax`).
- A daily calendar `DatetimeIndex` is built for the evaluation range; observed values are placed on their dates; **missing calendar dates are set to `NaN`** (no value imputation). This represents missing observations as missing values on a regular calendar index for the state-space model input.
- Rolling-origin, 1-step: for forecast date `t`, history is all calendar series values up to `t-1` (including NaN where gaps occurred historically in that span) and SARIMAX is fit on that history, forecasting step 1 to `t`.
- **Refit strategy (documented):** refit SARIMAX at **each forecast origin** per configuration (expanding window). This is leakage-safe but computationally expensive on CPU.
- Forecasts are recorded with fit success/failure and warnings; ineligible cases (insufficient non-NaN history, fit/forecast failure, non-finite prediction, missing actual for `t`) are marked with reasons.

### 4.2 ETS (constrained)
- Implemented in `rolling_origin_ets` with `find_latest_contiguous_segment_ending_at`.
- At each origin `t-1`, the model uses only the **latest contiguous run of observed calendar dates ending at `t-1`** (walk backward while dates exist in `obs`). **No bridging across missing calendar dates, no interpolation.**
- If origin is not observed or segment length below minimum (runner uses 10), forecast is marked unavailable.
- ETS configs (small set): `ETS(A,N,N)`, `ETS(A,A,N)`, `ETS(A,Ad,N)` (weekly Holt–Winters additive not enabled by default in this runner; documented as a constrained choice).

## 5. Implemented configurations (code)
- SARIMAX: `ARIMA(1,1,1)`, `ARIMA(2,1,1)`, `ARIMA(1,1,2)`, `SARIMA(1,1,1)(1,0,0,7)` (seasonal period 7).
- ETS: as above (additive error/trend variants, no seasonality in current constrained set beyond what was coded).

## 6. Smoke test (executed)
A pipeline smoke run was executed via `scripts/run_statistical_forecasting.py --max-val-days 2` (see `reports/forecasting/statistical/phase6_results.json` and per-config CSVs). Example validation (2 target dates) MAE values from that smoke: ARIMA(1,1,1) ~3.90 MU, ARIMA(2,1,1) ~4.12 MU, ARIMA(1,1,2) ~4.00 MU, SARIMA(1,1,1)(1,0,0,7) ~3.83 MU (n_eligible=2 in that limited slice). **These are not representative of full validation/test performance** and must not be used for model selection.

## 7. Limitations
- Full rolling-origin evaluation over all splits was not completed in this session (runtime). Results in this document are therefore **incomplete** relative to the Phase 6 plan.
- SARIMAX with NaN on a calendar grid is used as implemented; numerical/stability behavior and warning patterns require fuller runs and review.
- ETS is intentionally restricted to contiguous segments (realistic but can yield many unavailable forecasts around gaps/short history).
- No hyperparameter search beyond the small listed sets; no test set used for selection in design, but test metrics are not reported from a full run here.

## 8. Reproducibility artifacts (code/tests)
- Code: `src/poweriq/forecasting/statistical.py`, `scripts/run_statistical_forecasting.py`
- Tests: `tests/forecasting/test_statistical.py` (synthetic: calendar NaN, segment breaks, ETS origin-missing behavior, SARIMAX alignment smoke). Full suite: `PYTHONPATH=src .venv/bin/pytest -v` passed (32 passed, 1 skipped at last run).
- Outputs (smoke): `reports/forecasting/statistical/phase6_results.json`, `phase6_status.json`, and per-split/per-config CSVs from the smoke run.

## 9. Next steps to complete Phase 6 (recommended)
1. Run `scripts/run_statistical_forecasting.py` for validation (and then test, after validation-only selection) in a long-running controlled job; consider a periodic-refit optimization only if documented and leakage-safe.
2. Populate `STATISTICAL_MODEL_COMPARISON.md` and `STATISTICAL_MODEL_DIAGNOSTICS.md` from full outputs, including common-date comparisons vs naive from `reports/forecasting/baseline_forecasting_results.json` / recomputed baselines.
3. Generate diagnostic plots (residuals/ACF where feasible) into `reports/forecasting/statistical/`.