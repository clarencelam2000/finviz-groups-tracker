# Building our own market bottom timer: methodology and results

Dec 19, 2026 · @Clarence

## Summary

We built a rules-based bottom timer for the S&P 500 from credit, volatility, breadth and price data, tuned it by hillclimbing on 1991–2016, and tested it on 2017–Nov 2026, which it never saw. It finds bottoms far better than chance, but as a trade it does not beat simply buying when the market is down 5% or more.

- **Timing:** the main model caught 9 of 14 hindsight bottoms in 2017–2026 and scored F1 0.64 against 0.23 for random dates with the same count (p < 0.001).
- **Returns:** after its 25 out-of-sample signals the S&P gained +2.3% over 20 days, against +1.1% on an average day (p = 0.08) and +1.6% on an average day in a 5%+ drawdown (p = 0.27). Over 60 days it made +2.6%, below both baselines.
- **His chart:** our signals landed within 10 trading days of 8 of the 11 Omega Bottom Timer markers we read off his posts. His markers as drawn show +8.4% / +13.7% over 20 / 60 days, far above anything we could build or any simple rule, which is a reason for doubt about the chart rather than a target.
- **Tops:** a matching tops model had no edge out of sample (F1 0.21 vs 0.27 random).
- **Now (Dec 18 2026 close):** stress has eased off the Dec 15 low and every model in the ensemble is at its trigger, but a 30-day pause after a failed Nov 11 signal blocks a new one until about Dec 24.

This is research only. Every threshold below is our choice, not a trading rule anyone set.

## Reading his charts

The three screenshots are X posts by @BenzStanzie promoting TradeBeacon’s Omega Bottom Timer (“studies credit spreads as well as VIX derivatives”) and Alpha Predict, plotted on SPY daily from mid-2015 to Dec 2026. We recovered marker dates by pixel analysis, not by eye.

1. **Price-curve fit (chart 2, 2048×1117):** extract the blue price line column by column, map y to price from two axis labels (800 and 100), then search pixels-per-bar and offset so the curve matches unadjusted SPY closes. Best fit: 0.6495 px per trading day, median error $1.30, last bar Dec 1 2026 (header shows 739.25, +6.33).
2. **Marker detection:** green triangles on price and green dots on the oscillator found as connected colour blobs; vertical guide lines found as green-dominant columns. Each marker’s x maps to a bar index.
3. **Cross-check:** the triangle’s top sits a consistent 12–19 points below that day’s low, which confirms the dates to about ±2 trading days.
4. **Chart 3 (lower resolution):** fit x to bar index on the 10 Omega dots already dated from chart 2 (2.068 bars per px, residuals under 1.1 bars), then date the Alpha Predict red tops, green bottoms and blue “LT bottom timer” arrows. These are ±3 bars and some are stacked.

| Omega marker | Confidence | Nearest S&P low | Note |
| --- | --- | --- | --- |
| 2026-12-01 | Medium | 2026-11-20 | Chart ends that day; true date Nov 27–Dec 3 |
| 2026-03-26 | Medium | 2026-03-30 | Fired 2 days before the low |
| 2025-04-16 | High | 2025-04-08 |  |
| 2024-08-12 | High | 2024-08-05 |  |
| 2022-10-05 | Medium | 2022-09-30 and 2022-10-13 | Between two lows |
| 2022-06-22 | High | 2022-06-16 |  |
| 2020-05-19 | Medium | none | Mid-rally, not a low |
| 2020-03-27 | Medium | 2020-03-23 | Second marker |
| 2020-03-23 | High | 2020-03-23 | Day of the low |
| 2018-02-14 | High | 2018-02-08 |  |
| 2015-08-31 | Medium | 2015-08-25 | Near the chart’s left edge |

Omega typically fires 3–7 trading days after the low, and only in sell-offs of about 8% or more. It shows no marker at the Dec 2018 low (−20%), Feb 2016, Mar 2022, Mar 2023 or Oct 2023. All 33 markers, Alpha Predict included, are in data/his\_markers.csv.

## Data and features

All data is daily closes from Yahoo Finance via yfinance (adjusted for dividends where Yahoo provides it), aligned to S&P 500 index trading days with gaps forward-filled up to 3 days. FRED was blocked from this environment, so the high-yield option-adjusted spread is replaced by bond-ETF total-return ratios.

