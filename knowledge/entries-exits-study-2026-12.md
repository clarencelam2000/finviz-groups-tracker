# Entries and exits the charts draw, on Top 30 RS stocks (ENTRY-EXIT-WIDE, 2026-12-23)

Owner's ask: compare the new exit rules with the old ones, then widen the entries. "It's possible that a moving
average can be reclaimed after 3 days of basing under it, and that's fine too"; and "any other things we show on
the chart, because if I tell you to show it on the chart, that means that I look at it, right? … that can be an
entry or an exit." 44 entries plus a buy-any-close control, 22 exits, 529,987 trades. Every table: `knowledge/entries_exits/report.md`.
Main window 2022 to 2026-12-18; 2018–21 is the check ("before").

**"Live app rules" below = the rules when the study ran.** The owner dropped the two-close exit the same day, held trades
included (TWO-CLOSE-RULE), so the app now runs the row "Live, without two closes in a row under the 20-day".

## What we found

1. **Delayed reclaims are worth buying, about as much as the same-day U&R.** First close back above the 9EMA after
   1–10 closes under it: +0.13R a trade (before: +0.55R) against −0.01R (+0.41R) for buying any close of the same
   stocks. The 21EMA reclaim is close to it (+0.14R, before +0.43R). After 11+ closes under the 9EMA it stops
   working: −0.33R, no year of five above zero (before +0.07R).
2. **The U&R rule already fits 85% of them; the app's list doesn't show them.** On most reclaim days the low is still under
   yesterday's average, so the day is a U&R too. But 68% of the 1–10 day reclaims (80% of the 4–10 day ones) are on stocks that
   slipped off the Top 30 while they based. After 4–10 closes under, the 9EMA is also falling 99% of the time, so "9 & 21 rising" drops the rest.
3. **"9EMA rising" matters for one entry and not for another.** With the 21EMA rising and the stop within 1 ATR:

   | U&R of | 9EMA rising | 9EMA falling |
   |---|---|---|
   | the prior low | +0.31R (before +0.18R) | −0.12R (before −0.15R) |
   | the 21EMA | +0.04R (before +0.14R) | +1.07R (before +0.46R) |

   A pullback deep enough to reach the 21EMA usually bends the 9EMA down. On the 21EMA, falling beat rising in 8 of 9
   years and on the Top 10, 20, 30 and 50, in both windows. It is 1,241 trades, ahead with or without the
   biggest winners on both sides (without the 3 best trades +0.31R vs −0.08R; without the 5 best stocks −0.26R vs −0.44R). It depends on how the slope is
   measured: over 3 or 5 sessions it holds, over 10 it flips (+0.05R vs +0.44R).
4. **Waiting for the base high to break did not help.** Buying over the high of the days under the average made
   −0.02R on both the 9EMA and 21EMA (before +0.31R / +0.22R), behind buying the close back above.
5. **The new exit rules beat the old ones**, +0.11R vs +0.05R (before +0.24R vs +0.18R), better in 6 of 9 years and on the Top 20, 30 and 50 (about even on the Top 10).
   Selling only on a close under the 50-day still made more: +0.25R (before +0.38R).
6. **The payoff is long-tailed, as swing trading is:** the median trade is a full stop and the big winners pay for them
   (top-3 and top-5 rows are in the report, for comparing rules). 2021, 2022 and 2026 lost
   money on nearly every entry; 2020 and 2023–25 made it.

## Exits (same 10,943 U&R trades, 9 & 21 rising, stop ≤ 1 ATR)

A day that undercuts several levels counts once.

| Exit | 2022–26 | 2018–21 |
|---|---|---|
| Close under the 50-day | +0.25 | +0.38 |
| Old app rules (before 2026-12-23) | +0.05 | +0.18 |
| **Live app rules** | **+0.11** | **+0.24** |
| Live, without "two closes in a row under the 20-day" | +0.23 | +0.30 |
| Live, without moving the stop to entry at +3R | +0.13 | +0.26 |
| Live, plus selling 15% at +3R | +0.09 | +0.19 |
| Live, without the 7+ ATR trims | +0.11 | +0.24 |
| 20-day close until +5R, then the 50-day | +0.20 | +0.35 |
| Sell everything at 7 ATR over the 50-day (the yellow dot) | +0.35 | +0.32 |
| Never sell but on the stop or after 120 sessions | +0.32 | +0.37 |

- **Two closes under the 20-day** is the costliest live rule: dropping it added +0.11R (before +0.06R) here, +0.07R (+1.60R)
  with 5–6 checks and the market up, and +0.13R (+0.06R) on 4–10 day reclaims (7 of 9 years). On the U&R the range is −0.09R to +0.35R and it was better in
  5 of 9 years: leaving it out pays in the years with big runners. On list size, leaving it out was better on all four lists since 2022 (Top 50: +0.20R vs +0.04R) and before. Dropped from the app on 2026-12-23.
