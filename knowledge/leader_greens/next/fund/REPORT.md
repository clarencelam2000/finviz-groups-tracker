# Leader-greens follow-on: do IBD-style fundamentals add lift over price? (2026-12-24)

> **Erratum (review, 2026-12-24; this report is otherwise the study's unchanged text).** `build_fund.py` read the
> reaction of an after-hours report dated on a non-session day one session late (176 of 138,454 quarters). Fixed;
> `strata.csv` and `strata_honest_e3.csv` here are the rerun: earnings-day volume within strata, emergence study +0.30R
> (was +0.31), honest E3 +0.10R; RS 90+ study −0.02R (was +0.01), honest +0.12R with 2017–21 −0.02 (was +0.14, both halves
> +). Other tables below were built before the fix. The 15% break fifths are cut per calendar year with the whole year's
> events. "Honest" = honest fill price; the stop still comes from the entry day's full low. Yahoo EPS / estimates are
> today's values for past quarters. Details: `knowledge/leader-next-2026-12.md` § 3.

Research only. Every definition, threshold and tuning here is OURS unless it says owner. Owner rules used: the U&R stop
0.1 ATR under the entry day's low (main stop), the prior-day low stop (shown where defined), risk < 0.5% a trade (no
portfolio sim here). Survivorship (once): the panel is today's 2,308 radar names, so names that died are missing.

## Headline

**The data wall comes first: this is an EPS-only test.** www.sec.gov / data.sec.gov are blocked by this environment's
network settings, so there is no sales history (Yahoo gives only the last ~5 quarters) and no point-in-time fund
ownership (13F). Fund buying ("I" in CAN SLIM) is **not tested at all**. What we had: Yahoo's earnings calendar, point in
time by report date, for 2,255 of 2,306 tickers (138,454 quarterly reports, 124,306 with a year-ago base, back to 1998).
Coverage at the events is high: 92% of break events, 95% of emergence weeks and 91% of top-RS weeks have YoY EPS growth.

1. **Inside a model, EPS features add no ranking lift over our price features, in any of the three samples.**
   Walk-forward LightGBM, same folds, price-only vs price + EPS (+ earnings-reaction) features:
   early-emergence "2x model-book leader" AUC 0.819 vs 0.811 (n 196,445; date-block bootstrap delta -0.008, 90% CI
   -0.013 to -0.003); top-RS "2x in 252 sessions" 0.623 vs 0.617 (n 37,825); at the 15% break nh120 0.550 vs 0.550,
   final250 0.539 vs 0.544 (CI -0.002 to +0.012), rs90_at63 0.806 vs 0.803 (n 3,431-4,176). EPS features alone plus the
   RS rating reach only 0.664 on the 2x-leader label, about what the raw RS rating gets by itself (0.662 in option 2).
   A regression on 126-session excess return (not a tail label) is flat on emergence (difference-score IC -0.000) and
   adds a little among RS 90+ names (IC +0.014 -> +0.033, t 3.8; difference t 4.5; mostly 2021; better at the bottom
   decile, +1.54R vs +1.16R). On this evidence, **price already contains most of what the reported EPS numbers say**.
2. **But the rules still pay through entries, modestly, and they survive the price model.** Early emergence (RS 40-89),
   first U&R of the prior-day low, owner stop, 50SMA exit: **EPS growth >= 25% and accelerating** +1.40R a trade (n 39,849)
   vs +1.32R for names with fundamentals that fail it (n 138,014); ahead in 7 of 9 years; median 126-session excess vs QQQ
   -3.6% vs -5.4% (ahead 7 of 9 years); leader-within-63 rate 12.0% vs 8.1%. Inside every quintile of the price-only
   walk-forward score the rule keeps a positive excess (+0.8 to +2.9 points mean xs126) and non-negative R (0.00 to +0.35).
   "**Two quarters >= 25%**" gives no R lift (+1.31 vs +1.35) but the largest and steadiest excess-return gap: +3.2 to
   +4.9 points in all five price-score quintiles.
3. **The strongest earnings-linked signal is the market's reaction, not the number.** Top-quintile earnings-day volume
   (vs the 50-day average, per date) beat the bottom quintile by **+0.31R a trade inside RS x ATR% strata** (both halves:
   +0.41 / +0.25), ahead in 8 of 9 years, ahead inside all 5 price-score quintiles (+0.03 to +0.53R). Surprise %
   top vs bottom quintile: +0.17R in strata (+0.26 / +0.11), ahead in all 5 price-score quintiles.
