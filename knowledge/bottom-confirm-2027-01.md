# Confirming a market low after it's in: the bounce is the confirmation (BOTTOM-CONFIRM, 2027-01-01)

**Short answer.** Once an index has made a pullback low (5%+ under its 252-day closing high), **how far it has come off that low, in ATR, gives the odds that the low holds**. The ladder's order, and roughly its levels, held in every era and in the 2023–26 years that the bottom timer study locked on 2026-12-19 (read at the end). Four US indexes, each low counted once on the first day it reaches the bounce, no close under the low in the next 20 sessions:

| Off the low | Lows held 1985–2022 | Locked 2023–26 | Lows (1985–2022 / locked) |
|---|---|---|---|
| Under 1 ATR | 33% | 28% | 741 / 87 |
| 1–2 ATR | 50% | 56% | 580 / 61 |
| 2–3 ATR | 70% | 67% | 411 / 49 |
| 3–4 ATR | 83% | 83% | 281 / 35 |
| 4+ ATR | 89% | 96% | 172 / 24 |

By day rather than by low (`price_odds.csv`, `price_odds_eras.csv`): 2–3 ATR 75% in 1985–2008 and 72% in 2009–22, 4+ 85% and 92%. None of the other 203 signs added anything once the bounce was known, and no combination beat the price path on years it hadn't seen. That repeats the bottom timer's round 2 (`bottom-timer-2026-12.md`: a price rule matched the credit/VIX model), now as confirmation after the low rather than picking the low day.

**Corrected in review (PR 797), before the owner was told:** the first run grouped cross-validation folds by pullback, but the four US indexes sell off together, so one selloff sat in both folds. Folds are now grouped by calendar-overlapping selloffs (`calgroups.py`) and everything was rerun; the McClellan and high-yield signs dropped out, the conclusion stands. The locked years were read again for the corrected scores.

Owner's words that started it (2027-01-01): market bottoms, "be creative and try like 300 features and just try a lot of stuff and not be shy and just use our resources and hill climb and have the right evals and metrics and just keep going autonomously".

## The concept

A low is only a low in hindsight. The evening after it, what a trader knows is how far price has run from it and what else moved with it. The hope was that breadth, VIX term structure, credit or leadership would say "this one is real" before price did. What the test shows is that price says it first: every other sign that raised the odds did so because it came with a bigger bounce.

**The catch: confirmation costs R** (by day, 1985–2022). The further off the low, the further away a stop under the low sits. In 1985–2022 buying within 1 ATR of the low made +0.67R a trade though only a third of those lows held; at 4+ ATR, +0.10R. Counted by day, 2023–26 reversed (+0.19R early, +0.41R late); counted once per low (round 2) the early entry stays ahead (+0.46R vs +0.29R at 2–3 ATR and +0.37R at 4+).

## What was run (plan fixed before any result: `knowledge/bottom_confirm/plan.md`, one addendum written before results)

