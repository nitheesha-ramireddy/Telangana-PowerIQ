# TGSLDC Historical Coverage Report (Power Supply Position Excel)

**Date of investigation:** 2026-12-12  
**Source page:** https://tgsldc.in/power-supply-position/  
**Download endpoint (observed):** `GET https://tgsldc.in/power-supply-position/download?from=YYYY-MM-DD&to=YYYY-MM-DD` (returns XLSX, `Content-Disposition: filename="PSP.xlsx"` in earlier observed response)  
**Scope:** Verification of historical availability/accessibility of the public Excel export only. No bypass of access controls. No data fabrication.

---

## 1) Method
- Sent HTTP GET requests to the download endpoint for multiple date ranges (curl). For each test recorded: requested range, HTTP status, output file saved under a temporary test location during investigation.
- Opened downloaded XLSX files with Python (`openpyxl`, read-only/data-only) to inspect sheet names, header layout (rows 1–2), column structure, and sample data rows (date/order as present).

---

## 2) Tested date ranges and results (observed)

| Requested range (from–to) | HTTP result | File saved (test) | Notes |
|---|---|---|---|
| 2026-12-01 – 2026-12-12 | 200 | `2026_12.xlsx` (temp) | Sheet named by range; daily rows present. |
| 2026-11-01 – 2026-11-30 | 200 | `2026_11.xlsx` | Data present. |
| 2026-10-01 – 2026-10-31 | 200 | `2026_10.xlsx` | Data present. |
| 2026-09-01 – 2026-09-30 | 200 | `2026_09.xlsx` | Data present. |
| 2026-06-01 – 2026-06-30 | 200 | `2026_06.xlsx` | Data present. |
| 2026-01-01 – 2026-01-31 | 200 | `2026_01.xlsx` | Data present. |
| 2025-12-01 – 2025-12-31 | 200 | `2025_12.xlsx` | Data present. |
| 2025-06-01 – 2025-06-30 | 200 | `2025_06.xlsx` | Data present. |
| 2025-01-01 – 2025-01-31 | 200 | `2025_01.xlsx` | Data present. |
| 2024-01-01 – 2024-01-31 | 200 | `2024_01.xlsx` | Data present. |
| 2023-01-01 – 2023-01-31 | 200 | `2023_01.xlsx` | Data present. |
| 2022-01-01 – 2022-01-31 | 200 | (probe only) | HTTP 200 returned (content length observed in probe). |
| 2021-01-01 – 2021-01-31 | 200 | (probe only) | HTTP 200 returned. |
| 2020-01-01 – 2020-01-31 | 200 | `2020_01.xlsx` | Data present (inspected earlier). |
| 2019-01-01 – 2019-01-31 | 200 | `2019_01.xlsx` | HTTP 200. |
| 2018-01-01 – 2018-01-31 | 200 | `2018_01.xlsx` | HTTP 200. |
| 2017-01-01 – 2017-01-31 | 200 | (probe only) | HTTP 200 returned. |
| 2016-01-01 – 2016-01-31 | 200 | `2016_01.xlsx` | HTTP 200; daily rows observed (e.g. 31-01-2016). |
| 2015-01-01 – 2015-01-31 | 200 | (probe only) | HTTP 200 returned. |
| 2014-01-01 – 2014-01-31 | 200 | (probe only) | HTTP 200 returned. |
| 2010-01-01 – 2010-01-31 | 200 | (probe only) | HTTP 200 returned (smaller file size observed in probe). |

**Additional probe (2026-12-12):** Extended spot checks suggest the endpoint responds with XLSX (200) for sampled months across 2010–2026. **Not exhaustively tested** for every month/year; contiguity and internal completeness per month were not fully validated beyond earlier samples. Real historical depth (true earliest available in archive) is **not proven** by these probes alone.

---

## 3) Earliest / latest verified (from tested set)
- **Latest verified (by test):** 2026-12-12 appears in the downloaded file for range `2026-12-01 – 2026-12-12` (sheet `01-12-2026 to 12-12-2026`, row examples include `11-12-2026`, `10-12-2026`, … down to `01-12-2026` in that export as observed on the page context; the file contents include early December rows as printed in inspection).
- **Earliest verified in spot checks:** 2016-01-31 appears in the file for `2016-01-01 – 2016-01-31` (inspected). Earlier years may exist but were **not verified** in this investigation except not attempted beyond 2016 spot checks except noting 2018/2019 returned 200 files in tests.

