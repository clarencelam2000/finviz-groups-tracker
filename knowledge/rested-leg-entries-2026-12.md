# Rested leg: entries that don't need a dip (2026-12-21)

Research only. Script: `scripts/analyze_rested_leg_entries.py`; output `knowledge/rested_leg/entries_out.txt`
(sections 0, A–J) and `entries.json`. Ledger rows 136–147 [m]. Charts: the examples artifact's new
**Missed winners** page (setups that never dipped, and setups stopped first that then rose, with the
prior-day-high fills drawn on).

Replication index for every entry other than the U&R: `knowledge/rested-leg-alt-entries-replication.md`.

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

"Never dipped" below means **no row-111 trade**: 238 of 528 setups. 145 of them had no U&R trigger at all; 93
had one that failed the trend-up or ≤ 1 ATR rule (section 0).

### 1. You can catch the never-dipped setups

| Entry (stop prior-day low, 50SMA exit) | Never-dipped setups traded | 2026 never-dipped traded |
|---|---|---|
| Prior-day-high buy stop | **183 of 238 (77%)** | 69% |
| …in the top 10 by RS rank | 107 of 238 (45%) | — |
| 3-day high, set 1+ days back | 58% | 56% |
| Close over the prior-day high | 57% | 58% |

Target 1 met: the prior-day-high buy stop trades 69% of the 2026 never-dipped setups.

### 2. But on those setups the trades earn little

Prior-day-high buy stop on the never-dipped setups: **336 trades +0.27R** (+0.14R without its top trade),
2026 **−0.34R** (65 trades). On the 145 setups with no U&R trigger at all it does better, +0.74R (130 trades).
No stop fixes it (section I): prior-day low +0.27R, low of 10 sessions +0.36R, 2 ATR +0.24R. Of the 2026
names with the biggest 20-day moves, the breakout caught ALM (+3.1, +1.7R), AAOI (+2.0, +4.0, +2.5R), HYMC
(+2.8R), LITE (+1.7, +1.1R) and AXTI (+5.7R and +1.8R, each with a −1R re-entry); AXTI's best (+99%) never
broke its prior-day high while labelled, and TTMI, ALAB and two AAOI trades were stopped.

The group isn't stronger in advance: across all years the never-dipped setups' 20-day median was
**+3.4% vs +3.2%** for the dipped ones. They were ahead in 5 of 9 years (2019 +17 points, 2023 +13, 2026 +9,
2021 +7, 2022 +3) and behind in 4 (2018 −15, 2025 −14, 2020 −5, 2024 −4).

### 3. Breakouts as a second entry on every setup are positive, thinner than U&R

| Row | Entry / stop | Trades | Mean R | Win % | Halves | Without top stock | Without top trade |
|---|---|---:|---:|---:|---|---:|---:|
| 111 | U&R / day's low ≤ 1 ATR (ledger) | 524 | +3.25 | 17.2 | +5.10 / +2.16 | +2.15 (AXTI) | +2.89 |
| 136 | prior-day-high / prior-day low | 1,069 | +1.21 | 21.5 | +1.88 / +0.84 | +0.64 (AXTI) | +1.02 |
| 137 | row 136, RS rank ≤ 10 | 693 | **+1.83** | 21.8 | +2.66 / +1.35 | +0.96 (AXTI) | +1.54 |
| 138 | next open / prior-day low ≤ 1 ATR | 1,588 | +1.33 | 13.2 | +1.86 / +1.00 | +0.66 (AXTI) | +1.11 |
| 139 | close over prior-day high / day's low | 570 | +0.87 | 18.9 | +2.29 / +0.10 | +0.41 (NIO) | +0.71 |
| 140 | pocket pivot / day's low | 139 | +2.05 | 25.9 | +6.09 / −0.08 | +0.77 (RIOT) | +1.01 |
| 141 | RMVP level / prior-day low ≤ 2 ATR | 327 | +1.70 | 22.3 | +3.80 / +0.57 | +1.11 (AXTI) | +1.41 |

