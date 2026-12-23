# Top RS lab, round 3 (2026-12-17): Webster FTD states, throttles, first pullbacks, one checklist

Owner asks (2026-12-17):
- Test Mike Webster's FTD rules: states, the line in the sand, bullish posture.
- Combine them with size cuts after a run of stops.
- Check whether each split is monotonic.
- Put every split and cut together and make the result clear.
- Try first pullbacks to the 21/9EMA, and 9EMA tightness.
- Give the full EV notes for every experiment.

The rows are in `knowledge/setup-ledger.md` (rows 44–63). Scripts and outputs are in `knowledge/picks-sources/` (`lab.py`, `evlib.py`, `mono.py`, `web_an.py`, `web2.py`, `throttle.py`, `pullback.py`, `combo.py`, each with an `*_out.txt` and/or CSV).

**Base unless stated.** Every result below uses the same base rule:
- **List:** Top 20 RS (prior session's RS rating, after the list's pre-filters).
- **Entry:** U&R (prior low, 9/10/21EMA or 50SMA).
- **Trend:** 9EMA and 21EMA both rising.
- **Stop:** ≤ 1 ATR.
- **Exit:** first close under the 50SMA.
- **Costs and time:** 0.02 ATR slippage per side, 2017–2026.
- **Markets:** "any" = every session (10,799 trades, +0.39R). "both" = my_up AND up-or-FTD (6,110 trades, +0.61R).

> **Price rows are hindsight (found 2026-12-23):** Yahoo divides old prices by later splits, so later winners look cheap. Don't quote them; see `feature-library.md` § Traps.

## Headline

1. **The six-point checklist** is the clearest result. Each trade scores one point for each of six facts:
   - RS rating ≥ 98;
   - $ volume ≥ $175M a day;
   - ADR ≥ 3%;
   - stop ≥ 1% of price;
   - close ≥ 0.45 ATR above the 21EMA (or a first pullback to the 21EMA);
   - not crowded (≤ 2 list names in its industry) and not stale (fewer than 17 of the last 20 days on the list).

   R per trade rises with the score in both halves:

   | Score | Trades ("both") | R/trade | Halves | Win % | Avg win | Avg loss |
   |---|---|---|---|---|---|---|
   | 2 | 209 | −1.00 | −0.64 / −1.54 | 6.2 | 6.5 | −1.50 |
   | 3 | 935 | −0.70 | −0.71 / −0.68 | 6.0 | 7.6 | −1.23 |
   | 4 | 2,032 | −0.25 | −0.17 / −0.34 | 9.4 | 8.9 | −1.19 |
   | 5 | 2,041 | **+1.12** | +1.92 / +0.63 | 12.6 | 17.1 | −1.19 |
   | 6 | 860 | **+3.31** | +7.48 / +1.28 | 18.4 | 23.3 | −1.19 |

   In any market the same ladder holds: 3 → −0.36, 4 → −0.15, 5 → +0.87, 6 → +2.19. At 4 the halves are −0.17 / −0.14, and every half is positive at 5 and 6.

   Caveats:
   - The cutoffs were read off these same 10 years.
   - 2020 carries much of score 6: +14.3R on 152 trades.
   - 2018, 2021, 2022 and 2026 stay negative at score ≥ 5. The checklist ranks trades inside a year; it doesn't fix a bad year.
2. **Webster's FTD states do not beat our current market rule.** As a gate, "index up or FTD confirmed" (SPY or QQQ) makes +0.35R against +0.61R for "both". The one useful state is **FTD in trouble**: a close under the most recent FTD's low while the rally low holds.
   - Trades taken while both indices were in trouble lost money. With the line set by the first FTD only: −0.42R on 326 trades, 1 of 6 years positive. With no volume check as well: −0.74R on 259 trades.
   - Skipping only those days lifts R/trade a little, and the gain fits Webster's "back away".
3. **Selling everything when the market turns cuts the winners.** Exiting at the close when the indices leave "up/FTD" (or on a Webby bear stage) takes "both" from +0.61R to +0.13–0.29R. The average winner falls from 15R to 6–9R. Keep exits at the stock level.
4. **Throttles trade return for drawdown. None of them adds total R (R per unit risked goes up).**
   - "N stops in a row" is useless here. With an 11% win rate, 5–10 stops in a row is normal, so the cut is on 74–86% of the time.
   - The rolling rule works better. "If the last 100 closed trades average below 0R, halve size" keeps 89% of total R (3,298 vs 3,725R) and cuts the max drawdown 46% (1,014 vs 1,881R). Return per unit of drawdown goes from 2.0 to 3.3. "Skip entirely" goes to 5.7, but keeps only 77% of total R.
