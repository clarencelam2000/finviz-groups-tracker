# Divergence study: RSI, MACD and others, and whether RS cancels them (DIVERGENCE, 2026-12-22)

**Script:** `scripts/analyze_divergence.py` (build + report). **Output:** `knowledge/divergence/report_out.txt`
(every table), `knowledge/divergence/results.json`. **Ledger:** rows 164–174 (source [p]). Research only.

## The owner's ask (2026-12-22, his words)

> "I'm curious if we can do some divergence studies / experiments (such as RSI, MACD, etc). And Test and study and
> experiment with divergence as a feature amongst other studies too. I also have a theory or a hypothesis that even
> with bearish divergence, if we have good relative strength, or if it's making RS new highs, or if it's maybe above
> the RS moving average, different moving averages maybe, or if it's still moving up, or if there's good features
> from relative strength that the bearish divergence doesn't matter as much, or if it won't even play out because
> your relative strength is still on the rise, or making new highs, or above your moving average, or something like
> that. ... maybe if bad relative strength can nullify bullish divergences."

Restated in the thread before starting: (1) divergences on their own, (2) divergence as a feature on the trades we
already take, (3) his hypothesis that good RS cancels a bearish divergence, tested on every RS reading he listed,
(4) the optional reverse for bullish divergences.

## Answers in one place

1. **On their own, these divergences (5 bars each side, read 5 days later) did not change the average return, and the
   path effect first reported for MACD does not hold up.** (Corrected 2026-12-23.) Across ~2,300 liquid names over 10 years
   (79k bearish swing-high events in uptrends) the 20- and 40-session return vs SPY matched the same higher high with the indicator
   confirming it. The earlier text said MACD divergences made a new high ~5 points less likely. RSI had been matched on
   its level at the first peak, MACD had not. Matched alike (`scripts/analyze_divergence_level.py`): MACD line -4.6 becomes +0.2
   points; without that match RSI shows -4.3 too. The histogram keeps -5.6 on level, 0.0 matched on how far price already
   sits below the high and -2.2 on both. This says nothing about reads on the day of the high, weekly charts, strings of divergences or time to the 50-day:
   those do show effects (`divergence-followup-2026-12.md`). As a **sell signal** on open Top 20 RS trades, no
   divergence beat holding by more than 0.02R (§ X).
2. **The one place they matter is in the names we trade, and at the next pullback.** On the Top 20 RS U&R trades
   (ledger condition, close < 50SMA exit, base +0.48R), a **MACD-line bearish divergence at a swing high in the 10
   sessions before the entry** cut R to **−0.07R (961 trades)**, against **+0.66R** when the same fresh higher high
   was confirmed by MACD (2,037) and +0.54R with no fresh high (3,334). Without any one year it stays negative
   (−0.32R to −0.67R vs the base); dropping the top 1/3/5 stocks makes it worse, not better. Top 30 RS: +0.07R vs
   +0.52R confirmed. Any indicator: +0.12R vs +1.04R when all confirmed. It is a "fewer big winners" effect (win 10%
   vs 13%, average win +10.7R vs +13.6R) and sits in up tapes (QQQ above its 200-day: +0.23R vs +0.91R for "any").
3. **His hypothesis: partly right, and the RS reading matters.**
   - **RS still rising cancels an RSI or MACD-histogram divergence at the high.** On Top 20 RS U&R, with a bearish
     RSI/histogram divergence at a 60-day closing high in the last 20 sessions: RS line higher than 20 sessions ago
     → **+0.53R (4,067)**, no penalty at all (no divergence +0.50R); RS line lower than 20 sessions ago → **−0.54R
     (302), 1 of 9 years positive, halves −0.53 / −0.55**. Difference in differences +1.16R (RSI) and +1.37R
     (histogram), month-resampled 5–95% range above zero, both halves positive. Holds on Top 30 RS (+0.94R, +0.83R).
   - **RS above its 10-day EMA cancels a swing-high (pivot) RSI/histogram divergence** on U&R: penalty 0.00R with
     RS above its EMA10, −1.14R below it (Top 20; Top 30 −0.04R vs −0.82R). Neighbours are mixed (RS above EMA21
     +0.47R difference, RS up 10 days −0.10R), so this one is weaker.
   - **RS at new highs does not cancel it.** With the RS line at a 252-day high in the last 10 sessions, the pivot
     divergence penalty stayed (any indicator −0.46R; MACD −0.80R).
   - **Nothing cancels the MACD-line version.** Every RS reading left a penalty on Top 20 RS U&R.
   - **It doesn't carry to breakouts.** On Top 20 RS prior-day-high breaks the RS split didn't hold.
   - **When RS is read matters.** On the day of a divergence at a new high the RS line is almost always still rising,
     so that reading splits nothing; the signal is the RS line turning down between the divergent high and the
     pullback buy (§ G2).
