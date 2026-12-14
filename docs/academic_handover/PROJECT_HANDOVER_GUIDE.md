# Telangana PowerIQ — Academic Project Handover Guide

This document is written for a reader who has **basic programming knowledge** but is **new to this repository**. It explains what the project does, how it was built, what data and models were used, how the system works, and what the verified results are—using the repository as the source of truth.

> **Sources of truth:** When in doubt, check the files referenced in each section and the [`DOCUMENTATION_INDEX.md`](./DOCUMENTATION_INDEX.md). Do not invent numbers, dates, or features not present in the repo.

---

## Chapter 1 — Project Introduction

### What is Telangana PowerIQ?
Telangana PowerIQ is a **research-oriented web application** for **electricity consumption analytics and forecasting** focused on **Telangana (India), at state level, using daily data** (as documented in `README.md` and Phase 1–2 research). It combines:

- A **PostgreSQL-backed** data layer populated from **TGSLDC Power Supply Position** public XLSX exports (state-level daily observations).
- A **FastAPI** backend exposing analytics and forecasting APIs.
- A **React + TypeScript (Vite)** dashboard for visualization and interaction.

### Why was it developed?
The project was developed to (1) organize and analyze verified public electricity records for Telangana, (2) build and evaluate time-series forecasting methods for **daily** electricity consumption (`energy_met`, MU), and (3) provide an interpretable dashboard and APIs for exploration and demonstration (see `README.md`, `research/PHASE_1_FEASIBILITY_REPORT.md`, `research/forecasting/FORECASTING_METHODS_REVIEW.md`).

### What problem does it address?
- Making **historical daily state-level electricity consumption** accessible through structured storage, validation, and charts/APIs.
- Producing **short-horizon forecasts** (daily next-day, and a separate monthly total forecast approach) with transparent methodology and documented limitations.
- Supporting **repeatable refresh** of new TGSLDC data into the database (manual workflow documented in Phase 11.2).

### Who might benefit?
- Students and reviewers studying applied data engineering + forecasting on a real public dataset.
- Analysts/researchers who want a **state-level daily** view and a documented evaluation trail.
- Not intended as an operational control-room or billing system.

### Main objectives (from repo intent)
- Collect, validate, and store TGSLDC daily state data.
- Perform EDA and document data quality/gaps.
- Compare forecasting approaches (baselines → statistical → ML) with leakage-safe evaluation for **one-day-ahead** `energy_met`.
- Select and persist a final daily model (documented as **Lasso pipeline**) and expose forecasts via API + dashboard.
- Add **monthly total forecasting** as a separate capability (documented in Phase 12).
- Provide documentation for reproducibility and academic reporting.

### Scope (what it does)
- **State-level daily** electricity analytics (`energy_met` and related TGSLDC daily metrics stored in the project, as per data dictionary/models).
- **Daily next-day forecast** of `energy_met` (MU) using the committed Lasso model pipeline (served by API).
- **Monthly total forecast** (MU for a forecast month) using the documented Seasonal Naive (lag 12) approach over complete monthly totals (API + dashboard section).
- Manual **data refresh** workflow (`scripts/refresh_tgsldc_data.py`, documented in Phase 11.2).
- Read-only analytics endpoints for daily/monthly/yearly aggregations and availability.

### What it does not do (important)
- **No district-wise hourly electricity demand forecasting** from public sources in this project (explicitly stated in `README.md` and Phase 1 docs).
- **No real-time power-grid monitoring**.
- **No electricity billing** or customer-facing billing features.
- **No weather-based forecasting in the final daily model** (weather data may exist in repo for exploration but is not an input to the committed daily Lasso forecast described in docs).
- **No automatic scheduled refresh** described as implemented in current phases (refresh is manual CLI workflows).
- **No retraining of the committed daily Lasso model** as part of normal API operation; model artifacts are loaded from `models/forecasting/`.

---

## Chapter 2 — Problem Statement and Objectives
### Problem statement (academic-style, grounded in repo)
Telangana’s publicly available electricity supply position data is released as **state-level daily** records (TGSLDC). Stakeholders and researchers need (a) reliable access to cleaned, queryable historical series, (b) transparent exploration of trends, gaps, and data quality, and (c) **short-horizon forecasts** that are evaluated honestly (chronological splits, no leakage, clear metrics) rather than ad hoc. The project addresses this by building a reproducible pipeline from raw TGSLDC files to a PostgreSQL store, performing EDA, systematically comparing forecasting methods for **one-day-ahead `energy_met` (MU)**, operationalizing the selected model behind a FastAPI + React stack, and adding a **separate monthly total forecast** with explicit handling of incomplete months.

