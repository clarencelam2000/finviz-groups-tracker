# Review: statistical validity and overfitting (bottom timer, Dec 19 2026)

Reviewer focus: leakage, train/test design, significance, labels and claims. All numbers below were computed from the cached data and the saved runs; scripts are in `reviews/scratch_methods/chk1.py` to `chk4.py`.

## Verdict

There is no mechanical look-ahead: features, z-scores and ETF alignment are clean. The headline claim, though, is not supported. "Finds bottoms far better than chance, p < 0.001" rests on a uniform-random null that any rule firing on a bounce inside a drawdown beats. Against a fairer null the model's timing is indistinguishable from a price-only rule. The learned feature weights add nothing out of sample: random weights with the tuned parameters score the same F1. So the credit, volatility and breadth story is not yet evidenced. The 2017–2026 test set has also been reused for model, objective, bounds and vote choices, so 0.64 is not a clean out-of-sample number.

## Findings

**1. The timing skill comes from the trigger structure, not the stress inputs. Severity: high.**
- Evidence (chk3.py): I kept each of the 10 main members' tuned parameters (θ, L, δ, ρ, κ, C) and replaced their weights with random weights over random feature subsets. Across 200 draws the ensemble's test F1 had a median of 0.66 and a 90th percentile of 0.69; 82% of draws scored at least 0.64.
- Evidence (chk2.py): a price-only rule with no stress inputs at all (S&P ≥5% below its 252-day high, close ≥3.4% above its 5-day low, 20-day cooldown) scores test F1 0.74, against 0.64 for the main model. On the stricter bottom-only scoring of finding 3 it scores 0.68 against 0.49.
- Evidence (chk4.py): the same price rule lands within 10 bars of 10 of the 11 Omega markers with 24 signals. The main model lands within 10 bars of 8 with 30 signals.
- Caveat: the price rule was the best of the 18 I tried. The median of the grid is about 0.52, and 5 of the 18 settings reach at least 0.64.
- Fix: make "price-only bounce rule" and "random weights, same parameters" the two required baselines. Report only the incremental gain over them, with matched signal counts.

**2. The F1 significance test uses the wrong null. Severity: high.**
- Evidence: stats.py line 20 draws dates uniformly from 2017–2026, which gives F1 0.23 and p < 0.001.
- Random dates drawn only from days at least 5% below the high give F1 0.46 and p = 0.04.
- Random dates drawn from days that also meet the 3.4% bounce give F1 0.56 (95th percentile 0.68) and p = 0.14.
- Fix: use a regime-matched null with the same signal count and minimum spacing as the model's cooldown. Report the p-value against that null, not against uniform dates.

**3. Precision is inflated by the "good bounce" rule. Severity: medium-high.**
- Evidence: model.py lines 72–76 count any signal as good if the next 20 days gain over 2% with less than 3% drawdown. That is mostly a bull-market check. If only signals within 5 bars before to 15 bars after a bottom count, precision falls from 0.64 to 0.40 and F1 from 0.64 to 0.49.
- Fix: report pure event F1 as the headline. Keep the bounce credit as a separate return metric. Also report each hit's lead or lag in days.

**4. The test set has been reused, and the trial count is large. Severity: high.**
- Evidence: tune.py lines 109–127 compute and print test F1 for every restart. METHODOLOGY.md line 100 kept or dropped the wider bounds based on out-of-sample score. Line 136 admits the objective and vote threshold were chosen after seeing test results. The feature-group ablation was also ranked on the test set.
- The saved runs hold 412 restarts across 12 runs. Their test F1 has a median of 0.56, a maximum of 0.75 and a standard deviation of 0.125.
- Inside the main run, the Spearman correlation between the training objective and test F1 is −0.00 (0.06 using train F1). Ranking restarts by the training objective does not rank them out of sample, so "top 10 by objective" is effectively a random 10. That fits finding 1.
- Fix: freeze 2023–2026 as an untouched holdout and stop printing test scores in tune.py. Count effective trials as clusters of restarts whose signal sets overlap (Jaccard similarity of signal dates ≥ 0.5), times the number of objective, bound and vote configurations tried. Deflate with a pipeline-level placebo, described under recommendation 2.

