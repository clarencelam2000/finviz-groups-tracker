## 2026-12-06 — R expectancy passes 2–3, 5m/1m entries, winners + app-feature search (#404, cont.)

**Status:** safe to close once PR #472 merges. Research only, no app change.

**Landed (PR #472):**
- `analyze_r_expectancy.py`: `engine` exit (line-for-line `advance.js` port, 382/382 parity vs node), `ariel` exit, 5m setups (`pdh5`, `orh5`, `uar5_*`, `_worst`), 1m reruns (`uar1_*`, `pdh1`).
- New `r_features.py` (app-feature join), `search_r_criteria.py` (2-feature rules, real R + `ex_top3` / shuffle `noise_floor`), `analyze_r_winners.py` (quintile steadiness). Tests in `tests/test_r_research.py`.
- Findings in `knowledge/r-expectancy-2026-12.md` § Passes 2–3.

**Findings:**
- U&R bought on the cross is positive at every level (21EMA +0.35R Ariel). Breakouts stay ≤ 0.
- 1m check says the 5m fill overstates by ~0.15–0.25R.
- Ariel management is best on 6 of 7 setups.
- The top 5% of picks hold 57% of the move.
- Only 8 of 651k rules beat the shuffle without leaning on their top 3 trades.

**Caches:** Yahoo 5m/1m caches live only in gitignored `exports/r_expectancy/` and are perishable.

**Next:**
- R-EXP-5M-ARCHIVE: owner decision.
- R-EXP-PICKS-GAP: picks history is missing 10-19→10-30 and 11-04→11-19.
- R-EXP-SCOREBOARD: still waiting for a stable edge.

### 2026-12-06 addendum — R study round 3 (owner feedback)

- Replaced the 0.25-ATR R floor with `SLIPPAGE_ATR` = 0.02 per side. Tight U&R stops now keep their large R; U&R 21EMA Ariel is +1.01R, and is gone at 0.05 slippage (R-EXP-SLIPPAGE).
- Added `tail_n` / `tail_dates` (10R+ trades and the dates they came from) to the rule search.
- New `scripts/analyze_r_in_trade.py`: red day-1 closes almost never become 10R+ trades; 83–91% of U&R 10R+ winners were ≥ +3R at the day-1 close. Candidate app fact: R-EXP-DAY1-FACT.
- Committed `knowledge/app-feature-inventory.md` and a README summary table.
- 1m bars were a one-time calibration of the 5m fill order. Only 5m is proposed for archiving.

### 2026-12-06 addendum 2: ex-top-3 removed, 5m archive live

- Removed `ex_top3`, `top3_share` and the `cap` column from the search and winners scripts (owner: "I don't get it"). Nothing ranked on them; the worse-half `floor` and `tail_n`/`tail_dates` remain.
- 5m bars are now archived. `archive_bars.py --interval 5m` runs weekly beside 30m. I seeded `bars` directly (commit ad60721e) with 13 weekly files covering 2026-09-11 → 12-04. Data before ~10-07 can no longer be fetched from Yahoo.
- Fixed `load_30m`: it read every file on the branch and would have mixed in the 5m bars. The R study now reads 5m from the archive.
- First scheduled 5m run: the Saturday after merge. Check the Actions log for "5m archive: … bars newer than the archive".
