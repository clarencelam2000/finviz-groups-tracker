# Rested leg: why the price rises but the R doesn't (RESTED-PRICE-VS-R, 2026-12-21)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

Owner ask (2026-12-21), on the 2024–2026 rested-leg examples pages: *"the median price appreciation after
each signal is pretty positive, and the win rate is decent as well, but the R doesn't really reflect that …
take a deeper look as to why … really look at the features."*

The pages show, per year, the 20-session price change after each setup's first label day (2026: median
+8.2%, 64% higher) next to the R of the U&R trades taken while the label was on (2024 +0.66R, 2025 +6.03R,
2026 +0.61R). Those measure different things: the first is the stock, the second is a trade with a tight stop.

Script: `scripts/analyze_rested_leg_price_vs_r.py`. Output: `knowledge/rested_leg/price_vs_r_out.txt`,
`price_vs_r.json`. Ledger rows 132–135 (source [l]). Run by the main thread loop; no subagents.

## Answer

Three things, in order of size:

1. **The stop is hit before the move, most of the time.** The stop is the trigger day's low, a median 0.44 ATR
   (3.9% of price) under the entry. 81% of trades hit it, 65% within 5 sessions. The stock was higher 20
   sessions after the entry in 48% of trades, but **65% of those rising trades were stopped out first**
   (2024 81%, 2025 65%, 2026 60%); that's 31% of all trades, with the stock up a median +15.8%. So the trade
   wins 17% of the time. That is the gap between the page's "% higher" and the trades' win rate.
2. **Each year failed in its own way.**
   - **2024: too few winners.** 6 of 77 trades won (7.8%; 90% were stopped). The winners were normal size (22R
     average), and one, RKLB +50R, made the whole year: without it, +0.02R a trade.
   - **2026: small winners.** 18 of 92 won (19.6%, about the usual rate), but the average winner was 7.6R. The
     biggest was AXTI +51R; without it, +0.06R a trade.
   - **2025: big winners.** 20 of 104 won, averaging 37R. AXTI +188R alone is worth 1.81R a trade; without it
     the year is still +4.26R.
3. **In 2026 only, the best-moving setups never traded.** A U&R needs a dip under a line. In 2026 the 45
   setups that never gave one rose a median **+12.2%** in 20 sessions; the 52 that did, +3.4%. In 2024 and 2025
   it was the other way round (+0.5% and −9.5% without a trade), and over all years the two are equal (+3.3%
   vs +3.4%). "Never traded" is known only after the setup ends, so this group can't be picked in advance.

**A wider fixed stop raises the win rate and lowers R in every year.** Over all years, the same entries with a
stop 1 / 1.5 / 2 ATR under the entry won 27% / 34% / 36% of the time (vs 17%) but made +1.79R / +1.50R / +1.10R
(vs +3.27R); the low of the rest made +2.01R. In 2026 nothing beat the day's low by more than +0.12R (low of
the rest +0.73R vs +0.61R). The tight stop is what turns a 2-ATR move into a 5R trade, so it's the price of the
tail, not the reason R is low. Working agreement rule 7 keeps it as the main read.

**No feature separates "stopped, then the stock rose" from "held".** Medians are close for every one of 20
features (§ E). The one gap: held trades had wider stops (0.58 vs 0.41 ATR), which is item 1 again. Quintile
R per trade jumps around for every feature: no steady rise or fall.

## A. Setups and the trades on them

| Year | Setups | 20-day price, median (% up) | With a trade (median) | Without (median) | Trades | R per trade |
|---|---|---|---|---|---|---|
| 2024 | 79 | +2.2% (54%) | 44 (+4.6%) | 35 (+0.5%) | 78 | +0.67 |
| 2025 | 96 | +0.9% (50%) | 55 (+5.0%) | 41 (−9.5%) | 102 | +6.17 |
| 2026 | 97 | +8.9% (65%) | 52 (+3.4%) | 45 (+12.2%) | 91 | +0.62 |
| All years | 528 | +3.4% (56%) | 288 (+3.4%) | 240 (+3.3%) | 522 | +3.27 |

