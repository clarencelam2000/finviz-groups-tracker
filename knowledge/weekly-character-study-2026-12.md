# Back over the 30-week average, and the 50-day break in washed-out markets (CC-WEEK, CC-EARLY-TAPE, 2026-12-29)

**A leader that closes two weeks in a row back over its 30-week average made +1.06R a trade at RS 90+ (480 trades), against +0.01R for the
same trade in any other week above that average (8,803).** At RS 75-89 it is +0.35R against −0.08R. Same buy as the 50-day break already in
Live edges: over the prior day's high within 5 sessions, stop at that day's low, out on a close under the 50-day.

**Second finding:** the break of a 50-day that held a stock down 3+ times pays most when few stocks are above their 200-day: +0.72R with
under 35% above it, +0.22R otherwise. By step: +0.77, +0.65, +0.33, +0.12, then +0.26R at 65% or more.

## The ideas, and why they can pay
- **30-week.** Owner, 2026-12-29: "Weekly avg item - add 30 wk too?" It is Weinstein's line and about the 150-day in Minervini's template. A
  stock with a top RS rating that still closed weeks under its 30-week has had a real correction: weak holders are gone. Two weekly closes back
  over it say large buyers came back while its strength against the market never left. A stock already riding above the line offers no such
  reset, and that is the +0.01R group. The best group had spent 4-8 weeks under (+2.18R at RS 90+): long enough to shake people out, not so
  long that the story broke.
- **Washed-out market.** When few stocks are above their 200-day, sellers are mostly done. The first stocks to push through a price that had
  stopped them three times are the ones being bought first, and leaders of the next advance tend to show up there. When 65%+ are already
  above, the easy part of the move is behind.

## Definitions
- Weekly bars from daily ones, Friday to Friday; the week still trading is left out. Weekly read = `scripts/char_read.py` on those bars, with a failed
  break within 8 weeks (`WEEK_FAIL`) instead of 20 sessions.
- **Back over the 30-week** (`back_over_30w`): two weekly closes in a row above the 30-week average after at least one below. The signal is the second close.
  Every such cross counts, also one soon after the last (about 1 in 3 came within 8 weeks of the previous). The one exception: a line that had held the
  stock down 3+ times, broke and failed within 8 weeks goes back to being resistance, so coming back over it isn't counted again.
- Gates: RS 75+ at that close (`WEEK_RS`), $5+, $20M+ a day, 60 weekly bars of history. Listed 5 sessions while still above the line.
- **Compared with:** the same trade from any Friday close above the 30-week at the same RS (one in six Fridays per stock).
- Trade engine = `scripts/edge_board.py`: 0.02 ATR slippage a side; a day that touches both entry and stop counts as stopped.
- Data: 10 years of Yahoo daily bars, today's ~2,200 stocks, signals 2018-02 to 2026-12.

## Results: back over the 30-week
| RS at the signal | Back over it | Any Friday above it | 2018-21 | 2022-26 |
|---|---|---|---|---|
| 45-59 | −0.03R (3,569) | −0.13R (9,986) | −0.06 | −0.02 |
| 60-74 | +0.09R (2,546) | −0.11R (12,725) | +0.16 | +0.06 |
| 75-89 | **+0.35R** (1,498) | −0.08R (14,347) | +0.67 | +0.19 |
| 90+ | **+1.06R** (480) | +0.01R (8,803) | +1.33 | +0.92 |

- **Climbs in steps** with RS, and the comparison group doesn't.
- **Payoff:** RS 75+ 22% won, winners averaged +6.0R; RS 90+ 24% and +7.7R.
- **By year, RS 75+** (back over / any Friday): 2018 −0.27/−0.23, 2019 +1.27/+0.10, 2020 +1.30/+0.44, 2021 −0.17/−0.40, 2022 −0.57/−0.49, 2023
  +2.33/+0.07, 2024 −0.25/+0.06, 2025 +1.26/+0.29, 2026 −0.13/−0.30. Ahead in 6 of 9.
- **Same month's other stocks:** +0.37R better at RS 75+ (labels swapped within the month matched it 0.5% of the time), +0.80R at RS 90+ (0.2%).
- **Best and worst 1% out:** +0.22 vs −0.28R; RS 90+ +0.66 vs −0.26R.
- **A resisting 50-day also broke in the 10 sessions before:** +1.40R (261), without +0.39R (1,717). Most of that is at RS 75-89: +1.49R (188) vs +0.19R; at RS 90+ +1.19R (73) vs +1.04R.
- **Weeks under before, RS 75+:** 0-3 +0.30R (750), 4-8 +0.99R (586), 9-20 +0.50R (530), 21+ −0.24R (112).
- **Tape, RS 75+, stocks above their 200-day:** under 35% +0.17R (530; +1.32 / −0.49 by half), 35-50% +1.22R (643; +1.79 / +0.99),
  50-65% +0.51R (530), 65%+ −0.39R (275; any Friday −0.10R).
- **The app's own exits:** +0.48R on the same trades.
- **Live-rule replay** (one trade a name): +0.52R over 1,977 trades, the same as the table.

