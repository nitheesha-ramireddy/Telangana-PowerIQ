# Phase 5 — Baseline Forecasting (Implementation)

**Date:** 2026-12-13 (implementation run)  
**Repository:** `/home/nitheesha/Telangana-PowerIQ` (branch `feat/phase-3-2-historical-eda`)  
**Status:** Reproducible baseline experiments only. **No advanced ML/ETS/ARIMA/SARIMA trained or fitted beyond the baselines below. No DB/schema changes. No historical rows modified.**

## 1. Objective
Establish leakage-safe, calendar-date-aware baseline forecasts for **daily state-level** `energy_met` (MU, TGSLDC `tgslcc_psp`) with **one calendar day ahead** targets, to benchmark simple methods before any advanced modeling.

## 2. Data (verified from PostgreSQL, read-only)
Source: `electricity_observations` via existing project config (`DATABASE_URL`), queried read-only by `scripts/run_baseline_forecasting.py` (and `src/poweriq/forecasting/data.py`).

- **Metric:** `energy_met`, **unit:** MU, **geography:** `geography_level='state'`, `district_id IS NULL`.
- **Verified coverage (from run):** 2,534 rows, **2020-01-01 → 2026-12-10** (ascending). No duplicate `observation_date` values. **No zero** and **no negative** values observed in this dataset snapshot.
- **Known global gaps (per repo docs / verification):** `2022-02-14`, `2022-07-23` are **absent** from the observed set (no fabricated rows). These create natural breaks in calendar continuity.

See also: `research/forecasting/DATA_ANOMALY_INVESTIGATION.md`, `research/forecasting/FORECASTING_DATA_READINESS.md`.

## 3. Missing-date and gap policy (critical)
- **No imputation, no forward/back fill, no interpolation, no zero fill.** The series is treated as a set of observed `(date, value)` pairs.
- **One-day-ahead forecasting:** for forecast date `t`, predictions use only information from dates strictly in the past relative to the sources defined below (all source dates must exist in the observed set).
- Method rules (implemented in `src/poweriq/forecasting/baselines.py`):
  - **Naive:** `forecast(t) = actual(t-1)` **only if** `t-1` exists. Else forecast unavailable for `t`.
  - **Weekly seasonal naive:** `forecast(t) = actual(t-7)` **only if** `t-7` exists. Else unavailable.
  - **Annual seasonal naive (fixed 365-day):** `forecast(t) = actual(t-365)` **only if** `t-365` exists. Else unavailable. **Leap-year limitation:** fixed 365-day offset does not align to calendar anniversaries around Feb 29 in all cases; this is a deliberate simple baseline, not a calendar-aware seasonal model.
  - **Moving average (7-day trailing):** `forecast(t) = mean(actual(t-1)..actual(t-7))` **only if all seven** calendar dates exist. If any missing, unavailable (no averaging across gaps).
- Every forecast record stores: `forecast_date`, `forecast_origin_date` (latest/source anchor as applicable), `source_dates`, `predicted_value`, `actual_value` (if present), `eligible` (has actual and prediction), and `unavailable_reason` when not eligible.
- **Skipped/unavailable counts** are reported per method and split (see JSON/CSVs under `reports/forecasting/`).

## 4. Baseline methods (implemented)
1. **Naive** — persistence from previous calendar day.
2. **Seasonal naive (weekly)** — same calendar offset 7 days.
3. **Seasonal naive (annual, 365-day lag)** — same offset 365 days (with leap-year caveat above).
4. **Moving average (trailing 7 calendar days)** — mean of previous 7 actuals, all required present.

These are simple benchmarks only (not “learned” models in the ML sense beyond deterministic rules).

## 5. Chronological evaluation design
Splits (initial, as specified; verified against data):

| Split | Window |
|-------|--------|
| Train | 2020-01-01 – 2023-12-31 |
| Validation | 2024-01-01 – 2025-12-31 |
| Test | 2026-01-01 – 2026-12-10 |

