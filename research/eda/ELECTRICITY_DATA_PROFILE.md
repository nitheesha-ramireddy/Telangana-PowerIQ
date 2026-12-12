# Electricity Data Profile (TGSLDC, state-level daily)

**Source (observed):** `electricity_observations` (PostgreSQL, dev DB), populated via TGSLDC ingestion pipeline.  
**Geography:** `geography_level='state'`, `district_id` NULL (Telangana).  
**Important:** Values are as stored from parsed TGSLDC exports; units preserved (MU vs MW). Do **not** convert MU↔MW without an explicit time basis and documented method.

## Coverage (audited)
- Total rows: **150**
- Distinct observation dates: **10**
- Date range: **2026-12-01** to **2026-12-10** (inclusive in observed set)
- Rows per date: **15** (one per metric below)
- Missing dates within [2026-12-01, 2026-12-10]: **none observed** (contiguous by calendar dates present)
- Duplicate groups (by natural key components checked): **0**
- NULLs in `observation_date`/`metric_name`/`value`/`unit`: **0 / 0 / 0 / 0**

## Metrics and units (from DB)
| metric_name | unit | count | mean | median | stddev (pop) | min | q25 | q75 | max |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| demand_deficit_surplus | MW | 10 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| demand_unrestricted_peak | MW | 10 | 14363.8 | 14396.0 | 365.93 | 13833.0 | 14037.0 | 14697.5 | 14896.0 |
| energy_diff | MU | 10 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| energy_met | MU | 10 | 244.7145 | 247.1185 | 6.2942 | 232.952 | 240.0713 | 249.0125 | 252.28 |
| energy_required | MU | 10 | 244.7145 | 247.1185 | 6.2942 | 232.952 | 240.0713 | 249.0125 | 252.28 |
| genco_hydel | MU | 10 | 4.0515 | 3.9705 | 0.5117 | 3.234 | 3.7135 | 4.2855 | 5.157 |
| genco_thermal | MU | 10 | 93.8415 | 94.127 | 3.2259 | 87.574 | 93.4398 | 95.1043 | 99.96 |
| genco_total | MU | 10 | 97.893 | 98.4025 | 3.2513 | 92.103 | 97.1038 | 99.161 | 104.263 |
| grand_total | MU | 10 | 249.0024 | 251.377 | 6.5959 | 236.427 | 243.956 | 253.4045 | 256.877 |
| reversible_pump_consumption | MU | 10 | 4.2879 | 4.3005 | 0.426 | 3.475 | 3.9618 | 4.5855 | 4.9 |
| src_cgs_purchased | MU | 10 | 89.2223 | 89.574 | 7.4719 | 74.487 | 85.154 | 93.9683 | 100.594 |
| src_ipps_gas | MU | 10 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| src_nces_others | MU | 10 | 49.3326 | 49.2655 | 1.5746 | 47.009 | 48.2988 | 50.4548 | 52.364 |
| src_singareni | MU | 10 | 12.5545 | 12.4955 | 0.6499 | 11.247 | 12.292 | 12.9795 | 13.492 |
| src_tg_share_apists | MU | 10 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

Values above from read-only SQL aggregates on current dev DB snapshot (2026-12-12 audit).

## Quality notes (observed)
- No negative values in audited set.
- `energy_required` ≈ `energy_met` in this window (both means/medians equal in reported precision), with `energy_diff` 0.0 — consistent with reported fields for these dates but should not be generalized.
- Very small sample (n=10 per metric). **Do not** claim trends, seasonality, or reliability beyond this window.
- Source provenance/raw references are stored in ingestion records/tables per pipeline design; this profile does not restate file hashes beyond prior reports—see `research/DATA_QUALITY_REPORT.md` and `data/reports/*`.

## Visualizations (generated)
- `reports/eda/figures/electricity_energy_metrics_mu.png` (energy_required, energy_met, grand_total, MU)
- `reports/eda/figures/electricity_peak_demand_mw.png` (demand_unrestricted_peak, MW)

## Not assessed here
- Cross-year continuity, schema drift over time, or full historical completeness (see `research/TGSLDC_HISTORICAL_COVERAGE_REPORT.md`).