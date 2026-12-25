# tsfresh's generic time-series features vs our hand features and the chart models (leader-greens next/tsfresh, 2026-12-24)

> **Erratum (review, 2026-12-24; this report is otherwise the study's unchanged text).** A third blend control, the hand
> score alone as a per-date rank, reaches 0.768 on RS 90 (0.757 as a probability; another seed's alone 0.772), so the
> blend "gains" are mostly per-date ranking plus seed-to-seed spread; bagging's own gain is within that spread
> (`seed_control3.py` → `out/res_seed_control3.csv`). The strict residual (the echo lead) subtracts a leave-one-block-out
> fit that uses later years: not live-computable as measured.

The question (the owner's "cast a wide net"): does an automatic, generic time-series feature set (tsfresh: autocorrelation,
entropy, FFT, change quantiles, trend fits, peaks, energy by chunk, ...) find anything that our ~140-340 hand features and the
chart study's models miss? Research only. Every definition, threshold, sample and model choice is OURS unless it says owner.
Owner rules used: the U&R stop 0.1 ATR under the entry day's low (main read) and the prior-day low as a stop option. No
portfolio sim was run, so his "less than 0.5% risk per trade" rule is context only. Survivorship, stated once: the panel is
today's 2,308 radar names, so names that died are missing.

## Headline

1. **tsfresh rebuilds what our hand features already know. It adds no ranking skill once a fair control is applied.**
   Generic set (liquid stocks with RS >= 80, every 10th session), walk-forward test 2020-26, same blocks as the chart study.
   New 52-week closing high within 60 sessions (n 46,270, base 68.7%): hand LightGBM AUC **0.761**, tsfresh-only 0.743,
   hand + tsfresh **0.762**, chart study's hand model 0.758, 1D-CNN 0.725. RS >= 90 at +63 (base 30.8%): hand 0.757,
   tsfresh 0.722, hand + tsfresh 0.757. The +2/-1 ATR race and the top fifth of 60-day return rank are near flat for
   every model (AUC 0.50-0.52).
2. **Blending looks like a gain, but the control shows it is only noise averaging.** A 50/50 blend of the hand model and
   tsfresh gives RS 90 AUC 0.767 vs 0.757. A blend of the hand model with *the same hand model on other seeds* (no new
   information) gives **0.772**. New high: 0.759 for the tsfresh blend vs 0.760 for the control. On option 1's 15% breaks the
   picture is the same: blend 0.613 vs control 0.610 (new high in 60), 0.663 vs 0.665 (2x leg), 0.799 vs 0.797 (RS 90).
   This control was missing from the chart study's blend result (its sequence + hand blend reached 0.772 on RS 90, the same
   as our seed control). So that "+0.014" should be read as noise averaging too.
3. **Strict residual test: almost nothing left.** We took the tsfresh score's rank and removed what a model of the 141 hand
   features predicts of it (leave-one-block-out, as in the chart study's explain.py). The hand features explain 77% of the
   tsfresh new-high score and 61% of its RS-90 score. Residual AUC: **0.516** (new high) and **0.515** (RS 90), against
   0.495 / 0.486 for the seed control and 0.508 / 0.514 for the 1D-CNN. The simpler "residual on the hand score" test (0.57)
   is an artifact: the no-information control also scores 0.55-0.56 on it.
4. **The one thing left is weak.** tsfresh's 60-day return-rank head is barely explained by our features (R^2 0.04). It
   reads return autocorrelation and time-reversal asymmetry, which correlate at most 0.10 with any hand feature. Through the
   chart study's entry, its strict residual's top fifth earns **+0.31R vs +0.04R** for the bottom fifth (n 9,348 / about 9,350
   deduped trades; owner stop, 50SMA exit). The seed control earns -0.06R. But the spread is +1.70R in 2025 and between
   -0.23R and +0.28R in the other six years (4 of 7 positive). It is +0.04R in 2020-21 and +0.35R in 2022-26, and only
   +0.04R in the down tape. Without the single biggest trade it falls to +0.20R. Its median 60-day return is no better (1.2%
   vs 1.7%). This is a lead to watch, not an edge.
5. **On breaks, the four green flags still beat everything** (15% breaks, test n 4,216): new high in 60, AUC greens 0.618
   vs tsfresh 0.582, event LightGBM 0.592, hand + tsfresh 0.580. Not-a-final-top 250: 0.617 vs 0.508 vs 0.548. Inside each
   green-flag level of 2+, tsfresh is a coin flip (AUC 0.50-0.53 on new high in 60). E5 R by per-year fifth: greens +1.05R
   (top fifth) vs +0.28R (bottom fifth). Greens blended with tsfresh: +1.24R vs +0.18R, but that lift is 2020-21 only (2022-26:
   +0.95R vs +0.97R for greens alone at the top). 10% breaks show the same pattern.

Verdict, in the owner's terms: not "no edge". tsfresh's features are real and predictive (AUC 0.72-0.78 on their own), but
they are our features in other clothes: RS-line drawdown, distance from and days since the high, volatility. With a fair
control, nothing they hold beyond our set reliably ranks better or pays more R. Our hand set already covers the wide net
tsfresh casts on these five series.

## Method (all ours unless marked)

- **Scripts** (each has a Rerun block): `tsf_build.py` (series + features), `tsf_model.py` (walk-forward models),
  `tsf_analyze.py` (every metric family; `generic`, `events evNN`, `features`, `evfeatures evNN`, `stack`),
  `tsf_resid_years.py` (year, half and tape split of the strict residual). Feature files (471 MB) are on local disk at
  `/home/claude/tsfdata/` and are rebuilt by `tsf_build.py` (~45 min on 2 processes).
- **Rows** (same as the chart study, subsampled for time): the chart study's generic set (`next/chart/data/meta_generic`:
  every 5th session from row 260, liquid by lg_core = 50-day $ volume >= $20M and price >= $5, app RS >= 80, not SPY or QQQ).
  We kept **every 2nd sample date**, so every 10th session: **59,162 rows**, 46-48k in the 2020-26 test years. The whole
  cross-section on each kept date is retained, so per-date ranks and quintiles work. Events: every option 1 break, 15%
  (`events_15b`, 4,989) and 10% (`events_10b`, 6,816).
- **Series** (each window ends at the decision close t): `ret` log close return; `chi` close vs the window's own closing
  high (log); `vol` volume vs its own 50-day average that day (log); `rng` day range / prior day's ATR14; `rs` RS line =
  close / SPY (log, relative to its value at t). Owner's RS line is close / SPY. The chart study used QQQ; we followed the
  brief. Each series is read over the last **120 and the last 60 sessions**.
- **Calculators**: a curated subset of tsfresh 0.22 `EfficientFCParameters`, **75 values per series per window, so 1,500
  features a row** (after dropping constant or >5%-missing ones: generic 1,467, 15% breaks 1,459). The full Efficient set costs about 70 ms
  per series here, about 0.7 s a row, or 11+ hours for the generic rows on 2 cores. So we dropped
  friedrich_coefficients, max_langevin_fixed_point, augmented_dickey_fuller, ar_coefficient, number_cwt_peaks,
  query_similarity_count, has_duplicate*, value_count, sum_of_reoccurring* and benford. We thinned change_quantiles (60 to
  16 corridors), agg_linear_trend (48 to 12), fft_coefficient (400 to abs of coefficients 1-10), cwt_coefficients (60 to 8),
  symmetry_looking and large_standard_deviation (3 each). Kept whole: autocorrelation 1-9, partial autocorrelation 1-5,
  aggregated autocorrelation, binned / permutation / Fourier entropy, Lempel-Ziv complexity, FFT aggregates, Welch density,
  linear trend, counts and longest strikes vs the mean, peaks, crossings, ratio beyond r sigma, first/last location of
  max/min, index mass quantile, energy ratio by chunks, c3, time-reversal asymmetry, cid_ce, quantiles and moments. Full
  list: `CURATED` in `tsf_build.py`. For speed, the calculators are called directly and change_quantiles / agg_linear_trend
  are vectorised. `python3 -I tsf_build.py check` proves **750 of 750 columns equal tsfresh.extract_features, 0 mismatches**.
- **Folds (identical to the chart study)**: generic blocks 2020-21, 2022-23, 2024-25 and 2026. Each block trains on rows with
  t <= its first session - 63. Events: yearly 2020-26, trained on events with t <= the year's first session minus the label
  horizon (60 / 120 / 250 / 63).
- **Feature selection inside training folds only**: tsfresh `calculate_relevance_table` (the engine of select_features;
  Mann-Whitney for binary labels, Kendall for the return rank; FDR 0.05, Benjamini-Yekutieli) on the training rows of that
  fold (sampled to 20k rows for time). We kept the 300 relevant features with the smallest p (cap ours). Relevant counts:
  generic new high ~900-1,000, RS 90 ~930-1,060, return rank 270-340, race 24-300. Events: 15% breaks, not-final-top had
  **0 relevant features in the 2020 and 2021 training years** (so tsfresh has no score there), 77-1,014 elsewhere
  (`out/nsel_*.json`).
- **Models**: LightGBM with the chart study's parameters (`hand_models.py`; events: 15 leaves, 40 min child, 300 trees).
  `hand` = 141 hand features (generic) or the event table's ~340 (events), retrained on the same rows. `tsf` = selected
  tsfresh features only. `hand_tsf` = both. `hand_bag` = **control**: the hand model with other random seeds (2 generic, 3
  events), averaged. Reused from the chart study on the same rows: `hand_full` (its hand model trained on every generic
  row), `seq120` (1D-CNN, mean of 3 seeds), `greens4` and `hev_*` (its event LightGBM).
- **Blends**: per-date (generic) or per-year (events) percentile-rank mean, no fitting. **Stack** (2022+, hand + tsfresh
  + 1D-CNN score): trained only on 2020+ rows where the CNN score is out of sample, so it is short of history.
- **Residual tests**: (a) the simple one: per-date OLS of the tsfresh score's rank on the hand score's rank. It is biased up
  by the hand model's own estimation noise, and the control shows this. (b) the strict one, as the chart study's explain.py:
  score rank minus a leave-one-block-out LightGBM prediction of it from the 141 hand features.
- **R through entries**: the chart study's entry. First honest U&R of the prior-day low within 20 sessions (low under the
  prior low, close back above it), filled at that day's close, full stop x exit menu (`UR_R_*`). Per-date quintiles of each
  score, trades deduped by (ticker, entry bar) inside each quintile. Events: E5 (first honest U&R after the break) by
  per-year quintile.

