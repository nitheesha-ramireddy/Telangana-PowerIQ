# Data Anomaly Investigation (Phase 4.1)

## Scope and rules (read-only investigation)
- **Branch/work context:** `feat/phase-3-2-historical-eda` (investigation only). No database/data/schema changes, no re-ingestion, no raw file modifications, no credential printing.
- **Evidence sources inspected (this investigation):** PostgreSQL (read-only queries via `DATABASE_URL` in use by local tools), raw TGSLDC XLSX files under `data/raw/electricity/tgsldc/`, ingest reports under `data/reports/`, and source code `src/poweriq/parsers/tgsldc_parser.py`, `src/poweriq/storage/ingest_tgsldc.py`, `src/poweriq/validation/tgsldc_validation.py`, `src/poweriq/collectors/tgsldc_collector.py` (structure/behavior review).
- **This document separates:** **Facts (observed)** vs **Possible explanations** vs **Recommendations**. Classifications use the required labels: `CONFIRMED_SOURCE_VALUE`, `SOURCE_REPORTING_GAP`, `PARSER_OR_INGESTION_DEFECT`, `SOURCE_ANOMALY`, `UNRESOLVED`.
- **Canonical coverage context:** see `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md` (global gaps listed there include `2022-02-14`, `2022-07-23`).

## How to read classifications (used below)
- **CONFIRMED_SOURCE_VALUE:** Database values match the inspected source workbook cells for the cited date/metric (no evidence of parser/ingest transformation error in that mapping).
- **SOURCE_REPORTING_GAP:** Source workbook does not provide values for the cited date/metric (blank/None in inspected cells) or the date is absent from published/source coverage in the investigated context; downstream DB rows absent by design of current ingest (skip on None / no source rows).
- **PARSER_OR_INGESTION_DEFECT:** Evidence suggests parsing or ingestion logic dropped/changed values contrary to source cells (not observed for the cases below).
- **SOURCE_ANOMALY:** The numeric/text value present in source is itself implausible/suspicious relative to domain expectations (documented as anomaly) but confirmed present in source.
- **UNRESOLVED:** Insufficient evidence to assign a stronger class.

---

## Case A — `demand_unrestricted_peak` anomaly (reported “148586 MW”)
### Facts (observed)
- **Date:** `2024-09-18` (observation date).
- **Metric:** `demand_unrestricted_peak` (unit **MW**), `geography_level='state'`, `district_id=NULL`, `data_source.name='tgslcc_psp'`.
- **Database (electricity_observations):** one row observed for this date+metric:
  - `id=14459`, `observation_date=2024-09-18`, `value=148586.0`, `unit='MW'`, `raw_source_ref='data/raw/electricity/tgsldc/tgsldc_psp_2024-09-01_to_2024-09-30_2026-12-13T03-51-16.956169+00-00.xlsx'`, `raw_file_checksum='a27b2e669ea599255cee835bb0812f6a8f3c1cba836da9cfe74a875f4fbb4ba4'`, `ingestion_run_id=65`, `data_source_id` for `tgslcc_psp`.