4. **Weak RS and bullish divergence: it depends on which low.** At a lower *swing* low (5-bar pivot), weak RS does
   not cancel it: a bullish divergence helped only on weak-RS names over 20 sessions (§ D), and as an entry (buy the
   first prior-day-high break within 5 sessions, stop at the pivot low) it made about +0.05R, the same as its control,
   with weak RS changing that by at most a tenth of an R. At a **60-day closing low** the reverse holds and supports
   his idea: a MACD-histogram divergence beat its control by 1.6 points over 20 sessions with the RS line above its
   SMA50 and by 0.2 points below it (difference in differences +1.37%, range +0.63..+2.05%, halves +1.81 / +0.91);
   stochastic × RS up over 20 sessions +0.92% (+0.22..+1.69%); RSI × RS above SMA50 +0.63% (+0.04..+1.22%). Those
   strong-RS groups are small (4–7% of the 60-day-low events) and were not tested as trades.
   As a feature, a fresh lower swing low before a Top 20 RS U&R hurts whether or not an indicator diverged.

## Definitions (all ours unless quoted; the owner set none)

| Item | Definition |
|---|---|
| Universe | Radar industry + theme members (~2,300 names, today's lists, so survivorship as in every ledger row), Yahoo daily bars 2016-12 → 2026-12 (`/mnt/project-files/stockbee/cache/bars10y.tar.gz`). Event study: 20-day $ volume ≥ `aps.MIN_DOLLAR_VOL_M`. |
| Indicators | RSI 14 (Wilder); MACD line EMA12 − EMA26; MACD histogram = line − EMA9(line); stochastic %K 14; OBV; and the RS line (close ÷ SPY) as a sixth. |
| `piv` detector (main, W = 5; check W = 3) | Swing high at i: high above the W bars before and ≥ the W bars after; known at d = i + W. Bearish: the newest swing high i is higher than the previous one k, 5 ≤ i − k ≤ 60 sessions, and the indicator at i is below its value at k. Bullish mirror on lows. **Control** = the same higher high (lower low) where that indicator confirmed. |
| `nh` detector (no lag) | d is a 60-session closing high (low); q = the highest (lowest) close in [d − 60, d − 5]; bearish if the indicator at d is under its value at q. 10-session cool-off per stock and side. Control as above. |
| Event outcomes | Excess log return vs SPY at 5/10/20/40 sessions from the close of d; first passage −2 ATR before +2 ATR within 20; a close under the SMA50 within 20; MAE / MFE in ATR. |
| RS readings at d (or the trade's p) | `rs_nh10` RS line at a 252-day high within 10 sessions; `rs_nh0` at a high today; `rs_hh` RS line higher at the new price high than at the old one; `rs_e10` / `rs_e21` / `rs_s50` above its EMA10 / EMA21 / SMA50; `rs_up10` / `rs_up20` above its value 10 / 20 sessions back; RS rating ≥ 90 / ≥ 80; Top 30 by RS. |
| Details that live in the code | Pivots use highs (lows), not closes; only the immediately previous pivot is compared, and if that pair is outside 5–60 sessions there is no event. A tie (indicator equal) counts as confirmed. A run with no down day has RSI 100. nh: a 60-session closing high includes equal closes; the q-window [d − 60, d − 5]; the cool-off counts from events taken. Liquid = `aps.MIN_DOLLAR_VOL_M` = $15M a day (20-day mean of close × volume). ATR = `aps.atr()` (14-session mean true range). Excess return x_h = log(c[d+h]/c[d]) − log(SPY[d+h]/SPY[d]). "Within K" = age p − d ≤ K, so the signal day counts. piv5, piv3 and nh events are separate rows, never de-duplicated. Halves: ≤ 2021 vs ≥ 2022; years out of 9 because of the 260-bar warm-up. Month bootstrap: calendar months resampled with replacement, sums pooled, 1,000 draws, seed 7; for DiD the 2×2 cells are resampled together by month. |
| Trades | `momrank_trades.pkl` (`analyze_momentum_rank.py`): Top 20 / Top 30 RS U&R with the ledger condition (EMA9 and EMA21 rising, stop ≤ 1 ATR, close < 50SMA exit), Top 20 RS prior-day-high breaks (same condition); `triage_trades.pkl`: the rested leg (ledger row 111, check figure **n 522, +3.27R**, reproduced). Features read at the prior close p = j − 1. |
| Feature states | "div": a divergence on that indicator signalled within K sessions of p (K = 10 main, 5/15/20 checked); "confirmed": the same kind of fresh high within K, indicator confirmed, no divergence; "none": no fresh high within K. |
| Bullish entry (section E) | After a piv5 lower-low event: buy the first prior-day-high break within 5 sessions (no low under the pivot low first), fill max(open, prior high); stop the pivot low (main) or the prior-day low; exit `e21a` = first close under EMA21 after a close above it (a bounce starts under its EMA21, so a plain close-under rule would exit at once), `s50a` same with SMA50, `h20` = 20 sessions; slippage 0.02 ATR a side. |

## Results

### A. Bearish divergence events against their control (`report_out.txt` § A)

piv5, liquid names closing above their SMA50 (79,223 events):

| Indicator | Div / control | 20d excess div | control | div − control | 5–95% (months) | 40d diff | Under SMA50 in 20d | Years same sign |
|---|---|---|---|---|---|---|---|---|
| RSI | 23,117 / 56,106 | −0.59% | −0.82% | +0.22% | −0.01..+0.48% | +0.26% | 61% vs 55% | 7/9 |
| MACD line | 20,183 / 59,021 | −0.68% | −0.78% | +0.10% | −0.19..+0.42% | +0.19% | 64% vs 54% | 7/9 |
| MACD histogram | 32,913 / 46,263 | −0.61% | −0.85% | +0.23% | −0.03..+0.48% | +0.24% | 59% vs 55% | 8/9 |
| Stochastic | 31,414 / 47,806 | −0.73% | −0.77% | +0.04% | −0.18..+0.24% | +0.08% | 57% vs 56% | 6/9 |
| OBV | 15,770 / 63,453 | −0.72% | −0.76% | +0.04% | −0.19..+0.27% | −0.00% | 63% vs 55% | 5/9 |

(Mean excess log returns are below zero for every group: single-stock log returns carry volatility drag against SPY.
Compare rows with their control, not with zero.) piv3 and the nh detector read the same way. The exception is the
**Top 30 RS names at a 60-day closing high (nh)**: RSI divergence −1.11% vs −0.04% (−1.07%, 5–95% −2.38..+0.24%,
halves −1.04 / −1.18, 6/9 years), MACD −0.98%, OBV −1.00% (n div ~1,400–2,800). That is the event-level version of
finding 2.

**Dose (RSI points of divergence, § A2):** no slope; 0–5 points −0.61%, 10–20 points −0.51%, confirmed by 5–10
points −0.99%. Classic first peak RSI ≥ 70 diverging −0.52% vs ≥ 70 confirmed −0.82%.

### B. Bullish divergence events (§ B)

piv5, every liquid name: RSI +0.36% (5–95% +0.01..+0.73%), MACD +0.40%, histogram +0.15%, stochastic +0.24%, OBV
0.00% over 20 sessions vs the control. In uptrends (close > SMA50) none hold, and stochastic turns negative
(−0.39%, 8/9 years).

### C. RS and the bearish events (§ C)

On the event level the RS split moved the 20-day difference by only a few tenths of a percent, mostly inside the
month-resampled range: no reading reliably cancelled a penalty, because there was no penalty to cancel. Several
readings pointed against his hypothesis: an OBV divergence with the RS line at a new high did worse (difference in
differences −1.01%, range −1.51..−0.51%); a MACD swing-high divergence with the RS line up over 20 sessions −0.50%
(−0.86..−0.13%, both halves negative); an RS-line divergence with the RS line up over 10 sessions −0.39%.

### D. RS and the bullish events (§ D)

Every liquid name, piv5. A bullish divergence helped only where RS was weak: RSI with the RS line down over 20
sessions +0.53% vs its control, with it up +0.04% (difference in differences −0.49%, range −0.88..−0.06%); RS line
under its SMA50 +0.46% vs +0.01%; MACD with the RS line at a new high −2.09% vs its control (−2.53%, −4.07..−1.16%).
That is the opposite of "weak RS cancels bullish divergence": a bullish divergence reads as a bounce in a laggard,
and a leader's lower low with a higher MACD low was a worse sign than one where MACD confirmed it. § E tests it as
trades.

### E. Bullish divergence as an entry (§ E)

| Cut (e21a exit, pivot stop, median stop 2.2 ATR) | RSI div | control | MACD div | control |
|---|---|---|---|---|
| Liquid, any trend | +0.06R (18,388) | +0.04R (59,442) | +0.06R (16,446) | +0.05R (61,258) |
| Close > SMA50 (pullback) | +0.00R | +0.02R | +0.01R | +0.01R |
| RS rating ≥ 80 | +0.09R | +0.04R | +0.10R | +0.04R |

Prior-day-low stop, 50-day exit and a 20-session hold read the same. No edge either way. With weak RS (RS line
under its SMA50 / EMA21, down over 10 or 20 sessions) the divergence beat its control by −0.02R to +0.14R, with strong
RS by about 0 (difference in differences +0.00R to −0.13R): at swing lows, weak RS does not cancel a bullish
divergence. Only the 5-bar swing-low detector was traded; the 60-day-low events (§ D) were not.

### F. Divergence as a feature on our trades (§ F, F2–F5)

Top 20 RS U&R (base +0.48R, 6,332), piv5, K = 10:

| Indicator | Divergence | Confirmed fresh high | No fresh high |
|---|---|---|---|
| RSI | +0.23R (1,112) | +0.54R (1,886) | +0.54R (3,334) |
| MACD line | **−0.07R (961)** | +0.66R (2,037) | +0.54R |
| MACD histogram | +0.18R (1,047) | +0.56R (1,951) | +0.54R |
| Stochastic | +0.25R (1,307) | +0.56R (1,691) | +0.54R |
| OBV | −0.13R (552) | +0.55R (2,446) | +0.54R |
| RS line | −0.05R (298) | +0.48R (2,700) | +0.54R |
| Any of the six | +0.12R (2,004) | +1.04R (994: at least one confirmed, none diverged) | +0.54R |

- **Robustness (F2):** MACD, divergence trades vs the base: −0.55R; halves −0.25 / −0.78; odd/even −0.66 / −0.46;
  with each year left out −0.32 (2025 out, the cautious read) to −0.67; month bootstrap 5–95% −1.01..−0.09 (2% of resamples above the base);
  dropping the top 1/3/5 stocks −0.65 / −0.76 / −0.88. Row 164 itself without its top 1/3/5 stocks: −0.20 / −0.39 /
  −0.53R; row 165 (MACD confirmed): +0.35 / +0.13 / +0.01R, so the confirmed side's lead rests partly on a few
  stocks, but the gap stays about half an R.
- **Shape (§ L, rule 11):** row 164: median stop 0.45 ATR (2.3%), 87% end at the stop, 12% on the 50-day close,
  median hold 2 sessions, 10R+ winners held a median 80; row 165 the same stops and exits, winners 76 sessions. "Any": −0.36R, but without 2020 only −0.14R (Top 30: +0.02R),
  so the "any" version leans on 2020; the MACD version does not (−0.43R without 2020).
- **Age (F3):** the penalty sits 4–10 sessions after the signal (any: 0–3 +0.48R, 4–6 −0.16R, 7–10 −0.03R, 11–20
  +0.63R, 21–40 +1.19R). MACD rises steadily with age: +0.03 / −0.25 / −0.02 / +0.40 / +0.53 / +0.68R.
- **Stops ≥ 0.1 ATR:** MACD +0.03R vs +0.65R, so it doesn't rest on tiny stops.
- **Strata (F4):** both RS rank bands (1–10 +0.20 vs +1.03; 11+ +0.05 vs +0.29), all three EMA21-extension terciles;
  only above QQQ's 200-day (below it, both ~−0.2R).
- **Neighbours (F5):** divergence below confirmed in every window tried on Top 20 and Top 30 (piv5 and piv3, K 5 /
  10 / 15 / 20). Against "no fresh high" it is below for piv5 and level for piv3. **The rested leg flips**: piv5
  MACD −0.55R (33 trades) but piv3 +4.47R (88), and that +4.47R falls to +1.07 / −0.21 / −0.85R without its top
  1 / 3 / 5 stocks, so the rested-leg cell is too thin to read either way. Prior-day-high breaks: no difference in any window.
- **Winners vs losers (H, pattern 17):** a MACD piv5 divergence within 20 sessions sat before 21.8% of the 10R+
  winners and 27.0% of the stop-outs (all trades 26.8%); on the rested leg 2.6% vs 12.8%.

### G. His hypothesis on the trades (§ G)

`pen` = R(divergence) − R(no divergence) inside an RS state; DiD = pen(true) − pen(false). Ledger rows 168/169 use
RSI **or** histogram (their union); the table below shows each indicator alone. **Multiple comparisons:** of 253
cells in § G, about 12% have a 5–95% range clear of zero, against ~10% by chance (methodology review); the RSI and
histogram × RS-up-20-sessions cells are the strongest because both halves agree and both lists agree, but the table
as a whole is close to what chance gives.

| Top 20 RS U&R, bearish divergence | RS reading | RS true: div / no div | RS false: div / no div | DiD (5–95%) | Halves |
|---|---|---|---|---|---|
| RSI at a 60-day high, K 20 | RS line up 20d | +0.54 / +0.50 | **−0.51 / +0.60** | +1.16 (+0.36..+2.06) | +1.12 / +1.21 |
| Histogram at a 60-day high, K 20 | RS line up 20d | +0.56 / +0.48 | **−0.65 / +0.64** | +1.37 (+0.51..+2.28) | +1.36 / +1.44 |
| Histogram at a 60-day high, K 20 | RS above EMA21 | +0.53 / +0.47 | −0.37 / +0.77 | +1.19 (+0.41..+1.97) | +1.41 / +1.04 |
| MACD at a 60-day high, K 20 | RS line up 20d | +0.56 / +0.46 | −0.21 / +0.34 | +0.66 (−0.22..+1.48) | +0.36 / +0.92 |
| RSI at a swing high, K 10 | RS above EMA10 | +0.44 / +0.44 | −0.34 / +0.80 | +1.14 (+0.49..+1.81) | +0.70 / +1.44 |
| Any at a swing high, K 10 | RS at a new high (10d) | +0.27 / +0.73 | −0.20 / +0.51 | +0.24 (−0.48..+1.15) | −0.72 / +0.98 |
| MACD at a swing high, K 10 | RS at a new high (10d) | −0.09 / +0.71 | −0.01 / +0.35 | −0.43 (−1.69..+0.72) | −1.61 / +0.66 |

**RS read on the divergence day instead (§ G2).** The hypothesis as he worded it is about RS at the time of the
divergence. At a 60-day closing high the RS line is almost always rising and above its averages (110 of 4,138 Top 20
RSI cases had it down over 20 sessions), so that reading can't split anything. What carries the result is the RS line
turning down **between the divergent high and the pullback buy**. At swing highs, RS above its EMA21 on the
divergence day split histogram divergences on Top 20 (+0.31R vs −0.40R) but not on Top 30 (+0.07R vs +0.54R).

Top 30 RS: RSI at the high × RS up 20d +0.94R (+0.23..+1.63), histogram +0.83R (+0.09..+1.59), RSI swing × RS above
EMA10 +0.79R (+0.25..+1.35). Prior-day-high breaks: no reading holds (RSI at the high × RS up 20d −0.33R).
Rested leg: groups of 10–60 trades; the swing-high RSI/histogram × RS above EMA10 split points the same way (+3.7R)
but every other cell is too small to read.

**What "RS still rising" adds, in plain words:** when price makes a new high with less momentum than the last one,
a stock whose line against SPY is still climbing keeps working (+0.53R, the list's normal), and one whose line has
turned down over 20 sessions stops working (−0.54R). Either piece alone is fine: RS line down with no divergence
+0.60R; divergence with RS up +0.53R.

### A3. The full harness on the events (methodology review, `report_out.txt` § A3)

Owner, 2026-12-22: "What does predict mean? ... Was there the full evals run on it?" It wasn't: the first pass
read only the mean log excess return. § A3 adds pillar 1 percentiles on the 20-session simple return vs SPY, pillar 2
(MAE / MFE medians, E-ratio, time to MFE), pillar 3 (+2/−1 and +3/−1 ATR races), **path outcomes** (`path()`: a high
above the new price high within `PATH_K` = 20 sessions; the deepest low before it, as a 10%+ pullback flag and in
ATR), a **matched control** (`cem_diff`: coarsened exact matching on year × quintile of the move between the two
points × RS rating band × ATR% tercile, plus the first-point indicator quintile for RSI and stochastic; strata need 3+
in each group; month-clustered SE), a Newey–West t (lag 19) of the daily divergence − control series, quintiles of RSI
divergence size and a monthly rank IC.

Bearish swing-high (piv5) events, liquid & close > SMA50, matched divergence − control (SE):

| Indicator | 20d return vs SPY | New high within 20 | 10% pullback first | Pullback depth | NW t |
|---|---|---|---|---|---|
| RSI | +0.19 (0.24) | +1.7 pts (1.1) | −1.4 pts (0.8) | +0.16 ATR | +1.35 |
| MACD line | +0.11 (0.21) | **−4.6 pts (1.0)** | **+4.2 pts (0.8)** | **−0.27 ATR** | +0.76 |
| MACD histogram | +0.15 (0.18) | **−4.9 pts (0.8)** | **+5.8 pts (0.8)** | **−0.36 ATR** | +0.58 |
| Stochastic | −0.05 (0.22) | −1.8 pts (1.2) | +0.9 pts (0.8) | −0.06 ATR | −0.59 |
| OBV | −0.06 (0.17) | +0.7 pts (0.8) | +0.1 pts (0.9) | +0.08 ATR | +0.47 |
| RS line | +0.14 (0.28) | −1.3 pts (1.1) | +1.9 pts (1.0) | −0.09 ATR | −0.55 |

> **Correction (2026-12-23): the bold MACD rows compare unlike highs.** Only RSI and stochastic were matched on the first
> peak's level. Matched alike, MACD line: new high +0.2, 10% pullback −1.4. Histogram: −5.6 / +5.1 on level, 0.0 / +1.0 matched on
> distance below the high, −2.2 / −0.1 on both: weakened, not gone. No standard errors were run. The bullish MACD figures below use the same unlike match. Output `divergence/level_out.txt`.

Unmatched, the groups look alike (61% vs 60% take out the high) because the divergence highs are smaller second
pushes after stronger first legs (median second push +2.4% vs +7.3%, first-peak RSI 70 vs 58: methodology review).
Percentiles, E-ratio (1.01–1.06), time to MFE (11 sessions) and the ATR races are the same for both groups. RSI
dose: new-high odds 62 / 63 / 62 / 60 / 58% and 10% pullbacks 39 / 40 / 41 / 43 / 47% from the smallest to the
largest fifth; monthly rank IC with the return +0.004. At 60-day closing highs (nh) only stochastic shows a path
effect (−5.5 / +6.0 pts). Top 30 RS: SEs of 3–8 points, too few events. Bullish swing lows mirror it (MACD: −5.4 pts
odds of breaking the low within 20, +6.7 pts odds of a 10% bounce first; return +0.48, SE 0.38).

### X. As a sell signal on open trades (`exits` subcommand, `knowledge/divergence/exits_out.txt`)

Top 20 RS U&R (6,332 trades, base +0.48R): on the first bearish divergence after entry and before the trade's own
exit, either sell at that close or move the stop to that day's low. Control: the same on a higher high the indicator
confirmed.

| Signal | Trades hit | Sell | Stop to the day's low |
|---|---|---|---|
| MACD line, swing high | 859 | +0.35R | +0.47R |
| MACD histogram, swing high | 964 | +0.27R | +0.47R |
| RSI, swing high | 994 | +0.27R | +0.41R |
| RS line, swing high | 310 | +0.49R | +0.50R |
| RSI, 60-day high | 1,302 | +0.09R | +0.22R |
| Control: MACD confirmed a swing high | 1,285 | +0.03R | +0.24R |

No rule beat holding by more than 0.02R: the RS-line divergence tied it (+0.49R / +0.50R vs +0.48R, 310 trades
hit), every other one lost. Selling on a divergence costs less than selling on a confirmed high. Top 30 RS (base +0.38R) reads the same (MACD sell +0.24R, stop +0.34R; RS line +0.39R / +0.38R). Ledger rows 172–174.

## What was run that didn't make the headline

piv3 for events and trades; K 5/15/20; all six indicators per section; three RS-rating cuts and Top 30 membership;
the prior-day-low stop, 50-day and 20-session exits for bullish entries; stop ≥ 0.1 ATR; strata by rank, tape,
extension and year. Everything is in `report_out.txt`.

## Gaps

- **Finding 2 leans on a few big winners in the control:** four AXTI trades (115R to 188R) supply about 0.30R of the
  confirmed group's +0.66R; without 2025, Top 20 reads +0.03R v +0.22R (review rerun, 2026-12-23, not in a committed script).

- Breakouts (prior-day-high) were tested only on Top 20 RS with the ledger condition; the rested-leg breakout line
  (row 145) and the radar Top 30 list (row 156) are not in the trade tables used here.
- MACD settings (12/26/9) and RSI length (14) were not varied; the swing window and K were.
- Bearish divergence as an **exit** was tested only as sell-all and stop-to-day's-low (§ X); strings and a 21EMA exit are in
  `divergence-followup-2026-12.md`.
- The rested-leg trade table (`triage_trades.pkl`) has no exit reason, so rows 170–171 carry no exit mix.
- F2's "rand halves +0.00" on every divergence row is a share: the rule never beat its base in both halves of any
  random month split (consistent with a rule that lowers R), not a missing value.
- Power (methodology review): across the universe a 20-day effect of ~0.4 points would have shown at 80% power;
  in Top 30 RS only a gap above ~2 points would show.
- Survivorship pushes toward a null here: today's member lists drop the tops that became collapses.
- The RS × divergence groups with RS falling are small (266–454 trades over 10 years on Top 20 / Top 30).
- Prior-day-low stops in § E: an outside bar on the entry day is booked as a stop (−1R), since a daily bar can't
  order the two. Trades still open when the data ends are booked at the last close.
- § E got pillar 1 only (no MFE/MAE, races, entry cuts or robustness_cuts).
- Pattern 17 (c)–(e), stacking divergence with the existing features, was not run; nothing passed alone strongly
  enough on every list to stack.
- No top-N curve (only Top 20 and Top 30) and no tape split beyond QQQ's 200-day.
- Why the rested leg flips between 5-bar and 3-bar swings is our reading, not tested: a 3-bar swing marks small
  wiggles inside the rest itself, where MACD is naturally falling, while a 5-bar swing marks the top of the leg.
- Why "any indicator" leans on 2020: the no-divergence trades held the post-March 2020 leaders' biggest runs
  (+4.29R vs +1.08R that year); our reading of the year table in § F4.

## App display (working agreement rule 15)

**Level: Lab only. Nothing on the trading screens.** Our call; the bar's thresholds are ours too.

| Candidate | Floors | Checklist | Verdict |
|---|---|---|---|
| MACD-line divergence at a swing high within 10 sessions, on Top 20/30 RS pullback buys | Partial: both halves negative, month resampling clear of zero, but four AXTI trades supply 0.30R of the control (see Gaps) | Mixed: steady with age (pass); every window below "confirmed" on Top 20/30 (pass) but level with "no fresh high" for piv3 (fail); most years (pass); more than one list (pass) but the rested leg flips sign with the window and breakouts show nothing (fail) | Lab. A marker that turns positive on the rested leg with one notch of the window is the Thaddeus Young case. |
| RSI / histogram divergence at a 60-day high **with the RS line down over 20 sessions**, on Top 20/30 RS pullback buys | Pass: halves −0.53 / −0.55, 1/9 years positive, DiD range clear of zero, without the top 1 / 3 / 5 stocks −0.62 / −0.74 / −0.83R | Mixed: holds on two lists (pass); neighbouring RS readings keep the sign on average but RSI × EMA21 and × EMA10 have a negative first half and RSI × SMA50 rests on 22 trades (partial); the pieces don't point the same way alone (RS down alone and divergence alone are both fine: fail); breakouts don't hold (fail); no dose curve of the RS slope yet (not run) | Lab. Rare (about 30 trades a year on Top 20). Closest to more than a fact line; SPRINT **DIVERGENCE-RS-CARD** names the dose test that would decide it. |
| Divergence on its own (any indicator, any list) | Fails the noise floor | — | Off the app. |

## Rerun

```bash
tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp            # -> /tmp/bars10y
python3 scripts/analyze_divergence.py build --bars-cache /tmp/bars10y --out /tmp/div    # ~5 min on 4 cores
python3 scripts/analyze_divergence.py report --in /tmp/div \
    --momrank /mnt/project-files/stockbee/momrank/momrank_trades.pkl \
    --triage /mnt/project-files/stockbee/momrank/triage_trades.pkl \
    --json knowledge/divergence/results.json > knowledge/divergence/report_out.txt     # ~3 min
python3 scripts/analyze_divergence.py exits --bars-cache /tmp/bars10y --in /tmp/div \
    --momrank /mnt/project-files/stockbee/momrank/momrank_trades.pkl \
    --out-txt knowledge/divergence/exits_out.txt                                       # ~6 min
```

The trade pickles come from `scripts/analyze_momentum_rank.py` and `scripts/analyze_momentum_rank_triage.py` (their
docstrings; copies at `/mnt/project-files/stockbee/momrank/`). **Check figures:** the rested-leg base row reads
n 522, +3.27R (ledger row 111); § A piv5 liquid & close>SMA50 RSI reads 23,117 divergences, +0.22%; ledger row 164
reads n 961, −0.07R.

First-peak-level check: `python3 scripts/analyze_divergence_level.py --in /tmp/div --bars-cache /tmp/bars10y` (check figure: MACD
line -4.6 → +0.2). Rows 172–174 come from the `exits` command above.

## Who ran what

Built and run by the thread session (Claude, Opus 5.5) on 2026-12-22. Three fresh-context subagents (same model,
no effort setting): a code reviewer on the PR (no look-ahead bug; 12 items fixed); a cold replicator that followed
only this doc and the Rerun block in fresh folders and got a byte-identical report; a methodology reviewer that
challenged "predicts nothing" and ran its own path check on `events.pkl` (MACD-histogram matched: −4.6 pts new high,
+6.6 pts 10% pullback). The main loop then built § A3 and § X in the script and reran them; the harness numbers in
§ A3 are the script's, not the reviewer's (they agree within a point). The "second push +2.4% vs +7.3%, first-peak
RSI 70 vs 58" balance figures are the reviewer's.