Each raw feature is signed so that higher means more stress, then turned into a rolling 504-day z-score (minimum 126 days, clipped at ±5). A feature that does not exist yet (HYG before 2007, VIX9D before 2011) is set to 0, so it adds nothing rather than dropping the day.

| Group | Feature | Definition | Since |
| --- | --- | --- | --- |
| Credit | hy\_dd63 | log(HYG/IEF), JNK filling gaps, minus its 63-day high | 2007 |
| Credit | hy\_ch20\_z | 20-day change in log(HYG/IEF), 252-day z | 2007 |
| Credit | ig\_dd63 | log(LQD/IEF) minus its 63-day high | 2002 |
| Credit | em\_dd63 | log(EMB/IEF) minus its 63-day high | 2007 |
| Volatility | vix\_z | log VIX, 252-day z | 1990 |
| Volatility | vix\_spike | VIX / 20-day mean VIX − 1 | 1990 |
| Volatility | vix\_ts3m, vix\_ts6m | VIX / VIX3M − 1, VIX / VIX6M − 1 (above 0 = backwardation) | 2006, 2008 |
| Volatility | vix9d\_ts | VIX9D / VIX − 1 | 2011 |
| Volatility | vvix\_z, vxn\_z | VVIX and log VXN, 252-day z | 2007, 2001 |
| Volatility | move\_z | MOVE bond-volatility index, 252-day z | 2002 |
| Volatility | skew\_z | Cboe SKEW, 252-day z (low skew counted as stress) | 1990 |
| Breadth | sect\_below50 | Share of 9 sector SPDRs (XLK, XLF, XLE, XLV, XLI, XLB, XLY, XLP, XLU) below their 50-day mean | 1999 |
| Breadth | rsp\_spy, iwm\_rel, kre\_rel | 20-day log change of RSP, IWM and KRE relative to SPY | 2003, 2000, 2006 |
| Price | dd252, dd63 | S&P 500 vs its 252- and 63-day high | 1990 |
| Price | ma50, ma200 | S&P 500 vs its 50- and 200-day mean | 1990 |
| Price | rsi2, rsi14 | Wilder RSI | 1990 |
| Price | ret5, ret20 | 5- and 20-day return | 1990 |
| Macro | tnx\_ch20 | 20-day change in the 10-year yield (falling = stress) | 1990 |
| Macro | dxy\_z | 20-day change in the dollar index, z | 1990 |
| Macro | cu\_au | 20-day change in log(copper/gold) | 2000 |

We did not have put/call ratios, true advance/decline breadth, VIX futures curves or the actual HY OAS. Those are the first additions a reviewer should try.

## Signal logic

The timer fires when combined stress has spiked, has started to ease, and the index has bounced. This mirrors what Omega’s markers look like: they appear a few days after a panic low, not at the first sign of trouble.

The stress composite on day t is a weighted average of the standardized features, with non-negative weights w found by the hillclimb:

```latex
S_t = \frac{\sum_k w_k z_{k,t}}{\sum_k w_k}, \qquad w_k \ge 0
```

A single model fires on day t when all of these hold, and it did not hold the day before:

1. **Armed:** the highest S over the last L days is at least θ.
2. **Easing:** S today is at least δ below that recent peak.
3. **Bounce:** the S&P 500 close is at least ρ above its lowest close of the last 5 days.
4. **Term structure:** VIX/VIX3M − 1 is at most κ (in practice the tuned κ made this non-binding).
5. **Cooldown:** at least C trading days since this model’s last signal.

| Parameter | Search range | Tuned value (top 3 members) |
| --- | --- | --- |
| θ (arm level, z units) | 0.3 to 3.5 | 0.30 to 0.35 |
| L (look-back, days) | 3 to 40 | 5.5 to 10.3 |
| δ (easing, z units) | 0.05 to 2.5 | 0.68 to 0.87 |
| ρ (bounce off 5-day low) | 0 to 4% | 3.4% |
| κ (VIX/VIX3M − 1 cap) | −20% to +50% | 47% to 50% |
| C (cooldown, days) | 3 to 40 | 30 |

θ and ρ settled at the edge of their ranges, so we widened the ranges (θ down to −0.5, ρ up to 8%, C up to 60) and retuned. The objective and the out-of-sample score did not improve, so the original fit stands.

