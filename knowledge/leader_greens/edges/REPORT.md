# Three study edges made live: early emergence, fallen leaders, group trend rank (next/edges, 2026-12-24)

Research only. Every definition, threshold and tuning here is OURS unless it says owner. Owner rules used: the U&R stop
0.1 ATR under the entry day's low (main stop), the prior-day low as a stop option, and risk under 0.5% a trade.
**Honest entries only.** We never use the hindsight E1 fill ("close back above the prior low, filled at the prior low").
The entries are: **close** (buy the signal-day close); **pdh** (first prior-day-high break within 20 sessions, filled at
max(open, prior high); the owner stop is a little optimistic here because the day's low can print after the fill, so the
**prior-low stop** column is the clean read); **urc** (first U&R of the prior-day low within 20 sessions, FILLED AT THE
CLOSE); **e21** (first close back above the 21EMA within 20). Exit on a close under the 50SMA. Slippage is 0.02 ATR per
side, and trades are deduplicated per (ticker, entry bar). Survivorship: the panel holds today's 2,308 radar names and
today's Finviz lists, so names that died are missing. The withdrawn "64% more 10R+ trades" claim is not used anywhere.

## Headline (n and baselines first)

| edge | live rule | headline through honest entries | floors (halves / noise / drop top 3) | verdict |
|---|---|---|---|---|
| 1 Early emergence | 6-input points score >= 5 (`emergence_rules.py`) | pdh **+0.99R (n 7,352)** vs +0.29R for the rest of the same sample; same date and RS bucket **+0.59R**; prior-low stop +0.66 vs −0.02; close +0.65 vs −0.05 | pass / pass (p 0.003) / pass (+0.90) | **Ship.** The points score matches the full LightGBM on ranking (AUC 0.837 vs 0.830) and beats it through entries |
| 2 Fallen leader | ex-leader, fell 35%+, RS < 50 since the peak, then the **first close back above the 200SMA** (cleaner) or RS crossing 80 (bigger, lumpier) (`fallen_leader_rules.py`) | 200SMA: pdh with prior-low stop **+0.32R (n 1,071)** vs +0.04R for never-leaders, ahead in 7 of 9 years. RS 80: close **+1.24R (n 587)** vs +0.14R, but 2025 carries it | pass / **fail** (p 0.11; RS 80 p 0.056) / pass, but thin | **Ship as a tail watchlist**, with the hit rate stated plainly |
| 3 Group 200-day slope rank | slope of the basket index's 200SMA over 21 sessions, ranked across groups (`group_slope_rules.py`) | Group level: industries IC +0.053 at 63 sessions (t 4.6), themes **+0.215** (78% of dates); top-minus-bottom decile +1.3 pp (industries) and **+5.4 pp** (themes) excess at 63. Member trades: deciles 8-9 best (RS >= 90 pdh **+1.03R** in decile 9), top decile no better than average | group: pass / pass. Members: top 20% vs rest +0.085R, noise p 0.08 | **Ship as group context.** "Strong, not yet top" is the member sweet spot; the bottom deciles are the cleanest avoid signal |

---

## Edge 1: EARLY-EMERGENCE list (`edge1_emergence.py`, `edge1_variant.py`, `emergence_rules.py`, `emergence_model.json`)

### Live rule (what the app computes nightly)
Universe gate (as option 2): liquid (50-day $ volume >= $20M, close >= $5), RS 40-89, and RS < 90 on each of the last
63 sessions. Score one point for each input that passes. Cuts are ours, fit on 2018-2025 labelled rows, in `emergence_model.json`:

