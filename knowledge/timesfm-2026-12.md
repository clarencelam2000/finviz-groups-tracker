# TimesFM 3.0 rounds 1–3: a sorting, sizing and triage dial for the owner's entries (2026-12-27)

**Lede, unburied: we found alpha, and it is decision alpha.** Google's
TimesFM 3.0, asked the right questions at the owner's entries, sorts his
existing leader setups from **+0.28R plain to +0.64R, +0.71R, even +1.22R
slices**; re-asked on day 3 it triages sharper still (**+0.86R** scared
end); asked mid-trade at +2R/+5R its fan width sorts remaining R from
deeply negative to **+1.49R/+1.17R**; a 291-feature market panel gives
bottom/top scores with clean monotonic forward-return doses; and
counterfactual-SPY elasticity — how much a name's forecast moves when the
market is scenarioed up vs down — doses to **+1.10R**. This is not a new
strategy and not "TimesFM predicts direction". It is a better sorting,
sizing and management layer on trades the owner already takes, which is
exactly the kind of alpha that compounds. Nothing is wired into the app,
scans or alerts; this PR saves the study, its scripts and its follow-ups
so no alpha is hidden or lost (rules 17–19).

Chart: `knowledge/timesfm/dose_curves.png`. Every dose table:
`knowledge/timesfm/dose_tables.csv` (152 reads) and the summary JSONs
beside it. Scripts and run order: `scripts/timesfm/README.md`.

How to read the numbers: quintiles are lenses for seeing shape, never
thresholds to adopt. No cutoffs are required or proposed anywhere in this
study. Monotonicity is one judge among the full kit — managed R against
the plain list, tail (5R+ share, win rate, payoff), path (MAE/MFE, early
path), excess vs SPY, eras and years, shuffle share — and each finding
below pitches itself on whichever judges it shines on, with its weak spot
in one plain line (rules 15–17, 19).

## The case for each finding

### 1. Scared-model convexity — when TimesFM is most pessimistic about a broken leader, that is the best entry

Plain English: take 7,224 leaders that broke 15% and then gave a
U&R-style entry (stop entry low − 0.1 ATR, exit close under the 50SMA).
Plain list: **+0.28R**, win 34%, 5R+ 3.3%. Now ask TimesFM at entry,
"where is this going vs SPY over 20 days?" The names it hates most on the
downside (q10) read made **+0.71R**, dose perfectly monotonic
0.71 / 0.36 / 0.28 / 0.11 / **−0.03R** for the names it likes most,
shuffle share 0.5%, spread same sign 6 of 8 years. Win rate climbs the
*other* way (26% → 35%): the pessimistic bucket wins less often but wins
big. Example from the data (tail monsters, labelled as such): RIOT
entered 2020-11-02 at $3.29 in the most-pessimistic quintile, +236R over
112 sessions on the 50SMA exit; AXTI 2025-12-01, +156R; RKLB 2024-09-19,
+89R. Model-loved end: ARES 2021-12-28 −1.35R, CNC 2022-09-27 −1.34R.

Why it might pay (our hypothesis): after a 15% break the chart still
looks ugly to a time-series model, so it projects more downside. With a
tight stop the low win rate is cheap; the names that survive the ugliest
tape snap back hardest. The model is not forecasting direction; it is
gauging washout depth, and washout is literally what a U&R trader buys.

Capture: at entry, rank tonight's candidates by TF pessimism; size the
scared end up within the 0.5% cap, size the model-loved end down.
Weak spot: strong 2020–22, flat 2023–26 — may be a high-vol-tape engine.

### 2. Interval width — uncertainty itself is the feature

Forget the forecast line, look at how wide the fan is (q90−q10). Dose
perfectly monotonic: **0.08 / 0.10 / 0.21 / 0.39 / 0.64R**, shuffle share
0.0% in round 2 (`consistency_round2.json`, `event_width->R`) and 0.5%
in the round-3 rerun of the same dose (`summary_round3.json`,
`width_vol_leader.width`, n=6,730 with a finite width read) — same
dose, two permutation draws, both ≈ 0; 5 of 8 years same sign. Same setup, same stop — one name's future
looks like a narrow corridor, another's like a wide-open field. The wide
field pays more per trade because the stop caps the downside at 1R while
dispersion gives the upside room. Round 1 threw this away by ranking only
the median; the fan was carrying signal all along. Honest separation
(round 3): width correlates 0.744 with ATR%, width÷ATR is flat, and spot
ATR% itself doses 0.11 → 0.55R — so width is partly volatility in a
costume and partly information (mid-ATR% buckets still climb, spreads
+0.62/+0.48R). It is not "just buy volatile names", and it is not proven
good in general; it sorted R inside this setup with a tight stop.
Capture: width as a sizing dial inside ATR context. Weak spot: 3 of 8
years didn't cooperate; beta/leverage separation not yet done.

### 3. Volatility ignition — forecast the ATR% series, catch range expanding

Round 1 asked the model to beat ATR at stop width and it lost clearly
(vol QLIKE 0.5515 vs EWMA 0.3834; q10 pinball worse than ATR14 at every
horizon). That was a category error: ATR is literally average true
range. Round 2 fed the model the ATR% series itself and asked "is range
about to expand?" Top forecast-expansion quintile at leader entries:
**+0.69R** vs +0.28R plain. Monthly, the dose against realised ATR is
perfectly monotonic (0.99 / 1.07 / 1.13 / 1.18 / 1.23), corr +0.30,
**7 of 7 years**, shuffle 0.0%. A leader reclaims quietly, ranges still
compressed, but the model sees the compression pattern that historically
precedes expansion — the coil before the move, and range expansion out
of a reclaim is where 5R+ tails live. Capture: ATR still sets share
count; forecast expansion sets how much R to risk and which entries to
prioritise. The ATR-fan width read is strong on other setups too: early
leaders top quintile **1.72R**, rested leg 0.94R, MA-tag 0.66R,
breakout 0.53R. Weak spot: expansion cuts both ways without the tight
stop — which the owner has.

### 4. Volume awakening and spring-loaded pullback — origin is part of the signal

Forecast relative volume: at U&R entries the rising-volume forecast
climbs to **+0.55R**, 7 of 8 years; at calendar-monthly scans it inverts
(dry-up names do better). Volume awakening *at a trigger* means
institutions stepping back in; volume rising on a random scan means
churn. The signal only exists at the moment you'd actually trade, which
validates the event-based process. Extension vs the 50SMA (in ATRs)
forecast as its own series: perfectly monotonic inverted dose
**0.64 / 0.54 / 0.15 / 0.09 / 0.00R** — still compressed means room to
run; already stretched means the move is spent. Weak spots: relvol's
sign flips by origin so it must travel with its setup; extension not yet
separated from spot extension already on the chart.

### 5. Two modes of reclaim — greens × forecast, up to +1.22R

Stack the forecast with the leader green flags and two distinct animals
appear. **4 greens + model agrees: +1.22R** (n=220) — the fully-healthy
leader continuing. **3 greens + model disagrees: +0.94R** (n=491) — the
slightly bruised leader snapping back. The checklist finds the leaders;
the forecast tells you which kind of trade it is — continuation vs
snapback — and both pay, differently. Repo features fed in as
multivariate past-only rows (RS rating, corr60, extension, relvol,
breadth200, peer median RS, VARS-style win fraction) kept the inverted
shape and the width lift. Capture: tonight's list sorted into
"continuation mode" and "snapback mode", sized and managed accordingly,
instead of one undifferentiated pile. Weak spot: feature-channel
selection still unexplored — there is more in there (see finding 9).

### 6. The read travels — and flips sign by setup

