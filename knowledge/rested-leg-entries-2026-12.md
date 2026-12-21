# Rested leg: entries that don't need a dip (2026-12-21)

Research only. Script: `scripts/analyze_rested_leg_entries.py`; output `knowledge/rested_leg/entries_out.txt`
(sections 0, A–H) and `entries.json`. Ledger rows 136–144 [m]. Charts: the examples artifact's new
**Missed winners** page (setups that never dipped, and setups stopped first that then rose, with the
prior-day-high fills drawn on).

## The ask

The owner, 2026-12-21, on the price-vs-R study (`knowledge/rested-leg-price-vs-r-2026-12.md`): the 2026 setups
that never dipped to a trigger line rose a median +12.2% in 20 sessions, against +3.4% for those that did.
"We should focus on these … do whatever we can to catch these." He pushed back on "you can't spot these in
advance" and "no feature separates", and asked for many more entries (prior-day-high break, 3/5/7-day high
breaks, optionally only when that high was set 2–5+ days back, swing-high breaks, RMVP), filters (low RSI, red
prior candle, MA slope and its second derivative, MACD, ADX, the moaty metrics), stops (prior-day low vs
current-day low, swing lows of several windows, RMVP lows) and their combinations, with ambitious targets.
He risks under 0.5% of the account a trade, never 1%.

Correction to the earlier wording: the **label** is known the night before. What isn't known in advance is
whether the stock will dip to a line. So the right test is an entry that doesn't need the dip, on every
labelled setup, scored as a trade.

**Targets set before the run:** (1) trade at least half of the 2026 never-dipped setups; (2) beat row 111's
+3.27R a trade on years the rule never saw (walk-forward).

## Set-up (what is fixed)

- Label as row 111, read at the prior close p: Top 20 RS after the gate, 40-day high ÷ 40-day low ≥ 1.9,
  ≥ 3 sessions since the 10-day high, no one-day event (spike40 < 0.6). Trade on bar j = p + 1.
- Exit on the first close under the 50SMA (main) or the 21EMA; max hold 120; 0.02 ATR slippage a side;
  ATR = 14-session mean true range at p. Every trigger is its own trade (rule 6).
