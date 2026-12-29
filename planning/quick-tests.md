# Quick tests: how a chart's common triggers have paid lately (QUICK-TESTS)

Status: **proposed 2026-12-29, trade rule not agreed yet. No win rate or R has been computed.**

Owner (2026-12-29): "Have simple presets and quick info on charts and lookup for quick backrests on common things like bullish
MACD crossovers or action, bullish MA CROSSOVERS, bullish RS over RS MA crossovers, other common entries and indicators triggers -
on every chart and lookup and recent win rate and EV and stats … in past 1 yr performance has been XYZ … can audit and keep track
and ideate on what other triggers, indicators, features etc we could do as well similarly".

Owner, earlier (2026-12-23), on backtests: "I don't want you running the backtest before something that I am aligned with."

## The design (ours)

- One **Quick tests** button on daily charts and on Lookup. It opens a list under the chart: one row per trigger with trades, win %,
  average R, and whether it fired in the last few sessions. A tap on a row marks each past signal on the chart with its R.
- Beside each stock's row, **the same trigger on all liquid stocks, same year**, and any day's close bought by the same rule. One
  stock's own year is too small to stand alone (table below).
- 1 year by default, 5 years with one tap (Replay already fetches those with `loadDeepBars`).
- The stock's rows are worked out in the browser. The chart holds one year of bars, so the averages need older ones to warm up: the button
  loads `loadDeepBars` for the 1-year view too, or the 50 over 200MA row would cover only about 50 sessions. The all-stocks rows come from the nightly radar's cached bars.
- This replaces the note "One day at a time on purpose: no per-stock average, a year holds too few" (`PC_NEXT_MAX`): the owner asked
  for the average, and the all-stocks row is what makes it readable.

## How often each trigger fires (counts only)

Last 252 sessions to 2026-12-28, 1,749 stocks trading $20M+ a day. Rerun: `python3 scripts/count_triggers.py --bars DIR` (DIR = the radar's bar cache):

| Trigger | Middle stock | 10th to 90th percentile | All stocks |
|---|---|---|---|
| MACD crosses over its signal line | 10 | 8–13 | 17,806 |
| 9EMA crosses over the 21EMA | 5 | 3–8 | 9,674 |
| 21EMA crosses over the 50MA | 3 | 1–4 | 4,903 |
| 50MA crosses over the 200MA | 1 | 0–2 | 1,299 |
| Close back over the 50MA | 9 | 5–14 | 15,858 |
| Undercut of the 21EMA, closed back above | 17 | 10–25 | 30,215 |
| RS line crosses over its 21EMA | 16 | 11–21 | 27,473 |

48% of the MACD crosses came with the close under the 50MA, where "sell at the first close under the 50MA" would sell at once.

## The trade rule (to agree)

Proposed: buy the signal day's close, stop at that day's low, sell at the first close under the 50MA, **counted only once the price has
closed above it**. Close to what the chart shows on undercut days: same buy and same 50MA exit. Two differences: a U&R there puts its stop
0.1 ATR under the whole dip's low, not at the day's low, and the last clause is new to the app (used in `reclaim-study-2026-12.md`).
Alternative: sell when the trigger flips back (MACD crosses down, and so on).

## What our studies already say

On stocks in the Top 30 by RS at any of the last 25 closes, 2022–26 (`entries-exits-study-2026-12.md`): MACD cross up and the RS line back over its 21EMA had no edge over
buying any close of the same list. The 21EMA undercut (+0.21R) and the 9EMA reclaim after 4–10 closes under (+0.25R) did, against −0.01R.

## Trigger list (add to it)

| Trigger | State |
|---|---|
| MACD over signal · 9EMA over 21EMA · 21EMA over 50MA · 50MA over 200MA · RS line over its 21EMA | first set |
| Undercut and reclaim of the 21EMA / 50MA · back over the 50MA · prior-day-high break | first set |
| 9EMA reclaim after 4–10 closes under · RSI back over 50 | next |
| 20-day and 52-week closing high · RMVP pivot break · gap up held | next |
| Back over the 30-week · 50-day that was resistance, broken · AVWAP reclaim · 200-day reclaim | next; three have studies |
| MACD zero-line cross · histogram turning up · inside day or NR7 break · volume 2× on an up day | idea |
| RS line high before price · RSI / MACD bullish divergence | idea; weak or rare in our studies |
| Bearish side: MACD cross down, 9EMA under 21EMA, RS line under its 21EMA, as exits on names held | idea |
| The same rows on W, 1H and 5D | idea |
| Which trigger suits this stock (rank its rows), and does last year's best trigger stay best? | study before showing a ranking |
