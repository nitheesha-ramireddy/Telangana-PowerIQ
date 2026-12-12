# Data Source Audit (Phase 1)

**Project:** Telangana PowerIQ (research-oriented electricity consumption analytics and hourly load forecasting for Telangana)  
**Date:** 2026-12-12 (audit performed)  
**Scope:** Only research, discovery, accessibility checks, and feasibility assessment. No implementation of ML models, backend APIs, frontend apps, or fabricated datasets.

This document records what was investigated, how it was accessed, what was observed, and what could/could not be verified.

---

## 1) Telangana SLDC / TGTRANSCO ecosystem

### 1.1 TGTRANSCO (https://www.tgtransco.com/)
- **What was checked:** Homepage fetch (web fetch/curl inspection) on 2026-12-12.
- **Observed:** Official site of Transmission Corporation of Telangana Limited. Navigation includes “Power Position” (links to TGSLDC), “Power Statistics”, “Transmission Losses”, downloads, acts, etc. No obvious public page presenting district-wise electricity demand time series or hourly load datasets for download.
- **Data types (implied/linked):** Aggregated power statistics (capacity/energy summaries shown in “Power Statistics” table on site), transmission loss reports/links, etc. Not time-series load curves at hourly resolution for districts.
- **Access method:** Public website pages (HTML). Some linked PDFs may exist elsewhere; not exhaustively enumerated here.
- **Geographic granularity:** State/system level in the pages reviewed.
- **Temporal granularity seen:** Power Statistics shows entries like annual/provisional energy (FY) and peak demand dates; not hourly/district series.
- **Licensing/terms:** Not explicitly stated on reviewed pages; treat as official government publication context, reuse constraints unknown without explicit terms.
- **Limitations:** No public district-wise hourly electricity demand dataset found via site review. No machine-readable open API discovered.

### 1.2 TGSLDC Power Supply Position (https://tgsldc.in/power-supply-position/)
- **What was checked:** Page fetch and HTTP header/curl checks on 2026-12-12.
- **Observed:** Page titled “Power Supply Position” (Telangana State Load Dispatch Center). Displays a tabular view (recent window shown on page at time of check) with columns including Date, Energy (MU) Required/Met/Diff, generation/source breakdowns (state-level), Reversible Pump Consumption, Demand (MW) Unrestricted Peak/Deficit-Surplus etc.  
- **Download:** “Download Excel” control present; direct endpoint tested:
  - `GET https://tgsldc.in/power-supply-position/download?from=2026-11-12&to=2026-12-12`
  - Response: HTTP 200, `Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, `Content-Disposition: attachment; filename="PSP.xlsx"`.
- **Actual content nature (from page rendering):** State-level daily aggregates (energy MU, peak MW, source splits) for the selected range. Not hourly time series. Not district-wise.
- **Historical coverage (practical):** The web UI allows selecting a date range (tested with ~1 month window); archival depth not fully mapped from this page alone (no multi-year bulk download page enumerated). This is an observed operational snapshot interface.
- **Access method:** Public web page + authenticated/parameterized Excel download endpoint (no login observed for the tested range).
- **Geographic granularity:** State of Telangana (aggregate). No district disaggregation in the table shown.
- **Temporal granularity:** Daily (per row/date) in the viewed table; not 15-minute or hourly series in the displayed format.
- **Limitations:** No evidence on this page of public hourly SCADA/load curve files, 15-min demand series, or district-level demand. “Download Excel” appears to export the displayed/state summary for the range (format: XLSX).

### 1.3 TGSLDC site root / other paths
- `https://tgsldc.in/` returned HTTP 301 in a quick curl check (redirect behavior observed).  
- Tried paths `/reports`, `/downloads`: returned 404 (checked 2026-12-12).  
- No additional public open-data directory discovered from these checks.

**Summary (TGTRANSCO/TGSLDC):** Official state-level operational summaries exist (daily state energy/peak via Power Supply Position). No public district-level or hourly (intraday) electricity demand datasets were identified through the reviewed public pages. Access to richer operational archives (if any) is not documented publicly via the pages checked.

---

## 2) Central Electricity Authority (CEA) — https://cea.nic.in/
- **What was checked:** Homepage fetch (2026-12-12). Site structure observed includes reports/dashboards sections (monthly/daily reports listed in menus in the fetched content), including “Power Supply Position” style topics in dashboards (seen in menu text such as energy/power supply position dashboards in Hindi/English navigation snippets).
- **Observed:** CEA publishes national/state-level reports (e.g., Load Generation Balance related material, monthly reports, daily generation reports etc., per menu). These are typically PDF/HTML dashboards/reports rather than easy bulk CSV time series APIs for Telangana district-hourly demand.
- **Telangana-specific district/hourly demand:** No direct public download of Telangana district-wise hourly or 15-min electricity demand time series was identified from the homepage review. State-level summaries may appear in broader reports (LGBR, monthly executive summaries) but those are generally monthly/state or regional aggregates, not district-hourly operational demand series.
- **Access method:** Public website; reports often in PDF/HTML.
- **Limitations:** Discovering exact report links requires navigating report archives; not fully enumerated in this audit. No confirmed public API for granular Telangana load time series.

---