1. RS rating >= 70
2. 63-session stdev of daily log returns >= 2.49%
3. close >= 60.9% above its 252-session closing low
4. RS line (close / SPY) >= 19.7% below its 252-session high (it came from far down; this is the "early" part)
5. RS minus its lowest RS of the last 63 sessions >= 36
6. >= 3 industry peers (today's Finviz members, self excluded) at RS >= 90

**Flag = 5 or 6 points.** 4 points = watch. The frozen logistic on the same six inputs (`logit_prob`) sorts names inside
the list. The self-check rebuilt all six inputs and the points at 300 random study rows from 2 years of bars plus RS
history, with 0 mismatches. The live rule needs nothing the nightly job doesn't already have.

### Does the simple rule keep the model's lift? (walk-forward by year 2020-2026; cuts fit on years before Y−1)
n 196,445 stock-weeks. Base rate of the 2x model-book leader label: 1.71%.

| score | AUC (big) | AUC inside 5-pt RS bins | AUC 2020-21 / 2022-26 | p@10 / p@20 / p@50 a week | lift@20 | top-decile rate |
|---|---|---|---|---|---|---|
| full LightGBM (347 features) | 0.830 | 0.804 | 0.749 / 0.857 | 13.8 / 11.7 / 9.0% | 6.8x | 8.7% |
| frozen logistic, 6 inputs | 0.828 | 0.801 | 0.789 / 0.862 | 14.5 / 12.8 / 9.9% | 7.5x | 9.5% |
| **points score, 6 inputs** | **0.837** | **0.812** | 0.835 / 0.857 | 13.2 / 12.2 / 9.3% | 7.1x | 8.8% |
| raw RS rating | 0.660 | 0.515 | | 7.8 / 6.7 / 5.0% | 3.9x | 4.7% |

Nothing is lost on ranking. For "will it reach RS 90 at a high in 63 sessions" (leader63), raw RS stays the best top-k
ranker (p@20 39% vs 29% points), as option 2 found. The edge is in finding the BIG ones.

**Dose curve (points, walk-forward 2020-26):**

| points | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| became a 2x model-book leader | 0.14% | 0.40% | 1.2% | 2.7% | 6.0% | 11.5% | 15.9% |
| 2x within 252 sessions | 0.8% | 1.9% | 4.4% | 8.8% | 15.8% | 26.2% | 34.8% |
| median max gain in 252 sessions | 19% | 21% | 25% | 33% | 42% | 54% | 76% |
| mean excess vs universe at 126 sessions | +1.3 | +1.7 | +1.5 | +2.4 | +5.7 | +11.5 | +15.7 pts |

**List size and hit rate (2020-26):**
- **Flag (5+ points): median 18 names a night (p10 4, p90 47).**
  - 12.2% became 2x model-book leaders, 7.2x the 1.71% base. 232 distinct names did, out of 971 ever flagged.
  - 30.8% reached RS 90 at a 52-week high within 63 sessions (base 8.8%). 27.7% doubled within a year (base 5.3%).
  - 41.5% of future-2x rows were flagged in the prior 13 weeks, vs 8.3% of other rows.
- **4 or more points: median 54 a night**, the size of the model's top decile (the watch tier proper is exactly 4 points;
  its own rates are the dose curve's 4-point column: 6.0% became 2x leaders, 15.8% doubled within a year). 70.5% of future-2x rows were flagged
  in the prior 13 weeks vs 22.6% of others. The model's top decile gives 71.3% vs 18.9%; the points top decile gives
  71.7% vs 20.2% (option 2's "78% vs 23%" read on its own sample).

### Through honest entries (2020-26; flag = 5+ points vs every other row of the same sample)

| entry | group | n | mean R | median | win | avg win | avg loss | 10R+ | max | PF | drop top 1 / 3 | 2020-21 / 2022-26 | QQQ > 200 / < 200 | prior-low stop | 1 ATR | 7% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pdh | **flag** | 7,352 | **+0.99** | −1.00 | 17.9% | +10.51 | −1.09 | 5.2% | 233 | 2.10 | 0.96 / 0.90 | 1.41 / 0.60 | 1.06 / 0.20 | **+0.66** | +0.61 | +0.56 |
| pdh | rest | 195,101 | +0.29 | −1.00 | 22.6% | +4.86 | −1.05 | 2.9% | 290 | 1.35 | | 0.34 / 0.27 | 0.37 / 0.00 | −0.02 | −0.02 | 0.00 |
| close | flag | 7,437 | +0.65 | −1.00 | 16.0% | +10.09 | −1.15 | 4.1% | 587 | 1.68 | 0.57 / 0.49 | 0.96 / 0.38 | 0.71 / 0.01 | +0.58 | +0.54 | +0.57 |
| close | rest | 200,715 | −0.05 | −1.00 | 20.7% | +4.05 | −1.12 | 2.1% | 419 | 0.94 | | 0.00 / −0.07 | −0.01 / −0.20 | −0.06 | −0.01 | +0.02 |
| urc | flag | 6,232 | +0.58 | −1.00 | 19.6% | +7.34 | −1.06 | 3.8% | 497 | 1.68 | 0.50 / 0.45 | 0.77 / 0.41 | 0.64 / −0.09 | +0.55 | +0.60 | +0.58 |
| e21 | flag | 2,652 | +0.70 | −1.00 | 24.4% | +5.82 | −0.95 | 3.9% | 182 | 1.98 | 0.63 / 0.58 | 1.00 / 0.43 | 0.78 / −0.01 | +0.75 | +0.78 | +0.60 |
| pdh | LightGBM top decile | 19,088 | +0.51 | | 20.7% | +6.54 | | 3.5% | | 1.60 | | 0.73 / 0.43 | | +0.20 | +0.17 | +0.17 |

- Same date and RS bucket (matched) difference: pdh **+0.59R** for the flag vs +0.20R for the LightGBM top decile. Close +0.57, urc +0.57, e21 +0.59.
- Stop width (flag, pdh, owner stop): 0-0.25 ATR +4.84R (n 566), 0.25-0.5 +1.74 (1,803), 0.5-1 +0.39 (3,857), 1+ ATR −0.11 (1,126).
  The tight stops carry the mean (owner rule 7: real). The prior-low, 1 ATR and 7% stops still give +0.56 to +0.66 vs about 0 for the rest.
- 6 points (median 2.5 names a night): pdh +1.27R (n 1,288), close +1.02R.

### Floors and checklist (rule 15)

| check | result | pass? |
|---|---|---|
| both halves same way | pdh 1.41 / 0.60 vs 0.34 / 0.27; close 0.96 / 0.38 vs 0.00 / −0.07 | **pass** |
| own noise test | shuffle the flag inside date x RS bucket, 300 reps: real +0.70R, shuffle mean +0.23, p95 +0.34, p 0.003 (pdh); close +0.70 vs p95 +0.34 | **pass** |
| drop top 1 / top 3 | pdh 0.96 / 0.90; close 0.57 / 0.49 (rest 0.29 / −0.05) | **pass** |
| dose curve | big-leader rate 0.14% → 15.9% over 0-6 points, monotone; R rises with points (4: +0.76, 5+: +0.99, 6: +1.27 pdh) | **pass** |
| neighbour thresholds | each cut moved one 10% quantile step either way (12 runs): flag R +0.64 to +0.88 vs rest about +0.30; big 13-15% vs about 1.3% | **pass** |
| most years | flag minus rest, pdh: 2020 +1.55, 2021 −0.19, 2022 −0.30, 2023 −0.45, 2024 +0.05, 2025 +0.84, 2026 +0.43 (4 of 7; close also 4 of 7). Same pattern as the LightGBM (3 of 7) | **partial**: a speculative-tape edge |
| more than one entry | pdh, close, urc, e21 all +0.57 to +0.59R matched; prior-low, 1 ATR and 7% stops all positive | **pass** |
| pieces point the same way | all 6 inputs lift the big-leader rate in both halves. On R alone: RS >= 70 is wrong-way in 2020-21 (0.34 vs 0.41), and RS rise is wrong-way in 2022-26 (0.20 vs 0.30). A 4-input version without them gives the same R (pdh +1.00, n 5,617) but weaker ranking (AUC 0.787, 2x-leader rate 8.1%), so we kept 6 | **partial** (2 of 6 flip on R alone) |

### Card text facts (numbers with baselines)
- "**Early-emergence list**: {n} names tonight score 5+ of 6." Show the six checks as ticks.
- "In 2020-26 tests, 12% of names on this list became 2x model-book leaders (RS 90 at a new high within 3 months, then
  +100% within a year), vs 1.7% of names like them. 28% doubled within a year (vs 5%)."
- "Bought on the next prior-day-high break with your 0.1-ATR stop and a 50-day exit: +0.99R a trade (n 7,352) vs +0.29R
  for the rest. Win rate 18%: most trades are small stop-outs, the winners average +10.5R."
- "Best in speculative up-tapes (2020, 2025). Behind the rest in 2021-23."
- "Don't wait for RS 90: in option 2, buying the RS-90 day's close averaged about 0R."

### CONCEPT
Before a stock reaches the top of the RS ranks, it already shows a recognisable profile:
- it moves a lot (high daily volatility);
- it is well off its lows;
- its RS line is still far below its old high, because it came from far down;
- its RS has jumped fast;
- its group already has leaders.
The score counts how many of those six boxes it ticks. Five or six ticks put a name on a short nightly list,
typically 18 names.

### WHY IT MIGHT MAKE MONEY
Model-book winners do not start from calm, high-RS names. They start from violent rebounds in groups that are already
working, and the RS rating, a 12-month average, is the last to notice. Volatility is the fuel (a name that moves 3% a
day can double; one that moves 1% rarely does). "Far from the RS-line high but far off the low" picks the turn, not the
extension. Peers at RS 90 say money is already flowing into the theme. The list is a "where to look" filter. Your own
entries (the prior-day-high break, the close-bought U&R) then let the tail pay for the many small stop-outs. That is
why the R lift is a fatter right tail (avg win +10.5R vs +4.9R) on a lower win rate, not a higher hit rate.

### EVALS
- **Ranking:** walk-forward by year against the 347-feature LightGBM. The six transparent inputs match it (AUC 0.837 vs
  0.830; p@20 12.2% vs 11.7%) and double raw RS.
- **Through honest entries:** under every stop the flag earns +0.6 to +1.0R against about 0 to +0.3R for the same
  sample. Both halves and both tapes hold. A same-date shuffle sits far below the real lift (p 0.003), and dropping the
  top 3 trades leaves +0.90R.
- **What failed:** 2021-23 (the flag trailed the rest by 0.2-0.45R a year). Two of the six inputs point the wrong way on
  R alone in one half.
- **Not tested:** a portfolio sim; fundamentals.

---

## Edge 2: FALLEN-LEADER / second wave (`edge2_fallen.py`, `fallen_leader_rules.py`)

### Live rule
An **ex-leader comeback** fires when all of these hold:
1. The 252-session peak P is above today's close.
2. A leader day (liquid, RS >= 90, close at a 252-day closing high) fell in the 126 sessions before the peak, inside
   the last 252.
3. The lowest close since the peak is 35%+ under P.
4. RS has been under 50 at some point since the peak.
5. Today's trigger is the FIRST one since the post-peak low:
   - **ma200**: the close crosses back above the 200SMA (the card's main trigger, the cleaner one);
   - **rs80**: RS crosses up through 80 (shown as "stage 2").
6. The name is liquid today.
The QQQ tape is shown as a tag; it is not required (see below).

The never-leader baseline is the same rule for names with no leader day in the last 252 sessions. The 252-session
window is the RS history the app holds. The self-check ran `signal()` on 2 years of bars, with RS masked to the last 252
sessions, against the 10-year scan at 300 bars: 0 mismatches. It fires about 3.5 ex-leader alerts a week (2018-26).

### Results, live rule, 2018-2026 (owner stop unless noted; never-leader in brackets)

| trigger | tape | entry / stop | n | mean R | median | win | avg win | 10R+ | max | PF | drop top 1 / 3 | 2017-21 / 2022-26 | years ex-leader > 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **ma200** | all | pdh / prior-low stop | 1,071 | **+0.32** (+0.04) | −1.0 | 24.3% | +4.39 | 2.6% | 160 | 1.43 | 0.17 / 0.08 (0.02 / −0.01) | 0.75 / 0.13 (0.26 / −0.08) | 5 of 9; ahead of never-leaders 7 of 9 |
| ma200 | all | close / owner | 1,073 | +0.25 (+0.05) | −1.0 | 24.4% | +4.18 | 3.0% | 78 | 1.33 | 0.18 / 0.05 (0.01 / −0.04) | 0.62 / 0.09 (0.24 / −0.06) | 4 of 9 |
| ma200 | all | close / prior-low stop | 1,073 | +0.30 (+0.01) | −0.72 | 30.9% | +2.92 | 1.5% | 75 | 1.49 | 0.23 / 0.15 | 0.63 / 0.15 | |
| ma200 | all | pdh / owner | 1,071 | +0.58 (+0.26) | −1.0 | 17.6% | +8.40 | 4.1% | 102 | 1.64 | 0.48 / 0.36 (0.21 / 0.15) | 1.32 / 0.25 | 5 of 9 |
| ma200 | QQQ < 200SMA | pdh / owner | 219 | +1.22 (−0.04) | | | | | | | | | |
| **rs80** | all | close / owner | 587 | **+1.24** (+0.14) | −1.0 | 20.4% | +9.85 | 3.1% | 317 | 2.59 | 0.70 / **0.06** (−0.01 / −0.06) | 0.43 / 1.60 (0.78 / −0.14) | 3 of 9 |
| rs80 | all | close / prior-low stop | 578 | +0.92 (+0.10) | −1.0 | 26.5% | +5.92 | 2.8% | 140 | 2.44 | 0.68 / 0.35 | 0.71 / 1.02 | 5 of 9 |
| rs80 | all | pdh / prior-low stop | 584 | +0.97 (+0.07) | −1.0 | 21.7% | +8.15 | 2.7% | 300 | 2.21 | 0.46 / 0.03 | 0.47 / 1.20 | 4 of 9 |
| rs80 | QQQ > 200SMA | close / owner | 409 | +1.44 (+0.31) | | 18.3% | +12.28 | 3.9% | | 2.76 | 0.67 / 0.04 | 0.62 / 1.83 | |
| rs80 | QQQ < 200SMA | close / owner | 178 | +0.77 (−0.31) | | | | | | | | | |
| either | all | close / owner | 1,660 | +0.60 (+0.07) | −1.0 | 23.0% | +5.96 | 3.0% | 317 | 1.78 | 0.41 / 0.19 | 0.55 / 0.62 | 4 of 9 |
| rs80 | all | urc / owner | 578 | +0.21 (+0.15) | | | | | | | | | **fails** |
| rs80 | all | e21 / owner | 299 | −0.11 (+0.11) | | | | | | | | | **fails** |

Option 4's own events (strict ex-leaders, 35%+, full history; `edge2_study_grid.csv`):
- T200: close +0.45 (+0.10), n 1,612; pdh with prior-low stop +0.51 (+0.06); urc +0.26 (−0.14). Halves 0.46 / 0.45.
- Trs80: close +0.56 (−0.04), n 1,114; pdh with owner stop +1.09 (+0.14), noise p 0.044 (passes); pdh with prior-low stop +0.40 (−0.01).

**Overlap with option 4:** the live rule catches 49% of option 4's T200 events and 39% of its Trs80 events (the rest
are slower comebacks, more than a year after the peak). The caught ones are the ones that paid:
- T200: pdh +1.46R caught vs +0.07R missed;
- Trs80: pdh +2.06R caught vs +0.47R missed; close +1.53 vs −0.06.
The fast comebacks carry the edge, so the 252-session window loses little.

### Floors and checklist (ma200 = card trigger; rs80 in brackets)

| check | result | pass? |
|---|---|---|
| both halves same way | pdh with prior-low stop 0.75 / 0.13 vs 0.26 / −0.08 (rs80 close 0.43 / 1.60 vs 0.78 / −0.14: behind in 2017-21) | **pass** (rs80: **fail** in 2017-21 on close; passes with the prior-low stop 0.71 / 1.02 vs 0.66 / −0.14) |
| own noise test | shuffle ex-leader vs never-leader inside calendar month, 500 reps: ma200 pdh prior-low p 0.11, close p 0.16 (rs80 close p 0.056, pdh prior-low p 0.058) | **fail** (rs80: borderline fail) |
| drop top 1 / top 3 | ma200 pdh prior-low +0.17 / +0.08 vs +0.02 / −0.01 (rs80 close +0.70 / +0.06 vs −0.01 / −0.06) | **pass, thin** (the sign holds; the size is mostly the tail) |
| dose | depth 35-45% +0.00R, 45-55% +0.67, 55-70% +0.61, 70%+ +0.01 (ma200, pdh prior-low); rs80 45-55% +3.40 | **partial** (a hump, not monotone) |
| neighbour thresholds | depth 30 / 40 / 50% and RS cross 75 / 85: ex-leader beats never-leader in every run (rs80 pdh prior-low +0.85 / +1.23 / +1.17 vs about +0.04-0.10; ma200 +0.31 / +0.43 / +0.50 vs +0.01-0.28) | **pass** |
| most years | ma200 pdh prior-low ahead of never-leaders 7 of 9 years; ex-leader mean positive 5 of 9 (rs80 close ahead in 2 of 9, positive 3 of 9; 2025 +8.5R a trade) | **pass** (rs80: **fail**) |
| more than one entry | close and pdh with the owner, prior-low and 8% stops: yes. Close-filled U&R and 21EMA reclaim: no (rs80 urc +0.21 vs +0.15; e21 −0.11 vs +0.11) | **partial** |
| pieces | ex-leader alone vs never-leader (same trigger): positive. Trigger alone: both work. Tape: ma200's ex-leader lift is BIGGER in down tapes (pdh +1.22 vs −0.04) and smaller in up tapes (0.41 vs 0.34); rs80 is higher in absolute terms in up tapes | the QQQ filter is **not needed** for ma200; for rs80 it lifts the level, not the gap |

**Cleaner trigger: the 200SMA reclaim.** It is smaller (+0.32R with the clean prior-low stop, vs +0.04R for
never-leaders, n 1,071) but steady (ahead 7 of 9 years, both halves). RS crossing 80 is the bigger one (+1.24R vs
+0.14R at the close, n 587) but it is a 2025 story (+8.5R a trade in 94 trades); leaving out 2025 it is **−0.16R a
trade** (493 trades, `edge2_live_years_rs80.csv`, years weighted by trades; corrected 2026-12-25 from "about flat"). In the
app (ours, 2026-12-25 review): the 200-day reclaim is the alert on chips and Today; RS 80 is named only inside the card.

### Card text facts
- "**Ex-leader comeback**: {ticker} was an RS-90 leader at a 52-week high, fell {depth}% and lost leadership (RS < 50).
  Today it closed back above its 200-day line, the first time since its low."
- "Ex-leaders on this signal, 2018-26: bought on the next prior-day-high break with a prior-day-low stop, +0.32R a trade
  (n 1,071) vs +0.04R for never-leaders on the same signal. Win rate 24%; the edge lives in a few big comebacks
  (LITE, NVDA, FCX-type)."
- Stage 2: "RS just crossed 80: +1.24R a trade at the close vs +0.14R for never-leaders (n 587). Very lumpy: 2020 and
  2025 carried it."
- Context, from option 4 (labels, not R): "ex-leaders come back as leaders more often than never-leaders (RS 80 cross:
  56% vs 46% second waves; 2x within a year 17% vs 10%)."

