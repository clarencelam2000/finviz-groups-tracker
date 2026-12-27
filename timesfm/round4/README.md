# TimesFM Round 4 — wide fan

![Dose curves](dose_curves.png)

## Lede

Round 4's headline is mid-trade, not entry: **when a leader trade has already touched +5R, TimesFM's forecast width at that moment sorts what is left almost perfectly** — remaining R under the 50SMA exit runs **−3.76 → −3.54 → −3.36 → −1.89 → +0.22R** across width quintiles (n=891, spread 3.98R, shuffle share 0.0, monotonic). At +2R the same read runs −1.01 → +0.69R (n=1,641). In plain English: narrow forecast at +5R = the move is done, protect it; wide forecast = there is still fuel, let it run. That is a decision you make on winners you already own, which is exactly where R is won or lost.

Second headline: **pessimism pays at entry, agreement pays only when everything else already agrees.** The most-pessimistic forecast quintile is the best quintile in leader10 E5 (0.45R vs plain +0.15R), leader15 E5 (0.44R vs +0.13R), breakout52 (0.56R vs +0.34R) and ma_tag21 q10 (0.97R vs +0.33R). Split leader15 by greens and the sign flips cleanly: 3 greens, pessimism pays (1.03 → 0.24R); 4 greens, agreement pays (−0.29 → +0.60R). TF disagreeing with a good-but-not-perfect setup is information; TF agreeing with a perfect setup is confirmation.

Third: **the market gate got stronger, not weaker, at 322 features.** Bottom score → forward SPY60 monotonic 2.4% → 4.9%; top score inverse 5.0% → 1.1%; the new leader-canary score inverse 5.2% → 2.1% (all shuffle 0.0). Through your setups, VIX at entry sorts early-leader PDH monotonically (early3: 0.50 → 1.53R; early5: −0.19 → 1.90R) — fear at entry is fuel for early leaders. Washout-switch-on early5/6 paid +1.22R vs +0.41R off.

Scale: 57,364 setups, 190,673 forecasts, 322 market features, 20,687 early-leader pool rows, 9,317 group rows. Nothing wired live. Quintiles below are dose lenses, never required cutoffs.

## Findings, pitched

### 1. Mid-trade width is a hold/protect dial (menu 3)
Plain remaining R after a +5R touch is −2.47R on average under 50SMA exit (giveback is the default); chandelier-3ATR remaining is +0.88R. Width sorts the 50SMA remainder monotonically (above). Rested-leg at +2R: forecast level dose 6.20 → −0.49R remaining — pessimism again. Early PDH at +5R: ATR-forecast width top quintile +7.39R remaining (n=225, tail-heavy). Capture: on any position through +2R/+5R, run one logRS forecast; wide = hold/add candidate, narrow = tighten to chandelier. Weak spot: remaining-R is measured to 50SMA exit; the dial may partly be "which exit" rather than "whether to hold" — that is still a usable decision.

### 2. Entry pessimism, greens-dependent sign (menu 1, 5, 7)
Plain baselines: leader15 E5 +0.134R (n=4,374), E6 PDH +0.451R (n=4,377, positive 9/9 years), leader10 E6 +0.432R, leader20 E5 −0.026R, early4 PDH +0.922R (n=3,552), early5 PDH +0.623R, early6 PDH +1.845R (n=122), breakout52 +0.336R, ema21_ur +0.248R, ma_tag21 +0.328R, rested open +1.287R (median −1.06R, max 367R — tail-driven, treat mean with care). Heavy-volume break −0.004R vs light +0.183R, replicating leader-tops. q10 pessimism spread grows with depth off the high (−0.19/−0.31/−0.58R by tercile) and lives in tight/mid stop-width, weak in wide stops. Examples of the scared tail (pessimistic read, huge R): RIOT 2020-12-11 +110.6R, RKLB 2024-09-19 +89.3R, MRNA 2021-05-19 +48.9R, all 3 greens. Capture: rank tonight's list by pessimism within greens bucket, not across it. Weak spot: 4-green cell n=562, dose not monotonic.