- **All electricity metrics present for 2024-09-18 (DB):** `energy_met` 296.511 MU; `energy_required` 296.511 MU; `energy_diff` 0.0 MU; `demand_unrestricted_peak` 148586.0 MW; `demand_deficit_surplus` 133730.0 MW; `genco_thermal` 14.605 MU; `genco_hydel` 7.35 MU; `genco_total` 21.955 MU; `src_singareni` 0.0 MU; `src_cgs_purchased` 117.98 MU; `src_ipps_gas` 0.0 MU; `src_nces_others` 120.204 MU; `src_tg_share_apists` 36.372 MU; `grand_total` 296.511 MU; `reversible_pump_consumption` 0.0 MU.
- **Ingest report (evidence):** `data/reports/ingest_tgsldc_2024-09-01_2024-09-30.json` (run context recorded as `run_id 65`, status `success`, `parsed_rows 30`, validation passed, download metadata as recorded in that file). The report’s `result` block shows the same month window and retrieved file path/checksum context consistent with the DB row’s `raw_source_ref`/checksum.
- **Source workbook (inspected):** `data/raw/electricity/tgsldc/tgsldc_psp_2024-09-01_to_2024-09-30_2026-12-13T03-51-16.956169+00-00.xlsx`, sheet `P-S-P` (first sheet). For the data row corresponding to **18-09-2024** (observed in inspection): `Energy Required 296.511`, `Energy Met 296.511`, `Energy Diff 0.0`, `Grand Total 296.511`, `Demand Unrestricted Peak 148586.0`, `Demand Deficit/Surplus 133730.0` (numeric cells as read from the file). These match DB values for the same date/metrics listed above.
- **Code path (trace):** `parsers/tgsldc_parser.py` maps column indices to fields (row starts at data row 3; `demand_unrestricted_peak_mw` from column 16, `demand_deficit_surplus_mw` from column 17) and converts blanks/empty to `None` via numeric coercion; non-blank numeric values become floats in parsed rows. `storage/ingest_tgsldc.py` inserts non-`None` parsed metrics into `electricity_observations` with the corresponding `metric_name`/`unit` and `raw_source_ref`/checksum from download metadata. `validation/tgsldc_validation.py` flags negatives for selected MU fields (not peak MW magnitude sanity beyond range checks not applied here) and does not reject this peak value as an “issue”.

### Classification
- **`demand_unrestricted_peak` 2024-09-18 = 148586.0 MW:** **CONFIRMED_SOURCE_VALUE** (DB equals inspected source XLSX cell).  
- **Domain plausibility:** **SOURCE_ANOMALY** (magnitude is implausible relative to typical Telangana daily unrestricted peak demands observed elsewhere in the dataset/profile context, e.g. median on the order of ~11.4k MW per prior Phase 4/EDA summaries). The value is recorded as published in the source file inspected.

### Confidence
- **High** for “confirmed source value / ingest match.”  
- **High** for “implausible magnitude” as an operational anomaly flag (contextual), while the **root cause in source reporting/system** remains **UNRESOLVED** without upstream TGSLDC confirmation.

### Possible explanations (non-exhaustive, not asserted as facts)
- Unit/scaling error in the source report for that date (e.g. written in different units than intended), or a transcription/reporting artifact.
- Data entry/keying error in the published workbook.
- Genuine extraordinary event is unlikely given paired energy totals (296.511 MU) shown the same day, but cannot be ruled out from these artifacts alone.

### Recommendations (no data changes performed)
- Treat `demand_unrestricted_peak` for **2024-09-18** as **untrusted for modeling/analytics** until TGSLDC/source clarification is obtained.
- For any forecasting or peak analysis, apply an explicit outlier policy (exclude, cap via documented rule, or model separately) and record it; do **not** silently impute.
- When contacting or re-checking source, cite: workbook path above, sheet `P-S-P`, date row 18-09-2024, cells for “Demand Unrestricted Peak” and “Demand Deficit/Surplus”.

---

## Case B — `energy_required` zero (reported)
### Facts (observed)
- **Date:** `2025-10-04`.
- **Metric:** `energy_required` (unit **MU**), state-level, `tgslcc_psp`.
- **Database:** row observed for `2025-10-04`, `metric_name='energy_required'`, `value=0.0`, `unit='MU'`, `raw_source_ref='data/raw/electricity/tgsldc/tgsldc_psp_2025-10-01_to_2025-10-31_2026-12-13T03-49-43.073885+00-00.xlsx'`, `ingestion_run_id=54` (as recorded in investigation notes/checkpoint context). Other metrics for the same date present in DB include: `energy_met` 233.51 MU, `energy_diff` -233.51 MU, `demand_unrestricted_peak` 12611.0 MW, `demand_deficit_surplus` 0.0 MW (and related components as previously enumerated in this investigation thread).
- **Source workbook (inspected):** `data/raw/electricity/tgsldc/tgsldc_psp_2025-10-01_to_2025-10-31_2026-12-13T03-49-43.073885+00-00.xlsx`. For row **2025-10-04**: `Energy Required 0.0 (float)`, `Energy Met 233.51`, `Energy Diff -233.51`, `Grand Total 233.51`, `Demand Unrestricted Peak 12611.0` (as inspected). DB matches source for these cited fields.
- **Code path:** Parser reads numeric cell; `0.0` is a valid float (not blank) so it is preserved as `energy_required_mu: 0.0`. Ingest inserts any non-`None` numeric value (including `0.0`) for that metric. Validation does **not** list `energy_required_mu` in negative-only checks in the shown logic except the general non-negative set includes `energy_required_mu`, `energy_met_mu`, etc., so a literal `0.0` is **not** negative and is not flagged as an issue.