5. **The first pullback to the 21EMA is a real setup. The 9EMA's first touch is not.**
   - U&R of the 21EMA on the first touch after the stock ran 3+ ATR above it in the last 20 sessions: **+1.44R** in any market (235 trades; halves +1.95 / +0.97; win 16.6%). Later touches make +0.31R.
   - After a 2+ ATR run: first touch +0.80R (447 trades; +0.88 / +0.74), later touches +0.19R.
   - On the 9EMA it's the other way round: later touches beat the first.
- In the "both" market the 3+ ATR first touch is +1.48R on 134 trades, but its 2022–26 half is −0.47. The setup holds up in any market, but not as a second filter on top of "both".
6. **Monotonicity.**
   - RS rating improves at every step from 96 up: 96 −0.11, 97 −0.23, 98 +0.65, 99 +1.59 ("both"). Rank on the list does too: ranks 1–3 +1.45, 4–6 +1.28, 7–10 +0.79, 11–14 +0.56, 15–17 −0.19.
   - $ volume is a step, not a slope: everything under $175M a day is about 0R, everything above is +1.3 to +2.7R.
   - ADR under 3% loses (−0.78R, 0 of 8 years positive). ADR of 10%+ makes +2.32R.
   - A stop under 1% of price loses (−0.65R). A close within 0.45 ATR of the 21EMA loses (−0.17 to −0.57R).
   - 9EMA tightness and the 5-day range are not monotonic.

## 1. Webster FTD state machine

The spec is the owner's file of Webster's WRO #97 rules, implemented as `webster()` in `lab.py`. It runs on SPY and QQQ daily bars, and the state is read at the session before entry.

**States**
- **up:** no correction is being tracked.
- **out** (seeking a bottom): entered when the close is under both the 21EMA and the 50SMA. Variant `w_dd`: 8% off the 252-session closing high.
- **rally:** a rally attempt. Day 1 is an up close, or a "pink" day (a down close in the upper half of the range). Rally low = the cycle low. An intraday low under the rally low resets to out.
- **ftd:** day 4 or later, close up ≥ 1.0% (variant `w_125`: 1.25%), on higher volume than the prior day (variant `w_novol`: no volume check). The line in the sand is that day's low (variant `w_true`: min(low, prior close)).
- **trouble:** a close under the line in the sand while the rally low holds. A later qualifying day from trouble is a new FTD. With `update` on (the default), any later qualifying day moves the line up; `w_noupd` keeps the first FTD's line.
- A new 252-session closing high ends the cycle (→ up).

**How often each state occurs (SPY / QQQ, default variant)**
- SPY: 98 FTDs in 10 years. Share of sessions: up 36%, rally 26%, ftd 19%, trouble 15%, out 4%.
- QQQ: 125 FTDs. Share of sessions: up 44%, ftd 25%, rally 15%, trouble 12%, out 5%.
- With the line kept at the first FTD's low (`w_noupd`), trouble is rare: 4% of SPY sessions, 5% of QQQ.

**Gate results.** All rows: U&R + 9/21 rising + stop ≤ 1 ATR, close < 50SMA exit. Full table: `web_an_out.txt`, `web2_out.txt`.

| Market gate | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | Halves | Years + |
|---|---|---|---|---|---|---|---|---|
| any (no gate) | 10,799 | +0.39 | 12.3 | 11.7 | −1.20 | 3.4% | +0.56 / +0.27 | 5/9 |
| old both (my_up AND up-or-FTD) | 6,110 | **+0.61** | 11.1 | 15.2 | −1.21 | 3.9% | +1.05 / +0.23 | 5/9 |
| Webster up or ftd, SPY or QQQ | 7,255 | +0.35 | 11.0 | 13.0 | −1.21 | 3.6% | +0.73 / +0.06 | 5/9 |
| Webster ftd only, SPY or QQQ | 3,566 | +0.58 | 12.0 | 13.8 | −1.22 | 4.4% | +1.09 / +0.29 | 6/9 |
| Webster trouble, both indices | 982 | +0.04 | 8.9 | 11.9 | −1.11 | 2.0% | +1.07 / −0.78 | 3/7 |
| Webster trouble both, first-FTD line | 326 | **−0.42** | 7.4 | 7.8 | −1.07 | 0.3% | −0.15 / −0.87 | 1/6 |
| Webster trouble both, first-FTD line, no volume | 259 | **−0.74** | 8.9 | 3.3 | −1.14 | 0.8% | −1.09 / −0.52 | 1/7 |
| Webster out or rally, both indices | 2,084 | +0.82 | 18.6 | 9.7 | −1.20 | 4.2% | −0.04 / +1.51 | 5/9 |
| old both AND not trouble in either (first-FTD line) | 5,977 | +0.64 | 11.1 | 15.4 | −1.21 | 4.0% | +1.11 / +0.25 | 5/9 |
| Webby 21EMA bullish stage 3, SPY or QQQ | 4,781 | +0.78 | 12.5 | 14.6 | −1.20 | 4.4% | +1.15 / +0.37 | 5/9 |
| Webby 21EMA bullish stage ≥ 2, both indices | 5,422 | +0.63 | 11.5 | 14.8 | −1.21 | 4.1% | +0.92 / +0.36 | 5/9 |