### 3. Day-2/3: price progress first, TF inside the bucket (menu 2)
Plain progress dose day2 −0.10 → 2.63R, day3 −0.07 → 2.84R — progress dominates, as it should. Inside the best-progress bucket TF still sorts hard: day3 q10 5.17 → 1.63R; day2 add-R dose 1.09 → −0.13R; residualised q10 hold-minus-cut monotonic 0.54 → −0.24R. Capture: day-3 review = progress bucket first, then pessimism rank for add/hold/cut. Weak spot: best-bucket cells are tail-driven (tail5 18% → 4%).

### 4. Exits: time and chandelier beat 50SMA for leaders (menu 3)
120d hold beats 50SMA nearly everywhere (leader15 E6 1.01 vs 0.45R; early5 PDH 1.41 vs 0.62R; rested U&R 1.56 vs 0.41R). Chandelier-3ATR: leader15 E6 0.80R, leader10 E5 0.34 vs 0.15R; early5 chandelier 0.54R < 50SMA. 21EMA exit is worst almost everywhere. Capture: leaders get chandelier/time, early leaders get time. Weak spot: 120d hold ties up capital; R per trade ≠ R per month.

### 5. Market gate + canary + through early basket (menu 4)
Bottom/top/canary doses above. Market TF: breadth200 forecast fc60 dose 0.6% → 7.4% forward SPY60; canary-family fc60 7.2% → −0.6%; can_frac90 fc60 4.0% → −1.3%. Top single features vs SPY60 include can_frac_rs70_89_chg21, median_atrpct, tqqq_qqq_logratio, vvix_vix_ratio (monotonic), iwm vol ratios, vix9d. Through setups: top_score early5 1.32 → 0.17R; canary early6 PDH 4.77/5.60 → −0.38R (n=122). Capture: gate = bottom/top/canary tercile on the nightly card; size early basket up when VIX is elevated and washout switch is on. Weak spot: market doses are weekly-sampled (n=300 origins for TF reads); overlapping windows.

### 6. Counterfactual shapes: chop-drift is the new elasticity (menu 5)
Plain elasticity was weak this round; **chop_drift** (forecast under a chopping SPY path minus calm) sorted: leader −0.16 → 0.65R, early −0.36 → 2.26R. Early v_recovery elasticity top quintile +2.21R. Capture: "does this name drift up even if the market chops?" is a better question than "does it follow the market up?" Weak spot: early cf n=342, cells tail-heavy.

### 7. Width separation: where width is real and where it is leverage in disguise (menu 6)
Breakout52 width raw 0.19 → 0.60R, but residualised on log ATR% + corr60 it flips (−0.32R spread) — there, width was mostly vol/beta. Early3/early4 width residualised spreads +0.83/+0.73R and early5 ATR-width monotonic −0.21 → 1.95R — there, width carries its own information. Beta plain is often inverted (rested beta dose 3.78 → −0.51R). Capture: use width on early leaders and mid-trade; on breakouts, check ATR% first. Weak spot: residualisation is linear; interactions remain.

### 8. Channels: logRS alone still wins; stacks add width, not level (menu 7)
logrs128 fc spread −0.90R vs pairs −0.58…−0.76R, green stack −0.62R, full8 −0.76R. Width spreads +0.30…+0.62R across every stack. Health-only weak. Capture: keep the nightly read simple (logRS256/128); use stacks only for width. Weak spot: channel subset n≈1.3–1.5k.

### 9. Early-leader emergence: width finds doublers before RS90 (early track)
Pool plain by points — cross RS90 within 63d: 3pts 23.0%, 4pts 32.0%, 5pts 45.5%, 6pts 54.9%; double within 252d: 8.3/17.4/26.2/31.1%; median days to RS90: 58/52/37/32.5. TF width sorts both: early4 stack width double-rate 11.9% → 27.4%, cross90 29.2% → 40.1%. Forecast pessimism sorts cross90 (early4 fc 43.4% → 24.2%) while optimism sorts forward-252 excess — two different questions, two different reads. Implied RS-rating crossing top quintile: cross90 39.4% vs 25–27% for the rest (but double-rate inverse — crossing ≠ doubling). Group TF width forward-126 excess −3.8% → −0.2% while plain slope-rank is inverted (+1.1% → −5.1%): TF group width beats the trailing slope rank it would replace. Early tail examples: W 2020-04-24 +111.5R (5pts, RS 79.6), CIEN 2025-07-14 +101.8R, ASX 2025-10-23 +98.4R. Capture: nightly early list ranked by width for "future doubler" and by pessimism for "crosses soon"; group width as the group filter. Weak spot: pool forward excess vs SPY is negative at 3–5pts — the money is in the PDH entry and the tail, not buy-and-hold the pool.