The first trade usually comes the session after the label day, at about the same price (median +0.1% over all
years), so late entries don't explain it. The counts differ slightly from the pages (2024: 79 setups and 78
trades here vs 81 and 77 there). The page builds each year's setups from that year's label days only, so a
setup that runs over New Year is split in two and the second part starts mid-setup; its trade count is by the
trade's year. This script groups setups across years and counts a setup's trades by the setup. The page's
2026 median (+8.2%, 64% up, quoted above) is +8.9% (65%) here for the same reason.

## B. Each trade: the stock vs the trade

| Year | Trades | Stock up 20 sessions after entry | Trade won | Stopped (within 5 sessions) | Stopped, stock still up 20 sessions later (median) | Stop, median |
|---|---|---|---|---|---|---|
| 2024 | 77 | 47% | 8% | 90% (71%) | 38% (+14.6%) | 0.41 ATR, 4.0% |
| 2025 | 104 | 52% | 19% | 80% (66%) | 34% (+13.7%) | 0.40 ATR, 4.0% |
| 2026 | 90 | 47% | 18% | 79% (53%) | 28% (+16.5%) | 0.54 ATR, 4.7% |
| All years | 520 | 48% | 17% | 81% (65%) | 31% (+15.8%) | 0.44 ATR, 3.9% |

## C. Stop width (working agreement rule 7's bins)

| Stop (ATR) | Trades | R per trade | Win % | Avg win | Avg loss | 10R+ | Halves | Stopped (within 5) | Stopped yet stock up 20 sessions later |
|---|---|---|---|---|---|---|---|---|---|
| 0–0.05 | 8 | +0.25 | 12.5% | 11.6 | −1.37 | 12.5% | — | 88% (62%) | 25% |
| 0.05–0.1 | 14 | −0.63 | 7.1% | 13.3 | −1.70 | 7.1% | — | 93% (93%) | 43% |
| 0.1–0.25 | 89 | +3.46 | 7.9% | 62.1 | −1.55 | 6.7% | +10.14 / −1.08 | 92% (82%) | 36% |
| 0.25–0.5 | 196 | +3.55 | 12.8% | 35.8 | −1.16 | 6.1% | +3.14 / +3.83 | 86% (72%) | 32% |
| 0.5–1 | 215 | +3.29 | 26.0% | 15.7 | −1.08 | 8.4% | +5.76 / +2.15 | 71% (50%) | 28% |
| **Check: ≥ 0.1** | 500 | +3.42 | 17.6% | 25.1 | −1.20 | 7.2% | +5.49 / +2.23 | | |

(The entry filter caps stops at 1 ATR, so there is no 1+ bin.) The narrow-stop bins lose more than 1R on their
losers (−1.37R and −1.70R): the next open gaps through a stop that close, as the working agreement warns. They
are 22 trades, and dropping them lifts the setup slightly (+3.42R). Wider stops are hit less and win more often,
and R per trade stays about the same from 0.1 ATR up: every bin pays through its tail.

## D. Same entries, other stops (rows 132–135)

| Stop | All years: R per trade, win %, avg win, 10R+ (halves) | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| Trigger day's low (row 111) | +3.27, 17.2%, 24.8, 7.3% (+5.17 / +2.16) | +0.66 | +6.03 | +0.61 |
| Entry − 1 ATR | +1.79, 26.6%, 9.5, 5.9% (+3.07 / +1.05) | +0.32 | +2.89 | +0.52 |
| Entry − 1.5 ATR | +1.50, 33.7%, 6.2, 5.7% (+2.29 / +1.04) | +0.24 | +3.11 | +0.32 |
| Entry − 2 ATR | +1.10, 36.0%, 4.4, 4.8% (+1.69 / +0.76) | +0.17 | +2.36 | +0.20 |
| Low of the rest | +2.01, 23.9%, 11.8, 6.7% (+3.48 / +1.16) | +0.01 | +3.17 | +0.73 |