How to read it:
- **Webster's bullish posture is not where Top RS U&Rs pay.** "Out or rally in both indices" (the bottoming phase) made +0.82R, with the best win rate of any gate (18.6%). The money came from 2023 (+4.26), 2024 (+2.64) and 2025 (+3.50): leaders that turned up before the indices did.
- **The trouble state is the one Webster rule that separates.** Taking no new trades when both indices are in trouble matches his "back away from FTD buys".
- **The Webby 21EMA checklist at stage 3** (3 days in a row with the low above the 21EMA and an up close) is a slightly better gate than "both" in any market. It is about equal to "both" when stacked with it.

**Exit overlays** (on "both" trades; sell at the close when the market turns):

| Overlay | R/trade | Win % | Avg win | 10R+ | Halves |
|---|---|---|---|---|---|
| none (close < 50SMA) | +0.61 | 11.1 | 15.2 | 3.9% | +1.05 / +0.23 |
| neither index up/ftd (default) | +0.13 | 17.2 | 6.5 | 3.0% | +0.34 / −0.04 |
| QQQ leaves up/ftd | +0.13 | 19.5 | 5.6 | 2.7% | +0.28 / +0.01 |
| first-FTD line, neither index | +0.26 | 14.0 | 9.2 | 3.6% | +0.75 / −0.15 |
| QQQ Webby 21 bear stage ≥ 2 | +0.26 | 17.9 | 7.0 | 3.3% | +0.78 / −0.17 |
| QQQ close < 50SMA | +0.29 | 16.2 | 7.9 | 3.4% | +0.62 / +0.02 |

Each overlay raises the win rate and roughly halves the average winner. The stock's own close under its 50SMA is the better exit.

**Today (Dec 16, fresh Yahoo bars):**
- QQQ: the Nov 30 FTD went into trouble (Dec 11–15). **Dec 16 is a new FTD from trouble**; the rally low holds. Recent QQQ FTDs: Sep 17, Nov 11, Nov 30, Dec 16.
- SPY: day 17 of a rally attempt with no qualifying FTD on higher volume. With no volume check, Dec 16 is an SPY FTD too.
- Webby checklist: both indices are at bear stage 2 under the 21EMA and bear stage 3 under the 50SMA.

## 2. Throttles (cutting size after losses)

`throttle.py` sets each trade's size at entry from trades that closed before its entry day, in exit order. Max drawdown is measured on the realised R curve. All rows are on "both"; "any" is in `throttle_out.txt`.

| Rule | Total R | R/unit | Max DD (R) | Total ÷ DD | Time reduced |
|---|---|---|---|---|---|
| size 1 always | 3,725 | +0.61 | 1,881 | 2.0 | 0% |
| 10 stops in a row → 0 until a 0.5R+ win | 1,424 | +0.90 | 348 | 4.1 | 74% |
| 40 stops in a row → 0.5 | 3,236 | +0.66 | 1,441 | 2.2 | 39% |
| last 50 closed avg < 0 → 0.5 | 2,835 | +0.71 | 1,069 | 2.7 | 70% |
| last 50 closed avg < 0 → 0 | 1,946 | +1.04 | 365 | 5.3 | 70% |
| **last 100 closed avg < 0 → 0.5** | **3,298** | **+0.79** | **1,014** | **3.3** | 63% |
| last 100 closed avg < 0 → 0 | 2,870 | +1.28 | 503 | 5.7 | 63% |
| equity under its 100-trade average → 0.5 | 2,892 | +0.72 | 1,021 | 2.8 | 68% |
| Webster trouble (both indices) → 0 | 3,725 | +0.61 | 1,881 | 2.0 | 0% ("both" never overlaps trouble-both) |