**Ensemble:** the main model is a vote of the 10 best restarts. Each member’s signal counts for 3 days; the ensemble fires when at least 30% of members have a live signal, with a 10-day ensemble cooldown. The heaviest average weights were SKEW, sector breadth, VIX spike, copper/gold, small caps vs SPY, the 20-day high-yield change, the 5-day return and the high-yield drawdown, each 5–7% of the total. No single input dominates, which is a sign the model reads a broad stress picture rather than one series.

## Labels and scoring

A “true bottom” is defined with hindsight: a day whose S&P 500 close is the lowest within 30 trading days either side and at least 8% below the prior 252-day high. Bottoms closer than 20 days are merged, keeping the lower. This gives 14 bottoms in 2017–2026 and 15 in 2008–2016. The last 30 trading days are excluded from scoring because their labels need future data.

Scoring uses F1, the balance of two rates:

- **Recall:** share of true bottoms with a signal from 5 days before to 12 days after.
- **Precision:** share of signals that are good, meaning within 5 days before to 15 days after a bottom, or followed by a 20-day gain over 2% with no close more than 3% below the entry over those 20 days.

The “major” objective used for the main model is stricter: bottoms must be at least 10% below the 252-day high, a good non-bottom signal needs a 60-day gain over 4% with less than 4% drawdown in the first 20 days, and every signal beyond 2.5 a year costs 0.1 of score.

Forward returns are S&P 500 price returns (no dividends) from the signal day’s close over 5, 20 and 60 trading days. Signals use only data through that close, so a real trade would enter at that close or the next open.

We also scored his Omega markers and the Alpha Predict tops on the same labels, and matched our signals to his within ±4 trading days (F1 of the match) as a second target.

## Hillclimb tuning

Each run is 48 independent restarts of 4,000 steps, run in parallel. A restart begins with about 30% of features switched on at random weights and random parameters. Each step changes 1 to 3 things: switch a feature on or off, nudge a weight by about 0.2, or nudge a parameter by 15% of its range. A step is kept if the score does not fall, or occasionally if it falls slightly, with that tolerance cooling to zero over the run (simulated-annealing style). Every active feature costs 0.003 of score, to favour simpler models.

We ran six objectives, each about 190,000 evaluations:

| Run | Trained on | Objective |
| --- | --- | --- |
| truth | 2008–2016 | F1 vs hindsight bottoms |
| omega | 2015–2021 | F1 of matching his Omega dates |
| robust | 1991–2016 | Mean minus half the spread of F1 across 1991–2001, 2002–08 and 2009–16, plus a small bonus for the 20-day return t-statistic |
| hybrid | 1991–2016 and 2015–2021 | Half robust, half Omega match |
| major (main model) | 1991–2016 | Robust form of the stricter major-bottom F1, with a penalty above 2.5 signals a year |
| major, wider ranges | 1991–2016 | Same, with θ, ρ and C allowed further |

Scoring across three separate decades pushes the search toward rules that worked in 1998, 2008 and 2011 alike, rather than ones that fit one crisis. Credit features are zero before 2007, so the 1991–2006 years train the volatility, breadth and price parts only.

The test years 2017–2026 were never used to choose weights or parameters. The one exception: we chose which objective and vote threshold to report after seeing test results, so treat the reported test score as slightly optimistic.

## Results: in-sample vs out-of-sample

Every tuned model scores far above random dates out of sample, but the drop from in-sample shows how much of the fit was the past. The main model fell from F1 0.86 on 2008–2016 to 0.64 on 2017–2026.

