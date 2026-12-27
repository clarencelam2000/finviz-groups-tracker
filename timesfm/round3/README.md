# TimesFM round 3 — wide fan, findings pitched

**Lede, unburied: round 3 found more alpha, and it is decision alpha.** The scared-model
read travels to breakouts and rested legs, flips sign on 21EMA U&Rs and MA-tags (each
setup has its own sign — that itself is a sorting dial), day-3 re-forecasts triage
entries far sharper than entry-day reads (most-pessimistic quintile **+0.86R**), mid-trade
width at +2R/+5R sorts remaining R from deeply negative to **+1.49R/+1.17R**, a 291-feature
market panel produced bottom/top scores with clean monotonic forward-return doses, and
counterfactual-SPY elasticity — how much a name's forecast moves when you scenario the
market up vs down — doses to **+1.10R** top quintile. Width is partly volatility in a
costume (corr 0.744 with ATR%, width/ATR flat) and partly information (mid-ATR buckets
still climb) — pitched honestly below, not assumed. Nothing wired anywhere.

Owner rules applied throughout: keep the fan wide (exploration breadth), weak-tail
removal one lens among many, never park/kill/ban, no blanket statements, never require
cutoffs (quintiles are lenses), no post-release gate, rules 16/17/19 (not a stats
project, optimistic, pitch every finding, hidden alpha is no alpha). Cross-links:
[round 2](../round2/README.md), [round 1](../README.md).

**What ran:** one Colab T4 session `timesfm3`, 177,213 forecasts, main job elapsed
1,361s on VM + tonight job 27s; session stopped, verified no active sessions. CU:
balance endpoint not exposed by CLI this run; elapsed T4 time ~35 min total including
setup/download, comparable to round 2's 0.52 CU session — treat CU as ~0.5–0.7 estimate,
labelled estimate, not a read. Data fetched **on VM only** (research-data bars10y
sha256 printed in run log, industry map, yfinance extra tickers); small scripts up,
small results down, no credentials on VM. Survivorship: today's ~2,192 names, stated once.

**AGY use + quota (owner asked to be kept updated):** brainstorm
`gemini-4-neon-xhigh` (prompt/output saved verbatim; first attempt auto-denied for tool
permission, rerun text-only plan mode — both noted), pitch `gemini-4-neon-high`.
Quota: before brainstorm weekly 99% / 5h 97% remaining; after brainstorm 98% / 94%;
after pitch **96% weekly / 93% 5h remaining (final check)** (weekly resets 2027-01-02). AGY creative
output strong both rounds; no by-the-book framing to set aside.

## Findings, pitched one by one

Plain baselines (managed R, 50SMA exit): leader_break_ur **+0.275R** (n=7,224, win 34%,
5R+ 3.3%), ema21_ur +0.240 (9,000), breakout52 +0.206 (9,000), ma_tag21 +0.289 (9,000),
rested_leg_proxy +0.306 (4,956), early_leader +0.714 (2,272, 5R+ 8.1%).

### 1. Scared-model convexity travels — and flips sign by setup
Leader q10 dose **0.71/0.36/0.28/0.11/−0.03R** reproduces. Breakout52 forecast dose
bottom 0.46R → top 0.085R; rested-leg bottom 0.55R → top 0.065R: pessimism pays there
too. But ema21_ur forecast dose *climbs* 0.02→0.39R and ma_tag21 climbs 0.33→0.56R:
on shallower pullback setups, model agreement pays. Plain English: deep washout setups
pay when the model is scared; shallow tag/reclaim setups pay when it agrees. Example:
tonight's list sorted by setup first, then by the setup's own sign — one dial, two
directions, labelled per setup. Capture: per-setup dose rank on the card, size by dose
within 0.5% cap. Weak spot: setup definitions for ema21_ur/ma_tag/rested are ours
(documented below), not yet repo-exact. Next: repo-exact definitions, sign-by-depth curve.

