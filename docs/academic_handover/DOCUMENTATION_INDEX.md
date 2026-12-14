# Telangana PowerIQ — Academic Report Documentation Index

This index helps a report writer locate the **authoritative Markdown sources** inside the repository. Paths are relative to the repository root (`Telangana-PowerIQ/`).

> **How to use:** Start with [`PROJECT_HANDOVER_GUIDE.md`](./PROJECT_HANDOVER_GUIDE.md) for the full narrative, then open the files listed below for details and evidence.

---

## 1) Top-level project documentation

| Path | What it explains | Phase / stage | Best for report chapter(s) | Type |
|------|------------------|---------------|----------------------------|------|
| `README.md` | Current scope, setup, TGSLDC/Open-Meteo workflows, tests, known limitations, notes on daily + monthly forecasting in API/UI | Cross-cutting (living doc) | Introduction, System setup (appendix), Implementation overview | Primary |

---

## 2) Phase 1–2: feasibility and implementation foundation

| Path | What it explains | Phase / stage | Best for report chapter(s) | Type |
|------|------------------|---------------|----------------------------|------|
| `research/PHASE_1_FEASIBILITY_REPORT.md` | Feasibility of data sources, scope decisions | Phase 1 | Introduction, Problem/Scope, Data sources | Primary |
| `research/PHASE_2_IMPLEMENTATION_REPORT.md` | Data pipeline/storage implementation notes | Phase 2 | Data collection & preprocessing, Architecture | Primary |
| `research/DATA_SOURCE_AUDIT.md` | Audit of candidate sources (what exists/does not) | Phase 1 | Data sources, Limitations | Primary |
| `research/DATA_AVAILABILITY_MATRIX.md` | Availability matrix across sources/metrics/time | Phase 1–2 | Data sources, EDA context | Primary |
| `research/DATA_COLLECTION_METHODOLOGY.md` | Collection approach and constraints | Phase 1–2 | Data collection & preprocessing | Primary |
| `research/DATA_COLLECTION_PLAN.md` | Planned collection steps | Phase 1–2 | Data collection (context) | Supplementary |
| `research/DATA_DICTIONARY.md` | Field/metric definitions and units | Cross-cutting | Dataset, Preprocessing, API | Primary |
| `research/DATA_QUALITY_REPORT.md` | Data quality observations | Phase 2+ | Data quality, Limitations | Primary |
| `research/DISTRICT_COORDINATE_SOURCES.md` | District coordinate provenance (Hyderabad verified; others unverified) | Phase 1–2 | Scope, Weather/data boundaries | Primary |
| `research/RESEARCH_GAPS.md` | Known gaps and open questions | Cross-cutting | Limitations, Future scope | Supplementary |
| `research/TGSLDC_HISTORICAL_COVERAGE_REPORT.md` | Historical coverage findings for TGSLDC | Phase 2/EDA support | Dataset coverage, EDA | Primary |

---

## 3) Phase 3: EDA and audits

| Path | What it explains | Phase / stage | Best for report chapter(s) | Type |
|------|------------------|---------------|----------------------------|------|
| `research/eda/PHASE_3_1_DATA_AUDIT.md` | Data audit summary | Phase 3.1 | EDA, Data quality | Primary |
| `research/eda/PHASE_3_2_ELECTRICITY_EDA.md` | Electricity EDA narrative | Phase 3.2 | EDA | Primary |
| `research/eda/ELECTRICITY_DATA_PROFILE.md` | Electricity dataset profile (stats/coverage) | Phase 3.2 | EDA, Dataset | Primary |
| `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md` | Coverage over time | Phase 3.2 | EDA, Dataset | Primary |
| `research/eda/WEATHER_DATA_PROFILE.md` | Weather profile (Open-Meteo, Hyderabad scope) | Phase 3.2 | Data sources (weather), Limitations | Primary |
| `research/eda/DATA_OVERLAP_ANALYSIS.md` | Overlap between electricity and weather data windows | Phase 3.2 | Why weather not used in final forecasting | Primary |