- **Rows:** a pullback starts at a close 5%+ under the 252-day closing high and ends at a new closing high. Candidate low = lowest close so far; a row is a day 1–15 sessions after it, closing above it. 1,930 lows, 15,036 rows.
- **Markets:** S&P 500 (main), Nasdaq-100, Russell 2000, Dow, FTSE, DAX, Nikkei, Hang Seng (Yahoo, 1985–2026); US-only signs on the four US indexes; breadth from a frozen panel of 2,153 stocks listed today (2009 on, flatters crash lows).
- **Labels from price only:** held 20 (main), held 40, forward 20 / 60-session return, a trade (buy the close, stop 0.1 ATR14 under the low day's low, out at the stop or after 20 sessions, R on at least 0.5 ATR of risk, 0.02 ATR slippage a side, no cap).
- **Years:** finding 1985–2008 on the S&P; checking 2009–22; signs with under 15 fired lows before 2009 (breadth, VIX3M, HYG) found on 2009–15 pooled US and checked on 2016–22; 2023–26 read once.
- **Each sign alone:** the low is the unit; the first day a sign fires vs lows not yet lit at the same day count and depth tier; range from resampling calendar quarters; false-discovery cut at 10% across all signs; must also lower the log loss of the price-only fit (bounce in ATR, sessions since the low, depth, distance from the 50- and 200-day) in pullback-grouped cross-validation and point the same way in 5 of 8 markets (3 of 4 for US-only signs).
- **Combined:** greedy forward selection with restarts (8 signs, count score), sparse logistic and LightGBM, on the finding years only, scored by log-loss gain over the price-only fit. Nulls: signs shuffled between lows in the same market and decade (20 climbs), random 8-sign sets (200), each low given the signs of the low ten places later (5 climbs).

## Results

- **Passed the sign bar: 11 of 214, and 9 are the bounce** (up 1, 2, 3, 4 ATR; up 3%; above the median bounce and the top quarter in ATR; the Dec 19 price rule; a 2% up day on day 4 or later). Requiring higher volume on that day added nothing.
- **Two non-price signs passed; neither adds beyond the bounce** (locked ranges cross 1; the US indexes share the same breadth and sector values, so 3 of 4 agreeing is weak evidence):

| Sign | Finding years | Checking | Locked 2023–26 |
|---|---|---|---|
| Advancers averaged 65%+ over 5 days (stock panel) | 82% vs 58%, lift 1.42 (68 lows, 2009–15) | 1.59 | 77% vs 58%, 1.34 (0.94–2.04) |
| 5+ of 9 sector SPDRs above their 20-day | 74% vs 55%, 1.34 (1985–2008) | 1.38 | 58% vs 46%, 1.28 (0.87–2.66) |

- **Lowered the odds (mirrored bar), none held in the locked years:** health care beating the S&P since the low (0.56, locked 0.66), copper/gold up over 10 days (0.72, locked 0.79), EM bonds making a higher low (0.54, locked flipped to 1.82), a pullback that began above the 200-day (0.52, no locked lows). Treated as noise.
- **Weak once the bounce is known:** VIX/VIX3M back under 1, a VIX peak over 30 or 40, 90% up-volume days, breadth thrusts, new lows drying up, the McClellan oscillator, credit turning before stocks.
- **Hill climb:** gains of 0.026 (1985–2008) and 0.133 (2009–15) beat the 95th percentile of shuffled signs (0.020, 0.119), random sets (0.002, 0.000) and later-low signs (best 0.007, 0.072) in their own years, then lost to the price-only fit: AUC 0.696 / 0.723 vs 0.753 / 0.779 (2009–22, four indexes / S&P), 0.752 / 0.747 vs 0.769 / 0.792 (locked); modern 0.698 / 0.696 vs 0.717 / 0.772 (2016–22), 0.701 vs 0.783 (locked).
- **Sparse logistic:** fit on 1985–2008 it kept no sign, only the price inputs, and edged the plain price fit by about 0.01 AUC everywhere (a better-regularized price fit). Fit on 2009–15 it kept 16 signs: 0.765 vs 0.717 on the four indexes 2016–22, then lost on the S&P (0.758 vs 0.772) and in the locked years (0.751 vs 0.783). LightGBM lost everywhere. No combined score goes forward; the Top RS list test was conditional on one passing and did not run.
- **Price-only fit:** AUC 0.72–0.78 in the checking years, 0.78 (four indexes) and 0.80 (S&P) in the locked years.

**Not proven:** the locked years hold 7 S&P pullbacks and 31 across the four indexes; breadth is survivor-biased; the study judges whether a low holds, not how far the rally runs; no split by market tape; no win rate or average loss; entries on the owner's list in managed R were not run.

## Round 2 (2027-01-01, plan in the Claude Doc written before results): the trade, more pullbacks, 45 new signs

**The trade at each bounce level** (four US indexes, each low once at its first day in the bucket; buy that close, stop 0.1 ATR under the low, out at the stop or 20 sessions; `trades.json`):

| Off the low | Trades 1985–2022 | Win | Avg win | Avg loss | R a trade | 3R+ | Locked 2023–26 |
|---|---|---|---|---|---|---|---|
| Under 1 ATR | 741 | 30% | +4.4R | −1.0R | +0.64R | 17% | +0.46R (87) |
| 1–2 ATR | 580 | 44% | +1.7R | −1.0R | +0.20R | 5% | +0.49R (61) |
| 2–3 ATR | 411 | 58% | +1.0R | −0.85R | +0.22R | 1% | +0.29R (49) |
| 3–4 ATR | 281 | 61% | +0.7R | −0.7R | +0.17R | 1% | +0.18R (35) |
| 4+ ATR | 172 | 60% | +0.5R | −0.6R | +0.07R | 0% | +0.37R (24) |

Near the low is a 30% hit, high-payoff trade (tight stop); proof buys a ~60% hit rate with small winners. Both eras agree (+0.60R / +0.72R under 1 ATR) and the locked years keep the early entry ahead. A second exit (first close under the 21-day EMA after a close above it, 60 sessions at most) gives the same order (+0.52R / +0.50R, locked +0.41R). A plain "close under the 21-day" exit closed trades the next day (the index starts under it near the low) and was replaced after seeing that. Early entry by VIX at the low (1985–2022): +0.89R under 25, +0.57R 25–35, −0.12R above 35; by depth +0.83R on 5–10% pullbacks vs +0.27R on 20%+. The locked years disagree on the panic split (7 early trades above 35, April 2025: +1.9R): a lean, not a rule.

**More pullbacks, the same ladder** (each low once; before 2023 and locked; `ladder_more.csv`): 3–5% pullbacks on the 8 indexes 31 / 48 / 64 / 81 / 94% (locked 27 / 50 / 65 / 67 / 100%); the 9 sector SPDRs 32 / 49 / 70 / 86 / 91% (29 / 56 / 68 / 78 / 92%); Euro Stoxx, Canada, Australia, Korea, Brazil 30 / 50 / 63 / 79 / 89% (26 / 50 / 67 / 76 / 100%). Rising in every bucket, 2–3 ATR within 7 points of round 1's 70%: passes the plan's bar. About 3,400 more lows.

**45 new signs, and round 1's 200 non-bounce signs again, matched on the bounce bucket as well** (`signs2_table.csv`): none passed on held odds (best q 0.77). On R, 32 added +0.10R in both the finding and checking years, but 11% of random signs through the same matching did too (`signs2_null.csv`), against 13% of real ones: noise. A stricter bar set after seeing that, beating the random 95th percentile (+0.49R) in both periods, left two: VIX making a lower high (flipped to −2.6R in the locked years, dropped) and **financials (XLF) beating the S&P since the low: +0.55R, +0.52R, locked +1.33R (range +0.28 to +2.45R, 60 trades), +1.13R a trade locked** (`signs2_locked.json`). Banks are where credit stress shows first, so it fits. It is the best of 245 with a post-hoc bar and a locked read on 31 pullbacks across four indexes that fall together: a lead. The shape of the bounce (gap share, close location, the dip inside it, down days, speed, volume trend, narrow-range days, retracements), the other markets (world indexes or sectors bounced or bottomed first, credit's own bounce, small caps, semis, equal-weight) and group behaviour (capitulation lows, new lows drying up, leaders near highs, dispersion, early bottoms) added nothing.