### 2. Best trades work from the start — and day-3 triage is sharper
5R+ winners vs −1R losers (leader entries): green day+1 **88% vs 29%**, squat-3d
**8% vs 83%**, MAE first 5d −0.1R vs −2.9R, revisit entry after +1R 38% vs ~100%.
The top-trader saying is literally in the data. TF day-2 pessimism dose
0.69/0.38/0.08/0.09/0.15R; **day-3 dose 0.86/0.29/0.05/0.06/0.12R** — re-asking the
model after two sessions of tape separates far better than entry day. Capture: day-2/3
triage ritual — add/hold with confidence at the scared end, cut faster at the loved
end; faster, better, more confident decisions. Weak spot: day-2/3 reads partly encode
price already moved. Next: day-2/3 reads vs simple price-progress controls, add-on rules.

### 3. Mid-trade width: stay in the monsters
At first +2R touch (n=2,730), remaining R by width dose **−0.92/−0.88/−0.38/+0.22/+1.49R**
monotonic; at +5R (n=1,499) **−3.36/−2.44/−2.63/−0.81/+1.17R**. Most-pessimistic at +2R
keeps +1.36R more; model-loved gives back. Plain English: when you're already winning
and the fan is wide, the trade still has room — don't sell the monster early; narrow
fan at +5R is where give-back lives. Capture: trim/tighten/let-run dial at +2R/+5R and
MA tests. Weak spot: remaining-R arithmetic approx (r_50sma − multiple). Next: exact
remaining-R from touch price, chandelier/21EMA exits, add-at-+2R dose.

### 4. Market gate / bottom / top: 291 features, clean composite doses
Panel of 291 daily features (formulas in feature_defs.json; VIX/VIX3M/VIX9D/VVIX/SKEW,
volume-ratio sweeps Xd/Yd for SPY/QQQ/TQQQ/IWM, breadth 5/10/20/50/200, McClellan,
Stockbee 4% ratio, NH/NL, credit/rates/cross-asset ratios, BTC/QQQ, RSP/SMH/ARKK/FFTY…).
Bottom score (rank-average of VIX, VIX/VIX3M, inverted breadth200/50, inverted SPY
drawdown, new-low frac, inverted Stockbee net, inverted McClellan — ours) dose vs
forward SPY60 **2.3/2.6/2.7/4.1/5.1%** monotonic, QQQ60 3.0→6.6%. Top score inverse:
SPY60 5.2→1.1%. Through leader entries: VIX dose 0.06→**0.60R**, VIX/VIX3M 0.11→0.50R,
breadth50 mid-dose peak 0.61R. Market TF: breadth200 forecast dose vs fwd SPY20
−0.7%→+2.2%, its width monotonic −0.2%→+2.5%. Capture: tonight-level gate dial —
size up in washed-out tape, ease off in top-score tape; bottom-score for early-leader
basket timing. Weak spot: composites are our first draft, luck across 291 features is
real (top-feature list in summary3.json, treat as leads). Next: feature-family stacks,
leave-one-family-out, bottom/top through early-leader basket entries, TF multivariate
bottom/top panels with AGY's leader-canary features.

### 5. Counterfactual SPY elasticity — scenario sensitivity is alpha
Same leader entry, SPY future covariate scenarioed flat / +5% / −10% over 20d.
Elasticity = up-scenario forecast − down-scenario forecast. Dose
**−0.005/0.41/0.36/0.30/1.10R**, shuffle 0.0%. Plain English: names whose relative-strength
forecast *responds* to the market scenario carry the tail — coiled beta to a tape turn.
Capture: elasticity rank on tonight's card; scenario the tape you expect. Weak spot:
n=1,500 subset, one scenario shape. Next: scenario shapes (V-recovery, grind-down),
elasticity × greens, elasticity on other setups.

