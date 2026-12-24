# Review: inputs and signal design (macro and volatility view)

Reviewer: independent subagent, Dec 19 2026. Every number below was computed from the cached `data/yahoo_adj.pkl` (script: `reviews/scratch_data/event_study.py`, output `event_study_out.csv`). OAS figures are approximate, from memory of FRED's BAMLH0A0HYM2. Check them against FRED before relying on them.

Findings are ranked by how much each one could change the results.

## 1. The credit proxy is partly a Treasury trade. Hedge for duration.

HYG's duration is about 3.8 years and IEF's about 7.5, so `log(HYG/IEF)` is short about 3.7 years of Treasury duration. Its 20-day change correlates −0.52 with IEF's. It falls in flights to quality and rises when rates rise, whatever spreads do.

| Episode, to credit peak | raw HYG/IEF | duration-matched XR | implied ΔOAS (−XR/3.8) | actual ΔOAS (approx.) |
|---|---|---|---|---|
| GFC, Jun 2007 → Dec 15 2008 | −60% | −52% | +1,370 bp | +1,900 bp |
| Q4 2018 | −10.1% | −8.3% | +220 bp | +210 bp |
| Covid, Feb 19 → Mar 23 2020 | −30.9% | −28.2% | +740 bp | +740 bp |
| 2022, Jan 3 → Oct 12 | **+1.0%** | **−7.1%** | +190 bp | about +230 bp |
| 2025, to Apr 8 | −6.9% | −6.0% | +160 bp | about +190 bp |

- **2022:** at the October low the raw proxy showed no stress (`hy_dd63` stress z 0.04 on Oct 12), which explains the misses at the Jun and Oct 2022 Omega markers.
- **GFC:** the raw ratio bottomed on Mar 9 2009 with equities. The hedged series bottomed on Nov 20 2008, near the real mid-December OAS peak.

**Construction.** Use the duration-matched excess return XR = cumsum(r_HYG − 0.34·r_IEF − 0.66·r_SHY), with JNK filling gaps. Its correlation with IEF falls to −0.26. A better version solves for IEF and SHY weights each month from the funds' stated durations. For IG, use LQD − (0.9·IEF + 0.1·TLT). For leveraged loans, BKLN needs no hedge.

Express credit in implied-OAS units (−ΔXR / duration), so thresholds read as "+150 bp in 20 days", not z-units.

**Residual flaws.**
- ETF prices traded below NAV in Nov 2008 and Mar 2020, overstating the widening.
- The Fed's Mar 23 2020 announcement of HY ETF purchases put a policy floor under HYG specifically.
- Mark both as known distortions; do not tune to them.

## 2. Setting missing features to 0 dilutes the composite. This is why credit+vol scored 0.41.

S = Σw·z / Σw keeps missing features in the denominator. In the main model's top-10 average weights, the share of weight on features that did not yet exist was 59% in 1992–98, 39% in 2001, 16% in 2007 and 0 from 2009. So in the 1990s the arm level θ was effectively about 2.4 times higher.

The "major" objective is mean − ½·std of F1 across three blocks: 1991–2001, 2002–08 and 2009–16.
- **Credit only:** the 1991–2001 block is forced to F1 = 0, so the best objective it can reach is 0.29. It is effectively trained on 2002–16 only.
- **Credit+vol:** it reaches 0.73 by fitting the 1990s with VIX and SKEW, the only volatility inputs that exist there. That pushes weight away from credit.

So the 0.41 is an artifact of the search design. It does not show that volatility harms credit.

**Fix and test.**
- Renormalise over the inputs that exist that day: S = Σw·z·1[live] / Σw·1[live].
- Score a model only on the blocks where at least 70% of its weight is live.
- Train credit-bearing models on 2008+ in a walk-forward, and keep 1991–2007 as a separate robustness check of the volatility and price inputs.
- Rerun `GROUP=credit+vol`. My prediction: it lands at or above credit only.

## 3. Double z-scoring hides the second shock of a crisis

`vix_z`, `hy_ch20_z`, `vvix_z` and the others are z-scored over 252 days, clipped at ±5, then z-scored again over 504 days. The spike variance from the first shock inflates the 504-day standard deviation for two years afterwards.

| Date | VIX | single z | double z |
|---|---|---|---|
| Nov 20 2008 | 80.9 (closing high) | 2.91 | 1.55 |
| Mar 9 2009 (the actual low) | 49.7 | 0.92 | −0.15 |
| Mar 23 2020 | 61.6 | 3.59 | 2.66 |

**Fix.** Use one transform per input:
- For VIX: log(VIX) − log of its 252-day median.
- Or a percentile rank over an expanding window (or 10 years).
- Or raw economic units, as for credit in Finding 1.

**Test.** Rerun the ablation with each transform and compare out-of-sample F1 and recall on second legs (Mar 2009, Oct 2022).

## 4. SKEW is the largest weight, and its forward sign flipped

The sign as a coincident indicator is right. Stress-signed SKEW z-scores at labelled bottoms average +0.8 to +1.0 in every era: SKEW is low at panics. But inside 5%+ drawdowns its forward meaning reversed:

| Period | low-SKEW tercile, 20-day return after | high-SKEW tercile, 20-day return after |
|---|---|---|
| 1991–2016 | +2.1% | −0.3% |
| 2017–26 | +1.3% | +2.0% |

The mean level also rose from 116 to 137, as option-market structure changed.

SKEW carries 7.1% of the weight, the most of any input, partly because it is one of three inputs alive in 1991. Drop it, or keep it only if its forward sign holds in all three training blocks, and make that check a gate for every feature.

