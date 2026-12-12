# Data Dictionary (Phase 2)

**Date:** 2026-12-12  
**Scope:** Documents intended/observed fields for collected datasets. Update as implementation evolves.

## 1) TGSLDC Power Supply Position (daily, state-level) — from XLSX export
Source: TGSLDC Power Supply Position download endpoint (observed). One row per date in exported range (daily). Geographic level: **state (Telangana)**.

| Field (proposed normalized name) | Source/header context (observed) | Unit | Type | Notes |
|---|---|---|---|---|
| `observation_date` | `Date` (dd-mm-yyyy in samples) | calendar date | date | Daily observation date as published. |
| `energy_required_mu` | `Energy (MU) / Required` | MU | decimal | Do not convert to MW without time basis. |
| `energy_met_mu` | `Energy (MU) / Met` | MU | decimal |  |
| `energy_diff_mu` | `Energy (MU) / Diff` | MU | decimal | May be positive/negative per sheet conventions (observe). |
| `genco_thermal_mu` | `Genco (MU) / Thermal` | MU | decimal |  |
| `genco_hydel_mu` | `Genco (MU) / Hydel` | MU | decimal |  |
| `genco_total_mu` | `Genco (MU) / Total` | MU | decimal |  |
| `src_singareni_mu` | `Other Sources (MU) / Singareni TPP` | MU | decimal |  |
| `src_cgs_purchased_mu` | `Other Sources (MU) / CGS and Purchased` | MU | decimal |  |
| `src_ipps_gas_mu` | `Other Sources (MU) / IPPs (Gas)` | MU | decimal |  |
| `src_nces_others_mu` | `Other Sources (MU) / NCEs and Others` | MU | decimal |  |
| `src_tg_share_apists_mu` | `Other Sources (MU) / TG Share of APISTS` | MU | decimal |  |
| `grand_total_mu` | `Grand Total (MU)` | MU | decimal |  |
| `reversible_pump_consumption_mu` | `Reversible Pump Consumption (MU)` | MU | decimal |  |
| `demand_unrestricted_peak_mw` | `Demand (MW) / Unrestricted Peak` | MW | decimal | Instantaneous/peak measure as labeled; not energy. |
| `demand_deficit_surplus_mw` | `Demand (MW) / Deficit / Surplus` | MW | decimal | As labeled on sheet. |

**Provenance fields (to store):** source URL, request `from`/`to`, download timestamp (UTC/IST noted), raw filename/path, file hash (recommended), ingestion run id.

## 2) Weather observations (Open-Meteo Archive API), hourly
Geographic level: **district** (one logical series per district coordinate set).

| Field | Description | Unit | Notes |
|---|---|---|---|
| `district_id` | FK to districts table | — | Required. |
| `latitude` / `longitude` | Representative coordinates used | decimal degrees | Store the exact coords queried; record source/attribution. |
| `observation_time` | Timestamp of hourly observation | ISO8601 / timestamptz | Use `timezone=Asia/Kolkata` per request; store consistently. |
| `variable_name` | e.g. `temperature_2m`, `apparent_temperature`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m` | — | Only verified variables collected. |
| `value` | Numeric value | per Open-Meteo units | Units: °C, °C, %, mm, km/h for the initial set (confirm from API response). |
| `unit` | Unit string | — | Persist from API `hourly_units` when available. |
| `provider` | e.g. `open-meteo` | — |  |
| `model_provenance` | Text note | — | Must state model/reanalysis-derived (e.g. ERA5-family per Open-Meteo docs) — **not** district station measurements. |
| `raw_response_ref` | Path/hash of cached JSON | — | For provenance. |

## 3) Districts (reference)
| Field | Description |
|---|---|
| `district_id` | Stable identifier (slug) |
| `name` | Official/display name (33 Telangana districts) |
| `latitude` / `longitude` | Representative point |
| `coordinate_source` | How coordinates were chosen (e.g. district HQ reference) |
| `active` | Whether collection is enabled |

## 4) Data sources / ingestion runs
Minimum recommended fields: `source_name`, `source_url`, `access_method`, `fetched_at`, `parameters` (JSON), `status`, `notes`.