---

## 4) Phase 4–8: forecasting research (daily `energy_met`, MU)

| Path | What it explains | Phase / stage | Best for report chapter(s) | Type |
|------|------------------|---------------|----------------------------|------|
| `research/forecasting/FORECASTING_DATA_READINESS.md` | Readiness of data for forecasting | Phase 4 | Methodology, Dataset | Primary |
| `research/forecasting/PHASE_4_FORECASTING_FEASIBILITY.md` | Feasibility and target definition | Phase 4 | Methodology, Introduction | Primary |
| `research/forecasting/FORECASTING_METHODS_REVIEW.md` | Review of candidate methods | Phase 4 | Methodology, Literature/approach context | Primary |
| `research/forecasting/FORECASTING_RESEARCH_REFERENCES.md` | Reference notes (if used) | Phase 4 | References (verify before citing) | Supplementary |
| `research/forecasting/FORECAST_TARGET_COMPARISON.md` | Comparison of possible targets (context) | Phase 4 | Methodology | Supplementary |
| `research/forecasting/DATA_ANOMALY_INVESTIGATION.md` | Anomaly checks/investigation | Phase 4/5 support | EDA, Methodology notes | Primary |
| `research/forecasting/EVALUATION_METHODOLOGY.md` | Leakage-safe splits, metrics, rules | Phase 5+ | Methodology, Evaluation | Primary |
| `research/forecasting/PHASE_5_BASELINE_FORECASTING.md` | Baseline models and results | Phase 5 | Baselines, Results | Primary |
| `research/forecasting/BASELINE_PERFORMANCE_COMPARISON.md` | Baseline comparison summary | Phase 5 | Results | Primary |
| `research/forecasting/PHASE_6_1_DIAGNOSTIC_ANALYSIS.md` | Statistical model diagnostics (part 1) | Phase 6 | Statistical models, Discussion | Primary |
| `research/forecasting/PHASE_6_STATISTICAL_FORECASTING.md` | Statistical forecasting runs/results | Phase 6 | Statistical models, Results | Primary |
| `research/forecasting/STATISTICAL_MODEL_DIAGNOSTICS.md` | Diagnostics details | Phase 6 | Appendix/Discussion | Primary |
| `research/forecasting/STATISTICAL_MODEL_COMPARISON.md` | Statistical model comparison | Phase 6 | Results | Primary |
| `research/forecasting/PHASE_6_2_ROBUST_INFERENCE.md` | Robust inference notes | Phase 6 | Robustness | Primary |
| `research/forecasting/PHASE_6_FINAL_SUMMARY.md` | Phase 6 summary | Phase 6 | Results summary | Primary |
| `research/forecasting/PHASE_7_1_FEATURE_ENGINEERING.md` | Feature design (lags, rollings, calendar, trend) | Phase 7.1 | Methodology | Primary |
| `research/forecasting/PHASE_7_2_LINEAR_MODELS.md` | Linear/Ridge/Lasso experiments | Phase 7.2 | ML models, Results | Primary |
| `research/forecasting/PHASE_7_3_TREE_MODELS.md` | Tree/ensemble experiments | Phase 7.3 | ML models, Results | Primary |
| `research/forecasting/PHASE_7_4_FINAL_MODEL_SELECTION.md` | Final daily model selection rationale | Phase 7.4 | Model selection, Results | Primary |
| `research/forecasting/FORECAST_ERROR_STABILITY.md` | Error stability analysis | Phase 7/8 | Robustness, Discussion | Primary |
| `research/forecasting/PHASE_8_ROBUSTNESS_AND_FINALIZATION.md` | Robustness tests, finalization notes | Phase 8 | Robustness, Final model | Primary |
| `research/forecasting/FINAL_MODEL_COMPARISON.md` | Cross-family comparison summary (with caveats) | Phase 7–8 | Results, Model comparison | Primary |