### Objectives
- Ingest and validate TGSLDC daily state data into PostgreSQL with idempotent behavior (documented in Phase 2 and refresh docs).
- Characterize coverage, missingness, anomalies, and metric definitions through EDA reports.
- Define a leakage-safe forecasting workflow (splits, features, metrics) and compare baselines/statistical/ML models; finalize a daily model with documented robustness checks.
- Expose read-only analytics and forecasts through REST APIs and a dashboard for demonstration.
- Enable manual refresh of new TGSLDC data and surface forecast freshness/origin metadata.

---

## Chapter 3 — Dataset and Data Sources
### Electricity data (TGSLDC Power Supply Position)
- **Source:** TGSLDC public XLSX exports (Power Supply Position). See `README.md`, `research/DATA_SOURCE_AUDIT.md`, `research/DATA_COLLECTION_METHODOLOGY.md`.
- **Collection:** download via collector logic (e.g. `src/poweriq/collectors/tgsldc_collector.py`, scripts such as `scripts/fetch_tgsldc_range.py`, `scripts/run_ingestion.py`, `scripts/refresh_tgsldc_data.py`).
- **Parsing/validation:** parser and validation modules under `src/poweriq/parsers/` and `src/poweriq/validation/` (referenced in Phase 2 and refresh docs).
- **Storage:** PostgreSQL tables/models under `src/poweriq/storage/` (e.g. `models.py`, ingestion helpers). Idempotency is enforced via database constraints/logic as described in Phase 2 and `PHASE_11_2_LIVE_DATA_REFRESH.md`.
- **Granularity/scope:** **state-level daily** aggregates (no public district-wise hourly electricity demand in scope per Phase 1). Confirm metric names/units in `research/DATA_DICTIONARY.md`.
- **Key metric for forecasting:** `energy_met` in **MU** (megawatt-hours/MU as used in project terminology). Other TGSLDC metrics may be stored but the documented daily forecast target is `energy_met`.
- **Quality:** missing dates and validation issues are documented in EDA and data quality reports (e.g. `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md`, `research/DATA_QUALITY_REPORT.md`). Do not impute/fabricate values in analysis or in the described pipelines.

### Weather data (Open-Meteo)
- **Source:** Open-Meteo Historical Weather API (model/reanalysis-derived; **not** direct district weather-station measurements). Documented in `README.md` and `research/eda/WEATHER_DATA_PROFILE.md`, `research/DISTRICT_COORDINATE_SOURCES.md`.
- **Scope:** **Hyderabad only** with verified representative coordinates recorded in the project (other districts not verified for coordinates). Cached/raw handling described in README.
- **Use in forecasting:** **Not used** as inputs to the final daily Lasso forecasting model described in the repository. Overlap analysis is discussed in `research/eda/DATA_OVERLAP_ANALYSIS.md`. Any exploratory use must be described cautiously.

### Distinguishing electricity vs weather
Always state: electricity = TGSLDC state daily `energy_met` (MU); weather = Open-Meteo-derived variables for Hyderabad context only, not fed into the committed daily forecast model.

---

## Chapter 4 — Data Collection and Preprocessing (as implemented/documented)
Typical pipeline (see `README.md`, Phase 2 docs, refresh docs):

1. **Download** TGSLDC XLSX for a date range (collector). Raw files stored under `data/raw/electricity/tgsldc/` (gitignored).
2. **Parse** XLSX into normalized rows (`src/poweriq/parsers/tgsldc_parser.py`).
3. **Validate** rows (checks, missing dates in range reported, etc.) via `src/poweriq/validation/tgsldc_validation.py`.
4. **Ingest** into PostgreSQL (`scripts/run_ingestion.py`, `src/poweriq/storage/ingest_tgsldc.py`), creating/updating records idempotently.
5. **Refresh workflow** (`scripts/refresh_tgsldc_data.py`) may compute defaults (e.g. Asia/Kolkata “today”), perform download/parse/validate, summarize inserts/skips, support dry-run, and reuse downloaded artifacts to avoid redundant downloads (documented in Phase 11.2.1).
6. **Audits**: read-only checks and reports in `research/` (coverage, quality, anomalies).