### 10. Embeddings, surprise, hourly, earnings, sizing (menu 8, 10, 12)
Embeddings probe worked via `.model` hooks: 524 leader15 rows, 12,800-dim pooled, PCA32 explains 83.1%. Chart-twins (20 nearest earlier, 63d purge) dose −0.27 → 0.38R, spread 0.65R, shuffle 0.113 — a live thread, small n. Surprise scanner flat this round (spread ≈ 0) — one lens, not a verdict; breach-normalised version from local re-read was also small. Hourly: 106 jobs/80 tickers, too small to read. Earnings covariate ≈ flat (n=122 both). Sizing: leader15 width tiers MAR 1.31 vs flat-0.5% 1.05; pessimism tiers 1.17–1.19; early pessimism tiers hurt (0.76/0.55 vs flat 1.12) — tier by width on leaders, flat on early. Weak spot: sizing sim is max-20-concurrent, exit-date settlement, no slippage beyond the 0.04 ATR in R.

### Tonight card
`tonight_card4.csv`: 300 candidates at 2026-12-18 with logRS/logATR/rating reads and percentiles. Top pessimism+width names include AMN (5pts, RS 87.3, q10 pct 1.00, width pct 0.83) — read the card as ranks, not orders.

## Coverage check — every owner idea

| Idea | Where addressed | Status |
|---|---|---|
| Market gate 100+ features/ratios (VIX/V3M/VIX−V3M/QQQ−TQQQ vol, vol ROC, Xd−Yd ratios) | 322-feature panel, `market_daily4.csv.gz`, `feature_defs4.json`, top-feature scan vs SPY60, family stacks | Done; TF family reads weekly n=300 |
| Bottom/top | bottom/top/canary scores → SPY/QQQ 20/60/252 + through setups | Done, monotonic, shuffle 0.0 |
| Loser anatomy / stop-out | harness MFE/MAE, barrier races, squat, loved-losers examples | Done |
| Other setups | leader 10/15/20 E5/E6, ema21_ur, breakout52, ma_tag21, pdh_rs90, rested open/U&R/PDH, early 3–6 close/PDH/urc | Done |
| Mid-trade | exact remaining-R +2R/+5R, chandelier, giveback, add-R | Done — headline |
| Input upgrades / LOCO / feature-library feeding | channel pairs, green stack, full8, health rows, logRS128 vs 256 | Done; logRS load-bearing again |
| Counterfactual | 7 SPY scenarios × leader/early/ema/breakout × greens | Done; chop-drift new |
| Group filter | group emergence TF width vs slope rank, 9,317 rows | Done |
| Early-leader basket | pool 20,687, emergence, implied crossing, washout through basket | Done |
| Washout panel | washout switch + min-breadth feature, early on/off | Done |
| Weak-tail one lens | q10 doses reported alongside fc/width everywhere | Done, one lens |
| Best-trades early path | day2/3 progress buckets + TF inside, squat/green, days-to-R in setups file | Done |
| Sizing tiers | flat vs tier vs steep MAR, leader/early | Done |
| Embeddings / LoRA | embeddings probe done; LoRA sketch below | Probe done; LoRA not run (see sketch) |
| Tonight card | `tonight_card4.csv`, 300 names | Done |
| Monotonicity one judge | monotonic flag + shuffle share on every dose | Done, one judge |
| Daily-run CPU timing | Colab CPU: 275×ctx256 = 44.26s; n=32 5.07s, n=128 21.53s | Done on VM CPU; local CPU attempt failed at weights download (proxy), not measured — nightly ~1–2 min CPU extrapolated, labelled as extrapolation |
| Fundamentals rows (FUND-EARLY sales/share) | yfinance quarterly on VM returned 0 tickers | **Open** — needs SEC company-facts with filing dates (+45d lag rule); no rows invented |
| Hourly bars / earnings covariates | hourly n=106, earnings n=122 | Done small; needs bigger pull |
| Forward journal (menu 11) | skipped per owner | Skipped |

