# Historical Electricity Coverage (TGSLDC, Telangana state-level daily)

**Generated:** 2026-12-13 (from development DB audit)  
**Source:** TGSLDC Power Supply Position public download endpoint (`https://tgsldc.in/power-supply-position/download`), ingested via project pipeline.

## Collection objective
Expand historical TGSLDC daily state-level electricity observations into PostgreSQL for research/EDA, using existing collectors/parsers/validators/ingest logic (monthly chunks), with provenance preserved and no fabricated/interpolated values.

## Verified coverage (database)
- **Table:** `electricity_observations` (all TGSLDC rows: `geography_level='state'`, `district_id` NULL)
- **Total observations:** **37,968**
- **Distinct observation dates:** **2,534**
- **Earliest date:** **2020-01-01**
- **Latest date:** **2026-12-10** (collection stopped at this bound per prior phases; **2026-12-11..2026-12-31 not included**)

### Year-wise distinct dates and observation counts (from DB)
| Year | Distinct dates | Observations (rows) |
|---:|---:|---:|
| 2020 | 366 | 5490 |
| 2021 | 365 | 5475 |
| 2022 | 363 | 5445 |
| 2023 | 365 | 5475 |
| 2024 | 366 | 5490 |
| 2025 | 365 | 5461 |
| 2026 | 344 | 5132 |

Notes:
- Calendar expectations: 2020 and 2024 leap years (366). 2022 shows **363** distinct dates in DB (see missing dates below). 2026 includes through **2026-12-10** only.

## Known / observed missing dates (from DB audit)
- **2022-02-14** (missing)
- **2022-07-23** (missing)

These gaps are consistent with source-side/monthly ingest reports indicating parsed content for those months did not include those calendar days in the stored sets (no fabricated values added). Other years/dates not listed above were present as recorded in the year-wise distinct counts above **within the ingested ranges**.

## Metric-wise coverage (from DB)
All metrics below are stored with units preserved (MU or MW). Counts vary slightly by metric (some metrics have fewer observation rows / fewer distinct dates than the global distinct-date total).

| metric_name | unit | observations | distinct dates | min date | max date |
|---|---|---:|---:|---:|---:|
| demand_deficit_surplus | MW | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| demand_unrestricted_peak | MW | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| energy_diff | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| energy_met | MU | 2534 | 2534 | 2020-01-01 | 2026-12-10 |
| energy_required | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| genco_hydel | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| genco_thermal | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| genco_total | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| grand_total | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| reversible_pump_consumption | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| src_cgs_purchased | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| src_ipps_gas | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| src_nces_others | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| src_singareni | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |
| src_tg_share_apists | MU | 2531 | 2531 | 2020-01-01 | 2026-12-10 |

**Implication:** Analyses that assume every metric exists for every calendar date in the full span must account for these small gaps (do not impute).

## Data quality findings (audit)
- **Duplicates (state-level key `data_source_id, observation_date, metric_name`, `district_id` NULL):** 0 duplicate groups found in audited query.
- **Geography:** all TGSLDC electricity rows are state-level (`district_id` NULL). **No district-level electricity observations** exist in this dataset.
- **Units:** MU vs MW preserved; do not mix. (See `research/DATA_DICTIONARY.md`.)
- **Negative/NULL/outliers:** not exhaustively re-listed here; prior validation rules flag suspicious negatives in ingest; any anomalies should be investigated in source reports before interpretation.
- **Provenance:** monthly ingest/fetch JSON reports under `data/reports/` (e.g. `ingest_tgsldc_YYYY-MM-DD_YYYY-MM-DD.json`) record download metadata, validation summary, run IDs, etc., per pipeline design.

## Source and limitations
- Source: TGSLDC Power Supply Position (public). Endpoint behavior and workbook layout can change; parsers/validators are designed to fail visibly.
- **Requested vs verified:** this document reflects **verified DB contents** after ingested monthly chunks through the recorded latest date. It is **not** a claim that every calendar day 2020-01-01..2026-12-10 was published by the source except as evidenced by stored rows and reports.
- **No fabrication:** missing dates/metrics were not interpolated or filled.
- **Weather:** separate; Hyderabad Open-Meteo data (if present) is model/reanalysis-derived and spatially limited — see `research/eda/DATA_OVERLAP_ANALYSIS.md`.

## References (repo)
- `research/DATA_DICTIONARY.md`, `research/DATA_COLLECTION_METHODOLOGY.md`, `research/TGSLDC_HISTORICAL_COVERAGE_REPORT.md`
- Ingest reports: `data/reports/ingest_tgsldc_*.json`, `data/reports/tgsldc_*_report.json` (where present)