**Do not invent** steps not present in code/docs (e.g. do not claim weather was merged into the daily Lasso feature set unless a repo file proves it).
---

## Chapter 5 — Exploratory Data Analysis (summary guidance)
Key EDA artifacts (see `research/eda/`):
- `ELECTRICITY_DATA_PROFILE.md`, `HISTORICAL_ELECTRICITY_COVERAGE.md`, `PHASE_3_2_ELECTRICITY_EDA.md` — distributions, coverage, missing dates context.
- `WEATHER_DATA_PROFILE.md`, `DATA_OVERLAP_ANALYSIS.md` — weather scope and overlap with electricity timeline (reinforces why weather not used in final daily forecast).

Report writers should: state observed date ranges and gaps as documented, distinguish metric availability, and cite figures/tables inside those Markdown files (and any CSVs referenced there) rather than memorizing numbers.

---

## Chapter 6 — Forecasting Methodology (daily, `energy_met`, MU)
From `research/forecasting/EVALUATION_METHODOLOGY.md`, `FORECASTING_DATA_READINESS.md`, and Phase 4–8 docs:

- **Task:** one-day-ahead forecast of `energy_met` (MU), state-level daily.
- **Splits (documented):** Train 2020-01-01–2023-12-31; Validation 2024-01-01–2025-12-31; Test 2026-01-01–2026-12-10 (chronological). Adjustments/notes for gaps are described in methodology docs.
- **Leakage prevention:** features use only information available at forecast origin; scalers/parameters fitted on training data only (per pipeline design).
- **Missing targets/dates:** do not impute targets; evaluation excludes points that cannot be formed per rules (see methodology). Known historical gaps (e.g. 2022-02-14, 2022-07-23 referenced in code/docs) are part of reality.
- **Metrics:** primary **MAE** (MU), secondary **RMSE**, **WAPE (%)**; **MAPE/sMAPE** used with caution where noted (e.g. zeros/definition issues discussed in methodology).

Feature engineering details: `research/forecasting/PHASE_7_1_FEATURE_ENGINEERING.md` and `src/poweriq/forecasting/features.py` (lags, rolling means/stds, calendar/cyclical features, time index). The committed model expects features in the order stored in `models/forecasting/lasso_energy_met_pipeline_metadata.json`.

---

## Chapter 7 — Models Implemented and Compared (daily)
See `research/forecasting/FINAL_MODEL_COMPARISON.md` and phase-specific docs:

- **Baselines (Phase 5):** naive, weekly seasonal naive, annual seasonal naive (with caveats noted), moving average variants as documented.
- **Statistical (Phase 6):** ARIMA/SARIMA/ETS experiments summarized in Phase 6 docs.
- **ML linear (Phase 7.2):** LinearRegression, Ridge, Lasso with `StandardScaler` pipelines; hyperparameters/selective choices documented (e.g. Ridge/Lasso alphas selected by validation MAE as reported).
- **ML trees (Phase 7.3):** RandomForest, HistGradientBoosting with grids searched by validation MAE as documented.

Report what each doc states; do **not** claim universal superiority beyond the documented comparisons.

---

## Chapter 8 — Model Evaluation and Final Selection (daily)
- **Primary comparison summary:** `research/forecasting/FINAL_MODEL_COMPARISON.md` (with caveats about aligned/common-date comparisons vs phase reports).
- **Final selection:** `research/forecasting/PHASE_7_4_FINAL_MODEL_SELECTION.md`, finalized in `research/forecasting/PHASE_8_ROBUSTNESS_AND_FINALIZATION.md`.
- **Selected (documented):** **Lasso Regression, alpha 0.001**, implemented as `Pipeline(StandardScaler(), Lasso(...))` saved as `models/forecasting/lasso_energy_met_pipeline.joblib` with metadata JSON.
- **Reported test metrics (from FINAL_MODEL_COMPARISON summary, verify artifacts):** e.g. MAE ~6.744 MU, RMSE ~9.819 MU, WAPE ~2.448% on the aligned test comparison described there. Robustness analyses (temporal stability, sensitivity, bootstrap/DM context where written) are in Phase 8 and related docs—report carefully, no invented significance claims.
---

