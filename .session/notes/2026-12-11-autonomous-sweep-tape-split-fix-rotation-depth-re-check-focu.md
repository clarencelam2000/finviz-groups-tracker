## 2026-12-11 — Autonomous sweep: tape split fix, rotation depth re-check, Focus parity, #489 unblock

**Status:** PR #507 open for owner merge; safe to close once it merges. Owner said yes to both asks below: #489 resolution pushed, SPY backfill done (in #507).

**What landed (PR #507, branch `claude/affectionate-noether-ecxj2x`):**
- **TAPE-1 (bug):** `analyze_signals.efficiency_series` counted SPY rows as sessions, so the "10-session" tape window on 11-20 → 12-03 spanned ~22 sessions across the Nov SPY gap. It now takes the snapshot calendar (`sessions=`); `compare_rules`/`compute_spread`/`compute_streaks`/`analyze_r_expectancy.tape_labels` pass it. 9 dates lose their tape label, 1 flips. Test fails on old code.
- **EMRG-4 / EMRG-19 research:** `knowledge/rotation-depth-recheck-2026-12-11.md`. 103 dates, 10 sessions: regime ranks 1–10 +1.25pp vs the average group, ranks 11–14 +0.34 (−0.17 chop), ranks 15–40 a flat ~+0.3; deployed rotation (14) +0.98. The decile gradient is a staircase overall but reverses in Sep and Nov. No selector change proposed.
- **PICKS-3B-FOCUSTEST:** `tests/test_pwa_focus_parity.py` (Playwright, real 2026-12-10 pool in `tests/fixtures/focus_parity/`, clock pinned) checks that the PWA Focus list matches `replay_picks` (same names, score ±1 on the ×100 badge). Mutation-checked. The only gap: the app counts days-to-earnings from today, the replay from the picks date (HEI 25 vs 31). `replay(..., as_of=)` was added, and `collect_morning` now passes today, so the 10:05 scrape universe matches what the app shows.
- SPRINT: stale 🟡 rows closed (PART-TDZ, AI-STALE-SHA, BURST-CHIP-WRAP, THEME-BREADTH). CHORE-1 re-checked: `Infrastructure Operations` is still a live Finviz filter with no members, so it is not stale; suggest closing.

**Owner said yes (both done):**
1. **PR #489** conflict resolution pushed to `claude/laughing-brown-26vqrf` (merge with default, both CI jobs kept in tests.yml, SPRINT/notes unioned, `test_collect_parsing.py` updated for REPO-GUARDS-4's raise, ATRP stub fix in the morning test, REPO-GUARDS test switched to `test_playwright_tests_are_found_by_the_ci_grep`).
2. **SPY backfill:** new `scripts/backfill_bench_perf.py` (+ tests) wrote 12 SPY rows 11-04 → 11-19, perf_* only, from Yahoo daily closes (Finviz windows measured: 1/5/21/63/126 sessions, year = 365 calendar days, ytd vs prior-year close; matches existing rows to 0.02pp). Reran `compute_deltas.py` 11-04 → 12-10. Those 12 dates had no delta rows at all (snapshots were backfilled in #468 without deltas), so +132 sector / +1,728 industry rows; existing rows changed only in rs_slope/rs_accel/rs_new_high/rs_cross on 11-20 → 12-09.

3. **Watchlist fetch loop (app bug, found via #489's CI):** a failed `/watchlist` fetch made Lookup/Picks re-render and refetch forever. I fixed it here first, then found #489's session fixed it too (WATCHLIST-LOOP, more complete: also clears the flag on sign-in/refresh; same release number 2026.12.11.7). Dropped my copy so the two PRs don't collide; #489 carries the fix.
4. **BENCH-1130 / BENCH-GAP-2 (owner yes):** SPY 2026-11-30 row rewritten from Yahoo via new `--replace` mode (it was a Dec 1 pre-market scrape: perf_day 0.29 → 0.63); deltas rerun 11-30 → 12-10 (RS columns only). QQQ/IWM filled 09-28 → 11-19 (they had never been collected before 11-20). After this, every benchmark ticker has a row on every session since 09-28.

**Note:** once #489 merges, the `--ignore=tests/test_pwa_focus_parity.py` line this PR adds goes away with the grep switch. Whichever PR merges second resolves one trivial conflict in tests.yml.

**Next:** today's live checks from the previous sweep still apply: the EOD AI run uses the fresh snapshot (AI-STALE-SHA), the 10:05 morning log shows no 30 s waits (FINVIZ-GRID-WAIT), and the first scheduled PWA smoke fires around 01:17 UTC. EMRG-19: re-run around 2026-12-16, when live v5/v6 rows settle.
