# Data Availability Matrix (Telangana, 33 districts)

**Date:** 2026-12-12  
**Basis:** Phase 1 research only (public sources reviewed as documented in `DATA_SOURCE_AUDIT.md`).  
**Important:** No district-level electricity consumption/demand observations were fabricated. Any “availability” below reflects what was **found or not found** in public sources reviewed.

## Official district list (reference)
The 33 districts (per Government of Telangana / commonly published lists; reference used: Wikipedia page “List of districts of Telangana”, reviewed 2026-12-12) are:  
Adilabad, Bhadradri Kothagudem, Hanumakonda, Hyderabad, Jagtial, Jangaon, Jayashankar Bhupalpally, Jogulamba Gadwal, Kamareddy, Karimnagar, Komaram Bheem Asifabad (also listed historically as Kumuram Bheem Asifabad), Khammam, Mahabubabad, Mahabubnagar, Mancherial, Medak, Medchal–Malkajgiri, Mulugu, Nagarkurnool, Nalgonda, Narayanpet, Nirmal, Nizamabad, Peddapalli, Rajanna Sircilla, Ranga Reddy, Sangareddy, Siddipet, Suryapet, Vikarabad, Wanaparthy, Warangal, Yadadri Bhuvanagiri.

> Note: Naming variants exist in some sources (e.g., “Kumuram Bheem Asifabad” vs “Komaram Bheem Asifabad”). The list above follows the set enumerated in the reviewed Wikipedia table context.

---

## Matrix

| District name | Electricity data availability (district-level) | Historical coverage (district-level) | Temporal frequency (district-level) | Actual source (district-level, if any) | Weather data availability (hourly historical, via Open-Meteo by coords) | Data access limitations | Verification status |
|---|---|---|---|---|---|---|---|
| Adilabad | **Not found** in public sources reviewed | N/A | N/A | None identified (no public district-level load/demand dataset found) | **Feasible in principle**: query Open-Meteo Historical Weather API by representative lat/lon (not exhaustively enumerated for all 33 here); tested successfully for other Telangana points | No public district electricity time series located; weather is model/reanalysis-based via API (terms/rate limits apply) | **Unverified for electricity**; weather approach **verified by test pattern** (API works) |
| Bhadradri Kothagudem | **Not found** | N/A | N/A | None identified | Feasible in principle (coord-based) | Same as above | Unverified (elec); weather test pattern verified |
| Hanumakonda | **Not found** | N/A | N/A | None identified | Feasible in principle (coord-based) | Same as above | Unverified (elec); weather test pattern verified |
| Hyderabad | **Not found** (no public district-hourly/official district load series identified) | N/A | N/A | None identified | **Verified by test**: Open-Meteo Archive API returned hourly data for ~17.385,78.4867 (2025-12-01–03) including temp, apparent temp, RH, precipitation, wind speed (Asia/Kolkata) | No public district electricity dataset; weather API is third-party/model data, subject to Open-Meteo terms | Electricity: **Unverified/Not available publicly**. Weather: **Tested OK (representative point)** |
| Jagtial | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Jangaon | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Jayashankar Bhupalpally | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Jogulamba Gadwal | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Kamareddy | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Karimnagar | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Komaram Bheem Asifabad | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Khammam | **Not found** | N/A | N/A | None identified | Feasible in principle (coord-based testable) | Same as above | Unverified (elec); weather test pattern verified |
| Mahabubabad | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Mahabubnagar | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Mancherial | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Medak | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Medchal–Malkajgiri | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Mulugu | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Nagarkurnool | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Nalgonda | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Narayanpet | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Nirmal | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Nizamabad | **Not found** | N/A | N/A | None identified | **Verified by test**: Open-Meteo Archive API returned hourly data for ~18.672,78.094 (2025-12-01–02) including temp, apparent temp, RH, precipitation, wind speed (Asia/Kolkata) | No public district electricity dataset; weather API third-party/model data, subject to Open-Meteo terms | Electricity: **Unverified/Not available publicly**. Weather: **Tested OK (representative point)** |
| Peddapalli | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Rajanna Sircilla | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Ranga Reddy | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Sangareddy | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Siddipet | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Suryapet | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Vikarabad | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Wanaparthy | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Warangal | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |
| Yadadri Bhuvanagiri | **Not found** | N/A | N/A | None identified | Feasible in principle | Same as above | Unverified (elec); weather test pattern verified |

## State-level electricity (context, not district-level)
- **TGSLDC Power Supply Position (public page):** State-level daily aggregates (energy MU, peak MW, source mix summary) visible; Excel download endpoint tested for a date range (`PSP.xlsx`). **Not district-wise, not hourly.** Source: https://tgsldc.in/power-supply-position/
- **TGTRANSCO Power Statistics page:** Aggregated/capacity and some annual/provisional figures (state context). **Not district-wise time series.** Source: https://www.tgtransco.com/others/power-statistics
- **CEA/TGERC/DISCOM portals:** No public district-level hourly/15-min demand datasets identified in reviewed pages (see `DATA_SOURCE_AUDIT.md`).

## Explicit warnings
- **Do not fabricate** district-level electricity observations.
- **Do not derive** district-level hourly values by distributing state-level demand unless a transparent, validated allocation methodology is approved and documented later; such derivation was **not** performed in Phase 1 and is **not** presented as real data here.