### 6. Width vs vol, honestly: partly costume, partly information
Leader width corr with ATR% **0.744**; width/ATR dose flat; spot ATR% dose itself
0.11→0.55R. Within ATR% buckets: bucket 1 flat, buckets 2–3 climb (spreads +0.62/+0.48),
bucket 4 noisy with a 1.55R mid-dose. So no, not "just buy volatile names" — and not
pure information either. ATR-series width (fan of the ATR% forecast) doses strongly on
early leaders (top **1.72R**), rested leg (0.94R), ma_tag (0.66R), breakout (0.53R).
Capture: use width inside ATR context, prefer ATR-fan reads. Weak spot: beta/leverage
separation not yet done. Next: beta buckets, leveraged-ETF exclusion check, width residualised on ATR%.

### 7. LOCO feature rows: logRS row is load-bearing
Full 8-channel stack bottom quintile **1.04R** (n=1,600 subset). Dropping logRS destroys
the shape (bottom 0.04R); dropping any other single channel keeps bottom 0.74–1.05R.
Extra ind_first/above200 channels keep shape (0.999R bottom). Capture: keep logRS row
always; other rows are seasoning to explore, not requirements. Next: channel pairs,
green-component rows, leader-health row.

### 8. Sizing tiers account sim (approx, documented)
Leader entries, chronological, max 20 concurrent, risk tiers 0.1–0.5% never above cap:
flat 0.25% MAR 0.96 maxDD −52%; pessimism-tiered MAR **1.26–1.36**, maxDD −51/−59%;
width-tiered MAR 1.18–1.27; flat 0.5% MAR 1.38 but maxDD −77%. Tiering buys most of
flat-0.5's MAR at materially shallower drawdown — decision-quality alpha. Weak spot:
exit-date concurrency approximated (days×1.4), no position-cap $ modelling. Next:
repo-exact account sim, tier steepness sweep, fewer-trades variants.

### 9. Quieter threads, pitched as leads
Surprise scanner flat-ish (outside-fan fwd −1.31% vs inside −1.55% next 40d — small).
Group top-down through entries: group forecast dose flat (0.28/0.38/0.16/0.33/0.13),
trailing group RS dose climbs to 0.70R top — sign differs list-level vs through-entries,
a variation to explore, not a verdict. Embeddings: forecaster exposes `.model`
(TimesFM3Torch) — internal representations exist to probe; not forced this round.
LoRA/hourly/earnings covariates: documented needs below, not run.

### Tonight's-list card prototype (worked example, 2026-12-18 last bar)
275 candidates (RS≥80, liquid, tagged setups/early-leader pool) with TF reads in
tonight_card.csv. Top of card by pessimism×width: AMD (snapback-watch, pessimism pct
0.996), FEIM (breakout, continuation-watch, 0.993), SMMT (leader-break today, 0.989),
MOD, LSCC (breakout, width pct 1.000)… Card fields: ticker, industry, tags, RS rating,
mode, pessimism/width/ATR-expansion percentiles, stop reference, breadth200 context.
Mock/example only, nothing wired, not advice.

## Methodology — cold replication

**Data.** (1) bars10y: https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/research-data/bars10y/
parts part-00..02 + SHA256SUMS, sha256 printed in run-output/meta log; Yahoo chart JSON
per ticker, adjusted close, high/low scaled by adj/close ratio, raw close×volume =
dollar volume. Universe: files with ≥400 bars aligned to SPY timestamps, SPY/QQQ excluded
from stock universe → 2,192 names, 2016-12-19→2026-12-18, survivorship = today's names.
(2) Industry map: .../claude/elegant-babbage-hlxnfy/data/themes/industry_members.json
(144 industries, 2,084 mapped). (3) yfinance on VM, Adj Close + Volume, tickers:
^VIX ^VIX3M QQQ TQQQ HYG LQD TLT IEF UUP GLD IWM DIA ^TNX ^IRX SQQQ SPXL ^VIX9D ^VVIX
^SKEW RSP SMH ARKK FFTY KRE XLY XLP XLK XLU XBI SOXL CPER BTC-USD, 2016-12-01→2026-12-31,
reindexed to SPY dates (finite counts in meta3.json log).

