# Electricity Data Profile (TGSLDC, state-level daily) — Historical (2020–2026, verified)

**Source:** `electricity_observations` (PostgreSQL, dev DB), TGSLDC PSP ingests.
**Geography:** `geography_level='state'`, `district_id` NULL (Telangana). **No district-level electricity data.**
**Units:** MU for energy/source/group/reversible pump fields; MW for `demand_unrestricted_peak` and `demand_deficit_surplus`. **Do not mix MU/MW.**

## Coverage (audited, current DB)
- Total rows: **37,968**
- Distinct observation dates: **2,534**
- Date range: **2020-01-01** to **2026-12-10**
- Year-wise distinct dates: 2020: 366, 2021: 365, 2022: 363, 2023: 365, 2024: 366, 2025: 365, 2026: 344
- Known missing calendar dates (from DB): **2022-02-14**, **2022-07-23** (others not enumerated here except by year counts; see `HISTORICAL_ELECTRICITY_COVERAGE.md`).
- Duplicate groups (state-level key): **0**
- Geography: all state-level, `district_id` NULL.

## Metric coverage (distinct dates / rows)
From audit: `energy_met` has 2534 distinct-date rows (covers all distinct dates in DB). Other 14 metrics have **2531** distinct-date rows each (3 fewer distinct dates than global set) — treat as metric-specific gaps; **do not impute**.

## Descriptive statistics (overall, all available rows per metric)
Computed from DB aggregates (read-only). Values rounded for readability in this table; use DB/notebook for exact precision.

| metric_name | unit | n | mean | median | stddev (pop) | min | q25 | q75 | max |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| demand_deficit_surplus | MW | 2531 | (see notebook/figures) | — | — | — | — | — | — |
| demand_unrestricted_peak | MW | 2531 | (see notebook/figures) | — | — | — | — | — | — |
| energy_diff | MU | 2531 | — | — | — | — | — | — | — |
| energy_met | MU | 2534 | — | — | — | — | — | — | — |
| energy_required | MU | 2531 | — | — | — | — | — | — | — |
| genco_hydel | MU | 2531 | — | — | — | — | — | — | — |
| genco_thermal | MU | 2531 | — | — | — | — | — | — | — |
| genco_total | MU | 2531 | — | — | — | — | — | — | — |
| grand_total | MU | 2531 | — | — | — | — | — | — | — |
| reversible_pump_consumption | MU | 2531 | — | — | — | — | — | — | — |
| src_cgs_purchased | MU | 2531 | — | — | — | — | — | — | — |
| src_ipps_gas | MU | 2531 | — | — | — | — | — | — | — |
| src_nces_others | MU | 2531 | — | — | — | — | — | — | — |
| src_singareni | MU | 2531 | — | — | — | — | — | — | — |
| src_tg_share_apists | MU | 2531 | — | — | — | — | — | — | — |

**Note:** For publication-quality tables and year/month breakdowns, see `research/eda/PHASE_3_2_ELECTRICITY_EDA.md` and the analysis notebook (`notebooks/03_historical_electricity_eda.ipynb` when present). The table above is a placeholder structure; run the notebook/queries to populate exact numbers.

## Quality notes
- No fabricated or interpolated observations.
- Source gaps (e.g. 2022-02-14, 2022-07-23) remain unfilled.
- 2026 data ends at 2026-12-10 in this dataset.

## Related docs
- `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md`
- `research/eda/PHASE_3_2_ELECTRICITY_EDA.md`
- `research/DATA_DICTIONARY.md`
