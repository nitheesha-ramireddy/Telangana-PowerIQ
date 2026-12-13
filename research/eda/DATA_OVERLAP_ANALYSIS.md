# Data Overlap Analysis (Electricity vs Weather)

## Datasets (current verified state)
- **Electricity:** TGSLDC state-level daily (`electricity_observations`, `district_id` NULL), **2020-01-01 … 2026-12-10** (2,534 distinct dates; see `HISTORICAL_ELECTRICITY_COVERAGE.md`). Gaps include 2022-02-14, 2022-07-23; 2026 ends 2026-12-10.
- **Weather:** Open-Meteo hourly for **Hyderabad** only (`weather_observations`), **2025-12-01 00:00:00+05:30 … 2025-12-04 23:00:00+05:30** (model/reanalysis-derived, not station data).

## Overlap (calendar dates, Asia/Kolkata context for weather timestamps)
- **Common dates between electricity and weather windows:** none in the currently persisted sets (electricity coverage around that period exists in general, but the **weather sample collected** is only 2025-12-01..04 while the full electricity history is much larger; no other overlapping weather windows are stored beyond that sample in this audit context).
- **Practical note:** To assess overlap precisely, compare distinct electricity dates in 2025-12-01..04 against weather dates — that is feasible via queries, but **no joint EDA/correlation is performed in Phase 3.2**. Any future overlap analysis must state timezone alignment rules explicitly.

## Spatial limitation (critical)
- Electricity is **Telangana state-level**. Weather is **Hyderabad single-point/representative** (model/reanalysis). **Do not** equate Hyderabad conditions to statewide conditions or join as spatially equivalent.

## Feasibility
- **Electricity–weather relationship/correlation analysis is out of scope for Phase 3.2.** Before any such work: collect overlapping periods with documented provenance, define daily alignment (e.g. calendar day in Asia/Kolkata), and treat spatial mismatch as a hard limitation.

## Recommendations
1. If desired later, ingest Open-Meteo for verified electricity date ranges of interest (chunked) or ingest TGSLDC for periods matching any new weather work — always with idempotency and provenance.
2. Document alignment assumptions before merging any time series.