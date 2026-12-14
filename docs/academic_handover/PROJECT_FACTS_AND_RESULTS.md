# Telangana PowerIQ — Verified Project Facts & Results (Quick Reference)

> **Purpose:** Fast lookup of key, verifiable facts for report writing. Always cross-check with the cited source files. If a value is not found in-repo, it is **not** listed here.

---

## Project overview (from repo)
- **Name/context:** Telangana PowerIQ (research-oriented electricity consumption analytics and forecasting platform for Telangana). Source: `README.md`.
- **Current supported electricity scope (stated):** Telangana **state-level daily** Power Supply Position via TGSLDC public XLSX export. **No public district-wise hourly electricity demand** identified in Phase 1 research (per `README.md`).  
- **Weather:** Open-Meteo Historical Weather API (model/reanalysis-derived), **Hyderabad only** with verified coordinates in repo context; **not** used as inputs to the final daily Lasso forecasting model described in docs (per `README.md`, EDA overlap/profile docs).

---

## Data sources
| Topic | Fact | Source |
|-------|------|--------|
| Electricity (primary) | TGSLDC Power Supply Position, daily/state-level XLSX downloads | `README.md`, `research/DATA_SOURCE_AUDIT.md`, `research/DATA_COLLECTION_METHODOLOGY.md` |
| Weather | Open-Meteo Historical Weather API (Hyderabad only, verified coords recorded in project config/docs) | `README.md`, `research/DISTRICT_COORDINATE_SOURCES.md`, `research/eda/WEATHER_DATA_PROFILE.md` |
| Database | PostgreSQL (SQLAlchemy/Alembic/psycopg); SQLite not supported substitute per README | `README.md` |

---

## Dataset coverage (electricity, `energy_met`, MU) — verify in cited reports
- Daily state-level series loaded/validated in code via `src/poweriq/forecasting/data.py` (filters: `metric_name='energy_met'`, `district_id IS NULL`, `geography_level='state'`, unit expected MU).  
- Coverage and gaps discussed in: `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md`, `research/eda/ELECTRICITY_DATA_PROFILE.md`, `research/TGSLDC_HISTORICAL_COVERAGE_REPORT.md`, `research/forecasting/FORECASTING_DATA_READINESS.md`.  
- **Known global gaps mentioned in code comments/docs context:** 2022-02-14 and 2022-07-23 absent in historical series checks (see `validate_energy_met_series` behavior described in `src/poweriq/forecasting/data.py` and related reports). **Exact full coverage ranges:** confirm from the EDA/coverage reports above (do not guess).

---

## Units and target
- **Primary daily forecast target:** `energy_met`, unit **MU** (megawatt-hours/MU as used in project docs). Source: `README.md`, `src/poweriq/forecasting/*`, API responses (`unit`: `"MU"`).  
- **Do not mix:** energy (MU) vs demand peaks in MW in forecasting narrative except where explicitly compared in source docs (project states “do not mix…” in README notes context).

---

## Forecasting methodology (daily, one-day-ahead)
- **Horizon:** 1 calendar day ahead (documented in API/docs, e.g. `research/forecasting/EVALUATION_METHODOLOGY.md`, `README.md`).  
- **Splits (chronological, as documented in evaluation methodology / final model docs):** Train **2020-01-01 – 2023-12-31**, Validation **2024-01-01 – 2025-12-31**, Test **2026-01-01 – 2026-12-10** (verify in `research/forecasting/EVALUATION_METHODOLOGY.md` and `research/forecasting/PHASE_7_4_FINAL_MODEL_SELECTION.md` / `FINAL_MODEL_COMPARISON.md`).  
- **Leakage rules:** time-ordered splits, features from information available at forecast origin, scalers fit on train only (per methodology docs).  
- **Metrics (primary/secondary):** MAE primary (MU), RMSE, WAPE%; MAPE/sMAPE caveats noted in `research/forecasting/EVALUATION_METHODOLOGY.md`.

---

## Feature engineering (daily) — high level
Documented in `research/forecasting/PHASE_7_1_FEATURE_ENGINEERING.md` and implemented in `src/poweriq/forecasting/features.py` (lags such as 1,2,3,7,14,21,28 days; rolling means/std windows; calendar features incl. cyclical encodings; time index). Exact feature list/order: see that report and model metadata (`models/forecasting/lasso_energy_met_pipeline_metadata.json`).

---

## Models evaluated (daily)
Summarized in `research/forecasting/FINAL_MODEL_COMPARISON.md`, `PHASE_5_*`, `PHASE_6_*`, `PHASE_7_2_*`, `PHASE_7_3_*`:
- Baselines: naive, weekly/annual seasonal naive (context), moving average (see baseline docs).
- Statistical: e.g. ARIMA/SARIMA/ETS experiments (see Phase 6 docs).
- ML linear: LinearRegression, Ridge, Lasso (Pipeline with StandardScaler).  
- ML trees: RandomForest, HistGradientBoosting (see Phase 7.3).