97% of the breakout cells are positive in 2019–26 (median cell +0.55R). Longer highs and "high set K days
back" add little: the N-day high with the prior-day-low stop runs +0.19R to +1.73R, falls as K rises for N = 3
and 5, and rises slightly for N = 7 (section A). For close-confirmed breakouts the prior-day low beats the
day's low as a stop (+1.13R vs +0.87R): it is the wider stop (median 1.19 vs 0.71 ATR) and wins more often
(26.8% vs 18.9%). Stop width for row 136 (rule 7 bins): 0.25–0.5 ATR +2.13R (101), 0.5–1 ATR +1.21R (659),
1+ ATR +0.90R (308); the ≥ 0.1 ATR check is the whole row (one trade is under 0.25 ATR). 74% of row 136's
trades end at about −1R, against 81% for the ledger.

### 4. The search can't beat simple rules out of sample

- **Best cell each year, chosen on earlier years** (section B; 2,736 cells): breakout cells +2.01R out of
  sample (320 trades), but that is 2020 (+3.20R on 206 trades). From 2021 the picks lost in 5 of 6 years
  (2021 RMVP −0.21R on 40 trades; 2022–26 the pocket pivot, the best cell on paper each year: −1.02R, −1.74R,
  +0.62R, −0.17R, −0.07R on 5, 5, 20, 27 and 17 trades). Over every cell, U&R included, the walk-forward pick
  made +3.15R, also all 2020. Row 111 in 2019–26: +3.28R. **Target 2 missed:** no breakout rule beats
  +3.27R on unseen years.
- **Filters picked walk-forward** (section D, 1,248 configs): about 49 trades out of sample, too few to read.
- **Blind thresholds** (section F; threshold and side picked on earlier years, applied to the next, 2021–26):
  on breakouts the lifts that look large (base before the leg, leg's worst day, biggest-volume day up) help in
  only 2–4 of 6 years; peer correlation and peer strength help in 4–6 of 6 with smaller lifts. On U&R, the
  5-day / 50-day volume dry-up held in 6 of 6 years (lift +2.59R), as in rows 119 and 122.
- **Stacks** (section G): in-sample stacks run +2.8R to +10.0R and rest on single years (prior-day-high stack:
  2025 +13.98R a trade, 2021 and 2024 negative; the U&R stack: 2020 +25.9R, 2025 +17.8R). Walk-forward greedy
  stacks, 2021–26: U&R +4.30R (115 trades) vs +1.69R unfiltered, but 2 of 6 years positive; prior-day high
  +1.44R (131) vs +0.69R; next open +1.08R vs +0.73R; 3-day high +0.61R vs +0.63R.
- **Without each cell's top stock**, one filter still helps breakouts most years: **RS rank ≤ 10** (prior-day
  high +0.96R vs +0.07R without AXTI, better in 5 of 7 years; next open 6 of 7). `robustness_cuts.suite` on it:
  edge +0.62R over row 136, both halves, odd and even years positive, 5 of 9 years and 10 of 17 six-month blocks,
  bootstrap 100% above zero, but the edge falls to +0.06R after dropping the top 3 trades and −0.02R after the
  top 5. Volume dry-up, which holds for U&R in 7 of 7 years without AXTI (+3.86R vs +0.57R), adds little to
  breakouts once AXTI is out (2 of 7). Low peer correlation (lone movers) looked steady (6 of 7 years) but is
  mostly AXTI: +0.71R vs +0.60R without it.
- **Managed exits** (section E) all lose to the 50SMA close exit: staged trail +2.39R vs +3.25R (U&R) and
  +0.72R vs +1.21R (prior-day high); breakeven at +2R +2.61R / +1.12R; the day-5 time stop ties. Rule 7 holds:
  don't trim the tail.

### 5. Harness pillars 2–5 (section I)

| | E-ratio day 5 / 20 | +2 / −1 ATR race, hit | Squat in 5 days | Sortino | Trades a month | Top stock's share of R |
|---|---|---:|---:|---:|---:|---:|
| Row 111 | 1.55 / 1.77 | 38% | 51% | 2.60 | 4.8 | 35% |
| Row 136 | 1.44 / 1.80 | 38% | 52% | 1.29 | 9.8 | 48% |
| Row 137 | 1.41 / 1.78 | 37% | 52% | 1.94 | 6.4 | 49% |