What this shows:
- Losing years still lose under the half-size rules (2018, 2021, 2022), only less. At zero size, 2022 goes to 0.
- The R curve is lumpy because the big winners take months to close. A rule that waits for wins to close stays "reduced" long after the market has turned (63–74% of the time for the rolling rules).
- In any market the rolling rules don't help: last 100 → 0 has total ÷ DD 1.0 against 2.1 at size 1. The throttle only works stacked on the "both" market rule.
- Total R here adds every trade at 1R. A real account takes only some of them, so read the drawdowns as relative, not as dollars.

## 3. First pullbacks and 9EMA tightness (`pullback.py`)

Rows are in any market. "Peak ext" = the highest close above the line, in ATR, over the 20 sessions before entry. "First touch" = no low at or under the line between that peak and the entry day.

| Setup | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | Halves | Years + |
|---|---|---|---|---|---|---|---|---|
| U&R 21EMA, trend, stop ≤ 1 ATR (every touch) | 1,439 | +0.22 | 12.7 | 10.3 | −1.25 | 2.4% | +0.21 / +0.22 | 5/9 |
| … first touch after a 2+ ATR run (no stop cap) | 447 | +0.80 | 15.7 | 11.8 | −1.24 | 2.9% | +0.88 / +0.74 | 5/9 |
| … first touch after a 2+ ATR run, stop ≤ 1 ATR | 364 | +0.90 | 12.6 | 16.1 | −1.30 | 3.0% | +0.95 / +0.87 | 5/9 |
| … **first touch after a 3+ ATR run** (no stop cap) | 235 | **+1.44** | 16.6 | 15.0 | −1.25 | 3.8% | +1.95 / +0.97 | 4/9 |
| … later touch after a 3+ ATR run (no stop cap) | 328 | +0.31 | 15.5 | 9.0 | −1.29 | 3.0% | +0.03 / +0.56 | 3/9 |
| U&R 9EMA, trend, stop ≤ 1 ATR (every touch) | 2,928 | +0.54 | 11.9 | 13.3 | −1.19 | 3.7% | +0.96 / +0.21 | 5/9 |
| … first touch after a 2+ ATR run (no stop cap) | 159 | +0.69 | 17.0 | 9.8 | −1.17 | 4.4% | +1.47 / +0.10 | 5/9 |
| … later touch after a 2+ ATR run (no stop cap) | 1,201 | +1.01 | 15.5 | 12.7 | −1.14 | 4.5% | +1.46 / +0.65 | 6/9 |

**9EMA tightness** (best rule, prior close vs the 9EMA in ATR), in "both":

| Distance above 9EMA | R/trade |
|---|---|
| under the 9EMA | +0.48 |
| 0–0.3 ATR | +0.35 |
| 0.3–0.6 ATR | **+1.40** (halves +1.82 / +0.99) |
| 0.6–1 ATR | +0.23 |
| over 1 ATR | +0.60 |

There is a bump at 0.3–0.6 ATR, but no slope. The 5-day range shows the same: under 1.25 ATR makes +1.26R but the bins after it zig-zag. Neither works as a sizing scale; at most a note.

## 4. Monotonicity (`mono_out.txt`, "both" market)