## Chapter 9 — Monthly Forecasting
From `research/forecasting/PHASE_12_MONTHLY_FORECASTING.md`, `src/poweriq/forecasting/monthly_*`, API route/service:

- Aggregates daily `energy_met` into calendar-month totals using **only actual observed days**; months with missing days are **incomplete** and not treated as full totals.
- Approaches investigated: direct monthly baselines (naive last month, **seasonal naive lag 12**, moving average 3); recursive daily-aggregation approach noted as investigated/not fully implemented in that phase (see doc).
- **Selected (documented):** **Seasonal Naive (lag 12)** over complete monthly totals, evaluated on a documented test window in Phase 12 (see doc for exact MAE/RMSE/WAPE and limitations). Selection noted as based on that comparison without a separate validation set in that description—state this limitation.
- API: `GET /api/v1/forecast/monthly` returns forecast month (next after latest complete historical month), predicted MU/month, coverage/partial-month info, timestamps (IST), and limitations. Frontend shows a “Monthly Energy Forecast” section.

---

## Chapter 10 — System Architecture
**High-level components (from repo):**
- **Data layer:** PostgreSQL; SQLAlchemy models/migrations under `src/poweriq/storage/`, `migrations/`.
- **Ingestion/collection:** `src/poweriq/collectors/`, `parsers/`, `validation/`, scripts in `scripts/`.
- **Forecasting:** `src/poweriq/forecasting/` (daily features/data/metrics/models utilities, monthly modules).
- **API:** FastAPI app in `src/poweriq/api/main.py`, routers in `src/poweriq/api/routes/`, services in `src/poweriq/api/services/`.
- **Frontend:** React + TypeScript + Vite in `frontend/` (charts via Recharts per README).
- **Artifacts:** committed model files under `models/forecasting/`.

### Mermaid: overall architecture
```mermaid
flowchart LR
  subgraph sources [External sources]
    TGSLDC[TGSLDC PSP XLSX]
    OM[Open-Meteo API]
  end
  subgraph ingest [Ingestion]
    Fetch[Scripts/refresh]
    Parse[Parsers + validation]
    Fetch --> Parse
  end
  subgraph db [PostgreSQL]
    Tables[(electricity/weather tables)]
  end
  subgraph api [FastAPI]
    Routers[forecast / analytics / monthly]
    Services[services + forecasting code]
    Routers --> Services
  end
  subgraph fe [React Vite frontend]
    UI[Dashboard pages/tabs]
  end
  TGSLDC --> Fetch
  OM --> Fetch
  Parse --> Tables
  Tables --> Services
  Services --> Routers
  Routers -->|JSON| UI
```

### Mermaid: daily forecasting pipeline (conceptual)
```mermaid
flowchart TD
  A[Latest daily energy_met in DB] --> B[Load series via data.py]
  B --> C[build_features_for_prediction]
  C --> D[Lasso pipeline joblib]
  D --> E[prediction + metadata + freshness]
  E --> F[GET /api/v1/forecast/latest]
```

### Mermaid: monthly forecasting pipeline (conceptual)
```mermaid
flowchart TD
  A[Complete monthly totals from DB] --> B[monthly_data aggregates]
  B --> C[Seasonal naive lag 12]
  C --> D[forecast month = next after latest complete]
  D --> E[GET /api/v1/forecast/monthly]
```

### Mermaid: frontend–backend flow
```mermaid
sequenceDiagram
  participant U as User
  participant FE as React (Vite)
  participant BE as FastAPI
  participant DB as PostgreSQL
  U->>FE: Open dashboard / click Refresh
  FE->>BE: GET /api/v1/... (via proxy /api)
  BE->>DB: Query via services
  DB-->>BE: Rows/aggregates
  BE-->>FE: JSON
  FE-->>U: Charts, KPIs, forecasts
```

---

## Chapter 11 — Backend API
Documented in route files and Phase 9 docs. **Verify contracts in `src/poweriq/api/routes/*` and `main.py`.**