| Model | F1 2008–16 (in-sample) | F1 2017–26 (out-of-sample) | Signals 2017–26 | 20-day return after, 2017–26 | 60-day return after, 2017–26 |
| --- | --- | --- | --- | --- | --- |
| Main: major-bottom ensemble | 0.86 | 0.64 | 25 | +2.3% (84% up) | +2.6% (64% up) |
| Robust ensemble | 0.73 | 0.65 | 43 | +1.9% | +4.2% |
| Single best “truth” model | 0.91 | 0.71 | 23 | +2.2% | +3.6% |
| Omega-style ensemble (tuned to his dates) | 0.75 | 0.56 | 10 | +3.1% (80% up) | +6.9% (80% up) |
| Rule: VIX/VIX3M back into contango | 0.34 | 0.54 | 31 | +1.2% | +3.1% |
| Rule: RSI14 below 30, then above 35, in a 7% drawdown | 0.33 | 0.49 | 12 | +1.9% | +7.5% |
| Rule: high-yield ratio turns up after a 2% drawdown | 0.51 | 0.51 | 55 | +1.2% | +3.7% |
| Random dates, 2 a year |  | 0.21 (95th pct 0.38) |  | +1.0% |  |
| Any day |  |  |  | +1.1% (68% up) | +3.2% (76% up) |
| Any day with the S&P 5%+ below its high |  |  |  | +1.6% | +5.1% |
| His Omega markers as drawn |  | 0.67 | 9 | +8.4% (89% up) | +13.7% (100% up) |

In 2008–2016 the main model caught 14 of 15 bottoms with 79% of signals good; in 2017–2026 it caught 9 of 14 with 64% good. Its median 0.64 across all 48 restarts (interquartile range 0.61–0.66) matches the ensemble, so the result does not hinge on one lucky restart.

The Omega-style model has the best 60-day returns of our models, but its test years overlap the 2017–2021 Omega dates it was tuned on, so those numbers are not clean. The model tuned purely to his dates matched them with F1 0.89 on 2015–2021 but only 0.2–0.4 on 2022–2026.

## Significance, sensitivity and feature groups

The timing result is statistically solid; the return result is not. The model picks better days than chance for a 20-day bounce, but not better than simply buying when the index is 5% or more below its high.

| Test (main model, 2017–2026, 25 signals) | Ours | Baseline | p-value |
| --- | --- | --- | --- |
| Timing F1 vs random dates, same count (3,000 draws) | 0.64 | 0.23 | < 0.001 |
| 5-day return vs random days | +0.41% | +0.27% | 0.38 |
| 20-day return vs random days | +2.30% | +1.06% | 0.08 |
| 20-day return vs random days 5%+ below the high | +2.30% | +1.56% | 0.27 |
| 60-day return vs random days | +2.60% | +3.16% | 0.66 |
| 60-day return vs random days 5%+ below the high | +2.60% | +5.13% | 0.94 |

p-values come from 10,000 random draws of 25 days from the same period. A 90% bootstrap interval on the 20-day mean is +0.5% to +4.0%; on the 60-day mean it is −0.6% to +5.8%.

**Sensitivity of the timing score:** across the 48 restarts the out-of-sample F1 has a middle half of 0.61–0.66. Across 12 bottom definitions (drawdown 6%, 8%, 10% or 12%; window ±20, 30 or 45 days) it ranges 0.61–0.72. Across ensemble vote thresholds from 20% to 70% (3-day window) it ranges 0.61–0.72.

**Feature groups:** we retuned the major objective using one group at a time (24 restarts × 2,500 steps each) and scored each on 2017–2026.

| Inputs allowed | Median test F1 (24 restarts) | Ensemble test F1 | Signals | 20-day | 60-day |
| --- | --- | --- | --- | --- | --- |
| All 28 | 0.64 | 0.64 | 25 | +2.3% | +2.6% |
| Credit only | 0.62 | 0.62 | 29 | +2.1% | +3.0% |
| Price and breadth only | 0.51 | 0.51 | 14 | +3.6% | +4.7% |
| Credit + volatility | 0.41 | 0.45 | 17 | +0.1% | +3.7% |
| Volatility only | 0.35 | 0.46 | 16 | +1.4% | +4.0% |
| Macro only | 0.33 | 0.32 | 6 | +3.3% | +8.0% |

Credit carries most of the timing skill. Volatility-only models score about 0.77 in-sample but 0.35 out of sample, and adding volatility to credit made things worse. A likely reason: credit inputs are zero before 2002–2007, so a search that may use volatility leans on it to explain the 1990s, and those rules do not carry forward. Every group keeps the price-bounce condition (ρ), so “credit only” still uses price for its trigger.

## His dates vs ours, and the current reading

The main model signalled within 10 trading days of 8 of his 11 Omega markers, even though it was never shown them. Its misses are Jun 2022 and Oct 2022, where it fired at other points of a long bear market, and Dec 2026, where it fired too early on Nov 11.