| Feature | Bins → R/trade | Shape |
|---|---|---|
| RS rating | 96: −0.11 · 97: −0.23 · 98: +0.65 · 99: +1.59 | rises from 97 up |
| Rank on the Top 20 | 1–3: +1.45 · 4–6: +1.28 · 7–10: +0.79 · 11–14: +0.56 · 15–17: −0.19 · 18–20: +0.18 | falls steadily with rank |
| $ volume/day | < $50M: +0.02 · 50–75: −0.04 · 75–100: −0.24 · 100–125: +0.02 · 125–175: +0.13 · 175–250: +2.73 · 250–400: +2.17 · 400–700: +1.28 · 700–1,500: +2.09 · 1,500+: +1.47 | step at $175M |
| ADR % | < 3: −0.78 · 3–4: +0.44 · 4–5: −0.13 · 5–6: +0.60 · 6–7: +0.99 · 7–8: +0.49 · 8–10: +1.10 · 10+: +2.32 | rises roughly; under 3% is a floor |
| 20-day return % | < 0: −0.17 · 0–5: −0.19 · 5–10: −0.01 · 10–15: +1.24 · 15–20: +0.50 · 20–30: +0.19 · 30–45: +0.19 · 45+: +3.29 | U-shape: 10–15% and 45%+ are best |
| 120-day return % | < 25: +1.39 · 25–50: −0.19 · 50–75: +0.23 · 75–100: +0.33 · 100–150: +0.46 · 150–250: +0.86 · 250+: +1.72 | rises from 25% up |
| Stop % of price | < 1: −0.65 · 1–1.5: +0.20 · 1.5–2: +0.95 · 2–2.5: +0.06 · 2.5–3: +0.79 · 3–4: +1.13 · 4+: +0.91 | floor at 1% |
| Stop in ATR | < 0.2: −0.04 · 0.2–0.35: +1.08 · 0.35–0.5: 0.00 · 0.5–0.65: +1.20 · 0.65–0.8: +0.56 · 0.8–1: +0.55 | zig-zag |
| Distance above 21EMA (ATR) | < 0.25: −0.17 · 0.25–0.45: −0.57 · 0.45–0.7: +0.76 · 0.7–1: +0.54 · 1–1.4: +1.51 · 1.4–2: +0.20 · 2+: +1.40 | floor at 0.45 |
| Price | < 10: +1.43 · 10–20: +2.50 · 20–35: −0.02 · 35–50: +0.53 · 50–100: +0.06 · 100–200: +0.38 · 200+: −0.16 | no slope |
| Breadth change, 10 days | ≥ +17.5pp: +1.75; the rest −0.26 to +1.29 | top bin only |

The clean slopes are RS rating and rank on the list. The clean floors are $175M a day, ADR 3%, stop 1% and 0.45 ATR above the 21EMA. Those are the six checklist items. Crowded/stale comes from the feature study (`knowledge/rs-winners-losers-features-2026-12.md`).

## 5. The checklist, built up one fact at a time (`combo_out.txt`)

Each row adds one more fact to the base, in "both":

| Add | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | Halves | Years + |
|---|---|---|---|---|---|---|---|---|
| base | 6,110 | +0.61 | 11.1 | 15.2 | −1.21 | 3.9% | +1.05 / +0.23 | 5/9 |
| + RS ≥ 98 | 4,087 | +1.00 | 11.8 | 17.5 | −1.21 | 4.7% | +2.04 / +0.38 | 5/9 |
| + $vol ≥ $175M | 1,549 | +2.06 | 15.0 | 20.7 | −1.22 | 6.5% | +5.12 / +0.56 | 4/9 |
| + ADR ≥ 3% | 1,534 | +2.09 | 15.1 | 20.7 | −1.22 | 6.6% | +5.12 / +0.59 | 4/9 |
| + stop ≥ 1% | 1,454 | +2.18 | 15.5 | 20.5 | −1.18 | 6.7% | +5.41 / +0.60 | 4/9 |
| + ≥ 0.45 ATR above 21EMA or first 21EMA pullback | 1,207 | +2.53 | 15.8 | 22.3 | −1.19 | 7.3% | +6.18 / +0.74 | 4/9 |
| + not crowded & not stale (all six) | 860 | **+3.31** | 18.4 | 23.3 | −1.19 | 8.7% | +7.48 / +1.28 | 4/9 |

Leave-one-out: dropping $vol ≥ $175M from the six gives 2,101 trades at +2.12R (halves +3.65 / +1.27, **6 of 9 years** positive). That makes it the most even variant across years. Dropping any other item lowers R/trade too. ADR barely matters (+3.27 without it, against +3.31).

R by year for score ≥ 5 ("both"):

| 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| −0.58 | +2.07 | +8.01 | −0.90 | −0.70 | +0.99 | +0.40 | +2.98 | −0.24 |

## What to do with it

- **Lab tab** (owner ask): the tables above are what it shows. They stay out of the trading screens as verdicts.
- **TOP-RS-SCORE** (owner decision): show the checklist score as a fact chip, "5/6 checks", naming the missed check, on Top RS rows. Every input is already in the app or in trend_latest.json.
- **MARKET-BREADTH-GATE / TOP-RS-THROTTLE:** use "last 100 closed trades below 0 → half size" as the reference throttle. Add Webster's trouble state as a Today fact ("QQQ: FTD Dec 16 · prior FTD Nov 30 in trouble · rally low Nov 20 holds"), if the owner wants it on Today.
- **FIRST-PULLBACK-21:** add a fact chip for "first 21EMA touch since a 3 ATR run" on Picks.
