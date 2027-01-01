# Confirming a market low after it's in: the bounce is the confirmation (BOTTOM-CONFIRM, 2027-01-01)

**Short answer.** Once an index has made a pullback low (5%+ under its 252-day closing high), **how far it has come off that low, in ATR, gives the odds that the low holds**. It gives the same odds in every era and in the 2023–26 years that the bottom timer study locked on 2026-12-19 and this study read once at the end. On four US indexes, no close under the low in the next 20 sessions:

| Off the low | 1985–2022 | Locked 2023–26 | Held 40 sessions | Next 20 sessions | Trade R, stop 0.1 ATR under the low | Lows |
|---|---|---|---|---|---|---|
| Under 1 ATR | 34% | 24% | 26% | +1.9% | +0.67R | 741 |
| 1–2 ATR | 57% | 51% | 45% | +1.5% | +0.28R | 580 |
| 2–3 ATR | 74% | 59% | 59% | +1.0% | +0.19R | 411 |
| 3–4 ATR | 84% | 80% | 70% | +0.9% | +0.14R | 281 |
| 4+ ATR | 87% | 99% | 79% | +0.7% | +0.10R | 172 |

(1985–2008 and 2009–22 apart: 2–3 ATR 75% / 72%, 4+ 85% / 92%.) None of the other 214 signs added anything once the bounce was known, and no hill-climbed combination beat the price path on years it hadn't seen. That repeats the bottom timer's round 2 (`bottom-timer-2026-12.md`: a price rule matched the credit/VIX model), now as confirmation after the low rather than picking the low day.

Owner's words that started it (2027-01-01): market bottoms, "be creative and try like 300 features and just try a lot of stuff and not be shy and just use our resources and hill climb and have the right evals and metrics and just keep going autonomously".

## The concept

A low is only a low in hindsight. The evening after it, what a trader knows is how far price has run from it and what else moved with it. The hope was that breadth, VIX term structure, credit or leadership would say "this one is real" before price did. What the test shows is that price says it first: every other sign that raised the odds did so because it came with a bigger bounce.

**The catch: confirmation costs R.** The further off the low, the further away a stop under the low sits. In 1985–2022 buying within 1 ATR of the low made +0.67R a trade though only a third of those lows held; at 4+ ATR, +0.10R. In 2023–26 it reversed (+0.19R early, +0.41R late). So the odds are stable; a rule about entering early or late is not.

## What was run (plan fixed before any result: `knowledge/bottom_confirm/plan.md`, one addendum written before results)