Plain baselines (managed R, 50SMA exit): leader_break_ur +0.275R
(7,224), ema21_ur +0.240R (9,000), breakout52 +0.206R (9,000),
ma_tag21 +0.289R (9,000), rested_leg_proxy +0.306R (4,956),
early_leader +0.714R (2,272, 5R+ 8.1%). Pessimism pays on deep washouts
(breakout52 bottom 0.46R → top 0.085R; rested leg 0.55R → 0.065R) and
model agreement pays on shallow tags (ema21_ur 0.02 → 0.39R; ma_tag21
0.33 → 0.56R). One model, two opposite reads, each true in its habitat:
depth of washout determines which. Capture: tonight's card labels each
setup with its sign; rank within setup, size by dose. Weak spot: the
ema21_ur / ma_tag21 / rested-leg definitions are ours (documented in
§ Methodology), not yet repo-exact.

### 7. Best trades work from the start — and day-3 triage is sharper

The top-trader saying is literally in the data. 5R+ winners vs −1R
losers (leader entries): green day+1 **88% vs 29%**, squat-3d **8% vs
83%**, MAE first 5 days −0.1R vs −2.9R, revisit entry after +1R 38% vs
~100%. TF day-2 pessimism dose 0.69 / 0.38 / 0.08 / 0.09 / 0.15R;
**day-3 dose 0.86 / 0.29 / 0.05 / 0.06 / 0.12R** — re-asking the model
after two sessions of tape separates far better than entry day.
Capture: a day-2/3 triage ritual — add/hold with confidence at the
scared end, cut faster at the loved end. Faster, better, more confident
decisions, literally. Weak spot: day-2/3 reads partly encode price
already moved; price-progress controls are a named next variation.

### 8. Mid-trade width: stay in the monsters

At first +2R touch (n=2,730), remaining R by width dose
**−0.92 / −0.88 / −0.38 / +0.22 / +1.49R**, monotonic; at +5R (n=1,499)
**−3.36 / −2.44 / −2.63 / −0.81 / +1.17R**. Most-pessimistic at +2R
keeps +1.36R more; model-loved gives back. When you're already winning
and the fan is wide, the trade still has room — don't sell the monster
early; narrow fan at +5R is where give-back lives. Capture:
trim/tighten/let-run dial at +2R/+5R and MA tests. Winner management is
where accounts are made. Weak spot: remaining-R arithmetic is approximate
(r_50sma − multiple); exact remaining-R is a named next variation.

### 9. Market gate / bottom / top: 291 features, clean composite doses

A panel of 291 daily features (every formula in
`knowledge/timesfm/feature_defs_round3.json`; VIX/VIX3M/VIX9D/VVIX/SKEW,
volume-ratio sweeps Xd/Yd for SPY/QQQ/TQQQ/IWM, breadth 5/10/20/50/200,
McClellan, Stockbee 4% ratio, new highs/lows, credit/rates/cross-asset
ratios, BTC/QQQ, RSP/SMH/ARKK/FFTY…). Bottom score (rank-average of
VIX, VIX/VIX3M, inverted breadth200/50, inverted SPY drawdown, new-low
fraction, inverted Stockbee net, inverted McClellan — ours) dose vs
forward SPY 60d **2.3 / 2.6 / 2.7 / 4.1 / 5.1%**, monotonic; QQQ60
3.0 → 6.6%. Top score inverse: SPY60 5.2 → 1.1%. Through leader
entries: VIX dose 0.06 → **0.60R**, VIX/VIX3M 0.11 → 0.50R, breadth50
mid-dose peak 0.61R. Market TF: breadth200 forecast dose vs forward
SPY20 −0.7% → +2.2%, its width monotonic −0.2% → +2.5%. Capture: a
tonight-level gate dial — size up in washed-out tape, ease off in
top-score tape; bottom score for early-leader basket timing. Weak spot:
composites are a first draft and luck across 291 features is real; the
top-feature list in `summary_round3.json` is leads, not findings.

### 10. Counterfactual SPY elasticity — scenario sensitivity is alpha

Same leader entry, SPY future covariate scenarioed flat / +5% / −10%
over 20 days. Elasticity = up-scenario forecast − down-scenario
forecast. Dose **−0.005 / 0.41 / 0.36 / 0.30 / 1.10R**, shuffle 0.0%.
Names whose relative-strength forecast *responds* to the market scenario
carry the tail — coiled beta to a tape turn. Capture: elasticity rank on
tonight's card; scenario the tape you expect. Weak spot: n=1,500
subset, one scenario shape; top-elasticity examples include losers
(CVNA 2023-07-21 −1.1R) — dose, not destiny.

### 11. LOCO feature rows: the logRS row is load-bearing

Full 8-channel stack bottom quintile **1.04R** (n=1,600 subset).
Dropping logRS destroys the shape (bottom 0.04R); dropping any other
single channel keeps bottom 0.74–1.05R. Extra ind_first/above200
channels keep the shape (0.999R bottom). Capture: keep the logRS row
always; other rows are seasoning to explore. The feature library
literally becomes the prompt. Weak spot: channel pairs unexplored.

### 12. Sizing tiers in an account sim (approx, documented)

Leader entries, chronological, max 20 concurrent, risk tiers 0.1–0.5%
never above cap: flat 0.25% MAR **0.96**, maxDD −52%; pessimism-tiered
MAR **1.26–1.36**, maxDD −51/−59%; width-tiered MAR **1.18–1.27**;
flat 0.5% MAR 1.38 but maxDD −77%. Tiering buys most of flat-0.5's MAR
at materially shallower drawdown — decision-quality alpha. Weak spot:
exit-date concurrency approximated (days×1.4), no position-cap dollar
modelling; repo-exact account sim is a named next variation.

### 13. Round-1 threads that still shine, and the smooth-series family

Monthly ranking (83 origins, top-200 by dollar volume): TF IC **+0.0256**
vs rs21 −0.001, rs63 −0.020, rs126 +0.017; incremental over the three
**+0.0199**; halves +0.035/+0.018, 5 of 7 years positive. The dose curve
says the signal is avoiding the bottom quintile (−1.37% excess/20d vs
universe −0.69%; top half flat) — bottom quintile = recent runners with
weak 6-month RS, top quintile = strong 6-month RS after a weak month.
Inside long-term leaders (top quintile rs126, n=3,403) its top quintile
made **+0.74%/20d** excess (52.9% win) vs cohort −0.29% and vs
rs63-sorted −1.04%; simple anti-extension sorts only got +0.14/+0.11% —
pulled-back leaders, not just "−rs63" in disguise. corr60 ≥ 0.5 names:
IC +0.051, stable across halves. Downside q10 out-ranks the median
(IC +0.034 vs +0.026). Longer context and horizon help (512d > 64d;
60d dose −3.3 → −0.35% excess, IC +0.038, shuffle 0.0%). Industry-group
RS forecast (136 groups, monthly): dose climbs to +0.06%, IC +0.039,
shuffle 0.0%, 6 of 7 years, while trailing 63d group RS dose is
perfectly inverted — a rotation read exactly where momentum can't.
Breadth200 forecast beats AR(1) (MAE 7.43 vs 7.78 on 71 origins,
direction 62% vs 56%); breadth50 and SPY/QQQ point forecasts were flat.
Contamination canary: sign-flipped RS scored the same as real RS — no
sign of ticker memorisation; pre-Aug-2026 history is still an upper
bound, not proof of live edge. The Sep–Dec 2026 window read IC −0.072
over 13 overlapping origins (~3–4 independent windows) — one small
window among many judges, reported, not a gate.

### 14. Tonight's-list card prototype (worked example, 2026-12-18)