### CONCEPT
A stock that was a true leader (RS 90 at a 52-week high), then crashed 35%+ and fell out of the RS ranks, gets a
"comeback" flag on the first day it reclaims its 200-day line. It gets a stronger "stage 2" flag when its RS climbs back
through 80.

### WHY IT MIGHT MAKE MONEY
A former leader still has what made it lead: a product story, institutional sponsorship, a shareholder base that
remembers the run, and analysts who still cover it. When the selling is done, the same buyers come back faster than
they would for a name that never led. That is why second-wave odds and 2x odds are higher for ex-leaders on the
same trigger in the same month (option 4). Most comebacks fail, so the payoff is a lottery-like tail: many small 1R
stop-outs and a few 50-300R second waves. Your tight stop and 50-day exit are built for that shape.

### EVALS
- **Live rule vs never-leaders** on the same rule, every honest entry and stop. The direction holds in every neighbour
  setting and in 7 of 9 years for the 200SMA trigger.
- **What failed:**
  - The noise test: ex-leader vs never-leader is not separable from chance inside the same month at the 5% level
    (p 0.06-0.16). The tail is too concentrated in a few trades.
  - Dropping the top 3 trades leaves only +0.06 to +0.08R.
  - The U&R-at-close and 21EMA entries show no edge.
