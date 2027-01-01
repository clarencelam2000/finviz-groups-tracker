# Quick tests: how a chart's common triggers have paid lately (QUICK-TESTS)

Status: **built 2026-12-29** (`QT_*` in `docs/index.html`, `scripts/quick_tests.py`).

Owner (2026-12-29), on the rule: "You can add stop at prev day low as option too? Elegantly? Sometimes it makes most sense to use PDL" and "The 50MA
rule isn't perfect I will say and it's very approximate and hand wavy ugh... but we can take the least bad idea in the bad ideas for now I guess".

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

## The trade rule

Buy the signal day's close. Stop at that day's low, or the prior day's low (the day's own if it went lower). Sell at the first close under
the 50MA, counted only once the price has closed above it; at most 120 sessions; 0.02 ATR lost on each side. A gap under the stop fills at the
open. Every signal is its own trade; one still open counts at its last close. A U&R's read on the chart ("→ +1.2R") puts its stop 0.1 ATR under the
whole dip's low and charges no slippage, so it can differ. Another exit to try: sell when the trigger flips back.

## All liquid stocks, average R a trade

1,827 stocks. Rerun: `python3 scripts/quick_tests.py --bars-cache DIR` (2-year radar cache) and `--years 5` (10-year cache). Check figure:
1-year MACD, day's low, 18,227 trades. Today's stocks only, so delisted ones are missing and the levels lean kind.

| Trigger | 1y trades | Day's low | Prior day's low | 5y trades | Day's low | Prior day's low |
|---|---|---|---|---|---|---|
| MACD over signal | 18,227 | −0.06R | −0.02R | 86,145 | +0.08R | +0.08R |
| 9EMA over 21EMA | 9,884 | +0.01R | +0.09R | 48,709 | +0.12R | +0.11R |
| 21EMA over 50MA | 5,000 | +0.23R | +0.26R | 25,172 | +0.21R | +0.20R |
| 50MA over 200MA | 1,301 | −0.12R | −0.19R | 6,756 | −0.00R | +0.11R |
| RS line over its 21EMA | 28,295 | +0.01R | +0.05R | 138,220 | +0.13R | +0.10R |
| 21EMA undercut | 30,885 | −0.10R | −0.08R | 145,613 | +0.06R | +0.06R |
| 50MA undercut | 15,278 | +0.05R | +0.03R | 72,072 | +0.13R | +0.12R |
| Back over the 9EMA after 4–10 closes under | 12,991 | −0.10R | −0.03R | 65,174 | +0.11R | +0.09R |
| Close back over the 50MA | 16,248 | −0.02R | +0.03R | 78,856 | +0.09R | +0.08R |
| RSI back over 50 | 25,718 | −0.04R | +0.01R | 124,399 | +0.10R | +0.08R |
| **Any day** | 450,766 | −0.09R | −0.03R | 2,151,268 | +0.08R | +0.08R |

21EMA over 50MA is the one trigger clearly ahead of any day in both windows. MACD crosses equal any day over 5 years.

## What our studies already say

On stocks in the Top 30 by RS at any of the last 25 closes, 2022–26 (`entries-exits-study-2026-12.md`): MACD cross up and the RS line back over its 21EMA had no edge over
buying any close of the same list. The 21EMA undercut (+0.21R) and the 9EMA reclaim after 4–10 closes under (+0.25R) did, against −0.01R.

## Trigger list (add to it)

| Trigger | State |
|---|---|
| MACD over signal · 9EMA over 21EMA · 21EMA over 50MA · 50MA over 200MA · RS line over its 21EMA | built |
| Undercut of the 21EMA / 50MA · close back over the 50MA · 9EMA reclaim after 4–10 closes under · RSI back over 50 | built |
| Prior-day-high break (bought during the day, so it needs its own entry and fill rule) | next |
| 20-day and 52-week closing high · RMVP pivot break · gap up held | next |
| Back over the 30-week · 50-day that was resistance, broken · AVWAP reclaim · 200-day reclaim | next; three have studies |
| MACD zero-line cross · histogram turning up · inside day or NR7 break · volume 2× on an up day | idea |
| RS line high before price · RSI / MACD bullish divergence | idea; weak or rare in our studies |
| Bearish side: MACD cross down, 9EMA under 21EMA, RS line under its 21EMA, as exits on names held | idea |
| The same rows on W, 1H and 5D | idea |
| Which trigger suits this stock (rank its rows), and does last year's best trigger stay best? | study before showing a ranking |