275 candidates (RS ≥ 80, liquid, tagged setups/early-leader pool) with
TF reads in `knowledge/timesfm/tonight_card_2026-12-18.csv`. Top of card
by pessimism×width: AMD (snapback-watch, pessimism pct 0.996), FEIM
(breakout, continuation-watch, 0.993), SMMT (leader-break today, 0.989),
MOD, LSCC (breakout, width pct 1.000). Card fields: ticker, industry,
tags, RS rating, mode, pessimism/width/ATR-expansion percentiles, stop
reference, breadth200 context. Mock/example only, nothing wired, not
advice — it shows the decision surface these reads could feed: tonight's
names, sorted by setup and dose, sized by dose, journalled against
outcomes.

Quieter threads, pitched as leads: surprise scanner flat-ish (outside-fan
forward −1.31% vs inside −1.55% next 40d); group top-down through
entries flat while trailing group RS climbs to 0.70R — sign differs
list-level vs through-entries, a variation to explore; embeddings exist
to probe (the forecaster exposes `.model`, TimesFM3Torch).

## How to think about this model (usage patterns the rounds surfaced)

- **Feed it the series you actually trade on**, not raw price by default:
  log stock/SPY, ATR%, relative volume, extension in ATRs, RS rating,
  group RS, breadth. Each is a different question; several answered
  better than price did.
- **The fan is the feature.** Width, q10, path shape and skew carried
  reads the median hid.
- **Origin is part of the signal.** Event-conditional forecasts
  (break/entry, day-3, mid-trade) behaved differently — sometimes
  oppositely — from calendar-monthly ones.
- **Longer context and horizon helped** (512d > 64d; 60d dose cleaner
  than 20d). Short-context/short-horizon is not this model's home turf
  in our data.
- **Smooth aggregates forecast cleanest** (groups, breadth, ATR%) —
  noise averages out; single-name direction is the hardest ask, so ask
  it about shape instead.
- **Repo features belong in as past-only rows.** Leakage rule: known up
  to origin = past-only; only truly known-future (calendar, scheduled
  events) = past-future.
- **Inversion is information.** A forecast that reliably points the
  "wrong" way at a setup is a washout/extension gauge — pitch it as what
  it measures.

## Owner's words, corrections, and how the rounds changed

Round 1 asked one narrow question (monthly origins, one transform, one
horizon), judged it against cutoffs written before running, and read the
answer narrowly ("mostly no", a default-kill suggestion). The owner
challenged that framing on 2026-12-27, and rounds 2–3 follow his
corrections. Recorded here so no future session repeats round 1's shape:

- Results are limited by our criteria and creativity (rules 16/17/19):
  don't be by-the-book statisticians; be optimistic; pitch every
  finding; hidden alpha is no alpha. The round-1 kill suggestion is
  **retracted**.
- **Never require cutoffs**, and no blanket statements or bans. Quintiles
  are lenses. The chat line "model-loved + narrow fan + no ATR expansion
  + stretched extension is a skip profile" is **retracted as stated** —
  it stacked separate dose-curve bad ends into an untested combination,
  and combinations flip sign (model-loved + 4 greens was +1.22R).
- The post-release-window requirement/gate is **dropped** (~60 sessions
  is too small to judge); the window is reported as one read among many.
- The stop-width-vs-ATR test was a **category error** (ATR is literally
  average true range; the model was fed price levels, not ranges).
  Forecasting the ATR% series is the corrected question (finding 3).
- **Weak-tail removal is one focus among many**, not a limit on
  exploration: staying out of bad trades sits alongside big-tail capture
  and faster/better/more-confident decisions.
- **"Keep the fan wide" means keep exploration wide** — don't burrow
  into one thing. It does not mean everything is about forecast-fan
  width/volatility, and wide fan is not assumed good in general
  (finding 2 carries the honest separation).
- All methodology documented to cold-replication standard (below); AGY
  on Gemini Neon High/XHigh explicitly, model logged, use and weekly
  quota reported.

Owner ask that produced the round-2 pitch (verbatim, 2026-12-27):

> "Help me understand, in plain English with examples too.
>
> And then,
>
> Pitch me, convince me, tell me about any alpha found, how it works, and how to capture it. Be excited, optimistic! And Don’t bury the lede
>
> Some of these Sounds strong, we should not let alpha be hidden. Champion it, tell me how it matters, why it matters, how I can replicate these (for example in my trading or my process or rules or decision making)"

Owner ask that produced the round-3 pitch and this PR (verbatim,
2026-12-27 04:10 HKT, abridged only by the pitch ask repeating above):
"Specific examples and names and dates and even charts (if easy or
doable) would be appreciated. And then document my words and your
response into the doc. And then give me the next variations menu as
numbered list with description, potential reasons for trying and against
trying, potential alpha for each one. Do plan to also document and open
PR for everything into my repo btw, I would like our stuff into code
base." Followed in chat by "Build the PR".

The full verbatim owner messages (including the 2026-12-27 03:07 HKT
message on AGY Neon, weak-tail scope, the skip-profile challenge, the
100+-feature market gate, bottom/top indicators, loser anatomy,
"best trades work from the start", sizing-tier account sim, embeddings/
LoRA, cold-replication documentation, and "keep the fan wide") and the
pitch responses as delivered are preserved in the round-2/round-3
working docs' text reproduced in § Appendix below.

## Methodology — cold replication

Another quant or agent should be able to rerun every number from this
section plus `scripts/timesfm/`. Definitions invented for this study are
labelled **ours**; repo-exact definitions are named where they exist.

### Data

1. **bars10y** (all rounds): `research-data` branch of this repo,
   `bars10y/` parts part-00..02 + `SHA256SUMS`, fetched **on the Colab
   VM** from raw.githubusercontent.com, sha256 verified on-VM against
   `SHA256SUMS` (joined tarball sha256
   `ec1899815b86f5d5cc82d15ee8c449d50d30692cbdc25cd5e3c851319ff684e8`,
   matching the findings-index § Data entry). Yahoo chart JSON per ticker, adjusted
   close; high/low scaled by adj/close ratio; raw close × volume =
   dollar volume. 2,308 symbol files, 2016-12-19 → 2026-12-18; universe
   after alignment to SPY timestamps (≥400 bars, SPY/QQQ excluded from
   the stock universe): **2,192 names**. Survivorship: today's names,
   stated once — long-side list reads, dose shapes and calibration are
   trusted more than long-short spreads.
2. **Industry map** (rounds 2–3): `data/themes/industry_members.json` on
   the default branch (144 industries, 2,084 mapped tickers; 136
   industry series built).
3. **Extra index/ETF tickers** (round 3 market panel): yfinance on the
   VM, Adj Close + Volume, 2016-12-01 → 2026-12-31, reindexed to SPY
   dates: ^VIX ^VIX3M QQQ TQQQ HYG LQD TLT IEF UUP GLD IWM DIA ^TNX
   ^IRX SQQQ SPXL ^VIX9D ^VVIX ^SKEW RSP SMH ARKK FFTY KRE XLY XLP XLK
   XLU XBI SOXL CPER BTC-USD (finite counts in
   `knowledge/timesfm/run_meta_round3.json`).

No credentials on any VM; small scripts up, small results down. Big
forecast/event caches are not committed (frozen-data home is the
owner's open question from PR #718; nothing was added to
`research-data`); the uncommitted caches behind the greens × TF and
RIOT/AXTI/RKLB tail examples live in the owner's local pilot folder
(`timesfm-pilot/round2/events.csv.gz`, `round3/setups*.csv.gz` /
`forecasts.csv.gz`), regenerable by the VM scripts in
`scripts/timesfm/`.

### Derived series (exact)

