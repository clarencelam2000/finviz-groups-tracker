## 2026-12-08 — July truncated-ticker repair (PICKS-TICKER-TRUNC)

**Status:** safe to close once this PR merges.

**What landed**
- PR #472 merged (R study rounds 3–4, 5m bar archive, in-trade study, feature inventory, "your call" rule).
- The owner said to go ahead with the recommendations that were high confidence. That covered the July repair. The day-1 R fact was a mild, conditional yes, so it was not built (SPRINT R-EXP-DAY1-FACT notes why).
- New `scripts/repair_truncated_tickers.py` plus `tests/test_repair_truncated_tickers.py`. It repaired 156 rows on 2026-07-16/17 in `data/picks/history/picks_2026-07.csv`. Only the `ticker`/`Ticker` cells changed (verified with a cell-by-cell diff). 153 rows were checked against Yahoo's daily range for that date; NSA, LXP and VAL rest on name or our own prices.
- The missing ~150 rows/day on those dates were overwritten by the collapsed key and can't be recovered. Written up in `knowledge/investigations/picks-ticker-duplication-2026-07-15.md` § Data repair.

**Next:** R-EXP-MGMT-ABLATE (which Ariel rule drives the gap), R-EXP-PICKS-GAP, R-EXP-SCOREBOARD. The first weekly 5m archive run is Saturday 2026-12-12.

**Addendum (2026-12-08, later):** PR #477 merged. The owner confirmed they use a day-1 cut, so R-EXP-DAY1-FACT is now Ready to build (see SPRINT for the shape). Recommended next session: build it on its own, in a fresh session.