## Results

### Family 7, ranking: generic, test 2020-26 (`out/res_rank_generic.csv`, `res_rank_generic_years.csv`, `res_calib_generic.json`)

| label (base) | score | AUC | lift@10% | top 10 a day | per-date IC | 2020-21 / 2022-26 | up / down tape | Brier / ECE |
|---|---|---|---|---|---|---|---|---|
| new high in 60 (68.7%) | hand | 0.761 | 1.35x | 93.1% | 0.429 | 0.799 / 0.755 | 0.776 / 0.734 | 0.182 / 0.057 |
| | tsfresh only | 0.743 | 1.30x | 92.0% | 0.397 | 0.777 / 0.734 | 0.763 / 0.700 | 0.181 / 0.044 |
| | hand + tsfresh | **0.762** | 1.35x | 92.4% | 0.427 | 0.797 / 0.755 | 0.776 / 0.734 | 0.180 / 0.054 |
| | hand_full (chart study) | 0.758 | 1.34x | 93.4% | 0.429 | 0.796 / 0.756 | 0.774 / 0.747 | 0.184 / 0.063 |
| | seq120 1D-CNN | 0.725 | 1.31x | 91.8% | 0.399 | | | 0.185 / 0.037 |
| | blend hand + tsfresh | 0.759 | 1.35x | 93.9% | 0.431 | | | |
| | CONTROL blend hand + hand (seeds) | 0.760 | 1.35x | 93.6% | 0.434 | | | |
| | blend hand_full + tsfresh + CNN | 0.760 | 1.34x | 93.4% | 0.432 | | | |
| RS >= 90 at +63 (30.8%) | hand | 0.757 | 2.51x | 89.5% | 0.430 | 0.747 / 0.766 | 0.755 / 0.765 | 0.174 / 0.044 |
| | tsfresh only | 0.722 | 2.27x | 83.7% | 0.375 | 0.718 / 0.730 | 0.715 / 0.749 | 0.192 / 0.077 |
| | hand + tsfresh | 0.757 | 2.52x | 88.3% | 0.426 | 0.749 / 0.766 | 0.752 / 0.773 | 0.174 / 0.046 |
| | hand_full | 0.759 | 2.54x | 89.5% | 0.429 | | | 0.173 / 0.043 |
| | seq120 | 0.723 | 2.42x | 88.7% | 0.402 | | | |
| | blend hand + tsfresh | 0.767 | 2.53x | 88.3% | 0.429 | | | |
| | **CONTROL blend hand + hand (seeds)** | **0.772** | 2.52x | 89.5% | 0.436 | | | |
| | blend hand_full + CNN | 0.772 | 2.58x | 90.4% | 0.437 | | | |
| | blend hand_full + tsfresh + CNN | 0.771 | 2.56x | 89.5% | 0.435 | | | |
| +2/-1 ATR race (33.6%) | hand / tsfresh / hand + tsfresh | 0.510 / 0.506 / 0.503 | ~1.0x | 32-34% | 0.01-0.02 | | tsfresh 0.530 in down tape (hand 0.466) | |
| 60-day return top fifth (25.1%) | hand / tsfresh / hand + tsfresh | 0.523 / 0.503 / 0.517 | 1.15 / 1.08 / 1.13x | 29.1 / 29.4 / 27.0% | 0.031 / 0.009 / 0.025 | | | |

