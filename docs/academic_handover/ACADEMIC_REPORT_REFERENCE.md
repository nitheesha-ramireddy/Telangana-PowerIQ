# Academic Report Reference (for the report writer)

This guide helps someone write the project report using **only** repository evidence.

---

## Suggested report structure (adapt to your institution)
1. Title Page (institution-specific; **do not invent** details)
2. Certificate
3. Declaration
4. Acknowledgement
5. Abstract
6. Table of Contents
7. List of Figures
8. List of Tables
9. Introduction
10. Literature Survey / Related Work (use only references you can justify; repo lists some notes in `research/forecasting/FORECASTING_RESEARCH_REFERENCES.md` but **verify citations**)
11. Problem Statement and Objectives
12. Dataset and Data Collection
13. Exploratory Data Analysis
14. Methodology (forecasting + system)
15. System Architecture
16. Implementation
17. Results and Discussion
18. Testing and Verification
19. Limitations and Future Scope
20. Conclusion
21. References
22. Appendices

---

## Chapter-by-chapter guidance

### Abstract
- Summarize: Telangana state-level daily TGSLDC `energy_met` (MU) analytics + daily next-day Lasso forecast + separate monthly Seasonal Naive forecast + FastAPI + React dashboard. Include **one or two verified metrics** from `research/forecasting/FINAL_MODEL_COMPARISON.md` and Phase 12 summary. State scope limits (state-level daily, no weather in final daily model, research prototype).

### Introduction
- Read: `README.md`, `research/PHASE_1_FEASIBILITY_REPORT.md`, `PROJECT_HANDOVER_GUIDE.md` Ch.1.  
- Include: problem motivation, objectives, scope boundaries (no district hourly public data, no real-time monitoring).

### Literature Survey
- Use `research/forecasting/FORECASTING_RESEARCH_REFERENCES.md` as a **starting point only**; verify every citation independently. Do not add fabricated papers.

### Problem Statement and Objectives
- Read: `README.md`, `research/PHASE_4_FORECASTING_FEASIBILITY.md`, handover Ch.2.

### Dataset and Data Collection
- Read: `research/DATA_SOURCE_AUDIT.md`, `research/DATA_COLLECTION_METHODOLOGY.md`, `research/DATA_DICTIONARY.md`, `research/TGSLDC_HISTORICAL_COVERAGE_REPORT.md`, `README.md`.  
- Include: TGSLDC XLSX flow, parsing/validation/ingestion scripts (`scripts/*`, `src/poweriq/*`), PostgreSQL storage notes.  
- Weather: describe Open-Meteo scope and **explicitly state it was not used in the final daily Lasso model** (cite `research/eda/WEATHER_DATA_PROFILE.md`, `DATA_OVERLAP_ANALYSIS.md`).

### Exploratory Data Analysis
- Read: `research/eda/*`. Include coverage charts/tables referenced in those files; cite file paths.

### Methodology
- Read: `research/forecasting/EVALUATION_METHODOLOGY.md`, `PHASE_7_1_FEATURE_ENGINEERING.md`, Phase 4–6 summaries.  
- Include: chronological splits (train/val/test dates as written), leakage rules, metrics (MAE/RMSE/WAPE and caveats), feature list summary with reference to `features.py` and metadata JSON.

### System Architecture
- Read: `README.md`, `src/poweriq/api/main.py`, `frontend/vite.config.ts`, handover Ch.10 (Mermaid). Describe actual stack: FastAPI, PostgreSQL, SQLAlchemy/Alembic, React/Vite/TypeScript, Recharts, joblib/scikit-learn for model loading.

### Implementation
- Backend: route files in `src/poweriq/api/routes/`, services, `forecasting/data.py`, `features.py`.  
- Frontend: `frontend/src/App.tsx`, `frontend/src/lib/api.ts`.  
- Refresh: `scripts/refresh_tgsldc_data.py`, Phase 11.2 doc.  
- Monthly: Phase 12 doc + monthly modules/routes.

### Results and Discussion
- Daily: `research/forecasting/FINAL_MODEL_COMPARISON.md`, `PHASE_7_4_*`, `PHASE_8_*`, cite CSV/JSON artifacts listed there. Report **Lasso (alpha=0.001)** pipeline as final daily model with verified test metrics from those sources.  
- Monthly: `research/forecasting/PHASE_12_MONTHLY_FORECASTING.md` (Seasonal Naive lag 12, baselines, limitations).  
- Discuss limitations (state-level daily, short monthly history, no weather in final model, prototype).

### Testing
- Read: `README.md`, `research/PHASE_9_*`, `research/PHASE_10_*`, Phase 11.2 addendum. List commands run and **state counts only if you re-verified** or clearly attribute to a dated doc.

### Limitations and Future Scope
- Pull from `README.md` Known limitations, Phase 11.2, Phase 12, EDA docs. Label future work as proposed.

### Conclusion
- Synthesize achieved outcomes only (handover Ch.17).

---

## Important Instructions for the Report Writer (must follow)
- **Do not fabricate** references, citations, university/guide/student names, or dates not in the repo.
- **Do not** describe planned features as completed; distinguish clearly using docs and git history.
- **Do not** call predictions “actual consumption.”
- **Do not** claim district-level forecasting or real-time monitoring.
- **Do not** claim weather-based daily forecasting in the final model.
- **Do not** mix MU and MW units.
- **Do not** invent model metrics; copy only verified numbers with source paths.
- **Do not** omit limitations stated in the repo.
- **Do not** make unsupported causal claims.
- If documents disagree, note the disagreement (see `DOCUMENTATION_AUDIT.md`) and prefer the most specific primary source (code + cited result artifacts) when describing implementation behavior.
