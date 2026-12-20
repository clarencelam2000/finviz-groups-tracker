# Design brief: surfacing the "rested leg" setup in a swing-trading app (2026-12-20)

## Who and what
- The app: a personal swing-trading PWA (phone first, dark theme, Tailwind) built by one trader who swing
  trades US momentum stocks (O'Neil / Minervini / Stockbee style). He may later pitch it to others; he calls
  this setup potentially "the bread and butter, make or break".
- The owner's complaint about my first proposal: a chip reading "Leg 2.5× · rested 4 days · volume 0.7×"
  is "too plain", "archaic", "not enough". "I still don't know what to look for after all this."
  He explicitly relaxed the app's "facts only, no study conclusions" rule for this setup: he wants the app
  to say what the research found. Still off limits: telling him what size to trade.
- He asked for every place in the app to be considered, not only the Picks tab.

## The setup (all read at the prior day's close; daily bars)
1. Top RS list: a stock in the day's top 20 by RS rating (1–99 rank of 3/6/9/12-month returns), above
   its 50-day, within 20% of its 52-week high, $15M+/day traded, not more than 4 ATR above its 50-day.
2. Big leg: its 40-day high is at least 1.9× its 40-day low (a 90%+ run).
3. Rested: the 10-day high was 3+ sessions ago (it has stopped going up).
4. No spike: no single day made 60%+ of the 40-day move (not a buyout / one-news gap).
   (2–4 = "the rested leg", from Pradeep Bonde's chart triage.)
5. Booster: volume dry-up: average volume of the last 5 sessions ≤ 0.8× the 15 sessions before.
6. Booster: QQQ above its 200-day.
Tested entry: an "undercut and reclaim" (U&R) day: the low goes under the prior day's low or the
9/10/21 EMA or 50SMA and the close is back above it; buy the close; stop = that day's low (≤ 1 ATR);
exit on a close below the 50-day SMA (holds up to 120 sessions). R = profit ÷ risk. 0.02 ATR slippage.

## The numbers (10 years of daily bars, ~1,600 stocks; every trigger counted)
| Combination | Trades | ~/year | R per trade | Win % | Avg win | 10R+ % |
|---|---|---|---|---|---|---|
| All Top 20 RS U&R trades | 6,332 | 704 | +0.48 | 12% | +12.8R | 3.7% |
| Rested leg (2–4) | 522 | 58 | +3.27 | 17% | +24.8R | 7.3% |
| Rested leg WITHOUT dry-up | 270 | 30 | +0.78 | 16% | +11.6R | 4.1% |
| Rested leg + dry-up | 252 | 28 | +5.93 | 19% | +36.4R | 10.7% |
| Rested leg + dry-up + QQQ > 200-day | 228 | 28 | +6.47 | 19% | +39.6R | 11.0% |
Booster count inside the rested leg (dry-up, QQQ > 200): 0 of 2 → −0.82R (21 trades); 1 of 2 → +0.90R
(273); 2 of 2 → +6.47R (228). With RS rank ≤ 10 as a third: 3 of 3 → +9.08R (143), 2 of 3 → +1.41R.

What trading it felt like (rested leg + dry-up + QQQ > 200, in date order, 1R risk each):
- 4 in 5 trades lose about 1R (median −1.04R). Losers are out in a median 2 sessions; winners held a
  median 52 sessions.
- The top 5 trades are 57% of all the R; without the best 10% of trades the rest average −0.64R.
  Biggest: AXTI +188R (Nov 2025), NIO +172R (Aug 2020), RIOT +159R (Dec 2020), HYMC +99R, RKLB +50R.
- Longest losing run: 48 trades; deepest fall from a peak: −62.5R. Median 3 trades between 10R+
  winners, longest gap 51.
- A random 28-trade year finished below zero 7.7% of the time.
- By year (trades, R/trade): 2018 4, −0.33 · 2019 7, +1.03 · 2020 54, +15.37 · 2021 37, −0.38 ·
  2022 0 (QQQ below its 200-day all year) · 2023 17, −1.19 · 2024 37, +0.97 · 2025 49, +11.77 ·
  2026 23, +2.71. 2020 and 2025 carry most of it.
Robustness: the dry-up's 0.8 cut-off, picked each year from earlier years only, came out 0.8 every
year from 2021 and beat the plain setup (+3.58R vs +1.69R in 2021–26). It passes odd/even years,
leave-one-year-out, month bootstrap, random halves. Without NIO, AXTI and RIOT it shrinks but holds
(+1.43R vs +0.77R). Machine-searched multi-factor rules failed out of sample.
Things that did NOT help: a "neat/tight flag" score, close location, range contraction, up/down volume,
breadth, shorter QQQ averages, cross-sectional percentile versions. Survivorship: today's member lists.

## What exists in the app (tabs, left to right)
- Today: market tape and state (SPY/QQQ vs 50-day, follow-through state, a one-line market reminder),
  "since you last looked", leader counts, new-wave lines.
- Themes: Radar (group bursts), Participation, Ranks (theme/industry rank charts), Leaders → Stocks (a
  screener of stocks with RS, trend template, RS line, M40 rank, MA extension filters, saved scans),
  ETFs.
- Movers / Momentum / Strength / vs Mkt: group rotation views.
- AI: a nightly written brief.
- Lookup: one stock or group: price chart (candles, 21/50/200 MAs, volume, gap zones), RS line strip,
  levels, themes, chart range pills.
- Picks: the day's candidate stocks in buckets (one is "Top RS", the top 20 by RS). Each row has chips:
  wave ⚡, TT n/8 (trend template), RS line, "M40 #k", "RS 98 · $312M/day", "✓ 5/6 checks" (a six-point
  Top RS checklist pill with one dot per check; expands into a checklist with ✓/✗ and values and a
  "What is this? → Lab" link), trend chip, gap chip, levels. Focus score ordering, filters, presets,
  "▶ Flip N charts" full-screen chart deck, "+ Watch", "I took it" (logs a trade to Positions).
- Morning: 10:05 ET and 15:30 ET session reads of the picks (status, extended hours).
- Positions: open trades run by an exit engine (stops, MA exits, exit-rule presets incl. "Top RS:
  50SMA close"), exposure by industry/theme, phone reminders (earnings in 3 days), Undo.
- Lab: research sections (headline callout, KPI tiles, bar chart, table, example trades, notes). A
  "Rested leg" section now exists there.
- Guide glossary (ⓘ on chips), What's New, push alerts on the phone.
- Data: a daily pipeline writes JSON files; the radar has per-stock daily OHLCV for ~2,300 stocks,
  so all four reads (leg, rest, spike, dry-up) and QQQ vs its 200-day can be computed each evening.
  The U&R itself is known only at the close of the trigger day (the app also has 10:05 and 15:30 reads).

## My first concept (v0), to be critiqued
1. Picks row: a "Rested leg" chip with booster dots (●● = both), tapping opens a setup card:
   a 3-step ladder (Leg +152% in 23 days ✓ · Rested 4 days, 6% off the high ✓ · Volume 0.62× ✓) and
   Market QQQ > 200 ✓; a "history of setups like this" strip (228 trades, 1 in 5 won, avg win +40R,
   avg loss −1.2R, +6.5R per trade, longest losing run 48); status "Forming" (no U&R yet) vs
   "Triggered today (U&R)"; "How it was tested" line; link to Lab.
2. Today: one line "Rested legs today: 3 (2 with both boosters) · QQQ above its 200-day".
3. Themes → Leaders: a Rested leg toggle and column.
4. Lookup chart: shade the leg and the rest on the price chart, mark dry-up volume bars.
5. Morning: rested-leg names get the intraday U&R read.
6. Push alert when a two-booster rested leg triggers a U&R.
7. Positions: a trade logged from a rested leg shows its setup's history (winners held a median 52
   sessions; tested exit = close below the 50-day).
8. Chart Flip deck "Rested legs".
