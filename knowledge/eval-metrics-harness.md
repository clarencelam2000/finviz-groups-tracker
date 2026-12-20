# Evaluation metrics harness: what every study records (2026-12-20)

**Read this with `knowledge/alpha-study-working-agreement.md` before any setup, list, scan or feature
study.** It is the standard set of measurements. The working agreement still decides how results are read
and reported. Where the two differ, § 5 says which wins and why.

**Code:** `scripts/eval_harness.py` (pure functions, tests in `tests/test_eval_harness.py`).
**Worked example:** `scripts/analyze_stockbee_v2.py` runs every pillar on the Stockbee lists, a feature
cohort and the rested-leg trades. Output: `knowledge/stockbee_v2/`. Study: `knowledge/stockbee-v2-harness-2026-12.md`.

## Where it came from

The owner shared a handoff file, "Trading Strategy Evaluation Metrics Harness & Research Rules" (made by
another AI, alongside the Stockbee v2 addendum), and asked on 2026-12-20:

> *"I think the eval metrics harness metrics and info must be added into and committed and saved into our
> codebase so we apply and use these in future as well - under wherever methodology and testing and studies
> guidelines go"*

The metric list below is that file's. The exact definitions, where it left a choice open, are ours and
are marked "our choice".

## 1. Principles

These five are the handoff's "research rules", in our words. They are not owner rulings; where one meets an
owner ruling, § 5 says how the two fit.

1. **Measure the plain baseline first.** Run the simplest form of the signal (the list, or every trigger
   with no extra filter) as the control before adding anything. Our studies already do this; keep doing it.
2. **Add or remove one feature at a time** while everything else stays fixed. Don't stack five new rules
   and try to say afterwards which one helped. (The rested-leg hill climbs showed why: a stacked rule fitted
   noise, −0.23R walk-forward.)
