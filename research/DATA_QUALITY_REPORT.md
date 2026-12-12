# Data Quality Report (Phase 2)

**Date:** 2026-12-12  
**Status:** Initial report based on Phase 2 verification steps so far. Will be updated after full pipeline runs and DB ingestion tests.

## TGSLDC Power Supply Position (tested XLSX downloads)
**Tests performed:** Downloaded monthly XLSX for ranges listed in `TGSLDC_HISTORICAL_COVERAGE_REPORT.md` (2016, 2018, 2019, 2020, 2023–2026 sample months). Inspected structure via `openpyxl`.

### Observations
- **Availability:** HTTP 200 and valid XLSX returned for all listed test ranges (no download failures in those tests).
- **Structure consistency (observed):** Sheet named by requested range; header rows present; daily rows observed. Column groups consistent across samples inspected (Energy MU, Genco MU, Other Sources MU, Grand Total MU, Reversible Pump Consumption MU, Demand MW). Exact column spelling/layout should be validated by parser against a whitelist.
- **Date parsing risk:** Dates appear as `dd-mm-yyyy` in samples; parsing must be explicit and validated.
- **Missing dates / duplicates:** **Not yet systematically audited** across all downloaded files in an automated report. Required before production use: per-range completeness check and duplicate detection.
- **Units:** MU vs MW must be preserved and never mixed. Parser must tag units explicitly.
- **Anomalies:** No negative-value anomalies asserted here; validation rules should flag unexpected negatives for metrics that cannot be negative (to be defined per field).

### Open quality risks
- Workbook format may change without notice → parser must fail visibly.
- Endpoint may silently return unexpected ranges in some cases → verify min/max dates in output vs request.
- Some fields may be empty/null in source; represent as missing (not zero) unless source clearly means zero.

## Open-Meteo weather
- Phase 1 tests showed successful hourly responses for sample Telangana coordinates with expected variables and `timezone=Asia/Kolkata`. 
- **Not yet collected at scale in Phase 2 pipeline runs** in this environment beyond test thinking; no DB-stored weather QA summary yet.
- Key risks: API rate limits, transient failures, and the need to clearly label data as **model/reanalysis-derived**, not station observations. Coordinate accuracy depends on curated district mapping (must be documented).

## Database / pipeline
- PostgreSQL + Alembic migrations: **not yet applied/verified** in this working session unless implemented later; if DB is not configured, this is a blocker for persistent storage tests (must be documented, not silently worked around).

## Summary
- TGSLDC public export is **accessible for tested historical monthly ranges** but requires robust parsing/validation and schema-change detection before trusting automated pipelines.
- No automatic deletion of suspicious data is performed by design; flag-and-preserve raw approach is required.