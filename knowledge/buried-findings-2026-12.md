# Buried findings: tested results the owner hadn't been told about (BURIED-FINDINGS, 2026-12-23)

Owner, 2026-12-23: "Claude is finding things but not telling me." This is the sweep of every study in
`knowledge/` and the Lab tab for tested results that would change where or when he trades but aren't stated with
their result on a trading screen. Most were published without the app bar's floors (working agreement rule 15), so
the ones the Lab's trade file can answer were run through them: `knowledge/buried-findings-checks.md`.

All R figures below: undercut-and-rally (U&R) on the Top 30 RS list, exit on a close under the 50 SMA, 2017–26, any
market, 9,141 trades, list +0.45R (0.02 ATR slippage a side, stops ≤ 1 ATR, 9 and 21 EMA rising), unless said.
Entry in that file (`scripts/lab_trades.py`): bought at the **close** of the day the low undercut any of five lines (prior
low, 9/10/21 EMA, 50 SMA) and price closed back above, so +0.45R is not the +0.22R prior-low U&R of the breadth study.
The gap state and the stop-width check come from that day's own bar: known at the buy, not the evening before.

## Headline

1. **"Near a gap, but didn't test it" is the most consistent bad sign on the list.** The low came within 0.25 ATR of
   an unfilled up-gap zone without touching it: −0.01R (1,413 trades) vs +0.54R for the rest. Worse than the rest in
   all 9 years, both halves, outside the noise band. The Picks ▭ chip shows the state with no result.
2. **5 or 6 of the 6 Top RS checks is where the money was.** +1.44R (3,108) vs −0.06R for 4 or fewer. Better in 7 of 9
   years, both halves, outside the noise band, and +0.82R of edge is left without the best 3 trades. Picks shows
   "n/6" with no result (and "n/5" when the stop is unknown, which this cut does not map to). The cutoffs were chosen on these same years, so expect less than this live.
3. **A follow-through window with no uptrend was the list's worst market.** −0.27R (972) vs +0.54R. Both halves, but
   the noise check is a tie (−0.72 against a line at −0.72) and it was worse than the rest in 5 of 8 years,
   with most of the loss in 2018, 2022 and 2025. Today, Picks and Morning show it with an
   amber border and no number.
4. **Weaker than it looks: a tested gap zone.** +0.86R vs +0.39R and just outside the noise band, but take away the
   best 3 trades and the edge is +0.06R. On the Top 20 list the result reverses (setup ledger row 92).

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Low near a gap zone without testing it | −0.01R vs +0.54R (1,413); read the evening before a U&R −0.13R vs +0.45R (1,419) | Passed: halves, noise, 0/9 years better (evening before: 2/9); same-day version only: the rest is still +0.46R without its best 3, distances 0.15–0.5 ATR, Top 20 and 50, 21EMA exit. Failed: prior-day-high breaks (−0.07R vs +0.07R, inside noise), Top 10, stops ≥ 0.25 ATR, ranks 31–50, undercuts of the 21EMA / 50SMA (§ Near a gap, second pass) | Results card behind the ▭ chip on Picks, Top RS rows only (GAP-NEAR-CARD, mock `planning/mocks/gap-near-card-2026-12-23.html`) | 2026-12-23, chat |
| 5+ of 6 Top RS checks | +1.44R vs −0.06R (3,108) | Passed: halves, noise, top trades, 7/9 years. Weak: cutoffs read off the same years | Result behind the "n/6" chip on Picks (CHECKS-RESULT) | 2026-12-23, chat |
| Follow-through only, no uptrend | −0.27R vs +0.54R (972) | Passed: halves; rest still +0.46R without its best 3. Borderline: noise. 3/8 years better, lumpy (2024 +6.47R on 30) | Billboard candidate, needs its own dose curve (BILLBOARD-FTD-ONLY); the amber line has no result until then | 2026-12-23, chat |
| Also top 20 by close ÷ 40-day average | +1.18R vs +0.27R (1,804) | Passed: halves, noise, top 3 trades, 6/9 years. Known: rests on a few stocks, and it is mostly the rested leg's big 40-day move | Lab; the rested leg card already carries the stronger form | not yet |
| RS 98+ inside the Top 30 | +0.89R vs +0.13R (3,904) | Passed: noise, top trades. Weak: 2022–26 edge only +0.08R, 4/9 years | Lab; it is one of the 6 checks | not yet |
| $125M+ a day | +1.04R vs +0.07R (3,625) | Passed: noise, halves, top trades. 5/9 years; the $175M cut the app uses has no edge left in 2022–26 (−0.01R) | Lab; the cut is part of CHECKS-RESULT | not yet |
| Low tested a gap zone | +0.86R vs +0.39R (1,289) | Passed: noise (barely), halves, 7/9 years. Failed: top 3 trades; reverses on Top 20 | Lab only | 2026-12-23, chat |
| U&R beat prior-day-high breaks on this list | +0.23R vs +0.09R (ledger rows 156, 159; no EMA filter) | Halves +0.23 / +0.22 vs +0.21 / −0.02. Noise not run (two entry types, not a subset) | Lab | not yet |
| Entries in the 10 groups furthest above their 21EMA, SPY up | +0.17R vs +0.03R (55,913; ledger rows 80, 85) | Halves +0.02 / +0.28, 7/10 years. Noise and top trades not run (GROUP-EV-FLOORS) | Lab until run | not yet |
| New burst wave in a group | +2.06pp over 10 sessions (43 dates), but +0.02R to −0.21R as trades | Failed: contradicts itself in R | Facts only; ⚡ and "New burst waves" go on FACT-AUDIT | not yet |
| RS line high before price | +0.58R in one market definition, −0.16R in another (ledger rows 28–31) | Failed: halves | Stays a fact; its chip goes on FACT-AUDIT | not yet |