### Classification
- **`energy_required` 2025-10-04 = 0.0 MU:** **CONFIRMED_SOURCE_VALUE** (DB matches inspected source XLSX cell).  
- **Interpretation risk:** **SOURCE_ANOMALY** in the sense of being operationally suspicious given same-day `energy_met` 233.51 MU and reported deficit/surplus context on that day (0.0 MW deficit/surplus shown alongside) — this is a **data/reporting anomaly to treat cautiously**, not a parser bug.

### Confidence
- **High** that the stored value equals the source workbook cell.  
- **Medium** on whether `0.0` is a true reporting value vs placeholder/error, because upstream intent is not documented in-repo.

### Possible explanations (non-exhaustive)
- Source reporting artifact (placeholder/formatting) rather than true zero energy required.
- Genuine edge case in reporting for that day (less likely given magnitude context) — unverified.

### Recommendations
- Do **not** treat `energy_required == 0.0` as a normal zero for forecasting without an explicit rule: options include flagging the date, excluding from training/evaluation for that target, or deferring target use until source clarification.
- Prefer **`energy_met`** for initial forecasting work (per Phase 4 comparison) until `energy_required` semantics and anomalies are resolved.
- When auditing, cross-check against `energy_met`, `energy_diff`, and `demand_deficit_surplus` for the same date; document any row excluded.

---

## Case C — Metric-specific missing dates (source has gaps; DB has only `energy_met`)
These are **not** global calendar absences of all electricity metrics in the same way as Case D: for each date below, **`energy_met` is present** in DB, while **`energy_required` and `demand_unrestricted_peak` (and related peak/deficit fields in practice for these rows) are absent** from DB because the source workbook cells were blank/None for those metrics on those dates (parser → ingest skipped None).

### C1) `2025-11-01`
**Facts (observed)**
- **DB (electricity_observations, `tgslcc_psp`, state):** only `energy_met` row present for `2025-11-01` (`value 178.842 MU`, unit MU, `raw_source_ref='data/raw/electricity/tgsldc/tgsldc_psp_2025-11-01_to_2025-11-30_2026-12-13T03-49-46.128406+00-00.xlsx'`, `ingestion_run_id=55`). No `energy_required` and no `demand_unrestricted_peak` rows for this date (per investigation query summarized in checkpoint).
- **Ingest report:** `data/reports/ingest_tgsldc_2025-11-01_2025-11-30.json` — `run_id 55`, status `success`, `parsed_rows 30`, `accepted_inserts_attempted 436`, validation passed (no issues). This indicates many metric inserts were attempted/accepted in that run context (consistent with a full month ingest behavior), while the absence of specific metric rows for this date in DB means those specific parsed values were not inserted (i.e. None) or were not present as non-None for that date.
- **Source workbook (inspected):** `tgsldc_psp_2025-11-01_to_2025-11-30_2026-12-13T03-49-46.128406+00-00.xlsx`. For **2025-11-01** row: `Energy Required None`, `Energy Met 178.842`, `Peak None`, `Deficit None` (inspected summary). (Column labels in file align with observed layout: Peak/Deficit correspond to unrestricted peak and deficit/surplus fields.)

**Classification:** **SOURCE_REPORTING_GAP** for `energy_required` and peak/deficit-related fields on 2025-11-01 (source cells blank/None). **CONFIRMED_SOURCE_VALUE** for `energy_met` 178.842 MU as present in source and stored in DB. **Not** a parser/ingest defect: ingest correctly skips `None` (see `ingest_tgsldc.py`).

**Confidence:** **High** (source cells inspected; DB presence/absence matches expected behavior).

