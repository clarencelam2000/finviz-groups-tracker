# Chart model vs hand features (leader-greens next/chart, 2026-12-24)

Question (the owner's framing): our features are "only heuristics of what appears on charts". So we trained models that
read the chart itself and compared them, walk-forward, with our ~140-340 hand-built features. Research only. Every
definition, threshold, model choice and tuning here is OURS unless it says owner. Owner rules used: the U&R stop 0.1 ATR
under the entry day's low (main stop), the prior-day low as a stop option, and less than 0.5% risk per trade (no
portfolio sim was run here, so the risk rule only matters as context).

## Headline

1. **At this data size, the chart readers do not beat the hand features, and the pixel chart is clearly worse.** Generic
   set (liquid RS >= 80 stock-days, every 5th session), walk-forward test 2020-2026, n 92,543. New 252-day closing high
   within 60 sessions (base 68.6%): **hand LightGBM AUC 0.755**, 1D sequence CNN 0.726 (3 seeds 0.704-0.731), image CNN
   (120 sessions) **0.558** (3 seeds 0.532-0.577), image CNN (250 sessions) 0.533. RS >= 90 in 63 sessions (base 30.7%):
   hand 0.758, sequence 0.724, image-250 0.674, image-120 0.579. The +2 ATR before -1 ATR race and the 60-session
   return rank are near-flat for everything (AUC 0.49-0.52; per-date IC hand +0.031, sequence +0.024, image 0.000).
2. **The chart reader learns what our features know, and almost nothing more.** The sequence model's score has a per-date
   rank correlation of 0.80 with the hand model on new-high odds, and 79% of its cross-section is explained by our hand
   features (mainly RS-line drawdown and distance from the 52-week high). The part of any chart score that the hand
   features do NOT explain has no predictive power at all (residual AUC 0.47-0.51 on every label, every model).
3. **Blending adds a little where the reader is good.** 50/50 per-date rank blend of the sequence model and the hand
   model: RS >= 90 in 63 AUC **0.772 vs 0.758** hand alone (lift@10% 2.59x vs 2.55x, top-10-a-day precision 90.4% vs 89.1%),
   new-high 0.757 vs 0.755. The image blends subtract (0.720 vs 0.755). A stacked model (hand features + image score),
   2022-26: 0.737 vs 0.743 for the same rows without it.
