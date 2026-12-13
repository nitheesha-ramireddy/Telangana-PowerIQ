# Phase 3.2 — Historical Electricity EDA (TGSLDC, 2020–2026)

**Date:** 2026-12-13  
**Scope:** Descriptive analysis of verified TGSLDC state-level daily electricity observations in the development database (no ML/forecasting).  
**Data range (verified):** 2020-01-01 through 2026-12-10 (2,534 distinct dates, 37,968 rows). See `HISTORICAL_ELECTRICITY_COVERAGE.md`.

## 1. Introduction
This report summarizes observed patterns in TGSLDC Power Supply Position daily exports stored in PostgreSQL. All metrics are preserved in original units (MU for energy/source/reversible pump; MW for peak/demand deficit-surplus). **No values were fabricated or interpolated.**

## 2. Dataset overview
- Geography: Telangana state (`district_id` NULL). No district-level electricity data.
- Granularity: daily.
- Metrics: 15 (see Data Dictionary). `energy_met` covers all 2,534 distinct dates; 14 other metrics cover 2,531 distinct dates each (small gaps documented).
- Gaps: 2022-02-14, 2022-07-23 missing; 2026 ends 2026-12-10.

## 3. Data collection coverage (summary)
- 2020: 366 days; 2021: 365; 2022: 363; 2023: 365; 2024: 366; 2025: 365; 2026: 344 (through 2026-12-10). Full details in `HISTORICAL_ELECTRICITY_COVERAGE.md`.

## 4. Data-quality assessment
- Duplicates (state-level unique key): none detected in audit.
- Missingness: documented per-year gaps above and metric-specific small differences (3 dates). Outliers/anomalies should be cross-checked against source ingest reports before causal interpretation.
- Units: never mixed in analysis; MW and MU reported separately.

## 5. Historical energy analysis (MU) — high level
Key metrics to review (from stored data): `energy_required`, `energy_met`, `energy_diff`, `grand_total`, `genco_*`, source breakdowns (`src_*`), `reversible_pump_consumption`.  
**Recommended visuals:** daily trends (long spans use clear scaling; avoid hiding gaps), yearly/monthly aggregates computed only over available dates, with missing periods noted.

## 6. Peak demand analysis (MW)
- `demand_unrestricted_peak`, `demand_deficit_surplus` (MW). Analyze distributions and extremes per year/month using available dates only. Do not compare MW directly to MU totals without a stated time basis (not done here).

## 7. Deficit/surplus analysis
Interpret `energy_diff` and `demand_deficit_surplus` separately per data dictionary/sign conventions in source; report frequencies of positive/negative/zero values from DB queries in extended analysis notebooks.

## 8. Generation/source contribution
Only compute shares when numerators/denominators are semantically compatible (same unit family and reporting basis). Document assumptions; avoid adding incompatible categories blindly.

## 9. Monthly and seasonal patterns
Explore month-of-year patterns across years with sufficient coverage; call out 2022 gaps and partial 2026. No causal claims (weather/external drivers) without independent evidence.

## 10. Statistical findings
Populate detailed tables (mean/median/sd/min/q25/q75/max by metric/year/month) from reproducible queries/notebooks. This document states methodology and caveats; avoid overstating significance from incomplete series.

## 11. Key observations (to be completed from computed outputs)
- Record observed long-run directionality only if supported by coverage.
- Record notable extremes with dates and cross-check against ingest/source reports.

## 12. Limitations
- State-level daily only; no district inference.
- Model/reanalysis weather is separate and spatially limited (Hyderabad) — not analyzed here.
- Missing dates and metric gaps as documented.
- No imputation.

## 13. Conclusion
The database provides a multi-year TGSLDC daily series (2020–2026, through 2026-12-10) suitable for descriptive EDA with explicit gap handling. Further phases (correlation with verified weather, forecasting) require careful alignment and are out of scope here.

## Reproducibility
- Run read-only queries against `DATABASE_URL` (dev). See `notebooks/` for analysis workflows. Figures (when generated) under `reports/eda/figures/`.