## 5. Why volatility-only models fail and credit holds up

- **Structural shift.** VIX was in backwardation on 14.4% of days in 2007–16 and 7.8% in 2017–26. Mean VVIX rose from 88 to 100, and the median VVIX/VIX ratio from 5.0 to 5.7 (systematic vol-selling and 0DTE options). Thresholds fitted on the 1990s and 2008 do not carry forward.
- **Thin inputs.** Volatility-only models trained on 1991–2001 saw only VIX and SKEW (see Findings 2 and 4).
- **Wrong timing.** Volatility peaks on the first leg down: Mar 16 vs the Mar 23 2020 low, and Oct–Nov 2008 vs Mar 2009. In grinding bear markets it never capitulates: VIX was about 33 at both 2022 lows, a single z near 1.6.
- **Why credit holds.** It tracks the funding and default risk that ends bear markets, and option plumbing affects it less. Caveat: 29 test signals and an effective 2002–16 fit; confirm with walk-forward first.

## 6. New features, ranked by expected value

These are event studies. Each fires on the first day its condition is true, with a 20-day cooldown. Train covers 1991–2016 where the inputs exist; test covers 2017 to Sep 2026.

- **Precision:** the share of events that fall from 5 days before to 15 days after a labelled bottom.
- **Recall:** the share of labelled bottoms that have an event in that window.
- **Baseline:** any day 5%+ below the high made +1.7% over 60 days in train and +5.1% in test.

The samples are small. Treat these as leads for the hillclimb, not results.

| # | Feature (exact definition) | Train: n / 60-day return | Test: n / precision / recall / 60-day return |
|---|---|---|---|
| 1 | **VIX crush:** VIX ≥ 30 at some point in the last 10 days, and VIX now ≤ 0.75 × that 10-day peak | 18 / +3.2% | 12 / 0.58 / 0.50 / **+8.2%** |
| 2 | **Credit–equity divergence:** S&P at a 20-day closing low within the last 3 days, XR ≥ 1% above its own 20-day low, and S&P ≥ 7% below its 252-day high | 20 / +1.6% | 10 / 0.60 / 0.43 / +6.2% (90% up) |
| 3 | **Term-structure inversion ends:** VIX/VIX3M peaked ≥ 1.05 in the last 15 days, ≥ 3 inverted days in the last 10, and now < 0.97 | 14 / −1.2% | 12 / 0.42 / 0.36 / +6.1% |
| 4 | **Sector breadth thrust:** share of the 9 sector SPDRs above their 10-day MA goes from ≤ 1/9 to ≥ 8/9 within 10 days | 115 / +1.0% | 51 / 0.24 / **0.86** / +4.3% |
| 5 | **Realized above implied:** 10-day realized vol > VIX, with the S&P ≥ 7% below its high | 47 / +2.0% | 18 / 0.44 / 0.57 / +3.0% |
| 6 | **VIX9D spike reverts:** VIX9D/VIX ≥ 1.10 in the last 10 days, now ≤ 1.0 | 24 / +3.5% | 29 / 0.24 / 0.50 / +4.2% |
| 7 | **Credit recovery speed:** XR down ≥ 3% from its 63-day high, now +1% off its 10-day low | 48 / +1.9% | 19 / 0.26 / 0.36 / +4.5% |

How to use each:
- **#1** is the best candidate trigger: it beat the baseline in both eras.
- **#2** is the direct fix for the 2022 misses.
- **#3** failed in 2008 because the curve re-inverted. Use it only when XR is not making new lows.
- **#4** has high recall and low precision, so use it as a gate that confirms a signal, not as a trigger.
- **#5** marks being inside the storm. Use it to arm the timer, not to fire it.
- **#6 and #7** are marginal on their own.
- Dropped: VVIX/VIX ≤ 3.5 (unstable: +0.3% in train, +7.3% in test), and a volume-capitulation test (3–5 events, too few to judge).

Also worth adding as continuous inputs:
- **Inversion depth × duration:** Σ max(0, VIX/VIX3M − 1) over the current inversion episode.
- **Days since the inversion ended.**
- **Credit speed:** 20-day implied ΔOAS, in bp.

## 7. Condition on the regime, without look-ahead

Regime labels that need only data up to day t:
- **Pullback:** the 200-day MA is higher than it was 20 days ago.
- **Bear:** the 200-day MA is lower than it was 20 days ago.
- **Crash:** −10% from the 63-day high, with that high within the last 20 days.
- **Credit bear (overlay):** XR more than 5% below its 126-day high.

Any day 5%+ below the high, 60-day return after:

| Regime | 1991–2016 | 2017–26 |
|---|---|---|
| 200-day MA falling | −0.5% | +5.5% |
| 200-day MA rising | +5.5% | +4.4% |

The "buy any 5% drawdown" baseline that beat the timer is flattered by a test decade where bear-regime dips kept paying, with no grind like 2001–02 or 2008 (2022 is the only real one). The timer's value should be in avoiding falling knives, which this window cannot measure.

**Tests.**
1. Report every KPI by regime.
2. In bear and credit-bear regimes, require credit confirmation (feature #2 or #7) before firing. In pullbacks, allow volatility and price triggers.
3. Share the weights across regimes, and let only θ and the bounce threshold ρ vary by regime, to limit added parameters.
4. Walk forward, re-fitting each January.
5. Do not use smoothed hidden-Markov-model states or full-sample breakpoints: both look ahead.