## LoRA sketch (menu 9) — feasibility + exactly what it needs
Feasible: inner model is `TimesFM3Torch`, 330,710,976 params, hidden 1280, children `pre_transformer_resblock / transformer_stack / output_head` (probe in `probe4.json`). Rank-4 LoRA on last-4-layer q/v projections ≈ 0.4–1.2M trainable. Needs: (1) training windows from bars10y logRS with purged time splits (no same-ticker overlap across folds), (2) a frozen-backbone baseline read on identical origins, (3) one T4 session ~12–20 min for 50k windows × 2 epochs if the gate (embeddings/twins thread) justifies it, (4) licence check before any production use. Not run this round: embeddings n=524 is the cheaper first step and it is alive.

## Methodology (cold replication)
- Data: research-data `bars10y.tar.gz` fetched on-VM, sha256 `ec1899815b86f5d5cc82d15ee8c449d50d30692cbdc25cd5e3c851319ff684e8` (parts 6c18f3…/c9344c…/545e58…); industry map from repo branch `claude/elegant-babbage-hlxnfy`; yfinance on-VM for hourly/earnings/fundamentals extras. Universe 2,192 tickers × 2,514 sessions, 2016-12-19 → 2026-12-18. Survivorship: today's members — levels flattered, doses are the read. Stated once, here.
- RS rating: weighted 2/1/1/1 on 63/126/189/252 returns, percentile-ranked same-day. Liquid: 50d $vol ≥ $20M, price ≥ $5. ATR14 Wilder. logRS = log(price/SPY) scaled; logATR = log ATR% series fed as its own series (never ATR as a price forecast target).
- Setups labelled repo-exact / repo-approx / ours in `run_round4_vm.py`: leader-greens 4 flags + depth 10/15/20% E5 U&R (prior-day-low close fill) / E6 PDH; early-leader 6 points weekly scan; rested-leg label approx (spike40 definition ours); ema21_ur/breakout52/ma_tag21 from rounds 2–3.
- Entries/exits/stops/fills: stop = entry-day low − 0.1 ATR unless setup says otherwise; PDH fill max(open, prior high) — a little optimistic, labelled; slippage 0.04 ATR round trip inside R; exits 50SMA (main), 21EMA, 60d, chandelier-3ATR on closes, 120d. Managed R, tail 5R/10R, MFE/MAE ATR, barrier races (both-touch = stop), squat, excess vs SPY/QQQ/industry, beta-adjusted (β prior 120d), operations counts/concentration, halves/years, shuffle/slice — judges, none veto.
- Model: `google/timesfm-3.0-pytorch`, TimesFM3Evaluator, cuda, per_core_batch_size=64, quantiles on, make_positive=False. Contexts 128/256, horizons 20 (60 for rating/market/tonight). Reads: fc5/10/20/60, q10/q90/width/skew20, width60, early min/max.
- Rerun: `colab new --gpu T4 -s timesfm4c`, upload `run_round4_vm.py`, `colab exec -f run_round4_vm.py`, download outputs, stop, verify 0 sessions (chain in `run4_chain.sh`). Then `python3 analyze_round4.py`. Check figures: setups 57,364; jobs 172,487; forecasts 190,673; market features 322; early pool 20,687; groups 9,317; surprise 5,850; tonight 300; embeddings (524, 12800) var32 0.831; VM elapsed 1,571.4s.
- Session/CU log: two earlier sessions died at ~33–36 min (results lost, rerun trimmed to fit); final session `timesfm4c` completed and stopped, `colab ls` = no active sessions. CU balance not exposed by CLI; estimate ~0.8–1.2 CU total across attempts from T4 elapsed (final run 26 min + two lost runs), labelled estimate. Detail in `session-log.txt`, `run-output*.txt`.

