## 2026-12-07 — R study re-run after PR #474 review fixes (#404)

**Status:** safe to close once PR #472 merges. Research only; the app is unchanged.

**Landed:** PR #474 was merged into #472. It brought four changes:
- The split fix: pick-day High/Low now come from Yahoo.
- The noise line now pools 20 shuffles.
- The archive workflow keeps the 30m commit if the 5m step fails.
- Owner rules on re-triggers and tails.

**Re-run results** (written up in `knowledge/r-expectancy-2026-12.md`):
- The split fix leaves per-trade R unchanged.
- With the 20-shuffle noise line, only 1 of 652k two-feature rules survives, and only barely. So no reliable filter exists yet.
- The U&R setups as a whole still hold: 21EMA +1.02R and 50SMA +0.84R with Ariel management at 0.02-ATR slippage.
- Cache-only runs reproduce byte for byte, which closes R-EXP-REPRO.

**New issue:** PICKS-TICKER-TRUNC. Picks for 07-16 and 07-17 stored tickers truncated to their first letter (48 rows).

**Next:**
- R-EXP-SLIPPAGE: the owner's real fills. This is what decides whether the U&R edge is real.
- PICKS-TICKER-TRUNC.
- R-EXP-PICKS-GAP.
- First weekly 5m archive run after merge.
- R-EXP-DAY1-FACT if the owner wants it.

### 2026-12-08 addendum: owner follow-ups

- **Knowledge doc § Owner follow-ups** now covers four things: the day-1 definition and examples, the four management styles compared, the owner's market-conditions caveat (with monthly and tape splits), and the decisions below.
- **Slippage measurement dropped** (owner decision).
- **July truncated tickers are recoverable:** 139 of 148 map to a full ticker via the Company name.
- **New rule in CLAUDE.md and the exec-brief skill:** a "your call" item must carry options, examples, cost and a recommendation.
- **New SPRINT row R-EXP-MGMT-ABLATE.** I checked the guess that "the breakeven rule hurts U&R" and it is wrong.
