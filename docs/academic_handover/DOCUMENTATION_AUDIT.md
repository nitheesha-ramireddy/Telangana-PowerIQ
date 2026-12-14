# Documentation Audit (gaps, inconsistencies, and handling guidance)

This audit records observations from inspecting the repository. It does **not** rewrite original research files; the report writer should handle items below explicitly.

---

## 1) Potentially outdated / misleading phrasing (review before citing)
- **`README.md` intro line:** states “hourly load forecasting platform…” while the project’s verified implemented forecasting is **daily** `energy_met` next-day plus a separate **monthly** total forecast (and research docs emphasize state-level daily).  
  - **Affected:** `README.md` (top).  
  - **Evidence needed:** Confirm intended scope in current repo state (commits/docs say daily focus).  
  - **Report handling:** Describe the **current implemented scope** (daily + monthly) as documented in `README.md` notes and Phase 11/12 docs, not “hourly load forecasting” as a completed feature.

- **`README.md` says “Phase 1–2 in progress”:** later phases (3–12, frontend, refresh) are documented and committed.  
  - **Affected:** `README.md`.  
  - **Report handling:** State phases completed per `PROJECT_DEVELOPMENT_TIMELINE.md` and git history; note README text may be stale.

## 2) Numerical results scattered across many files
- Daily model metrics appear in `research/forecasting/FINAL_MODEL_COMPARISON.md`, Phase 7.2/7.3/7.4/8 docs, and CSV/JSON under `reports/forecasting/`.  
  - **Risk:** Different “n” or aligned vs raw comparisons (noted in FINAL_MODEL_COMPARISON caveats).  
  - **Report handling:** Prefer `FINAL_MODEL_COMPARISON.md` narrative + cite the specific CSV/JSON files it lists; state caveats.

## 3) Test counts
- Several docs mention “59 passed, 1 skipped, 2 warnings” (e.g. Phase 10/11 notes).  
  - **Risk:** Counts change over time.  
  - **Report handling:** Either re-run tests and report current results with date, or attribute the number to the specific doc/date and say “as reported in …”.

## 4) Monthly forecasting evaluation detail
- `research/forecasting/PHASE_12_MONTHLY_FORECASTING.md` describes baseline comparison on a test window; states limitations (e.g. no separate validation set described for that selection in that text).  
  - **Report handling:** Include those limitations verbatim in spirit; do not claim a fully tuned ML monthly model beyond what is documented.

## 5) Weather data
- Repo contains weather collection/profile docs; final daily forecast does **not** use weather.  
  - **Risk:** A reader might assume weather features are used.  
  - **Report handling:** Explicitly separate electricity data path from weather exploration; cite `DATA_OVERLAP_ANALYSIS.md`, `WEATHER_DATA_PROFILE.md`.

## 6) Figures/tables not embedded as images everywhere
- Many reports are Markdown tables/text; some may reference external images not present.  
  - **Report handling:** List figure sources you actually use; if an image is missing, describe the table/textually or omit.

## 7) Institution/supervisor/student metadata
- Not present in repo.  
  - **Report handling:** Use placeholders in the report template; do not invent.

## 8) Untracked local files
- `data/reports/refresh_tgsldc_2026-12-11_...json`, `...2026-12-14...json` may exist untracked (seen in `git status` at handover time).  
  - **Report handling:** Do not cite untracked local artifacts as official repo evidence unless committed; prefer committed docs under `research/`.

---

## Recommended verification checklist before finalizing the report
1. Re-open cited Markdown files and confirm numbers/tables still match.
2. Run `git log --oneline -15` and align timeline language.
3. Optionally re-run `pytest` and frontend build and record dates.
4. Confirm API routes in `src/poweriq/api/routes/*.py` match what you wrote.
5. Confirm current frontend nav/tabs in `frontend/src/App.tsx` match screenshots/description.