- 10 years of cached Yahoo bars, ~2,300 radar stocks (survivorship: today's members), 528 setups, 195 stocks.
- **Check:** the U&R entry with the day's-low stop ≤ 1 ATR and trend up rebuilds row 111 as 524 trades
  +3.25R (row 111: 522, +3.27R; two boundary trades differ).

**Entries:** `uar` (the ledger), `open` (buy the next open, no trigger), `hiN_aK` (buy stop over the N-session
high, N = 1, 2, 3, 5, 7, 10, 20, only when that high was set ≥ K sessions before the entry day, K = 1–5;
`hi1_a1` = prior-day high), `swW` (over the latest confirmed swing high above the close, W = 2, 3, 5), `rmvp`
(over the nearest live RMVP level above the close, `scripts/rmvp.py`), `pp` (pocket pivot: up close on more
volume than any down day of the prior 10, over the EMA10, bought at the close). Each breakout also has a
close-confirmed form `_cc`.
**Stops:** `dl` day's low (close entries only), `pdl`, lowest low of 3/5/10 sessions, low of the rest, swing
lows W = 2/3/5, RMVP coil low, 1 / 1.5 / 2 ATR. Intraday fills count as stopped that day if the day's low
reaches the stop. Caps: none, ≤ 1, ≤ 2 ATR.
**Filters / features (73):** RSI, ADX, ±DI, MACD (line, histogram, rising), EMA21 / SMA50 slope and slope
change, red / down / inside / NR7 prior day, close location, volume dry-up (both forms), prior-day volume,
distance from EMA21 / SMA50, RS and RS rank, RS change, ATR%, 3 up closes, days rested, 5-day range,
off the 20-day high, leg size and age, ATR contraction, QQQ 200-day, gap at the open, RMVP distance; from a
brainstorm subagent: rest depth, heaviest down-day volume in the rest, up/down volume, 52-week high,
leg's worst day, biggest-volume day up, anchored VWAP from the leg low, base before the leg, shakeout,
earlier setups in 120 days, dollar volume, peer group (10 stocks most correlated over 120 sessions: their
median RS rank, share above EMA21, count at 20-day highs, own rank first, mean correlation), strength on QQQ
down days, 1 − R² to QQQ, universe breadth and its change, leader breadth, QQQ volatility; and the breakout
day's own volume, close location, range and return (close entries only).
**Managed exits:** breakeven at +2R; EMA10 close from +5R then the 50SMA from +10R; out at day 5 if never +1R.

## Results

### 1. You can catch the never-dipped setups

| Entry (stop prior-day low, 50SMA exit) | Never-dipped setups traded | 2026 never-dipped traded |
|---|---|---|
| Prior-day-high buy stop | **183 of 238 (77%)** | 69% |
| …in the top 10 by RS rank | 107 of 238 (45%) | — |
| 3-day high, set 1+ days back | 58% | 56% |
| Close over the prior-day high | 57% | 58% |

Target 1 met: the prior-day-high buy stop trades 69% of the 2026 never-dipped setups.

### 2. But on those setups the trades earn little

Prior-day-high buy stop on the never-dipped setups: **336 trades +0.27R**, 2026 **−0.34R** (65 trades). No
stop fixes it (section A / "pdh on never-dipped" check): prior-day low +0.27R, low of 10 sessions +0.36R,
2 ATR +0.24R. The big 2026 names were caught (ALM, AAOI, AXTI, HYMC, LITE each paid +2 to +6R), and the rest
were stopped. And the group isn't special in advance: across all years the never-dipped setups' 20-day
median was **+3.4% vs +3.2%** for the dipped ones. They ran ahead in 5 of 9 years (2019, 2021, 2022, 2023,
2026) and behind in 4 (2018, 2020, 2024, 2025); 2026 had the widest gap (+12.2% vs +3.4%) and 2025 the widest
the other way (−9.6% vs +4.8%).

### 3. Breakouts as a second entry on every setup are positive, thinner than U&R

| Row | Entry / stop | Trades | Mean R | Win % | Halves | Without AXTI |
|---|---|---:|---:|---:|---|---:|
| 111 | U&R / day's low ≤ 1 ATR (ledger) | 524 | +3.25 | 17.2 | +5.10 / +2.16 | +2.15 |
| 136 | prior-day-high / prior-day low | 1,069 | +1.21 | 21.5 | +1.88 / +0.84 | +0.64 |
| 137 | row 136, RS rank ≤ 10 | 693 | **+1.83** | 21.8 | +2.66 / +1.35 | +0.96 |
| 138 | next open / prior-day low ≤ 1 ATR | 1,588 | +1.33 | 13.2 | +1.86 / +1.00 | +0.66 |
| 139 | close over prior-day high / day's low | 570 | +0.87 | 18.9 | +2.29 / +0.10 | +0.72 |
| 140 | pocket pivot / day's low | 139 | +2.05 | 25.9 | +6.09 / −0.08 | +2.05 |
| 141 | RMVP level / prior-day low ≤ 2 ATR | 327 | +1.70 | 22.3 | +3.80 / +0.57 | +1.11 |

97% of the breakout cells are positive in 2020–26 (median cell +0.55R). Longer highs and "high set K
days back" add little: N-day high with the prior-day-low stop runs +0.19R to +1.73R and falls as K rises for
N = 3 and 5, rises slightly for N = 7 (section A). Prior-day low beats the day's low as a stop for
close-confirmed breakouts (+1.13R vs +0.87R) because the day's low sits under a wide breakout bar.

### 4. The search can't beat simple rules out of sample

- **Best cell each year, chosen on earlier years** (section B): breakout cells +2.01R out of sample (320
  trades), but that is 2020 (+3.20R on 206 trades); from 2021 on the picks lost in 4 of 6 years (2021 RMVP
  −0.21R; 2022–26 the pocket pivot, the best cell on paper each year: −1.02, −1.74, +0.62, −0.17, −0.07R).
  Halves +2.65 / −0.10. Row 111 in the same years: +3.28R. **Target 2 missed:** no breakout rule beats
  +3.27R on unseen years.
- **Blind thresholds** (section F; threshold and side picked on earlier years, applied to the next, 2021–26):
  lifts look large (base before the leg, leg's worst day, biggest-volume day up) but most help in only
  2–3 of 6 years; the steadiest are peer correlation and peer strength (4–6 of 6) with small lifts.
- **Stacks** (section G): in-sample stacks reach +5 to +7R but rest on AXTI 2025 (pdh stack by year:
  2025 +24.7R a trade, 2021 and 2024 negative). Walk-forward greedy stacks 2021–26: prior-day high +1.44R
  (131 trades) vs +0.69R unfiltered; next open +1.08R vs +0.73R; 3-day high +0.61R vs +0.63R.
- **Without AXTI** (the largest R in every cell), one filter still helps breakouts most years: **RS rank ≤ 10**
  (prior-day high +0.96R vs +0.07R, better in 5 of 7 years; next open 6 of 7). Volume dry-up, which holds for
  U&R in 7 of 7 years even without AXTI (+3.86R vs +0.57R), adds little to breakouts once AXTI is out (2 of 7).
  Low peer correlation (lone movers) looked steady (6 of 7 years) but is mostly AXTI: +0.71R vs +0.60R without it.
- **Managed exits** (section E) all lose to the 50SMA close exit, on U&R and on breakouts: staged trail
  +2.39R vs +3.25R (U&R), +0.72R vs +1.21R (prior-day high); breakeven at +2R +2.62R / +1.12R; the day-5 time
  stop ties. Rule 7 holds: don't trim the tail.

### 5. What a second entry does to the whole book (section H)

Every trade risks the same; R summed by exit date, 2019–26.

| Book | Trades | Mean R | R a year | Worst year | Most open at once | Worst drawdown |
|---|---:|---:|---:|---:|---:|---:|
| Ledger row 111 | 524 | +3.25 | +212 | −34 | 19 | −107R |
| Quiet rests only (row 122) | 253 | +5.91 | +187 | −23 | 12 | −69R |
| Ledger + prior-day high | 1,593 | +1.88 | +371 | −83 | 60 | −289R |
| Ledger + prior-day high, RS rank ≤ 10 | 1,217 | +2.44 | +369 | −64 | 48 | −229R |
| Ledger + prior-day high only where no U&R came | 860 | +2.08 | +223 | −42 | 33 | −145R |
| Ledger + first prior-day high per setup | 956 | +2.08 | +247 | −51 | 38 | −166R |

Adding the prior-day high with RS rank ≤ 10 keeps almost all the extra R a year of adding every breakout,
with fewer trades and a smaller drawdown. At 0.5% risk a trade, 48 open trades is 24% of the account at risk
at once, and a −229R summed drawdown is far deeper than the ledger alone; summed R isn't account % (no
compounding, no cap on open trades), which RESTED-LEG-PORTFOLIO-SIM is for.

## What this means

1. **The never-dipped winners can be caught, but catching them isn't where the money is.** A prior-day-high
   buy stop trades three quarters of them; on those setups it makes about +0.3R a trade, because the label
   can't tell the runners from the ones that stall, and the never-dipped group is ahead in some years and
   behind in others (+3.4% vs +3.2% over 10 years).
2. **The best addition is a prior-day-high buy stop on rested legs in the top 10 by RS rank**, stop at the
   prior day's low, exit on a close under the 50SMA: +1.83R a trade (+0.96R without AXTI), better than the
   rest of the label in 5 of 7 years, and +157R a year on top of the ledger in the summed book. It earns
   about half of what the U&R entry earns a trade, so it adds trades rather than replacing the pullback.
3. **Neither the search nor the new features beat simple rules out of sample.** 2,690 cells and 1,400 filter
   combinations, picked year by year on earlier data, gave smaller and less steady results than RS rank
   alone. The features that hold are the ones we already had (volume dry-up for U&R, RS rank for breakouts).

## Limits

- Daily bars only: an intraday fill and an intraday stop on the same bar take the worse case; the day's-low
  stop can't be used for an intraday fill.
- Survivorship (today's radar members), AXTI and NIO carry most of the R in every cell; reported with and
  without AXTI.
- Peer groups are correlation-based, not real industries; summed-R portfolios ignore position caps and cash.

## Rerun

```
tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp
python3 scripts/analyze_rested_leg_entries.py build --bars-cache /tmp/bars10y --out /tmp/rle/entries.pkl
python3 scripts/analyze_rested_leg_entries.py report --trades /tmp/rle/entries.pkl \
    --json knowledge/rested_leg/entries.json > knowledge/rested_leg/entries_out.txt
```

Build ~1.5 min, report ~1 min. Check figure: section 0 prints 524 trades, +3.25R.