**5. Return tests ignore clustering and overlap. Severity: medium.**
- Evidence: stats.py lines 13–15 draw independent days and bootstrap single signals. The 25 test signals fall into 11 episodes (gap over 60 bars), and 13 of the 24 gaps are under 60 bars, so the 60-day windows overlap.
- An episode-level cluster bootstrap of the 20-day mean gives a 90% interval of +1.25% to +3.65%. The probability that it is at or below the 5%-drawdown baseline of 1.57% is 0.13.
- Fix: run episode (cluster) bootstrap or stationary block bootstrap for every return KPI. For the null, draw regime-matched random entries with the same spacing. State n as episodes, not signals.

**6. Label and scoring weak points. Severity: medium.**
- The 14 test bottoms are not independent: 2022 alone contributes 4 (Mar, Jun, Oct, Dec), and 2018 contributes 3.
- The hit window is asymmetric across the two halves of F1: −5/+12 for recall, −5/+15 for precision.
- The main model was tuned on 10% bottoms but its headline is reported on 8% bottoms.
- With about 11 independent episodes, one hit more or less moves recall by about 0.07–0.09, so F1 has a standard error of roughly 0.1.
- Fix: score at the episode level, with one bottom per crisis. Report a bootstrap interval on F1. Add a continuous metric: distance from the signal to the episode low, in days and in percent.

**7. Missing features filled with zero bias the pre-2007 fit. Severity: low-medium.**
- Evidence: features.py line 89 fills missing values with 0. A z-score of 0 means "average stress", yet the composite still divides by the full weight sum, so pre-2007 composites are diluted rather than renormalised. This likely explains why volatility looks strong in-sample and weak out of sample.
- Fix: renormalise over the features available on each date, or start credit-weighted models in 2008.

**8. Small boundary leak. Severity: low.**
- Evidence: training labels and "good" signals near the end of 2016 use up to 60 forward bars inside 2017.
- Fix: purge 60 bars before each test fold and embargo 30 bars after it.

**9. Leakage checks that passed.**
- ETF and index daily returns correlate 0.985 (SPY), 0.667 (HYG) and 0.887 (IWM) at lag 0, and at most 0.1 in absolute value at ±1.
- The only "lag" is the missing final ETF bar, which is forward-filled. That makes the latest reading stale, not leaky. The README's "lag by a day" wording should say that.
- Rolling windows use past data only.

**10. Trade simulation is optimistic. Severity: low.**
- Evidence: kpis.py lines 78–79 fill stops at the stop price even on gap-downs, and entry is at the signal close.
- Fix: fill at the next open, and fill stops at min(open, stop).

**11. Claims the evidence does not support.**
- "Timing result is statistically solid" and "far better than chance". See findings 1 and 2.
- "No single input dominates, so the model reads a broad stress picture." The weights are not informative (finding 1).
- "Credit carries most of the timing skill." This comes from a test-set comparison of 6 configurations, each with different tuned parameters, and random weights match it.
- "8 of 11 Omega markers matched without seeing them." A price-only rule matches 10, and random dates from drawdown days match at least 8 about 7% of the time.

## Recommended validation design

Use nested walk-forward with purging:
- Outer folds: years 2000–2026, anchored, retraining each January on all prior data. Alternatively, leave-one-episode-out over about 20 crisis episodes from 1991–2026.
- Purge 60 bars and embargo 30 bars around each fold.
- Inner loop: tune and select the ensemble on training data only.
- Pool outer-fold signals into one out-of-sample series and score that alone.

## Top 5 recommendations

1. Benchmark against the price-only bounce rule and the random-weights ensemble. Claim stress-input skill only if it beats both on pure event F1 and on episode-level returns.
2. Run the whole pipeline (hillclimb, top-10 ensemble, scoring) on placebo labels, such as bottoms circularly shifted by a random 1–5 years. The distribution of the best out-of-sample F1 it produces is the honest null for 412 restarts.
3. Freeze 2023–2026 as a holdout, remove test printing from tune.py, and move to nested, purged walk-forward.
4. Replace uniform-random p-values with regime-matched, spacing-matched nulls and episode-cluster bootstraps.
5. Make pure-bottom event F1 and signal-to-low distance the headline, and drop the "good bounce" credit from precision.