- **Read:** a real but lumpy tail edge. Use it as a watchlist that prompts a look, not as a high-hit-rate signal.

---

## Edge 3: GROUP 200-day slope rank (`edge3_groups.py`, `edge3_themes.py`, `edge3_ic_check.py`, `group_slope_rules.py`)

### Live rule
- **Group index:** the app's basket index. It compounds the median member's daily return over today's Finviz members,
  for groups with >= 5 members.
- **Slope:** slope21 = % change of the index's 200-day SMA over 21 sessions. N = 10, 42 and 63 give the same IC
  (+0.052-0.053 at 63 sessions), so N is not fragile.
- **Rank:** percentile of the slope inside the group's kind (industries with industries, themes with themes).
- **Zones:** top >= 90th percentile, strong 70-90th, weak < 20th.
- **"Takes off":** the group enters the top 10% after 63 sessions outside it, every one of them with a computed rank
  (2026-12-25 review fix, ours: before it a session with no rank, the slope not yet computable, read as "outside", so the
  first ranked sessions after the panel's warm-up counted as take-offs; 278 rule events 2018-26 became 256, 19 of the 22
  removed in Nov-Dec 2018).
- **Self-check:** the index rebuilt from bars matches option 3's to 0.13% over 500 sessions; slope and rank match exactly.