By year (new high in 60), hand + tsfresh vs hand: within 0.003 in every year 2020-26. tsfresh alone trails the hand model in
6 of 7 years on new high (2026 ties: 0.785 vs 0.784) and in all 7 on RS 90. Stack 2022+ (`out/res_stack_2022plus.csv`,
trained on 2020+ only): hand + tsfresh + CNN score 0.731 / 0.759, without the CNN score 0.739 / 0.757 (new high / RS 90),
against 0.755 / 0.766 for the hand model with full history. Adding the CNN score to the stack does not help.

How much of tsfresh is ours (`out/res_explain.json`): per-date rank correlation tsfresh vs hand 0.80 (new high), 0.72
(RS 90), and tsfresh vs the 1D-CNN 0.80 / 0.72. Hand features explain 77% / 61% / 4% of the tsfresh score (new high / RS 90
/ return rank). Inside hand + tsfresh, tsfresh features take 22% (new high), 14% (RS 90), 8% (return rank) and 2% (race) of
the split gain, yet the AUC does not move. They act as substitutes for hand features, not additions.

### Residual tests (the "does it know anything new" question)

| test | new high in 60 | RS 90 at +63 | race | 60-day return rank IC |
|---|---|---|---|---|
| simple residual: tsfresh on hand score | 0.570 | 0.575 | 0.505 | 0.004 |
| simple residual: CONTROL (hand seeds on hand) | 0.550 | 0.563 | 0.498 | 0.021 |
| **strict residual: tsfresh minus hand-feature explanation** | **0.516** | **0.515** | 0.507 / 0.500 | -0.013 / 0.001 / -0.017 |
| strict residual: CONTROL hand seeds | 0.495 | 0.486 | 0.498 / 0.495 | -0.036 / -0.047 / -0.074 |
| strict residual: 1D-CNN (same method) | 0.508 | 0.514 | 0.505 / 0.504 | -0.017 / 0.007 / -0.010 |

