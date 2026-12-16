## 2026-12-06 — R-multiple expectancy by entry setup (PICKS-4B pass 1, issue #404)

**Status:** safe to close once the PR merges.

**Landed:** `scripts/analyze_r_expectancy.py` (+ `tests/test_analyze_r_expectancy.py`, 21 tests), `knowledge/r-expectancy-2026-12.md`, README params table, CLAUDE.md / scripts/CLAUDE.md rows, SPRINT (PICKS-4B pass 1; new R-EXP-ENGINE, R-EXP-ARIEL, R-EXP-5M, R-EXP-SCOREBOARD).

**Owner definitions (2026-12-06 chat):** U&R = undercut of prior low / 21EMA / 50SMA / swing low, buy the cross back above, stop = today's low. Red candle = close below prior close. 30m entries: ORH (5-min close above the 09:30–10:00 high, stop OR low) and V6b pivot (after a red 30m string, break of the latest green bar's high, stop its low, void on a 30m close below the string low). Exit pass 1 = stop or close below 21EMA / 50SMA; pass 2 = owner's real management; pass 3 = Ariel rules. `knowledge/swing-style-rulings.md` is the owner's rules doc.

**Findings:** every setup ≈0 to −0.3R per trade with pass-1 exits. RSI(3) at the pick-day close splits PDH clearly (≥70: −0.37R, <50: −0.05R, since 09-11, 50SMA exit); red prior candle does not help. Four measurement traps found and fixed (see the knowledge doc § Measurement decisions): signal-close entry, same-bar ordering, U&R hindsight fill, near-zero stops (MIN_RISK_ATR = 0.25), broken Finviz ATR cells.

**Data:** Yahoo daily bars cached in gitignored `exports/r_expectancy/` (re-fetch ~12 min, nothing perishable). 30m bars from the `bars` branch (2026-09-11 → 2026-12-04). Picks history read through `picks_store.load_history_df()` (#455 merged mid-session).

**Next:** R-EXP-ENGINE (replay advance.js) is the obvious next step.
