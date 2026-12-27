# TimesFM 3.0 pilot — spec written BEFORE results
Written: 2026-12-27 ~01:10 HKT (before any GPU run / any forecast seen)
Design discussed with AGY first (agy-round1-design.txt); AGY's sharpening adopted where feasible in one session.

## Question
Is Google TimesFM 3.0 (330M, zero-shot, Aug 2026, google/timesfm-3.0-pytorch,
non-commercial/non-production weights license) relevant to Clarence's trading
research, judged against baselines his studies already have?

## Candidate applications (from findings-index, PR #718, 68 findings)
1. **Volatility / downside excursion for stop width** (PRIMARY). His stop-width
   finding: <=0.5 ATR at first U&R after a leader 15% break = +1.63R daily.
   A forecaster plausibly adds calibrated forward range/downside quantiles.
   Vol is persistent (high SNR) — a foundation model's best shot.
2. **Cross-sectional RS continuation ranking** in/near his leader universe
   (Top RS lists, group trend-rank IC +0.053). Feed log(stock/SPY), not raw
   price, so beta doesn't dominate. Must add *incremental* IC over trailing
   momentum, else it rediscovers a moving average.
3. **Leader continuation vs failure** (leader greens/tops; model AUC ceiling
   0.54-0.62 there): does q50/q10 separate continuing leaders? Covered as a
   cohort cut of (2), not a separate event study (no event list pulled).
Rejected: bottom-timer inputs (n~8 bottoms, already failed vs random weights);
SPY/QQQ/breadth point forecasts (tiny n, strawman baselines, he uses breadth
as state filter); raw next-day direction as headline (low SNR, not his horizon).

## Data
- research-data branch of clarencelam2000/finviz-groups-tracker (PUBLIC repo,
  verified via gh api) — bars10y: 2,308 symbols, 2016-12-21..2026-12-18.
  Downloaded ON the Colab VM from raw.githubusercontent.com, sha256 verified
  against SHA256SUMS on-VM. No tokens on VM, no big data through sandbox.
- Survivorship: frozen universe may lack delisted names -> long-short decile
  spreads distrusted; rank IC + calibration are the trusted metrics.
- Adjusted vs raw: inspect bar fields on-VM; use adjusted close if present,
  else close, and state which. (Splits/dividends caveat either way.)

## Design (walk-forward, no lookahead)
- Origins: every 21 sessions from 2020-01 to 2026-10 (so 20d forward fits),
  plus weekly origins Sep-Nov 2026 for the post-release window.
- Universe per origin: names with >=300 bars history, price >= $10, top 200 by
  trailing 20d dollar volume (strictly trailing). Leader cohort = top quintile
  of 126d RS within that 200.
- Context: 256 sessions of log(price) and log(stock/SPY). Horizon 20.
  Quantiles q10..q90 saved per origin/name (small CSV back).
- Contamination canary: sign-flipped -logRS on a 50-name subset, same origins
  (subset of origins if time). Symmetric skill = generalizing; +RS >> -RS
  pre-Aug-2026 = memorization smell.
- Split every headline metric: pre-Aug-2026 vs Sep-Dec 2026 (only ~4
  non-overlapping 20d origins post-release; sanity check, not proof).
  Historical results are an UPPER BOUND, not evidence of live edge.

## Baselines that must be beaten
- Ranking: 21/63/126d momentum (RS) rank IC; incremental IC of TimesFM
  residualized on those three.
- Vol/MAE: HAR-RV (5/20/60d RV), EWMA lambda=0.94, 14d ATR%.
  Targets: forward 5/10/20d realized vol, forward ATR%, and downside MAE
  min(low t+1..t+h)/close_t - 1 scored vs q10 pinball loss.
- Calibration: 80% interval (q10-q90) coverage at h=5/10/20, overall and in
  rising-vol origins (trailing vol above its 1y median and rising).

## Metrics
Per-origin cross-sectional Spearman IC -> Fama-MacBeth mean/t across origins
(never pooled rows as independent). Per-year IC. QLIKE for vol, pinball for
q10, coverage. Directional hit only as a minor descriptive.

## Pre-registered cutoffs (AGY's, adopted)
- Ranking relevant iff incremental IC >= +0.025 (t>=2), positive >=60% of
  years, non-negative Sep-Dec 2026. Kill if IC < +0.02 or incr IC < +0.015.
- Vol relevant iff beats HAR-RV and ATR14 by >=5% QLIKE or q10 pinball, and
  80% coverage within 75-85% in both calm and rising-vol regimes.
  Kill if <2% better or coverage outside 74-86% / <60% in rising vol.
- Anything between = "interesting, not proven"; next step is a clean forward
  (live, logged-before-outcome) test, which is Clarence's call. No wiring
  into scans/alerts/app from this pilot regardless.

## Compute discipline
One Colab session (T4), everything fetched on-VM, small script up / small
results down, polls wrapped in shell timeout, stop + verify 0 assignments,
log CU before/after.

## Amendment before results — repo methodology (added 2026-12-27 ~01:12 HKT, still pre-GPU-forecast)
Sources read: knowledge/alpha-study-working-agreement.md (rules 2,3,4,6,7,10,13,14,15,17),
knowledge/eval-metrics-harness.md, knowledge/feature-library.md, findings-index.md.
Adopted:
- Rule 3: momentum continuing IS the thesis. Main ranking read is comparative:
  does a TimesFM-sorted list beat the simpler RS-sorted list (top-quintile/decile
  forward excess vs SPY, precision in top 20)? Incremental IC is secondary, not a veto.
- Harness horizons 5/10/20; Pillar 2 MAE/MFE in % and ATR14 units; family-7 ranking
  kit (top-decile lift, top-20 precision, calibration, regime split, walk-forward).
- Rule 15 floors as checks: halves (2017-21/2022-26 style -> here 2020-22/2023-26)
  same sign, most years same sign, quintile dose curve, shuffled-noise line for the
  headline ranking gap, symmetric drop-best/worst footnote (rule 17) — none a headline veto.
- Rule 7: tail reported (win%, avg win/loss, payoff), never trimmed in main read.
- Rule 4: t-stats one line, never headline. Plain numbers first.
- Feature-library trap: Yahoo adjusted price is hindsight (later splits) -> NO price
  floor. Liquidity gate = trailing dollar volume only. corr60 (moves with SPY) recorded
  as a feature cut since it held up in his studies.
- Rule 13 rerunnability: scripts + rerun block + check figure in README.
Deliberate divergences:
- Rule 10 (lists through entries, managed R main read): NOT done in this pilot.
  Reason: question is whether the forecaster adds anything at all; no entry/stop rule
  is proposed. If it passes floors, the follow-up he approves would test it through
  his entries in managed R. Fixed-horizon reads here are the harness's "extra view".
- Universe is today's ~2,300 names (survivorship, stated once per harness §6);
  long-short spreads distrusted, long-side list reads + calibration trusted more.