## Round 2 review (fresh-context reviewer, 2027-01-01): three corrections

1. **The ladder is mostly distance.** A driftless random walk from each real row (500 paths, the index's own 60-day daily std, `ladder_rw.py`) holds 24 / 46 / 64 / 75 / 84% by bucket against real 33 / 50 / 70 / 83 / 89% (locked 25 / 47 / 66 / 79 / 87% vs 28 / 56 / 67 / 83 / 96%). Real lows hold 4–9 points more than distance alone, in both periods; no sign adds on top. Show the odds beside the random-walk figure.
2. **The early entry's R is stop width, not a better trade in price.** Gain a trade in ATR: under 1 ATR +0.49, 2–3 ATR +0.59, 3–4 ATR +0.66 (locked +0.28 vs +0.76 / +0.73 / +1.70). Median risk 1.6% of price vs 6.8% at 4+ ATR. The top 5% of early trades make 85% of their R (mean without them +0.11R, median −1.03R); best trade RUT 1997-04-28 +32R on a 0.39% stop; pre-2006 RUT flatters R (without RUT +0.53R); 3.7 early trades per pullback; quarter-cluster range +0.32 to +1.01R. Locked, under 1 ATR (+0.46R) trails 1–2 ATR (+0.49R). "Confirmation costs R" is replaced by: R follows where the stop sits. VIX > 35 early −0.12R is driven by 2008–10 and 2020 (+0.10R without); the 7 locked trades are August 2024 and April 2025.
3. **The XLF lead is weaker.** The random-sign null fired iid per row; a fair null shifts the real XLF/SPY series by a year or more (300 runs, `eval2_shiftnull.py`): 95th percentiles +0.77R / +0.67R, and 2.3% of runs beat both real values (about 5 of 225 by chance). The locked +1.33R beats 98.7% of shifted runs but rests on 60 trades (7 on the S&P) and April 2024 gives 33R of 80R (+0.60R without the two best months). About a 30% chance it is real: a tracked lead, not a sign.

Fixed in the text above only where a number was wrong: the 3R+ share is 17.8%, and 32 of 225 signs that could pass is 14%.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| The bounce off a pullback low, in ATR, gives the odds the low holds (mostly distance: +4 to +9 points over a random walk) | lows 2–3 ATR off 70%, 4+ 89% vs under 1 ATR 33% (1985–2022); locked 67% / 96% vs 28% | Passed: both eras, locked years, AUC 0.75–0.80 out of sample. Not run: managed R on the Top RS list | Task BOTTOM-ODDS (the line on Today's market card) | 2027-01-01, chat |
| Advancers 65%+ over 5 days and 5+ sectors above their 20-day raise the odds | lifts 1.42 and 1.34, locked 1.34 and 1.28 | Passed the sign bar; failed to add beyond the bounce in checking years; locked ranges cross 1 | Task BOTTOM-ODDS, shown as agreeing with the bounce | 2027-01-01, chat |
| Hill-climbed and sparse combinations of 214 signs | AUC 0.70–0.77 vs the price path's 0.72–0.79 | Beat all three nulls in-sample; failed out of sample | Nowhere | 2027-01-01, chat |
| R follows where the stop sits (near the low +0.64R vs 4+ ATR +0.07R, each low once; not better in price) | 1985–2022; locked +0.46R vs +0.37R | Passed on the per-low trade (round 2); the per-day read in round 1 reversed in the locked years | Task BOTTOM-ODDS (the trade line) | 2027-01-01, chat |
| Buying near the low is a 30% hit, +0.64R trade; at 2–3 ATR a 58% hit, +0.22R; in price no better | gain in ATR +0.49 vs +0.59; locked R +0.46 vs +0.49 (1–2 ATR) | Review: stop-width effect, top 5% of trades make 85% of R; range +0.32 to +1.01R | Task BOTTOM-ODDS (the trade line beside the odds) | 2027-01-01, chat |
| The ladder on 3–5% pullbacks, sector SPDRs and five more world indexes | 2–3 ATR 63–70% in every set | Passed the plan's bar in all three | Task BOTTOM-ODDS (same table) | 2027-01-01, chat |
| Financials beating the S&P since the low add R | +0.55R, +0.52R, locked +1.33R vs matched lows | Fair null: in-sample not special (2.3%); locked beats 98.7% of shifted runs but rests on April 2024; ~30% real | Task BOTTOM-ODDS (Lab lead, tracked) | 2027-01-01, chat |
| 45 new signs (bounce shape, cross-market, group behaviour) matched on the bounce | no held-odds pass; R passes at the random rate | Failed | Nowhere | 2027-01-01, chat |

## Surface check

| Question | Answer |
|---|---|
| Evident on Today? | Not yet. Task BOTTOM-ODDS puts one line on Today's market card during a pullback |
| Pitched, with names and prices? | The index, its low, ATRs off it and the odds beside it, e.g. "S&P 2.4 ATR off its low, 6 sessions ago: lows this far off held 20 sessions 70% of the time" |
| Better or earlier? | Yes: when to move from standing aside to taking setups after a selloff, each evening |
| Where the stock is? | Index-level fact; no stock rows |
| Lives on? | This study, its tables in `knowledge/bottom_confirm/`, and the rerun block |
| Delight? | The two agreeing signs lit or not beside the bounce |

## Rerun

```bash
W=/tmp/bc; mkdir -p $W/data $W/raw $W/results && cd $W
git -C <repo> fetch origin research-data:refs/remotes/origin/research-data
git -C <repo> archive origin/research-data bottom_timer/data | tar x --strip-components=2 -C data     # yahoo_adj.pkl etc.
cp <repo>/knowledge/bottom_confirm/breadth_panel_2009_2026.parquet data/breadth.parquet              # or rebuild: breadth.py on a daily panel
# raw/extra_yahoo.pkl: yfinance download (auto_adjust) of the symbols listed at the top of build.py's extra fetch (indexes, QQQ, SMH, SPHB, SPLV, MTUM, IWF, IWD, ...)
cp <repo>/scripts/bottom_confirm/*.py . && python3 build.py && python3 price_odds.py && python3 signs.py && python3 climb.py && python3 check.py && python3 holdout.py && python3 trades.py && python3 panel_daily.py && python3 signs2.py && PYTHONPATH=. python3 eval2.py && PYTHONPATH=. python3 eval2_null.py && PYTHONPATH=. python3 eval2_locked.py   # round 2; build_more.py with THR/DMIN/MARKETS/OUT for the extra pullback sets
```
Check figures: `signs_table.csv` 11 rows with pass true; `climb.json` long gain 0.0255; `holdout.json` price-only AUC 0.778 (four indexes).