- **The +3R trim** costs 0.03–0.05R a trade (0.10–0.18R with 5–6 checks and the market up) and lifts the share of winners from 13% to 27%. That is a comfort trade.
- **7 ATR over the 50-day**: selling it all was +0.09R better than the 50-day close since 2022 (5–95%: +0.01 to +0.17)
  and 0.07R worse before. Not settled. On 4–10 day reclaims it did nothing (−0.01R) or hurt (−0.19R before).
- **Chart signals as exits all made less than the 50-day close, in both windows on the U&R**: RS line under its 21EMA for
  3 days, MACD cross down, bearish RSI divergence, close under an RMVP coil low, gap zone lost, close under the 9EMA, 21EMA or 20-day.

## Entries (50-day exit; R a trade, main / before)

"Edge" is the move per trade in ATR minus buying any close of the same list, main window, 5–95% from resampled months.

| Entry | Trades, all years | Main | Before | Edge in ATR |
|---|---|---|---|---|
| Any close, recent list (control) | 130,164 | −0.01 | +0.41 | |
| 9EMA reclaim, 4–10 closes under | 4,205 | +0.25 | +0.45 | +0.25 (+0.09 to +0.44); before +0.07 |
| 9EMA reclaim, 1–20 | 13,825 | +0.09 | +0.50 | +0.11 (+0.04 to +0.19); before +0.13 |
| 21EMA reclaim, 1–20 | 8,390 | +0.17 | +0.40 | +0.10 (+0.01 to +0.21); before +0.10 |
| U&R 21EMA | 16,212 | +0.21 | +0.35 | +0.09 (+0.02 to +0.16); before +0.07 |
| U&R prior low | 28,188 | +0.09 | +0.32 | +0.05 (+0.02 to +0.08); before +0.00 |
| RSI back over 50 | 7,335 | +0.12 | +0.35 | +0.09 (+0.00 to +0.20); before +0.08 |
| 50-day reclaim, 1–20 | 3,910 | +0.00 | +0.33 | +0.03 (−0.05 to +0.12) |
| Prior-day high break | 63,713 | −0.06 | +0.23 | −0.05 (−0.10 to −0.00) |

No edge over the control: gap zone undercut or test, Fibonacci pullbacks, all averages bunched together, sitting on an
average for 5 days, a touch without an undercut (the faint triangle), RMVP breaks, 20-day highs, MACD cross up, weekly
10-week reclaim, RS line back over its 21EMA. **Worse than the control since 2022:** RS line at a new high before price
(−0.32R, before +0.27R) and holding up while SPY makes a lower low (−0.13R, before +0.54R): the second flipped, and the first trailed the control in both windows.
200-day reclaims look good (+0.19 to +0.29R) on 333 trades; bullish divergences only came 215 times.

**Days under the 9EMA:** 1: +0.04R · 2–3: +0.11R · 4–10: +0.25R · 11–20: −0.33R. Before: +0.59, +0.60, +0.45, +0.07R. So
4–10 is the best stretch only since 2022. What holds in both windows is that 1–10 works and 11+ doesn't.
**Stops:** on reclaims a stop at the day's low beat one at the base low (4–10 days: +0.25R vs +0.16R). Reclaims with a stop
wider than 1 ATR did fine: +0.42R on 655 (before +0.30R on 449) vs +0.18R (+0.50R) within 1 ATR. Across all reclaims, stops under
0.1 ATR lost 2.92R a trade on 172 since 2022 (before +0.10R on 108); at stops ≥ 0.1 ATR the 4–10 day row is +0.28R (before +0.35R).
**List size** (`knowledge/entries_exits/sizes.md`): the 1–10 day 9EMA reclaim made +0.13 to +0.15R on the Top 10, 20, 30 and 50 since 2022
(any close: −0.01 to +0.05R), and +0.40 to +0.78R before (any close: +0.32 to +0.53R). 11–20 days did worse than 1–10 on every list.
**5–6 checks vs 4 or fewer:** the checklist helps the same-day U&R (+0.36R vs +0.24R; before +2.19R vs +0.02R). On 4–10 day reclaims
only 160 trades reach 5: −0.03R vs +0.26R (before +1.01R vs +0.43R). The checklist was built on U&Rs near the highs.
**Buying the next open instead of the close costs about half**, on the same trades: 1–10 day reclaim +0.25R → +0.12R (before +0.64R
→ +0.41R), 4–10 day +0.38R → +0.24R (+0.52R → +0.20R), prior-low U&R +0.52R → +0.27R (+0.36R → +0.14R). About 5% of reclaims and 8% of
U&Rs open at or under their stop next day; bought at the close they lost about 2R each, and next-open buyers miss them.
**11–20 days under the 21EMA** did fine (+0.49R, before +0.15R): "11+ doesn't work" is about the 9EMA only.
**Big winners:** SMCI 2024-01-05, 8 closes under, stop 0.30 ATR: +125R, a 38 ATR move. AXTI 2025-11-26: +93R, 91 ATR.
The typical trade is a full stop: 21% win, median −1.02R.