## 3) Telangana Electricity Regulatory Commission (TGERC) — https://www.tgerc.telangana.gov.in/
- **What was checked:** Homepage and linked sections reviewed (2026-12-12).
- **Observed:** Publishes tariff orders, regulations, filings, hearing schedules, some public notices. Content is regulatory/legal/documentary.
- **Data suitability:** Not a source of operational hourly/district demand time series datasets. May contain aggregated demand/consumption figures inside tariff orders/ARRs (PDFs) in some cases, but not structured time-series downloads suitable for forecasting pipelines without manual extraction and with unclear granularity.
- **Access method:** Public website (PDF/HTML pages).

---

## 4) Distribution utilities: TSNPDCL and TSSPDCL
- **TSNPDCL:** https://tgnpdcl.com/ — checked (2026-12-12). Consumer/business portal (services, tariffs, CGRF, tenders). No public open dataset of hourly/district electricity consumption/load time series identified.
- **TSSPDCL:** https://tgsouthernpower.org/ — checked (2026-12-12). Similar consumer/service orientation. No public open dataset of hourly/district electricity consumption/load time series identified.
- **Note:** Utility internal systems may hold granular data, but public portals reviewed do not expose downloadable district-hourly demand datasets.

---

## 5) data.gov.in
- **What was checked:** Attempted fetch of https://data.gov.in (2026-12-12) via web fetch tool; received non-2xx (403) in that attempt (bot/availability behavior). Direct exhaustive catalog search not completed via automated fetch due to access restriction in this environment.
- **Expected relevance (general):** India Open Government Data Platform may host electricity-related datasets (often state-wise annual/monthly generation/consumption statistics). District-wise hourly electricity demand for Telangana is unlikely to be published there based on typical catalog patterns, but this was not conclusively verified by full search in this audit.
- **Access method (if available):** Open data portal (catalog + downloadable files in various formats) — not verified end-to-end here.
- **Status:** **Not verified / access-limited in this audit session.** Requires manual portal search to confirm presence/absence of relevant Telangana electricity time series.

---

## 6) India Energy Atlas / related portals
- **“India Energy Atlas” (as named in prompt):** No single authoritative URL was assumed. Checked https://www.niti.gov.in/energy (returned 403 on fetch attempt). Other common energy data portals (e.g., NITI energy pages, India Energy Dashboards) were not exhaustively verified.  
- **Status:** **Not confirmed** as a source of Telangana district-wise hourly electricity demand in this audit. May provide aggregate/state indicators.

---

## 7) Other credible public electricity datasets (searched conceptually)
- **Grid-India / POSOCO / SRLDC:** Attempts to fetch `posoco.in`, `srl.dc.in`/`www.srldc.org` encountered transport/availability issues in this environment (no usable page content retrieved). These bodies operate load dispatch; public disclosure of granular historical load curves varies by portal and may be limited or presented differently. **Not verified** from accessible content in this audit.
- **No other public Telangana-specific district-hourly electricity demand dataset was identified** during this Phase 1 review.

---

## 8) Weather data (Open-Meteo Historical Weather API) — tested
- **Endpoint used:** `https://archive-api.open-meteo.com/v1/archive` (Open-Meteo Historical Weather API).
- **Tested (2026-12-12):** Representative Telangana locations (by approximate coordinates). Examples:
  1. Hyderabad area: `latitude=17.385, longitude=78.4867`, `start_date=2025-12-01`, `end_date=2025-12-03`, `hourly=temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,wind_speed_10m`, `timezone=Asia/Kolkata`. Response included hourly arrays with `time` (ISO8601), units, and values (example snippet observed in audit).  
  2. Nizamabad area: `latitude=18.672, longitude=78.094`, `start_date=2025-12-01`, `end_date=2025-12-02`, same hourly variables and timezone. Response returned hourly data successfully.
- **Variables confirmed available in tests:** `temperature_2m` (°C), `apparent_temperature` (°C), `relative_humidity_2m` (%), `precipitation` (mm), `wind_speed_10m` (km/h). Open-Meteo documents additional variables (e.g., dew point, pressure, cloud cover, radiation) that may be useful; not all were tested here.
- **Temporal resolution:** Hourly in the tested calls.
- **Geographic approach for 33 districts:** Open-Meteo is coordinate-based (global). For each district, a representative point (e.g., district headquarters/centroid approximation) can be queried. **Feasibility:** Technically feasible to obtain hourly historical weather series per chosen point via API calls (subject to Open-Meteo terms/rate limits and data model caveats). This does **not** by itself provide measured in-district station networks unless you use specific station products; it provides model/reanalysis-derived gridded historical weather as exposed by the API.
- **Licensing/terms:** Users must comply with Open-Meteo terms of use and attribution requirements as published by Open-Meteo (not reproduced here). Commercial/non-commercial use constraints depend on their current terms.

---

## 9) Cross-cutting notes (important)
- “Dashboard visible but not downloadable”: TGSLDC Power Supply Position shows a table and offers an Excel download for the selected range (tested) — this is downloadable for that aggregated view, but it is **not** district-level and **not** hourly. Other sites may show charts without exports; no such hidden district-hourly export was discovered.
- No login-protected or CAPTCHA-protected datasets were bypassed. Any data requiring authentication was not accessed.
- No fabricated numbers, endpoints, or “assumed” public files were introduced in this audit.