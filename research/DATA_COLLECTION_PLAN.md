# Data Collection Plan (Phase 1 → preparatory for later phases)

**Date:** 2026-12-12  
**Principle:** Use only publicly accessible, lawful sources; record provenance; no fabrication; no bypassing of access controls.

## 1) Objectives (data acquisition focus)
- Establish a reproducible pipeline plan for (a) weather features (all 33 Telangana districts, hourly) and (b) any obtainable Telangana electricity demand/energy series at the best available granularity.
- Clearly separate **immediately implementable** collection from **requires approval/access** work.

## 2) Weather data (Open-Meteo Historical Weather API) — implementable now (with care)
**Source:** `https://archive-api.open-meteo.com/v1/archive` (Open-Meteo Historical Weather API).  
**Tested examples (documented in audit):**
- Hyderabad (~17.385, 78.4867), 2025-12-01..2025-12-03, hourly: `temperature_2m, apparent_temperature, relative_humidity_2m, precipitation, wind_speed_10m`, `timezone=Asia/Kolkata` — success.
- Nizamabad (~18.672, 78.094), 2025-12-01..2025-12-02 — success.

**Planned approach (per district):**
1. Maintain a curated list of 33 districts with representative coordinates (district HQ or centroid). Store in repo config (e.g., JSON/CSV) with sources for coordinates (to be documented).
2. For each district, call Open-Meteo Archive API with:
   - `latitude`, `longitude`
   - `start_date`, `end_date` (chunk by reasonable ranges if needed)
   - `hourly` variables (initial set): `temperature_2m, apparent_temperature, relative_humidity_2m, precipitation, wind_speed_10m` (extend only if justified: e.g., `dewpoint_2m`, `surface_pressure`, `cloudcover`, `shortwave_radiation_instant` etc.)
   - `timezone=Asia/Kolkata`
3. Store raw responses (JSON) with metadata (request URL params, fetch timestamp) under a data directory convention (to be defined in implementation phase), plus parsed tabular form (e.g., Parquet/CSV) keyed by `district_id`, `timestamp`.
4. Respect Open-Meteo **terms of use, attribution, and rate limits**; implement backoff and caching. Prefer batch planning over aggressive parallel hammering.

**Limitations to record:** Data are model/reanalysis-derived via Open-Meteo (not guaranteed identical to ground stations). Gaps/quality depend on upstream models. This is suitable for research prototyping if assumptions are stated; validation against local observations is out of scope for Phase 1 but should be noted for later.

## 3) Telangana electricity demand/load — what is realistically collectible now
### 3.1 State-level daily (TGSLDC Power Supply Position)
- **Source page:** https://tgsldc.in/power-supply-position/
- **Observed access:** Web page shows recent range; **Excel export** available via `GET https://tgsldc.in/power-supply-position/download?from=YYYY-MM-DD&to=YYYY-MM-DD` (tested for a short range, returns XLSX).
- **Plan:** 
  - Define a controlled script/procedure to request date ranges (respecting server load), download XLSX files, archive them with provenance (URL, query params, download time).
  - Parse into a normalized schema (date, state-level fields as published). Document field definitions from the sheet.
- **Granularity:** Daily (per published row). **Not hourly, not 15-min, not district-level.**
- **Historical coverage:** Unknown in full extent from public UI alone; must be empirically explored by trying ranges (document results).

### 3.2 TGTRANSCO Power Statistics
- **Source:** https://www.tgtransco.com/others/power-statistics (and linked reports if any). Contains aggregated tables (capacities, annual/provisional energy figures shown on page at review time).
- **Plan:** Manual/assisted extraction into structured tables with citations (page URL, capture date). Useful for context, not for high-resolution forecasting time series.

### 3.3 CEA reports (state-level aggregates)
- **Source:** https://cea.nic.in/ (reports/dashboards). May include monthly/state summaries (LGBR-style publications) in PDF/HTML.
- **Plan:** Identify specific report series relevant to Telangana load/energy; download and catalog PDFs with metadata. Extraction to structured data is likely manual or semi-manual (OCR/table extraction) and must be validated carefully. **Not district-level hourly.**

### 3.4 DISCOM publications (TSSPDCL/TGNPDCL), TGERC orders
- Generally regulatory/tariff/consumer information; any embedded aggregate numbers should be treated as secondary/documented figures, not raw SCADA time series. Collection only if a specific, cited need arises.

## 4) What is **not** planned as “collection” in Phase 1 (and must not be done)
- No scraping that violates site terms or bypasses technical controls (none observed required for tested public pages, but caution applies).
- No attempt to obtain data behind logins, CAPTCHAs, or restricted portals.
- No creation of synthetic/dummy “district hourly demand” datasets labeled as real.
- No disaggregation of state-level totals into districts by arbitrary formulas presented as factual data.

## 5) Provenance and documentation requirements (for any later implementation)
For every dataset acquired:
- Record source URL(s), access date/time (UTC/IST noted), query parameters, file hashes (if files), and licensing/terms notes.
- Store raw inputs immutably; derive cleaned tables in reproducible steps.
- Maintain a data dictionary per dataset.

## 6) Open questions to resolve before scaling collection
- Exact historical depth available from TGSLDC Excel endpoint (test across multiple year ranges, document successes/failures).
- Whether any official non-public data-sharing channel exists (e.g., MoU) for district-level or higher-frequency load data (requires institutional engagement; out of scope for Phase 1 browsing).