4. **Inside option 2's own flag, EPS growth sorts the trades in 2022-26 but not before.** Flagged names (top 10% of the
   option 2 big-leader model) with EPS >= 25% and accelerating: +1.86R (n 4,041) vs +1.56R flagged without it (n 10,233);
   by half +1.60 vs +2.11 (2017-21) and **+1.95 vs +1.38 (2022-26)**. The same flip shows in top-RS names: rule vs
   complement +1.21 vs +1.62R in 2017-21, **+1.79 vs +1.34R in 2022-26**; QQQ above its 200SMA +1.78 vs +1.56, below
   +0.80 vs +1.05.
5. **Surprise (high confidence): the biggest 2x runs come from companies LOSING money, not from IBD-grade growth.**
   Emergence weeks with EPS <= 0: 2x-leader rate 6.8% vs 1.2% (n 11,824 vs 225,570), +1.67R vs +1.32R; inside RS x ATR%
   strata still +3.4 points on the 2x-leader rate and +0.34R. Top-RS names: 2x-in-a-year 35.9% vs 16.7%. But it is an era
   effect: by year the R gap is +1.32 (2019) and +2.03 (2020), then negative 2021-24, +1.47 in 2025. It is the
   speculative-growth / volatility trade, not an earnings edge, and IBD's "must have earnings" rule would have cut it.

What this means for the app (ours): an EPS line on the leader card is honest context with a small, steady tilt (growth
+ accelerating, a big reaction day), most useful after 2022 and in up tapes, but **not a gate**: it does not improve the
ranking, and gating on it would have removed the biggest winners of 2019-21. Fund buying is the untested half of the
thesis, and it needs the SEC data (see Gaps).

## The case for each finding (concept / why it might make money / evals)

### F1. EPS growth as a ranking feature (model-level)
- **CONCEPT.** IBD's core claim: leaders are caused by accelerating quarterly earnings. If so, a model that sees EPS
  growth, acceleration, surprises and turnarounds (point in time, from the session after each report) should rank
  future leaders better than one that sees only the chart.
- **WHY IT MIGHT MAKE MONEY.** Price only sees the effect; earnings are the cause. If the market under-reacts to
  earnings news (post-earnings drift is a documented anomaly), a stock with strong growth that hasn't fully re-rated
  should keep running, and a chart model would miss the "why".
- **EVALS.** Walk-forward by year on three samples, identical folds and training rows, horizon purge (95-365 calendar
  days by label). Family 7: AUC, AUC inside 5-point RS bins, lift@10%, precision@20/@50 a week, Brier, decile
  calibration, halves, tapes, years, date-block (or event) bootstrap of the AUC difference. Result: flat to slightly
  worse everywhere on AUC (emergence -0.008, top-RS -0.007, breaks -0.016 to +0.005); calibration unchanged (ECE 0.008
  vs 0.009 on emergence); precision@20 11.2% vs 11.0%. Two places where the top of the list improved: lift@10 on
  emergence 4.73 vs 4.81 and top-RS 1.42 vs 1.51, and at the break leg2x_250 precision in the top 10% 25.6% vs 31.1%
  (lift 1.17 vs 1.40) and final250 33.6% vs 35.6% (lift 1.25 vs 1.33). But R in the top decile did not improve (E1 top
  decile +1.73 vs +1.62 on emergence; +2.02 vs +1.77 top-RS; E5 top quintile of the break leg2x model +0.77 vs +0.14).
  So the extra 2x legs it finds at the break are volatile names whose U&R stops fail first. Fundamentals-only models
  lose 0.03-0.15 AUC to price. A further walk-forward regression on 126-session excess return (not a tail label) is in
  `opt2/xs_wf.csv` / `top/xs_wf.csv` (section "Excess-return model" below).

### F2. "EPS >= 25% and accelerating" as a list filter (rule-level, through entries)
- **CONCEPT.** The plain IBD screen: latest quarter EPS up >= 25% YoY and growing faster than the quarter before
  (thresholds ours). Variants: two quarters >= 25%, >= 25% plus a beat, the CAN-SLIM-ish triple (plus TTM >= 25%).
- **WHY IT MIGHT MAKE MONEY.** Growth that is speeding up forces analysts to raise estimates over several quarters, and
  institutions that buy on estimate revisions arrive in waves; that is a slow, persistent buyer, which is what a
  swing trader wants under an entry. It should matter most where the market pays for earnings (rate-sensitive,
  post-2022 tape) and least in liquidity-driven melt-ups.
