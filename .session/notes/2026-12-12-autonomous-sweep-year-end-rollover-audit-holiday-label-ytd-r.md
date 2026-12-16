## 2026-12-12 — Autonomous sweep: year-end rollover audit (holiday label, YTD reset)

**Status:** PR open (owner merges). Safe to close once it merges; should merge before 2026-12-28.

- **Checked first:** live app smoke clean on all tabs, `validate_data` OK, pipeline green since 11-20 (the 12-12 10:20 UTC AI failure was the ruleset GH013; 12-11 AI already landed). Closed #509–#512 (done in #516) and #256 (Gemini 2.5 no longer used).
- **FRESH-HOLIDAY:** `freshnessLabel()` knew weekends only, so the Monday after Christmas/New Year's and the Tuesday after a Monday holiday read red "Stale · 4d". Now counts sessions in the gap with a JS `NYSE_HOLIDAYS` (drift-guarded vs `collect.py` by `tests/test_pwa_freshness.py`). Also fixed: Sunday with Thursday data said "Weekend" (Friday missed).
- **YTD-RESET:** Finviz YTD restarts in January; YTD rank deltas across Jan 1 would be median 49 places vs 4 (measured on 12-11 data). `compute_deltas` now blanks `rank_ytd_delta_Wd`/`perf_ytd_delta_Wd` when the lookback date is last year, `rank_trend_slope` uses this year's sessions only; Movers placeholder explains it. Rerunning 12-11: no diff.
- **Checked, no bug:** `archive_bars` ISO week 53 (uses iso_year for folder and name); holiday guards in collect/morning/held/picks; NYSE 2027 table (fixed a wrong comment about 2027-12-31).
- **Filed #523 HALF-DAY-PRECLOSE:** on 13:00-close days the 15:30/15:40 pre-close reads run after the close (labels only). Needs owner call.

**Live checks:** 2026-12-28 header says "Holiday · data from Dec 24" in grey. 2027-01-04..08 YTD 5d deltas blank, filled from 01-11; Movers YTD shows the "restarted" message.

**Same sweep, other PRs (each independent, owner merges):**
- **#525** (tier auto): fixes the `test_pwa_manual_entry` CI flake (form opened before the three worker fetches settled and re-rendered it). It hit #524 shard 3 and #527 shard 3; reruns passed.
- **#526** TAXONOMY-DRIFT (#265): `validate_data.py` now fails when the newest date has a sector/industry name missing from `finviz_sector_industry_map.json` (fix: re-run `seed_taxonomy.py`).
- **#527** CI-LINT-2: ruff now also checks F401/F541/F841/B023; 35 findings fixed (two real late-binding closures in `archive_bars.py`/`picks_metrics.py`, both made explicit).
- **#528** (#274): picks gate window 120 min confirmed sufficient from 79 EOD runs (finish p95 5.3 min after 17:00, longest run 11.7 min). Docs only.
- **Not touched, owner's call:** 12 stale open PRs (#362 #361 #358 #357 #278 #277 #172 #148 #146 #95 #76 #55); #357/#358 (WS5-4b) hold real unmerged work.
