# Phase 10 — Frontend Dashboard

**Date:** 2026-12-14  
**Branch:** `feat/phase-3-2-historical-eda`  
**Status:** React + TypeScript + Vite dashboard implemented; integrated with existing FastAPI endpoints.

## 1. Repository/frontend architecture discovered
- No frontend existed prior to Phase 10 (no `package.json`, no Vite/Next.js/CRA config in repo root). Backend is FastAPI under `src/poweriq/api/` with routes for forecasting and analytics.
- Chosen stack: **React 18 + TypeScript + Vite** (lightweight, matches “prefer React+TS+Vite if no existing frontend”). Styling via plain CSS (`src/styles.css`) with a restrained light theme. Charts via **Recharts**. Tests via **Vitest + Testing Library**.

## 2. How to run (local)
### Backend
```bash
cd /home/nitheesha/Telangana-PowerIQ
# ensure .env has DATABASE_URL, venv deps installed (including fastapi/uvicorn)
PYTHONPATH=src .venv/bin/uvicorn poweriq.api.main:app --reload --host 127.0.0.1 --port 8000
```
API base: `http://127.0.0.1:8000` (docs at `/docs`).

### Frontend
```bash
cd /home/nitheesha/Telangana-PowerIQ/frontend
npm install
npm run dev
```
Vite dev server proxies `/api` to `http://127.0.0.1:8000` (see `vite.config.ts`). Open the printed local URL (typically `http://localhost:5173`).

### Production build
```bash
cd /home/nitheesha/Telangana-PowerIQ/frontend
npm run build
npm run preview   # optional
```

## 3. Dashboard sections (implemented)
- **Overview KPIs**: latest recorded MU (from latest daily observation in loaded range context), next-day forecast MU (from `/api/v1/forecast/latest`), total observations, missing calendar dates count (from `/api/v1/analytics/energy/availability`). Shows loading/error states.
- **Historical analytics**: daily line chart (date range selector), monthly bar chart (recent months), yearly bar chart. Uses `/api/v1/analytics/energy/daily|monthly|yearly`. Notes that monthly/yearly totals are sums of available daily observations (no imputation); missing dates in daily range are listed when present.
- **Next-day forecasting**: displays forecast value, target/origin dates, model name/config, horizon, API note; explicitly states estimate (not observation).
- **Model info & evaluation (documented)**: shows model metadata from `/api/v1/forecast/model` and a static table of documented validation/test metrics (Naive/SARIMA/Lasso) with caveats (not universal superiority, historical experiment context).
- **Data quality & coverage**: from `/api/v1/analytics/energy/availability` (first/last dates, counts, missing list, source). States missing observations not imputed.

## 4. API integration
- Centralized client in `frontend/src/lib/api.ts` calling relative paths (`/api/v1/...`) so Vite proxy works in dev. Endpoints used: forecast health/latest/model, analytics daily/monthly/yearly/availability.

## 5. Tests and build results
- Frontend: `npm test` (Vitest) — 1 test passed (App render + mocked API). `npm run build` — production build succeeded (chunk-size warnings only).
- Backend: `PYTHONPATH=src .venv/bin/python -m pytest -v` — 59 passed, 1 skipped, 2 warnings.

## 6. Known limitations
- No authentication; intended for local/research use. Charts use Recharts with simple rendering; very large ranges may be slow. Historical “actual vs predicted” time series beyond the single next-day forecast is not provided by backend (no stored historical prediction series). CORS not added to backend (dev uses Vite proxy).
