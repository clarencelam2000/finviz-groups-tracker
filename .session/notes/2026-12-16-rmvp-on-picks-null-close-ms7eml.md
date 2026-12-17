## 2026-12-16 — PR #574 merge + RMVP pivots on Picks/Morning (RMVP-PICKS) + Yahoo null last close fix (LAST-CLOSE-PY)

**Status:** #576 merged (owner said merge, 2026-12-16). RMVP-FILTER PR open. RMVP-PICKS-LIVE and LAST-CLOSE-LIVE are still checks for tonight.

**Done first:** reviewed + merged PR #574 (Back button history + Since you last looked), all CI green, reviewer comment already there. Live smoke after deploy: release 2026.12.16.5, all tabs ok, only the expected `*_bench.json` 404s (first written Dec 17 10:05).

**Found on the live app / data (06:00 ET):** Yahoo still serves the 12/15 daily bar with `close: null` the next morning (NVDA: high/low set, close null, `meta.regularMarketPrice` = the close). Effects: `radar_recent.json` / `radar_waves.json` / `etf_board.json` end 12/14 while groups are on 12/15 (the radar drops a session most names miss, `MIN_SESSION_PRICED_SHARE`), so Leaders/RS line/Today radar lines/Since-last template line read a day old; and a picks run made at that hour (e.g. a late backstop) would write blank `close_spark`/ATRP (burst penalty off).

**Landed (one PR, no CSV change):**
- LAST-CLOSE-PY: `yahoo_splits.last_bar_close()` + `clean_chart` step 0 — fill the final daily bar's null close from `meta.regularMarketPrice` (same exchange date, inside high/low ± `LAST_CLOSE_TOLERANCE` 0.1%, `dataGranularity == "1d"` only). Python twin of the worker's `lastBarClose()`. Every Python reader gets it (price_history, theme_radar → basket_etfs/etf board). Verified at 06:00 ET: all 162 picks' close_spark equal last night's committed values; radar `bars_from_chart` now ends 12/15 (SPY 688.57 = benchmark close).
- RMVP-PICKS: `price_history.rmvp_read()` (live levels of `rmvp.rmvp_levels`, rounded) from the same 1y payload (`fetch_price_reads(..., rmvp=dict)` out-param, own try) → `write_rmvp_json` → DERIVED `data/picks/rmvp_latest.json` (`RMVP_JSON_NAME`; [] = no live level, absent = no read). Committed the real 12/15 file (162 tickers, 136 with a live level, 26 KB) so it shows before tonight's run. Freshness store `rmvp`.
- PWA: `loadRmvp()` with `loadPicks`; pure `rmvpNearest()` (nearest at/above the price, else nearest below; Morning recomputes vs the live price + status ATR) and `rmvpAwayText()` ("+0.4 ATR", + = level above, same sign as Lookup's row); Picks row chip `.pick-rmvp-chip`, expanded card row, Morning card row, Focus levels column + Copy levels line (levels rows carry `rmvp`, so `pickLevelsText` stays pure). Guide `rmvp` gets `morning` + a bullet; moaty-metrics section. Release folded into 2026.12.16.6 (merged two Focus bullets; 2-per-date cap), sw v171.
- Cross-check: Python levels = the Lookup chart's (worker bars + JS `rmvpLevels`) on WTW, BRO, VRSK, PG, CHD, ARXS.
- Tests: `tests/test_rmvp_picks.py` (rmvp_read parity on the 4 real fixtures, write/omit, fetch wiring, error isolation, null-close fill rules, Node helpers, Copy line). Full suite 2,191 passed; failing = the known sandbox-only Streamlit test (+ the levels harness one, fixed). Local browser check: 95 chips, 10 level cells, no overflow, no errors.

**Decided myself:** chip neutral sky (the chart's RMVP colour, no verdict); nearest level above wins (the next breakout level), below only when none above; watch cards get no RMVP row (watch tickers aren't in the picks file).

**Next:** RMVP-PICKS-LIVE, LAST-CLOSE-LIVE (tonight). Idea: RMVP-FILTER (ask owner).
Sandbox: Python Playwright needs `/opt/pw-browsers/*-1259` → `-1243` symlinks (not committed).

## Review fixes (407a9a66)

The reviewer subagent found no bugs. It raised 3 fixes: an old `rmvp_latest.json` beside newer picks is now ignored (`rmvpFor` + `rmvpPicksDate`), an `atrp_stats` error now keeps the bars for RMVP, and the Morning RMVP row is hidden when there's no live price. Not changed: the double deepcopy (cost only) and the mid-session fill (can't happen: the intraday close isn't null, and picks are guarded at 16:30 ET). PR comment posted.

## CI race fix

`test_pwa_positions.py::test_confirm_exit_edited_fill_sent_as_exit_price` failed twice in CI (passed locally). `renderPositions()` lazy-loads `radar_waves.json` (RS-LINE-POS) and re-renders when it lands, and the live fetch could land mid `page.fill()`. The Positions test routes now answer it with a 404 straight away. All checks green after the fix.

## #576 merged; RMVP-FILTER (second PR)

- #576 needed a merge with default (RS-line/vs SPY release + Guide conflicts). Resolved as: default's vs_spy_today Guide detail, our rmvp tabs (+morning). Our release entry is on top as 2026.12.16.7, cache v172. Merged by squash, `621d139d`.
- RMVP-FILTER (owner: "do that RMVP filter idea"): pick filter `rmvpMaxAtr` + `rmvpSide` (any / under = pivot above price / over = pivot below price) + `rmvpEma21` checkbox (only pivots flagged within 0.5 ATR of the 21EMA at coil end). Pure `rmvpFilterDist`, `rmvpFilterLevels`; `rmvpNearest(..., side)` + `rmvpChipSide()` so the row chip shows the pivot the filter reads. Live data check 2026-12-16: 0.5 ATR → 15 of 113 (8 above + 7 below), 1.5 ATR → 61, + on 21EMA → 4; survives reload; Morning narrows too.
- Also fixed a test race in `test_pwa_lookup_setup.py::test_rs_strip_switches_...`: it waited for "SOXX", which shows in "SOXX loading…"; it now waits for "(group ETF)" / "(sector)". Failed ~1 in 3 runs locally.
- Release folded into 2026.12.16.8 (bullet 4), cache v173.