The two entries look alike in the first 20 sessions; the gap is in how far the winners run under the 50SMA
exit (average win 24.8R for U&R vs 9.4R for the prior-day high).

### 6. What a second entry does to the whole book (section H)

Every trade risks the same; entries 2019–26; R summed by exit year.

| Book | Trades | Mean R | R a year | Worst year | Most open at once | Worst drawdown |
|---|---:|---:|---:|---:|---:|---:|
| Ledger row 111 | 517 | +3.28 | +212 | −62 | 19 | −107R |
| Quiet rests only (row 122) | 248 | +6.03 | +187 | −41 | 12 | −69R |
| Ledger + prior-day high | 1,570 | +1.89 | +371 | −144 | 60 | −289R |
| Ledger + prior-day high, RS rank ≤ 10 | 1,195 | +2.47 | +369 | −123 | 48 | −229R |
| Ledger + prior-day high before a setup's first U&R trade | 957 | +1.82 | +218 | −66 | 36 | −177R |
| Ledger + first prior-day high per setup | 939 | +2.10 | +247 | −73 | 38 | −166R |

Adding the prior-day high with RS rank ≤ 10 keeps almost all the extra R a year of adding every breakout,
with fewer trades and a smaller drawdown. At 0.5% risk a trade, 48 open trades is 24% of the account at risk
at once, and a −229R summed drawdown is far deeper than the ledger alone; summed R isn't account % (no
compounding, no cap on open trades), which RESTED-LEG-PORTFOLIO-SIM is for.

### 7. The app's card population (ledger row 145, section I)

The rested card shows the breakout only on names it already lists as forming, which need the 9/21 EMAs rising:
row 137 with the EMAs rising is **436 trades, +2.01R** (+1.23R without NIO, +1.80R without the top trade; 73%
lost about 1R). The U&R entry on the same names made +4.41R (335). 2020 and 2025 gave 92% of the breakout's R;
the other years made +0.26R a trade (261). Quiet rests +2.26R (217), heavy +1.75R (219); QQQ above its 200-day
+2.17R (404), below −0.06R (32). Row 137 traded 107 of the 238 never-dipped setups.

### 8. Cool-offs and skipping entries after up days (section J; owner ask 2026-12-21)

The owner asked whether the 5-session gap holds up, and about cool-offs after an entry or a stop-out, and skipping
entries after 2–4 up days, optionally only when that run rose some ATR multiple. The 5-session gap was never a
trading rule: it only groups label days into "setups" for the examples pages and the catch counts. The trades
have always counted every trigger (rule 6). Each line: trades kept, and the R of the trades the rule drops.

| Rule | Row 111 (U&R) | Row 122 (quiet U&R) | Row 136 (prior-day high) | Row 145 (app card) |
|---|---|---|---|---|
| Every trigger (today) | 524, +3.25R | 253, +5.91R | 1,069, +1.21R | 436, +2.01R |
| Skip 3 days after an entry | 347, +2.71R; dropped +4.30R | 176, +5.64R; dropped +6.50R | 629, +1.02R; dropped +1.47R | 286, +1.57R; dropped +2.84R |
| Skip while a trade is open | 301, +2.10R; dropped +4.80R | 158, +4.19R; dropped +8.77R | 448, +0.72R; dropped +1.56R | 204, +1.58R; dropped +2.38R |
| Skip 1 day after a stop-out | 489, +2.85R; dropped +8.74R | 237, +5.93R; dropped +5.56R | 973, +1.14R; dropped +1.92R | 409, +1.82R; dropped +4.75R |
| Skip 10 days after a stop-out | 422, +3.00R; dropped +4.26R | 211, +6.69R; dropped +1.95R | 683, +0.64R; dropped +2.20R | 340, +1.23R; dropped +4.75R |
| First trade per setup, gap 5 | 290, +1.89R; dropped +4.94R | 152, +5.38R; dropped +6.69R | 432, +0.66R; dropped +1.58R | 228, +1.36R; dropped +2.71R |
| Skip after 2+ up closes | 442, +3.20R; dropped +3.50R | 207, +5.96R; dropped +5.64R | 779, +1.50R; dropped +0.43R | 332, +2.02R; dropped +1.96R |
| Skip after 3+ up closes | 504, +3.39R; dropped −0.25R (20) | 238, +6.32R; dropped −0.67R (15) | 967, +1.29R; dropped +0.46R | 406, +1.91R; dropped +3.34R |