## AGY log
- Brainstorm: `agy --model gemini-4-neon-xhigh --mode plan`, prompt/output verbatim in `agy-round1-brainstorm-*.txt`. Quota: start 97% weekly / 94% 5h → after 97% / 92% (weekly reset 2027-01-02T17:07:05Z).
- Pitch: `agy --model gemini-4-neon-high --mode plan`, prompt/output verbatim in `agy-round2-pitch-*.txt`. Quota before 98% weekly / 100% 5h (5h window had reset) → after 97% / 99%.
- Both prompts carried rules 16/17/19, no-cutoffs, not-a-stats-project, optimistic wide fan.

## Next menu
1. **Mid-trade width dial, forward on open positions** — For: strongest dose in the round, decision on owned winners. Against: remaining-R definition tied to 50SMA exit. Alpha: protect-vs-let-run on +2R/+5R touches.
2. **Greens × pessimism nightly rank** — For: sign flip replicated local + VM. Against: 4-green cell small. Alpha: rank within bucket, not across.
3. **Early width doubler list + group width filter** — For: double-rate 11.9% → 27.4% before RS90. Against: pool excess negative, entry matters. Alpha: earlier, more confident early basket.
4. **Chop-drift counterfactual as standard read** — For: sorted leader and early. Against: early n=342. Alpha: names that drift in chop.
5. **Embeddings chart-twins scale-up** — For: spread 0.65R at n=524. Against: purge/overlap care. Alpha: chart memory the forecast head doesn't expose.
6. **Fundamentals via SEC company-facts** — For: FUND-EARLY clean-growth is proven in repo. Against: filing-date plumbing. Alpha: fuel gauge on early pool.
7. **LoRA rank-4 pilot** — For: cheap, probe shows hooks work. Against: licence + overfit care. Alpha: model tuned to logRS dynamics.
8. **Hourly/earnings bigger pull** — For: earnings delta hinted. Against: data cost. Alpha: event-aware reads.
9. **Market gate TF weekly → daily** — For: breadth200/canary fc60 doses clean. Against: overlap. Alpha: gate timing.
10. **Surprise scanner v3 (watchlist ignition)** — For: flat now ≠ dead; breach version small-positive locally. Against: two flat reads. Alpha: names breaking their own forecast band.

*Licence footnote: TimesFM 3.0 weights are non-commercial / non-production per Google's terms — research use only here; nothing wired live, no PR.*

## Owner ask (verbatim, 2026-12-27 09:59 HKT) and pitch response

Owner: For everything in round 4, going one by one:

"Help me understand, in plain English with examples too.

And then,

Pitch me, convince me, tell me about any alpha found, how it works, and how to capture it. Be excited, optimistic! And Don’t bury the lede 
 
Some of these Sounds strong, we should not let alpha be hidden. Champion it, tell me how it matters, why it matters, how I can replicate these (for example in my trading or my process or rules or decision making)

Specific examples and names and dates and even stock charts (if easy or doable) would be appreciated "

And then document my words and your response into the doc

And then give me the next variations menu as numbered list with description, how to do, potential reasons for trying and against trying, potential alpha for each one

### Pitch response (Muse, as delivered; charts: dose_curves.png, example_stock_charts.png)

Lede: round 4's biggest alpha is not picking entries, it is managing winners you already own. At +5R, width sorts remaining R -3.76 to +0.22R monotonic, spread 3.98R. Narrow = protect, wide = let it run.