The breadth thrust and QQQ pullback rows are in `knowledge/market-breadth-study-2026-12.md`.

**Status lines on Today that carry a tested result without showing it** (added to FACT-AUDIT, #647): the amber
market state line, "80%+ for N sessions", the washout line, "last thrust", "New burst waves". Nothing is removed
without the owner.

Old exit-rule comparisons (engine vs 50 SMA close) are left out: the engine's rules changed on 2026-12-23 (#670) and
those studies tested the old ones.

## Near a gap, second pass (GAP-NEAR-CARD, 2026-12-23)

`scripts/analyze_gap_near.py` → `knowledge/gap-near-checks.md`. Same trades, extended to 2026-12-22: 9,816, list +0.37R, near
−0.08R (1,514) vs +0.45R. On the committed file's span it gives 1,414 at −0.01R vs +0.53R (published 1,413, −0.01R, +0.54R).

- **The evening-before read holds.** Chip "low at gap" last night, U&R the next session: −0.13R (1,419) vs +0.45R, outside
  the noise band, halves −0.35 / −0.61 (edge), better in 2 of 9 years. It isn't the same trades again: where the entry
  day's own low was not near a gap it is +0.03R (975) vs +0.50R. The earlier note that the state is only known on the entry day
  is true of the same-day version only.
- **Distance is flat, not a cliff at 0.25:** every cut from 0.15 to 0.5 ATR is −0.11R to +0.02R and outside the band; 0.1 is
  inside it. By band the low 0.5–2 ATR above a gap did well (+0.54R, +0.81R), over 2 ATR +0.12R, so it is no dose curve.
- **It is missing big winners, not more losers:** wins 11% vs 12%, average win +9.99R vs +12.67R, 10R+ 2.8% vs 3.7%, median the same.
- **Where it does not hold:** undercuts of the 21EMA (+0.24R vs +0.12R) and 50SMA (+0.17R vs +0.15R, 93 trades); prior low, 9 and
  10EMA carry it, and only the prior low is outside noise by itself; prior-day-high breaks (−0.07R vs +0.07R), Top 10 (475, just inside), ranks 31–50 (+0.13R vs +0.20R),
  stops ≥ 0.25 ATR (+0.20R vs +0.49R), and markets other than "both". The 21EMA exit agrees (−0.16R vs +0.22R).
- Why it might be: price stopped short of the level, so it can still come down to it. A guess, not tested.

## Rerun

```bash
python3 scripts/check_buried_findings.py > knowledge/buried-findings-checks.md    # ~30 s, no network
python3 scripts/analyze_gap_near.py --bars-cache <CACHE> > knowledge/gap-near-checks.md    # ~2 min; bars from scripts/breadth_bars.py
```
Input: `data/research/lab_trades.json` (committed; built by `scripts/lab_trades.py build`). Check figure: 9,141 trades,
+0.45R; near a gap zone 1,413, −0.01R, noise band −0.35 / +0.32.

**Who ran what.** The sweep of the studies was a Sonnet subagent at default effort, asked for tested results not
shown with their result in the app, with exact sources; it ran no numbers. The main loop checked its quoted
ledger rows, wrote and ran the check script, and made the calls in the table. Gaps: ATRP, RMVP and the 30-minute bars study were
only skimmed. The noise check asks "luck of the draw inside these years?", not "will it hold?".
