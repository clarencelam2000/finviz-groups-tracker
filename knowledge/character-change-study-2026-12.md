# Character change as a trade (CC-STUDY, 2026-12-29)

**A 50-day average that has held a stock down three or more times, then gets broken, is the better 50-day break.** Bought over the prior
day's high within 5 sessions, stop at that day's low, out on a close under the 50-day: **+0.34R a trade (3,052) against +0.07R (12,769)**
for every other 50-day break. At RS 90+ it is +0.65R (437) against +0.05R. The bearish version (support becomes resistance) did not
predict weakness.

## The idea, and why it can pay
Owner, 2026-12-28: a line price respected for a while breaks and is then respected from the other side. Each failed try at the 50-day
leaves people who bought there and are waiting to get out even. A close above that sticks means someone bought all of that. A stock crossing
a 50-day it never fought with has shown nothing like it. That fits what the numbers do: more holds before the break, more R.

## Definitions
- The read is the app's own `charRead`, ported to `scripts/char_read.py` (parity on random bars: `tests/test_char_read.py`). Visit = high
  within 0.25 ATR of the average after a close 0.5 ATR away; held = then a close 0.5 ATR away on the same side. Break = 2 closes in a row above.
- Set: RS rating 60+ at the break, $5+, $20M+ a day (20 sessions). Compared with 50-day breaks that had 0-2 holds, same gates.
- 10 years of Yahoo daily bars for the radar's ~2,300 stocks, trades 2018 to 2026, 0.02 ATR slippage a side.

## Results
Seven entries and six delays: the 3+ hold group led every time (3+ holds vs others, mean R; trimmed = without the best and worst 1%).

| Entry | 3+ holds | Others | Trimmed | 2018-21 | 2022-26 |
|---|---|---|---|---|---|
| **Over the prior day's high in 5, stop that day's low, 50-day exit (in the app)** | **+0.34R** | **+0.07R** | +0.10 / −0.15 | +0.43 / +0.13 | +0.29 / +0.04 |
| Same, entry-day stops not counted | +0.46R | +0.20R | +0.22 / −0.04 | +0.59 / +0.25 | +0.39 / +0.16 |
| Same, the app's exits | +0.31R | +0.05R | +0.08 / −0.16 | +0.37 / +0.11 | +0.28 / +0.01 |
| Over the prior day's high, stop under the entry day's low | +1.04R | +0.68R | +0.52 / +0.13 | +1.07 / +0.53 | +1.02 / +0.76 |
| Dip under the prior day's low and back | +1.19R | +0.73R | +0.47 / +0.16 | +1.19 / +0.68 | +1.18 / +0.76 |
| Undercut and close back above | +0.50R | +0.25R | −0.01 / −0.19 | +0.84 / +0.29 | +0.31 / +0.23 |
| At the close of the break, stop that day's low | +0.63R | +0.20R | +0.13 / −0.27 | +0.65 / +0.15 | +0.62 / +0.23 |
| At the close of the break, stop = low since the first close above | +0.40R | +0.15R | +0.13 / −0.09 | +0.46 / +0.14 | +0.36 / +0.15 |

- **Why the app shows the first row, not the biggest:** both its prices are known the evening before. The entry-day-low stop isn't known when you buy, so
  its R flatters both groups.
- **Entry-day stops:** 19% of these entry days also traded at the stop, and daily bars can't say which came first. They count as losses (`strict` in
  `scripts/edge_board.py`), as the app-exit rows always did. The truth lies between the two rows. The review of #760 found the first version hadn't.
- **By holds (close entry):** 0: +0.14, 1-2: +0.16, 3: +0.34, 4: +0.28, 5-6: +0.60, 7+: +0.47R.
- **By year, first row:** ahead in 9 of 9. Both groups lost in 2018, 2021, 2022 and 2026.
- **Same month's other breaks, first row:** +0.19R better. Swapping labels within a month beat the real gap 1.0% of the time (RS 90+: 0.2%). On the close
  entry (last row): +0.17R, 5.5% and 0.8%.