- **EVALS.** Through entries in managed R (family 2), with the full stop menu, halves, tapes, years, RS buckets, within
  RS x ATR% strata and within price-model quintiles; plus path (nh120), distribution (2x, MFE), excess vs QQQ (family
  4) and leadership (RS 90 / leader within 63, family 5).
  Emergence: +1.40R vs +1.32R (n 39,849 / 138,014), ahead 7 of 9 years, 1 ATR stop +0.41 vs +0.38, 7% stop +0.20 vs
  +0.18, prior-day-high entry +0.36 vs +0.30; leader63 12.0% vs 8.1%; median xs126 -3.6% vs -5.4%. Stratified +0.07R
  (2017-21 +0.01, 2022-26 +0.10). Within price-score quintiles: R gap 0.00 to +0.35, excess +0.8 to +2.9 points.
  At the break (n 1,752 vs 2,824): **fails** (E5 +0.51R vs +0.65R; strata -0.17R; nh120 59% vs 58%). The variant
  "g >= 25% and a beat" does better at the break: +0.69R vs +0.50R under the main stop, higher under every stop in the
  menu (day low +1.49 vs +1.19, 7% +0.12 vs 0.00, 1 ATR +0.10 vs +0.02, 60-session time exit +1.02 vs +0.68), strata
  +0.20R (+0.05 / +0.31 by half), ahead in 6 of 9 years. Top-RS: +1.58R vs +1.45R, but +1.21 vs +1.62 (2017-21) and
  +1.79 vs +1.34 (2022-26). Not flat; small and era-dependent.