The strict residual is a hair above the control on the label it was trained for (+0.02 AUC), and flat on everything else.

### Families 2-6 through the chart study's entry, generic (`out/res_quintiles_generic.csv`, `res_dist_generic.json`, `res_resid_rank60_years.csv`)

Return-rank head, per-date fifths, owner stop (0.1 ATR under the U&R day's low), 50SMA close exit:

| score | Q5 R (n) | Q1 R | win / avg win / avg loss (Q5) | 5R+ / 10R+ / max (Q5) | PF Q5 | 2020-21 Q5 / Q1 | 2022-26 Q5 / Q1 | up tape Q5 / Q1 | down tape Q5 / Q1 |
|---|---|---|---|---|---|---|---|---|---|
| hand (same rows) | +0.204 (9,331) | +0.025 | 23.8% / +4.10 / -1.01 | 4.4% / 2.5% / 733R | 1.27 | +0.228 / +0.149 | +0.197 / -0.015 | +0.297 / +0.103 | -0.168 / -0.280 |
| tsfresh only | +0.321 (9,338) | +0.065 | 24.1% / +4.50 / -1.01 | 4.3% / 2.3% / 733R | 1.42 | +0.107 / +0.212 | +0.391 / +0.017 | +0.466 / +0.167 | -0.251 / -0.332 |
| hand + tsfresh | +0.210 (9,326) | -0.018 | 23.5% / +4.18 / -1.01 | 3.9% / 2.2% / 733R | 1.27 | +0.119 / +0.052 | +0.240 / -0.041 | +0.312 / +0.088 | -0.199 / -0.431 |
| hand_full | +0.319 (9,316) | -0.000 | 24.2% / +4.45 / -1.00 | 4.3% / 2.4% / 733R | 1.42 | +0.179 / +0.089 | +0.365 / -0.029 | +0.444 / +0.097 | -0.181 / -0.375 |
| blend hand_full + tsfresh | +0.322 | -0.018 | | | 1.43 | +0.170 / +0.083 | +0.372 / -0.051 | | |
| CONTROL blend hand_full + hand seeds | +0.366 | -0.026 | | | 1.48 | | | | |
| strict residual of tsfresh | +0.310 (9,348) | +0.037 | 22.0% (Q1 21.8%) | | | spread +0.04 | spread +0.35 | spread +0.33 | spread +0.04 |

Median R is -1.0 everywhere: this is a tight-stop, long-tail entry with a 20-24% win rate. The same 733R trade sits in most
top fifths; without it every Q5 drops about 0.08R (tsfresh spread ex-max +0.18, hand_full +0.24). Year spreads, Q5 minus Q1,
2020-2026: tsfresh -0.15, -0.06, +0.09, -0.15, +0.31, **+1.78**, -0.24; hand_full +0.15, +0.04, +0.05, -0.29, +0.05, +1.77,
+0.19; tsfresh strict residual +0.10, -0.03, +0.10, -0.16, +0.28, +1.70, -0.23.

Stop menu, Q5 minus Q1 (50SMA exit unless noted), tsfresh / hand_full / blend / control: owner stop +0.26 / +0.32 / +0.34 /
+0.39; prior-day low +0.42 / +0.71 / +0.77 / +0.88; day low +0.25 / +0.38 / +0.38 / +0.49; swing low +0.11 / +0.16 / +0.16
/ +0.16; 7% +0.10 / +0.16 / +0.16 / +0.18; 1 ATR +0.25 / +0.25 / +0.29 / +0.30; 2 ATR +0.13 / +0.15 / +0.14 / +0.14.
Owner stop exits: 21EMA +0.05 / +0.09; 3-ATR chandelier +0.16 / +0.17; 60-session time +0.05 / +0.24. Stops >= 0.1 ATR
check: identical (the close fill puts every owner stop at least 0.1 ATR away). tsfresh's R spread is never better than the
hand model's or the control's under any stop.

Paths, opportunity and leadership by fifth (return-rank head): new high in 60, Q5 vs Q1: tsfresh 64.7% vs 66.5%, hand
65.5% vs 63.9%. RS 90 at +63: tsfresh 30.9% vs 37.2%. Median 60-day excess vs QQQ: tsfresh -3.0 vs -3.3 points, hand -2.6
vs -4.3. So tsfresh's return head does not find faster or bigger movers on returns; its R edge comes from the shape of the
U&R trade. The new-high head repeats the chart study's trap (top fifth hits a high 89% of the time but earns about 0R: Q5
+0.08R vs Q1 +0.15R for tsfresh, +0.02 vs +0.14 for hand_full). Trader side: every fifth has about 9,300 deduped entries,
so no score starves the trader.