## 21EMA pullbacks: which plain reading is it? (U&R-21-BENT, 2026-12-23)

"The 9EMA is falling" depended on counting 5 sessions back. The plainer version: **had the stock already closed under its
9EMA before the day it undercut the 21EMA, or did it drop there in one day?** (A close under the 9EMA is exactly what makes
the 9EMA fall, so this is also "the 9EMA fell yesterday".) Same trades as above, R a trade:

| 21EMA U&R | 2022–26 | 2018–21 | App's exits, 2022–26 / 2018–21 |
|---|---|---|---|
| after 1+ closes under the 9EMA | **+0.71** (1,369) | **+0.38** (966) | +0.68 / +0.42 |
| straight down from above the 9EMA | −0.21 (798) | +0.04 (613) | −0.20 / −0.12 |

- Ahead in **9 of 9 years**, on the Top 10, 20, 30 and 50 in both windows, with the market up or not, with 5–6 checks or
  fewer, at stops of 0.1 ATR and wider, and with the best 1, 3 or 5 trades taken off both sides. It also holds inside each half of the
  10-session slope that flipped the first reading.
- **Corrected the same day** (`knowledge/reclaim-study-2026-12.md`): the test below compared cuts of very different sizes on raw R. Judged fairly it
  is 3% with the app's exits (passes) and 11% with the 50-day exit, but it did not repeat on stocks off the Top 30.
- **As first published, it does not clear noise.** 12 cuts of four readings were tried; 9 have 200+ trades on both sides. Shuffling the readings among each year's trades and
  keeping the best of those 9 matches it in 32% of runs with the 50-day exit and 10% with the app's exits (bar: 5%); with all 12, about 54% and 29% (PR #689 review).
  The gap in 2018–21 alone runs −0.19 to +0.89R with the 50-day exit, +0.15 to +1.03R with the app's.
- More closes under is not steadily better: 1 / 2 / 3 / 4–5 / 6+ closes made +0.35 / −0.03 / +1.41 / +2.50 / +0.57R
  (before +0.51 / +0.44 / −0.09 / +0.58 / −0.59R).
- **Depth** (2+ ATR off the 20-day high): +0.59R vs +0.23R, before +0.95R vs −0.26R, 7 of 9 years. **9EMA within 0.25 ATR of the 21EMA**:
  −0.54R vs +0.56R, before −0.08R vs +0.33R, 2 of 9 years better. Same direction in both windows, but two of the 12 cuts tried; noise was not run on each alone.
- The **prior-low** U&R doesn't care: +0.10R vs +0.30R, before +0.16R vs +0.11R.

Tables: `knowledge/entries_exits/uar21_pullback.md`.

## Definitions

In the docstring of `scripts/analyze_entries_exits.py`. "Recent list" = in the Top 30 on any of the last 25 closes, $15M+ a day,
no more than 4 ATR over the 50-day: a stock basing under its averages leaves the Top 30, so the reclaim rows need it. Its
50-day exit waits until the stock has closed above the 50-day, else a stock bought under it is sold the next day.
"Market up", the six checks: as in the ledger and the Top RS checklist.

## Limits

- Today's member lists, so stocks that failed and left are missing; the control rows carry the same bias.
- 44 entries × 22 exits were tried: single best cells are flattered. The findings above are the ones both windows show, or say so.
- Daily bars can't order an entry and a stop on the same day; buy stops that touched their stop that day count as stopped.
- Not tested: 5m/30m entries, trendlines, 9EMA/21EMA reclaims on weekly bars, combining a reclaim with a second signal, sizing.
- Rested legs have their own study (`rested-leg-robustness-2026-12.md`), RSI/MACD strings theirs (`divergence-study-2026-12.md`).

## Where each finding goes