### F3. The earnings reaction (volume and surprise)
- **CONCEPT.** What the market did with the report: the earnings-day volume vs its 50-day average, the gap, the
  two-day move, and the surprise vs the consensus (Yahoo's surprise %).
- **WHY IT MIGHT MAKE MONEY.** A heavy-volume reaction is the footprint of institutions repositioning on the news, the
  closest thing to "fund buying" that price data shows. Big funds can't finish in a day, so heavy first-day volume
  predicts more buying later (and the stock comes back to be bought on a U&R). Surprise matters because estimates lag;
  a beat starts the revision cycle.
- **EVALS.** Per-date top vs bottom quintile (emergence, top-RS) or per-year (breaks), within RS x ATR% strata, by
  half, by year, within price-score quintiles. Emergence: reaction volume **+0.31R** (+0.41 / +0.25 by half), 8 of 9
  years ahead, all 5 price-score quintiles ahead; it is also the best univariate fundamentals-timed feature (RS-controlled
  AUC 0.598 for the 2x leader, 0.565 for leader63; per-date IC with xs126 +0.030, t 6.0). Surprise top quintile +0.17R
  (+0.26 / +0.11), all 5 price quintiles ahead; IC +0.012 (t 3.6). At the break the surprise quintiles give +0.56R in
  strata (+0.62 / +0.51), mainly because the bottom quintile (a miss) is weak: E5 +0.29R vs +0.57 to +0.68 for the other
  four. Top-RS: reaction volume ahead in 4 of 5 price quintiles; surprise mixed. A gap-up >= 5% on 2x volume within 30
  days (R9) is mixed: +0.12R on emergence, negative at breaks (-0.34R strata, n 332) and top-RS.

### F4. Losing money and the 2x run (surprise)
- **CONCEPT.** Companies with EPS <= 0 in the latest quarter, the opposite of IBD's rule.
- **WHY IT MIGHT MAKE MONEY.** The biggest re-ratings come from story stocks where the market prices future earnings,
  not current ones; the loss means the growth is still ahead. It pays only when risk appetite is high, and it is the
  first thing to break when it isn't.
- **EVALS.** Emergence 2x-leader rate 6.8% vs 1.2%, still +3.4 points inside RS x ATR% strata; E1 +1.67R vs +1.32R
  (2017-21 +2.15 vs +1.45, 2022-26 +1.35 vs +1.25; QQQ below 200SMA +1.07 vs +1.21). By year: +0.28, +1.32, +2.03,
  -0.26, -0.08, -0.58, -0.49, +1.47, -0.01R. Top-RS 2x 35.9% vs 16.7% but nh120 71% vs 82% and R +2.37 vs +1.20
  (2017-21), +1.25 vs +1.60 (2022-26). At the break: nh120 64% vs 56%, leg2x 37% vs 15%, final250 23% vs 30%, E5 +0.96R
  vs +0.50R, but below the QQQ 200SMA -0.10R vs +0.60R. Inside option 2's flag it is worse: +1.36R vs +1.73R. So: real
  dispersion, a real tail, era-bound, and it hurts the trader in down tapes.

## Method (all ours unless marked)

- **Data**: `yf.Ticker(t).get_earnings_dates(limit=100)` for 2,306 tickers (the model book, then option 1, option 2 and
  the rest of the radar), 4 workers at about 1 request a second in total, every parsed table cached in `raw/<T>.csv`
  (18 tickers had no table). Yahoo EPS is split-adjusted and rounded to cents (tiny bases are noisy; we also use the
  scale-free (EPS - EPS a year ago) / price). Reported EPS is Yahoo's (mostly street-adjusted) figure.
- **Point in time**: a report becomes usable on the first panel session strictly after its local report date (for a
  pre-market report that is one session late; conservative). A quarter older than 200 days counts as missing.
- **Features (28)**: YoY EPS growth latest / prior / two back (clipped -500..1000%; a year-ago report must be 300-430
  days earlier), acceleration (change in growth) one and two back, quarters of acceleration in a row (0-3), >= 25%
  flags (latest; latest two), turnaround (loss to profit), loss, TTM growth, TTM E/P, EPS change / price, surprise %
  latest / prior / 4-quarter average, consecutive beats, estimate-implied growth (consensus vs year-ago actual, known
  before the report), quarters of history (company age proxy), days since the report, has-data flag; plus
  earnings-reaction features (fe_): two-day reaction %, vs QQQ, gap, first-session volume / 50-day average, prior
  quarter's reaction, 4-quarter average reaction.
- **Samples**: (1) option 1 break events (`opt1/events_15b.parquet`, 4,989; labels nh120, final250, leg2x_250,
  rs90_at63; E5 R); price features = its 174 + the 160 repo library features. (2) option 2 emergence weeks (248,996;
  labels lbl_big, lbl_leader63; E1 R); price features = its 193 + 160 library. (3) every liquid RS >= 90 stock-week,
  every 5th session from 2018 (55,351; `top/events.parquet`, built with option 2's code); labels lbl_2x252, lbl_big,
  y_nh120; E1 R; price features 193 (no library).
- **Models**: LightGBM (300 trees, lr 0.03, 15 leaves), walk-forward by year (2019+ breaks, 2020+ others), 3 seeds at
  the break, training capped at 30k rows on the big samples (same rows for both feature sets), purge by label horizon.
- **Rules (ours)**: R1 g >= 25% & accelerating; R2 g >= 25% two quarters; R3 g >= 25% & beat; R4 R1 + TTM >= 25%;
  R5 2-3 quarters accelerating; R6 beat >= 10% & up reaction; R7 EPS <= 0; R8 g < 0; R9 gap >= 5% on 2x volume within 30
  days. Compared with names that have fundamentals but fail the rule, and with names that have none.
- **Controls**: within RS-tercile x per-date ATR% quintile strata (weighted by the smaller cell), within per-date
  quintiles of the price-only walk-forward score, halves, tapes, years.

## Full EV notes, main R reads (owner stop, 50SMA close exit, 0.02 ATR slippage a side)

From `opt2/rules.csv`, `top/rules.csv`, `opt1/rules.csv` (R_* columns hold n, mean, median, win, avg win / loss, p10 / p90,
min / max, skew, 5R+ / 10R+ share, PF for every rule x group).

| sample | group | n | mean R | win | 10R+ | 2017-21 | 2022-26 | QQQ>200 | QQQ<200 |
|---|---|---|---|---|---|---|---|---|---|
| emergence | R1 g>=25 & accel | 39,849 | +1.40 | 32.5% | 5.2% | +1.48 | +1.34 | +1.43 | +1.27 |
| | complement | 138,014 | +1.32 | 32.5% | 5.1% | +1.49 | +1.24 | +1.36 | +1.19 |
| | no fundamentals | 7,992 | +1.00 | 31.9% | 4.9% | +0.84 | +1.09 | +1.06 | +0.78 |
| emergence | R6 beat>=10 & up reaction | 46,416 | +1.46 | 30.3% | 5.7% | +1.51 | +1.43 | +1.55 | +1.07 |
| emergence | R7 losing money | 9,190 | +1.67 | 30.8% | 5.4% | +2.15 | +1.35 | +1.79 | +1.07 |
| emergence, opt2 flag | + R1 | 4,041 | +1.86 | 30.0% | 5.4% | +1.60 | +1.95 | | |
| | flag, not R1 | 10,233 | +1.56 | 29.1% | 5.2% | +2.11 | +1.38 | | |
| top-RS | R1 | 15,127 | +1.58 | 28.0% | 4.8% | +1.21 | +1.79 | +1.78 | +0.80 |
| | complement | 23,205 | +1.45 | 27.9% | 5.6% | +1.62 | +1.34 | +1.56 | +1.05 |
| top-RS | R7 losing money | 8,546 | +1.67 | 30.5% | 5.5% | +2.37 | +1.25 | +1.72 | +1.32 |
| break (E5) | R3 g>=25 & beat | 2,377 | +0.69 | 35.5% | 2.2% | +0.66 | +0.70 | +0.75 | +0.41 |
| | complement | 2,196 | +0.50 | 34.7% | 1.9% | +0.70 | +0.39 | +0.47 | +0.68 |
| break (E5) | R7 losing money | 978 | +0.96 | 24.5% | 3.1% | +1.50 | +0.63 | +1.05 | -0.10 |
| | complement | 3,595 | +0.50 | 38.0% | 1.8% | +0.44 | +0.54 | +0.48 | +0.60 |

Long tails are the point: medians are -1R in every row (most U&R probes stop out in 1-3 sessions); the means are carried
by the 5R+ / 10R+ winners, which is how this entry is supposed to work. Stop width: the owner stop is never under 0.1
ATR, so the ">= 0.1 ATR" check run equals the main run (as in option 2).

## Coverage of the data (what share of events have fundamentals)

| sample | YoY EPS growth | surprise | reaction | note |
|---|---|---|---|---|
| breaks (4,989) | 91.7% | 96.6% | 97.1% | 89-94% every year |
| emergence (248,996) | 95.3% | 96.5% | 96.8% | 95-97% every year and RS bucket |
| top-RS (55,351) | 91.2% | 96.4% | 97.0% | lowest at RS 97-99 (87.8%) and in 2025 (87.2%) |

Missing is not random. Break events without EPS growth: E5 +0.10R vs +0.60R with it, leg2x 27.7% vs 19.6%. Emergence
weeks without: +1.00R vs +1.33R. Top-RS without: 2x 28.6% vs 21%. Missing = new listings and recent IPOs (no year-ago
quarter) and foreign filers: more tail, worse U&R trades.

## Metric-family coverage (rule 8)

| family | measured | best result | flat? |
|---|---|---|---|
| 1 path | nh60 / nh120 / nh250 by rule and quintile | break R7 nh120 64% vs 56%; R6 60% vs 57% | small, not flat |
| 2 R through entries | E5 (break), E1 / E3 (others), stop menu, exits, BE, halves, tapes, years, strata, price-score quintiles | reaction volume +0.31R strata, 8/9 yrs; R1 +0.07R strata, 7/9 yrs; R3 at break +0.20R, every stop | not flat (small) |
| 3 distribution | 2x legs, MFE 252, 10R+ share, max | losing money: 2x 6.8% vs 1.2% (emergence) | not flat (era-bound) |
| 4 time / opportunity | median and mean 126-session excess vs QQQ, IC per date, excess-return regression | R2 excess +3.2 to +4.9 pts in every price quintile; top-RS regression IC +0.033 vs +0.014 (t 3.8); emergence regression flat | not flat (top-RS, rules) |
| 5 leadership | leader63 / RS 90 in 63 / rs90_at63 | R2 leader63 13.5% vs 8.0% (emergence) | not flat, but price already has it (rs90_at63 AUC 0.806 vs 0.803) |
| 6 trader side | flag x rule cross, cost of filtering out losers | gating on EPS would have dropped the 2019-21 tail (R7) | measured |
| 7 ranking | AUC, AUC in RS bins, lift@10, precision@k, Brier, calibration, years, tapes, bootstrap | top-of-list lift up a little (lift@10 +0.08 to +0.24); AUC flat or down | flat-to-down on AUC |
| 8 rule | no "no edge": families 2, 4, 5 show small real edges | | |

## Gaps (what we could not test) and how to remove them

- **Fund buying (13F / institutional ownership): not tested.** Yahoo's holder tables are today's snapshot only; using
  them historically would be look-ahead, so we didn't. No honest point-in-time proxy exists in Yahoo. The nearest
  price-side footprint is the earnings-day volume (F3), which is a reaction, not ownership.
- **Sales growth ("C" and "A" with revenue, and margin expansion): not tested.** Yahoo returns at most ~5 quarters of
  revenue, so no point-in-time history.
- **How to remove both**: allow www.sec.gov and data.sec.gov in this environment's network settings. Then the free SEC
  data sets work: companyfacts / frames (XBRL quarterly revenue, EPS, shares, back to ~2009, with filing dates for point
  in time) and the quarterly Form 13F data sets (fund holdings by quarter, filed 45 days after quarter end: number of
  funds, new positions, share change). That is enough for IBD's sales growth, EPS on GAAP terms, and "number of funds
  owning, rising" as true point-in-time features. No paid data needed.
- Also not tested: estimate revisions over time (Yahoo only has the current trend), the industry-group context of
  earnings (peer EPS strength), annual EPS stability (needs longer clean histories), and the 10% break depth.

## Excess-return model (walk-forward regression)

To make sure the classification tests did not hide an edge behind a tail label (2x leaders are driven by volatility),
we also trained walk-forward regressors on the per-date rank of the 126-session excess return vs QQQ (`scripts/eval_xs.py`;
2020-2026; same rows for both sets; purge 200 days). Per-date Spearman IC with the raw excess return:

| sample | price only | price + EPS + reaction | IC of the difference score | E1 R, top decile per date | E1 R, bottom decile |
|---|---|---|---|---|---|
| emergence (n 189,316, 325 dates) | -0.014 (t -1.7) | -0.011 (t -1.4) | -0.000 (t -0.1) | +1.54 vs +1.59 | +1.25 vs +1.34 |
| top-RS (n 41,335, 325 dates) | +0.014 (t 1.2) | **+0.033 (t 3.8)** | **+0.029 (t 4.5)** | +1.54 vs +1.48 | +1.16 vs +1.54 |

- Emergence: flat. Neither model ranks 6-month excess return (2017-21 IC about -0.09 to -0.10 for both: momentum
  reversed in that era; 2022-26 +0.02 for both).
- Top-RS: the EPS features add IC (+0.020 overall, the difference score is significant), but by year they help in 2020,
  2021, 2024, 2025 and hurt in 2022, 2023, 2026; most of the gain is 2021, when the price model was badly wrong (IC -0.28
  vs -0.12): earnings told it which 2020 leaders would hold up. Mean excess in the top decile is lower with fundamentals
  (+4.6% vs +6.6%) while the median is higher (-5.5% vs -6.5%): fewer lottery tickets, a better middle. In R, the EPS
  model's bottom decile is much less bad (+1.54R vs +1.16R), so it is better at telling you what NOT to buy among RS 90+
  names than at picking the winners.

So the model-level answer holds with one exception: among names already at RS 90+, EPS data adds a small, real ranking
signal for 6-month excess return (IC +0.02 to +0.03, t 4), strongest as a "don't buy" screen and in the 2021 unwind.

## Surprises (confident)

1. Losing-money companies, not IBD-grade earners, produced the most 2x runs in 2017-2026 (F4), and the effect is an
   era (2019-20, 2025), not a constant.
2. Fundamentals help through entries after 2022 and not before, in all three samples (F2, the flag cross, top-RS by
   half): the market of 2022-26 paid for earnings; 2017-21 paid for stories.
3. The market's reaction to the report (volume) carries more of the trade edge than the reported number itself (F3).

## Files

- `scripts/fetch_earnings.py` (Yahoo fetch, cached), `scripts/build_fund.py` (quarters + features ->
  `quarters.parquet`), `scripts/fundlib.py` (point-in-time attach, metrics), `scripts/eval_opt1.py` (breaks),
  `scripts/eval_opt2.py` (emergence; `--sample=top` for top-RS), `scripts/build_top.py` (top-RS sample),
  `scripts/followup_strata.py`, `scripts/followup_years.py`, `scripts/followup_resid.py`, `scripts/eval_xs.py`.
- Tables: `opt1/` (coverage, scan, dose, rules, rules_stops, wf_table, wf_boot, calibration, resid), `opt2/` and `top/`
  (coverage, scan, dose, rules, rules_x_opt2flag, wf_table, wf_boot, calibration, preds, xs_wf), `strata.csv`,
  `years.csv`, `resid_opt2_top.csv`.