### Events: option 1 breaks (`out/res_rank_ev15.csv`, `res_rank_ev10.csv`, `res_quintiles_ev*.csv`, `res_dist_ev15.json`)

15% breaks, test 2020-26:

| label (base) | greens4 | event LGBM (chart) | hand (retrained) | tsfresh | hand + tsfresh | 1D-CNN | blend hand + tsfresh | CONTROL blend hand + hand seeds | blend greens + tsfresh |
|---|---|---|---|---|---|---|---|---|---|
| new high in 60 (43.3%) | 0.618 | 0.592 | 0.582 | 0.582 | 0.580 | 0.579 | 0.613 | 0.610 | **0.622** |
| new high in 120 (59.8%) | **0.607** | 0.552 | 0.550 | 0.543 | 0.542 | 0.553 | 0.577 | 0.582 | 0.593 |
| not a final top 250 (73.2%) | **0.617** | 0.548 | 0.536 | 0.508 (2022+) | 0.524 | 0.525 | 0.587 | 0.585 | 0.597 |
| 2x leg in 250 (22.0%) | 0.638 | 0.621 | 0.622 | 0.604 | 0.603 | 0.555 | 0.663 | **0.665** | **0.666** |
| RS >= 90 at +63 (36.7%) | 0.706 | **0.805** | 0.797 | 0.775 | 0.794 | 0.618 | 0.799 | 0.797 | 0.792 |

Halves (2020-21 / 2022-26) for tsfresh: 0.593 / 0.583 (new high in 60), 0.560 / 0.657 (2x leg), 0.781 / 0.774 (RS 90). The
tsfresh score's AUC inside each green-flag level (new high in 60, 0..4 greens): 0.625, 0.544, 0.499, 0.529, 0.514. It helps
only among 0-green breaks. Strict-ish residual (tsfresh on hand + hand seeds): 0.520-0.578. Most of that is the same
estimation-noise artifact the generic control showed.

E5 R (owner stop, 50SMA exit) by per-year fifth, Q1..Q5:

