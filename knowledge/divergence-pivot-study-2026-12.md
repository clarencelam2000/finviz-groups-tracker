# Divergence pivot (PeopleWish): 10-year study (2026-12-16)

Research only. Nothing here is in the app, and per root CLAUDE.md § facts-not-advice none of it
should become a verdict chip. Scripts: `scripts/divergence_pivot.py` (pure detector, tests in
`tests/test_divergence_pivot.py`), `scripts/analyze_divergence_pivot.py` (study + live scan).
Report page with charts: `knowledge/divergence-pivot/dp_report.html` (published as an Artifact,
"Divergence pivot study"). Source: the owner's notes on PeopleWish Chart Talk 19 (YouTube
`_AMgJLNYyVQ`, Apr 17 2026), section A (his method), B (his words), C (our build notes).

## Answer

1. **As a single-stock trade on daily bars, the divergence pivot (DP) is break-even, no better
   than buying any beaten-down stock's bounce in the same sell-off.** DP line break with the
   convergence-low stop, trail-the-10SMA exit: −0.023R over 3,539 trades. Random bounce (a random
   day below the 200SMA and 25%+ off the high, buy the next PDH break, stop the 10-day low):
   −0.009R over 11,130.
2. **The market window is where the value is.** Every setup, the random bounce included, does
   better while many stocks converge at once. The market-wide count (share of the universe with a
   DP convergence in the last 20 sessions) spiked 2–7 weeks after the 2020, Jun 2022, Oct 2022,
   Oct 2023 and Apr 2025 lows. That matches his "if only a couple gave that signal it's not
   exciting". Inside those clusters DP beat the random bounce by 0.03–0.07R. Six episodes: don't
   size on it.
3. **The diagonal trendline (step 3) cost money in our version.** Buying the first PDH break after
   convergence (no line) beat waiting for the line in every variant and exit (+0.023 vs −0.023R;
   in clusters +0.073 vs +0.034R). Our line is mechanical; his are drawn by eye, the biggest gap.
4. **MACD adds little.** Same structure with the MACD checks dropped (price lower low → higher low →
   same line): −0.003R vs −0.023R overall, +0.045 vs +0.034R in clusters.
5. **Continuation (first 10SMA tag after a DP fill)**: −0.005R vs −0.048R for random 10SMA tags
   above the 50SMA, but worse half −0.058R and discovery −0.069 / holdout +0.058. Not reliable.
6. **"Needs more sideways" distance** (ATR from close to the line at convergence) does not sort
   outcomes: −0.023 / −0.022 / −0.023R for ≤1, 1–3, >3 ATR.
7. **Tight stops give the tail but lose.** Prior-day-low stop: 70 trades of 5R+, mean −0.101R, the
   same as a random PDH break (−0.102R).

## Method

- **Universe/bars:** the RMVP-TUNE harness (`analyze_rmvp_params.load`): 2,086 tickers = today's
  `industry_members.json` + a few names he mentions, Yahoo daily 2016-12 → 2026-12-16, cleaned by
  `yahoo_splits.cleaned(trim=True)`. Survivorship-biased; compare rows, not with zero.
- **Liquidity:** 20-session median dollar volume ≥ `MIN_DOLLAR_VOL_M` ($10M), not the RMVP
  study's $3 price floor. The price floor drops sell-off lows on split-adjusted prices (CVNA's
  Dec 2022 low is $0.71 after its May 2026 5:1 split).
- **Detector (`divergence_pivot.detect`)**, all causal (swing low known `SWING_K` bars later):
  swing low = lowest low with 3 bars each side; MACD = EMA12 − EMA26 line, its low = min within ±3
  bars of the price low. Divergence: price lower low vs the previous swing low, MACD higher low,
  earlier MACD low < 0, divergence low below the 200SMA and ≥ `DD_MIN_PCT` (25%) under the
  252-session high. Convergence: the next swing low higher in price and MACD (within
  `CONV_MAX_BARS` 90). Line: from the highest high of the `PEAK_LOOKBACK` (120) sessions before the
  divergence low, the least-steep descending line no later high pierces, fixed at the convergence
  confirm bar. Entry: buy stop on the line within `BREAK_MAX_BARS` (60); cancelled if price breaks
  the convergence low first, or skipped if the close was already above the line at convergence.
- **Setups:** `dp`, `price_only` (MACD checks off), `dp_noline` (first PDH break within 10
  sessions after convergence, stop = convergence low), `cont10`, baselines `rand_ctx`
  (bar/low10 stops), `rand_all`, `rand_tag10`. Random share 3%, seed via crc32(ticker) ^ 11.
- **Exits:** `ariel`, `engine` (from `analyze_r_expectancy.manage`) and `sma10` (trail the 10SMA +
  stop = his "trailed the 10"). R after `SLIPPAGE_ATR` 0.02/side. Entry-day ambiguity (bar low
  under the stop on the fill bar) is scored as a stop-out (`entry_pdh_daily`).
- **Variants run:** pairing `consecutive` (main) and `any` earlier low in the leg; line anchor
  120 vs 250 sessions. Nothing was chosen by its R; all are reported.
- **Breadth:** `events.csv` of every convergence; share of the tradeable universe per date over
  20 sessions; SPY forward 20/60/120 sessions.

## Results (trail-the-10 exit unless noted)