**Final daily selected model (documented):** **Lasso Regression (alpha = 0.001)** in a pipeline `StandardScaler + Lasso` (sklearn). See `research/forecasting/PHASE_7_4_FINAL_MODEL_SELECTION.md`, `PHASE_8_ROBUSTNESS_AND_FINALIZATION.md`, `FINAL_MODEL_COMPARISON.md`, and saved artifacts under `models/forecasting/`.

**Reported test performance (from `research/forecasting/FINAL_MODEL_COMPARISON.md` summary, aligned/common comparisons as described there):** Lasso best on test in that summary with **MAE ~6.744 MU**, **RMSE ~9.819 MU**, **WAPE ~2.448%** (context: n and alignment caveats stated in that document). **Always verify against the CSV/JSON artifacts listed in that doc.**

**Robustness:** Phase 8 and related docs describe robustness/temporal stability/alpha sensitivity and statistical comparison notes (e.g. MBB/HAC–DM context in those reports) — report only what is written there.

---

## Monthly forecasting (separate capability)
- Doc: `research/forecasting/PHASE_12_MONTHLY_FORECASTING.md`, API `src/poweriq/api/routes/monthly_forecast.py`, service `src/poweriq/api/services/monthly_forecast_service.py`, aggregation `src/poweriq/forecasting/monthly_data.py`, models `monthly_models.py`.
- **Approach (documented):** monthly totals aggregated from complete daily months only (no imputation/fabrication). Baselines evaluated include naive last month, **seasonal naive lag 12**, moving average(3); **selected in that phase:** **Seasonal Naive (lag 12)** based on the documented test-window comparison (see Phase 12 doc for exact numbers and limitations, e.g. no separate validation set for that selection stated there).
- API: `GET /api/v1/forecast/monthly` (returns forecast month, predicted MU/month, latest complete month, coverage/partial-month notes, limitations, timestamps in IST context as implemented). Frontend shows a “Monthly Energy Forecast” section (current simplified UI per repo state).

---

## Backend API (implemented routes — verify in code)
From `src/poweriq/api/main.py` and route files:
- Forecast: `GET /api/v1/forecast/health`, `GET /api/v1/forecast/latest`, `GET /api/v1/forecast/model`, `GET /api/v1/forecast/monthly` (and `/` variant).  
- Analytics: `GET /api/v1/analytics/energy/daily`, `GET /api/v1/analytics/energy/monthly`, `GET /api/v1/analytics/energy/yearly`, `GET /api/v1/analytics/energy/availability`.  
Details (params/fields): see route Pydantic/handlers and `research/forecasting/PHASE_9_*` docs.

---

## Frontend (current simplified UI — verify in `frontend/src/App.tsx`)
- Navigation tabs (current): **Overview, Daily Analytics, Monthly Analytics, Forecasting** (Model Insights / Data Quality removed from main nav per recent UI changes documented in git history; see commit messages).  
- Tech: React + TypeScript + Vite (`README.md`, `frontend/`), charts via Recharts (per `README.md`/code).  
- Shows daily/monthly/yearly analytics views, daily next-day forecast panel (with compact model metadata), monthly forecast panel, freshness indicator in header, refresh behavior — confirm exact text/behavior in `frontend/src/App.tsx`.

---

## Testing (as reported in docs / recent commits context)
- Backend: `PYTHONPATH=src .venv/bin/python -m pytest -v` (documented in `README.md`). Historical reports cite runs such as “59 passed, 1 skipped, 2 warnings” in Phase 10/11/12 notes (e.g. `research/PHASE_10_*`, Phase 11.2.1 addendum) — **re-run locally for current numbers**; do not copy blindly without noting date/context.
- Frontend: `cd frontend && npm test`, `npm run build` (documented in QA docs).  
- Integration tests require PostgreSQL + `TEST_DATABASE_URL` per `README.md`.

---

## Refresh / demo workflow (daily TGSLDC)
- Scripts: `scripts/fetch_tgsldc_range.py`, `scripts/run_ingestion.py`, `scripts/refresh_tgsldc_data.py` (download-once behavior documented in `research/forecasting/PHASE_11_2_LIVE_DATA_REFRESH.md`).  
- Forecast target is always `latest actual observation date + 1 day`; freshness is computed in API/UI per documented IST rules (see Phase 11.2 docs).

---

## Limitations (must be stated in report)
From `README.md` and forecasting docs (examples): state-level daily only; no public district hourly electricity demand; weather not used in final daily model (and limited coverage); monthly history short; monthly selection limitations noted in Phase 12; no automatic scheduled refresh described as implemented in that phase; research prototype scope. Use the exact limitations lists in `README.md`, Phase 11.2, Phase 12, and EDA docs.