## Results: was the weekly average resistance before?
The daily finding (3+ failed tries, then broken) only carries to the 10-week, which is about the 50-day: RS 90+ +1.05R (77) vs +0.21R (714); RS 60+ +0.36 vs
+0.21R, level with the same month's others. On the 30-week, 40-week and 21-week EMA it adds nothing. Nor does weekly "now support". So the app draws those reads
on weekly charts and claims no result for them. The 40-week cross at RS 90+ is a smaller version of the 30-week one (+0.39R, sold on the 50-day).

## Results: the 50-day break by market (CC-EARLY-TAPE)
| Stocks above their 200-day | Held down 3+ times | Other 50-day breaks | 2018-21 / 2022-26, 3+ holds |
|---|---|---|---|
| Under 25% | **+0.77R** (429) | +0.38R (1,308) | +1.91 / −0.28 |
| 25-35% | **+0.65R** (293) | +0.23R (1,114) | +0.12 / +0.82 |
| 35-50% | +0.33R (800) | +0.19R (3,175) | +0.03 / +0.40 |
| 50-65% | +0.12R (1,022) | −0.05R (4,900) | +0.20 / +0.06 |
| 65%+ | +0.26R (499) | −0.08R (2,133) | −0.07 / +0.58 |

- The share counts only stocks old enough to have a 200-day. A first version counted newer stocks as below it, which made the last step −0.06R and the ladder look
  steadier than it is. The part that holds either way is under 35% against above it. 9 breaks before the first reading (February 2018) are left out.

- Under 35% at RS 75+: +1.26R (392) vs +0.30R; RS 90+: +1.77R (117) vs +0.46R, ahead in both halves.
- 2022 is the cost: 337 of the 722 trades under 35% came that year and made −0.45R. The low that stuck (2019, 2020, 2023, 2025) paid for it.
- The feature run on the 30-week trades, a different set, put the same measure first (`breadth200`: lowest fifth +1.34R, highest −0.33R).

## Features (all of `scripts/feature_library.py`, on the 1,978 RS 75+ trades)
25 of 198 at own luck ≤ 5% (10 expected by chance), none beats luck over all 198. Best when: few stocks above their 200-day (`breadth200`), more stocks
above it than two weeks ago (`d_breadth`), volume dry before the signal (`vdry3`: driest fifth +0.99R, heaviest +0.03R), the stock moves with SPY (`corr60`: highest fifth
+1.24R, the rest +0.14 to +0.56R), and more dollar volume (`dvol`). `corr60` has now shown up on several sets of trades. New in the library: `w30_ext`, `w30_run`, `w30_before`;
none of them sorts these trades on its own.

## Rerun
```
python3 -c "import functools, sys; sys.path.insert(0, 'scripts'); import theme_radar as t; t.fetch_one = functools.partial(t.fetch_one, rng='10y'); t.main(['--bars-cache', 'DIR', '--dry-run'])"   # fills DIR with 10-year charts
python3 scripts/analyze_char_week.py build    --bars DIR --out cw.pkl                  # ~30 s
python3 scripts/analyze_char_week.py report   --out cw.pkl                             # was resistance vs wasn't
python3 scripts/analyze_char_week.py back     --out cw.pkl                             # writes knowledge/character_change/week_numbers.json
python3 scripts/analyze_char_change.py build   --bars DIR --out cc.pkl
python3 scripts/analyze_char_change.py entries --bars DIR --out cc.pkl                 # also writes cc.entries.pkl
python3 scripts/analyze_char_week.py early    --out cw.pkl --breaks cc.entries.pkl     # writes early_numbers.json
python3 scripts/analyze_char_week.py features --bars DIR --out cw.pkl --log            # ~5 min
python3 scripts/edge_board_replay.py --only w30 DIR                                    # adds the edge to knowledge/edge_board/backtest.json
```
Check figure: `back` prints RS 90-99 back over the 30-week, 480 trades at +1.06R. No subagent work in the study.

## Limits
- Today's stocks only: companies that died are missing, so every R reads too high. The gap between groups is the finding.
- The finding began as a lead: it showed up in the comparison group of the resistance question, on the same 10 years. The RS steps are cut at round numbers, but
  RS 75 as the list's floor was picked after seeing them. Live edges logs every signal from now on.
- The nightly list reads 2 years of prices, the study 10: about 2% of the study's signals don't show on a 2-year read.
- Weeks under before and dollar volume are reads inside the finding, not rules.

## Where each finding goes
| Finding | Result | Verdict | Where in the app | Told the owner |
|---|---|---|---|---|
| Leader back over its 30-week | RS 90+ +1.06R vs +0.01R; RS 75-89 +0.35R vs −0.08R | passes: climbs with RS, both halves, month luck 0.2-0.5% | Live edges (Today, Tested entries, chart lines), Leaders and Picks switch, Lookup card, list line; Lab | chat 2026-12-29 |
| It plus a resisting 50-day break | +1.40R vs +0.39R | passes, 261 trades | marked on the Live edges row and the Lookup card | chat 2026-12-29 |
| 50-day break in a washed-out market | +0.72R under 35% vs +0.22R above | passes on that split, both halves positive; the steps above 50% are not in order; 2022 lost | Lookup card's ladder with tonight's share marked; Lab | chat 2026-12-29 |
| 4-8 weeks under before the cross | +0.99R vs +0.30R (0-3 weeks) | read inside the finding | Lookup card states the stock's weeks; Lab | Lab |
| Weekly average that was resistance | helps on the 10-week only | small sample | weekly charts, no result claimed | chat 2026-12-29 |