| Setup | n | R all | R in cluster (≥10% converging) |
|---|---|---|---|
| DP line break, convergence-low stop | 3,539 | −0.023 | +0.034 (1,014) |
| DP, first PDH after convergence | 6,571 | +0.023 | +0.073 (1,824) |
| Price-only higher low + line | 13,515 | −0.003 | +0.045 (2,545) |
| Random bounce, 10-day-low stop | 11,130 | −0.009 | +0.006 (1,682) |
| DP line break, prior-day-low stop | 3,452 | −0.101 | |
| Random PDH break, any stock | 48,657 | −0.102 | |
| Continuation, first 10SMA tag | 2,137 | −0.005 | −0.077 |
| Random 10SMA tag above 50SMA | 6,706 | −0.048 | |

Ariel and engine exits give the same ordering (Ariel: dp −0.022, dp_noline +0.020, random bounce
−0.014; cluster dp_noline +0.048). Variants: `any` pairing 2.5× the trades, similar R; 250-session
anchor −0.017R line break. Worse-half values in cluster slices are negative (−0.05 to −0.10)
because the clusters are lumpy across the two halves.

**By bottom** (entry-date windows, R per trade, trades):

| Window | DP line break | DP after conv. | Price-only | Random bounce |
|---|---|---|---|---|
| Dec 2018 low | −0.02 (79) | +0.24 (130) | +0.06 (484) | +0.28 (360) |
| Mar 2020 low | −0.21 (123) | −0.15 (333) | −0.11 (912) | −0.04 (765) |
| Jun 2022 low | −0.00 (290) | +0.03 (554) | +0.04 (637) | +0.08 (620) |
| Oct 2022 low | +0.01 (324) | +0.06 (564) | +0.09 (1,079) | +0.15 (645) |
| Oct 2023 low | +0.34 (198) | +0.61 (279) | +0.38 (529) | +0.37 (245) |
| Apr 2025 low | +0.18 (225) | +0.29 (415) | +0.22 (761) | +0.12 (475) |
| Apr 2026 (his video) | +0.08 (151) | −0.01 (286) | +0.05 (520) | −0.04 (395) |

**Breadth crossings of 10%** (first day after 40 sessions below): 2018-12-13, 2020-05-07,
2022-03-29, 2023-07-11, 2023-11-16, 2025-04-24, 2026-04-28, 2026-11-11. SPY 60 sessions later
higher in 5 of the 7 with data (misses: Mar 2022 −15.5%, Jul 2023 −4.0%). Average after crossings
+4.3% / +8.8% at 60/120 sessions vs +3.1% / +6.3% on all days. The 10% line was picked after
looking at the chart (95th percentile is 12.5%): descriptive only.

## His examples

- **NVDA 2022:** divergence Sep 29 → Oct 13, convergence Nov 3. Our line broke Dec 13 (−0.3R);
  buying after convergence (Nov 10) +0.3R; first 10SMA tag (Jan 9 2023) +4.8R.
- **CVNA 2022–23 (his first sighting):** divergence Dec 7 2022, convergence Dec 28, line break
  Jan 4 2023, out in 5 days. The 10SMA trail missed the run into July 2023.
- **META 2022:** not a DP under our rules. The Oct 27 2022 earnings gap pushed the Nov 4 MACD low
  (−13.6) below October's (−7.0): price and MACD both made lower lows, and so did the
  histogram. His read may come from another timeframe. Open.
- **April 2026 ("we converged here, big breakout"):** the cluster reached 11–12.5% of stocks in
  late Apr–May 2026. Best breakouts: PGNY (Apr 30, +5.4R, engine +9.6R), NXPI (Apr 17, +4.6R).
- New listings in the owner's notes (SPCX, SKHY, DRAM, QNT) have no 200SMA and fall outside the
  rule (notes § C).

## Live (Dec 16 2026)

SPY 11.4% under its high; 8.5% of stocks converged in the last 20 sessions. `scan` lists 75
names converged with support intact and the line unbroken: 9 within 1 ATR of the line (POWI,
FFIV, CPRT, MTRN, NOK, COHU, HWM, PL, COHR), 17 at 1–3 ATR, 49 further. Facts, not a list to buy.

## Coverage of the notes

| Concept | Status |
|---|---|
| Context (major sell-off, below 200) | Built in (gate) |
| Divergence / convergence / convergence low as risk | Built, tested |
| Diagonal line breakout, alert on the line | Built (mechanical line), tested: costs vs no line |
| Actionable vs needs-more-sideways list | Tested (no sort), shown in the live list |
| No new divergence after convergence | Built in (reset on a new lower low) |
| First touch of 10-day | Tested: unreliable |
| High tight flag / high tight pivot, bull flag (MACD positive) | Deferred: no definition |
| Many charts bottoming at once | Built: market breadth count |
| Trail the 10; sell 50% day 3–5 | Tested via sma10 and Ariel exits |
| 1% account stop, low-of-day stop | Not applicable (sizing; intraday) |
| His planned continuation scan | Partly (10SMA tag only) |

## Open / low confidence

- **Trendline fit** is the weakest link; a line through the two highest lower highs (notes § C)
  or a touch-count rule may read like his. Tracked: SPRINT `DP-LINE`.
- MACD line vs histogram; settings 12/26/9 assumed.
- The cluster threshold (10%) was set after seeing the chart.
- Daily bars only. His entries ("expansion candle", opening range) are partly intraday.
- No app change made. A DP marker on the Lookup chart or a Today-tab breadth count would be
  facts, but they are owner taste calls (SPRINT `DP-APP`).
