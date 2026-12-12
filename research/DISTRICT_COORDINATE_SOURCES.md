# District Coordinate Sources (Telangana, 33 districts)

**Date:** 2026-12-12  
**Purpose:** Record representative latitude/longitude used (or intended) for Open-Meteo weather collection per district, with sources and caveats.  
**Rule:** Do **not** invent coordinates. If not verified from a reliable source, coordinates remain `null` in configuration.

## Method (attempted)
- Preferred sources: official/state gazetteers, Survey of India references, and Wikipedia district pages (which often list coordinates in infoboxes). Web fetches were attempted where feasible.
- Representative point: typically district headquarters / administrative center unless stated otherwise. This is an approximation for areal districts and must be documented.

## Status summary
- **Verified (documented below):** Hyderabad (from Wikipedia page for Hyderabad district, India — infobox coordinates cited). Nizamabad and a few others were used as test points in Phase 1 Open-Meteo checks but those test coordinates were ad-hoc approximations noted in audit; they are **not** re-verified here as official HQ coordinates unless cited. For strictness, only Hyderabad is listed as verified below from an inspected source in this session; others remain **unverified** in `src/poweriq/config/districts.py` (all null) pending per-district citation.
- **Unverified:** Remaining 32 districts — coordinates not confirmed from a cited reliable source in this session. Configuration must keep them `null`.

## Verified entries

| District | Representative point description | Latitude | Longitude | Source | Notes |
|---|---|---|---|---|---|
| Hyderabad | Hyderabad district (city/district context) — coordinates shown on Wikipedia infobox | 17.366 | 78.476 | Wikipedia, “Hyderabad district, India”, infobox “Coordinates (Hyderabad): 17°21′58″N 78°28′34″E / 17.366°N 78.476°E”. Retrieved 2026-12-12 from https://en.wikipedia.org/wiki/Hyderabad_district,_India | Used as a reasonable district/city reference point; Open-Meteo tests in Phase 1 used a nearby point (17.385, 78.4867) for API validation — different from this cited point; for production, prefer this documented point or another explicitly sourced HQ centroid and update config + provenance. |

## Unverified entries (require sourcing)
All other districts in `src/poweriq/config/districts.py` (Adilabad, Bhadradri Kothagudem, Hanumakonda, Jagtial, Jangaon, Jayashankar Bhupalpally, Jogulamba Gadwal, Kamareddy, Karimnagar, Komaram Bheem Asifabad, Khammam, Mahabubabad, Mahabubnagar, Mancherial, Medak, Medchal–Malkajgiri, Mulugu, Nagarkurnool, Nalgonda, Narayanpet, Nirmal, Nizamabad, Peddapalli, Rajanna Sircilla, Ranga Reddy, Sangareddy, Siddipet, Suryapet, Vikarabad, Wanaparthy, Warangal, Yadadri Bhuvanagiri): **no verified coordinate recorded in this session**. Do not assign coordinates without a cited source.

## Recommendations
1. For each district, obtain coordinates from an authoritative source (e.g. district official website “contact/about” pages, Census of India gazetteers, Survey of India, or Wikipedia infobox with stable citation) and record URL/title and retrieval date.
2. Update `src/poweriq/config/districts.py` (and/or DB seed) only with verified values plus `coordinate_source`.
3. Re-run Open-Meteo collection only after coordinates are verified and documented.