# Phase 9.1 — Live Forecasting API Verification (Dev DB)

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Commit (at verification):** `b57ecb6` (with local uncommitted changes only if any; this doc added in this phase)

## 1. Environment and DB
- `.env` present in repo root; `DATABASE_URL` set (not printed). Loaded via `dotenv` in verification steps.
- PostgreSQL reachable from local environment. State-level `energy_met` (TGSLDC `tgslcc_psp`, `district_id IS NULL`, `geography_level='state'`) queried successfully.

## 2. Data summary (from live query)
- Observations loaded: **2534** (via `poweriq.forecasting.data.load_energy_met_state_series`).
- `min(observation_date)`: **2020-01-01**
- `max(observation_date)`: **2026-12-10**

## 3. Feature availability (for prediction)
- `ForecastService.forecast_latest()` computed `forecast_origin_date = 2026-12-10`, `target_date = 2026-12-11` (next calendar day).
- Feature construction used `build_features_for_prediction` with strict rules (exact lag dates, complete rolling windows, no imputation). No missing required features reported; prediction succeeded.
- Feature names/order validated against model metadata (`models/forecasting/lasso_energy_met_pipeline_metadata.json`).

## 4. API verification (via FastAPI TestClient, real DB + loaded model artifact)
- `GET /api/v1/forecast/health` → 200: `{"status":"ok","model_loaded":true,"model_name":"Lasso (sklearn Pipeline: StandardScaler + Lasso)","target_metric":"energy_met","target_unit":"MU"}`
- `GET /api/v1/forecast/model` → 200 (model metadata returned; evaluation metrics referenced to research docs, not live metrics).
- `GET /api/v1/forecast/latest` → 200:
  - `forecast_date`: **2026-12-11**
  - `forecast_origin_date`: **2026-12-10**
  - `predicted_energy_consumption_mu`: **254.3799579963947**
  - `unit`: **MU**
  - `model_name`: **Lasso (sklearn Pipeline: StandardScaler + Lasso)**
  - `model_version_or_config`: **alpha=0.001**
  - `forecast_horizon`: **1 calendar day ahead**
  - `data_availability_note`: "Used observed data up to 2026-12-10; required lags/rolling windows checked (no imputation)."

## 5. Limitations / notes
- Verification used the local development database and the committed Phase 8 pipeline artifact. No production data modified.
- If future gaps appear in required lag/rolling windows, `/latest` will return 422 with an explanatory message (by design).
- Credentials and full DB URLs were not logged or included here.

## 6. Reproduction (high level)
```bash
cd /home/nitheesha/Telangana-PowerIQ
# ensure .env has DATABASE_URL and venv deps installed
PYTHONPATH=src .venv/bin/python -c "from dotenv import load_dotenv; load_dotenv(); ..."  # see steps above
# or run API: PYTHONPATH=src .venv/bin/uvicorn poweriq.api.main:app --reload
```
