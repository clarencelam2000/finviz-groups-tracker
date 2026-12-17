## 2026-12-17 — Why RS finally showed alpha: a retrospective on method and mindset

> For future sessions. Before 2026-12-16 most of our RS work came back "mixed" or negative. Three
> sessions later the same idea shows clear, steady alpha. This explains what changed, so the next
> study starts from the method that worked.

### The headline

Top 20 stocks by RS rating, bought on an undercut-and-rally of the prior day's low with the
9/21EMA rising and a stop ≤ 1 ATR, sold on a close under the 50SMA, in a market where both the
owner's uptrend/FTD rule and my_up are true: **+0.66R per trade over 2,002 trades in 10 years,
+0.67R in 2017–21 and +0.66R in 2022–26.** The same entry on all gated stocks: +0.06R. The RS rank is
the edge. Entries, trend and market rules sharpen it. Every row is in `knowledge/setup-ledger.md`.

### What the earlier "skeptical" studies did

| Earlier study | What it measured | Why it hid the edge |
|---|---|---|
| `rs_new_high` group bucket (selector v4–v6, `analyze_signals.py --compare`) | **Groups** whose RS line made a new high, scored as % return of the group over 5–10 sessions vs the average group | Groups, not stocks: a cap-weighted group's RS says little about its best stocks. A fixed 10-session buy-and-hold cuts off the tail that RS trades make their money on. |
| Leaders bucket, `momentum_score` cuts | Same pp harness, groups | Same: group-level pp, no stop, no tail. |
| Early R studies (`analyze_r_expectancy.py`, Picks history only) | Managed R on ~3–6 months of real picks | Few months of one or two tapes; the owner's point that efficacy is regime-dependent means a short pooled sample is true in no regime. |
| THEME-RADAR first pass | Scan triggers as fixed-window pp | The owner caught it: traders run these as tight-stop probes that let winners run. |
| Stops clamped to ≥ 0.5 ATR, or tight stops called "fake tails" | | Removed the large-R winners that tight U&R stops produce. |
| Headline = worse chronological half, a shuffled-noise line, t-stats | | Turned "positive in both halves but uneven" into "not proven", and the decision stalled. |

### What this round did differently

1. **Stocks, not groups.** The list is the stock's own RS rating rank across ~2,300 names,
   not the group it sits in. 180 of 185 strong names missing from Picks on 2026-12-15 were in
   unselected groups: group-first selection structurally misses them.
2. **Managed trades in R with the tail kept.** Stop known at entry, no cap on winners, exit on
   a trend line. Win %, average win/loss and 10R+ reported for every cell.
3. **Ten years, many tapes.** 2,300 stocks × 10 years of daily Yahoo bars, so every market type
   has hundreds of trades. Regime cuts were the goal, not a robustness afterthought.
4. **Lists separate from entries.** RS rank says where to look; a U&R says when to buy. The same
   list bought on every trigger is +0.28R; through the right entry and market it is +0.66R.
5. **A single-variable control in every table.** Top 20 by RS vs the gated universe (−0.04R) and a
   random 3% (+0.06R) under the same entry and exit.
6. **The owner's own rules, tested as stated.** The uptrend definition (close > rising 21EMA >
   rising 50SMA), the 8%-drawdown follow-through day, the trim-then-9EMA exit, the 3% stop. Each
   was run exactly, then the grid around it.
7. **Tuning allowed.** The owner said finding the right market conditions is the job. Halves and
   years were read as a check (do both halves hold? which years carry it?), not a veto.
8. **Exit tested separately from entry.** That found the biggest single gap: the live engine's
   20SMA rules cut Top RS from +0.28 to +0.07R by selling the long runners early.

### What stayed true, and still matters (stated once)

- **Survivorship:** the 10-year universe is today's radar member lists. The control rows carry
  the same bias, so read each result against its control, not as an absolute.
- **Slippage:** 0.02 ATR per side. Tight U&R stops make R sensitive to it.
- **Fills:** U&R entries buy at the trigger day's close. Live, that's the 15:30 pre-close read or
  the close itself.
- **Tail concentration:** the best 5 months give ~90% of the R. That's the nature of the edge.
  It means long flat stretches; it isn't a flaw.
- **Bad years the market filter misses:** 2021 (index up, growth leaders down). See
  `MARKET-BREADTH-GATE`.

### Advice for future sessions

- Start from `knowledge/setup-ledger.md` and `knowledge/alpha-study-working-agreement.md`.
  Add every tested setup to the ledger.
- Test stock lists through entries, in R, over 10 years of daily bars, split by market rule, with
  a control. Group pp studies answer "which groups"; they can't answer "which trades".
- Run the owner's stated rule first, exactly. Then vary one parameter at a time around it and say
  which part moves the result (e.g. in the trim-then-9EMA exit the 9EMA close costs 0.4R and the
  trim costs 0.04R).
- Report the shape (win %, avg win, avg loss, 10R+, hold of the big winners), the halves and the
  years, then a recommendation with the exact change. Don't hedge the headline.
- When something is the owner's call (live trade management, what the app shows), give the exact
  knob, file and values for each option with its measured effect.
- Check any claim about a year or a market against the data before writing it (2021 was not a
  bear year for the index).