| His Omega marker | Main model | Omega-style model |
| --- | --- | --- |
| 2026-12-01 | none (fired 2026-11-11, then paused) | none |
| 2026-03-26 | 2026-04-01 | 2026-04-09 |
| 2025-04-16 | 2025-04-09 | 2025-04-11 |
| 2024-08-12 | 2024-08-13 | 2024-08-15 |
| 2022-10-05 | 2022-10-24 | 2022-10-25 |
| 2022-06-22 | none (2022-05-04 and 2022-07-19) | none (2022-05-26) |
| 2020-05-19 | 2020-05-20 | 2020-05-18 |
| 2020-03-27 | 2020-03-24 | 2020-03-26 |
| 2020-03-23 | 2020-03-24 | 2020-03-26 |
| 2018-02-14 | 2018-02-14 | 2018-02-15 |
| 2015-08-31 | 2015-08-27 | 2015-08-28 |

Our main model also fired at bottoms he shows no marker for: Feb 2016, Dec 27 2018 (+6.2% in 20 days, +13.2% in 60), Mar 2022, Mar 2023 and Nov 2 2023 (+6.4%, +12.2%).

**False signals (2017–2026):** Feb 6 2020 (−11.2% in 20 days, the start of the Covid crash), Feb 1 2022 (−3.5%), May 4 2022 (−2.9%), Sep 9 2022 (−10.5%) and Nov 11 2026 (−7.5%). All came in the first leg of a decline that went on to a deeper low.

**Reading at the Dec 18 2026 close (S&P 500 7,301; ETF inputs from Dec 17):** all 10 ensemble members are armed. Their stress composites have eased from peaks of 1.2–1.7 to −0.1–0.55, and the index is 4.7% above its Dec 15 close, so each member’s conditions are met. Each is still inside its 30-day cooldown from the failed Nov 11 signal, which ends about Dec 24, so the ensemble has not fired. The Omega-style ensemble has 3 of the 5 votes it needs. With cooldown removed, 10 of 10 main members and 7 of 10 Omega-style members would have fired in the last 5 sessions.

## Tops version

A tops model found no edge out of sample, and neither did his Alpha Predict top arrows on the same test.

It uses 20 top-signed features (overbought RSI, low VIX z-score, steep contango, rising VVIX and SKEW, weakening credit while the index rises, narrowing breadth via RSP, IWM and KRE vs SPY, rising yields and dollar). A smoothed composite crossing a tuned level fires a signal if the index is within a tuned distance of its 252-day high. Hindsight tops are the highest close within ±30 days that is followed by a decline of at least 7% within 60 days. Tuning used the same three-decade robust objective, 40 restarts of 3,000 steps.

- **In-sample (1991–2016):** F1 about 0.45 in each decade.
- **Out-of-sample (2017–2026):** median F1 0.21 across restarts; random dates at 4 a year score 0.27.
- **His Alpha Predict tops (7 arrows scored, Mar 2017–Jul 2026):** F1 0.23, catching 2 of 13 hindsight tops.

This matches the earlier cybersecurity-breadth study in this project, which also found no top edge. Tops come from slow complacency that looks the same in good years and bad ones; bottoms come from panic that the data shows clearly.

## Decisions, caveats and open questions

Every choice below was ours; none is a rule Clarence or the vendor set. Confidence is our own judgement of how much the choice could move the results.

| Decision | Why | Confidence it doesn’t distort results |
| --- | --- | --- |
| Bond-ETF ratios instead of the HY OAS | FRED was blocked from this environment | Medium: ETF ratios carry duration and flow noise the OAS doesn’t |
| Bottom = lowest close in ±30 days, 8%+ below the 1-year high | Matches the size of sell-offs Omega marks | Medium: 12 alternatives give F1 0.61–0.72 |
| Hit window 5 days before to 12 after | Omega itself fires 3–7 days after the low | Medium |
| “Good” non-bottom signal = 20-day gain over 2% with under 3% drawdown | Rewards useful bounces that are not at the exact low | Low to medium: lenient, it flatters precision |
| Train 1991–2016, test 2017–2026, no refits | One clean split with 14 test bottoms | High |
| Missing features set to 0 before they exist | Keeps 1991–2006 usable for price and volatility | Medium: shifts the search toward volatility (see feature groups) |
| Vote of top 10 restarts, 30% threshold, 3-day window | Cuts single-run overfit | High: 20–70% thresholds give 0.61–0.72 |
| 30-day cooldown per member (tuned) | Came out of the search | Low: it blocked the Dec 2026 re-entry |
| Choice of main model after seeing test scores | We ran six objectives and reported one | Medium: test score is slightly optimistic |
| Chart dates read to ±2 bars (Omega) and ±3 (Alpha) | Pixel fit to SPY closes, 1.3 median error | High for Omega, low for Alpha arrows |

