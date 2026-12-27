# TimesFM 3.0 pilot — verdict first

**Short answer: mostly no, with one live thread.** Google's TimesFM 3.0 ran fine
on a Colab T4 (one session, ~8.5 min, ~0.09 CU). As a volatility/stop-width tool
it's dead — simple ATR/EWMA beat it clearly. As a broad stock ranker it failed
the cutoffs we wrote down before running. The one thread worth your call: inside
long-term leaders, its favourite names look like *pulled-back leaders* (strong
6-month RS, weak last month) and that slice did well; and it forecasts
breadth (% above 200-day) a bit better than a simple AR(1). Neither is proven,
and the clean post-release window (Sep–Dec 2026) was negative for ranking.
Nothing is wired into anything.

## What ran
- Model: TimesFM 3.0, `google/timesfm-3.0-pytorch` (~330M), preinstalled on the
  Colab image; weights (1.32GB) downloaded on the VM. **License: weights are
  non-commercial / non-production only** (2.5 is Apache-2.0). Personal research
  pilot is the use here; a live trading dependency would need a license check
  or distillation into your own features.
- Data: `research-data` branch bars10y (repo is public, so fetched token-free
  **on the Colab VM**; sha256 verified on-VM). 2,308 symbols, 2016-12-19 →
  2026-12-18, adjusted close. Universe is today's names (survivorship — stated
  once, per your harness).
- Design (pre-registered in `SPEC-pre-registered.md`, discussed with AGY first):
  monthly origins Jan 2020–Nov 2026 (83) + weekly Sep–Nov 2026; top-200 by
  trailing dollar volume; 256-day context; 20-day horizon; 18,600 name-origins,
  41,850 series (log price, log stock/SPY, sign-flip canary subset).
- Repo guidance followed: working-agreement rules 3 (momentum is the thesis —
  comparative read vs simpler RS sort), 4 (t one line, not headline), 7 (tail
  kept), 13 (rerunnable, below), 15/17 floors as checks (halves, years, dose
  curve, shuffle, symmetric trims as footnotes); eval-harness horizons 5/10/20,
  MAE/MFE, ranking kit; feature-library traps (no adjusted-price floor —
  hindsight; corr60 cut). **Divergence:** rule 10 (lists through entries,
  managed R) not done — this pilot asks whether the forecaster adds anything at
  all; if you green-light a follow-up, that test goes through your entries.

## Results (plain numbers; full tables in summary.json)
### 1. Ranking names by forecast RS — failed its gates, interesting shape
- IC (per-origin, 83 origins): TimesFM **+0.026**; rs21 −0.001, rs63 −0.020,
  rs126 +0.017. Incremental over rs21/63/126: **+0.020** (gate was ≥+0.025).
  Halves +0.035 (2020–22) / +0.018 (2023–26); 5 of 7 years positive.
- Dose curve (quintile → next-20d excess vs SPY): −1.37 / −0.79 / −0.42 /
  −0.42 / −0.44% (universe −0.69%). **All the signal is avoiding the bottom
  quintile**; top half is flat. Bottom quintile = recent runners with weak
  6-month RS; top quintile = strong 6-month RS (+13%) after a weak month.
  Rank correlation with rs21 is −0.25: it's substantially a pullback filter.
- Leader cohort (top quintile rs126, n=3,403): IC +0.027; its top quintile
  **+0.74%** excess/20d (52.9% win) vs cohort −0.29% and vs rs63-sorted
  −1.04%. Simple anti-extension sorts (lowest rs21/rs63) only got +0.14/+0.11%
  — so it's not just "-rs63" in disguise (stage-0 check, `stage0-checks.txt`).
- corr60 ≥ 0.5 names (your "moves with SPY" feature): IC +0.051, stable across
  halves (+0.046/+0.055). Post-hoc subgroup — treat as a lead, not a finding.
- **Sep–Dec 2026 (post-release, cleanest window): IC −0.072** over 13
  overlapping origins (~3–4 independent windows; AGY: ~1.2σ, uninformative
  alone, but it doesn't rescue failed gates either).
- Contamination canary: sign-flipped RS scored the same as real RS
  (+0.040 vs +0.036, symmetric averaging off, 30 mega-caps) — no sign of
  ticker memorisation; still, pre-Aug-2026 history is an upper bound, not
  proof of live edge.
### 2. Volatility / stop width — dead
- 80% interval coverage 77.7/75.6/72.2% at 5/10/20d (gate 75–85%).
- Vol QLIKE: TimesFM width 0.55 vs EWMA 0.38, HAR 0.39, plain rv20 0.48.
- q10 downside (MAE) pinball: worse than ATR14 and rv20-Gaussian at every
  horizon. Keep ATR for stop width; TimesFM adds nothing here.
### 3. Aggregate series — breadth200 only
- % above 200-day, 20d: MAE 8.13 vs no-change 8.57 (83 origins); on the 71
  origins where an expanding AR(1) can be fit, TF 7.43 vs AR(1) 7.78;
  direction 62% vs 56%;
  coverage 80.7%. Breadth50 loses to AR(1). SPY/QQQ: no better than no-change,
  coverage 65–70% — dead.
- Multivariate [stock RS + SPY] ablation ran (70 forecasts, corr 0.13) — too
  small to judge; industry-peer multivariate not tested (no group map in bars).

## AGY's take (round 2, full text in agy-round2-results.txt)
Failed every pre-registered gate → default kill. Vol dead, SPY/QQQ dead,
breadth needed the AR(1) check (done above: breadth200 survives it, breadth50
doesn't). Ranking: only follow-up worth it is a leader-event test through your
managed-R entries (Q1 veto + incremental score vs green flags, seed controls,
and simple pullback features), with a hard kill rule; even a pass = distil the
shape into native features given the license. My view agrees, with breadth200
slightly stronger than AGY expected.

## Your calls (nothing wired, no alerts, no app change)
1. **Leader-entry test** (the AGY stage-1 design): TF as one ranked feature /
   bottom-quintile veto on your historical leader entries, alone then stacked
   with green flags, leave-one-out, managed R. Needs the leader event list from
   the repo studies + one more short Colab session. Kill rule pre-agreed.
2. **Breadth200 as a regime input**: cheap to log forward weekly and score
   against AR(1); or drop it — it's a small MAE edge on 71 origins.
3. **Kill it here**: defensible — gates failed, license is awkward, and your
   hand features (AUC 0.76) have beaten every generic model so far.

## Rerun (rule 13)
```
colab new --gpu T4 -s timesfm
# on VM: fetch bars10y parts from raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/research-data/bars10y/ (see probe_vm.py), verify sha256, untar to /content/bars
colab upload -s timesfm run_pilot_vm.py content/run_pilot_vm.py
colab exec -s timesfm -f run_pilot_vm.py --timeout 900
colab upload -s timesfm run_aggregate_vm.py content/run_aggregate_vm.py
colab exec -s timesfm -f run_aggregate_vm.py --timeout 900
colab download -s timesfm content/results.csv.gz results.csv.gz  # + aggregate/canary/multivariate.csv, run_meta.json
colab stop -s timesfm
python3 analyze.py   # writes summary.json
```
Check figures: 18,600 rows, 83 monthly origins, TF IC +0.0256, vol QLIKE 0.5515.
Who ran what: Muse subagent (this pilot), design + interpretation discussed
with AGY (agy-round1-design.txt, agy-round2-results.txt); main agent to verify.
Files: SPEC-pre-registered.md, probe/install/run/aggregate scripts, analyze.py,
results.csv.gz, aggregate.csv, canary.csv, multivariate.csv, summary.json,
stage0-checks.txt, session-log.txt.