| score | Q1 | Q2 | Q3 | Q4 | Q5 | 2020-21 Q5 / Q1 | 2022-26 Q5 / Q1 | new high 120 Q5 / Q1 | final top Q5 / Q1 | 120d excess vs QQQ Q5 / Q1 |
|---|---|---|---|---|---|---|---|---|---|---|
| greens4 (ties broken by event LGBM) | +0.28 | +0.26 | +0.16 | +1.05 | +1.05 | +1.27 / -0.23 | +0.97 / +0.47 | 71% / 45% | 18% / 38% | -1.8 / -5.2 |
| tsfresh (new high 120 head) | +0.45 | +0.36 | +0.48 | +0.69 | +0.82 | +1.58 / +0.53 | +0.54 / +0.42 | 65% / 53% | 23% / 32% | -8.9 / -1.1 |
| tsfresh (2x leg head) | +0.30 | +0.24 | +0.43 | +0.59 | +1.24 | +3.24 / +0.03 | +0.50 / +0.40 | 63% / 53% | 24% / 32% | -13.3 / -1.1 |
| blend hand + tsfresh (2x leg) | +0.28 | +0.32 | +0.37 | +0.47 | +1.37 | +3.08 / -0.04 | +0.73 / +0.40 | | | |
| CONTROL blend hand + hand seeds (2x leg) | +0.32 | +0.41 | +0.63 | +0.42 | +1.02 | +2.21 / -0.15 | +0.57 / +0.49 | | | |
| blend greens + tsfresh (new high 120) | +0.18 | +0.33 | +0.54 | +0.51 | +1.24 | +2.04 / -0.11 | +0.95 / +0.29 | 69% / 46% | 19% / 36% | |

EV notes, E5 top fifth: greens 28.4% win, avg win +6.3R, avg loss -1.04R, 5R+ 5.8%, 10R+ 3.4%, PF 2.41. tsfresh 2x-leg
head: 22.4% win, avg win +9.2R, 5R+ 5.9%, 10R+ 4.2%, max 230R, PF 2.53. Its fatter tail comes from volatile names (median
120-day excess vs QQQ -13 points): more lottery tickets, mostly in 2020-21. Stop menu (Q5 minus Q1): tsfresh 2x-leg head
+0.94 (owner stop), +2.13 (day low), +0.27 (1 ATR), +0.17 (7%), +0.20 (2 ATR). Greens +0.77 / +1.60 / +0.28 / +0.33 / +0.15.
10% breaks (n 5,918 test): same order. New high 60 greens 0.588, event LGBM 0.571, tsfresh 0.556, hand + tsfresh 0.565;
blend 0.598 vs control 0.597. tsfresh new-high head E5 Q5 +0.21R vs Q1 +0.64R (reversed).

### Which tsfresh features carry the score, in trader words (`out/res_features.csv`, `res_features_ev15.csv`)

| tsfresh feature (series, window) | in trader words | closest hand feature (abs Spearman) | in disguise? |
|---|---|---|---|
| rs quantile 0.9 / maximum (120 and 60) | how far today's RS line is below its 120-day best | RS-line drawdown 126 (0.83-1.00), 63 (0.89-1.00) | yes |
| chi last / first location of maximum (120, 60) | how many days ago the last closing high in the window was | days since the 52-week high (0.77-0.88) | yes |
| rs quantile 0.1, rs abs_energy, rs mean (120) | how far today's RS line is above its 120-day low / average | % above the 150SMA / 100SMA (0.75-0.91) | yes |
| chi index mass quantile 0.9 (60) | how late in the window price spent its time near highs | 21EMA over 50SMA (0.77) | mostly |
| ret quantiles 0.1/0.9, mean of 5 biggest moves, change-quantile var (120, 60) | size of typical big up/down days | 63-day volatility / ATR% (0.84-0.96) | yes |
| rs mean_change, time-reversal asymmetry (events) | RS line's average daily change over 120 days | 126-day return (0.87-0.89) | yes |
| chi / ret FFT abs coefficient 10 (2x-leg head on breaks) | how choppy the path is day to day (high-frequency energy) | % above the 200SMA (0.74), 63-day volatility (0.58-0.62) | partly |
| rng energy ratio, agg-linear-trend of range (120) | is the daily range expanding late in the window vs early | ATR% vs its 63-day average (0.19-0.53) | partly; univariate AUC 0.51-0.55, IC -0.04 |
| ret autocorrelation lag 5 / lag 8, partial autocorrelation lag 5, time-reversal asymmetry lag 1 (120) | do returns echo a week or so later; are up moves sharper than down moves | none (max 0.10, with 60-day correlation to SPY) | **new**, but weak: AUC 0.48-0.53, per-date IC with 60-day return rank -0.02..+0.02 |
| vol change-quantile mean (top 20% corridor), vol partial autocorrelation lag 5 | on heavy-volume days, does volume keep rising or fade; does volume echo weekly | 63-day volatility (0.18), % from 52-week low (0.09) | **new**, weak (IC +0.015 / -0.012) |

The new ones (the return-echo and volume-echo features) are what the return-rank head and its R-only residual lean on. They
are genuinely outside our hand set, and each one alone is nearly flat.

## Concept / why it might make money / evals (per finding)

**Finding 1: a generic feature factory (tsfresh) does not beat our hand features, and adding it changes nothing.**
- CONCEPT: Instead of naming what to measure, run 75 standard statistics over five series of the last 60 and 120 sessions:
  returns, distance from the window high, volume vs average, range vs ATR, and the RS line. That gives 1,500 numbers per
  stock-day, and the model keeps whichever turn out to matter in training years only.
