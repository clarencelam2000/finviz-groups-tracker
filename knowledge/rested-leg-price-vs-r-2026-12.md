# Rested leg: why the price rises but the R doesn't (RESTED-PRICE-VS-R, 2026-12-21)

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
   (3.9% of price) under the entry. 81% of trades hit it, 65% within 5 sessions. In **31% of all trades** the
   stop was hit and the stock was still higher 20 sessions after the entry (median +15.8%). So the stock is up
   20 sessions later about half the time (48%), but the trade wins 17% of the time. That is the gap between
   the page's "% higher" and the trades' win rate.
2. **The best-moving setups often never trigger a trade.** A U&R needs a dip under a line. In 2026, the 45
   setups that never gave one rose a median **+12.2%** in 20 sessions; the 52 that did, +3.4%. Much of 2026's
   green price column is stocks that kept going without pulling back. (In 2025 it was the other way round:
   −9.5% without a trade, +5.0% with one.)
3. **R comes from a few huge runners, and 2024 and 2026 had few.** Average winners: 22R in 2024, 37R in 2025,
   7.6R in 2026; 10R+ trades 5.2%, 7.7% and 3.3%. Same stop, same exits: the year's big runners decide it.

**A wider stop raises the win rate and lowers R in every year.** Over all years, the same entries with a stop
1 / 1.5 / 2 ATR under the entry won 27% / 34% / 36% of the time (vs 17%) but made +1.79R / +1.50R / +1.10R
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
trades here vs 81 and 77 there): this script counts a setup's trades through one session after its last label
day, and the page counts trades inside the year's label calendar. The R per trade matches to 0.01–0.14R.

## B. Each trade: the stock vs the trade

| Year | Trades | Stock up 20 sessions after entry | Trade won | Stopped (within 5 sessions) | Stopped, stock still up 20 sessions later (median) | Stop, median |
|---|---|---|---|---|---|---|
| 2024 | 77 | 47% | 8% | 90% (71%) | 38% (+14.6%) | 0.41 ATR, 4.0% |
| 2025 | 104 | 52% | 19% | 80% (66%) | 34% (+13.7%) | 0.40 ATR, 4.0% |
| 2026 | 90 | 47% | 18% | 79% (53%) | 28% (+16.5%) | 0.54 ATR, 4.7% |
| All years | 520 | 48% | 17% | 81% (65%) | 31% (+15.8%) | 0.44 ATR, 3.9% |

## C. Stop width

| Stop (ATR) | Trades | Stopped (within 5) | Stock up 20 sessions later | Stopped yet up | R per trade | 10R+ |
|---|---|---|---|---|---|---|
| 0–0.25 | 111 | 92% (82%) | 44% | 36% | +2.71 | 7.2% |
| 0.25–0.5 | 196 | 86% (72%) | 45% | 32% | +3.55 | 6.1% |
| 0.5–0.75 | 139 | 71% (53%) | 55% | 29% | +3.50 | 7.9% |
| 0.75–1 | 74 | 72% (45%) | 49% | 24% | +2.90 | 9.5% |

Wider stops get hit less, and R per trade stays about the same across the bins: every bin pays through its tail.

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
  pay?". With a stop a third of a day's range away, most trades are stopped by ordinary noise even in stocks
  that rise. The setup earns its R from the few that never come back to the stop.
- Setups that never pull back to a line are a separate opportunity the U&R rules can't take. Row 115 (flag
  breakout on big-leg names) made +1.07R; a test of an entry made for them is SPRINT RESTED-NO-PULLBACK.
- Nothing in the app changes. The rested-leg card already says 4 in 5 trades lose about 1R and most are out
  in a couple of days.

## Limits

Today's member lists (survivorship). Other-stop variants reuse the same entries; a wider stop would change
which re-entries happen (rule 6 counts them as trades) and that isn't modelled. Features are read at the
prior close as in the features study.

## Rerun

```
tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp
python3 scripts/analyze_momentum_rank_triage.py --bars-cache /tmp/bars10y --out knowledge/stockbee > knowledge/stockbee/triage_out.txt
python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg > knowledge/rested_leg/rl_out.txt
python3 scripts/analyze_rested_leg_price_vs_r.py --bars-cache /tmp/bars10y \
    --triage knowledge/stockbee/triage_trades.pkl --label knowledge/rested_leg/rl_trades.pkl \
    --json knowledge/rested_leg/price_vs_r.json > knowledge/rested_leg/price_vs_r_out.txt
```

To skip the rebuilds, use `stockbee/momrank/triage_trades.pkl` and `rl_trades.pkl` in the project files
folder. The last step takes about 1.5 minutes. Check figure: § D "day's low (main)", all years, n 522, +3.27R.