**Known weaknesses a reviewer should press on:**

- No walk-forward retraining; one split can be lucky.
- 14 test bottoms is a small sample; the 20-day return edge is only p = 0.08.
- Signals are judged at the close they use; no slippage, costs or next-open fill.
- Price returns only, without dividends; the index, not a tradable fund, for returns.
- Yahoo ETF bars lag indices by a day; the latest reading uses Dec 17 credit data.
- The bounce condition (3.4% off the 5-day low) is price-based, so every model partly reads price.

**Open questions:**

- Does the real HY OAS, or a CDX index, beat the ETF ratio as an input?
- Does the timer improve a drawdown-buying rule when used to size, rather than to trigger?
- Can a cooldown that resets on a fresh stress peak recover misses like Dec 2026 without adding false signals?
- Is Omega’s chart reproducible live? Its posted dates since Dec 2 2026 would be the first honest test.

## How to replicate and extend

Everything is in this project’s shared folder at /mnt/project-files/bottom-timer/, and a full rerun takes about 40 minutes on 4 cores.

| Path | What it is |
| --- | --- |
| README.md | Short summary, results table and decisions |
| data/his\_markers.csv | 33 markers read off his charts, with confidence |
| data/yahoo\_adj.pkl, data/spy\_unadj.pkl | Cached Yahoo data (adjusted; unadjusted SPY for chart reading) |
| code/fetch.py | Downloads all 37 tickers from Yahoo |
| code/features.py | Builds the 28 features and the rolling z-scores |
| code/model.py | Signal rule, hindsight labels, F1 scoring, forward-return table |
| code/tune.py | Hillclimb; objectives truth, omega, robust, hybrid, major, majorhyb; GROUP env var restricts inputs |
| code/evaluate.py, eval2.py | Ensembles, simple-rule baselines, random baselines |
| code/stats.py, abl\_eval.py | Significance, sensitivity and feature-group results |
| code/final.py, current.py | Signal tables beside his dates, the current reading, the chart |
| code/tops.py | Tops model |
| code/read\_markers\_chart2.py | Pixel calibration of his chart |
| results/ | Every run’s JSON (weights, parameters, scores), CSV tables, stats.txt, ablation.txt, charts |
| deck/ | Source files and charts for the presentation |

To rerun from scratch:

```bash
python3 -m pip install yfinance pandas numpy scipy matplotlib
cd /mnt/project-files/bottom-timer/code
python3 fetch.py
python3 tune.py major 48 4000 6
python3 tune.py omega 48 4000 3
python3 eval2.py && python3 stats.py && python3 final.py && python3 current.py
GROUP=credit python3 tune.py major 24 2500 9   # one feature-group run
```

Seeds are fixed, but Yahoo revises data, so expect small differences. evaluate.py reads results/tune\_major\_s6.json and results/tune\_omega\_s3.json by name.

**Extensions, roughly in order of value:**

1. Replace the ETF credit proxies with ICE BofA HY OAS from FRED (BAMLH0A0HYM2) and IG OAS (BAMLC0A0CM), from a machine where FRED is reachable.
2. Walk-forward: retrain each January on all prior data and score only the following year.
3. Test as an overlay: buy on any 5% drawdown, and size up when the timer has fired in the last 10 days; compare return per unit of drawdown.
4. Add put/call ratios, NYSE advance–decline breadth and the VIX futures curve (VX1/VX2).
5. Make the cooldown reset when stress makes a new peak above the one that triggered the last signal.
6. Track Omega live: log his posted dates from Dec 2026 onward and score them against these labels in six months.

**For a reviewing Claude:** start with model.py (signals, score\_truth) and the Decisions table above; rerun stats.py and abl\_eval.py to confirm the significance and feature-group tables; then try extension 2, which is the fastest way to tell whether the 0.64 holds up.