Working agreement rule 15. Nothing here changes a trading screen in this PR.

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Buying the first close back above the 9EMA after 1–10 closes under it | +0.13R vs −0.01R any close (7,074); before +0.55R vs +0.41R | Passed: both windows, noise (in ATR), top 3, four list sizes, 9EMA and 21EMA. Failed: days-under curve isn't steady, R edge band touches zero, −0.09R since 2022 without the 5 best stocks | Lab only: 85% fit the U&R rule. Names that slipped off the list: SPRINT RECLAIM-WATCH | 2026-12-23, chat |
| 11 or more closes under the 9EMA | −0.33R vs +0.13R for 1–10 (755); before +0.07R vs +0.55R | Passed: both windows, four list sizes. Noise not run on its own: SPRINT RECLAIM-WATCH | Lab only | 2026-12-23, chat |
| U&R of the 21EMA while the 9EMA is falling | +1.07R vs +0.04R rising (710); before +0.46R vs +0.14R | Passed: both windows, noise since 2022 and all years, top 3, 8 of 9 years, four list sizes. Failed: slope over 10 sessions flips it, noise in 2018–21 alone, uneven slope curve | Lab only: replaced by the plainer row below | 2026-12-23, chat |
| U&R of the 21EMA after a close under the 9EMA, vs straight down from above it | +0.71R vs −0.21R (1,369 / 798); before +0.38R vs +0.04R | Passed: both windows, 9 of 9 years, four list sizes, top 1/3/5, both exits, stop ≥ 0.1 ATR. Failed: noise (10–32% of shuffled runs match it on the 9 larger cuts, bar 5%), uneven dose curve | Lab only, no card or Picks marker. Noise test corrected in `reclaim-study-2026-12.md`: 3% / 11% | 2026-12-23, chat |
| U&R of the 21EMA 2+ ATR off the 20-day high; with the 9EMA within 0.25 ATR of the 21EMA | +0.59R vs +0.23R (before +0.95R vs −0.26R); −0.54R vs +0.56R (before −0.08R vs +0.33R) | Passed: both windows, 7 of 9 years each. Not run: noise on each alone | Study only | 2026-12-23, chat |
| U&R of the prior low while the 9EMA is falling | −0.12R vs +0.31R rising (741); before −0.15R vs +0.18R | Passed: both windows, noise since 2022 and all years, 8 of 9 years, four list sizes, slope over 10 sessions. Failed: uneven slope curve, thin at 3 sessions (+0.08R vs +0.28R) | Lab; the Picks chip already says "9EMA ↓" on these rows as a fact | 2026-12-23, chat |
| Live exit rules vs the old ones | +0.11R vs +0.05R (6,267); before +0.24R vs +0.18R | Passed: both windows, 6 of 9 years, 3 of 4 list sizes. Noise: band −0.00 to +0.14, touches zero | Already live | 2026-12-23, chat |
| Leaving out "two closes under the 20-day" | +0.23R vs +0.11R; before +0.30R vs +0.24R | Passed: both windows, four list sizes, reclaims and 5–6 check trades. Failed: noise on U&Rs (−0.09 to +0.35), 5 of 9 years | Owner's decision, SPRINT TWO-CLOSE-RULE | 2026-12-23, chat |
| Selling 15% at +3R | +0.09R vs +0.11R; winners 27% vs 13% | Both windows cost a little | Stays a suggestion, as agreed | 2026-12-23, chat |
| Selling everything at 7 ATR over the 50-day | +0.35R vs +0.25R; before +0.32R vs +0.38R | Failed: windows disagree | Lab only | 2026-12-23, chat |
| Chart signals as exits (RS line, MACD, divergence, RMVP, gap) | all under the 50-day close (+0.25R / +0.38R) | Same in both windows | Lab only | 2026-12-23, chat |
| Gap zones, Fibonacci, touches, RMVP breaks, 20-day highs as entries | about the same as any close | Failed: noise | Lab only | 2026-12-23, chat |

## Rerun

```bash
python3 scripts/analyze_entries_exits.py fetch  --cache /tmp/bars10y          # ~6 min, 2,307 files
python3 scripts/analyze_entries_exits.py build  --cache /tmp/bars10y --out /tmp/ee   # ~3 min, 4 cores
python3 scripts/analyze_entries_exits.py report --out /tmp/ee --md knowledge/entries_exits/report.md   # ~1 min
for n in 10 20 30 50; do python3 scripts/analyze_entries_exits.py build --cache /tmp/bars10y --out /tmp/ee/top$n --top $n; done
python3 scripts/analyze_entries_exits.py sizes --out /tmp/ee --md knowledge/entries_exits/sizes.md   # list sizes
python3 scripts/analyze_uar21_pullback.py --cache /tmp/bars10y --out /tmp/ee --md knowledge/entries_exits/uar21_pullback.md   # ~1 min
```
Check figure: U&R prior low, list `now`, 50-day exit, 2022–26 = +0.21R on 5,577 trades (ledger row 156: +0.22R); 21EMA U&R after a close under the 9EMA +0.71R on 1,369. 2018–21 is +0.10R;
row 156's first half also has 2017 and shows +0.23R. That gap was not traced.
The engine exit matches the app's on every shared case it can express (live, old and Top RS switch rules) (`tests/test_analyze_entries_exits.py`). The study ran in the main loop; a Sonnet reviewer
recomputed the tables and found the double counting and unmatched next-open rows fixed here.