- `logRS = log(adj close) − log(SPY adj close)`.
- ATR14 = 14d rolling mean true range (`min_periods=min(k,max(5,k//2))`
  convention in the scripts' `roll()`/`rolls()`); `atrpct = ATR14/close`;
  `logatr = log(max(atrpct,1e-5))`.
- `relvol = log(max(vol,1)/max(vol50,1))`, vol50 = 50d mean volume.
- RS score = (2·Δ63 + Δ126 + Δ189 + Δ252 log close)/5; RS rating =
  daily cross-sectional percentile × 99 (from session 260).
- corr60 = 60d rolling Pearson of stock vs SPY log returns (cumsum
  method, NaN→0). breadthK = fraction of universe close > SMAK.
- ext50 = clip((close−SMA50)/ATR14, −10, 10)/5.
- vars126 = 126d mean of [stock ret/atrpct > SPY ret/SPY atrpct].
- peer_rating = industry median RS rating.
- Market panel: every formula in
  `knowledge/timesfm/feature_defs_round3.json` (291 features; generation
  code is the market-panel section of `run_round3_vm.py`; volume ratios
  = mean vol a days / mean vol b days for a∈{1,2,3,5,10},
  b∈{10,20,50,100}, a<b, plus ROC variants).

### Origins, entries, exits, stops, fills (rounds 2–3 event studies)

Liquid = 20d mean dollar volume ≥ $20M. Entry = trigger-day close.
Stop = entry low − 0.1·ATR14 (owner's stop). Slippage 0.04·ATR round
trip charged in R. Exits: first low ≤ stop → stopped; else close <
50SMA (`r_50sma`, max 120d), close < 21EMA (`r_21ema`), or 60d time
(`r_60d`). Stop fill: exit price = the stop price itself whenever the
day's low ≤ stop (`exitp=stop` in `run_round2_vm.py`/`run_round3_vm.py`)
— a gap through the stop still fills at the stop, no open-price
downgrade, so gap-through losses are understated by that much.
R = (exit − entry − 0.04·ATR) / (entry − stop). No cap on
winners; tail kept in every read.

- **leader_break_ur**: RS rating max prior 126d ≥ 90, first close ≤
  0.85 × 252d high, first entry within 40d with low < prior low and
  close > prior low; cooldown entry+40. n=7,224. Green flags ported
  from `leader-greens-2026-12.md`; green-count dose reproduces there
  (0.01 / 0.15 / 0.33 / 0.36 / 0.64R by count 0–4).
- **ema21_ur** (ours): rating ≥ 80, low < EMA21[t−1], close > EMA21[t],
  prior close > EMA21[t−1], cooldown 20, cap 9,000 chronological stride
  sample.
- **breakout52** (ours): rating ≥ 80, close > 252d high[t−1], prior
  close ≤ 252d high[t−2], cooldown 60, cap 9,000.
- **ma_tag21** (ours): rating ≥ 80, |low − EMA21| ≤ 0.25 ATR, close >
  EMA21, ≥80% of prior 20d closes > EMA21, cooldown 20, cap 9,000.
- **rested_leg_proxy** (ours, proxy not repo-exact): rating ≥ 90, close
  > EMA21 > SMA50, 20d log return ∈ (−0.05, 0.10), atrpct < 126d median
  atrpct, cooldown 40, cap 9,000.
- **early_leader**: monthly origins (every 21 sessions from 2020, ≥560
  history, 130d forward room), rating 80–97 and rising vs 63d ago, peer
  median rating ≥ 75, close > SMA50, top 30 by rating rise. n=2,272.
- Early path: MAE/MFE 5d in R, green_d1, squat3/5 (min low next 3/5d <
  entry low), days_to_1/2/5R (first high ≥ entry + mult·risk before
  stop, ≤120d), revisit entry after +1R (min low after touch ≤ entry,
  to +60d).

Round 1 origins: monthly every 21 sessions Jan 2020–Nov 2026 (83) +
weekly Sep–Nov 2026 (10); top-200 by trailing 20d dollar volume, ≥300
bars history, no price floor (adjusted-price floor is hindsight —
feature-library trap); 256d context, 20d horizon; 18,600 name-origins,
41,850 series (log price, log stock/SPY, sign-flip canary subset).
Round 2: event origins (break + entry), monthly top-200 (41 origins,
8,200 rows), industry groups (136, monthly, 11,016 rows), contexts
64/128/256/512, horizons 5/10/20/60; 99,907 + 44,002 series.
Round 3 jobs: per-setup entry logrs256, logatr128, relvol128; leader
day+2/+3 logrs256; leader mid-trade first +2R/+5R high-touch logrs256 +
logatr128; market weekly origins (every 5 sessions from 2020)
breadth200/50, log VIX, VIX/VIX3M, QQQ extension, SPY relvol, NH−NL,
median ATR% (256d) + washout multivariate stack
[breadth200, breadth50, logVIX, QQQ/SMA200−1] 128d; surprise monthly
(42d origins, top-200 dollar volume) logrs256; LOCO leader every-4th
entry 8-channel stack [logRS, rating/100, corr60, ext50, relvol,
breadth200, peer/100, vars126] 128d, full + leave-one-out + extra
[ind_first_proxy = rating ≥ peer, above200]; counterfactual leader
every-3rd (≤1,500) target logRS128, past-future covariate logSPY with
future drift 0 / +5% / −10% linear over 20d. Multivariate batches
grouped by context×channels; first variate read. Tonight job: last bar
date, liquid rating ≥ 80 tagged candidates, logrs256/logatr128/
relvol128 reads (`run_tonight_vm.py`). 177,213 forecasts total.

### Model and reads

TimesFM 3.0 checkpoint `google/timesfm-3.0-pytorch` (~330M, weights
1.32GB downloaded on-VM; `timesfm[torch]` pip-installed on-VM —
**package versions not recorded**: installs were unpinned
(`pip install -q 'timesfm[torch]'`, round 3 also `yfinance`, same
unpinned form), so a rerun gets whatever is current; what is logged
is torch 2.14.1+cu130 and Python 3.13 on the Colab T4 image, and the
`timesfm3` module/`ModelConfig` signature in the round-1 install
probe. Pin versions on any rerun and record them here),
`TimesFM3Evaluator`, per_core_batch_size=64, device=cuda, horizon=20
(60 where named), return_quantiles=True, make_positive=False, symmetric
averaging default. Reads saved per job: fc5/10/20 = q50 at step 5/10/20
minus last context value; q10_20/q90_20 likewise; width20 = q90−q10;
skew20 = (q90−q50) − (q50−q10); early_min_q50/q10 = min first-5 q50/q10
minus base; early_max_q50 likewise.

### Analysis

Dose = quintile means of outcome by read; shuffle share = fraction of
200 permutations with |top−bottom spread| ≥ observed (permutation
RNG `np.random.default_rng(7)` in every round's analyze/consistency
script); monotonic flag;
tail5 share; eras/years beside every headline. Sizing sim as in
finding 12. Bottom/top composites as in finding 9. Known bug: the
group_topdown merge in `analyze_round3.py` failed on dtype; a corrected
merge-asof run separately produced finding 9's group dose. Round 2's
`summary2.json` was truncated mid-write at `greens_x_tf`; the committed
copy removes the incomplete tail (see `scripts/timesfm/README.md`).

### Compute log

Round 1: one Colab T4 session, ~8.5 min, ~0.09 CU (600.00 → 599.91).
Round 2: one T4 session, 143,909 series, 0.52 CU (599.80 → 599.28).
Round 3: one T4 session, 177,213 forecasts, main job 1,361s on VM +
tonight job 27s; CU balance endpoint not exposed by the CLI that run —
~35 min T4 total, ~0.5–0.7 CU labelled estimate, not a read. Every
session stopped and verified 0 assignments / no active sessions.

### AGY use, model, quota

Prompts and outputs verbatim in `scripts/timesfm/agy/`, with rules
16/17/19 and the no-required-cutoffs instruction inside the prompts.
Round 1: design + interpretation discussed with AGY (model not logged —
pre-dates the owner's logging instruction). Round 2: brainstorm before
GPU + pitch after (model not logged in the round-2 doc; prompts saved).
Round 3: brainstorm `gemini-4-neon-xhigh` (first attempt auto-denied
for tool permission, rerun text-only plan mode — both noted in the
saved stderr), pitch `gemini-4-neon-high`. Quota: before brainstorm
weekly 99% / 5h 97% remaining; after brainstorm 98% / 94%; after pitch
96% weekly / 93% 5h remaining (final check; weekly resets 2027-01-02).
AGY's creative output was strong in rounds 2–3 (event triage, quantile
skew, early path, industry multivariate, counterfactual SPY,
leader-canary features); no by-the-book framing needed setting aside.

### Licence footnote

TimesFM 3.0 weights are **non-commercial / non-production only** (2.5
is Apache-2.0). This study is personal research. A finding that earns a
live place would be distilled into native features, run under a licence
check, or served through a managed route where commercial use is
permitted (BigQuery `AI.FORECAST` token pricing, or a Vertex Model
Garden endpoint). Daily-run practicality, discussed with the owner:
nightly load is tiny (candidates × ~6 series; T4 did ~139 series/s), so
first test is CPU timing on a standard GitHub Actions runner with cached
weights; GitHub-hosted GPU is Team/Enterprise only; Cloudflare
cron/Workers can trigger but not run the model; serverless GPU
(Modal/RunPod) and Mac MLX are options; Colab CLI works but is fragile
for unattended daily runs.

## Next variations menu (wide fan)

Numbered, with for/against and potential alpha. Weak-tail removal is
one lens among many; nothing here is a ban, a cutoff, or a verdict.

1. **Repo-exact setups + sign-by-depth** — For: round-3 definitions for
   ema21_ur/ma_tag/rested are ours; exact repo entries make the sign
   dial tradeable truth. Against: plumbing time. Alpha: a per-setup
   sign you can trust nightly.
2. **Day-2/3 add/cut vs price-progress controls** — For: triage is the
   sharpest read (+0.86R); must separate TF from plain price progress.
   Against: overlap between the two. Alpha: add/cut confidence,
   weak-tail removal early.
3. **Exact remaining-R mid-trade + chandelier/21EMA exits** — For:
   +1.49/+1.17R reads deserve exact accounting. Against: path
   dependence. Alpha: winner management, give-back reduction.
4. **Market feature-family stacks + leader-canary features + bottom/top
   through the early-leader basket** — For: 291 features barely stacked.
   Against: luck across many features. Alpha: market dial + basket
   timing.
5. **Counterfactual scenario shapes (V-recovery, grind-down) × greens ×
   setups** — For: elasticity +1.10R from one shape. Against: subset
   size. Alpha: scenario-conditional sizing.
6. **Beta/leverage width separation** — For: answers the costume
   question cleanly. Against: may shrink the width claim. Alpha: an
   honest width dial.
7. **Channel pairs + green-component/leader-health rows** — For: LOCO
   showed seasoning matters. Against: combinatorics. Alpha: better
   prompt = better reads.
8. **Embeddings probe via `.model`** — For: representation features
   could stack with hand features. Against: API unknown. Alpha: a new
   feature family.
9. **LoRA sketch** — For: adapt to leader/breadth/group series.
   Against: training data and licence care. Alpha: domain-tuned reads.
10. **Hourly bars + earnings past-future covariates** — For: entry
    timing + known-future events. Against: data plumbing. Alpha:
    intraday entry quality.
11. **Forward journal + daily CPU timing test** — For: live evidence +
    automation path. Against: slow accumulation. Alpha: process
    integration, decision card nightly.
12. **Forecast-surprise scanner** — For: fan breaks = attention.
    Against: noise. Alpha: early warning / new setups.
13. **Other entries/exits for the scared-model read** (prior-day high,
    21EMA reclaim; 21EMA/chandelier/time exits; forecast at break vs
    entry stacked) — For: finding 1 tested one entry/exit pair.
    Against: each variant is its own sample. Alpha: the read's best
    habitat.
14. **Group forecast as top-down filter on entries; 60d early-leader
    basket through entries; washout multivariate panel** — For: smooth
    series forecast cleanest. Against: list-level so far. Alpha:
    rotation timing through real entries.
15. **Distilling reads into native features** — For: licence-clean live
    use. Against: distillation may lose the fan's shape. Alpha: the
    same dial, owned outright.

## Where each finding goes

Nothing in this study is on a trading screen: the reads need a nightly
compute path and the licence question answered first (owner's call).
Each finding has a sprint task so it is tracked, not buried (rule 17).

| Finding | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Scared-model q10 dose at leader-break U&R | +0.71R most-pessimistic fifth vs −0.03R most-loved; plain +0.28R (7,224) | monotonic, shuffle 0.5%, 6/8 years; era weak spot 2023–26 flat | Lab only for now; sprint TIMESFM-CARD | 2026-12-27 |
| Fan width dose at leader entries | 0.08 → 0.64R; plain +0.28R | monotonic, shuffle 0.0% (round 2) / 0.5% (round-3 rerun), 5/8 years; width/ATR flat (partly vol) | Lab only; TIMESFM-CARD | 2026-12-27 |
| ATR%-series expansion forecast | top fifth +0.69R vs plain +0.28R; monthly dose vs realised ATR monotonic, 7/7 years | shuffle 0.0% monthly | Lab only; TIMESFM-CARD | 2026-12-27 |
| Relvol awakening at entries; extension compression | +0.55R top fifth (7/8 years); extension dose 0.64 → 0.00R | sign flips by origin (relvol); spot-extension separation not run | Lab only; TIMESFM-CARD | 2026-12-27 |
| Greens × forecast two modes | 4 greens + agrees +1.22R (220); 3 greens + disagrees +0.94R (491) | slice sizes small; channel selection not run | Lab only; TIMESFM-CARD | 2026-12-27 |
| Sign flips by setup | washouts pay pessimism (0.46–0.71R), shallow tags pay agreement (0.39–0.56R) | definitions ours for 3 setups; repo-exact rerun not run | Lab only; TIMESFM-CARD | 2026-12-27 |
| Day-3 re-forecast triage | 0.86 → 0.12R dose vs entry-day 0.71 → −0.03R | price-progress controls not run | Lab only; sprint TIMESFM-DAY3 | 2026-12-27 |
| Mid-trade width at +2R/+5R | remaining R −0.92 → +1.49R / −3.36 → +1.17R | monotonic at +2R, shuffle 0.0%; remaining-R approx | Lab only; sprint TIMESFM-MIDTRADE | 2026-12-27 |
| 291-feature market bottom/top | bottom dose SPY60 2.3 → 5.1%, QQQ60 3.0 → 6.6%; top inverse | monotonic; luck across 291 features not separated | Lab only; sprint TIMESFM-MARKET-GATE | 2026-12-27 |
| Counterfactual SPY elasticity | dose to +1.10R top fifth (1,500) | shuffle 0.0%; one scenario shape | Lab only; TIMESFM-CARD | 2026-12-27 |
| LOCO: logRS row load-bearing | full stack bottom 1.04R; drop logRS 0.04R | subset n=1,600 | Lab only; TIMESFM-CARD | 2026-12-27 |
| Sizing tiers account sim | pessimism-tiered MAR 1.26–1.36 vs flat 0.25% 0.96, flat 0.5% 1.38 at −77% DD | concurrency approx; repo-exact sim not run | Lab only; sprint TIMESFM-SIZING | 2026-12-27 |
| Monthly ranking / pulled-back leaders / group RS / breadth200 | IC +0.0256, incr +0.0199; leader top fifth +0.74%/20d; group IC +0.039; breadth200 MAE 7.43 vs AR(1) 7.78 | halves same sign; shuffle 0.0% group/60d; Sep–Dec 2026 window negative, small | Lab only; TIMESFM-MARKET-GATE | 2026-12-27 |
| Tonight-card prototype | 275 candidates 2026-12-18, ranked example | mock only; no forward record yet | Lab only; sprint TIMESFM-DAILY-RUN | 2026-12-27 |

## Rerun

Full commands, run order and check figures: `scripts/timesfm/README.md`.
Headline check figures: round 1 — 18,600 rows, 83 monthly origins, TF
IC +0.0256, vol QLIKE 0.5515; round 2 — 7,224 events, plain +0.275R,
99,907 + 44,002 series; round 3 — 41,452 setups, 177,213 forecasts,
291 market features, tonight candidates 275 on 2026-12-18.

## Appendix — owner messages and pitch responses, verbatim

Preserved so the reasoning that shaped rounds 2–3 is not lost (rule 18).

### Round 2 pitch, as delivered

### The pitch (Muse, 2026-12-27, as delivered in chat)

Here's the lede, unburied: **we found alpha, and it's not "TimesFM predicts direction." It's that TimesFM, asked the right questions at your entries, measures washout, dispersion, and ignition — and those reads sort your existing leader setups from +0.28R plain to +0.64R, +0.71R, even +1.22R slices.** That's not a new strategy. That's a better *sorting and sizing dial* on the trades you already take. That's exactly the kind of alpha that compounds.

Going one by one:

**1. Scared-model convexity — when TimesFM is most pessimistic about a broken leader, that's your best entry.**
Plain English: take 7,224 leaders that broke 15% and then gave a U&R-style entry. Plain list: +0.28R. Now ask TimesFM at entry, "where's this going vs SPY over 20 days?" The names it hates most — bottom quintile, especially on the downside q10 read — made **+0.71R**, dose perfectly monotonic down to −0.03R for the names it likes most. Win rate actually climbs the *other* way (26% → 35%): the pessimistic bucket wins less often but wins *big*. Example: two broken leaders reclaim today. One looks "fine" to the model, one still looks like a falling knife. The falling-knife-looking one is your tail trade — your tight stop (0.1 ATR under the low) makes being wrong cheap, and the survivors snap back hardest. The model isn't forecasting direction; it's gauging washout depth, and washout is literally what a U&R trader buys. **Capture it:** at entry, rank tonight's candidates by TF pessimism; size the scared end up within your 0.5% cap, size the model-loved end down or skip it. Weak spot: strong 2020–22, flat 2023–26.

**2. Interval width — uncertainty itself is the feature.**
Plain English: forget the forecast line, look at how *wide the fan* is (q90−q10). Dose perfectly monotonic: **0.08 → 0.64R**, shuffle share 0.0%. Example: same setup, same stop — one name's future looks like a narrow corridor, another's looks like a wide-open field. The wide field pays 8x more per trade, because your stop caps the downside at 1R while dispersion gives the upside room. Round 1 threw this away by ranking only the median; the fan was carrying the signal all along. **Capture it:** width as a sizing dial — widest-fan entries get your full risk tier, narrow-fan entries get the 0.1–0.2% tier or a pass. This is your dynamic-sizing idea with a measurable input. Weak spot: 3 of 8 years didn't cooperate.

**3. Volatility ignition — forecast the ATR% series, catch range expanding.**
Plain English: your ATR point, honoured — we stopped asking the model to beat ATR and instead fed it the ATR% series itself and asked "is range about to expand?" Top expansion quintile at events: **+0.69R** vs +0.28R plain. Monthly, the dose vs realised ATR is perfectly monotonic, corr +0.30, **7/7 years**. Example: a leader reclaims quietly, ranges still compressed, but the model sees the compression pattern that historically precedes expansion — that's the coil before the move, and range expansion out of a reclaim is where your 5R+ tails live. **Capture it:** ATR still sets share count (it always should); forecast expansion sets *how much R to risk* and which entries to prioritise. Weak spot: expansion cuts both ways without the tight stop — which you have.

**4. Volume awakening — same series, opposite reads, origin is everything.**
Plain English: forecast relative volume. At U&R entries, rising-volume forecast climbs to **+0.55R**, 7/8 years. At calendar-monthly scans it *inverts* — dry-up names do better. Example: volume awakening *at a trigger* means institutions stepping back in; volume rising on a random Tuesday scan means churn. This is a beautiful finding because it validates your whole event-based process: the signal only exists at the moment you'd actually trade. **Capture it:** relvol forecast as an entry-day confirmation dial, never as a standalone scan. Weak spot: sign flips by origin, so it must travel with its setup.

**5. Spring-loaded pullback — extension still compressed = launchpad.**
Plain English: forecast extension vs the 50SMA (in ATRs) as its own series. Perfectly monotonic inverted dose: **0.64 → 0.00R**. Example: two reclaims, one already stretched away from its 50-day, one still coiled near it with the model projecting it stays compressed a bit longer — the coiled one has room to run before it's stretched; the stretched one has already spent its move. **Capture it:** prefer entries where forecast extension is low; it's a "how much room is left" gauge in your native ATR units. Weak spot: not yet separated from spot extension already on your chart.

**6. Two modes of reclaim — greens × forecast, up to +1.22R.**
Plain English: stack it with your green flags and two distinct animals appear. **4 greens + model agrees: +1.22R** (n=220) — the fully-healthy leader continuing. **3 greens + model disagrees: +0.94R** (n=491) — the slightly bruised leader snapping back. Example: your checklist already finds the leaders; the forecast tells you *which kind of trade it is* — continuation vs snapback — and both pay, differently. And your repo features fed in as multivariate rows (RS rating, corr60, peer RS, breadth, VARS) kept the shape — your feature library literally becomes the prompt. **Capture it:** tonight's list sorted into "continuation mode" and "snapback mode," sized and managed accordingly, instead of one undifferentiated pile. Weak spot: feature-channel selection still unexplored — there's more in there.

**7. Smooth series, long horizon, groups — the rotation read.**
Plain English: give it context and horizon and it gets better — 512d context beats 64d, 60d horizon dose climbs cleanly. Industry-group RS forecast: dose climbs, IC +0.039, shuffle 0.0%, 6/7 years — while trailing group momentum is perfectly *inverted*. Example: groups that have already run are the wrong buy; the forecast picks out groups whose RS trajectory is turning up before trailing numbers show it. That's a forecaster earning its keep exactly where momentum can't. **Capture it:** group forecast as a top-down filter — favour entries in groups the model sees rotating up, deprioritise groups it sees rolling over. Weak spot: list-level so far, not yet through entries.

**Why this matters, championed plainly:** you don't need TimesFM to be a crystal ball. Your edge was never direction prediction — it's entry, stop, and tail capture. What round 2 found is a pretrained pattern-reader that, at your entries, sorts *which* of your setups carry the tail, in dose curves that climb step by step and hold across years and shuffles. Sorting +0.28R into +0.64–1.22R slices, and sizing by dose within your existing risk cap, is account-level alpha. The replication path is concrete: nightly, for tonight's leader candidates, compute the TF reads (pessimism/q10, width, ATR-expansion, relvol, extension, greens-mode), rank them, size by dose, journal the reads against outcomes. No new strategy, no new risk — a better dial on the machine you already built. And we haven't even touched counterfactual covariates, forecast-surprise scanning, mid-trade management, or leave-one-channel-out feature selection yet. There's more alpha in this seam, and now we know where to dig.

### Owner message 2026-12-27 03:07 HKT and Muse response, as delivered

## Owner message (verbatim, 2026-12-27 03:07 HKT) and Muse response

Owner:

"For AGY - is Carbon cheaper than Neon? Regardless we can use Neon High and XHigh yeah as you said. Keep me updated on your AGY use and also the weekly quota as well. 

And I don't want to affect or limit to just weak tail removal please. 

And also I question this statement "Model-loved + narrow fan + no ATR expansion + stretched extension is a skip profile — the anti-trade"

Some of these ideas I like though:
1 Market conditions gate - I think we can try a bevy of features and feature combinations, like at least 100 features? Include non obvious ones like VIX, V3M, VIX to V3M ratio, QQQ and TQQQ volume, volume ROC, volume ratios, 3dayvolume to 20dayvolume ratio, Xdayvolume to Ydayvolumw ratio, etc etc
2 loser anatomy and stop out path 
3 other setups ported
4 mid trade management
5 input upgrades 
6 counter factual covariates
7-11: group forecast as top-down filter on entries, early-leader basket through entries, washout multivariate panel, leave-one-channel-out feature rows

We can also try a market bottom indicator, and again try combinations of features at least 100 features and ratios
And maybe market top too


I also hear from many top traders that the best trades work out from the start and never come back to their entry, not sure if there's some ways to test or something or help reframe this or make better or faster decisions or increase confidence 

How would we test sizing tiers in account sim? 

And what's embeddings / LoRA? 

Also please make sure ALL methodology is documented in enough detailed for it to be replicated cold by another quant or agent, must be detailed and well documented. All methodology so no work is wasted and all work can be replicated and reviewed. And never ban anything or do blanket pessimistic statements. 


Also are we on same page when I said keep the fan wide for me? Like I meant don't just burrow down into one thing. 

I also don't want every single thing to be about wide fans / volatility, cause that's not proven that wide path for a stock is good. It's possible yes but I'm not sure yet. Or else I just buy high volatility / leveraged names? Can you talk about this? 

So let me ask you again just in case: "tell me potential next steps? Things to try? Or variations or extensions of our current list of studies and findings? Keep the fan wide for me and keep my advice and tips and big tails and alpha focus, decision focus (faster or better or more confident decisions) in mind.""

Muse response (as delivered in chat):

Yes — same page, and several corrections owned. Also appended all of this to the round-2 doc so nothing's lost.

**AGY / Carbon vs Neon / quota**
From our Nov 24–25 check of your own AGY menu: Carbon is the flagship; Neon is "Carbon quality at Flash speeds." On price (API rates as quota-burn proxy): Carbon was cheaper per token until Nov 30, but from Dec 1 Carbon went to $4/$20 per 1M vs Neon $3/$15 — so **Neon is now cheaper per token, and measured ~17–32% cheaper per finished task, ~3× faster**. So Neon High/XHigh is both the quality and the economy pick. Locked in: AGY runs use Neon High (XHigh for big brainstorm/pitch rounds), model logged every time, and I'll report AGY use + quota to you. Current quota, just checked: **Gemini weekly 99% remaining** (resets Jan 2), 5-hour 97% remaining. Basically untouched.

**Weak tail / skip profile — you're right to question it**
Weak-tail removal is one focus among many, not a limit. And that "skip profile" line: retracted as stated. I stacked four separate dose-curve bad ends into a combination nobody tested — exactly the blanket-statement move you despise. Worse, we already have evidence combinations flip sign: model-*loved* + 4 greens was +1.22R, our best slice. Each read, and each combination, is a hypothesis to test, not a profile to assert.

**"Keep the fan wide" — yes, exploration breadth**
Same page: don't burrow into one thing. And point taken on the pun — not everything should become about forecast-fan width/volatility. Your scepticism is well placed: **wide fan is not proven good in general.** In round 2, width sorted R *within one setup with a tight stop*. But width almost certainly correlates with spot ATR%, beta, and plain volatility — and if it were just "buy volatile/leveraged names," you'd expect the tail *and* the stop-outs, with R already normalising for stop distance. The honest test: width dose *within* ATR% buckets, width relative to ATR (fan width ÷ ATR), and width on leveraged/high-beta names separately. If the dose survives inside vol buckets, it's information; if it collapses, it was vol in a costume. Either answer is useful, neither is assumed.

**Methodology documentation — agreed, standing standard**
All methodology documented to cold-replication standard: data sources + hashes, universe, feature definitions, origins, entries/exits/stops, model checkpoint/settings, scripts + rerun commands, check figures, AGY prompts + model + quota before/after. Never ban anything, no blanket pessimistic statements, no required cutoffs.

**Your liked list + bottom/top + "best trades work from the start"**
All in. The "never come back to entry" idea is very testable and very decision-relevant: measure early path on every entry (MAE before MFE, days to +1R, does it revisit entry, squat rate), check whether the eventual 5R+ winners really do separate in the first 1–5 sessions, then ask whether TF early-path reads (q10 path, forecast first-week shape) predict that separation at entry — and whether a day-2/day-3 re-forecast helps you add, hold with confidence, or cut faster. That's faster/better/more-confident decisions in pure form.

**How sizing tiers in account sim would be tested**
Take the historical entry list with managed R per trade. Baseline: flat risk (e.g. 0.25% every trade, and flat 0.5%). Variants: risk tiered by dose rank of a read (width, pessimism, greens-mode…) across your 0.1–0.5% range, never above cap, position cap and max concurrent positions as in your leader account sim, real fills/stops, slippage. Compare CAGR, max drawdown, MAR, drawdown duration, tail capture (share of 5R+ taken at full size), and — key for weak-tail — same tail with fewer/smaller losers. Eras and years shown, dose shapes not thresholds: tiers are lenses, we look at how account outcomes move as the tiering steepens, not a magic cutoff.

**Embeddings / LoRA, plain English**
*Embeddings:* instead of only taking TimesFM's forecast, take its internal representation of a series — a vector summarising "what kind of pattern this is" in the model's learned language — and feed that as features into your own model/score alongside hand features. Like using an LLM's embedding of a document for search/classification. *LoRA fine-tuning:* lightly adapt the pretrained model to your domain (leader RS series, breadth, group RS) by training small adapter weights, leaving the base model frozen — the same LoRA trick used on LLMs. Cheap, and only after input design is exhausted.

**Next steps, wide fan, re-asked and re-answered**
Keeping big tails, alpha, and decision quality (faster/better/more confident) central, weak-tail as one lens among many:

- **Market-conditions gate, 100+ features/ratios:** VIX, V3M, VIX/V3M, QQQ/TQQQ volume, volume ROC, 3d/20d and Xd/Yd volume ratios, breadth family, credit/rates proxies — as TF covariate rows and as forecast targets; read as tonight-level sizing/stand-aside dial through entries.
- **Market bottom and top indicators:** same 100+ feature/ratio combinations, multivariate panels, washout/thrust/distribution shapes, through early-leader basket and leader entries.
- **Loser anatomy / stop-out path + early-path separation** (above), including mid-trade re-forecasts for add/hold/cut confidence.
- **Other setups ported:** 21EMA U&R, breakouts, rested leg, early-leader basket through entries, MA-tag — does scared-model convexity travel, and what reads travel with it?
- **Mid-trade management:** re-forecast at +2R/+5R, width/expansion reads for trim/tighten/let-run.
- **Input upgrades:** leave-one-channel-out feature rows, ind_first/leader-health/green-component rows, counterfactual SPY covariates ("same stock, calm market" scenario), earnings/fundamentals rows, hourly bars, group forecast as top-down entry filter, washout multivariate panel.
- **Width-vs-vol separation** test above; forecast-surprise scanner; embeddings; LoRA sketch; forward journal of nightly reads.
- **Decision surface:** tonight's list card — mode, dose ranks, tier suggestion, market-gate state — built for speed and confidence, alpha visible not hidden.

Want me to cook round 3 on that wide fan (AGY Neon brainstorm first, prompts+model+quota logged, methodology to cold-replication standard), or write the round-3 plan for your look first?

### Round 3 pitch response and next-variations menu, as delivered

### Pitch response (Muse, as delivered in chat; chart: dose_curves.png)

Lede, unburied: **round 3 found decision alpha at every stage of a trade's life — entry sorting, day-3 triage, mid-trade winner management, and market-level sizing dials.** Plain leader list +0.28R becomes +0.71R scared-end, +0.86R day-3 scared-end, +1.49R remaining-R wide-fan-at-+2R, +1.10R elasticity top. This is a sorting/sizing/management layer on your existing process, and some of these numbers are big.

1. **Sign flips by setup.** Deep washouts (leader break, breakout, rested leg): model pessimism pays (leader q10 0.71→−0.03R). Shallow tags (EMA21 U&R, MA-tag): model agreement pays (0.02→0.39R, 0.33→0.56R). Examples from the data (tail monsters, labelled as such): RIOT entered 2020-11-02 at $3.29 in the most-pessimistic quintile, +236R over 112 sessions on the 50SMA exit; AXTI 2025-12-01, +156R; RKLB 2024-09-19, +89R. Model-loved end examples: ARES 2021-12-28 −1.35R, CNC 2022-09-27 −1.34R. Capture: tonight's card labels each setup with its sign; rank within setup, size by dose. Why it matters: one model, two opposite reads, each true in its habitat — depth of washout determines which.
2. **Best trades work from the start + day-3 triage.** 5R+ winners: green day+1 88%, squat-3d 8%; −1R losers: 29% / 83%. Day-3 pessimism dose 0.86/0.29/0.05/0.06/0.12R. Capture: day-2/3 ritual — add/hold with confidence at scared end, cut faster at loved end. Faster, better, more confident decisions, literally.
3. **Mid-trade width.** At +2R remaining R −0.92→+1.49R monotonic; at +5R −3.36→+1.17R. Capture: re-forecast winners; wide fan = let it run/add, narrow fan at +5R = trim/tighten. Winner management is where accounts are made.
4. **Market gate/bottom/top (291 features).** Bottom score fwd SPY60 2.3→5.1% monotonic, QQQ60 3.0→6.6%; top inverse 5.2→1.1%; leader R by VIX 0.06→0.60R. Capture: tonight-level dial — size up washed-out tape, ease off top-score tape, early-leader basket timing.
5. **Counterfactual elasticity +1.10R.** Scenario SPY up/down as covariate; names whose RS forecast responds carry tail (coiled beta to a tape turn). Capture: elasticity rank on card; scenario the tape you expect. Weak spot: n=1,500, one scenario shape; top-elasticity examples include losers (CVNA 2023-07-21 −1.1R) — dose, not destiny.
6. **Width vs vol honest:** corr 0.744 ATR%, width/ATR flat, spot ATR% doses 0.11→0.55R, mid-ATR buckets still climb. Partly costume, partly information. ATR-fan width tops: early leaders 1.72R.
7. **LOCO:** full stack bottom 1.04R; drop logRS → 0.04R. That row is load-bearing; keep it, season with others.
8. **Sizing tiers:** flat 0.25% MAR 0.96/DD −52%; pessimism-tiered MAR 1.26–1.36/DD −51–59%; flat 0.5% MAR 1.38/DD −77%. Tiering buys MAR at shallower drawdown.
9. **Tonight card prototype** 2026-12-18, 275 candidates, top AMD/FEIM/SMMT/MOD/LSCC by pessimism×width with mode/tags/percentiles/stop ref. Mock only.

### Next variations menu (numbered, for/against, potential alpha)

1. Repo-exact setups + sign-by-depth — For: definitions ours in round 3; exact repo entries make it tradeable truth. Against: plumbing time. Alpha: sign dial you can trust nightly.
2. Day-2/3 add/cut vs price-progress controls — For: triage is sharpest read; must separate TF from plain price progress. Against: overlap. Alpha: add/cut confidence, weak-tail removal early.
3. Exact remaining-R mid-trade + chandelier exits — For: +1.49/+1.17R reads deserve exact accounting. Against: path dependence. Alpha: winner management, give-back reduction.
4. Market family stacks + leader-canary + bottom/top through early-leader basket — For: 291 features barely stacked. Against: luck across many features. Alpha: market dial + basket timing.
5. Counterfactual scenario shapes (V-recovery, grind-down) × greens × setups — For: elasticity +1.10R from one shape. Against: subset size. Alpha: scenario-conditional sizing.
6. Beta/leverage width separation — For: answers costume question cleanly. Against: may shrink width claim. Alpha: honest width dial.
7. Channel pairs + green-component/leader-health rows — For: LOCO showed seasoning matters. Against: combinatorics. Alpha: better prompt = better reads.
8. Embeddings probe via .model — For: representation features could stack with hand features. Against: API unknown. Alpha: new feature family.
9. LoRA sketch — For: adapt to leader/breadth/group series. Against: training data/licence care. Alpha: domain-tuned reads.
10. Hourly bars + earnings covariates — For: entry timing + known-future events. Against: data plumbing. Alpha: intraday entry quality.
11. Forward journal + daily CPU timing test — For: live evidence + automation path. Against: slow accumulation. Alpha: process integration, decision card nightly.
12. Forecast-surprise scanner — For: fan breaks = attention. Against: noise. Alpha: early warning / new setups.

### PR-into-repo plan (Muse thoughts)

Yes, do it — rule 18: nothing only in a chat folder. Plan: branch + PR to finviz-groups-tracker with knowledge/timesfm-2026-12.md (findings, pitch, methodology cold-replication), scripts/timesfm/ (round scripts adapted to repo conventions), results tables (small CSV/JSON only, no big caches — research-data decision still owner's), findings-index + alpha-register rows, setup-ledger rows, guard tests passing. Tonight card as research example, not live advice. Licence footnote prominent. Merge stays owner's. Split PRs if size demands: docs+results first, scripts second, app surfacing only on owner yes.

---

## Round 4 (2026-12-27) — deep dive in `timesfm-round4-2026-12.md`

Round 4 (57,364 setups, 190,673 forecasts, 322 market features, 20,687
early-pool rows) is documented at full deep-dive detail in
[`timesfm-round4-2026-12.md`](timesfm-round4-2026-12.md) (~14,700 words:
plain-English findings with names/dates/charts, beyond-R harness families
and gaps, cold-replication methodology, AGY/quota/CU log, next-variations
menu, full appendix tables). Headlines: mid-trade width at +5R sorts exact
remaining R monotonically −3.76 → +0.22R (n=891, shuffle 0.0); entry
pessimism sign flips by greens (3 greens 1.03 → 0.24R, 4 greens
−0.29 → +0.60R); 322-feature market gate bottom/top/canary doses shuffle
0.0; chop-drift counterfactual monotonic on leaders; width is information
in early names (residualised spreads +0.83/+0.73R) and costume on
breakouts (residualised −0.32R); early width sorts doublers before RS90
(11.9% → 27.4%); embeddings chart-twins spread 0.65R; CPU nightly
~1–2 min extrapolated. Small results in `knowledge/timesfm/*_round4*`,
scripts in `scripts/timesfm/round4/`. Nothing wired live; licence
footnote in the round-4 doc applies.