3. **Prefer scores and sort orders to stacks of hard cut-offs.** Keep the universe and liquidity as the only
   hard gates where you can; test features as ranks or within-day percentiles so a good setup isn't dropped
   for missing one arbitrary line. When a hard rule wins anyway (the rested-leg label did; its cohort-
   percentile versions didn't help, robustness doc finding 6), keep it and say so.
4. **Long-tail payoffs are the point.** Medians and percentiles are recorded to show how choppy a setup
   feels and what sizing it needs, never as a reason to reject a low-win-rate setup. Same as working
   agreement rule 7.
5. **Test the fill you actually use.** The handoff assumes entries at 3:55 PM ET or in the closing auction,
   which makes C[t] plus 5–15 bps a valid main fill (the owner hasn't said how he fills; our ledger's study
   fill, the close plus 0.02 ATR, is close to it). Run the next open O[t+1] and an intraday buy-stop
   max(O[t+1], trigger) as extra cuts, not replacements.

## 2. The five pillars (record per horizon)

Horizons: **5, 10 and 20 sessions** always; **1 and 3** for follow-through; **40 and 60** for position
trades. For a managed trade (stop + trailing exit), also record the same pillars over the actual hold.

### Pillar 1: return distribution and payoff shape — `distribution(r)`

| Metric | Definition |
|---|---|
| Mean and median | arithmetic mean and p50 (the gap between them shows the skew) |
| Percentiles | p10, p25, p50, p75, p90, p95 |
| Max gain, max loss | single best and worst result |
| Win rate | share of results > 0 |
| Average winner, average loser | mean of results > 0 and of results ≤ 0 |
| Payoff ratio | average winner ÷ \|average loser\| |
| Profit factor | sum of wins ÷ \|sum of losses\| |
| Expectancy | win% × avg win − loss% × \|avg loss\| (equals the mean) |
| Tail ratio | p90 ÷ \|p10\| |

Works on % returns and on R alike.

### Pillar 2: path during the hold (MFE / MAE) — `fwd_window`, `excursions`

| Metric | Definition |
|---|---|
| MFE | max(high over bars t+1..t+k) − entry, in % and in ATR (our choice: the entry bar's own range isn't counted, the fill is its close) |
| MAE | min(low over t+1..t+k) − entry, in % and ATR, reported negative |
| E-ratio | mean(MFE ÷ ATR) ÷ mean(\|MAE\| ÷ ATR) at days 1, 3, 5, 10, 20; where it peaks is where the edge is |
| Time to MFE / MAE | median sessions to the best high and to the worst low inside the window |

ATR is the simple 14-session mean true range read at entry (`analyze_radar_tails.atr`), as in every ledger row.

### Pillar 3: first-passage races — `barrier_race(s)`, `squat`

| Metric | Definition |
|---|---|
| Symmetric race | share reaching +1 ATR before −1 ATR, and share hitting neither (timeout) |
| Uneven races | +2/−1, +3/−1, +2/−1.5, +3/−1.5 ATR |
| Bracket R | R of a fixed stop / target with no timeout credit |
| Squat rate | share closing below the entry day's low within 3 and 5 sessions; share green on day +1 |

Our choices: the window is 20 sessions; a bar that touches both barriers counts as the stop (a daily bar
can't show which came first).

### Pillar 4: against the market, and risk-adjusted — `relative`, `risk_ratios`, `ulcer`

| Metric | Definition |
|---|---|
| Excess return | stock return − SPY over the same days; also − QQQ and − the stock's industry (our choice: the median of its members' returns, the stock included, so one bad print can't swing it). If the stock's return carries trading costs and the benchmark's doesn't, say so: a list's "excess" then starts about one round trip below zero, so read it against the whole-universe control |
| Beta-adjusted alpha | stock return − β × SPY return; our choice: β from the prior 120 sessions of daily returns |
| Volatility-adjusted return | return ÷ ATR% |
| Drawdown and Ulcer index | max fall from a peak, and the root mean square of the drawdown (depth and length together); for trades, on the running sum of R in date order |
| Sharpe and Sortino | mean ÷ std, and mean ÷ downside deviation (Sortino suits right-skewed setups). Our choice: per trade, not annualised, because trades overlap and differ in length. A daily equal-weight portfolio of the signals gets the annualised versions. |

### Pillar 5: running it for real — `operations`

| Metric | Definition |
|---|---|
| Signal count | names a day; share of days with none |
| Concentration | largest one-industry share of a day's names (days with 3+) |
| Turnover | names new since yesterday ÷ today's count |
| Holding overlap | names held at once for a given hold length |
| Entry cuts | C[t] + 5–15 bps (we use 10), O[t+1], buy-stop max(O[t+1], trigger) + slippage |

## 3. Testing a feature

1. **Quintiles inside the day's cohort** (`quintile_table`): each day, rank the cohort (e.g. the top 50 by the
   list's key) by **one** feature, split it into Q1..Q5, and show **all five buckets**: mean and median forward
   return, E-ratio, +2 ATR before −1 ATR. Look for a steady rise or fall, or an inner bucket that wins (an
   inverted U, e.g. Q1 holding dead buyout pins). `monotonic()` labels the shape.
2. **2D grid only after 1D** (`double_sort`): 3 × 3 terciles of two features that each passed alone, to see
   whether the second adds anything or measures the same thing.
3. **Daily rank IC** (`rank_ic`, `ic_summary`): Spearman correlation of feature rank with forward-return rank
   across the day's cohort, then its mean, IC_IR (mean ÷ std) and the share of days above zero. The handoff's
   yardstick for liquid US stocks: a mean of +0.03 to +0.06 is meaningful; IC_IR 0.3–0.5 is steady.
4. **Newey–West t on overlapping horizons** (`newey_west_t`): daily H-day forward returns share H − 1 days,
   which inflates a plain t by about √H. Use lag ≥ H − 1 (9 for 10-day, 19 for 20-day). This is for the daily
   series of a list's or a feature's forward return. It is not a reason to drop or merge trades (working
   agreement rule 6 stands).
5. **Halves and market regimes**: the repo's halves (2017–21 / 2022–26) and the tape (QQQ above / below its
   200-day, or bull / chop / bear) for every headline number.

## 4. What a study reports

Every setup or list study, on top of working agreement rules 8, 11 and 13:
- Pillar 1 on its main result, in R for a managed trade and in % excess at fixed horizons.
- Pillar 2's E-ratio by day and time to MFE / MAE (they show where the edge lives).
- Pillar 3's +1/−1 and +2/−1 races and the squat rate.
- Pillar 4: excess vs SPY and QQQ, beta-adjusted alpha, Sortino, and the drawdown / Ulcer of the summed-R curve.
- Pillar 5: signals a month, zero-signal share, largest industry share, most positions open at once.
- The entry cuts: C[t] + 10 bps, next open, buy-stop.
- For a feature: the five buckets, rank IC with IC_IR and Newey–West t, both halves.

## 5. How this sits with the owner's earlier rulings

The working agreement records rulings in the owner's own words. This file adds measurements; it doesn't
take any ruling back. Until the owner says otherwise, studies apply both like this:

| Harness says | Earlier ruling | How studies apply it |
|---|---|---|
| Newey–West t ≥ 2.0 is the minimum bar; 2.5–3.0 out of sample before live risk | Rule 4: no publication vocabulary, no p-values as the headline. Rule 9: a check is not a veto. | Compute and show the t and the IC in one line per feature. They rank features and flag ones that are likely noise. They don't veto a setup, and they're never the headline. |
| Fixed-horizon forward returns (5 / 10 / 20d) | Rule 8: a trader's entry is tested as a managed trade in R | Both. Fixed horizons for lists and features (pp view); managed R stays the main read for anything that enters a trade. |
| Keep an untouched out-of-sample period | Rule 9: tune openly; halves are a check | Tune openly, then show the halves and a walk-forward pick where one is cheap (the rested-leg dry-up cut-off). |
| Score and sort, no boolean stacks | Studies found hard labels that work (rested leg) | Test both. Keep what wins and say which. |

Whether a Newey–West t ≥ 2 should become a gate is the owner's call; it would reverse rule 4 for features.
The change would be: in `analyze_stockbee_v2.section_b`, a feature that misses |t| ≥ 2 on the 10-day IC is
dropped instead of shown.

## 6. Survivorship and universe

The handoff accepts a small survivorship bias for a $100M+ daily-dollar-volume universe over 2–5 years
(takeovers, rare large-cap collapses) and requires survivorship-free data for sub-$10M small caps. Our bars
are today's radar member lists (~2,300 $1B+ names) over 10 years, so the bias is larger than the handoff's
case. State it once per study and move on (working agreement rule 9).