### Group level (weekly dates 2018-26; excess over the median group, percentage points)

| | IC @63 (t, % dates > 0) | IC @126 | halves @63 | QQQ > 200 / < 200 @63 | years IC > 0 |
|---|---|---|---|---|---|
| industries (122) | +0.053 (4.6, 60%) | +0.083 | 0.057 / 0.051 | 0.061 / 0.027 | 6 of 9 |
| themes (40, today's lists) | **+0.215** (78%) | **+0.262** | | | top-minus-rest > 0 in 8 of 9 |
| both (option 3's mix) | +0.111 | +0.149 | | | |

Option 3's +0.115 was a blend: themes carry it, and industries alone are about half.

**Dose by slope decile, excess @63 (@126):**

| decile | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| industries | −0.43 (−0.41) | −0.24 | +0.14 | +0.37 | +0.28 | +0.26 | +0.44 | +0.72 | **+1.15** (+1.91) | +0.90 (+1.91) |
| themes | **−3.52 (−6.66)** | −2.29 | −1.28 | −0.16 | +0.43 | +0.97 | +1.31 | +1.36 | +1.27 | **+1.88 (+3.28)** |

Both halves rise with the decile. For industries, top minus rest at 63 sessions was negative in 2018, 2024 and 2026.

### Member trades (industries, liquid members, honest entries, by the member's group slope decile)
- **RS >= 80, pdh, owner stop**, deciles 1→10:
  +0.20, +0.33, +0.36, +0.30, +0.34, +0.44, +0.35, +0.45, **+0.63**, +0.33 (n 2,393 … 23,684).
  With the prior-low stop: −0.06 … +0.14, **+0.23**, −0.04.
  Top decile vs rest +0.33 vs +0.43 (ahead 4 of 9 years). Top 20% vs rest +0.46 vs +0.37 (5 of 9; shuffle across
  groups p 0.08).
- **RS >= 90, pdh:** decile 9 **+1.03R** (n 7,166; prior-low stop +0.49) vs decile 10 +0.34 vs deciles 1-5 +0.11 to +0.43.
  Close-filled U&R: decile 9 +0.50 vs decile 10 −0.07.
- **Close entry, all liquid members:** flat across deciles (−0.09 to +0.06).
- **Read:** the group slope shows up in member trades as a "strong but not yet the top" zone (deciles 8-9). The top
  decile is late, the same pattern options 3 and the tops study found. Bottom deciles are worst.

### "Top 3 leaders when a group takes off" (229 events, 25 a year; `edge3_takeoff.csv`)

Rerun 2026-12-25 with the take-off rule's fix (every one of the 63 sessions before ranked). Before the fix: 248 events,
top 3 pdh −0.14R vs +0.26R, RS 90 at +63 33.2% vs 9.3%. **Why 256 rule events but 229 here:** the table counts a
take-off only when the industry has at least 4 liquid members with an RS read that session (a top 3 plus others to compare
with); 27 take-offs were in small industries without them (Silver, Copper, Uranium, Utilities - Renewable / Regulated
Water and the like). The app's port applies the same gate (`GS_TOP3_MIN`), so it lists only take-offs of the tested kind.

| | n | fwd 126 mean / median | max gain 126 median | 2x in 252 | RS >= 90 at +63 | pdh R (owner) | close R | close R, prior-low stop |
|---|---|---|---|---|---|---|---|---|
| takeoff group, top 3 by RS | 687 | **+11.6% / +6.0%** | 20.8% | **12.8%** | **32.3%** | −0.12 | −0.01 | +0.81 |
| takeoff group, other members | 1,947 | +8.6% / +4.9% | 17.3% | 7.6% | 9.4% | +0.29 | −0.32 | −0.27 |
| other groups' top 3 (not top decile) | 116,475 | +7.8% / +4.1% | 18.2% | 8.8% | 15.7% | +0.35 | +0.04 | +0.02 |
| top-decile groups' top 3 (already top) | 12,768 | +10.0% / +5.0% | 22.0% | 13.1% | 33.3% | +0.31 | +0.02 | −0.07 |

Examples (fwd 126 sessions): AXTI 2025-12 +577%, LITE 2025-09 +343%, MSTR 2023-09 +304%, APP 2024-05 +284%, PL 2025-06
+226%, IREN 2025-07 +205%.

**Read:** the top 3 RS names of a group that just took off drift more, stay leaders (32% vs 9-16% at RS 90 three months
on) and double more often. But **bought within 20 sessions with tight stops, they do NOT pay better** (pdh −0.12R vs
+0.35R for other groups' top 3). On the takeoff day they are extended, and the first pullback stops them out. Use them
as a watchlist for the next proper setup, not as an entry.

### Floors and checklist

| check | group level | member trades (top 20% vs rest, pdh) |
|---|---|---|
| halves | **pass** (industries 0.057 / 0.051; themes rise in both) | pass (decile 9 best in both halves) |
| noise | **pass** (t 4.6 industries; themes 78% of dates positive) | **fail** (p 0.08) |
| drop top 1 / 3 | n/a (group means) | pass (decile 9: 0.607 / 0.572) |
| dose | **pass** (monotone to decile 9; themes to 10) | partial (rises to decile 9, falls at 10) |
| neighbours (N 10 / 21 / 42 / 63) | **pass** (IC +0.052-0.053) | not run |
| years | industries 6 of 9; themes 8 of 9 | 5 of 9 |
| more than one entry | n/a | pdh and urc yes; close no; e21 weak |
| pieces | n/a (a single input) | |

### Card text facts
- "**Group trend: {group} ranks {pct}th of {n} industries by the slope of its 200-day line** (+{x}% in a month)."
- "Industries in the top 20% beat the median industry by about +1 pt over the next 3 months; the bottom 10% lag by
  −0.4 (themes: +1.9 vs −3.5 pts)."
- "RS 90+ members of groups in the 80-90th percentile made +1.03R a trade on prior-day-high breaks, vs +0.34R in the top
  10% (late) and about +0.1 to +0.4R in the bottom half."
- Takeoff alert: "{group} just entered the top 10%. Its top 3 by RS: 32% are still RS 90 three months later (vs 16%
  for other groups' top 3), 13% double within a year (vs 9%). Don't chase: entries in the first 20 sessions averaged
  −0.1R. Wait for a base."

### CONCEPT
Rank every group by how fast its long-term (200-day) trend is rising. This is the slow, structural trend of the
whole group, not this month's hot move.

### WHY IT MIGHT MAKE MONEY
Group moves are slow capital-allocation cycles: funds re-weight sectors over quarters, not days. A rising 200-day line
means the group's median member has been accumulating for months, and that persists (IC positive in both halves, at
63 and 126 sessions). The best members of a group in the 70-90th percentile ride that tailwind before the crowd. Once
a group is in the top 10%, the move is visible to everyone and its leaders are extended. That is the same "late is
worse" pattern as the tops study.

### EVALS
- **Group level:** per-date rank IC, dose by decile, halves, years and the N grid all pass.
- **Themes vs industries:** themes are 4x stronger (IC 0.215 vs 0.053), but theme lists are today's, curated with
  hindsight, so read the theme numbers as an upper bound.
- **Member trades:** the gain is real only in deciles 8-9. The top decile is no better than average, and the noise test
  on the top-20%-vs-rest gap fails (p 0.08).
- **Takeoff top 3:** win on path and leadership; lose on 20-session managed R.

---

## Coverage table (families, all three edges)

| family | edge 1 | edge 2 | edge 3 |
|---|---|---|---|
| 1 path | max gain 252 by points; 2x odds | (option 4: second-wave odds) | fwd 63/126, max gain 126, takeoff top 3 |
| 2 R through honest entries | 4 entries x 4 stops, halves, tape, stop width | 4 entries x 4 stops, halves, tape, years | 4 entries x 4 stops by decile; takeoff top 3 |
| 3 distribution | win, avg win/loss, 10R+, max, PF, drop 1/3 | same | same |
| 4 opportunity | excess vs universe 126 by points | never-leader baseline | excess vs median group; other groups' top 3 |
| 5 leadership | leader63, big leader | (option 4) | RS >= 90 at +63 for takeoff top 3 |
| 6 trader side | list size a night, 13-week early share | alerts a week (3.5) | events a year (28) |
| 7 ranking | WF AUC, AUC in RS bins, p@k, lift, vs LightGBM / logistic / raw RS | n/a | IC by N, halves, tape, years |
| 8 rule | no "no edge" written; failures listed | same | same |

## Gaps
- No portfolio sim of any of the three lists (the sizing sub-study owns that).
- Edge 1's live gate assumes the app keeps 63 sessions of RS history; it needs that (the self-check used it).
- Edge 2's 252-session window misses slow comebacks (51% of option 4's T200 events). Those paid about 0R.
- Edge 3 member trades were run for industries only. Themes look stronger at group level, but a name sits in several
  themes and theme lists carry hindsight. Not run through entries.
- Survivorship everywhere. Earnings and fundamentals are not used.

## Surprises (high confidence)
1. **Six plain inputs beat the 347-feature model through entries.** The points flag (5+ of 6) makes +0.59R matched
   against the same date and RS bucket, vs +0.20R for the LightGBM top decile, at equal ranking AUC. The model spreads
   its picks over about 57 names a night; the points flag concentrates on about 18.
2. **Option 3's group IC of +0.115 is mostly themes.** Industries alone give +0.053, themes +0.215. Separate them in
   the app.
3. **The best names of a group on its takeoff day are the right names at the wrong time.** They stay leaders 3x more
   often, yet entries in the next 20 sessions lose (−0.12R vs +0.35R for other groups' leaders).

## Review fixes (2026-12-25, ours; details in knowledge/leader-edges-2026-12.md § Review fixes)
- Edge 1's halves are 2020-21 / 2022-26 (the walk-forward starts in 2020); labels fixed here, in the study doc and the app.
- "Watch tier (4+)" figures (median 54 a night, 7.91% / 19.4%) count 4 or more points; exactly-4 rates are the dose column.
- Edge 2, RS 80: without 2025 it is −0.16R a trade (493 trades), not "about flat". The app names RS 80 only inside the card.
- Edge 3 take-off: every one of the 63 sessions before must have a computed rank; edge3 rerun: 229 events (was 248).
- Parity on the radar's own inputs (raw closes, RS from 2 years of bars, 250 sessions): 0 of 998 emergence names differ;
  1 of 110 ex-leader triggers and 14 of 1,138 armed names differ, all from a leader day in the first 2 sessions of the
  252-session window, where the radar has no RS yet (`parity_edges.py` part 4).

## Files (all in /mnt/project-files/leader-greens/next/edges/)
- Live rules (each with a self-check):
  - `emergence_rules.py` + `emergence_model.json`: 0 mismatches on 300 study rows
  - `fallen_leader_rules.py`: 0 mismatches on 300 bars
  - `group_slope_rules.py`: index drift 0.13%, slope and rank exact
- Studies:
  - `common.py`: loader and honest-entry simulator; `fastsim.py` is a copy of opt2's (numba)
  - `edge1_emergence.py`, `edge1_variant.py`
  - `edge2_fallen.py`
  - `edge3_groups.py`, `edge3_themes.py`, `edge3_ic_check.py`
- Tables:
  - edge 1: `edge1_ranking.csv`, `edge1_points_dose.csv`, `edge1_entries.csv`, `edge1_years_*.csv`,
    `edge1_pieces.csv`, `edge1_neighbours.csv`, `edge1_results.json`, `edge1_variant4.json`, `edge1_scores.parquet`
  - edge 2: `edge2_study_grid.csv`, `edge2_study_years_*.csv`, `edge2_study_dose_leaderdays.csv`, `edge2_live_grid.csv`,
    `edge2_live_years_*.csv`, `edge2_live_dose_depth.csv`, `edge2_live_neighbours.csv`, `edge2_live_events.parquet`,
    `edge2_results.json`
  - edge 3: `edge3_group_ic.csv`, `edge3_group_dose.csv`, `edge3_group_years.csv`, `edge3_member_dose.csv`,
    `edge3_takeoff.csv`, `edge3_takeoff_years.csv`, `edge3_takeoff_examples.csv`, `edge3_takeoff_members.parquet`,
    `edge3_themes.json`, `edge3_ic_check.json`, `edge3_results.json`

Rerun (numba needed; the scratch cache goes to /tmp):
```
cd /mnt/project-files/leader-greens/next/edges
python3 -I edge1_emergence.py   # ~3 min, writes emergence_model.json
python3 -I edge1_variant.py
python3 -I emergence_rules.py   # self-check
python3 -I fallen_leader_rules.py   # self-check
python3 -I edge2_fallen.py      # ~1 min
python3 -I edge3_groups.py      # ~2 min
python3 -I edge3_themes.py; python3 -I edge3_ic_check.py; python3 -I group_slope_rules.py
```
Who ran it: a Claude Opus 5.5 subagent, 2026-12-24.