- **Rows:** a pullback starts at a close 5%+ under the 252-day closing high and ends at a new closing high. Candidate low = lowest close so far; a row is a day 1–15 sessions after it, closing above it. 1,930 lows, 15,036 rows.
- **Markets:** S&P 500 (main), Nasdaq-100, Russell 2000, Dow, FTSE, DAX, Nikkei, Hang Seng (Yahoo, 1985–2026); US-only signs on the four US indexes; breadth from a frozen panel of 2,153 stocks listed today (2009 on, flatters crash lows).
- **Labels from price only:** held 20 (main), held 40, forward 20 / 60-session return, a trade (buy the close, stop 0.1 ATR14 under the low day's low, out at the stop or after 20 sessions, R on at least 0.5 ATR of risk, 0.02 ATR slippage a side, no cap).
- **Years:** finding 1985–2008 on the S&P; checking 2009–22; signs with under 15 fired lows before 2009 (breadth, VIX3M, HYG) found on 2009–15 pooled US and checked on 2016–22; 2023–26 read once.
- **Each sign alone:** the low is the unit; the first day a sign fires vs lows not yet lit at the same day count and depth tier; range from resampling calendar quarters; false-discovery cut at 10% across all signs; must also lower the log loss of the price-only fit (bounce in ATR, sessions since the low, depth, distance from the 50- and 200-day) in pullback-grouped cross-validation and point the same way in 5 of 8 markets (3 of 4 for US-only signs).
- **Combined:** greedy forward selection with restarts (8 signs, count score), sparse logistic and LightGBM, on the finding years only, scored by log-loss gain over the price-only fit. Nulls: signs shuffled between lows in the same market and decade (20 climbs), random 8-sign sets (200), each low given the signs of the low ten places later (5 climbs).

## Results

- **Passed the sign bar: 11 of 214, and 8 are the bounce** (up 2, 3, 4 ATR; up 3%; above the median bounce; the Dec 19 price rule; a 2% up day on day 4 or later). Requiring higher volume on that day added nothing.
- **Three non-price signs passed; none adds beyond the bounce** (log loss flat or worse in the checking years; locked-year ranges cross 1):

| Sign | Finding years | Checking | Locked 2023–26 |
|---|---|---|---|
| McClellan oscillator back above 0 | 67% vs 37%, lift 1.79 (85 lows) | 1.58 | 47% vs 39%, 1.20 (0.76–1.99) |
| HYG/IEF above its 10-day average | 60% vs 42%, 1.44 | 1.16 | 43% vs 34%, 1.28 (0.75–3.36) |
| 5+ of 9 sector SPDRs above their 20-day | 74% vs 55%, 1.34 | 1.38 | 58% vs 46%, 1.28 (0.87–2.66) |

- **Weak once the bounce is known:** VIX/VIX3M back under 1, a VIX peak over 30 or 40, 90% up-volume days, breadth thrusts, new lows drying up, credit turning before stocks.
- **Hill climb:** gains of 0.030 (1985–2008) and 0.113 (2009–15) beat the 95th percentile of shuffled signs (0.021, 0.098), random sets (0.005, 0.006) and shifted signs (max 0.006, 0.054) inside their own years, and then lost to the price-only fit on every later period: AUC 0.695 vs 0.753 (2009–22, four indexes), 0.759 vs 0.769 and 0.715 vs 0.792 (locked, four indexes / S&P); modern 0.682 vs 0.717 (2016–22), 0.642 vs 0.783 (locked). The sparse fit beat it once (0.764 vs 0.717, four indexes 2016–22) and lost on the S&P (0.757 vs 0.772). No combined score goes forward; the Top RS list test was conditional on one passing and did not run.
- **Price-only fit:** AUC 0.75–0.78 in the checking years, 0.78 (four indexes) and 0.80 (S&P) in the locked years.

**Not proven:** the locked years hold 7 S&P pullbacks and 31 across the four indexes; breadth is survivor-biased; the study judges whether a low holds, not how far the rally runs; entries on the owner's list in managed R were not run.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| The bounce off a pullback low, in ATR, gives the odds the low holds | 2–3 ATR 74%, 4+ 87% vs under 1 ATR 34% (1985–2022); locked 59% / 99% vs 24% | Passed: both eras, locked years, AUC 0.75–0.80 out of sample. Not run: managed R on the Top RS list | Task BOTTOM-ODDS (the line on Today's market card) | 2027-01-01, chat |
| McClellan > 0, HYG/IEF above 10-day, 5+ sectors above 20-day raise the odds | lifts 1.34–1.79, locked 1.20–1.28 | Passed the sign bar; failed to add beyond the bounce in checking years; locked ranges cross 1 | Task BOTTOM-ODDS, shown as agreeing with the bounce | 2027-01-01, chat |
| Hill-climbed combinations of 214 signs | AUC 0.64–0.76 vs the price path's 0.72–0.79 | Beat all three nulls in-sample; failed out of sample | Nowhere | 2027-01-01, chat |
| Confirmation costs R (near the low +0.67R vs 4+ ATR +0.10R) | 1985–2022; reversed 2023–26 | Failed in the locked years | Nowhere (a fact in this study) | 2027-01-01, chat |

## Surface check

| Question | Answer |
|---|---|
| Evident on Today? | Not yet. Task BOTTOM-ODDS puts one line on Today's market card during a pullback |
| Pitched, with names and prices? | The index, its low, ATRs off it and the odds beside it, e.g. "S&P 2.4 ATR off its low, 6 sessions ago: lows this far off held 20 sessions 74% of the time" |
| Better or earlier? | Yes: when to move from standing aside to taking setups after a selloff, each evening |
| Where the stock is? | Index-level fact; no stock rows |
| Lives on? | This study, its tables in `knowledge/bottom_confirm/`, and the rerun block |
| Delight? | The three non-price signs lit or not beside the bounce |

## Rerun

```bash
W=/tmp/bc; mkdir -p $W/data $W/raw $W/results && cd $W
git -C <repo> fetch origin research-data:refs/remotes/origin/research-data
git -C <repo> archive origin/research-data bottom_timer/data | tar x --strip-components=2 -C data     # yahoo_adj.pkl etc.
cp <repo>/knowledge/bottom_confirm/breadth_panel_2009_2026.parquet data/breadth.parquet              # or rebuild: breadth.py on a daily panel
# raw/extra_yahoo.pkl: yfinance download (auto_adjust) of the symbols listed at the top of build.py's extra fetch (indexes, QQQ, SMH, SPHB, SPLV, MTUM, IWF, IWD, ...)
cp <repo>/scripts/bottom_confirm/*.py . && python3 build.py && python3 signs.py && python3 climb.py && python3 check.py && python3 holdout.py
```
Check figures: `signs_table.csv` 11 rows with pass true; `climb.json` long gain 0.0301; `holdout.json` price-only AUC 0.778 (four indexes).
