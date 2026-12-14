# Phase 12 — Monthly Telangana Electricity Consumption Forecasting (Research Prototype)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Scope:** Separate monthly total (MU/month) forecasting for state-level `energy_met`. Daily next-day Lasso pipeline unchanged.

## 1) Data (monthly aggregation)
- Source: existing state-level daily `energy_met` (MU) in PostgreSQL via `poweriq.forecasting.data.load_energy_met_state_series`.
- Aggregation (`src/poweriq/forecasting/monthly_data.py`): sum of actual daily values per calendar month; `expected_days` = calendar days in month; `is_complete` only if `observed_days == expected_days`. No imputation, no fabrication.
- Observed (from DB at time of analysis): **84 months** total from **2020-01** through **2026-12**.
  - **Complete months:** 81 (2020-01 through 2026-11). Incomplete in that span: **2022-02** (missing 2022-02-14), **2022-07** (missing 2022-07-23).
  - **Incomplete (current):** **2026-12** partial (e.g. 13/31 observed at verification time). Must not be treated as a full-month total.

## 2) Approaches investigated
- **Approach A (direct monthly, implemented):** baselines on complete monthly totals only.
  - Naive last month
  - Seasonal naive (lag 12, same calendar month prior year)
  - Moving average (previous 3 months)
- **Approach B (aggregate daily forecasts, not fully implemented):** recursively forecast each day of a target month with the existing daily Lasso model and sum. Deferred due to complexity (recursive feature construction with predicted lags/rollings), error accumulation risk, and limited monthly evaluation benefit justification in this phase. Documented as a future extension.

## 3) Evaluation (chronological)
- Metrics: MAE (MU), RMSE (MU), WAPE (%) (see `poweriq.forecasting.metrics`).
- History: complete months only.
- Test targets (example run): **2025-01..2025-12 and 2026-01..2026-11** (23 complete months).

Results (from `monthly_evaluate.py` run):

| Method | n | MAE (MU) | RMSE (MU) | WAPE (%) |
|---|---:|---:|---:|---:|
| naive_last_month | 23 | ~994.63 | ~1215.13 | ~12.71 |
| seasonal_naive_12 | 23 | ~756.54 | ~1033.06 | ~9.67 |
| moving_average_3 | 23 | ~1250.53 | ~1393.81 | ~15.98 |

**Selected (initial):** **Seasonal Naive (lag 12)** — lowest error among tested baselines on this test set. Limitations: only ~7 years of history, assumes similarity to same month last year, research prototype.

## 4) API
- `GET /api/v1/forecast/monthly` (and `/api/v1/forecast/monthly/`) returns a JSON forecast for the **next month after the latest complete historical month** (computed dynamically), including predicted monthly MU, model name/config, coverage notes, partial current-month info if applicable, and limitations.

## 5) Dashboard
- New section **“Monthly Energy Forecast”** in the React app shows forecast month, predicted MU/month, latest complete month, model info, generation time (IST), coverage notes, and limitations. Daily next-day forecast section unchanged.

## 6) Limitations
- Very short monthly history limits robust model selection/tuning.
- Partial current month is never treated as a complete total.
- No weather/exogenous features; no daily-recursive monthly aggregation in this release.