- **No cool-off beats counting every trigger.** The later trades in a setup, and the re-entries after a stop-out,
  made more R a trade than the first ones (U&R re-entries within 1 day of a stop-out: +8.74R on 35). Gap 1–20
  for "first per setup" all lose against every trigger. The one exception in mean R is quiet rests skipping
  10+ days after a stop-out (+6.69R vs +5.91R), but the trades it drops still made +1.95R each, so the total falls.
- **Skipping after up days barely binds.** A rested leg has gone 3+ sessions without a new 10-day high, so runs of
  2+ up closes worth 2+ ATR are rare (0–8 trades per row). Skipping after 3+ up closes drops 15–20 U&R trades
  that lost about −0.3 to −0.7R each, a small gain on a small count (ledger row 147: +3.39R vs +3.25R). On
  breakouts, skipping after 2+ up closes lifts row 136 to +1.50R but drops 290 trades that made +0.43R each;
  on the app card's names it changes nothing (+2.02R vs +2.01R).
- Checked for look-ahead: a stop-out counts only once its exit bar is behind the entry bar.

### 9. Why top 10 by RS for the breakout, not 20 or 30 (`bands`; owner ask 2026-12-21)

The 10 was picked by hand when the breakout line went into the app (row 137 against row 136); no other cut
was tried. This section checks it by RS rank band. Ranks 21–30 aren't rested legs today (the label is the top
20), so the trade table was rebuilt with the label on the top 30 by RS (`build --rs-top 30`). Its ranks 1–20
are the same trades with the same R as the default table (675 breakouts +1.39R, 524 U&R +3.25R); only the
setup IDs differ, because a wider label merges setups. Row 145's rule throughout (prior-day-high buy stop,
prior-day-low stop, EMA9 and EMA21 rising, exit on a close under the 50SMA).

| RS rank | Breakouts | R / trade | Without top stock | Average win | Years positive | U&R on the same band |
|---|---|---|---|---|---|---|
| 1–5 | 273 | +1.93 | +0.91 (NIO) | 13.4R | 6 / 10 | +4.88 (203) |
| 6–10 | 163 | +2.14 | +1.63 (RIOT) | 9.4R | 7 / 9 | +3.69 (132) |
| 11–15 | 145 | −0.01 | −0.20 (W) | 3.6R | 4 / 7 | +1.37 (112) |
| 16–20 | 94 | +0.68 | +0.12 (RKLB) | 5.2R | 4 / 7 | +0.92 (77) |
| 21–25 | 80 | −0.21 | −0.41 (CRDO) | 3.9R | 2 / 9 | −0.09 (66) |
| 26–30 | 88 | −0.39 | −0.49 (FRPT) | 2.8R | 0 / 7 | +1.08 (61; +0.01 without RKLB) |

The cut as a trade-off (each line includes everything above it):

| Cut | Breakouts | R / trade | Without NIO |
|---|---|---|---|
| Top 10 (the app) | 436 | +2.01 | +1.23 |
| Top 12 | 490 | +1.77 | +1.08 |
| Top 15 | 581 | +1.50 | +0.92 |
| Top 20 (the label as it is) | 675 | +1.39 | +0.88 |
| Top 30 (label widened) | 843 | +1.05 | +0.64 |

- **The breakout drops after rank 10.** Ranks 11–20 make +0.26R a trade (+0.04R without RKLB, −0.25R outside
  2020 and 2024); ranks 21–30 lose −0.30R. It isn't a clean step: one by one, ranks 11–14 are weak (−0.80 to
  +0.04R) while 15, 16 and 19 make over +1R, on about 25 trades each, too few to pick ranks by.
