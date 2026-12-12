# Weather Data Profile (Open-Meteo, Hyderabad)

**Source:** `weather_observations` from Open-Meteo Historical Weather API (archive), ingested via pipeline.  
**Location:** Hyderabad only — `districts.slug='hyderabad'`, lat **17.366**, lon **78.476** (verified in config/docs).  
**Provenance:** `provider='open-meteo'`, `model_provenance` states model/reanalysis-derived (e.g. ERA5-family per Open-Meteo) — **not** direct district weather-station observations.

## Coverage (audited)
- Total rows: **480**
- Variables (5): `temperature_2m` (°C), `apparent_temperature` (°C), `relative_humidity_2m` (%), `precipitation` (mm), `wind_speed_10m` (km/h); 96 rows each.
- Time range (stored): **2025-12-01 00:00:00+05:30** to **2025-12-04 23:00:00+05:30** (timezone-aware; Asia/Kolkata offset in stored timestamps).
- Distinct calendar dates present: **2025-12-01, 2025-12-02, 2025-12-03, 2025-12-04** (120 rows/day = 24h × 5 vars).
- Expected hourly slots per (day, variable): 24. Audited day counts show 120 per calendar day across all variables — consistent with 24 hours × 5 variables. No duplicate `(district, observation_time, variable_name, provider)` groups found.
- NULLs in key fields (`observation_time`, `value`, `variable_name`): **0/0/0** in audited set.

## Descriptive statistics (per variable)
| variable_name | unit | n | mean | median | stddev (pop) | min | q25 | q75 | max |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| apparent_temperature | °C | 96 | 24.8406 | 24.35 | 3.0078 | 20.2 | 22.1 | 27.925 | 30.2 |
| precipitation | mm | 96 | 0.0031 | 0.0 | 0.0226 | 0.0 | 0.0 | 0.0 | 0.2 |
| relative_humidity_2m | % | 96 | 60.4688 | 59.5 | 11.8013 | 39.0 | 51.0 | 69.25 | 87.0 |
| temperature_2m | °C | 96 | 23.9552 | 23.65 | 3.0194 | 19.0 | 21.1 | 26.725 | 28.8 |
| wind_speed_10m | km/h | 96 | 7.1969 | 7.2 | 1.8346 | 1.0 | 6.2 | 8.3 | 12.4 |

## Timezone and representation
- Stored as timezone-aware timestamps with offset **+05:30** (consistent with `Asia/Kolkata` usage in collection). Do **not** silently convert to naive UTC in analysis without documenting the choice.

## Spatial limitation
- Only **Hyderabad** is represented. These observations **must not** be described as representing all Telangana districts.

## Visualizations (generated)
- `reports/eda/figures/weather_temperature_hourly.png` (temperature_2m and apparent_temperature over time)

## Notes
- Very short window (4 days). No claims about seasonality or climate. Raw cache files under `data/raw/weather/open-meteo/` (gitignored) provide provenance references recorded in DB.