Same exit (first close below the 50SMA, max 120 sessions) and slippage (0.02 ATR a side); R uses each stop's
own risk. The script's main variant reproduces the ledger's R exactly (mean gap 0.000R).

## E. Features (all years, medians; quintile R per trade in the output)

Groups: stopped while the stock rose 20 sessions later (162 trades), held past the stop (97), 10R+ winners
(38), all stop-outs (423).

| Feature | Stopped, rose | Held | 10R+ | Stop-outs |
|---|---|---|---|---|
| Stop, ATR | 0.41 | 0.58 | 0.47 | 0.41 |
| Stop, % of price | 3.6 | 4.9 | 3.8 | 3.7 |
| Over the 50SMA, ATR | 3.04 | 2.88 | 2.82 | 3.05 |
| Volume dry-up (5 ÷ 15) | 0.81 | 0.79 | 0.75 | 0.82 |
| Relative volume | 0.70 | 0.78 | 0.67 | 0.73 |
| Close location | −0.29 | −0.35 | −0.22 | −0.21 |
| Sessions since the 10-day high | 5 | 4 | 4 | 5 |
| 40-day leg | 2.26 | 2.35 | 2.38 | 2.37 |
| RS rank | 9 | 7 | 5.5 | 7 |
| ATR % of price | 9.05 | 9.00 | 9.11 | 9.15 |

The 10R+ winners had quieter volume (0.75) and a higher RS rank (5.5) than the stop-outs, the two reads the
earlier studies already found (quiet volume is row 122; the RS-rank read reversed without NIO, AXTI and RIOT).
Nothing here says which stopped trade would have run.

## What it means

- The price column on the pages answers "did the stock go up?"; R answers "did this entry with this stop
  pay?". With a stop under half a day's range away, most trades are stopped by ordinary noise even in stocks
  that rise. The setup earns its R from the few that never come back to the stop.
- Setups that never pull back to a line were 2026's best movers; the U&R rules can't take them. Row 115 (flag
  breakout on big-leg names) made +1.07R; a test of an entry made for them is SPRINT RESTED-NO-PULLBACK.
- Nothing in the app changes. The rested-leg card already says 4 in 5 trades lose about 1R and most are out
  in a couple of days.

## Limits

Today's member lists (survivorship). Other-stop variants reuse the same entries (under rule 6 every trigger is
its own trade, so the entries don't depend on the stop). Features are read at the
prior close as in the features study.

## Rerun

```
git fetch origin research-data:refs/remotes/origin/research-data && git archive origin/research-data bars10y | tar x -C /tmp && cat /tmp/bars10y/bars10y.tar.gz.part-* | tar xz -C /tmp   # frozen copy in the repo (knowledge/findings-index.md § Data); same file as the quant channel's cache
# or, from the quant channel folder: tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp
python3 scripts/analyze_momentum_rank_triage.py --bars-cache /tmp/bars10y --out knowledge/stockbee > knowledge/stockbee/triage_out.txt
python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg > knowledge/rested_leg/rl_out.txt
python3 scripts/analyze_rested_leg_price_vs_r.py --bars-cache /tmp/bars10y \
    --triage knowledge/stockbee/triage_trades.pkl --label knowledge/rested_leg/rl_trades.pkl \
    --json knowledge/rested_leg/price_vs_r.json > knowledge/rested_leg/price_vs_r_out.txt
```

To skip the rebuilds, use `stockbee/momrank/triage_trades.pkl` and `rl_trades.pkl` in the project files
folder. The last step takes about 1.5 minutes. Check figure: § D "day's low (main)", all years, n 522, +3.27R.