---

## 5) Phase 9–10: backend API, frontend dashboard, verification

| Path | What it explains | Phase / stage | Best for report chapter(s) | Type |
|------|------------------|---------------|----------------------------|------|
| `research/forecasting/PHASE_9_BACKEND_INTEGRATION.md` | Backend/API integration notes | Phase 9 | Backend API, Architecture | Primary |
| `research/forecasting/PHASE_9_1_LIVE_VERIFICATION.md` | Live verification of API/DB flows | Phase 9.1 | Testing/verification | Primary |
| `research/forecasting/PHASE_9_2_HISTORICAL_ANALYTICS_API.md` | Historical analytics API design/results | Phase 9.2 | Backend API, Implementation | Primary |
| `research/forecasting/PHASE_9_3_LIVE_ANALYTICS_VERIFICATION.md` | Live verification of analytics endpoints | Phase 9.3 | Testing/verification | Primary |
| `research/PHASE_10_FRONTEND_DASHBOARD.md` | Frontend dashboard implementation notes | Phase 10 | Frontend, Implementation | Primary |
| `research/PHASE_10_1_DASHBOARD_QA.md` | Dashboard QA notes | Phase 10.1 | Testing | Primary |
| `research/PHASE_10_2_BROWSER_VERIFICATION.md` | Browser verification limits/notes | Phase 10.2 | Testing limitations | Primary |
| `research/PHASE_10_2_LIVE_API_FAILURE_INVESTIGATION.md` | Investigation/fix notes for API 500 issues | Phase 10.2 | Troubleshooting, Testing context | Supplementary |

---

## 6) Phase 11–12: live refresh and monthly forecasting

| Path | What it explains | Phase / stage | Best for report chapter(s) | Type |
|------|------------------|---------------|----------------------------|------|
| `research/forecasting/PHASE_11_2_LIVE_DATA_REFRESH.md` | Refresh workflow, freshness, API/frontend implications | Phase 11.2 | Live refresh, Forecast freshness, Demo ops | Primary |
| `research/forecasting/PHASE_12_MONTHLY_FORECASTING.md` | Monthly aggregation, baselines, selection, API/UI notes | Phase 12 | Monthly forecasting chapter | Primary |

---

## 7) Implementation touchpoints (code) to cite alongside docs

These are not Markdown “report docs” but are the **source of truth** for behavior; cite paths in the report when describing implementation:

- Backend app/routes: `src/poweriq/api/main.py`, `src/poweriq/api/routes/forecast.py`, `src/poweriq/api/routes/monthly_forecast.py`, `src/poweriq/api/routes/analytics.py`
- Forecast services: `src/poweriq/api/services/forecast_service.py`, `src/poweriq/api/services/monthly_forecast_service.py`, `src/poweriq/api/services/analytics_service.py`
- Data/forecasting core: `src/poweriq/forecasting/data.py`, `features.py`, `metrics.py`, `monthly_data.py`, `monthly_models.py`, `monthly_evaluate.py`
- Ingestion/refresh: `scripts/refresh_tgsldc_data.py`, `scripts/run_ingestion.py`, `src/poweriq/storage/ingest_tgsldc.py`
- Frontend: `frontend/src/App.tsx`, `frontend/src/lib/api.ts`, `frontend/vite.config.ts`
- Models/artifacts (committed examples): `models/forecasting/lasso_energy_met_pipeline.joblib`, `models/forecasting/lasso_energy_met_pipeline_metadata.json`

---

## 8) Notes for the report writer

- Prefer **Primary** documents for claims; use **Supplementary** only with caution and verify against code/results.
- When numbers differ across files, record the discrepancy in your report notes and consult [`DOCUMENTATION_AUDIT.md`](./DOCUMENTATION_AUDIT.md).