- `GET /api/v1/forecast/health` — model load status, target/unit info (see `forecast.py`).
- `GET /api/v1/forecast/latest` — latest actual date, origin, target date, generated time (IST), predicted MU, model info, freshness fields (see `LatestForecastResponse`).
- `GET /api/v1/forecast/model` — model family/algorithm/metadata summary (see `ModelInfoResponse`).
- `GET /api/v1/forecast/monthly` — monthly forecast payload (see `monthly_forecast.py`).
- `GET /api/v1/analytics/energy/daily?start_date=&end_date=` — daily series/metadata (see `analytics.py`).
- `GET /api/v1/analytics/energy/monthly?start_date=&end_date=` — monthly aggregates.
- `GET /api/v1/analytics/energy/yearly?start_date=&end_date=` — yearly aggregates.
- `GET /api/v1/analytics/energy/availability` — coverage/availability summary.

Errors: routes raise HTTP exceptions for validation/server errors as coded (e.g. 422/503/500 patterns in route files).

---

## Chapter 12 — Frontend Application
From `frontend/src/App.tsx`, `frontend/src/lib/api.ts`, `README.md`, Phase 10 docs:

- **Tech:** React, TypeScript, Vite; charts via Recharts (per README/deps).
- **Current nav (simplified):** Overview, Daily Analytics, Monthly Analytics, Forecasting (Model Insights/Data Quality removed from main nav in recent UI updates). Confirm in current `App.tsx`.
- **Behavior:** fetches from `/api/*` (Vite proxy in dev per `frontend/vite.config.ts`), shows loading/error states, refresh action reloads data, displays freshness/status and disclaimers as implemented. Daily vs monthly units/labels must be clear (MU/day context in charts vs MU/month in monthly forecast panel).

---

## Chapter 13 — Live Data Refresh
From `research/forecasting/PHASE_11_2_LIVE_DATA_REFRESH.md`, `scripts/refresh_tgsldc_data.py`, `README.md`:

- Manual CLI workflow to fetch/validate/ingest TGSLDC data for a range (defaults may use Asia/Kolkata “today” and latest DB state as documented).
- Idempotent ingestion; does **not** fabricate missing values.
- Dry-run option documented.
- Forecast APIs use **latest available actual observation** in DB to set origin/target (daily) and report freshness; refresh updates data, **does not retrain** the daily Lasso model.
---

## Chapter 14 — Testing and Verification (documented)
From `README.md`, Phase 9–11 docs:

- **Backend:** `PYTHONPATH=src .venv/bin/python -m pytest -v`. Integration tests may require PostgreSQL and `TEST_DATABASE_URL` (see README). Reported historical runs (e.g. “59 passed, 1 skipped, 2 warnings”) appear in several Phase docs—treat as **point-in-time** unless re-run; state the date/context if citing.
- **Frontend:** `cd frontend && npm test`, `npm run build`.
- **Live/API verification:** documented in Phase 9.x and Phase 11.2 addenda (curl/manual checks). Browser automation limitations noted in Phase 10.2 docs.
- Distinguish **automated tests** from **manual verification** in any report.

---

## Chapter 15 — Results and Discussion (how to summarize)
Use only verified numbers from cited reports/artifacts:
- EDA: coverage gaps and profile findings from `research/eda/*`.
- Daily forecasting: baseline/statistical/ML comparisons and final Lasso metrics from `FINAL_MODEL_COMPARISON.md`, Phase 7–8 docs, and CSV/JSON under `reports/forecasting/` where referenced.
- Monthly: Phase 12 results and limitations.
- System: working APIs and dashboard as verified in Phase 9–11 docs (and current code). Avoid overstating generalizability (state-level daily only, limited history for monthly, etc.).

---

## Chapter 16 — Limitations and Future Scope
Examples to state (verify in `README.md`, Phase docs): state-level daily only; no public district hourly electricity demand; weather not used in final daily model and has limited scope; monthly history short and selection caveats; no automated scheduled refresh described; research prototype; potential backend 500 causes historically included missing `.env` loading (fixed) — mention only as historical troubleshooting context if relevant. Future work should be clearly labeled as **not implemented** unless a doc proves otherwise.

---

## Chapter 17 — Conclusion
Write a conclusion based only on achieved, documented outcomes: data pipeline + EDA + evaluated daily models culminating in a documented Lasso pipeline served via API/dashboard, plus a documented monthly Seasonal Naive approach and refresh workflow—emphasizing limitations and the research/prototype nature of the system.