### C2) `2026-05-11`
**Facts (observed)**
- **DB:** only `energy_met` present for `2026-05-11` (`value 230.227 MU`, `raw_source_ref='data/raw/electricity/tgsldc/tgsldc_psp_2026-05-01_to_2026-05-31_2026-12-12T16-58-44.260153+00-00.xlsx'`, `ingestion_run_id=37`). No `energy_required`, no `demand_unrestricted_peak` for this date.
- **Ingest report:** `data/reports/ingest_tgsldc_2026-05-01_2026-05-31.json` — `run_id 37`, status `success`, `parsed_rows 31`, `accepted_inserts_attempted 0`, validation passed. (Zero accepted inserts in this run record is consistent with prior inserts already present for that month/range in the database, not with parser dropping non-None values.)
- **Source workbook (inspected):** `tgsldc_psp_2026-05-01_to_2026-05-31_2026-12-12T16-58-44.260153+00-00.xlsx`. For **2026-05-11**: `Energy Required None`, `Energy Met 230.227`, `Peak None`, `Deficit None`.

**Classification:** **SOURCE_REPORTING_GAP** for `energy_required` and peak/deficit fields on 2026-05-11; **CONFIRMED_SOURCE_VALUE** for `energy_met` 230.227 MU. **No parser/ingest defect** evidenced.

**Confidence:** **High**.

### C3) `2026-06-04`
**Facts (observed)**
- **DB:** only `energy_met` present for `2026-06-04` (`value 235.594 MU`, `raw_source_ref='data/raw/electricity/tgsldc/tgsldc_psp_2026-06-01_to_2026-06-30_2026-12-12T16-58-44.824695+00-00.xlsx'`, `ingestion_run_id=39`). No `energy_required`, no `demand_unrestricted_peak` for this date.
- **Ingest report:** `data/reports/ingest_tgsldc_2026-06-01_2026-06-30.json` — `run_id 39`, status `success`, `parsed_rows 30`, `accepted_inserts_attempted 0`, validation passed (consistent with existing rows / idempotent behavior in that run context).
- **Source workbook (inspected):** `tgsldc_psp_2026-06-01_to_2026-06-30_2026-12-12T16-58-44.824695+00-00.xlsx`. For **2026-06-04**: `Energy Required None`, `Energy Met 235.594`, `Peak None`, `Deficit None`.

**Classification:** **SOURCE_REPORTING_GAP** for `energy_required` and peak/deficit fields on 2026-06-04; **CONFIRMED_SOURCE_VALUE** for `energy_met` 235.594 MU. **No parser/ingest defect** evidenced.

**Confidence:** **High**.

### Cross-cutting notes (Cases C1–C3)
- **Parser behavior:** `parse_tgsldc_xlsx` sets missing numeric cells to `None` (`num()` returns `None` when cell empty/None/unparseable). This is the direct cause of absent metric rows for those fields.
- **Ingest behavior:** `ingest_tgsldc_range` inserts only when `val is not None`; it does not fabricate values.
- **Validation behavior:** `validate_tgsldc_rows` reports missing dates only relative to a requested range window in that function’s logic (warnings), but the observed ingest reports for these months show validation passed with reported parsed/distinct date counts as recorded; the key issue is **field-level absence in source**, not a failed validation rejecting rows.
- **Implication for forecasting:** Any daily series built from `energy_required` or `demand_unrestricted_peak` will have **structural gaps on these dates** unless an explicit policy is applied (do not impute without approval). `energy_met` remains present on these dates.

---

## Case D — Globally missing dates (no electricity rows for any metric)
### Facts (observed)
- **Dates:** **2022-02-14**, **2022-07-23** (calendar dates).
- **DB:** No `electricity_observations` rows for these dates for `tgslcc_psp` (state-level) across metrics, consistent with prior Phase 3.2/Historical EDA coverage findings documented in `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md` and `research/eda/ELECTRICITY_DATA_PROFILE.md`.
- **Repo documentation alignment:** Coverage reports list these as missing in the global daily coverage context (and Phase 4 feasibility references the same gaps).

### Classification
- **2022-02-14, 2022-07-23 (global absence):** **SOURCE_REPORTING_GAP** (no observed source-derived rows in DB; treated as absence in published/source coverage per existing project evidence). **UNRESOLVED** whether source was ever published for those exact dates without attempting external re-fetch/review beyond current repo artifacts in this task (not performed as new downloads here).