- **Waiting costs:** bought 0/1/2/3/5/10 sessions later +0.40/+0.35/+0.35/+0.28/+0.27/+0.18R. So the list keeps a stock 5 sessions.
- **Waiting for the first hold from above ("now support")** only paid at RS 90+ (+0.67 vs +0.07R, 345 trades); at RS 60+ no gain (+0.17 vs +0.15R).
- **21EMA and 9EMA:** 21EMA change at RS 90+ +0.33 vs +0.20R; 9EMA change +0.16 vs +0.02R. Smaller, so filters only.
- **Bearish change:** the next 20 sessions matched or beat the same day's median stock (50-day, RS 90+: +1.6 points). It is shown as what happened.
- **Live-rule replay** (one trade a name, `scripts/edge_board_replay.py --only cc`): +0.32R over 3,003 trades, 2018-21 +0.38, 2022-26 +0.29.

## Features (all of `scripts/feature_library.py`, on these trades)
Top fifth minus bottom fifth, 50-day exit; 35 of 195 at own luck ≤ 5% (10 expected by chance), none beats luck over all 195.
Best when: the stock is barely over its 50-day (+0.93R vs +0.13R, fifths of `d_ext50`), its 63-day return is low (+0.86 vs +0.10),
SPY is in a drawdown (+0.78 vs −0.08) and few stocks are above their 200-day (+0.98 vs +0.08). In plain words: early in a recovery, not late in
a run. New in the library: family `character` (`cc50_res`, `cc50_sup`, `cc21_res`, `cc21_turn`). Tested since: `weekly-character-study-2026-12.md`.

## Rerun
```
python3 scripts/theme_radar.py --help                 # --bars-cache DIR with a 10-year range builds DIR
python3 scripts/analyze_char_change.py build    --bars DIR --out cc.pkl
python3 scripts/analyze_char_change.py report   --out cc.pkl
python3 scripts/analyze_char_change.py broke    --out cc.pkl
python3 scripts/analyze_char_change.py entries  --bars DIR --out cc.pkl    # writes knowledge/character_change/card_numbers.json
python3 scripts/analyze_char_change.py features --bars DIR --out cc.pkl --log
python3 scripts/edge_board_replay.py --only cc DIR                           # adds the edge to knowledge/edge_board/backtest.json
```
Check figure: `broke` prints 3,159 trades at +0.40R for "3-99 holds", RS 60+. No subagent work in the study.

## Limits
- Today's stocks only: companies that died are missing, so every R reads too high. The gap between groups is the finding.
- The 3-hold and RS 60 cuts: 3 is the app's own definition from before the study; RS 60 was picked after seeing RS bands, 70+ gives the same gap.
- The 0.25 / 0.5 ATR visit rules were not tuned. Since 2026-12-31 the app uses 0.3 for the 9 and 21EMA (owner's choice, not tested in R); the 21EMA and 9EMA figures above are at 0.5. The 50-day results are unaffected. AVWAP lines and the RS line are untested (CC-AVWAP, CC-RS); weekly: `weekly-character-study-2026-12.md`.

## Where each finding goes
| Finding | Result | Verdict | Where in the app | Told the owner |
|---|---|---|---|---|
| Break of a 50-day that held 3+ times | +0.34R vs +0.07R | passes: every entry, 9 of 9 years | Live edges (Today, Morning → Tested entries, chart lines), Leaders and Picks switch, Lookup card, list line; Lab | chat 2026-12-29 |
| "Now support" / "now resistance", 50-day and 21EMA | small or none | no result claimed | Leaders and Picks switches, list line, chart | chat 2026-12-29 |
| Bearish change as a warning | stocks did as well or better after | fails | Lab only | chat 2026-12-29 |
| Best early in a recovery (SPY in a drawdown, few stocks above the 200-day) | +0.98R vs +0.08R, top and bottom fifth | tested, five steps in order: `weekly-character-study-2026-12.md` | Lookup card, by share of stocks above their 200-day | chat 2026-12-29 |
| Waiting for the first hold | +0.67R vs +0.07R at RS 90+ only | small sample, stated with its trade count | Leaders, Picks: step 2 of the 50-day row (CC-TWO-STEP) | chat 2026-12-29 |
| Entry-day-low stop and dip entry | +1.04R, +1.19R | stop not known at the buy | none: ledger | PR body |
