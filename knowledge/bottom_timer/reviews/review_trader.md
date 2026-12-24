# Trader / risk-manager review: bottom timer (Dec 19 2026)

Reviewer stance: discretionary swing trader and risk manager. Scratch scripts: `reviews/scratch_trader/a1.py` to `a3.py` (cached data, 2017 to Nov 2026 test window unless stated).

## Recommendation first

1. **Stop optimizing F1 against hindsight bottoms.** It answers "did we date the low?", which nobody trades. Re-frame the timer as a **regime switch**: "is now a period where his long setups (U&R at prior-day lows and key MAs) pay better than usual?" Hillclimb on the expectancy, in R, of *his* trades inside the switch's on-windows, compared with drawdown days when it is off.
2. **The stress features have not yet earned their place.** A price-only rule with no credit or volatility input ("S&P ≥8% below its 252-day high at some point in the last 10 days, and it closes ≥3.4% above its 5-day low; 20-day cooldown") scores test F1 0.81, 20-day return +2.6%, 60-day return +5.3% (28 signals). The main model scores 0.64, +2.3% and +2.6%. Across a 12-cell grid of that rule, test F1 runs 0.41 to 0.81 (median about 0.65). So the tuned model sits inside the range of an untuned price rule. Every future result has to beat this baseline, not random dates.
3. **As an index entry, the signal does not fit his risk style.** Median entry is 4.6% (2.7 ATR) above the 5-day low. With his kind of stop (0.1 ATR under the signal day's low), 52% of main-model signals are stopped within 20 days and the median outcome is −1R. With the stop under the swing low, risk is 2.7 ATR, only 16% are stopped, and the mean is +0.45R. That is a position-trade profile, not his.
4. **The switch use case is the promising one, though not yet proven.** I ran U&R trades (undercut the prior-day low, close back above it; entry at the close; stop 0.1 ATR under the day's low; exit at the stop or after 10 days) on 13 ETFs (9 sector SPDRs, IWM, RSP, KRE, SPY). Results: **+0.46R** mean in the 20 days after a main signal (n=1,329), +0.27R on drawdown days with the switch off (n=1,231) and +0.24R on normal days. A month-clustered bootstrap puts the on-minus-off gap at a 90% CI of −0.21R to +0.58R, so it is positive 78% of the time. It is directionally right and underpowered. Rerun it on individual stocks.
5. **Treat his Omega markers as contaminated, not as a ceiling.** As drawn they show a worst 20-day return of −0.6% and 100% of 60-day returns positive across 9 markers. No live signal does that. Score them only on dates posted after Dec 2 2026.

## 1. What's wrong with the current objective

- **F1 with a lenient "good" rule rewards bounce detection.** A non-bottom signal counts as good if the next 20 days gain more than 2% with less than 3% drawdown. The ρ condition (bounce off the 5-day low) already selects for that, so precision is partly circular.
- **Forward returns from the signal close ignore the path.** Mean ret20 hides that the false signals (Feb 2020, Sep 2022, Nov 2026) cost −7% to −11%. A small-risk trader is stopped long before day 20. What matters is the R-outcome with a real stop, not the close-to-close return.
- **Opportunity cost is not measured honestly.** `missed_rally60` measures from the exact low, which no one can buy. It should measure from what a practical alternative entry would have got.
- **There is no exposure framing.** He does not buy the index on the signal. He changes how many setups he takes and how big. The objective should measure that.
- **The cooldown is a hidden P&L lever.** The 30-day cooldown blocked the Dec 2026 re-entry after the failed Nov 11 signal. A trader re-enters after a failed bottom; the model can't.
- **Code issues in `kpis.py` (draft):**
  - `simulate` fills stops at the stop price even when the open gaps through it, which is optimistic.
  - The 5% and 8% index stops are irrelevant to him.
  - Equity drawdown is computed per trade, not marked to market.
  - Nothing is in R units.
  - `above_low` and `low_after` look 20 days ahead. That is fine as a diagnostic but must never enter the objective.

## 2. KPIs to report for every signal set (ranked)

Entry is the **next open** (E_o) unless stated, with the signal close (E_c) as a sensitivity check. ATR is the 14-day ATR at t. Three stop rules: Stight = low[t] − 0.1·ATR; Sswing = min(low[t−4..t]) − 0.1·ATR; no stop. Horizons H ∈ {5, 10, 20, 60}. R = (exit − E)/(E − S).

1. **Expectancy in R**, E[R_H], under Stight and Sswing: exit at the stop (filled at min(open, stop) on a gap) or at close[t+H].
2. **Stop-out rate**: share with low ≤ S within H days, and the median day it happens.
3. **Risk distance**: (E − S)/E, and in ATR units. This tells him whether the signal is tradable at his size.
4. **Tail loss**: p10 of R_H and of ret_H; the worst trade; CVaR10, the mean of the worst 10%.
5. **Distribution**: min, p10, median, mean, p90 and max of ret_H and R_H. Report median and mean side by side, because n is about 25 and the mean is fragile.
6. **MAE_H**: min(low[t+1..t+H])/E − 1, plus the share with MAE worse than −1 ATR and worse than −3%.
7. **MFE_H, and MFE/|MAE|**: how much the trade gives before taking back. MFE in R shows whether a 2R or 3R target is realistic.
8. **Hit rate and payoff ratio**: P(R > 0), and mean win ÷ |mean loss|. Profit factor = Σwins ÷ |Σlosses|.
9. **Time under water**: days until the first close ≥ E, and the share never recovered by H.
10. **Rally given up (lateness)**: E/min(low[t−20..t]) − 1, which is how much of the bounce was already gone. Also in ATRs.
11. **Early-vs-late cost**: ret from E to close[t+H] minus ret from the first close ≥5% below the 252-day high (in the same episode) to the same exit date. This is the cost or benefit of waiting for the signal instead of acting at the first 5% drawdown.
12. **Missed-episode upside**: for each drawdown episode of 8% or more with no signal from its low to low+20 days, the 60-day return from the close of the first day 3% above the low. This is attainable upside, not the upside from the exact low.
13. **Switch lift (regime KPI)**: mean R of his setup events (U&R at prior-day low, and at the 21EMA or 50SMA, with his stop) inside on-windows [t+1, t+20] minus the same on drawdown days (≥5% below high) with the switch off. Report it with a month-clustered bootstrap CI.
14. **Switch stop-rate lift**: the same comparison for the stop-out rate. Fewer stop-outs is how a switch earns its keep for a tight-stop trader.
15. **Exposure overlay**: take a book of U&R trades at 0.5% risk each, with the risk multiplier set to 2× in on-windows and 1× otherwise. Report CAGR/MaxDD (MAR), the worst month and the longest equity drawdown, against a constant 1× book and a book with 2× on all ≥5% drawdown days, matched on average exposure.
16. **False-signal cluster cost**: the sum of R over trades taken in on-windows that ended below entry 20 days later. Also the maximum number of consecutive failed signals.
17. **Signal rate and time-on**: signals per year, the % of days on, and per-decade counts. Use these as constraints.
18. **Gap cost**: E_o/E_c − 1. The main model's median is +0.15% and Omega's +0.56%. This is small, but report it.

## 3. Objective functions to hillclimb

**A. Switch lift (recommended).**
J_A = mean_on(R) − mean_offDD(R) − 0.5·sd_decades(lift) − λ·|feat|

Here R comes from his setup events across a stock universe with his stop and a 10-day exit, and sd_decades is taken across 2000–08 and 2009–16 (2017+ held out).

Constraints:
- 8% ≤ share of drawdown days on ≤ 40%;
- at least 1.5 signals a year in every training decade;
- at least 300 on-window events per decade;
- the lift's lower 25% cluster-bootstrap bound must be above 0.

**B. Tail-aware index trade.**
J_B = median(R20 | Sswing) − 0.5·|CVaR10(R20)| − 0.2·stoprate − λ·|feat|

Constraints:
- n ≥ 2 a year per decade;
- median risk distance ≤ 2.5 ATR;
- the robust form (mean − 0.5·sd across decades).

**C. Overlay MAR.**
J_C = MAR(book with switch multiplier) − MAR(exposure-matched drawdown multiplier)

The constraint is that average exposure is equal across the two books. This is closest to the P&L but noisiest.

**Choose A.** It measures the thing he would actually change (how aggressively he takes his own setups), it has thousands of events rather than 25, and the drawdown-day comparison is built in, so a switch that just means "the market is down" scores zero. Use B as a guardrail (report it and require it ≥ 0), and use C only for the final presentation.

## 4. Baselines every result must face

1. **Price-only bounce rule** (above): drawdown ≥ X within 10 days, close ≥ ρ above the 5-day low, cooldown. Use the same ρ and cooldown the model uses. This isolates what the credit and volatility inputs add. It is currently the bar to beat.
2. First close ≥5%, 7% and 10% below the 252-day high (early entry).
3. A random date drawn from days matched on drawdown depth bucket and on the bounce condition (both true), not just "any day 5% down".
4. VIX rules: VIX > 30, then the first close back below its 10-day mean; VIX/VIX3M back into contango (exists).
5. RSI14 < 30 then > 35 in a 7% drawdown (exists).
6. Follow-through day: day 4 or later of a rally attempt off a low, S&P +1.25% or more on volume above the prior day. This is the discretionary-trader standard.
7. Unconditional and "every drawdown day" setup expectancy (for KPI 13).
8. His Omega markers: report them for reference, and score only the posts after Dec 2 2026.

## 5. Practical concerns

- **Entry**: the signal is known at the close. Use the next open as the base case. ETF inputs lag a day on Yahoo, so for features computed from ETF data, check that day t really only uses t−1 or earlier data, or use t+1.
- **Outcome instrument**: use SPY total return (tradable, with dividends), plus IWM and RSP, because small caps and equal weight are where swing setups live. QQQ is not cached; add it. The best outcome for him is a breadth of individual stocks: the share of S&P 1500 names that make a +2R move before −1R after the signal, using point-in-time constituents to avoid survivorship.
- **Sample size**: 25 test signals form about 14 independent episodes. Quote medians, clustered CIs and episode-level counts. Do not quote p = 0.08 as an edge.
- **Walk-forward**: retrain yearly, and report the distribution of yearly lift, not one split. Also report the number of objective variants tried, so the reader can discount for selection.
- **What a firm needs before trusting it**:
  - beats the price-only bounce rule out of sample, on a pre-registered objective;
  - positive switch lift in at least 2 of 3 decades;
  - a live paper record of 6–12 months, with signals timestamped before the open;
  - capacity and cost assumptions;
  - a kill rule (for example, 3 consecutive failed on-windows, or a rolling lift below 0 over 24 months);
  - a one-page spec with no thresholds chosen after seeing test data.

Research only; every threshold above is the reviewer's choice, not a rule Clarence set.