- **What separates the bands is the size of the wins, not how often they lose.** Every band loses about 1R
  roughly three times in four; the average win is 11.5R for ranks 1–10, 4.3R for 11–20 and 3.3R for 21–30.
- **What "show 30" would mean depends on the label.** Raising only the breakout line's limit to 30 shows it for
  the label's top 20: 675 trades at +1.39R. Raising the label to the top 30 as well (row 168): 843 trades at
  +1.05R. Either way the added trades make about +0.03R each (407 trades, +11.8R in all, for the top 30).
- **The pullback holds a little further down**, ranks 11–20 +1.19R, but 21–30 make +0.47R (127) and that
  rests on RKLB, so widening the label itself to 30 adds little.
- Our recommendation was to keep the top 10 (ledger rows 164–169). **Owner's pick, 2026-12-22: show the top 20.**
  The card now shows the breakout for RS ranks 1–20, and each name carries its own band's history: ranks 1–10
  from row 145, ranks 11–20 from row 166 (+0.26R a trade, +1.19R for the pullback on the same names).

## What this means

1. **The never-dipped winners can be caught, but catching them isn't where the money is.** A prior-day-high
   buy stop trades three quarters of them; on those setups it makes about +0.3R a trade, because the label
   can't tell the runners from the ones that stall, and the never-dipped group is ahead in some years and
   behind in others (+3.4% vs +3.2% over 10 years).
2. **The best addition is a prior-day-high buy stop on rested legs in the top 10 by RS rank**, stop at the
   prior day's low, exit on a close under the 50SMA: +1.83R a trade (+0.96R without AXTI, +1.54R without its top
   trade), better than the rest of the label in 5 of 7 years, and +157R a year on top of the ledger in the summed
   book. Its edge over every prior-day-high trade rests on a few big trades. It earns about half of what the U&R
   entry earns a trade, so it adds trades rather than replacing the pullback.
3. **Neither the search nor the new features beat simple rules out of sample.** 2,736 cells and 1,248 filter
   configs, picked year by year on earlier data, gave smaller and less steady results than RS rank alone. The
   features that hold are the ones we already had (volume dry-up for U&R, RS rank for breakouts).
4. **Top 10 by RS was our pick for the breakout cut.** Ranks 11–30 add 407 trades that make about +0.03R each;
   wider cuts trade more for less a trade (§ 9). The owner picked the top 20; the card shows each band's history.

## Limits

- Daily bars only: an intraday fill and an intraday stop on the same bar take the worse case; the day's-low
  stop can't be used for an intraday fill.
- Survivorship (today's radar members). AXTI, NIO or RIOT carry most of the R in every cell; each row is
  reported without its top stock and without its top trade.
- Pillar 2–3 fields read the bars after the entry bar, so an intraday entry's own bar isn't in its MFE / MAE.
- Peer groups are correlation-based, not real industries; summed-R portfolios ignore position caps and cash.

## Rerun

```
tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp
python3 scripts/analyze_rested_leg_entries.py build --bars-cache /tmp/bars10y --out /tmp/rle/entries.pkl
python3 scripts/analyze_rested_leg_entries.py report --trades /tmp/rle/entries.pkl \
    --json knowledge/rested_leg/entries.json > knowledge/rested_leg/entries_out.txt
python3 scripts/analyze_rested_leg_entries.py build --bars-cache /tmp/bars10y --rs-top 30 --out /tmp/rle/entries30.pkl
python3 scripts/analyze_rested_leg_entries.py bands --trades /tmp/rle/entries30.pkl > knowledge/rested_leg/rs_bands_out.txt
```

Build ~1.5 min, report ~1 min. Check figure: section 0 prints 524 trades, +3.25R; `bands` prints RS rank 1-10
as 436 breakouts, +2.01R.

## Who ran what

The main session wrote the script, ran every section and checked each number in this doc against
`entries_out.txt`. A brainstorm subagent (same model, no tools used) proposed the shape, peer, breadth and
managed-exit ideas from a written brief; all were coded and tested here. A fresh-context reviewer subagent read
the PR and reran the report; its findings (a look-ahead in the managed exits, a hindsight book, wording and
figures) are fixed in this version.