1. Mid-trade width: plain remaining after +5R is -2.47R (giveback default), chandelier +0.88R; width dose above; +2R -1.01 to +0.69R; rested +2R pessimism 6.20 to -0.49R; early PDH +5R ATR-width top +7.39R. Capture: re-forecast at +2R/+5R touches, hold/add wide, tighten narrow to chandelier.
2. Entry pessimism, greens sign flip: leader15 0.44R vs plain 0.13R, breakout 0.56 vs 0.34, ma_tag q10 0.97 vs 0.33; 3 greens pessimism 1.03->0.24R, 4 greens agreement -0.29->+0.60R. Examples RIOT 2020-12-11 +110.6R, RKLB 2024-09-19 +89.3R, MRNA 2021-05-19 +48.9R, all 3 greens (charts in example_stock_charts.png). Baselines: leader15 PDH +0.451R 9/9 years, early4 PDH +0.922R, early6 +1.845R, heavy-volume break -0.004 vs light +0.183R.
3. Day-2/3: progress dominates -0.10->2.63R, TF sorts inside best bucket day3 q10 5.17->1.63R, add-R 1.09->-0.13R. Ritual: progress bucket, then pessimism rank.
4. Exits: 120d/chandelier beat 50SMA leaders (1.01/0.80 vs 0.45R), 21EMA worst. Leaders chandelier/time, early time.
5. Market gate 322 features: bottom SPY60 2.4->4.9%, top 5.0->1.1%, canary 5.2->2.1%, VIX sorts early PDH 0.50->1.53R, washout-on early +1.22 vs off +0.41R. Nightly gate tercile + size early basket in fear.
6. Chop-drift counterfactual: leader -0.16->0.65R, early -0.36->2.26R. "Drifts up even if market chops?" beats "follows market up?"
7. Width separation: breakout width residualised flips (vol/beta costume), early3/4 residualised +0.83/+0.73R, early5 ATR-width -0.21->1.95R. Width on early + mid-trade; ATR% check on breakouts.
8. Channels: logRS128 alone beats stacks for level; stacks add width. Simple nightly read.
9. Finding leaders early: cross90 23/32/45.5/54.9% by points, double252 8.3/17.4/26.2/31.1%; width sorts doublers before RS90 11.9->27.4%; pessimism sorts crossing soon, optimism sorts 252 excess; group width beats slope-rank. Examples W 2020-04-24 +111.5R (5pts RS79.6), CIEN 2025-07-14 +101.8R, ASX 2025-10-23 +98.4R.
10. Embeddings twins spread 0.65R (n=524, alive); surprise flat; hourly/earnings small-n flat; sizing leader width tiers MAR 1.31 vs flat 1.05, early tiers hurt. Tonight card 300 names, AMN example. CPU nightly ~1-2 min extrapolated.

### Next variations menu (description / how / for / against / alpha)

1. Mid-trade width dial forward on open positions — How: nightly forecast on +2R/+5R positions, log width + decision. For: strongest dose, owned winners. Against: exit-definition tie. Alpha: protect-vs-run, give-back reduction.
2. Greens x pessimism nightly rank — How: card rank within greens bucket with sign label. For: replicated sign flip. Against: 4-green cell small. Alpha: entry sorting + sizing confidence.
3. Early width doubler list + group width filter — How: nightly early pool width rank + group width. For: double-rate 11.9->27.4% pre-RS90. Against: pool excess negative, entry matters. Alpha: earlier leaders, better basket.
4. Chop-drift standard read — How: add chop scenario to nightly forecasts. For: sorted leader+early. Against: early n=342. Alpha: chop-resilient names.
5. Embeddings chart-twins scale-up — How: 5k+ rows, purged twins, stack with greens. For: 0.65R spread small n. Against: overlap care. Alpha: chart memory.
6. Fundamentals via SEC company-facts — How: filing-date-lagged sales/share rows on early pool. For: FUND-EARLY proven. Against: plumbing. Alpha: fuel gauge.
7. LoRA rank-4 pilot — How: purged logRS windows, frozen baseline, one T4 session. For: cheap, hooks work. Against: licence/overfit. Alpha: tuned reads.
8. Hourly/earnings bigger pull — How: more tickers/origins on VM. For: event hint. Against: data cost. Alpha: event-aware timing.
9. Market gate TF daily — How: daily bottom/top/canary + breadth forecast on card. For: monotonic doses. Against: overlap. Alpha: sizing dial.
10. Surprise v3 watchlist ignition — How: breach-normalised surprise on watchlist only. For: attention early. Against: flat so far. Alpha: new setups.
11. Round-4 PR/commit on top of #738 — How: same register pattern. For: rule 18, codebase truth. Against: merge-order renumbering. Alpha: process, not trading.
