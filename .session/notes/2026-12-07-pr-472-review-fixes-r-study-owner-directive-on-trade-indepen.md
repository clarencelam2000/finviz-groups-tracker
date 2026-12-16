## 2026-12-07 — PR #472 review fixes (R study) + owner directive on trade independence

**Status:** safe to close once the fixes PR (into #472's branch) is merged.

**What landed (on top of #472):**
- `archive_bars.yml`: the 5m step is `continue-on-error`, so a 5m failure can't stop the 30m
  commit; a later step still warns, fails the job and opens the alert issue.
- `analyze_r_expectancy.py`: pick-day High/Low (pdh trigger/stop, prior_low level) from the
  Yahoo bar, not the Finviz picks row (split-adjustment mismatch). Test added.
- `search_r_criteria.py`: noise line = 95th pct over `NOISE_SHUFFLES` = 20 shuffles
  (`--noise-runs`). Test added. (`analyze_r_winners.py` already used 5 seeds — no change.)
- `knowledge/alpha-study-working-agreement.md` §§ 6–7: the owner rejects "overlapping trades /
  independence" objections (they add to positions, each trade has its own stop) and any
  penalising of the long tail or low win rate.

**Not changed:** the slippage sensitivity of U&R is not a code bug; it stays R-EXP-SLIPPAGE.

**Next:** R-EXP-RERUN (refresh numbers in `knowledge/r-expectancy-2026-12.md`), then merge #472.