**Derived series (exact).** logRS=log(adj close)−log(SPY adj close). ATR14 = 14d rolling
mean true range (min_periods=min(k,max(5,k//2)) convention in roll()/rolls());
atrpct=ATR14/close; logatr=log(max(atrpct,1e-5)). relvol=log(max(vol,1)/max(vol50,1)),
vol50=50d mean volume. RS score=(2·Δ63+Δ126+Δ189+Δ252 log close)/5; RS rating = daily
cross-sectional percentile×99 (from session 260). corr60 = 60d rolling Pearson of stock
vs SPY log returns (cumsum method, NaN→0). breadthK = fraction close>SMAK. ext50 =
clip((close−SMA50)/ATR14,−10,10)/5. vars126 = 126d mean of [stock ret/atrpct >
SPY ret/SPY atrpct]. peer_rating = industry median RS rating. Market features: every
formula in feature_defs.json (291 features; generation code in run_round3_vm.py
market-panel section; vol ratios = mean vol a d / mean vol b d for a∈{1,2,3,5,10},
b∈{10,20,50,100}, a<b, plus ROC variants).

**Setups (ours where noted; liquid = 20d mean dollar volume ≥ $20M; entry = close;
stop = entry low − 0.1·ATR14; slippage 0.04·ATR round trip in R; exits: first low≤stop
→ stop, else close<50SMA (r_50sma, max 120d) / close<21EMA (r_21ema) / 60d time;
R=(exit−entry−0.04ATR)/(entry−stop)).**
- leader_break_ur: RS rating max prior 126d ≥90, first close ≤0.85×252d high, first
  entry within 40d with low<prior low and close>prior low; cooldown entry+40. n=7,224
  (matches round 2).
- ema21_ur (ours): rating≥80, low<EMA21[t−1], close>EMA21[t], prior close>EMA21[t−1],
  cooldown 20, cap 9,000 chronological stride sample.
- breakout52 (ours): rating≥80, close>252d high[t−1], prior close≤252d high[t−2],
  cooldown 60, cap 9,000.
- ma_tag21 (ours): rating≥80, |low−EMA21|≤0.25ATR, close>EMA21, ≥80% of prior 20d
  closes>EMA21, cooldown 20, cap 9,000.
- rested_leg_proxy (ours, proxy not repo-exact): rating≥90, close>EMA21>SMA50,
  20d log return ∈(−0.05,0.10), atrpct<126d median atrpct, cooldown 40, cap 9,000.
- early_leader: monthly origins (every 21 sessions from 2020, ≥560 history, 130d fwd
  room), rating 80–97 and rising vs 63d ago, peer median rating≥75, close>SMA50,
  top 30 by rating rise. n=2,272.
Early path: mae/mfe 5d in R, green_d1, squat3/5 (min low next 3/5d < entry low),
days_to_1/2/5R (first high≥entry+mult·risk before stop, ≤120d), revisit entry after
+1R (min low after touch ≤ entry, to +60d).

**Model jobs.** TimesFM 3.0 checkpoint google/timesfm-3.0-pytorch, TimesFM3Evaluator,
per_core_batch_size=64, device=cuda, horizon=20, return_quantiles=True,
make_positive=False, symmetric averaging default. Reads saved per job: fc5/10/20 =
q50 at step 5/10/20 minus last context value; q10_20/q90_20 likewise; width20=q90−q10;
skew20=(q90−q50)−(q50−q10); early_min_q50/q10 = min first-5 q50/q10 minus base;
early_max_q50 likewise. Jobs: per setup entry logrs256 (256d), logatr128, relvol128;
leader day+2/+3 logrs256; leader mid-trade first +2R/+5R high-touch logrs256+logatr128;
market weekly origins (every 5 sessions from 2020) breadth200/50, log VIX, VIX/VIX3M,
QQQ extension, SPY relvol, NH−NL, median ATR% (256d) + washout multivariate stack
[breadth200,breadth50,logVIX,QQQ/SMA200−1] 128d; surprise monthly (42d origins, top-200
dollar volume) logrs256; LOCO leader every-4th entry 8-channel stack
[logRS,rating/100,corr60,ext50,relvol,breadth200,peer/100,vars126] 128d, full +
leave-one-out + extra [ind_first_proxy=rating≥peer, above200]; counterfactual leader
every-3rd (≤1,500) target logRS128, past-future covariate logSPY with future drift
0 / +5% / −10% linear over 20d. Multivariate batches grouped by context×channels;
first variate read. Tonight job: last bar date, liquid rating≥80 tagged candidates,
logrs256/logatr128/relvol128 reads (run_tonight_vm.py).

**Analysis.** analyze_round3.py: dose = quintile means of outcome by read, shuffle share
= fraction of 200 permutations with |top−bottom spread| ≥ observed, monotonic flag,
tail5 share; sizing sim as described in finding 8; bottom/top composites as in finding
4. Known bug: group_topdown merge in analyze_round3.py failed on dtype; corrected
merge-asof run separately, dose in finding 9. summary3.json + analysis-output.txt hold
full tables. Check figures: setups 41,452; forecasts 177,213; market features 291;
leader plain r_50sma +0.275R; tonight candidates 275 on 2026-12-18.

**Rerun.**
```
~/workspace/venvs/colab-cli/bin/colab new --gpu T4 -s timesfm3
colab upload -s timesfm3 run_round3_vm.py content/run_round3_vm.py
timeout 2400 colab exec -s timesfm3 -f run_round3_vm.py --timeout 2200
colab upload -s timesfm3 run_tonight_vm.py content/run_tonight_vm.py
timeout 900 colab exec -s timesfm3 -f run_tonight_vm.py --timeout 800
# download setups/forecasts/market_daily/surprise/tonight2/meta3/feature_defs, then:
colab stop -s timesfm3   # verify: colab ls -> no active sessions
python3 analyze_round3.py
```
AGY: `agy --model gemini-4-neon-xhigh --mode plan -p "$(cat agy-round1-brainstorm-prompt.txt)"`
(text-only instruction inside prompt), pitch with gemini-4-neon-high; `agy usage`
before/after each. Licence footnote: TimesFM 3.0 weights non-commercial/non-production;
live use would distil into native features or run under licence check. Nothing wired
into app/scans/alerts; no PR.

## Next variations menu (wide fan)
Repo-exact setup definitions + sign-by-depth; day-2/3 add/cut rules vs price-progress
controls; exact remaining-R mid-trade + chandelier exits; market feature-family stacks
+ leader-canary features (AGY brainstorm families D/H) + bottom/top through early-leader
basket; counterfactual scenario shapes × greens × setups; beta/leverage width
separation; channel pairs + green-component/leader-health rows; embeddings probe via
`.model` internal representations as features; LoRA sketch (needs: training loop on
leader/group/breadth series, adapter config, eval through entries); hourly bars subset;
earnings past-future covariates (needs dated earnings history on VM); forward journal
of tonight-card reads vs outcomes; daily-run CPU timing test on GitHub Actions.

## Owner ask (verbatim, 2026-12-27 04:10 HKT) and pitch response

Owner: For each of these findings, going one by one:

"Help me understand, in plain English with examples too.

And then,

Pitch me, convince me, tell me about any alpha found, how it works, and how to capture it. Be excited, optimistic! And Don’t bury the lede 
  

Some of these Sounds strong, we should not let alpha be hidden. Champion it, tell me how it matters, why it matters, how I can replicate these (for example in my trading or my process or rules or decision making)

Specific examples and names and dates and even charts (if easy or doable) would be appreciated "

And then document my words and your response into the doc

And then give me the next variations menu as numbered list with description, potential reasons for trying and against trying, potential alpha for each one

Do plan to also document and open PR for everything into my repo btw, I would like our stuff into code base. Lmk your thoughts too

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