### Confidence
- **High** that DB contains no rows for these dates (per documented coverage and prior checks summarized).  
- **Medium** on upstream source publication status beyond repo-held artifacts (not exhaustively re-verified against live site in this investigation step).

### Recommendations
- Do **not** fabricate or backfill these dates. For time-series modeling, use explicit gap handling (e.g. document breaks, use models/pipelines that tolerate missing dates only if designed, or restrict evaluation windows) with approval.
- If re-collection is attempted later, record provenance and ingest reports; this investigation does not authorize re-ingestion.

---

## Summary table (quick reference)
| Case | Date(s) | Metric(s) | DB vs source (key) | Classification(s) | Confidence |
|------|---------|-----------|-------------------|-------------------|------------|
| A | 2024-09-18 | `demand_unrestricted_peak` (MW), also `demand_deficit_surplus` context | DB matches inspected XLSX (`148586.0`, `133730.0`) | `CONFIRMED_SOURCE_VALUE`; magnitude flagged as `SOURCE_ANOMALY` | High (match); High (anomaly flag); root cause UNRESOLVED |
| B | 2025-10-04 | `energy_required` (MU) | DB `0.0` matches inspected XLSX `0.0` | `CONFIRMED_SOURCE_VALUE`; operationally suspicious treated as `SOURCE_ANOMALY` risk | High (match); Medium (true meaning) |
| C1 | 2025-11-01 | missing `energy_required`, `demand_unrestricted_peak`/deficit in DB; `energy_met` present | Source shows None for those fields; DB has only `energy_met` (178.842) | `SOURCE_REPORTING_GAP` (fields); `CONFIRMED_SOURCE_VALUE` (`energy_met`) | High |
| C2 | 2026-05-11 | same pattern as C1 | Source None for req/peak/deficit; DB `energy_met` 230.227 only | `SOURCE_REPORTING_GAP`; `CONFIRMED_SOURCE_VALUE` (`energy_met`) | High |
| C3 | 2026-06-04 | same pattern as C1 | Source None for req/peak/deficit; DB `energy_met` 235.594 only | `SOURCE_REPORTING_GAP`; `CONFIRMED_SOURCE_VALUE` (`energy_met`) | High |
| D | 2022-02-14, 2022-07-23 | all electricity metrics (global) | No rows in DB (per coverage docs) | `SOURCE_REPORTING_GAP` (observed absence); `UNRESOLVED` upstream publication certainty without new fetch | High (DB absence); Medium (upstream certainty) |

## What this investigation did NOT do
- No changes to Postgres data, migrations, or schema.
- No edits to raw XLSX files or ingest reports.
- No re-download/re-ingestion.
- No imputation or synthetic value generation.
- No forecasting model training.

## References (paths)
- Raw XLSX (examples cited): `data/raw/electricity/tgsldc/tgsldc_psp_2024-09-01_to_2024-09-30_2026-12-13T03-51-16.956169+00-00.xlsx`, `...2025-10-01_to_2025-10-31_2026-12-13T03-49-43.073885+00-00.xlsx`, `...2025-11-01_to_2025-11-30_2026-12-13T03-49-46.128406+00-00.xlsx`, `...2026-05-01_to_2026-05-31_2026-12-12T16-58-44.260153+00-00.xlsx`, `...2026-06-01_to_2026-06-30_2026-12-12T16-58-44.824695+00-00.xlsx`.
- Ingest reports: `data/reports/ingest_tgsldc_2024-09-01_2024-09-30.json`, `...2025-10-01_2025-10-31.json` (referenced in notes), `...2025-11-01_2025-11-30.json`, `...2026-05-01_2026-05-31.json`, `...2026-06-01_2026-06-30.json`.
- Code: `src/poweriq/parsers/tgsldc_parser.py`, `src/poweriq/storage/ingest_tgsldc.py`, `src/poweriq/validation/tgsldc_validation.py`, `src/poweriq/collectors/tgsldc_collector.py`.
- Context: `research/eda/HISTORICAL_ELECTRICITY_COVERAGE.md`, `research/eda/ELECTRICITY_DATA_PROFILE.md`, `research/forecasting/PHASE_4_FORECASTING_FEASIBILITY.md`, `research/forecasting/FORECAST_TARGET_COMPARISON.md`.