Rules applied:
- Chronological only; **no random splitting**.
- Forecasts attempted for **all calendar dates** in each window; eligibility requires required sources present **and** `actual(t)` present in observed data.
- **Validation** used for method comparison/selection of benchmark methodology; **Test** held out for final reporting only (not used to tune or pick winners in this phase).
- **Common-date intersection** within each split: metrics computed on the set of `forecast_date`s where **all four** methods are eligible (fair comparison set), reported alongside per-method-all-eligible metrics.

## 6. Metrics
Computed on eligible pairs `(actual, predicted)`: **MAE** (primary), **RMSE**, **WAPE** (secondary), plus **MAPE**, **sMAPE** (reported with caveats). Definitions and zero-denominator handling are implemented in `src/poweriq/forecasting/metrics.py`. For `energy_met` in this snapshot there are **no zero/negative** actuals observed; MAPE/sMAPE remain reported but should be interpreted cautiously in general.

## 7. Reproducibility artifacts
- Script: `scripts/run_baseline_forecasting.py`
- Core code: `src/poweriq/forecasting/{data,baselines,metrics,evaluate}.py`
- Outputs (generated): `reports/forecasting/baseline_forecasting_results.json`, `forecast_table_{train,validation,test}.csv`, and PNG charts (`validation_actual_vs_naive.png`, `validation_naive_residuals.png`).
- Tests: `tests/forecasting/test_baselines.py`, `tests/forecasting/test_metrics.py` (synthetic, no DB writes).

## 8. Validation results (from run)
From `baseline_forecasting_results.json` (verification: 2534 rows, 2020-01-01–2026-12-10, gaps 2022-02-14/2022-07-23 absent, 0 zeros, 0 negatives).

**Validation window 2024-01-01–2025-12-31** (all methods eligible on common intersection of 731 dates: 2024-01-01–2025-12-31):
- Naive: MAE **7.33** MU, RMSE **11.40** MU, WAPE **3.36%** (n=731)
- Weekly seasonal naive: MAE **19.80** MU, RMSE **24.26** MU, WAPE **9.07%** (n=731)
- Annual seasonal naive (365): MAE **22.64** MU, RMSE **27.97** MU, WAPE **10.37%** (n=731)
- 7-day trailing MA: MAE **13.04** MU, RMSE **17.22** MU, WAPE **5.97%** (n=731)

(Full metric tables including MAPE/sMAPE notes are in the JSON and comparison report.)

## 9. Test results (reported after validation comparison; not used for selection)
**Test window 2026-01-01–2026-12-10** (common intersection 344 dates: 2026-01-01–2026-12-10), all four methods eligible on that intersection in this run:
- Naive: MAE **7.87** MU, RMSE **12.14** MU, WAPE **3.42%**
- Weekly seasonal naive: MAE **16.51** MU, RMSE **20.61** MU, WAPE **7.18%**
- Annual seasonal naive (365): MAE **39.06** MU, RMSE **42.17** MU, WAPE **16.99%**
- 7-day trailing MA: MAE **11.38** MU, RMSE **14.95** MU, WAPE **4.95%**

## 10. Interpretation and limitations
- On validation and test windows in this dataset, **naive (t-1)** is the strongest among these simple baselines by MAE/RMSE/WAPE. Weekly seasonal naive and 7-day MA are weaker than naive here; fixed 365-day annual naive is weakest in these windows (and suffers from leap-year/calendar offset limitations and reliance on older lagged days).
- **Limitations:** baselines are intentionally simple; they do not model trend/seasonality structure explicitly beyond the fixed rules. Results depend on the chosen chronological windows and on the absence of imputation (gaps reduce eligibility in early/train periods). Annual 365-day lag is a rough proxy, not a calendar-aligned “same day of year” model. No exogenous drivers (weather, calendar events) are used. This is **not** production forecasting.
- **No leakage:** all forecasts use only past observed values per the rules above; splits are chronological.

## 11. What was not done (by design)
- No ETS/ARIMA/SARIMA, no ML/DL training, no hyperparameter tuning on test, no APIs/UI, no DB writes, no data imputation, no weather/exogenous features, no district/hourly targets.

## 12. How to reproduce
```bash
# from repo root, with .env configured for dev Postgres (read-only use)
PYTHONPATH=src .venv/bin/python scripts/run_baseline_forecasting.py
PYTHONPATH=src .venv/bin/pytest -v
git diff --check
```