4. **Through entries (family 2), the hand model still ranks trades best; the image score's edge is unstable.** First
   honest U&R of the prior-day low within 20 sessions (fill at that day's close), owner stop, 50SMA exit, per-date
   quintiles, duplicate trades removed. Hand model (60-day return rank head): **top fifth +0.266R vs bottom +0.022R**
   (n 16,223 / 15,906; both halves: 2020-21 +0.175 vs +0.127, 2022-26 +0.296 vs -0.012). Image-120: +0.192 vs +0.109,
   but reversed in 2020-21 (-0.033 vs +0.341); image-250 reversed overall (+0.001 vs +0.145). In the up tape (QQQ above
   its 200SMA, 80% of rows) the hand + image blend is the best spread (+0.373 vs +0.085R, hand alone +0.363 vs +0.116).
5. **On option 1's 15% breaks, the four green flags beat everything, chart models included.** Test 2020-26, n 4,216:
   new high in 120 AUC greens count 0.610, sequence 0.553, 340-feature event LightGBM 0.552, image 0.514; not-a-final-top
   (250) 0.619 vs 0.548 vs 0.525 vs 0.501; 2x leg 0.638 vs 0.621 vs 0.555 vs 0.487. Inside each green-count level the
   image score adds nothing (AUC 0.43-0.53). E5 R by green count quintile: top +1.20R vs bottom +0.24R; image quintiles
   are not monotone (top +0.74, second +0.92, bottom +0.34).

Honest limit, stated once: this says our features capture what a SMALL chart reader can learn from ~13-25k charts per
walk-forward block on a shared 4-CPU box (3-4 epochs). A bigger model (ResNet-scale), every session instead of every 5th,
the whole liquid universe, a GPU, pre-training, or weekly charts could still find something. It does not prove there is
nothing on the chart beyond our features; it shows nothing easy is left.

Survivorship (once): the panel is today's 2,308 radar names; names that died are missing.

## Method (all ours unless marked)

- **Data**: `panel/*.parquet` via `lg_core.load/base` (split-adjusted daily bars 2016-12..2026-12). Scripts in this folder:
  `build_data.py` (windows, labels, hand features), `chart_model.py` (chart readers), `hand_models.py` (LightGBM
  baselines), `analyze.py` (all comparisons), `explain.py`, `saliency.py`, `tape.py`. Each has a Rerun line.
  Windows (~1.2 GB) live on local disk `/home/claude/chartdata/` (the project mount caps files near 250 MB); `build_data.py`
  rebuilds them.
- **Generic set**: every 5th session from row 260, liquid (lg_core: 50d $vol >= $20M, price >= $5), app RS >= 80, not SPY/QQQ:
  **118,023 stock-days**, 96,896 in the 2020-26 test years.
- **Labels (generic)**: `y_nh60` a 252-session closing high within 60 sessions (69.5%); `y_race` +2 ATR before -1 ATR within
  20 sessions on highs/lows (both on one bar = loss, timeout = 0; 34.4%); `y_rs90_at63` RS >= 90 63 sessions later (30.3%);
  `y_rank60` percentile of the 60-session return among liquid names; `y_fwd60`, `y_xs_qqq60`; R of the first U&R of the
  prior-day low within 20 sessions (low under the prior low, close back above it), **filled at that day's close** (the
  honest fill from issue 710), full lg_core stop x exit menu via the numba port `fastsim.py` (copy of opt2's).
- **Event sets**: option 1 `events_15b` (4,989) and `events_10b` (6,816); labels nh60, nh120, good250 (= 1 - final250),
  leg2x_250, rs90_at63, and E5 R (first honest U&R after the break, owner stop, 50SMA exit) as built there.
- **Chart input** (decision at the close of t, window ends at t, labels from bars > t):
  - `img120`: rendered image 2 x 64 x 120, 1 px per bar. Channel 0: OHLC bar (high-low line 0.5, open tick 0.75, close
    tick 1.0) on a log scale normalised to the window's low..high, 48 px price panel + 16 px volume panel (bars scaled to the
    window's max volume). Channel 1: 21EMA / 50SMA / 200SMA lines (0.4 / 0.7 / 1.0), since the owner looks at them.
  - `img250`: last 250 sessions as 125 two-day bars, same layout plus channel 2 = RS line (close / QQQ) normalised to its
    own window range (the "RS line panel" variant).
  - `seq120`: the same 120 bars as 12 channels: O/H/L/C log return vs prior close in units of the window's mean daily range,
    range / mean range, log volume vs the 50-day average at t, close minus 21EMA/50SMA/200SMA in mean ranges, position in
    the window range, the RS line (log, vs its value at t; not range-normalised), and a bar-present mask.
  - Neither image sees absolute scale (ATR %, price, $volume, % from the 52-week high in absolute terms): a chart is
    normalised to its own range. The sequence model keeps some of it via the un-normalised RS line.
- **Models**: small 2D CNN (conv 5x3 stride 2 -> 12 ch, then 16 / 32 / 48 channels with BN + ReLU + max-pool, global avg +
  max pool, dropout 0.3; 20k parameters) and 1D CNN (4 conv blocks 32-64 ch, k = 5; 39k parameters). Multitask head:
  BCE on nh60 / race / rs90_at63 and MSE on rank60. AdamW, one-cycle LR 2e-3, batch 256. Images: 15,000 training rows a
  block (random sample), up to 3 epochs; sequences: 30,000 rows, up to 4 epochs; early stopping on the last 15% (by date)
  of the training rows only, patience 1. **Seeds: image-120 x3, image-250 x2, sequence x3**; ensemble = mean of seeds.
- **Walk-forward**: blocks 2020-21, 2022-23, 2024-25, 2026 (retrained every two years to fit the shared CPU; ours). Each
  block trains on generic rows with t <= the block's first session minus 63 (label-horizon purge) and tests on that
  block's generic and event rows. The same blocks are used for the hand LightGBM on the generic set.
- **Hand baselines**: generic: LightGBM on 141 hand features (`lg_features.read` 135 incl. VIX + 6 industry-peer) per
  target, two versions: all training rows ("full") and the same 15k-row sample as the image ("cap") so data size is equal
  (full 0.755 vs cap 0.751 on nh60: data size is not why the image loses). Events: LightGBM on the event table's ~340
  features, yearly walk-forward 2020-26 with a horizon purge (60/120/250 sessions). Plus the green-flag count G1-G4
  (option 1's flags at their thresholds).
- **Blends**: per-date (generic) or per-year (events) percentile-rank average, 50/50, no fitting. **Stack**: LightGBM on
  hand features + chart score, trained only on earlier out-of-sample chart years, tested 2022-26 against the same model
  without the chart score (stacks used the image-120 ensemble of seeds 0-1; seed 2 finished later).

## Results

### Family 7: ranking quality, generic set, test 2020-26 (`out/res_rank_generic.csv`, `res_rank_generic_years.csv`)

| target (base) | score | AUC | lift@10% | top 10 a day hit rate | Brier | per-date IC |
|---|---|---|---|---|---|---|
| new high in 60 (68.6%) | hand full | 0.755 | 1.33x | 93.1% | 0.185 | 0.43 |
| | hand cap 15k | 0.751 | 1.34x | 93.1% | 0.186 | 0.42 |
| | sequence-120 (3 seeds) | 0.726 (0.704-0.731) | 1.31x | 91.4% | 0.185 | 0.40 |
| | image-120 (3 seeds) | 0.558 (0.532-0.577) | 1.11x | 82.3% | 0.214 | 0.19 |
| | image-250 + RS (2 seeds) | 0.533 (0.515-0.539) | 0.97x | 80.2% | 0.216 | 0.17 |
| | blend sequence + hand | **0.757** | 1.34x | 93.1% | | 0.43 |
| | blend image + hand | 0.720 | 1.32x | 92.5% | | 0.37 |
| RS >= 90 at +63 (30.7%) | hand full | 0.758 | 2.55x | 89.1% | 0.172 | 0.43 |
| | sequence-120 | 0.724 | 2.42x | 88.8% | 0.181 | 0.40 |
| | image-250 + RS | 0.674 | 2.07x | 72.1% | 0.200 | 0.29 |
| | image-120 | 0.579 | 1.48x | 55.2% | 0.209 | 0.15 |
| | blend sequence + hand | **0.772** | **2.59x** | **90.4%** | | 0.44 |
| +2/-1 ATR race (34.4%) | hand / sequence / image-120 / blend | 0.516 / 0.501 / 0.498 / 0.513 | ~1.0x | 34-37% | | ~0.01 |
| 60d return top fifth (24.9%) | hand / sequence / image-120 / image-250 | 0.520 / 0.499 / 0.482 / 0.463 | 1.13 / 1.07 / 0.88 / 0.90 | 29.0 / 27.1 / 22.9 / 24.2% | | 0.031 / 0.024 / 0.000 / -0.011 |

By year (AUC new high in 60): hand 0.725-0.805, sequence 0.684-0.780, image-120 0.526-0.656 (worst in 2023). The image
is below the hand model in every one of the 7 years, and the sequence below the hand model in 6 of 7 (2020 0.752 vs
0.725 is the exception). Tape (`res_tape.csv`): the gap holds in both tapes (QQQ below its 200SMA: hand 0.733, sequence
0.692, image 0.564; above: 0.774 / 0.761 / 0.599); the sequence + hand blend is best in the down tape (0.742) and on
RS >= 90 in both (0.777 / 0.770).

Do they see something different? Per-date rank correlation with the hand model (`res_corr.csv`): sequence 0.80
(new high) / 0.74 (RS 90) / 0.19 (return rank); image-120 0.36 / 0.30 / 0.14. Seed-vs-seed: sequence 0.91 / 0.88 / 0.55,
image-120 0.81 / 0.83 / 0.29. So the image is different from the hand model, but much of the difference is noise (its own
seeds disagree on the return-rank head; correlation 0.29).

### Families 1-6 through quintiles, generic (`res_quintiles_generic.csv`, `res_dist_generic.json`)

Per-date quintiles of each score; R = first honest U&R of the prior-day low within 20 sessions, owner stop, 50SMA close
exit; trades deduped by (ticker, entry bar) inside each quintile.

| score (return-rank head) | Q5 R (n) | Q1 R (n) | Q5 win / avg win / avg loss | Q5 5R+ / 10R+ / max | Q5 PF | 2020-21 Q5 / Q1 | 2022-26 Q5 / Q1 |
|---|---|---|---|---|---|---|---|
| hand | **+0.266 (16,223)** | +0.022 (15,906) | 23.9% / +4.30 / -1.00 | 4.2% / 2.3% / 733R | 1.35 | +0.175 / +0.127 | +0.296 / -0.012 |
| blend image + hand | +0.248 (16,402) | +0.033 | 21.8% / +4.82 / -1.03 | 4.4% / 2.3% / 733R | 1.31 | +0.039 / +0.213 | +0.315 / -0.026 |
| image-120 | +0.192 (16,445) | +0.109 (16,136) | 20.0% / +5.12 / -1.04 | 4.5% / 2.3% / 733R | 1.23 | -0.033 / +0.341 | +0.265 / +0.031 |
| sequence-120 | +0.166 (15,886) | +0.104 (15,500) | 21.6% / +4.52 / -1.03 | 4.5% / 2.2% / 733R | 1.21 | +0.086 / +0.276 | +0.193 / +0.049 |
| image-250 | +0.001 (16,932) | +0.145 (16,664) | | | | +0.121 / +0.185 | -0.037 / +0.132 |

Median R is -1.0 everywhere (it's a tight-stop, long-tail entry: win rate 20-24%). One 733R trade sits in every top
fifth; without it each Q5 mean drops about 0.045R, the ranking holds (check only, not the main read). By year the image
top-minus-bottom spread is positive in 2024 and 2025 (+0.24, +1.28R), about zero in 2021, 2022 and 2026, and negative in
2020 and 2023 (-0.73, -0.54R). The hand spread is positive in 6 of 7 years (2023 is the exception, -0.40R; 2020 and 2021 are small, +0.07 and +0.05).

Stop menu (50SMA exit), Q5 minus Q1: hand +0.24 (owner stop), +0.48 (prior-day low), +0.27 (day low), +0.14 (swing low),
+0.16 (7%), +0.22 (1 ATR), +0.13 (2 ATR); image-120 +0.08, +0.20, +0.05, +0.04, +0.06, +0.05, +0.06; blend +0.22, +0.57,
+0.25, +0.13, +0.16, +0.19, +0.13. Exits on the owner stop: 21EMA hand +0.07 / image -0.08, 3-ATR chandelier +0.12 / -0.05,
60-session time +0.18 / -0.12, breakeven after +1R +0.19 / +0.03. Stops >= 0.1 ATR check: identical (the U&R-close fill
puts every owner stop at least 0.1 ATR away). Tape: in the up tape hand +0.363 vs +0.116, blend +0.373 vs +0.085, image
+0.276 vs +0.134; in the down tape every quintile loses (hand -0.063 vs -0.290, image -0.209 vs -0.147).

Path / distribution / opportunity / leadership by quintile: the new-high head's top fifth hits a new high in 60 at
90.8% (hand) / 79.6% (image) vs 37.3% / 55.5% in the bottom fifth, but its R is flat or worse (hand Q5 -0.003R vs Q1
+0.109R): the "likely new high" names are calm names near highs, which pay small R. Median 60-day excess vs QQQ by
return-rank head, Q5 vs Q1: hand -2.9 vs -4.6 points, sequence -2.5 vs -4.3, image -3.1 vs -3.0 (flat). RS >= 90 at +63:
the image's top return-rank fifth is LESS likely to be a leader in 63 (26.9% vs 36.6%), i.e. it prefers names that are
not yet the strongest. Trader side (family 6): every quintile has about the same number of entries (15.5-17k), so no score
starves the trader; false-alarm vs missed-winner cost is in the R columns above (no separate table).

### Events: option 1 breaks (`res_rank_ev15.csv`, `res_rank_ev10.csv`, `res_quintiles_ev*.csv`, `res_strata_ev*.csv`)

15% breaks, test 2020-26 (chart models trained on the generic set only, applied to the break-day chart):

| label (base) | greens count | event LightGBM (340 features) | sequence (new-high head) | image-120 | image-250 | blend image + event LGBM | stack 2022+ (with / without image) |
|---|---|---|---|---|---|---|---|
| new high in 60 (43.3%) | **0.619** | 0.592 | 0.579 | 0.512 | 0.454 | 0.584 | 0.595 / 0.601 |
| new high in 120 (59.8%) | **0.610** | 0.552 | 0.553 | 0.514 | 0.471 | 0.560 | 0.557 / 0.561 |
| not a final top 250 (73.2%) | **0.619** | 0.548 | 0.525 | 0.501 | 0.468 | 0.561 | 0.523 / 0.517 |
| 2x leg in 250 (22.0%) | **0.638** | 0.621 | 0.555 | 0.487 | 0.369 | 0.621 | |
| RS >= 90 at +63 (36.7%) | 0.711 | **0.805** | 0.618 | 0.516 | 0.355 | 0.701 | |

10% breaks show the same order (new high in 120: greens 0.591, event LGBM 0.554, sequence 0.551, image 0.504).
E5 R (owner stop, 50SMA exit) by per-year quintile, 15% breaks: greens Q1..Q5 +0.24 / +0.20 / +0.36 / +0.80 / **+1.20R**
(2020-21 Q5 +2.11, 2022-26 +0.86); event LGBM (nh120) +0.48 / +0.60 / +0.41 / +0.35 / +0.96; image-120 +0.34 / +0.92 /
+0.48 / +0.33 / +0.74 (not monotone); sequence +1.15 / +0.19 / +0.41 / +0.21 / +0.85 (U-shaped). 10% breaks: greens Q5
+0.75 vs Q1 +0.05; image Q5 +0.63 vs Q1 **+1.25** (reversed). Inside each green-count level (0..4) the image score's AUC
for new high in 120 is 0.48-0.53 and for not-final 0.38-0.51: no added information.

### Looking inside the image model (`saliency.py`, `out/saliency_img120.json`, `out/saliency_img250.json`, `img/`)

Model of the 2024-25 block, seed 0, on its out-of-sample 2025 rows; 300 top- and 300 bottom-scored charts per head.

- **Where it looks**: gradient x input is spread over the whole window; the last 10 bars get 5.7% of it against 8.3% if
  uniform, so it does NOT key on the last few bars. The moving-average channel carries 36% of the attention and is the
  most important part by occlusion (blanking the MAs moves the top charts' new-high logit by -0.29; the volume panel -0.17;
  the first 60 bars -0.21; the last 5 bars -0.01). For image-250 the middle-to-late part of the year (sessions 25-125 back)
  carries most weight, the RS line about 12%.
- **What it likes** (mean of the top 300 charts, return-rank head, both windows): a flat base with flat MAs most of the
  window, then a push to the top of the range at the right edge. **What it dislikes**: a steady, extended rise across the
  whole window with the MAs far below. So it reads "fresh breakout from a base" over "mature extended trend", a classic
  chart-reader's view. In 2025 the top 300 rose a median +8.4% in 60 sessions vs +2.7% for the bottom 300; over all years
  that head's IC is about 0 (see above), so the preference does not reliably pay.
- The new-high head's top charts are calm names at highs (DECK, C, RL, CRK in early 2025); their median 60-day return was
  +5.0% vs +12.9% for its bottom 300. It predicts "new high", not "big move".
- Files: `img/img120_rank60_top_vs_bottom.png` and `img/img120_nh60_top_vs_bottom.png` (mean chart on top, saliency heat
  below; left = top 300, right = bottom 300), the same for image-250, and 4 example charts per group with their maps
  (file names carry ticker, date and the 60-day return).

### Which hand features explain the chart score (`explain.py`, `out/explain.json`)

Target = the chart score's per-date rank; LightGBM from the 141 hand features, leave-one-block-out R^2.

| chart score | R^2 | top hand features (Spearman with the score) | residual AUC new high / race / RS 90 |
|---|---|---|---|
| sequence, new high | **0.79** | RS-line drawdown 126 (+0.79), RS-line drawdown 252 (+0.76), % from 52w high (+0.75) | 0.51 / 0.50 / 0.49 |
| image-120, new high | 0.42 | days under the 21EMA in 63 (-0.39), days at RS >= 80 in 126 (-0.36), RS change 63 (+0.33), 200SMA slope (-0.28) | 0.51 / 0.51 / 0.49 |
| image-120, RS 90 | 0.37 | $volume change 63 (+0.27), 50SMA over 200SMA (+0.30), big up-volume days 63 (+0.30), 126d return (+0.30) | 0.47 / 0.50 / 0.50 |
| sequence, return rank | 0.25 | 63d volatility (-0.15), RS rank (+0.14), sessions since under the 200SMA (-0.10) | 0.51 / 0.49 / 0.50 |
| image-120, return rank | ~0 | (unstable across blocks) | 0.50 / 0.50 / 0.50 |

Reading: the sequence model rebuilt our main hand driver (distance from the high / RS-line drawdown) from raw bars. The
image partly rebuilt "recently turned up, fresh leader" features. Whatever any chart model has beyond our features is not
predictive: the residual is flat on every label, and its R by quintile is not monotone.

## Concept / why it might make money / evals (per finding)

**Finding 1: a chart-reading model does not beat our hand features here.**
- CONCEPT: Instead of telling the model what to measure (distance to the 50SMA, volume ratio, RS change), give it the
  chart itself, as a picture (bars, volume, MAs, RS line) or as the raw bar sequence, and let a small neural net learn what
  matters, the way a trader's eye does.
- WHY IT MIGHT MAKE MONEY: if traders' edge lives in shapes we have not named (a particular base texture, how volume dries
  up, how price hugs the 21EMA), a model that sees the whole chart could find it, and anything it finds that our features
  miss would be new, uncrowded information.
- EVALS: walk-forward 2020-26 on 92-96k stock-days and 4-7k break events, 8 seeds in all, every family. The picture model
  ranks new highs at AUC 0.56 vs 0.76 for the hand model, RS 90 at 0.58-0.67 vs 0.76; races and 60-day return ranks are
  flat for everyone. Through entries, its top fifth earns +0.19R vs +0.11R for its bottom fifth, but that flips in 2020-21,
  and the 250-session picture is reversed. On the breaks, it does no better than a coin inside each green-flag level. What
  failed: the picture throws away absolute scale (how far from the high in %, how volatile), which is exactly what our best
  features measure; with ~13k charts a block a small CNN cannot learn it back. What this does not show: that a much bigger
  model trained on far more charts would also fail.

**Finding 2: the raw-bar sequence model rediscovers our features and adds a little on leadership.**
- CONCEPT: the same chart as numbers per bar (returns in ATR-like units, range, volume vs average, distance to the MAs,
  RS line), read by a 1D CNN. It sees everything the picture sees, without the rendering loss.
- WHY IT MIGHT MAKE MONEY: it learns the hand model's view on its own (rank correlation 0.80) and its errors differ a bit,
  so averaging the two should cancel some of each one's noise; that is the usual way two decent rankers beat either one.
- EVALS: RS >= 90 in 63: blend 0.772 vs hand 0.758 AUC, lift@10% 2.59x vs 2.55x, top-10-a-day hit rate 90.4% vs 89.1%,
  ahead in both tapes. New high: 0.757 vs 0.755 (tie). Through entries the sequence model alone is weaker than the hand
  model (Q5 +0.17R vs +0.27R), so the gain is a small ranking gain, not an R gain. Its unexplained part is flat.

**Finding 3: what the image model looks at, and what that tells us about the owner's reading.**
- CONCEPT: open the model up: which parts of the chart change its score, and what the average chart it likes looks like.
- WHY IT MIGHT MAKE MONEY: the model likes a flat base with flat MAs and a push to the range high at the right edge, and
  dislikes long extended trends with the MAs far below; that is the base-breakout reading in the O'Neil tradition. It
  weighs the MAs most, the volume panel second, and the last few bars least. If that shape paid, a "fresh breakout from a
  base" feature set would be worth building.
- EVALS: in its 2025 test year the liked charts rose a median +8.4% in 60 sessions vs +2.7%; over 2020-26 the same head's
  per-date IC is about 0 and its top-vs-bottom R spread is positive in 2 years and negative in 2. So the preference is
  real (it is what the model learned) but not a stable edge at this size. Our hand features already hold the parts that do
  work (days under the 21EMA, RS change, 200SMA slope explain 42% of it).

**Finding 4 (from the event check): the four green flags beat both models on breaks.**
- CONCEPT: on option 1's 15% breaks, count G1-G4 (close > 10% above the 200SMA, 126-day return >= 30%, break-day volume
  < 2x average, peers' median RS >= 75).
- WHY IT MIGHT MAKE MONEY: each flag is a robust, slow-moving fact (trend strength, prior run, an orderly pullback, a
  strong group), and with 4-7k events a 4-point count cannot overfit, while a 340-feature model or a chart net can.
- EVALS: out of sample 2020-26 the count beats the 340-feature event LightGBM and every chart model on new high in
  60/120, not-a-final-top and 2x legs (AUC 0.61-0.64 vs 0.55-0.62 vs 0.45-0.58), on both break depths; its E5 R climbs from
  +0.24R (bottom fifth) to +1.20R (top fifth), both halves positive at the top. Caveat: the flag thresholds came from the
  earlier tops study on all years, so this is not a clean walk-forward of the thresholds (the models are).

## Coverage table (family, what was measured, best result, flat or not)

| family | measured | best result | flat? |
|---|---|---|---|
| 1 path | new high in 60 (generic), +2/-1 ATR race 20, events new high 60/120, not-final 250 | hand / sequence+hand 0.755-0.757 (new high); greens 0.610-0.619 on breaks; races 0.52 | no for the hand and sequence models; image weak (0.56); races flat for all |
| 2 R through entries | honest U&R within 20 sessions, 9 stops x 4 exits + breakeven, quintiles, halves, years, tape; events E5 | hand Q5 +0.266R vs Q1 +0.022R; greens Q5 +1.20R vs +0.24R on breaks | no for hand / greens; image unstable (sign flips by half and window) |
| 3 distribution | win %, avg win/loss, median, p10/p90, 5R+/10R+, max, skew, PF of Q5/Q1; 2x leg on events | hand Q5 PF 1.35, 10R+ 2.3%; greens 2x-leg AUC 0.638 | image 2x-leg AUC 0.49 (flat) |
| 4 time / opportunity | 60-day return and excess vs QQQ medians by quintile; events 120-session excess vs QQQ | hand / sequence Q5 vs Q1 +1.7 points excess vs QQQ | image flat (-3.1 vs -3.0) |
| 5 leadership | RS >= 90 at +63 | sequence + hand blend 0.772 (best of all); image-250 with RS line 0.674 | no |
| 6 trader side | entries per quintile; false-alarm vs miss cost via quintile R | equal entries per quintile | no separate cost table (gap) |
| 7 ranking | AUC, lift@10%, top-10 a day, Brier, per-date IC, per year, by tape, seeds, chart-vs-hand correlation, stack | see table | image calibrated worse (Brier 0.214 vs 0.185) |
| 8 the rule | no "no edge" claim: the chart model has weak positive path skill and an unstable R edge; the hand model and the blend have real ones | | |

## Gaps (not tested)

- Bigger nets (ResNet-scale), more charts (every session, the whole liquid universe, RS < 80 names), more epochs, a GPU,
  pre-training then fine-tuning on the break events; augmentations. The CPU was shared (load 10-12 on 4 cores), so
  training was 3-4 epochs on 15-30k rows a block and blocks were two years long instead of one.
- `seq250` and `img120` with the RS line were not run separately (image-250 carries the RS line). No weekly charts, no
  intraday charts, no chart of the group or of QQQ beside the stock.
- No direct R target (the heavy tail makes it a poor training label at this size); no portfolio sim at 0.5% risk;
  no days-to-target table; no separate false-alarm cost table.
- Image scale: a version with an absolute price axis (or a % from high channel) would test whether rendering loss is the
  whole story; the sequence model's result says most of the gap is that.
- Option 2 early-emergence events were not scored (the generic set is RS >= 80; opt2 is RS 40-89 and needs its own
  training set).

## Surprises (confident)

1. **The same bars as numbers beat the same bars as a picture by a wide margin** (new high AUC 0.73 vs 0.56; RS 90 0.72 vs
   0.58), with the same window and similar nets. Most of a chart's predictive content here is absolute scale (how far
   from the high, how volatile), which a range-normalised picture removes.
2. **A 4-point green-flag count beats a 340-feature model and every chart net on breaks**, out of sample, on both depths.
3. **"Will it make a new high" and "is it a good trade" point opposite ways again**: the top fifth by new-high odds hits a
   high 91% of the time but earns about 0R vs +0.11R for the bottom fifth (calm names near highs pay small R). The chart
   models learned the same trap.

## Files

- Scripts: `build_data.py`, `chart_model.py`, `hand_models.py`, `analyze.py`, `explain.py`, `saliency.py`, `tape.py`,
  `fastsim.py` (copy of opt2's).
- Data: `data/meta_*.parquet` (keys + labels + R menu), `data/feat_*.parquet` (hand features); windows in
  `/home/claude/chartdata/win_*.npy` (local, rebuilt by build_data.py), model weights there too.
- Predictions: `out/preds_<variant>_s<seed>.parquet`, `out/hand_*.parquet`, `out/generic_scored.parquet`,
  `out/ev15_scored.parquet`, `out/ev10_scored.parquet`.
- Tables: `out/res_rank_generic.csv`, `out/res_rank_generic_years.csv`, `out/res_corr.csv`, `out/res_quintiles_generic.csv`,
  `out/res_dist_generic.json`, `out/res_tape.csv`, `out/res_rank_ev15.csv`, `out/res_rank_ev10.csv`,
  `out/res_quintiles_ev15.csv`, `out/res_quintiles_ev10.csv`, `out/res_strata_ev15.csv`, `out/res_strata_ev10.csv`,
  `out/explain.json`, `out/saliency_img120.json`, `out/saliency_img250.json`; training logs `out/log_*.txt`.
- Pictures: `img/*.png`.