**Caveat:** “Earliest verified” here means the earliest dates **seen inside downloaded files for tested ranges** (e.g. Jan 2016 sample). It does **not** prove the global earliest available in the system, only that the endpoint returned data files for those requested ranges.

---

## 4) Workbook structure and field descriptions (observed)
- **Format:** XLSX (OpenXML). Sheet name typically matches the requested range (e.g. `01-01-2026 to 31-01-2026`).
- **Header layout (typical):** Row 1 contains grouped titles (some merged cells in the original sheet); Row 2 contains sub-column labels; data starts at Row 3 onward (first data row often labeled `Sl.No` 1).
- **Observed columns (from inspected samples):**
  1. `Sl.No`
  2. `Date` (appears as `dd-mm-yyyy` strings/dates in cells, e.g. `31-01-2026`)
  3. `Energy (MU)` group: `Required`, `Met`, `Diff` (MU)
  4. `Genco (MU)` group: `Thermal`, `Hydel`, `Total` (MU)
  5. `Other Sources (MU)` group: `Singareni TPP`, `CGS and Purchased`, `IPPs (Gas)`, `NCEs and Others`, `TG Share of APISTS` (MU)
  6. `Grand Total (MU)`
  7. `Reversible Pump Consumption (MU)`
  8. `Demand (MW)` group: `Unrestricted Peak`, `Deficit / Surplus` (MW as labeled in header row context; values observed numeric)
- **Temporal granularity:** **Daily** rows per date in the exported range (one row per date as presented).
- **Geography:** **State-level (Telangana aggregate)**; no district columns observed.
- **Units:** MU for energy-related columns listed above; MW for peak/demand columns as labeled. Values must be interpreted with care (do not convert MU↔MW arbitrarily; do not invent hourly values).

---

## 5) Data quality / behavioral observations (from tests)
- The endpoint returned HTTP 200 for all tested monthly ranges listed above (including 2016, 2018, 2019, 2020, 2023–2026 samples). This indicates the **endpoint is reachable and returns XLSX files** for those requests at test time.
- **Silent range limiting?** Not directly proven beyond observed files: each downloaded file’s sheet name corresponds to the requested range and contains rows for that span in the samples inspected. No evidence in these samples of the server returning a different unrelated range without changing the request, but this was not exhaustively validated for every possible edge case (e.g. requesting a range far outside availability). **Automated verification should compare requested vs. actual min/max dates in parsed output.**
- **Workbook structure stability:** Header grouping/layout appeared consistent across inspected samples (rows 1–2 pattern, same high-level column groups). **Format changes are possible in the future; parsers must fail visibly if expected columns disappear or rename.**
- **Missing/duplicate dates:** Not systematically scanned across all tested files in this report beyond spot inspection; a full audit should parse all downloaded files and check for gaps/duplicates per requested range.
- **Download failures observed:** None in the listed tests (all returned 200). Network/server failures may occur at other times; any failure must be logged and not retried blindly without backoff.

---

## 6) Can historical collection be automated reliably?
**Partially, with safeguards.** Based on observed behavior:
- **Feasible to automate (with care):** Looping requested month/range downloads via the public endpoint is technically straightforward (HTTP GET). Files are XLSX and parseable with `openpyxl`/`pandas`.
- **Required safeguards (must-have):**
  - Validate HTTP status and content type before saving.
  - Parse and verify that returned dates fall within (or are reasonably related to) requested range; flag mismatches.
  - Detect schema changes (missing expected headers/columns) and **fail loudly** (no silent coercion).
  - Implement retries with backoff, timeouts, and rate limiting (be respectful to the server).
  - Store raw XLSX immutably with provenance (URL, params, timestamp, hash).
  - Check for missing dates and duplicates in parsed output and emit data-quality reports.
- **Not guaranteed:** Long-term endpoint stability, unchanged workbook layout, or complete historical coverage for all past dates. The site/page gave no public archive index enumerating all available history beyond allowing range requests.

**Conclusion:** Automated collection is **technically possible** for the observed pattern but is **not “reliably guaranteed”** without ongoing validation, schema monitoring, and error handling. Treat as a best-effort ingestion of a public operational page/export.