- WHY IT MIGHT MAKE MONEY: our hand features come from how traders already think. A blind statistics library might find
  a regularity no trader names, like a rhythm in returns or volume, a change in how choppy the path is, or an asymmetry
  between up and down days. That would be uncrowded information.
- EVALS: walk-forward 2020-26, about 46k stock-days and about 4-6k breaks, every metric family, a seed-averaging control, two
  residual tests. tsfresh alone scores AUC 0.743 (new high) and 0.722 (RS 90), below the hand model's 0.761 / 0.757. Added
  to the hand model it gives 0.762 / 0.757 (no change). Calibration is no better on RS 90 (ECE 0.077 vs 0.044). It is about
  equal on new high (0.044 vs 0.057). Through entries its top fifth earns +0.32R vs +0.07R. The hand model trained on all
  history does the same (+0.32R vs 0.00R), and with the prior-day-low stop it is clearly worse (+0.42 vs +0.71 spread).
  What failed: everything predictive in it is a re-measurement of RS-line drawdown, days since the high, distance above the
  MAs, and volatility.

**Finding 2: "blend gains" from a second model are mostly noise averaging (this also re-reads the chart study's blend).**
- CONCEPT: two decent rankers averaged usually beat either one. The question is whether the gain comes from the second
  model knowing something new, or just from averaging two noisy fits of the same thing.
- WHY IT MIGHT MAKE MONEY: if the second model holds new information, the blend should beat a blend of the first model
  with copies of itself trained on other random seeds. If it only matches that control, the "gain" is free variance
  reduction, available just by bagging our own model.
- EVALS: RS 90, blend hand + tsfresh 0.767, blend hand + its own seeds **0.772**, hand_full + 1D-CNN 0.772 (the chart
  study's reported gain). New high 0.759 vs 0.760. On breaks, 0.613 vs 0.610, 0.663 vs 0.665, 0.799 vs 0.797. In R, the
  control blend has the best top-vs-bottom spread of all (+0.39R owner stop, +0.88R prior-day low). Practical takeaway for
  the app: bag the hand model (3-5 seeds) before reaching for new feature families. It is the cheapest ranking gain here
  (+0.01 AUC on RS 90 and +0.07R of spread vs the single model).

**Finding 3: the only unexplained piece is a return / volume "echo" read, and it is weak and 2025-heavy.**
- CONCEPT: tsfresh's 60-day return-rank head leans on return autocorrelation at 5 and 8 days, the up/down asymmetry of
  daily moves, and whether heavy-volume days keep building or fade. None of these is in our hand set (correlation <= 0.10
  with all 141 features), and the hand features explain only 4% of this head.
- WHY IT MIGHT MAKE MONEY: a stock whose returns echo about a week later, or whose up days are sharper than its down days,
  may be under steady accumulation (institutions working an order over days). U&R entries in such names could reach their
  tails more often.
- EVALS: strict residual top fifth +0.31R vs bottom +0.04R (about 9,350 trades each; control -0.06R). Positive in 4 of 7
  years, +1.70R of it in 2025, -0.23R in 2026, +0.04R in 2020-21, +0.04R in the down tape, +0.20R without the biggest trade.
  Its AUC on every path label is 0.50 and its 60-day return median is no better. Read: possibly real, too unstable to act on.
  Worth one direct test as two hand features (5-day return autocorrelation over 120 sessions; sharp-up vs sharp-down
  asymmetry) in the event and option-2 tables, against the same seed control.

**Finding 4: on breaks, the 4-point green-flag count still beats the 1,500-feature factory.**
- CONCEPT: count G1-G4 at a leader's 15% break (close > 10% above the 200SMA, 126-day return >= 30%, break-day volume < 2x
  average, peers' median RS >= 75), against everything tsfresh can measure on the break-day chart.
- WHY IT MIGHT MAKE MONEY: the flags are slow, robust facts about trend, prior run, orderliness and group strength. With
  4-7k events a short count cannot overfit, while 1,500 features can. Even with in-fold selection, not-a-final-top found 0
  relevant tsfresh features in 2020-21.
- EVALS: new high in 120, 0.607 vs 0.543; not-final, 0.617 vs 0.508; 2x leg, 0.638 vs 0.604; E5 R top fifth +1.05R vs
  +0.82R. Blending greens with tsfresh helps only in 2020-21 (+2.04R vs +1.27R top fifth) and not in 2022-26 (+0.95R vs
  +0.97R). tsfresh adds information only among 0-green breaks (AUC 0.625 there). Caveat repeated from the chart study: the
  flag thresholds came from the tops study on all years, so the greens are not a clean walk-forward. The models are.

## Coverage table

| family | measured | best result | flat? |
|---|---|---|---|
| 1 path | new high in 60 (generic), +2/-1 ATR race, events new high 60/120, not-final 250 | tsfresh 0.743 alone, hand + tsfresh 0.762 (= hand); greens 0.607-0.618 on breaks | not flat for tsfresh alone; flat as an addition; races flat for all |
| 2 R through entries | honest U&R, full stop x exit menu, quintiles, halves, years, tape, ex-max; events E5 menu | tsfresh Q5 +0.32R vs +0.07R; strict residual +0.31R vs +0.04R; 2x-leg head on breaks +1.24R vs +0.30R | not flat, but 2025- / 2020-21-heavy and never better than hand or control |
| 3 distribution | win %, avg win / loss, median, 5R+ / 10R+, max, PF, ex-max; 2x leg | tsfresh 2x-leg head 10R+ 4.2%, PF 2.53 on breaks | fatter tail = volatile names, not new skill |
| 4 time / opportunity | 60-day return and excess vs QQQ by fifth; 120-day excess on breaks | none better than hand (tsfresh -3.0 vs -3.3 points) | flat |
| 5 leadership | RS >= 90 at +63 | tsfresh 0.722 / 0.775 (events); hand + tsfresh = hand | flat as an addition |
| 6 trader side | entries per fifth (about 9,300 each); false alarm vs miss via fifth R | equal entries | no separate cost table (gap) |
| 7 ranking | AUC, lift@10%, top 10 a day, Brier, ECE, calibration deciles, per-date IC, years, halves, tape, residuals (2 kinds), seed control, stack | see tables | flat as an addition |
| 8 the rule | no "no edge": tsfresh has real skill on its own and one weak new read (Finding 3); it adds nothing reliable to our set | | |

## Gaps (not tested)

- The full EfficientFCParameters set (we used a curated 75-calculator subset; dropped calculators are listed above,
  mostly slow model-fit ones: Langevin, Friedrich, ADF, AR). ComprehensiveFCParameters (sample / approximate entropy,
  etc.) is O(n^2) and was not run.
- Every 5th session (the chart study's full generic set) instead of every 10th. The ranking metrics are stable at this n
  (46k test rows), but the R fifths have about 9k trades each.
- Other series: OBV / accumulation, close location value, gaps, the industry group's series, QQQ / SPY's own series, weekly
  bars, 250-session windows.
- tsfresh on option 2 early-emergence events (RS 40-89) and on second-wave / group-ignition events.
- Hand-feature versions of the Finding 3 reads (5-day return autocorrelation, up/down asymmetry, volume echo) in the event
  tables, with a seed control. No portfolio sim at 0.5% risk; no separate false-alarm cost table.

## Surprises (confident)

1. **The seed control beats the "new model" blends.** Averaging our hand model with itself on other seeds gives RS 90 AUC
   0.772. That matches the chart study's CNN blend and beats the tsfresh blend (0.767), and it has the best R spread of
   anything here. Every future "blend gain" claim in these studies should carry this control.
2. **1,500 generic features collapse onto about five hand features**: RS-line drawdown, days since the high, distance above
   the MAs, volatility, and the 126-day return. The 1D-CNN collapses onto the same five, so two very different wide nets
   catch the same fish.
3. **On option 1's not-final-top label, tsfresh found zero relevant features in two of seven training years**, while the
   4-flag count reaches AUC 0.617. The generic net has nothing to say about whether a break is the final top.

## Files

- Scripts: `tsf_build.py`, `tsf_model.py`, `tsf_analyze.py`, `tsf_resid_years.py`.
- Predictions: `out/pred_generic.parquet`, `out/pred_ev15.parquet`, `out/pred_ev10.parquet`, `out/pred_stack.parquet`,
  `out/generic_scored.parquet` (all scores, labels and R on the test rows).
- Tables: `out/res_rank_generic.csv`, `out/res_rank_generic_years.csv`, `out/res_calib_generic.json`,
  `out/res_quintiles_generic.csv`, `out/res_dist_generic.json`, `out/res_resid_rank60_years.csv`, `out/res_explain.json`,
  `out/res_features.csv`, `out/res_stack_2022plus.csv`, `out/res_rank_ev15.csv`, `out/res_quintiles_ev15.csv`,
  `out/res_dist_ev15.json`, `out/res_features_ev15.csv`, and the ev10 versions; `out/imp_*.csv` (gain shares);
  `out/nsel_*.json` (relevant-feature counts per fold); logs `out/*.log`.
- Features: `/home/claude/tsfdata/tsf_*.parquet` (local disk, 471 MB; rebuilt by `tsf_build.py`).
