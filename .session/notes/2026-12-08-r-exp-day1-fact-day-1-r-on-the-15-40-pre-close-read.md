## 2026-12-08 — R-EXP-DAY1-FACT: day-1 R on the 15:40 pre-close read

**Status:** safe to close once the PR merges (worker auto-deploys on merge).

**What landed:** `worker-positions/src/preclose.js` — `day1Fact(pos, bar)` (pure): for a position whose
`entry_date` == the advisory's trade_date, R = (close − fill)/(fill − initial_stop), ATR = (close − fill)/bar.atr
(null when a denominator is missing/≤0). Stored as `category:"day1"` items inside the existing `preclose_advisory.items`
JSON — no migration, no new column, `n_flagged` still counts exit items only. The entry-day engine guard is unchanged
(no false stop_hit). PWA `advisoryBandHtml` splits day1 items out and `posDay1FactsHtml` renders
"TICKER Day 1: 303.21 vs fill 305.41 · −0.3R · −0.24 ATR" in neutral slate (facts only). releases 2026.12.08, sw v119.

**Checks:** worker vitest 314/314. Python suite: 957 pass; 11 `test_generate_ai.py` failures + 5 Playwright-import
collection errors are identical on the untouched base (container env), not from this change.

**Next:** watch the first real 15:40 run on an entry day to see the line render live.
