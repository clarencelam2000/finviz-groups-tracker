# TimesFM Round 2 — The Deep Dive

## Scared models, wide fans, ignition reads — and the round that turned a forecaster into a sorting dial for leader entries

This document is the super-detailed record of TimesFM round 2 (run 2026-12-26/27), written at the
owner's instruction to the same standard as the round-1 and round-4 deep dives: plain English,
headlines and sections, every finding pitched with examples, dose tables, names and dates from the
data, what was checked beyond R, mechanism hypotheses labelled as hypotheses, how to capture each
read in the owner's actual process, and the weak spots stated in the open. It is roughly ten times
the detail of the original round-2 README and chat pitch (4,608 words), and every number in it has
been re-audited against `summary2.json`, `consistency.json`, `reread.json` and — where those files
are truncated or imprecise — recomputed from the frozen raw tables. The audit found real
imprecisions, including one headline number that was simply wrong (+0.94R, corrected to +0.83R
below, with the story of how the error propagated). They are listed in the Corrections and Numbers
audit sections, not smoothed away.

And the persistence instruction that triggered this audit, as relayed for this work: keeping tables
small and not committing raw results to the `research-data` branch may hurt data persistence; there
is no reason to keep tables small; **persistence wins over tidiness**. That instruction has been
acted on literally. Every round-2 file — the 3.7 MB event table with all 7,224 leader-break entries
and their forecasts, the monthly and group tables, the feature-stack tables, every script, every
log, both AGY prompts and outputs verbatim, the summary and consistency JSONs including the
truncated `summary2.json` exactly as it was written — is now committed to the `research-data`
branch under `timesfm/round2/`, with a sha256 manifest in the appendix of this document and a
`SHA256SUMS` file beside the data. Nothing was omitted for size: the round is 13,523,645 bytes
across 27 original files (plus this deep dive), the largest single file is `monthly2.csv.gz` at
4,169,272 bytes, and GitHub's per-file limit is 100 MB, so there was never a size reason to keep
any of it out. The only omission, named rather than silent, is `__pycache__/*.pyc` (2 files,
46,801 bytes of regenerable Python bytecode). The `research-data` branch exists precisely for
this — its README says it "holds the raw inputs our studies were run on, so a study can be rerun
byte for byte after the chat folder that made it is gone." Round 2's raw outputs were exactly
that: a single copy in a chat-side folder. They are frozen now. The PR structure follows the
decision already made and documented in PR #738: one docs PR (#738, branch `claude/timesfm-study`,
not merged, merge is the owner's) carrying this deep dive at `knowledge/timesfm-round2-2026-12.md`
plus a mirror of the sha256 manifest, and the raw data on the separate `research-data` branch
under `timesfm/round2/`. One PR for the docs because rounds 1–4 share registers and splitting
would multiply register conflicts; raw tables on `research-data` by that branch's own charter,
which keeps multi-megabyte binaries out of the docs diff and keeps its merge safe.

## The lede, unburied

**Round 2 is where the alpha showed up, and it is not "TimesFM predicts direction." It is that
TimesFM, asked the right questions at your entries, measures washout, dispersion and ignition —
and those reads sort your existing leader setups from +0.28R plain to +0.64R, +0.71R, even
+1.22R slices.** That sentence was the lede of the original chat pitch, and this audit — which
recomputed every dose from the raw tables, capped the extreme R values, re-ranked within entry
months, and separated fan width from spot volatility — stands behind it, with the corrections and
caveats in this document attached. This is not a new strategy. It is a better sorting and sizing
dial on the trades you already take, and sorting is exactly the kind of alpha that compounds:
you do not need more trades, you need the same trades weighted toward the ones carrying the tail.

The five reads that carry the round, in one breath each. **Scared-model convexity:** at 7,224
leader-break U&R entries, the names TimesFM is most pessimistic about on its downside (q10) read
made +0.71R, dose falling step by step to −0.03R for the names it likes most — the model is
gauging washout depth, and washout is what a U&R trader buys. **Fan width:** the wider the
forecast interval (q90−q10), the better the entry paid, 0.08R climbing monotonically to 0.64R —
with a tight stop capping the downside at about 1R, dispersion works for the entry, though this
audit shows width is partly spot volatility in a costume and must be read inside volatility
context. **Volatility ignition:** forecast the ATR% series itself and the top expansion quintile
made +0.69R; monthly, the same read predicts realised ATR expansion monotonically in 7 of 7
years — the coil before the move, measured. **Volume awakening and spring-loaded extension:**
a rising relative-volume forecast at the trigger paid +0.55R (and inverts on calendar scans —
origin is part of the signal), and entries where forecast extension versus the 50SMA is still
compressed paid +0.64R falling to 0.00R as extension grows. **Two modes of reclaim:** stack the
forecast with your green flags and two distinct animals appear — 4 greens plus model agreement
+1.22R (n=220), 3 greens plus model disagreement +0.83R (n=491, corrected from the +0.94R
originally pitched; the +0.94R was a different slice, 3 greens plus feature-stack disagreement,
n=377 — see Finding 6). Around those sit the smoother-series reads: 60-day horizon and 512-day
context beat the round-1 settings, industry-group RS forecasts dose upward (IC +0.039) while
trailing group momentum doses perfectly downward, and the round-1 re-reads show the downside q10
out-ranking the median (IC +0.034 versus +0.026).

Why it matters, championed plainly: your edge was never direction prediction — it is entry, stop
and tail capture. What round 2 found is a pretrained pattern-reader that, at your entries, sorts
which of your setups carry the tail, in dose curves that climb or fall step by step and hold
across most years and against label shuffles. The beyond-R audit in this document makes the
mechanism impossible to miss: in the scared quintile the win rate is only 23.7% but the average
win is +6.13R and 6.0% of trades reach 5R+, against 37.6% wins, +1.25R average wins and 1.3%
5R+ in the model-loved quintile. The alpha is tail concentration, sorted in advance. Sizing by
dose within your existing risk cap is how that becomes account-level alpha, and rounds 3–4 later
put account-simulation numbers on exactly that (MAR 0.96 flat to 1.26–1.36 tiered in round 3;
1.05 to 1.31 in round 4's repo-exact rerun). Nothing in round 2 was wired into any app, scan or
alert, and nothing in this document wires it. It records, pitches and freezes the evidence so the
alpha is not hidden and cannot be lost.

## What you asked for, in your words

The owner's pitch ask for round 2 (verbatim, 2026-12-27), which produced the chat pitch reproduced
in the round-2 README and expanded here:

> For each of these findings, going one by one:
>
> "Help me understand, in plain English with examples too.
>
> And then,
>
> Pitch me, convince me, tell me about any alpha found, how it works, and how to capture it. Be
> excited, optimistic! And Don’t bury the lede
>
> Some of these Sounds strong, we should not let alpha be hidden. Champion it, tell me how it
> matters, why it matters, how I can replicate these (for example in my trading or my process or
> rules or decision making)"

The standing rules the round ran under (owner's rules 16/17/19, as carried in the README and in
both AGY prompts): results are limited by our criteria, tests, evals and creativity; do not be
by-the-book statisticians, this is not a stats project; never propose kill gates, go/kill
cutoffs, statistical vetoes or parking the model; be optimistic, start from "this might work",
pitch every finding and propose the variations a trader would try; monotonicity and slice/shuffle
consistency are one judge among the full kit, not the only judge; the post-release window is not
a criterion. Later the same night the owner added the clarifications that still govern this
series, quoted in full in the README and summarised here because they shape how this document is
written: weak-tail removal is one focus among many, not a limit on exploration; the chat line
"Model-loved + narrow fan + no ATR expansion + stretched extension is a skip profile — the
anti-trade" is retracted as stated, because it stacked separate dose-curve bad ends into an
untested combination, and combinations can flip sign (model-loved plus 4 greens was +1.22R, the
best slice in the round); "keep the fan wide" means keep exploration wide, not that everything
is about forecast-fan width or volatility, and wide fan is not proven good in general — width may
proxy spot volatility, beta or leverage and must be separated from ATR%/beta before any claim;
never ban anything, no blanket pessimistic statements, no cutoffs required; all methodology must
be documented in enough detail to be replicated cold by another quant or agent; AGY runs use
Gemini Neon High/XHigh explicitly with model and weekly quota logged and reported (in round 2,
as disclosed below, the AGY model was not in fact logged — that gap is owned in this document,
not papered over). The owner's full verbatim message of 2026-12-27 03:07 HKT and Muse's response
are preserved in the round-2 README, frozen on `research-data`, and the liked-directions list in
that message — market-conditions gate with 100+ features, loser anatomy, other setups, mid-trade
management, input upgrades, counterfactual covariates, group filter, early-leader basket,
washout panel, leave-one-channel-out, market bottom/top indicators, early-path separation,
sizing-tier account simulation, embeddings/LoRA explained — became the round-3/4 programme. The
menu section near the end of this document tracks each item to what actually happened.

## How to read this document

### Quintiles are lenses, never cutoffs

Every dose curve in round 2 sorts trades or names into five equal buckets (quintiles) by a read
and shows the outcome in each bucket, low read to high read. Quintiles are a lens for seeing
shape — does the outcome climb step by step, fall step by step, peak in the middle? — never a
threshold to adopt. No cutoff is required or proposed anywhere in this document. When a capture
idea says "size the scared end up", it means dose-rank tonight's candidates and weight by rank
within your existing 0.1–0.5% risk range; the exact tiering is a later account-simulation
question (answered in rounds 3–4), not a rule asserted here. Two ranking details matter and are
stated wherever they bite: event quintiles in round 2 were ranked **pooled across all years**
(2019–2026 for the forecast subset), not within each entry date, so a "quintile" mixes eras and
volatility regimes; this audit re-ranked within entry month as a check (Finding 1) and the shapes
survive, slightly compressed. Monthly and group quintiles were ranked within each origin, which
is the tonight-list geometry.

### What the numbers mean, in plain English

**R** is profit or loss in units of initial risk: entry at the U&R close, stop at the entry-day
low minus 0.1 ATR, so 1R is the distance from entry to stop. The headline exit is a close below
the 50SMA (maximum hold 120 sessions); 21EMA, 20-day and 60-day exits are shown beside it.
Round-trip slippage of 0.04 ATR is charged inside every R. **Plain list** is the same entries
with no forecast sorting: +0.275R mean, 33.7% win rate, 3.3% reaching 5R+, median −0.615R — a
tail-carried distribution, which is the whole point: most trades lose a little, a few win
enormously, and the reads sort where the enormous ones live. **IC** (information coefficient) is
the rank correlation between a read's ordering and the realised ordering, per origin, averaged;
+0.03 to +0.04 is the scale of the monthly/group reads here. **Shuffle share** is the fraction
of 200 label reshuffles whose quintile spread matched or beat the observed spread — 0.0% means
none of 200 shuffles reproduced the gap. It is one judge among many, a footnote-strength piece
of evidence, never a gate. **Greens** are the four leader-greens flags measured at the break:
more than 10% above the 200SMA, 126-day return at least +30%, break-day volume ratio under 2,
peer median RS rating at least 75.

### Mechanism labels

Where this document says why a read might pay, that is a **hypothesis**, labelled as such, in the
owner's trader logic — washout depth, dispersion with a capped downside, range expansion out of a
reclaim. The dose curves are measurements; the stories are the best current explanations, offered
so the next variation can test them. Inversion is treated as information throughout: a forecast
that reliably points the "wrong" way at a setup is a washout or extension gauge, pitched as what
it measures, not as a failed direction call.

## Did we check more than just R? Yes — here is exactly what, and where the gaps are

The owner asked this question explicitly for the deep-dive series, so here is the honest inventory
for round 2. The original round-2 analysis checked: managed R under four exits (50SMA, 21EMA,
20-day, 60-day) with days held; win rate and median per quintile; 5R+ share on the plain list;
era and year splits; green-flag stacking; shuffle shares and year-by-year spread signs for eleven
headline reads (`consistency.json`); forward excess return versus SPY at 20/60 days beside the R
reads; monthly ICs and realised-ATR/relative-volume targets for the series forecasts; group ICs
against trailing-momentum baselines; and, in the round-1 re-read, MAE/MFE, tail shares above
+10%/+20%, veto/top-quintile list reads, era/year tables and sizing-tier arithmetic in percent
units. That is already well beyond mean R.

This audit recomputed, from the frozen raw tables, the fuller beyond-R kit for every headline
read: per-quintile n, mean, median, win rate, 5R+ and 10R+ tail rates, average win and average
loss, 10th/90th percentile R, mean days held, mean 20-day MAE and MFE in ATRs, forward excess
20/60, mean risk width and spot ATR% per quintile (so the reader can see what else the quintiles
are sorting), industry concentration and top-10 R concentration per slice, signals per month
(mean 70.1 entries/month, median 64, max 257 across 103 months), plain-feature baselines beside
every forecast read (rs21, rs126, greens, risk width, peer RS, spot ATR%), capped-R sensitivity
at 20R/10R/5R, within-entry-month re-ranking, width inside spot-ATR% terciles and width divided
by ATR%, and correctly-labelled era splits. Those tables are in the finding sections; Appendix
table D collects the recomputed headline doses.

The gaps, named plainly. **No account simulation in round 2** — concurrency, position caps,
drawdown and MAR were not computed; the only sizing arithmetic was R-per-unit-risk on the
headline forecast, and it was run in the wrong direction (down-weighting the pessimistic
quintile, which the inverted dose says is the good end — see Corrections); rounds 3–4 did the
account sim properly. **No barrier-race or early-path decomposition** — days to +1R, MAE before
MFE, return-to-entry and squat rates were not computed from round-2 tables (the raw tables do not
carry daily paths, only 20-day MAE/MFE aggregates); round 3 measured early path directly.
**No beta-adjusted or industry-excess returns** for event reads — forward excess is versus SPY
only. **No calibration scoring** (pinball/coverage) for the event fans — width is used as a
sorting read, not scored as a probability statement. **Spot extension was not saved** beside the
extension forecast, so forecast-versus-spot separation for Finding 5 cannot be done from the
frozen tables; the input series would need regeneration. **No leave-one-channel-out** for the
feature stack in round 2 (round 3 did it: the logRS row is load-bearing). **Fundamentals and
earnings covariates** were not touched. None of these gaps is a reason to discount what was
measured; they are the menu, and most were cooked in rounds 3–4.

One beyond-R result deserves headline treatment because it reframes every mean in the round:
**the R distribution is extremely tail-concentrated.** The ten largest trades (RIOT 2020-11-02
+236.0R, AXTI 2025-12-01 +155.6R, LITE 2025-06-23 +97.0R, RKLB 2024-09-19 +89.3R, VRT
2023-11-09 +77.4R, MOH 2018-04-06 +74.6R, SONO 2020-10-21 +74.4R, FICO 2019-01-22 +68.4R, DDD
2021-01-04 +64.6R, SFIX 2020-09-29 +61.4R) contribute 50.3% of the plain list's total R; removing
them halves the plain mean from +0.275R to +0.137R. Cap every trade at 20R and the plain mean is
+0.106R; cap at 10R and it is −0.005R; cap at 5R, −0.126R. This is not a flaw in the study — it
is the owner's stated game, big-tail capture with a tight stop — but it means every dose curve
must be read as "where does the tail live", the tail-rate and average-win columns matter as much
as the mean, and any live capture must survive position caps and concurrency, which is why the
round-3/4 account simulations (with max concurrent positions and risk tiers) are the right
follow-up evidence rather than the raw means alone. The dose shapes do survive capping at 20R in
compressed form (q10: 0.235/0.171/0.139/0.055/−0.048R; width: 0.041/0.061/0.110/0.163/0.177R;
ATR expansion top quintile 0.349R), and mostly flatten at 10R — exactly what tail-sorting alpha
should look like.

## The setup every event finding stands on

Round 2 ported the leader-greens study definition and asked TimesFM questions at its entries.
A **leader** is a name whose RS rating (app-style weighted momentum percentile) reached 90 or
higher sometime in the prior 126 sessions. A **break** is the first close at or below 85% of the
52-week high (a 15% break) while 20-day dollar volume is at least $20M. The **entry** is the
first U&R-style reclaim within 40 sessions: a day whose low undercuts the prior day's low and
whose close recovers back above that prior low, bought at the close. Stop at the entry low minus
0.1 ATR; headline exit on a close below the 50SMA, maximum 120 sessions; 0.04 ATR round-trip
slippage inside R. That produced **7,224 events** across 1,635 tickers and 139 industries, entry
dates 2018-03-02 to 2026-09-17, about 70 entries a month. The plain list: **+0.275R** mean,
median −0.615R, win 33.7%, 5R+ share 3.3%. The green-flag count dose reproduces the repo study
in this port — 0 greens +0.010R (n=653, win 39.8%), 1 green +0.148R (2,363), 2 greens +0.326R
(1,667), 3 greens +0.357R (1,915), 4 greens +0.642R (626, win 30.7%, 5R+ 4.3%, mean hold 8.2
days versus 2.5 days for 0 greens) — the checklist sorts, and it sorts the same way the forecast
reads do: fewer, bigger wins at the good end. Other exits on the plain list: 21EMA +0.114R (win
36.9%), 20-day +0.285R, 60-day +0.438R (win only 14.4%, 5R+ 8.6%) — patience is paid in this
setup, a fact round 4 later sharpened into "time and chandelier beat the 50SMA; the 21EMA is a
leak".

Two sample facts the original pitch blurred, stated exactly here. First, **forecasts exist for
6,730 of the 7,224 events**, not all of them: events whose entry index was under 520 sessions
into the bar history got no forecast job, which removes all 472 events from 2018 and 22 from
2019. Every event dose quintile is therefore n=1,346, the forecast-subset plain mean is +0.284R
(not +0.275R), and "6/8 years" consistency counts run 2019–2026. Second, the era label
"2020-22" in the original analysis code is `year <= 2022`, so it silently includes the 2019
forecast events (451 of them); correctly split, plain R is 2018–19 +0.271R (n=945), 2020–22
+0.300R (2,727), 2023–26 +0.257R (3,552). Neither fact changes any headline shape; both are the
kind of imprecision a cold replicator would trip on, so they are corrected here and in the audit
list.

## Finding 1 — Scared-model convexity: when TimesFM is most pessimistic about a broken leader, that is your best entry

### The plain-English version

Take the 6,730 leader-break entries that carry forecasts. At each entry, ask TimesFM: "here are
256 sessions of log(stock/SPY) — where is this relative-strength line going over the next 20
sessions, and how bad is the downside (q10) case?" Sort entries by that downside read. The names
the model hates most — the most pessimistic fifth on q10 — made **+0.706R**. Then +0.359R,
+0.278R, +0.108R, and **−0.031R** for the fifth the model likes most. Perfectly monotonic, every
step down. Shuffle share 0.5% (one of 200 label reshuffles reproduced a spread that large), spread
the same sign in 6 of 8 years. The median forecast read (fc20) tells the same story slightly less
cleanly: +0.544 / +0.317 / +0.253 / +0.151 / +0.154R, shuffle 5.0%, 7 of 8 years. The break-day
forecast, asked before the reclaim even happens, also doses inverted (fc20: 0.494 / 0.385 / 0.367 /
0.074 / 0.027R; q10 at break: 0.635 / 0.517 / 0.146 / 0.048 / 0.001R), and the early-path read —
the worst point of the median forecast path in the first five sessions — doses 0.323 / 0.371 /
0.353 / 0.260 / 0.112R. Every way of asking "how ugly does this still look to the model" sorts the
same direction. Example, in trader terms: two broken leaders reclaim today. One already looks
fine to the model — relative strength stabilising, downside case shallow. The other still looks
like a falling knife — the model's downside case is deep. The falling-knife-looking one is your
tail trade. Your tight stop makes being wrong cheap (average loss in the scared quintile is
−0.978R, barely worse than the −0.801R in the loved quintile), and the survivors snap back
hardest.

### Beyond R: this is tail sorting, measured

| q10 quintile (scared → loved) | n | mean R | median | win | 5R+ | 10R+ | avg win | avg loss | days held | MAE20 (ATR) | MFE20 (ATR) | fwd excess20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Q1 most pessimistic | 1,346 | +0.706 | −1.051 | 23.7% | 6.0% | 3.6% | +6.13R | −0.978R | 10.1 | −1.83 | +2.77 | −0.7% |
| Q2 | 1,346 | +0.359 | −0.766 | 32.4% | 4.1% | 2.4% | +2.97R | −0.892R | 7.1 | −2.15 | +2.67 | −0.2% |
| Q3 | 1,346 | +0.278 | −0.455 | 36.2% | 3.4% | 1.3% | +2.24R | −0.837R | 5.9 | −2.16 | +2.54 | −0.7% |
| Q4 | 1,346 | +0.108 | −0.407 | 36.6% | 2.3% | 1.3% | +1.73R | −0.826R | 4.5 | −2.35 | +2.41 | −0.8% |
| Q5 most loved | 1,346 | −0.031 | −0.343 | 37.6% | 1.3% | 0.7% | +1.25R | −0.801R | 3.4 | −2.22 | +2.44 | −0.8% |

Read that table the way the owner trades. Win rate climbs the "wrong" way (23.7% → 37.6%) while
mean R collapses — the scared bucket wins less often and wins enormously more. The 5R+ rate
nearly quintuples from loved to scared (1.3% → 6.0%), the 10R+ rate quintuples (0.7% → 3.6%),
average win quintuples (+1.25R → +6.13R), and winners are held three times as long (10.1 versus
3.4 mean days) because they keep working instead of tagging the 50SMA exit. Forward excess versus
SPY at 20 days is flat across quintiles (−0.7% to −0.8%) — this is not a direction signal in
percent terms; it is convexity in R terms, created by the interaction of washout depth with your
stop geometry. The exit table says the same: scared-quintile R by exit is 50SMA +0.706R, 21EMA
+0.337R, 20-day +0.457R, 60-day +0.680R, against loved-quintile −0.031 / −0.031 / +0.223 /
+0.356R — the scared end pays under every exit, most under the patient ones. Names and dates from
the scared quintile's tail: RIOT entered 2020-11-02 (3 greens, q10 −0.282, +236.0R over 112
days), AXTI 2025-12-01 (4 greens, q10 −0.329, +155.6R), RKLB 2024-09-19 (+89.3R), DDD 2021-01-04
(+64.6R), BE 2025-07-18 (+60.1R), TWST 2026-05-19 (+52.3R), MRNA 2021-05-19 (+48.9R), VISN
2025-06-17 (+40.2R). The worst scared-quintile outcomes are ordinary stop-outs around −1.31R
(CIFR 2024-04-04 −1.340R is the worst) — the downside of the bucket looks like every other
bucket's downside, which is precisely the asymmetry being bought. Concentration is real: the top
10 trades supply 85.2% of the scared quintile's total R, and biotechnology is its largest
industry (81 of 1,346), then oil & gas E&P (64), capital markets (51), semiconductors (45) —
washed-out former leaders in volatile groups, exactly where a trader would expect snapback tails.

Two audit checks the original round did not run. **Within-month re-ranking:** quintiles ranked
pooled across 2019–2026 mix volatility regimes — a scared reading in 2020 is not the same animal
as a scared reading in 2024, and tonight's list is ranked cross-sectionally. Re-ranking q10
within each entry month (months with at least 20 forecast events, n=6,693) gives 0.543 / 0.517 /
0.337 / 0.042 / −0.043R — compressed at the top, same shape, same sign, loved end still
negative. The read is not an era artefact. **Plain baselines beside it:** sorting the same
entries by spot features a trader already has — rs21 at break doses 0.110 / 0.135 / 0.002 / 0.271 /
**0.857R** (the strongest single plain sort in the round, top quintile tail 7.1%), spot ATR%
0.100 / 0.183 / 0.229 / 0.134 / 0.728R, rs126 top quintile 0.484R, risk width inverted (tightest
risk quintile 0.537R at Q2, widest 0.000R). Honest championing means saying this out loud: plain
rs21 and spot ATR% sort this setup at least as hard as the forecast reads do, in pooled quintiles.
What the forecast adds is a different cut — washout shape as read by a pretrained model, stacking
with greens in a way spot features were not tested for here — and rounds 3–4 tested the stack and
the sizing. The alpha claim is the sorting dial, not that TimesFM beats every hand feature.

### Mechanism hypothesis (labelled) and capture

Hypothesis: after a 15% break the chart still looks ugly to a time-series model trained on
generic series, so it projects more downside; the depth of that projected downside measures how
complete the washout looks. With a tight stop the low win rate is cheap; the names that survive
the ugliest tape snap back hardest. The forecast is reading washout depth, not direction — and
washout is literally what a U&R trader buys. Capture: at entry, rank tonight's candidates by
forecast pessimism (q10 first, fc20 second), size the scared end up within your 0.5% cap, size
the model-loved end down or pass it — subject to the greens interaction in Finding 6, because
model-loved plus 4 greens is the best slice in the round and combinations flip sign. Weak spots,
in the open: era split is uneven — headline fc20 quintiles (pooled ranks) were 0.912 / 0.347 /
0.404 / −0.089 / 0.025R in the mislabelled "2020-22" era (2019–2022 forecast events) against
0.250 / 0.287 / 0.111 / 0.368 / 0.265R in 2023–26, and year spreads for q10 were wrong-signed in
2022 (+0.091) and 2023 (+0.438) while huge in 2020 (−2.277) and 2025 (−1.534). It may be partly
a high-volatility-tape engine. Re-ranked within correctly-labelled eras, fc20 doses are
2020–22: 0.902 / 0.273 / 0.418 / −0.130 / 0.036R and 2023–26: 0.211 / 0.332 / 0.093 / 0.381 /
0.265R — the scared end still leads in both, the loved end stops being negative in the later
era. Next variations as they stood: other entries (prior-day high, 21EMA reclaim), exits,
break-plus-entry forecast stacking, sizing by pessimism dose. Rounds 3–4 ran all of those; the
sign flips by setup depth and the day-3 re-forecast is sharper still (menu section).

## Finding 2 — Interval width: uncertainty itself is the feature

### The plain-English version

Forget the forecast line; look at how wide the fan is — q90 minus q10 at 20 days on the same
log(stock/SPY) entry forecast. Dose perfectly monotonic climbing: **0.077 / 0.103 / 0.212 /
0.387 / 0.640R**, shuffle share 0.0%, spread same sign in 5 of 8 years. Example: same setup,
same stop — one name's future looks like a narrow corridor, another's like a wide-open field.
The wide field paid about eight times more per trade in mean R, because your stop caps the
downside near 1R while dispersion gives the upside room. Round 1 threw this away by ranking only
the median; the fan was carrying signal all along. The multivariate stacks agree: mv4 width doses
0.109 / 0.047 / 0.160 / 0.518 / 0.484R (n=6,162 with industry series), feature-stack width
0.127 / 0.073 / 0.421 / 0.153 / 0.535R (n=6,051) — top quintile +0.54R as originally pitched,
shape less clean than the univariate fan. Skew, by contrast, does not dose at events
(0.276 / 0.481 / 0.065 / 0.334 / 0.263R) — it is width and downside depth that sort, not fan
asymmetry. That negative is reported because it disciplines the story: not every quantile read
works everywhere.

### Beyond R, and the width-versus-volatility separation the owner demanded

| width quintile (narrow → wide) | mean R | median | win | 5R+ | 10R+ | avg win | avg loss | days | spot ATR% | risk (ATR) |
|---|---|---|---|---|---|---|---|---|---|---|
| Q1 narrowest | +0.077 | −0.445 | 36.7% | 2.7% | 1.1% | +1.67R | −0.844R | 4.5 | 3.5% | 0.781 |
| Q2 | +0.103 | −0.363 | 38.0% | 2.5% | 0.9% | +1.61R | −0.817R | 4.9 | 4.2% | 0.748 |
| Q3 | +0.212 | −0.466 | 34.8% | 2.9% | 1.9% | +2.18R | −0.838R | 5.5 | 4.8% | 0.720 |
| Q4 | +0.387 | −0.715 | 32.2% | 3.6% | 2.4% | +3.07R | −0.884R | 6.8 | 5.8% | 0.691 |
| Q5 widest | +0.640 | −1.046 | 24.8% | 5.4% | 3.0% | +5.48R | −0.959R | 9.3 | 9.4% | 0.665 |

Same tail signature as Finding 1: win rate falls, average win and tail rates climb, holds
lengthen. But look at the spot ATR% column — it climbs from 3.5% to 9.4% across width quintiles,
and the audit correlation between fan width and spot ATR% is Spearman +0.736. The owner's
scepticism was exactly right to demand separation: is width information, or is it "buy volatile
names" in a costume? Three audit cuts. **Width divided by spot ATR%** doses 0.381 / 0.220 /
0.408 / 0.264 / 0.146R — flat to inverted; normalised width does not sort this setup. **Width
inside spot-ATR% terciles:** in the calmest tercile, width quintiles dose 0.014 / 0.160 / 0.035 /
−0.020 / 0.220R; middle tercile 0.101 / 0.239 / 0.239 / 0.185 / 0.182R; most volatile tercile
0.237 / 0.386 / 1.588 / 0.243 / 0.451R (the 1.588R middle cell is tail noise, n=448). Inside
volatility buckets the clean staircase mostly dissolves — width's pooled dose is substantially
volatility sorting. **Within-month re-ranking** keeps a staircase (0.030 / 0.194 / 0.302 / 0.395 /
0.502R), so width is not purely an era effect; it is substantially a spot-volatility effect,
which spot ATR% itself doses at 0.728R top quintile. Round 3 reached the same verdict from the
other side (width/ATR flat, mid-ATR buckets still climb, "partly costume, partly information"),
and round 4 mapped where width is information (early leaders, mid-trade winners) versus leverage
in a costume (breakouts). The honest round-2 statement: at leader-break entries, fan width is a
strong pooled sorting dial whose information content beyond spot volatility is unproven in this
round; read it inside ATR context, never as proven-good-in-general — which is the owner's
correction, now with numbers attached. Names in the wide quintile's tail overlap Finding 1's
(RIOT width 0.484, AXTI 0.833, DDD 0.510, BE 0.469, TWST 0.473, TSLA 2020-05-06 +48.9R width
0.540); top-10 concentration is 92.1% of the quintile's total R, the most concentrated slice in
the round. Capture as it stood: width as a sizing dial inside volatility context — widest-fan
entries at full risk tier, narrow-fan at the small tier — with the separation test above attached
to any live use. Weak spot: 3 of 8 years wrong-signed (2022 −0.120, 2023 −0.483, 2024 −0.178
spreads), and the costume question. Next variations: width × greens, width on other setups,
width residualised on ATR%/beta — all run in rounds 3–4.

## Finding 3 — Volatility ignition: forecast the ATR% series, catch range expanding

### The plain-English version

Round 1's category error, corrected: ATR is literally average true range, so instead of asking
the model to beat ATR at being ATR, round 2 fed it the log ATR% series itself (128 sessions of
context) and asked "is range about to expand?" At leader entries, the top forecast-expansion
quintile made **+0.691R** against the +0.284R forecast-subset plain; the full dose is −0.033 /
0.357 / 0.079 / 0.325 / 0.691R — not monotonic (the middle dips), shuffle share 0.0% on the
Q5−Q1 spread, same sign 5 of 8 years. Monthly across the top-200, the same read against realised
ATR is the cleanest series-forecast result in the round: dose versus the realised 20-day ATR ratio
perfectly monotonic **0.988 / 1.074 / 1.126 / 1.177 / 1.231**, Spearman correlation +0.303 with
log realised ATR ratio, shuffle 0.0%, **7 of 7 years** same sign (year spreads 0.062 to 0.411,
all positive). The model genuinely sees range-expansion coming in the ATR% series — compression
patterns that historically precede expansion. Example: a leader reclaims quietly, ranges still
compressed, but the model reads the compression shape that precedes ignition — the coil before
the move, and range expansion out of a reclaim is where your 5R+ tails live. Capture: ATR still
sets share count (it always should); forecast expansion sets how much R to risk and which
entries to prioritise. That division of labour — ATR for sizing shares, forecast for sizing risk
— is the owner's ATR point honoured, not argued with.

### Beyond R

| ATR-expansion quintile | mean R | median | win | 5R+ | 10R+ | avg win | days | MFE20 (ATR) | spot ATR% |
|---|---|---|---|---|---|---|---|---|---|
| Q1 contraction forecast | −0.033 | −0.517 | 32.9% | 1.6% | 0.8% | +1.59R | 4.4 | +1.91 | 6.7% |
| Q2 | +0.357 | −0.504 | 36.3% | 2.7% | 1.5% | +2.50R | 5.7 | +2.46 | 5.8% |
| Q3 | +0.079 | −0.643 | 33.1% | 3.5% | 1.6% | +2.01R | 6.3 | +2.62 | 5.5% |
| Q4 | +0.325 | −0.769 | 32.3% | 3.7% | 2.0% | +2.85R | 6.5 | +2.83 | 5.0% |
| Q5 expansion forecast | +0.691 | −1.026 | 31.9% | 5.6% | 3.4% | +4.12R | 8.1 | +3.01 | 4.7% |

Note the spot ATR% column falls across quintiles (6.7% → 4.7%): the expansion forecast is not
"already volatile" — it picks currently-quieter names whose range is about to wake up, the
opposite costume from fan width. MFE climbs step by step (+1.91 to +3.01 ATR), tail rates climb,
holds lengthen, and under every exit the top quintile leads (50SMA +0.691R, 21EMA +0.361R,
20-day +0.426R, 60-day +0.728R; forward excess60 +0.4% versus −2.0% in Q1 — the one event read
whose percent-excess also doses). Capped at 20R the top quintile still leads at 0.349R and is
the strongest capped read in the round; within-month re-ranking gives 0.160 / 0.328 / 0.240 /
0.148 / 0.543R. Tail names: AXTI 2025-12-01 (+155.6R), LITE 2025-06-23 (+97.0R), RKLB
2024-09-19 (+89.3R), CROX 2020-08-04 (+52.3R), TSLA 2020-05-06 (+48.9R), CHPT 2020-10-30
(+46.4R, expansion forecast +0.626 log points, the extreme read), VISN 2025-06-17 (+40.2R);
top-10 concentration 67.0% of quintile R, the least concentrated headline slice. Weak spots:
the event dose is not monotonic (Q3 dip), year spreads wrong-signed in 2022, 2023 and 2026, and
expansion cuts both ways without the tight stop — which you have. Mechanism hypothesis: winners
expand range out of a reclaim; a model that reads compression-then-expansion shape in the ATR%
series is timing the ignition your stop geometry monetises. Next variations as they stood:
ATR-expansion × entry type, coil/compression series, stop-width-aware sizing. Round 3's
ATR-fan width read (top quintile 1.72R on early leaders) grew directly out of this finding.

## Finding 4 — Volume awakening versus quiet base: same series, opposite reads, origin is everything

### The plain-English version

Forecast the log relative-volume series (volume versus its 50-day average, 128 sessions of
context). At U&R entries the dose climbs to **+0.553R** in the top quintile (0.179 / 0.217 /
0.146 / 0.325 / 0.553R), shuffle share 5.5%, same sign in **7 of 8 years** — the most
year-consistent event read after fc20. On calendar-monthly top-200 scans the same read inverts
against forward excess: +0.30 / −0.21 / −0.55 / −0.37 / −0.64% across quintiles, shuffle 1.0%,
6 of 7 years — dry-up names do better forward on a scan. And as a series forecast it is frankly
anti-predictive monthly: correlation with realised forward relative volume is −0.302, dose versus
realised relvol falling step by step. Example: volume awakening at a trigger means institutions
stepping back in as the reclaim prints; volume rising on a random scan date means churn, while
quiet bases tighten. This is a beautiful finding because it validates the event-based process:
the signal exists at the moment you would actually trade, and the calendar version is a different
animal with the opposite sign. Capture: relative-volume forecast as an entry-day confirmation
dial, never as a standalone scan. Weak spot: sign flips by origin, so it must travel with its
setup — a rule rounds 3–4 confirmed setup by setup.

### Beyond R

Event quintiles: win rate falls 36.4% → 30.6% while 5R+ climbs 2.2% → 5.1%, 10R+ 0.9% → 2.9%,
average win +1.84R → +3.94R, median worsens (−0.330R → −1.044R), holds lengthen 4.8 → 8.0 days,
MFE20 rises +2.37 → +2.62 ATR with a Q4 peak of +2.77. Risk width falls across quintiles (0.916
→ 0.569 ATR): awakening-volume entries reclaim with tighter entry-day ranges, so the same percent
move is more R — part of the read is geometry, stated openly. Capped at 20R the dose is 0.009 /
0.117 / 0.071 / 0.092 / 0.263R, top quintile still clearly ahead. Monthly, the inversion is
small in percent terms (spread −0.94pp over 20 days) but consistent; the honest read is that
monthly relvol is a weak dry-up tilt, while event relvol is a tail-sorting confirmation. Next
variations as they stood: relvol × green flag G3 (the volume-ratio flag), dry-up-then-surge path
shapes, relvol reads on other entries.

## Finding 5 — Spring-loaded pullback: extension still compressed is the launchpad

### The plain-English version

Forecast extension versus the 50SMA, in ATRs, as its own series (128 sessions, clipped at ±10
ATR and scaled by 1/5 in the input — the forecast is in those scaled units). At events the dose
is perfectly monotonic inverted: **0.637 / 0.542 / 0.152 / 0.087 / 0.002R** from lowest forecast
extension to highest. Example: two reclaims, one already stretched away from its 50-day, one
still coiled near it with the model projecting it stays compressed a while longer — the coiled
one has room to run before it is stretched; the stretched one has already spent its move.
Capture: prefer entries where forecast extension is low; it is a "how much room is left" gauge in
your native ATR units. The 10-day extension forecast doses the same way (0.578 / 0.470 / 0.292 /
0.101 / −0.022R), so it is not a horizon fluke. Monthly, extension forecast is flat against
forward excess (−0.41 / −0.59 / +0.02 / −0.52 / +0.03%, IC +0.010) — again, origin is part of
the signal; this is an entry-conditional read.

### Beyond R, and the separation that could not be run

| extension-forecast quintile (compressed → stretched) | mean R | median | win | 5R+ | 10R+ | avg win | days | MFE20 (ATR) |
|---|---|---|---|---|---|---|---|---|
| Q1 most compressed | +0.637 | −1.048 | 22.9% | 6.3% | 3.6% | +6.11R | 10.7 | +2.82 |
| Q2 | +0.542 | −1.028 | 30.3% | 5.3% | 2.5% | +3.87R | 8.1 | +2.72 |
| Q3 | +0.152 | −0.410 | 37.1% | 3.0% | 1.6% | +1.84R | 5.9 | +2.66 |
| Q4 | +0.087 | −0.380 | 37.9% | 1.4% | 0.9% | +1.57R | 3.7 | +2.39 |
| Q5 most stretched | +0.002 | −0.315 | 38.3% | 1.2% | 0.7% | +1.26R | 2.6 | +2.24 |

The tail signature again, the cleanest in the round after q10: 5R+ rate quintuples toward the
compressed end, holds quadruple. Within-month re-ranking: 0.619 / 0.267 / 0.229 / 0.195 / 0.086R
— shape survives cross-sectional ranking. Capped at 20R: 0.225 / 0.239 / 0.098 / 0.007 / −0.016R.
The named weak spot from the original pitch stands and is now precise: **spot extension at entry
was not saved in the frozen tables**, so this audit cannot separate "forecast extension" from
"extension already on your chart" — the forecast may substantially be spot extension read back.
That separation needs the input series regenerated (the script is frozen; the bars are frozen;
it is a rerun, not a mystery), and it is on the menu. Extension-fan width, for completeness,
doses inverted too (0.619 / 0.278 / 0.260 / 0.131 / 0.131R) — narrow extension fan, compressed
launchpad, same story from the quantile side. Mechanism hypothesis: buying while extension is
still compressed means the reclaim has not yet travelled; the move that pays 5R+ is still ahead
of the entry rather than behind it. Next variations: forecast-minus-spot extension, extension
versus 21EMA/200SMA rows, extension × greens.

## Finding 6 — Two modes of reclaim: greens × forecast, and your feature library as the prompt

### The plain-English version

Stack the entry forecast with your green flags and two distinct animals appear. **4 greens plus
model agrees (top fc20 quintile): +1.224R, n=220** — the fully healthy leader continuing.
**3 greens plus model disagrees (bottom fc20 quintile): +0.828R, n=491** — the slightly bruised
leader snapping back. Example: your checklist already finds the leaders; the forecast tells you
which kind of trade it is — continuation versus snapback — and both pay, differently. Capture:
tonight's list sorted into continuation mode and snapback mode, sized and managed accordingly,
instead of one undifferentiated pile. This is also the finding that killed the retracted
"skip profile": model-loved is the worst pooled quintile (−0.031R on q10) and simultaneously
half of the best slice in the round when 4 greens stand behind it. Combinations flip sign; every
combination is a hypothesis to test, none is a profile to assert.

The full greens × fc20-quintile table (mean R; n in the appendix), recomputed from raw:

| greens | Q1 model hates | Q2 | Q3 | Q4 | Q5 model loves |
|---|---|---|---|---|---|
| 0 | +0.277 | +0.102 | +0.079 | −0.126 | −0.062 |
| 1 | +0.256 | +0.164 | +0.256 | −0.012 | −0.129 |
| 2 | +0.625 | +0.423 | +0.257 | +0.391 | −0.035 |
| 3 | **+0.828** | +0.585 | +0.110 | +0.262 | −0.034 |
| 4 | −0.043 | +0.152 | +0.985 | +0.313 | **+1.224** |

Read it as a sign-flip surface. At 0–3 greens the dose falls toward the loved end — pessimism
pays, agreement is spent. At 4 greens it inverts — agreement pays, pessimism is a warning
(−0.043R, n=127). The 4-green row is noisy in the middle (+0.985R at Q3, n=81) and its cells
are small (68–220), so the exact levels are tail-sensitive; the sign pattern is what rounds 3–4
confirmed with repo-exact definitions (round 4: 3 greens fc dose 1.03 → 0.24R, 4 greens
−0.29 → +0.60R). Beyond R: 5R+ rates in the two headline cells are 4.5% (4g+loved, win 36.8%)
and 6.3% (3g+hated, win 25.7%) — continuation mode wins more often, snapback mode tails harder,
exactly as the story says. The q10 version of the stack is instructive too: 3 greens plus most
pessimistic q10 is +0.670R (n=695), 4 greens plus most pessimistic q10 is +0.782R (n=210) —
downside-depth pessimism pays even at 4 greens, while median-forecast agreement is what flips.
Which read you stack matters; that is a variation axis, not a contradiction.

### The correction inside this finding

The original pitch, README, AGY pitch prompt, findings-index and setup-ledger all carried
"3 greens + bottom TF quintile: **+0.94R** (n=491)". That number is wrong for that slice: the
raw table gives **+0.828R, n=491**. The +0.94R belongs to a different, real slice — 3 greens
plus bottom quintile of the **feature-stack** forecast, +0.936R, n=377 — and the two were
conflated somewhere between the features analysis and the pitch, then propagated into the AGY
prompt (so AGY pitched the wrong number back), the README, and the registers. This audit
corrects it everywhere it can reach: this document, the findings-index row and setup-ledger
row 290 in PR #738. The finding itself survives the correction comfortably — +0.83R snapback
mode is still the second-best greens cell — but the record now says what the data says. It is
also a clean example of why raw tables get frozen: without `events.csv.gz` and
`features_ev.csv.gz` side by side, this conflation would have been undetectable forever.

### Feature rows: your library becomes the prompt

Round 2 fed repo features in as multivariate past-only rows — channels known only up to the
origin, so past-only covariates; only calendar/scheduled things would ever be past-future. Two
stacks ran. The 4-channel chart stack (logRS, industry-median logRS, relative volume,
close-in-range; 128 context) at entries: fc20 dose 0.450 / 0.265 / 0.113 / 0.104 / 0.385R —
inverted shape kept, loved end recovering, plain on its subset +0.264R. The 8-channel repo
feature stack (logRS, RS rating/100, corr60, extension, relative volume, breadth200, peer median
RS rating/100, VARS-style ATR-move win fraction): fc20 dose 0.472 / 0.208 / 0.194 / 0.112 /
0.322R on n=6,051, width top quintile +0.535R, greens × stack giving the +0.936R cell above and
4 greens plus stack-loved +1.047R (n=270). Single-feature series forecasts beside the stacks:
RS-rating series at events doses 0.212 / 0.528 / 0.362 / 0.148 / 0.169R (humped, not clean),
monthly rating dose climbs −0.48 / −0.42 / −0.24 / −0.25 / −0.07% with IC +0.015. Honest read,
as originally pitched: the stacks kept the shape and did not obviously beat univariate logRS;
channel selection was unexplored in round 2. Round 3's leave-one-channel-out answered it — the
logRS row is load-bearing, dropping it destroys the shape, other rows are seasoning — and round 4
found stacks add width, not level. Weak spot: multivariate subsets are smaller (industry series
and finite-channel requirements drop events), so stack doses are not on identical samples.
Next variations as they stood: leave-one-channel-out, ind_first/leader-health rows, green-flag
component series as rows.

## Finding 7 — Smooth series, long horizon, groups: the rotation read

### The plain-English version

Give the model context and horizon and it gets better — the opposite of round 1's single
setting. Monthly top-200 (41 origins every ~42 sessions, 2020-01-02 to 2026-09-10, 200 names
each by dollar volume): the 60-day horizon forecast doses **−3.31 / −1.77 / −1.80 / −1.07 /
−0.35%** forward excess60 (IC +0.038, shuffle 0.0%, 5 of 7 years) — note the levels are all
negative because top-200 dollar-volume names lag SPY on average in this universe; the staircase
is the read, a 2.96pp spread from bottom to top quintile. Context: 512-day IC **+0.024** versus
64-day IC **−0.022** (41 origins each; positive-IC origin share 46% and 49% — the mean IC is
carried by magnitude, stated openly), multivariate-4 monthly IC −0.006. This model likes context
and horizon; short-context/short-horizon is not its home turf in our data. Industry groups
(136 industries, 81 origins every ~21 sessions, 11,016 rows): group RS forecast dose climbs
**−0.80 / −0.94 / −0.53 / −0.23 / +0.06%** forward RS20 (IC +0.039, shuffle 0.0%, 6 of 7 years)
while trailing 63-day group RS dose is perfectly inverted, +0.22 / −0.11 / −0.44 / −0.88 /
−1.28% (IC −0.059, 7 of 7 years) and trailing 126-day also inverted (IC −0.031). Example: groups
that have already run are the wrong buy; the forecast picks out groups whose RS trajectory is
turning up before trailing numbers show it. That is a forecaster earning its keep exactly where
momentum cannot — the forecast carries the opposite sign to trailing momentum, which is what a
rotation read should do. Capture: group forecast as a top-down filter — favour entries in groups
the model sees rotating up, deprioritise groups it sees rolling over. Weak spot, as pitched:
monthly/group reads are list-level, not yet through entries; the group-through-entries test was
menu item then, and round 4's group-width work is its descendant.

### Round-1 re-reads that belong to this finding

Re-reading round 1's frozen tables with round-2 eyes: downside q10 out-ranks the median
(IC +0.034 versus +0.026 at 20 days), skew is inverted (IC −0.022; RS-skew −0.025), path slope
IC +0.029, width IC −0.025 monthly (wide fan on a calendar scan is bad in percent terms — origin
again). The veto read: dropping the bottom forecast quintile lifts mean excess20 from −0.69% to
−0.52% broad and −0.36% to −0.22% inside leaders, both eras. The leader+corr60 slice top
quintile is +2.70%/20d with both eras positive (+2.4% / +2.9%) — with the audit caveat the
original pitch omitted: its IC of +0.192 is computed over only **3 origins** that clear the
minimum-names bar, so the pooled dose (n=1,364) is the evidence and the IC is decoration.
Breadth200 ahead of AR(1) is a round-1 aggregate result carried into round 2's usage patterns
(MAE 7.43 versus 7.78, coverage 80.7% — see the round-1 deep dive), and breadth200 then became a
channel in the feature stack and, in rounds 3–4, part of the market gate. Sizing-tier arithmetic
in the re-read (percent units): size-down-Q1 and 0.5/1/1.5 tiering both improve per-unit-risk
excess broad (−0.69% → −0.61% / −0.60%) and inside leaders (−0.36% → −0.30% / −0.17%) — the
directionally correct version of the sizing idea, unlike the event-side sizing run noted in
Corrections.

## How to think about this model — usage patterns round 2 surfaced

These six patterns were the round's general lessons, and rounds 3–4 kept confirming them.
**Feed it the series you actually trade on**, not raw price by default: log(stock/SPY), ATR%,
relative volume, extension in ATRs, RS rating, group RS, breadth — each is a different question,
several answered better than price did. **The fan is the feature:** width, q10, path shape and
skew carried reads the median hid; rank by several quantile reads and look at their dose shapes.
**Origin is part of the signal:** event-conditional forecasts (break/entry) behaved differently,
sometimes oppositely, from calendar-monthly ones — relative volume and extension both flip or
flatten by origin. **Longer context and horizon helped** (512d over 64d; 60d dose cleaner than
20d). **Smooth aggregates forecast cleanest** (groups, breadth, ATR%) — noise averages out;
single-name direction is the hardest ask, so ask it about shape instead. **Repo features belong
in as past-only rows** — cross-sectional context (peer RS, breadth, corr60) the model cannot see
from one price series, with the leakage rule stated once: known up to origin is past-only, only
truly known-future (calendar, scheduled events) is past-future. And the meta-pattern: **inversion
is information** — a forecast that reliably points the wrong way at a setup is a washout or
extension gauge; pitch it as what it measures.

## Daily-run practicality, as discussed then and as it stands now

The owner asked how this could ever run daily. The round-2 answer, preserved: nightly load is
tiny (candidates × ~6 series; the T4 did ~139 series/second), so the first test is CPU timing on
a standard GitHub Actions runner with cached weights — it may need no GPU at all. GitHub-hosted
GPU (T4) exists but only for Team/Enterprise orgs, not personal accounts. Cloudflare
cron/Workers cannot run this model (trigger only). Managed routes: BigQuery AI.FORECAST
(TimesFM 3.0, token pricing, commercial use permitted through Google Cloud) or a Vertex Model
Garden endpoint; serverless GPU (Modal/RunPod) per-second; Mac MLX backend locally; Colab CLI
from Muse works but is the fragile option for unattended daily runs. Licence footnote: TimesFM
3.0 weights are non-commercial/non-production for self-hosted use; a finding that earns a live
place would be distilled into native features or run under a licence check / Google Cloud route.
What happened next: round 4 measured CPU timing on the Colab VM — 275 series at context 256 in
44.26 seconds, extrapolating to roughly one to two minutes a night for a 300-name card — so the
GitHub Actions CPU route is plausible, labelled extrapolation, local CPU unmeasured. Nothing is
wired; the nightly compute path and licence route remain the owner's decisions (sprint
TIMESFM-DAILY-RUN).

## Corrections owned — what round 2 got wrong, in the open

1. **The +0.94R conflation.** "3 greens + bottom TF quintile +0.94R (n=491)" was wrong; the
   slice is +0.828R (n=491), and +0.936R (n=377) is 3 greens plus bottom feature-stack quintile.
   The error propagated from the pitch into the AGY pitch prompt, README, findings-index and
   setup-ledger row 290. Corrected in this document and in the registers in PR #738. The finding
   stands at +0.83R.
2. **The retracted skip profile.** "Model-loved + narrow fan + no ATR expansion + stretched
   extension is a skip profile — the anti-trade" stacked four separate dose-curve bad ends into
   an untested combination. Retracted at the owner's challenge, same night. Model-loved plus
   4 greens (+1.22R) is the standing counterexample. Each read and each combination is a
   hypothesis to test.
3. **Weak-tail removal as a limit.** Framing the follow-up programme around weak-tail removal
   alone narrowed exploration the owner never asked to narrow. Corrected: weak-tail is one lens
   among many, alongside big-tail capture and faster/better/more-confident decisions.
4. **Width assumed good.** The pitch's width enthusiasm ran ahead of the separation test. Width
   correlates +0.736 (Spearman) with spot ATR% at these entries, width/ATR% does not dose, and
   inside ATR% terciles the staircase mostly dissolves. "Keep the fan wide" is exploration
   breadth, not a volatility claim. Rounds 3–4 mapped the habitats; round 2's honest statement
   is in Finding 2.
5. **Sizing arithmetic run backwards.** The event-side sizing check in `analyze_round2.py`
   down-weighted the most pessimistic quintile and up-weighted the most loved — the opposite of
   what the inverted dose prescribes — and duly showed tiering hurting (flat 0.284R per unit
   risk, down-Q1 0.255, tiered 0.245). It was never pitched, correctly, but it also was never
   rerun in the right direction in round 2; the re-read's percent-unit tiering was directionally
   right, and rounds 3–4 did the account simulation properly.
6. **AGY model not logged.** Both AGY prompts and outputs are saved verbatim — brainstorm before
   GPU, pitch after, rules 16/17/19 and the no-cutoffs instruction inside them — but the model
   that ran is **not recorded** in the round-2 record, and quota before/after was not logged
   either. This document does not guess. From round 3 onward model and quota are logged
   explicitly (round 3: brainstorm `gemini-4-neon-xhigh`, pitch `gemini-4-neon-high`, weekly
   quota 99% → 96% remaining). The owner's Neon High/XHigh instruction dates from the night
   round 2 closed; round 2 itself predates the logging standard it helped create.
7. **Tables kept small, raw results left in a chat folder.** The original PR committed "small
   results only — no big caches; nothing added to research-data" on tidiness logic. The owner's
   correction stands: persistence wins over tidiness, there is no reason to keep tables small,
   and a study whose only raw copy lives in a chat folder is a study waiting to be lost. This
   audit froze all 27 round-2 files (13,523,645 bytes) plus this deep dive to `research-data`
   under `timesfm/round2/` with sha256 hashes. Largest file 4,169,272 bytes; nothing needed
   splitting, nothing was omitted except regenerable bytecode, named above.

## Numbers audit — every headline re-verified, imprecisions listed

Every README/pitch headline was checked against `summary2.json` (salvaged portion),
`consistency.json`, `reread.json`, the analysis outputs, and recomputation from the raw tables.
Verified exact: plain +0.275R / win 33.7% / 5R+ 3.3%; greens dose 0.010/0.148/0.326/0.357/
0.642R; q10 dose 0.706/0.359/0.278/0.108/−0.031R, shuffle 0.005, 6/8 years; fc20 dose
0.544/0.317/0.253/0.151/0.154R, shuffle 0.05, 7/8; width 0.077/0.103/0.212/0.387/0.640R,
shuffle 0.0, 5/8; ATR top quintile 0.691R, monthly ATR dose 0.988–1.231, corr +0.303, 7/7;
relvol event top 0.553R, 7/8, monthly inversion; extension 0.637/0.542/0.152/0.087/0.002R;
4 greens + loved 1.224R n=220; mvfeat width top 0.535R; h60 dose and IC +0.038; 512d IC +0.024
versus 64d −0.022; group dose and IC +0.039 (recomputed +0.0385), trailing inverted; downside
IC +0.034 versus median +0.026; 99,907 + 44,002 = 143,909 series; CU 599.80 → 599.28.

Imprecisions found, beyond the corrections above. **Forecast n:** doses are n=6,730 events
(1,346/quintile), plain subset +0.284R; pitch language implied 7,224 throughout, and
setup-ledger rows said "~1,445" per quintile. **Era label:** "2020-22" includes 2019 forecast
events (code `year <= 2022`); correct era plains are 2018–19 +0.271R, 2020–22 +0.300R,
2023–26 +0.257R. **Monthly cadence:** origins are every ~42 sessions (41 origins), not calendar
monthly; groups every ~21 sessions (81 origins). **Monthly selection:** top-200 by dollar volume
among names with full 512-session history **and** finite forward 60 sessions — a mild
future-availability filter in selection, stated here for replicators. **Greens timing:** green
flags and spot ATR% are measured at the break, not the entry. **Pooled quintiles:** event doses
rank pooled across years; within-month re-ranking compresses but preserves shapes (Finding 1).
**Leader+corr60 IC:** +0.192 over 3 origins; pooled dose is the evidence. **Group dose rounding:**
README −0.80/−0.94/−0.53/−0.23/+0.06% versus recomputed −0.80/−0.94/−0.53/−0.23/+0.06% — exact;
consistency.json stores the rounded −0.008/−0.009/−0.005/−0.002/+0.001. **h60 top quintile:**
README −0.35% exact (−0.0035); consistency.json rounds to −0.003. **`summary2.json` truncated:**
the file ends mid-write inside `greens_x_tf` (19,324 bytes, invalid JSON as frozen); the PR copy
removes the incomplete tail and says so, this audit's Appendix A reproduces the 48 complete keys
and recomputes the tail from raw. The truncation itself is preserved byte-for-byte on
`research-data` — persistence includes the blemishes. **Relvol series forecast:** anti-predictive
monthly (corr −0.302 versus realised), which the pitch's "inverts" understated. **Win-rate
language:** pitch "win rate climbs the other way (26% → 35%)" is fc20 quintiles (26.0% → 35.1%);
q10 quintiles are 23.7% → 37.6%. Both true, different reads, now labelled.

## Coverage check — every idea on the table in round 2, where it landed

Tried in round 2: event origins (break + entry), managed R through entries under four exits,
green-flag stacking, quantile shape/width/skew/path reads, ATR%/relative-volume/extension/
RS-rating series forecasts, 4-channel chart stack, 8-channel repo-feature stack, contexts
64/128/256/512, horizons 5/10/20/60, industry-group RS, monthly top-200, round-1 re-reads (veto,
sizing tiers, tail/path, eras/years), monotonicity + shuffle/slice consistency, AGY brainstorm
before GPU and pitch after. AGY's creative output this round was strong — event triage, quantile
skew, early path, industry multivariate, counterfactual SPY — and the first four shaped the run.
Not yet in round 2, and where each landed: counterfactual SPY covariates (round 3 elasticity
+1.10R, round 4 chop-drift); forecast-surprise scanner (round 4, flat, reported); mid-trade
winner management (round 3 +2R/+5R width, round 4 exact remaining R); embeddings (round 4 twins
spread 0.65R); LoRA fine-tune (still menu, after input design); hourly bars (round 4 smoke test);
early-leader basket through entries (rounds 3–4, width doublers); washout/breadth multivariate
panel (rounds 3–4 market gate, 291 then 322 features); leave-one-channel-out (round 3, logRS
load-bearing); market bottom/top indicators with 100+ features (rounds 3–4); loser anatomy and
early-path separation (round 3: green day+1 88% versus 29%, squat-3d 8% versus 83%); other
setups ported (round 3 sign flips by setup, round 4 repo-exact); sizing-tier account simulation
(round 3 MAR 0.96 → 1.26–1.36, round 4 1.05 → 1.31); group forecast as entry filter (round 4
group width); daily-run CPU timing (round 4, ~1–2 min/night extrapolated). The owner's liked
list from 2026-12-27 03:07 HKT was, item for item, the rounds 3–4 programme.

## Methodology — cold replication

**Data.** `research-data` branch, `bars10y/`: 10-year Yahoo daily chart cache, 2,308 symbols,
split tarball parts, joined sha256
`ec1899815b86f5d5cc82d15ee8c449d50d30692cbdc25cd5e3c851319ff684e8`, fetched token-free **on the
Colab VM** from raw.githubusercontent.com (public repo), sha256 verified on-VM, untarred to
`/content/bars`. Industry membership from `data/themes/industry_members.json` on branch
`claude/elegant-babbage-hlxnfy` (144 industries, 2,084 mapped tickers; 136 industry series with
at least 3 members). Universe after loading: 2,192 tickers × 2,514 sessions, 2016-12-19 to
2026-12-18. Adjusted close where present, high/low scaled by adj/close ratio; dollar volume from
raw close × volume. Survivorship: today's names, stated once — levels flattered, doses are the
read. No credentials on the VM; small scripts up, small results down.

**Definitions.** RS rating: weighted log-momentum score (2×63d + 126d + 189d + 252d)/5,
percentile ×99 per day. Leader: rating ≥90 within prior 126 sessions. Break: first close ≤85% of
52-week high with 20-day dollar volume ≥$20M. Entry: first day within 40 sessions with low below
prior low and close above prior low, bought at close; events then skip 40 sessions. Stop entry
low −0.1 ATR(14); exits close below 50SMA / 21EMA (max 120d), fixed 20d/60d; stop checked before
MA exit on the same day; gap-through-stop fills at the stop price (optimistic, stated); slippage
0.04 ATR round trip inside R. Greens at break: close >1.10×200SMA; 126d log return ≥0.30;
break-day volume / 50-day volume <2; peer median RS rating ≥75. Series: logRS = log(close/SPY);
logatr = log(ATR14/close); relvol = log(volume/50-day volume); extension = clip((close−50SMA)/
ATR14, −10, 10)/5; close-in-range = (close−low)/(high−low); corr60 rolling 60-session return
correlation versus SPY; breadth200 = share of universe above 200SMA; VARS-style = 126-day share
of days stock ATR-move beat SPY ATR-move. Monthly origins every ≥42 sessions from 2020, top-200
dollar volume with full history and finite forward window; group origins every ≥21 sessions.

**Model and jobs.** Checkpoint `google/timesfm-3.0-pytorch`, `TimesFM3Evaluator`,
per-core batch 64, CUDA T4, `predict_batch(..., return_quantiles=True, make_positive=False)`;
quantile indices q10=0, median=4, q90=8; reads are forecast-minus-origin-value at sessions
5/10/20 (and 60 for the h60 job), q10/q90 at 20, early-min over first 5 median/q10 path points.
Main job 99,907 series (event 39,800; monthly to 88,891; groups to 99,907), elapsed 783.5s on
VM; features job 44,002 series, elapsed 521.6s; total 143,909 series. `timesfm[torch]` pip
installed on-VM unpinned; exact package versions were not recorded — stated explicitly, a
replication gap the frozen outputs close for analysis purposes. Analysis locally:
`reread_round1.py`, `analyze_round2.py`, `consistency.py` (shuffle seed `default_rng(7)`, 200
shuffles, feature permuted pooled for events and within origin for monthly/groups). Check
figures for a rerun: **7,224 events, plain r_50sma +0.275R, greens top 0.642R, q10 dose
0.706 → −0.031R, width 0.077 → 0.640R, 99,907 + 44,002 series, CU 599.80 → 599.28**. Rerun
block (from the original README, still accurate): `colab new --gpu T4 -s timesfm2`; upload and
exec `run_round2_vm.py` (shell-timeout-wrapped polls; data fetched on-VM), then
`run_features_vm.py`; download events/monthly2/groups/features_ev/features_mo/meta JSONs; stop
and verify zero assignments; run the three analysis scripts. Or skip the GPU entirely: the frozen
raw tables on `research-data` reproduce every analysis number in this document byte for byte —
this audit did exactly that.

**AGY / CU / session log.** One Colab T4 session `timesfm2`, balance 599.80 → 599.28 CU
(~0.52 CU), stopped, 0 assignments verified. The local exec wrapper was killed by a service
restart mid-run; the kernel kept going and results were recovered kernel-free via
`colab ls`/download — the poll discipline worked, and is recorded in `session-log.txt`. AGY: two
rounds, brainstorm before GPU (`agy-round1-brainstorm-prompt.txt` 2,695 bytes, output 23,751
bytes) and pitch after (`agy-round2-pitch-prompt.txt` 3,759 bytes, output 19,189 bytes), prompts
and outputs verbatim on `research-data` and in the PR. **Model not logged, quota not logged** —
disclosed, not guessed (Correction 6). Licence footnote: TimesFM 3.0 weights are
non-commercial/non-production for self-hosted use; commercial/production via Google Cloud
(BigQuery `AI.FORECAST`, Vertex Model Garden) or distillation into native features. Nothing
wired into app/scans/alerts.

## Where each finding goes

Nothing in round 2 was wired to a trading screen; each finding below was carried into rounds 3–4
or a sprint task so it is tracked, not buried.

| Finding | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Scared-model q10 (Finding 1) | Q1 +0.706R vs plain +0.284R subset, Q5 −0.031R | monotonic passed; shuffle 0.005; 6/8 years; within-month re-rank passed; era uneven, stated | sprint TIMESFM-CARD | 2026-12-27 pitch + deep dive |
| Fan width (Finding 2) | Q5 +0.640R vs Q1 +0.077R | monotonic passed; shuffle 0.0; 5/8 years; width/ATR separation failed as pure information, reported | sprint TIMESFM-CARD | 2026-12-27 pitch + deep dive |
| ATR% ignition (Finding 3) | event Q5 +0.691R; monthly ATR dose monotonic, corr +0.303 | 7/7 years monthly passed; event dose non-monotonic middle, stated | sprint TIMESFM-CARD | 2026-12-27 pitch + deep dive |
| Relvol awakening (Finding 4) | event Q5 +0.553R; monthly inverted | 7/8 years event passed; monthly series corr −0.302, reported | sprint TIMESFM-CARD | 2026-12-27 pitch + deep dive |
| Extension spring (Finding 5) | Q1 +0.637R → Q5 +0.002R monotonic | within-month passed; forecast-vs-spot separation not run (spot not saved) | sprint TIMESFM-CARD | 2026-12-27 pitch + deep dive |
| Greens × forecast modes (Finding 6) | 4g+loved +1.224R (220); 3g+hated +0.828R (491, corrected) | sign-flip surface passed; small cells tail-sensitive, stated | sprint TIMESFM-CARD | 2026-12-27 pitch + deep dive |
| Feature stacks (Finding 6) | mvfeat width Q5 +0.535R; shape kept | did not beat univariate, reported; LOCO not run in round 2 | doc only, rounds 3–4 | 2026-12-27 pitch + deep dive |
| Horizon/context/groups (Finding 7) | h60 IC +0.038; 512d +0.024 vs 64d −0.022; group IC +0.039 vs trailing −0.059 | shuffle 0.0 passed; list-level only, through-entries not run in round 2 | sprint TIMESFM-MARKET-GATE | 2026-12-27 pitch + deep dive |
| Daily-run practicality | ~139 series/s on T4; nightly load tiny | CPU timing not run in round 2 (round 4: ~1–2 min/night extrapolated) | sprint TIMESFM-DAILY-RUN | 2026-12-27 chat + deep dive |

## The menu as it stood, and what actually happened in rounds 3–4

Round 2 closed with a wide-fan menu, roughly in AGY's ranked order, plus the owner's liked list
the same night. What happened, item by item, so no alpha is hidden and no thread is lost:
**Market-conditions gate, 100+ features** — round 3 built a 291-feature panel (VIX/VIX3M/VIX9D/
VVIX/SKEW, Xd/Yd volume-ratio sweeps for SPY/QQQ/TQQQ/IWM, breadth family, McClellan, Stockbee
4% ratio, credit/rates ratios), bottom score dose versus forward SPY60 2.3 → 5.1% monotonic, top
score inverse 5.2 → 1.1%; round 4 widened to 322 features with a leader canary, bottom 2.4 →
4.9%, fear-at-entry sorting leader entries upward. **Market bottom/top indicators** — same
panels, composite doses above; TimesFM forecasting the market series themselves added breadth200
and canary-family reads in round 4. **Loser anatomy / early path** — round 3: 5R+ winners versus
−1R losers, green day+1 88% versus 29%, squat-3d 8% versus 83%, MAE first 5d −0.1R versus
−2.9R; "best trades work from the start" is literally in the data. **Mid-trade management** —
round 3 width at +2R/+5R sorting remaining R to +1.49R/+1.17R; round 4 exact remaining R at +5R
−3.76 → +0.22R monotonic. **Day-2/3 triage** — round 3 day-3 pessimism dose 0.86 → 0.12R,
sharper than entry day; round 4 inside price-progress buckets. **Other setups ported** — round 3
sign flips by setup depth (breakouts/rested legs pay pessimism, 21EMA U&R/MA-tag pay agreement);
round 4 repo-exact definitions, greens sign flip confirmed. **Counterfactual covariates** —
round 3 SPY-scenario elasticity dose to +1.10R; round 4 chop-drift −0.16 → +0.65R monotonic on
leaders. **Leave-one-channel-out** — round 3: logRS row load-bearing. **Group filter /
early-leader basket** — rounds 3–4 early leaders, width finding doublers before RS90
(11.9% → 27.4%), group width. **Sizing-tier account sim** — round 3 MAR 0.96 flat to 1.26–1.36
pessimism-tiered; round 4 leader width-tier MAR 1.31 versus flat 1.05. **Embeddings** — round 4
twins spread 0.65R. **Forecast-surprise scanner** — round 4, flat, reported. **Hourly/earnings**
— round 4 smoke tests, honestly labelled. **Daily run** — round 4 CPU timing, tonight cards at
275 then 300 names. **LoRA** — still menu, after input design is exhausted. Every one of those
threads is traceable to a round-2 shape measured in this document. Round 2 was not a lucky
exploration followed by confirmation rounds; it was the round that found the animal — washout,
dispersion and ignition reads at your entries — and rounds 3–4 mapped its habitats. The menu
going forward is the round-4 next-variations menu plus this document's two open separations
(extension forecast versus spot; width residualised on beta) — your call, as always, with
nothing wired until you say so.

## Glossary, plain English

- **R** — profit/loss in units of initial risk (entry close to stop at entry low −0.1 ATR).
  Plain list +0.275R; scared quintile +0.706R; the tail carries the mean.
- **Dose curve / quintile** — five equal buckets by a read, outcomes low to high. A lens for
  shape, never a cutoff. Event quintiles pooled across years unless stated; monthly/group within
  origin.
- **q10 / q90 / fan width** — the model's 10th/90th percentile forecast at 20 sessions; width is
  q90−q10. q10 depth sorts washout; width sorts dispersion (partly spot volatility — Finding 2).
- **Scared model** — low q10/fc20 forecast at entry; the bullish read at leader-break U&Rs.
- **Greens** — four leader-greens flags at the break (above 200SMA, 126d return, volume ratio,
  peer RS). 4 greens + agreement and 3 greens + disagreement are the two modes.
- **IC** — per-origin rank correlation between read and outcome, averaged. Group +0.039 and
  h60 +0.038 are this round's scale; trailing group momentum −0.059 is the foil.
- **Shuffle share** — fraction of 200 label reshuffles matching the observed quintile spread.
  One judge among many, never a gate.
- **MAE / MFE** — worst/best excursion in the first 20 sessions, in ATRs; what your stop and
  your patience actually feel.
- **Past-only rows** — multivariate channels known only up to the origin. Leakage rule: known up
  to origin is past-only; only truly known-future is past-future.
- **Cold replication** — a stranger reruns the round byte for byte from repo + document; frozen
  raw tables on `research-data` make the analysis half trivially replicable.
- **CU** — Colab compute units. Round 2: 599.80 → 599.28, ~0.52 CU, one T4 session, verified
  stopped.

## Appendix — full tables

Appendix table A reproduces every complete dose table in `summary2.json`; B is `consistency.json`
verbatim; C is `reread.json`; D is this audit's recomputed beyond-R headline doses from the raw
tables (the truncated tail of `summary2.json` — greens×TF, sizing, plain baselines, monthly/
group doses — recomputed); E is the raw-results manifest with sizes, sha256 hashes and locations.

### Appendix table D — audit-recomputed headline doses (beyond R, from frozen raw tables)

Event reads, r_50sma outcome, n=1,346 per quintile (mv4 n≈1,232, mvfeat n≈1,210):

| read | dose Q1→Q5 (mean R) | win Q1→Q5 | 5R+ Q1→Q5 | capped-20R dose |
|---|---|---|---|---|
| q10 pessimism | 0.706 / 0.359 / 0.278 / 0.108 / −0.031 | 23.7 / 32.4 / 36.2 / 36.6 / 37.6% | 6.0 / 4.1 / 3.4 / 2.3 / 1.3% | 0.235 / 0.171 / 0.139 / 0.055 / −0.048 |
| fc20 median | 0.544 / 0.317 / 0.253 / 0.151 / 0.154 | 26.0 / 33.8 / 35.1 / 36.5 / 35.1% | 5.8 / 4.1 / 3.6 / 1.9 / 1.8% | — |
| fan width | 0.077 / 0.103 / 0.212 / 0.387 / 0.640 | 36.7 / 38.0 / 34.8 / 32.2 / 24.8% | 2.7 / 2.5 / 2.9 / 3.6 / 5.4% | 0.041 / 0.061 / 0.110 / 0.163 / 0.177 |
| ATR expansion | −0.033 / 0.357 / 0.079 / 0.325 / 0.691 | 32.9 / 36.3 / 33.1 / 32.3 / 31.9% | 1.6 / 2.7 / 3.5 / 3.7 / 5.6% | −0.079 / 0.105 / 0.046 / 0.131 / 0.349 |
| relvol awakening | 0.179 / 0.217 / 0.146 / 0.325 / 0.553 | 36.4 / 34.9 / 31.4 / 33.1 / 30.6% | 2.2 / 3.1 / 3.2 / 3.6 / 5.1% | 0.009 / 0.117 / 0.071 / 0.092 / 0.263 |
| extension forecast | 0.637 / 0.542 / 0.152 / 0.087 / 0.002 | 22.9 / 30.3 / 37.1 / 37.9 / 38.3% | 6.3 / 5.3 / 3.0 / 1.4 / 1.2% | 0.225 / 0.239 / 0.098 / 0.007 / −0.016 |
| mv4 fc20 | 0.450 / 0.265 / 0.113 / 0.104 / 0.385 | 27.2 / 35.6 / 34.2 / 36.4 / 36.3% | 5.5 / 3.2 / 2.8 / 2.1 / 2.6% | — |
| mvfeat fc20 | 0.472 / 0.208 / 0.194 / 0.112 / 0.322 | 30.4 / 32.1 / 34.5 / 37.3 / 35.5% | 5.2 / 3.8 / 2.6 / 2.1 / 2.4% | — |
| plain rs21 (baseline) | 0.110 / 0.135 / 0.002 / 0.271 / 0.857 | 41.5 / 42.4 / 36.8 / 25.5 / 22.4% | 1.7 / 1.7 / 1.9 / 4.3 / 7.1% | — |
| plain spot ATR% (baseline) | 0.100 / 0.183 / 0.229 / 0.134 / 0.728 | 36.8 / 38.0 / 36.4 / 32.8 / 24.6% | 2.6 / 3.0 / 2.4 / 3.3 / 5.4% | — |

Greens × fc20 quintile counts (mean R in Finding 6): 0g 47/91/162/163/119; 1g 293/567/598/473/
211; 2g 388/302/268/297/301; 3g 491/318/237/303/495; 4g 127/68/81/110/220. Greens × mvfeat
headline cells: 3g Q1 +0.936R (n=377), 4g Q5 +1.047R (n=270), 4g Q3 +2.237R (n=43, tail noise).
Sizing as run (wrong direction, Correction 5): flat 0.284, down-Q1-half 0.255, tiered
0.5/1/1.5 0.245 R per unit risk. Monthly doses (within origin, percent): h60 fc60 → excess60
−3.31/−1.77/−1.80/−1.07/−0.35; logrs64 fc20 → excess20 −0.03/−0.49/−0.22/−0.85/+0.13;
logrs512 fc20 → −0.64/−0.35/−0.29/+0.04/−0.23; mv4 fc20 → +0.22/−0.55/−0.41/−0.44/−0.38;
rating fc20 → −0.48/−0.42/−0.24/−0.25/−0.07 (IC +0.015); ext fc20 → −0.41/−0.59/+0.02/−0.52/
+0.03 (IC +0.010); mvfeat fc20 → +0.47/−0.47/−0.51/−0.88/−0.16 (IC −0.014); ATR fc20 →
realised ATR ratio 0.988/1.074/1.126/1.177/1.231; relvol fc20 → excess20 +0.30/−0.21/−0.55/
−0.37/−0.64, → realised relvol −0.002/−0.036/−0.051/−0.085/−0.150 (log units). Group doses:
forecast −0.80/−0.94/−0.53/−0.23/+0.06% (IC +0.039); trailing rs63 +0.22/−0.11/−0.44/−0.88/
−1.28% (IC −0.059); trailing rs126 −0.10/−0.17/−0.61/−0.74/−0.86% (IC −0.031). Plain exits:
50SMA +0.275R, 21EMA +0.114R, 20d +0.285R, 60d +0.438R. Capped plain: 20R cap +0.106R, 10R cap
−0.005R, 5R cap −0.126R, ex-top-10 +0.137R.
### Appendix table A — every dose table in summary2.json (salvaged portion, 48 keys)

`summary2.json` as frozen is truncated mid-write inside `greens_x_tf` (see Corrections). The 48 complete keys before the truncation are reproduced here exactly as stored (means/medians in R for event tables, percent for monthly/group tables as the script scaled them). The truncated tail — greens×TF, sizing, plain baselines, monthly/group doses after `headline_fwd_excess60` — is recomputed from the frozen raw tables in the finding sections and Appendix table D, so nothing is lost.

- **plain_r_50sma**: `{"mean": 0.275, "win": 0.337, "share5r": 0.033, "era": {"2020-22": 0.292, "2023-26": 0.257}, "year": {"2018": 0.164, "2019": 0.377, "2020": 0.947, "2021": 0.124, "2022": -0.224, "2023": 0.304, "2024": 0.189, "2025": 0.488, "2026": -0.004}}`
- **plain_r_21ema**: `{"mean": 0.114, "win": 0.369, "share5r": 0.025, "era": {"2020-22": 0.08, "2023-26": 0.149}, "year": {"2018": -0.008, "2019": 0.304, "2020": 0.153, "2021": 0.215, "2022": -0.191, "2023": 0.216, "2024": 0.188, "2025": 0.226, "2026": -0.051}}`
- **plain_r_60d**: `{"mean": 0.438, "win": 0.144, "share5r": 0.086, "era": {"2020-22": 0.302, "2023-26": 0.579}, "year": {"2018": -0.16, "2019": 0.547, "2020": 1.012, "2021": 0.172, "2022": -0.22, "2023": 0.701, "2024": 0.69, "2025": 0.666, "2026": 0.243}}`
- **plain_r_20d**: `{"mean": 0.285, "win": 0.223, "share5r": 0.073, "era": {"2020-22": 0.202, "2023-26": 0.371}, "year": {"2018": -0.163, "2019": 0.543, "2020": 0.36, "2021": 0.214, "2022": 0.034, "2023": 0.509, "2024": 0.534, "2025": 0.244, "2026": 0.225}}`
- **greens_dose**: `{"0": 0.01, "1": 0.148, "2": 0.326, "3": 0.357, "4": 0.642}`
**event_ev_logrs256_break_fc5**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4589 | -1.0439 | 1344 | 0.2582 |
| 1 | 0.347 | -0.744 | 1344 | 0.3274 |
| 2 | 0.3282 | -0.6267 | 1343 | 0.3313 |
| 3 | 0.189 | -0.3834 | 1344 | 0.3884 |
| 4 | 0.024 | -0.3974 | 1343 | 0.3574 |

**event_ev_logrs256_break_fc10**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4269 | -1.0455 | 1344 | 0.2537 |
| 1 | 0.3852 | -0.6442 | 1344 | 0.34 |
| 2 | 0.4215 | -0.588 | 1343 | 0.3403 |
| 3 | 0.0787 | -0.4627 | 1344 | 0.3683 |
| 4 | 0.0349 | -0.378 | 1343 | 0.3604 |

**event_ev_logrs256_break_fc20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4935 | -1.0456 | 1344 | 0.2545 |
| 1 | 0.3854 | -0.6268 | 1344 | 0.3363 |
| 2 | 0.3674 | -0.6096 | 1343 | 0.3388 |
| 3 | 0.0741 | -0.4362 | 1344 | 0.3757 |
| 4 | 0.0269 | -0.4047 | 1343 | 0.3574 |

**event_ev_logrs256_break_q10_20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.635 | -1.0472 | 1344 | 0.2493 |
| 1 | 0.5173 | -0.7013 | 1344 | 0.3281 |
| 2 | 0.1459 | -0.4816 | 1343 | 0.3567 |
| 3 | 0.0475 | -0.4914 | 1344 | 0.349 |
| 4 | 0.0013 | -0.3649 | 1343 | 0.3797 |

**event_ev_logrs256_break_early_min_q50**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4288 | -1.0427 | 1344 | 0.2604 |
| 1 | 0.3298 | -0.715 | 1344 | 0.3333 |
| 2 | 0.3173 | -0.4353 | 1343 | 0.3544 |
| 3 | 0.1883 | -0.4813 | 1344 | 0.3713 |
| 4 | 0.083 | -0.456 | 1343 | 0.3433 |

**event_ev_logrs256_entry_fc5**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4793 | -1.0441 | 1346 | 0.2526 |
| 1 | 0.2454 | -0.783 | 1346 | 0.3306 |
| 2 | 0.4174 | -0.6146 | 1346 | 0.347 |
| 3 | 0.1266 | -0.4183 | 1346 | 0.3722 |
| 4 | 0.1501 | -0.3529 | 1346 | 0.3618 |

**event_ev_logrs256_entry_fc10**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.5298 | -1.0462 | 1346 | 0.2511 |
| 1 | 0.2835 | -0.6062 | 1346 | 0.347 |
| 2 | 0.3632 | -0.5982 | 1346 | 0.3507 |
| 3 | 0.0947 | -0.4546 | 1346 | 0.3588 |
| 4 | 0.1475 | -0.3931 | 1346 | 0.3566 |

**event_ev_logrs256_entry_fc20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.5435 | -1.0446 | 1346 | 0.26 |
| 1 | 0.317 | -0.6715 | 1346 | 0.338 |
| 2 | 0.253 | -0.5772 | 1346 | 0.3507 |
| 3 | 0.1513 | -0.4309 | 1346 | 0.3648 |
| 4 | 0.1541 | -0.4181 | 1346 | 0.3507 |

**event_ev_logrs256_entry_q10_20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.7056 | -1.0508 | 1346 | 0.237 |
| 1 | 0.3586 | -0.7663 | 1346 | 0.3239 |
| 2 | 0.2778 | -0.4547 | 1346 | 0.3618 |
| 3 | 0.1081 | -0.4065 | 1346 | 0.3655 |
| 4 | -0.0312 | -0.3433 | 1346 | 0.3759 |

**event_ev_logrs256_entry_early_min_q50**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.3232 | -1.0455 | 1346 | 0.2504 |
| 1 | 0.3707 | -0.7658 | 1346 | 0.3262 |
| 2 | 0.3533 | -0.6397 | 1346 | 0.3536 |
| 3 | 0.2595 | -0.3649 | 1346 | 0.3782 |
| 4 | 0.1122 | -0.3702 | 1346 | 0.3559 |

**event_ev_logrs64_entry_fc5**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.5508 | -1.042 | 1346 | 0.2511 |
| 1 | 0.2481 | -0.6982 | 1346 | 0.3418 |
| 2 | 0.3465 | -0.4165 | 1346 | 0.3782 |
| 3 | 0.0168 | -0.3485 | 1346 | 0.3841 |
| 4 | 0.2566 | -0.6508 | 1346 | 0.3091 |

**event_ev_logrs64_entry_fc10**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.473 | -1.0438 | 1346 | 0.2474 |
| 1 | 0.3401 | -0.6508 | 1346 | 0.344 |
| 2 | 0.3393 | -0.3957 | 1346 | 0.3856 |
| 3 | -0.013 | -0.3286 | 1346 | 0.3834 |
| 4 | 0.2794 | -0.722 | 1346 | 0.3039 |

**event_ev_logrs64_entry_fc20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.6828 | -1.0447 | 1346 | 0.2608 |
| 1 | 0.4484 | -0.7409 | 1346 | 0.321 |
| 2 | 0.0111 | -0.3643 | 1346 | 0.3908 |
| 3 | -0.0715 | -0.3142 | 1346 | 0.3886 |
| 4 | 0.3481 | -0.8746 | 1346 | 0.3031 |

**event_ev_logrs64_entry_q10_20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.6701 | -1.04 | 1346 | 0.2853 |
| 1 | 0.1965 | -0.6255 | 1346 | 0.3351 |
| 2 | 0.1995 | -0.4652 | 1346 | 0.3536 |
| 3 | 0.0214 | -0.3953 | 1346 | 0.3767 |
| 4 | 0.3314 | -0.8648 | 1346 | 0.3135 |

**event_ev_logrs64_entry_early_min_q50**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.6298 | -1.0426 | 1346 | 0.2429 |
| 1 | 0.3992 | -0.6902 | 1346 | 0.344 |
| 2 | 0.1377 | -0.4376 | 1346 | 0.3848 |
| 3 | 0.0011 | -0.4266 | 1346 | 0.3603 |
| 4 | 0.251 | -0.5427 | 1346 | 0.3321 |

**event_ev_logatr128_entry_fc5**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.1918 | -0.7566 | 1346 | 0.3284 |
| 1 | 0.4451 | -0.5836 | 1346 | 0.3462 |
| 2 | 0.115 | -0.7119 | 1346 | 0.3158 |
| 3 | 0.435 | -0.6284 | 1346 | 0.3351 |
| 4 | 0.2318 | -0.5929 | 1346 | 0.3388 |

**event_ev_logatr128_entry_fc10**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.0433 | -0.6376 | 1346 | 0.3321 |
| 1 | 0.2448 | -0.5549 | 1346 | 0.347 |
| 2 | 0.4069 | -0.6078 | 1346 | 0.3418 |
| 3 | 0.2802 | -0.6329 | 1346 | 0.3314 |
| 4 | 0.4436 | -0.8619 | 1346 | 0.312 |

**event_ev_logatr128_entry_fc20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | -0.0331 | -0.5168 | 1346 | 0.3291 |
| 1 | 0.3572 | -0.504 | 1346 | 0.3626 |
| 2 | 0.0786 | -0.6433 | 1346 | 0.3306 |
| 3 | 0.3251 | -0.7692 | 1346 | 0.3232 |
| 4 | 0.691 | -1.0264 | 1346 | 0.3187 |

**event_ev_logatr128_entry_q10_20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.0208 | -0.5807 | 1346 | 0.3187 |
| 1 | 0.2591 | -0.4272 | 1346 | 0.3759 |
| 2 | 0.2754 | -0.644 | 1346 | 0.3306 |
| 3 | 0.3927 | -0.668 | 1346 | 0.3366 |
| 4 | 0.4708 | -1.0286 | 1346 | 0.3024 |

**event_ev_logatr128_entry_early_min_q50**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.2322 | -0.7188 | 1346 | 0.3306 |
| 1 | 0.5366 | -0.5871 | 1346 | 0.344 |
| 2 | 0.1248 | -0.6555 | 1346 | 0.3262 |
| 3 | 0.258 | -0.7247 | 1346 | 0.318 |
| 4 | 0.2672 | -0.5586 | 1346 | 0.3455 |

**event_ev_relvol128_entry_fc5**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.0287 | -0.3206 | 1346 | 0.3722 |
| 1 | 0.1562 | -0.5214 | 1346 | 0.3432 |
| 2 | 0.4545 | -0.8655 | 1346 | 0.3105 |
| 3 | 0.3099 | -1.0333 | 1346 | 0.3284 |
| 4 | 0.4696 | -1.0433 | 1346 | 0.3098 |

**event_ev_relvol128_entry_fc10**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | -0.0438 | -0.3383 | 1346 | 0.3648 |
| 1 | 0.314 | -0.4984 | 1346 | 0.3574 |
| 2 | 0.2871 | -0.8085 | 1346 | 0.3083 |
| 3 | 0.3407 | -1.0344 | 1346 | 0.321 |
| 4 | 0.5209 | -1.0432 | 1346 | 0.3128 |

**event_ev_relvol128_entry_fc20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.1791 | -0.3301 | 1346 | 0.364 |
| 1 | 0.2167 | -0.5114 | 1346 | 0.3492 |
| 2 | 0.1455 | -0.7528 | 1346 | 0.3135 |
| 3 | 0.3246 | -1.0254 | 1346 | 0.3314 |
| 4 | 0.5529 | -1.0439 | 1346 | 0.3061 |

**event_ev_relvol128_entry_q10_20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.2053 | -0.4072 | 1346 | 0.3492 |
| 1 | 0.2487 | -0.5607 | 1346 | 0.3499 |
| 2 | 0.2781 | -0.6675 | 1346 | 0.3232 |
| 3 | 0.3839 | -1.0326 | 1346 | 0.3091 |
| 4 | 0.3028 | -1.0328 | 1346 | 0.3328 |

**event_ev_relvol128_entry_early_min_q50**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.024 | -0.3206 | 1346 | 0.373 |
| 1 | 0.1584 | -0.5171 | 1346 | 0.3418 |
| 2 | 0.4251 | -0.8583 | 1346 | 0.3128 |
| 3 | 0.3161 | -1.0361 | 1346 | 0.3098 |
| 4 | 0.4952 | -1.0396 | 1346 | 0.3269 |

**event_ev_mv4_128_entry_fc5**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4281 | -1.0356 | 1233 | 0.279 |
| 1 | 0.3294 | -0.5442 | 1232 | 0.3636 |
| 2 | 0.1146 | -0.6617 | 1233 | 0.3341 |
| 3 | 0.1098 | -0.4459 | 1232 | 0.358 |
| 4 | 0.3365 | -0.4035 | 1232 | 0.362 |

**event_ev_mv4_128_entry_fc10**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4048 | -1.0363 | 1233 | 0.2725 |
| 1 | 0.3914 | -0.5423 | 1232 | 0.3628 |
| 2 | 0.1017 | -0.6622 | 1233 | 0.3317 |
| 3 | 0.0593 | -0.4119 | 1232 | 0.3653 |
| 4 | 0.3613 | -0.4145 | 1232 | 0.3644 |

**event_ev_mv4_128_entry_fc20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4505 | -1.0361 | 1233 | 0.2717 |
| 1 | 0.265 | -0.5471 | 1232 | 0.3563 |
| 2 | 0.1134 | -0.6349 | 1233 | 0.3423 |
| 3 | 0.1041 | -0.3508 | 1232 | 0.3636 |
| 4 | 0.3855 | -0.4516 | 1232 | 0.3628 |

**event_ev_mv4_128_entry_q10_20**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4224 | -1.0417 | 1233 | 0.2587 |
| 1 | 0.2403 | -0.5833 | 1232 | 0.336 |
| 2 | 0.3023 | -0.4173 | 1233 | 0.3763 |
| 3 | 0.0814 | -0.4687 | 1232 | 0.349 |
| 4 | 0.2719 | -0.384 | 1232 | 0.3766 |

**event_ev_mv4_128_entry_early_min_q50**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.4205 | -1.0361 | 1233 | 0.2717 |
| 1 | 0.2729 | -0.5486 | 1232 | 0.3596 |
| 2 | 0.2418 | -0.5821 | 1233 | 0.3447 |
| 3 | 0.128 | -0.4728 | 1232 | 0.3604 |
| 4 | 0.2551 | -0.3966 | 1232 | 0.3604 |

**event_ev_logrs256_entry_skew**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.2764 | -0.4355 | 1346 | 0.3603 |
| 1 | 0.4812 | -0.4789 | 1346 | 0.3596 |
| 2 | 0.0649 | -0.6696 | 1346 | 0.3314 |
| 3 | 0.3337 | -1.0223 | 1346 | 0.3016 |
| 4 | 0.2625 | -1.0298 | 1346 | 0.3113 |

**event_ev_logrs256_entry_width**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.077 | -0.4451 | 1346 | 0.367 |
| 1 | 0.1029 | -0.3627 | 1346 | 0.3796 |
| 2 | 0.2119 | -0.4658 | 1346 | 0.3477 |
| 3 | 0.3872 | -0.7153 | 1346 | 0.3217 |
| 4 | 0.6398 | -1.0462 | 1346 | 0.2481 |

**event_ev_logrs64_entry_skew**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.1838 | -0.3223 | 1346 | 0.3796 |
| 1 | 0.1596 | -0.4181 | 1346 | 0.3722 |
| 2 | 0.4198 | -0.6164 | 1346 | 0.3418 |
| 3 | 0.2146 | -1.0304 | 1346 | 0.2853 |
| 4 | 0.4411 | -1.036 | 1346 | 0.2853 |

**event_ev_logrs64_entry_width**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.1137 | -0.4303 | 1346 | 0.3648 |
| 1 | 0.1624 | -0.5553 | 1346 | 0.3455 |
| 2 | 0.1724 | -0.4974 | 1346 | 0.3514 |
| 3 | 0.5235 | -0.6359 | 1346 | 0.3187 |
| 4 | 0.4468 | -1.041 | 1346 | 0.2838 |

**event_ev_mv4_128_entry_skew**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.2045 | -0.3142 | 1233 | 0.3933 |
| 1 | 0.0086 | -0.4495 | 1232 | 0.3482 |
| 2 | 0.2761 | -0.52 | 1233 | 0.3463 |
| 3 | 0.4356 | -1.0227 | 1232 | 0.3109 |
| 4 | 0.3936 | -1.0307 | 1232 | 0.2979 |

**event_ev_mv4_128_entry_width**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 0 | 0.1091 | -0.481 | 1233 | 0.3625 |
| 1 | 0.0473 | -0.3267 | 1232 | 0.3758 |
| 2 | 0.1604 | -0.4626 | 1233 | 0.3487 |
| 3 | 0.5178 | -0.5917 | 1232 | 0.3531 |
| 4 | 0.4841 | -1.04 | 1232 | 0.2565 |

- **headline_era_2020-22**: `[0.912, 0.347, 0.404, -0.089, 0.025]`
- **headline_era_2023-26**: `[0.25, 0.287, 0.111, 0.368, 0.265]`
**headline_by_year**

| quintile | mean | median | n | win |
|---|---|---|---|---|
| 2019 | None | None | 451.0 | None |
| 2020 | None | None | 970.0 | None |
| 2021 | None | None | 842.0 | None |
| 2022 | None | None | 915.0 | None |
| 2023 | None | None | 856.0 | None |
| 2024 | None | None | 830.0 | None |
| 2025 | None | None | 1020.0 | None |
| 2026 | None | None | 846.0 | None |

- **headline_r_21ema**: `[0.225, 0.231, 0.06, 0.06, 0.038]`
- **headline_r_60d**: `[0.709, 0.622, 0.344, 0.393, 0.327]`
- **headline_r_20d**: `[0.405, 0.498, 0.244, 0.246, 0.173]`
- **headline_fwd_excess60**: `[-0.023, -0.003, -0.016, -0.009, -0.007]`

### Appendix table B — consistency.json, all 11 reads verbatim

| read | dose means Q1→Q5 | steps up/down | Spearman | spread Q5−Q1 | shuffle share | years same sign | spread by year |
|---|---|---|---|---|---|---|---|
| event_width->R | 0.077 / 0.103 / 0.212 / 0.387 / 0.64 | 4/0 | 1.0 | 0.563 | 0.0 | 5/8 | {"2019": 0.135, "2020": 2.369, "2021": 0.208, "2022": -0.12, "2023": -0.483, "2024": -0.178, "2025": 1.147, "2026": 0.076} |
| event_q10->R | 0.706 / 0.359 / 0.278 / 0.108 / -0.031 | 0/4 | -1.0 | -0.737 | 0.005 | 6/8 | {"2019": -0.486, "2020": -2.277, "2021": -0.712, "2022": 0.091, "2023": 0.438, "2024": -0.264, "2025": -1.534, "2026": -0.188} |
| event_fc20->R | 0.544 / 0.317 / 0.253 / 0.151 / 0.154 | 1/3 | -0.9 | -0.389 | 0.05 | 7/8 | {"2019": -0.815, "2020": -1.608, "2021": -0.543, "2022": -0.049, "2023": -0.103, "2024": -0.324, "2025": 0.341, "2026": -0.243} |
| event_atrfc20->R | -0.033 / 0.357 / 0.079 / 0.325 / 0.691 | 3/1 | 0.7 | 0.724 | 0.0 | 5/8 | {"2019": 1.766, "2020": 1.898, "2021": 0.25, "2022": -0.159, "2023": -0.16, "2024": 0.759, "2025": 1.785, "2026": -0.272} |
| event_relvolfc20->R | 0.179 / 0.217 / 0.146 / 0.325 / 0.553 | 3/1 | 0.7 | 0.374 | 0.055 | 7/8 | {"2019": 0.478, "2020": 1.41, "2021": 0.729, "2022": -0.286, "2023": 0.379, "2024": 0.491, "2025": 0.981, "2026": 0.72} |
| event_greens->R | 0.112 / 0.114 / 0.359 / 0.177 / 0.613 | 3/1 | 0.9 | 0.501 | 0.01 | 6/9 | {"2018": 0.232, "2019": -0.277, "2020": 2.63, "2021": 0.221, "2022": -0.076, "2023": 0.682, "2024": -0.382, "2025": 0.906, "2026": 0.714} |
| monthly_h60fc->excess60 | -0.033 / -0.018 / -0.018 / -0.011 / -0.003 | 3/1 | 0.9 | 0.03 | 0.0 | 5/7 | {"2020": 0.058, "2021": -0.017, "2022": 0.033, "2023": -0.009, "2024": 0.027, "2025": 0.071, "2026": 0.042} |
| monthly_atrfc->atr_ratio | 0.988 / 1.074 / 1.126 / 1.177 / 1.231 | 4/0 | 1.0 | 0.243 | 0.0 | 7/7 | {"2020": 0.062, "2021": 0.188, "2022": 0.188, "2023": 0.27, "2024": 0.411, "2025": 0.307, "2026": 0.306} |
| monthly_relvolfc->excess20 | 0.003 / -0.002 / -0.005 / -0.004 / -0.006 | 1/3 | -0.9 | -0.009 | 0.01 | 6/7 | {"2020": -0.005, "2021": 0.017, "2022": -0.001, "2023": -0.02, "2024": -0.006, "2025": -0.02, "2026": -0.036} |
| group_fc20->fwd_rs20 | -0.008 / -0.009 / -0.005 / -0.002 / 0.001 | 3/1 | 0.9 | 0.009 | 0.0 | 6/7 | {"2020": 0.014, "2021": -0.008, "2022": 0.014, "2023": 0.007, "2024": 0.01, "2025": 0.017, "2026": 0.005} |
| group_trail_rs63->fwd_rs20 | 0.002 / -0.001 / -0.004 / -0.009 / -0.013 | 0/4 | -1.0 | -0.015 | 0.0 | 7/7 | {"2020": -0.008, "2021": -0.01, "2022": -0.005, "2023": -0.021, "2024": -0.017, "2025": -0.017, "2026": -0.03} |

### Appendix table C — reread.json (round-1 tables re-read in round 2), headline values

- **ic_tf_rs_fc20**: `{"5": 0.0195, "10": 0.0145, "20": 0.0256}`
- **ic_tf_rs_fc5**: `{"5": 0.009, "10": 0.0102, "20": 0.0137}`
- **ic_tf_rs_fc10**: `{"5": 0.0108, "10": 0.011, "20": 0.021}`
- **ic_skew20**: `{"5": -0.0081, "10": -0.0146, "20": -0.0219}`
- **ic_skew10**: `{"5": -0.0133, "10": -0.0166, "20": -0.026}`
- **ic_skew5**: `{"5": -0.0158, "10": -0.0196, "20": -0.0289}`
- **ic_rs_skew20**: `{"5": -0.0273, "10": -0.0158, "20": -0.0246}`
- **ic_width20**: `{"5": 0.0055, "10": -0.0178, "20": -0.0254}`
- **ic_rs_width20**: `{"5": -0.0033, "10": -0.0301, "20": -0.0312}`
- **ic_downside20**: `{"5": 0.0226, "10": 0.0323, "20": 0.0336}`
- **ic_path_slope**: `{"5": 0.022, "10": 0.0131, "20": 0.0294}`
- **ic_rs21**: `{"5": 0.0133, "10": -0.0094, "20": -0.0009}`
- **ic_rs63**: `{"5": -0.0111, "10": -0.0356, "20": -0.0201}`
- **ic_rs126**: `{"5": 0.0128, "10": -0.0066, "20": 0.0165}`
- **ic_corr60**: `{"5": -0.0034, "10": 0.0086, "20": -0.0065}`
- **ic_atr14pct**: `{"5": 0.0046, "10": -0.0164, "20": -0.0276}`
- **dose_tf_rs_fc20**: `{"0": {"mean_pct": -1.373, "median_pct": -0.901, "n": 3320, "win": 0.46}, "1": {"mean_pct": -0.794, "median_pct": -0.625, "n": 3320, "win": 0.46}, "2": {"mean_pct": -0.417, "median_pct": -0.269, "n": 3320, "win": 0.482}, "3": {"mean_pct": -0.418, "median_pct": -0.273, "n": 3320, "win": 0.482}, "4": {"mean_pct": -0.44, "median_pct": -0.225, "n": 3320, "win": 0.489}}`
- **dose_skew20**: `{"0": {"mean_pct": -0.494, "median_pct": -0.307, "n": 3320, "win": 0.48}, "1": {"mean_pct": -0.718, "median_pct": -0.33, "n": 3320, "win": 0.48}, "2": {"mean_pct": -0.585, "median_pct": -0.512, "n": 3320, "win": 0.47}, "3": {"mean_pct": -0.743, "median_pct": -0.441, "n": 3320, "win": 0.474}, "4": {"mean_pct": -0.9, "median_pct": -0.583, "n": 3320, "win": 0.469}}`
- **dose_rs_skew20**: `{"0": {"mean_pct": -0.286, "median_pct": -0.102, "n": 3320, "win": 0.494}, "1": {"mean_pct": -0.729, "median_pct": -0.24, "n": 3320, "win": 0.483}, "2": {"mean_pct": -0.83, "median_pct": -0.679, "n": 3320, "win": 0.463}, "3": {"mean_pct": -0.519, "median_pct": -0.527, "n": 3320, "win": 0.474}, "4": {"mean_pct": -1.077, "median_pct": -0.707, "n": 3320, "win": 0.458}}`
- **dose_width20**: `{"0": {"mean_pct": -0.503, "median_pct": -0.62, "n": 3320, "win": 0.458}, "1": {"mean_pct": -0.514, "median_pct": -0.365, "n": 3320, "win": 0.474}, "2": {"mean_pct": -0.073, "median_pct": -0.057, "n": 3320, "win": 0.497}, "3": {"mean_pct": -0.536, "median_pct": -0.2, "n": 3320, "win": 0.488}, "4": {"mean_pct": -1.814, "median_pct": -1.635, "n": 3320, "win": 0.456}}`
- **dose_downside20**: `{"0": {"mean_pct": -1.776, "median_pct": -1.246, "n": 3320, "win": 0.459}, "1": {"mean_pct": -0.507, "median_pct": -0.181, "n": 3320, "win": 0.488}, "2": {"mean_pct": -0.466, "median_pct": -0.367, "n": 3320, "win": 0.471}, "3": {"mean_pct": -0.429, "median_pct": -0.425, "n": 3320, "win": 0.473}, "4": {"mean_pct": -0.264, "median_pct": -0.313, "n": 3320, "win": 0.482}}`
- **dose_path_slope**: `{"0": {"mean_pct": -1.426, "median_pct": -0.934, "n": 3320, "win": 0.458}, "1": {"mean_pct": -0.835, "median_pct": -0.637, "n": 3320, "win": 0.462}, "2": {"mean_pct": -0.47, "median_pct": -0.282, "n": 3320, "win": 0.48}, "3": {"mean_pct": -0.244, "median_pct": -0.178, "n": 3320, "win": 0.487}, "4": {"mean_pct": -0.465, "median_pct": -0.312, "n": 3320, "win": 0.486}}`
- **all_tf_rs_fc20_dose**: `[-1.373, -0.794, -0.417, -0.418, -0.44]`
- **all_skew20_dose**: `[-0.494, -0.718, -0.585, -0.743, -0.9]`
- **all_rs_skew20_dose**: `[-0.286, -0.729, -0.83, -0.519, -1.077]`
- **all_downside20_dose**: `[-1.776, -0.507, -0.466, -0.429, -0.264]`
- **all_plain**: `{"n": 16600, "excess20_pct": -0.688, "win": 0.475, "mae20_pct": -8.191, "mfe20_pct": 9.649, "tail10": 0.158}`
- **all_veto_Q1**: `{"n": 13280, "excess20_pct": -0.517, "win": 0.478, "mae20_pct": -7.871, "mfe20_pct": 9.193, "tail10": 0.155}`
- **all_topQ**: `{"n": 3320, "excess20_pct": -0.44, "win": 0.489, "mae20_pct": -10.153, "mfe20_pct": 12.255, "tail10": 0.207}`
- **all_Q1only**: `{"n": 3320, "excess20_pct": -1.373, "win": 0.46, "mae20_pct": -9.471, "mfe20_pct": 11.473, "tail10": 0.168}`
- **all_by_year**: `{"2020": {"plain": 0.4, "veto": 0.47, "topQ": 2.31}, "2021": {"plain": -1.63, "veto": -1.37, "topQ": -3.26}, "2022": {"plain": -0.81, "veto": -0.48, "topQ": -0.11}, "2023": {"plain": -0.43, "veto": -0.41, "topQ": -1.16}, "2024": {"plain": -0.99, "veto": -0.85, "topQ": -0.62}, "2025": {"plain": -0.13, "veto": 0.06, "topQ": 1.24}, "2026": {"plain": -1.4, "veto": -1.18, "topQ": -1.8}}`
- **leader_tf_rs_fc20_dose**: `[-0.957, -0.967, -0.342, -0.204, 0.649]`
- **leader_skew20_dose**: `[-0.325, -0.267, -0.57, -0.497, -0.162]`
- **leader_rs_skew20_dose**: `[0.199, -0.794, -0.788, 0.671, -1.109]`
- **leader_downside20_dose**: `[-0.832, -0.381, -0.237, -0.135, -0.235]`
- **leader_plain**: `{"n": 3320, "excess20_pct": -0.364, "win": 0.485, "mae20_pct": -10.628, "mfe20_pct": 13.603, "tail10": 0.207}`
- **leader_veto_Q1**: `{"n": 2656, "excess20_pct": -0.216, "win": 0.485, "mae20_pct": -10.268, "mfe20_pct": 12.752, "tail10": 0.207}`
- **leader_topQ**: `{"n": 664, "excess20_pct": 0.649, "win": 0.526, "mae20_pct": -12.198, "mfe20_pct": 16.548, "tail10": 0.267}`
- **leader_Q1only**: `{"n": 664, "excess20_pct": -0.957, "win": 0.483, "mae20_pct": -12.067, "mfe20_pct": 17.007, "tail10": 0.208}`
- **leader_by_year**: `{"2020": {"plain": 3.77, "veto": 3.82, "topQ": 4.21}, "2021": {"plain": -2.64, "veto": -3.13, "topQ": -5.58}, "2022": {"plain": 0.9, "veto": 1.25, "topQ": 2.95}, "2023": {"plain": -0.56, "veto": -0.65, "topQ": -0.2}, "2024": {"plain": -2.2, "veto": -2.07, "topQ": -0.76}, "2025": {"plain": -0.36, "veto": 0.13, "topQ": 4.76}, "2026": {"plain": -1.82, "veto": -1.16, "topQ": -1.09}}`
- **corr60ge.5_tf_rs_fc20_dose**: `[-1.237, -1.206, -0.421, -0.254, 0.095]`
- **corr60ge.5_skew20_dose**: `[-0.378, -0.755, -0.884, -0.612, -0.424]`
- **corr60ge.5_rs_skew20_dose**: `[0.028, -0.931, -0.742, -0.731, -0.69]`
- **corr60ge.5_downside20_dose**: `[-1.3, -0.723, -0.269, -0.766, 0.034]`
- **corr60ge.5_plain**: `{"n": 7793, "excess20_pct": -0.61, "win": 0.478, "mae20_pct": -8.372, "mfe20_pct": 9.607, "tail10": 0.175}`
- **corr60ge.5_veto_Q1**: `{"n": 6203, "excess20_pct": -0.45, "win": 0.485, "mae20_pct": -8.115, "mfe20_pct": 9.345, "tail10": 0.172}`
- **corr60ge.5_topQ**: `{"n": 1525, "excess20_pct": 0.095, "win": 0.519, "mae20_pct": -9.601, "mfe20_pct": 12.148, "tail10": 0.226}`
- **corr60ge.5_Q1only**: `{"n": 1590, "excess20_pct": -1.237, "win": 0.451, "mae20_pct": -9.373, "mfe20_pct": 10.631, "tail10": 0.187}`
- **corr60ge.5_by_year**: `{"2020": {"plain": -0.49, "veto": -0.16, "topQ": 0.85}, "2021": {"plain": -0.19, "veto": -0.07, "topQ": -0.54}, "2022": {"plain": -1.45, "veto": -1.28, "topQ": -1.59}, "2023": {"plain": -0.01, "veto": 0.06, "topQ": -0.43}, "2024": {"plain": -0.59, "veto": -0.49, "topQ": 1.54}, "2025": {"plain": 0.63, "veto": 0.64, "topQ": 1.84}, "2026": {"plain": -2.42, "veto": -2.18, "topQ": -0.09}}`
- **leader+corr60_tf_rs_fc20_dose**: `[-0.985, -0.602, -0.921, 0.847, 2.7]`
- **leader+corr60_skew20_dose**: `[1.129, -0.11, -0.64, -0.731, 0.933]`
- **leader+corr60_rs_skew20_dose**: `[1.385, -0.459, -0.691, 0.265, -0.109]`
- **leader+corr60_downside20_dose**: `[-0.917, 0.092, 0.753, -0.164, 1.066]`
- **leader+corr60_plain**: `{"n": 1364, "excess20_pct": 0.113, "win": 0.5, "mae20_pct": -9.202, "mfe20_pct": 11.624, "tail10": 0.206}`
- **leader+corr60_veto_Q1**: `{"n": 1061, "excess20_pct": 0.426, "win": 0.516, "mae20_pct": -8.978, "mfe20_pct": 11.692, "tail10": 0.205}`
- **leader+corr60_topQ**: `{"n": 234, "excess20_pct": 2.7, "win": 0.594, "mae20_pct": -9.466, "mfe20_pct": 15.347, "tail10": 0.261}`
- **leader+corr60_Q1only**: `{"n": 303, "excess20_pct": -0.985, "win": 0.446, "mae20_pct": -9.987, "mfe20_pct": 11.383, "tail10": 0.208}`
- **leader+corr60_by_year**: `{"2020": {"plain": 3.69, "veto": 4.16, "topQ": 3.63}, "2021": {"plain": -1.73, "veto": -1.38, "topQ": -0.91}, "2022": {"plain": 0.19, "veto": 0.54, "topQ": 2.88}, "2023": {"plain": -0.44, "veto": -0.34, "topQ": 0.37}, "2024": {"plain": -1.66, "veto": -2.0, "topQ": 1.08}, "2025": {"plain": 1.68, "veto": 1.6, "topQ": 7.32}, "2026": {"plain": -1.8, "veto": -0.27, "topQ": 4.1}}`
- **sizing_all**: `{"plain": -0.688, "down_only": -0.612, "tiered": -0.595}`
- **sizing_leader**: `{"plain": -0.364, "down_only": -0.297, "tiered": -0.165}`

### Appendix table E — raw-results manifest: every round-2 file, size, sha256, where it lives

All 27 original round-2 files are frozen on the **`research-data`** branch under **`timesfm/round2/`** (plus this deep dive, a `SHA256SUMS` file there covering every file including this one, and a row in that branch's README table), committed for this audit at the owner's persistence instruction. Docs and small summaries also live on PR #738's branch `claude/timesfm-study` (`knowledge/timesfm-round2-2026-12.md` is this deep dive; `knowledge/timesfm/sha256_round2.txt` mirrors the manifest; scripts and AGY verbatim were already in `scripts/timesfm/round2/` and `scripts/timesfm/agy/`) — but the research-data copies below are the byte-exact originals, hashes as listed. This deep dive's own sha256 is in `SHA256SUMS` and the PR mirror (a file cannot list its own final hash inside itself). `__pycache__/*.pyc` (2 files, 46,801 bytes) are regenerable bytecode, inventoried here and deliberately not frozen — the only omission, named rather than silent. Total original frozen: 13,523,645 bytes across 27 files. Largest file 4,169,272 bytes — no gzip/splitting needed beyond the tables' existing `.csv.gz` form, under GitHub's 100 MB limit.

| File | Bytes | sha256 | Location |
|---|---|---|---|
| `README.md` | 30,613 | `73fdedd092feae5d9b8eb631617fdfbc1d8778627c677458e603470bb2608ce2` | research-data `timesfm/round2/README.md` |
| `agy-round1-brainstorm-output.txt` | 23,751 | `afc4721a362365d17e5f1ee126e0dd240e08643f2ad987859835e419d62ee4c4` | research-data `timesfm/round2/agy-round1-brainstorm-output.txt` |
| `agy-round1-brainstorm-prompt.txt` | 2,695 | `16d5637f9f53d4bed27144f7bc536bcb915dfd1d724d9cdce0d98e24eb36444a` | research-data `timesfm/round2/agy-round1-brainstorm-prompt.txt` |
| `agy-round2-pitch-output.txt` | 19,189 | `accb2fd208fa9c1ff48765c59c8a84707492b5963c558a7135747f7e239e7aeb` | research-data `timesfm/round2/agy-round2-pitch-output.txt` |
| `agy-round2-pitch-prompt.txt` | 3,759 | `1eee819e1feee2008c8ba5476d98fde6e3d9955712853aadcba21c98fc0c0d65` | research-data `timesfm/round2/agy-round2-pitch-prompt.txt` |
| `analysis-output.txt` | 21,631 | `7ae54e3b4c6eb9d0a80f9818c89d6a7cb98b4cf65cf612b10a716cecb8ad4ddf` | research-data `timesfm/round2/analysis-output.txt` |
| `analyze_round2.py` | 6,828 | `a52ddc25af32fbf4b41f55cb24499b6b0808377a42ea3fa78ec1cbf7340b8009` | research-data `timesfm/round2/analyze_round2.py` |
| `consistency-output.txt` | 3,835 | `5ccfeb39b82331c78dc64ad987df7a890d3fbccb5b61a9cac8dc9d8eb594b4e3` | research-data `timesfm/round2/consistency-output.txt` |
| `consistency.json` | 4,751 | `9937b23d8a43e92767aa4dc53d8fe8ff8ea1b6dd54099ca7b3d843c8021884e7` | research-data `timesfm/round2/consistency.json` |
| `consistency.py` | 3,611 | `8e8a280f4a25d57ad87844611007b427966d6ed6844e88d63891bcf0835b2202` | research-data `timesfm/round2/consistency.py` |
| `events.csv.gz` | 3,723,961 | `d06b8da5ffec7257d7c0f701cf9ed5a8e10ef83a20d659a6ed3d3795caf8f64b` | research-data `timesfm/round2/events.csv.gz` |
| `features-analysis.txt` | 3,933 | `1db127d71f3911cff78893c7d2e25ed49343cea6a335841c1476f5a20536c0fb` | research-data `timesfm/round2/features-analysis.txt` |
| `features_ev.csv.gz` | 1,121,811 | `363f51f6a9a321b4ffa61953e932c47e29282dc1a15a3aff24fda18251573243` | research-data `timesfm/round2/features_ev.csv.gz` |
| `features_mo.csv.gz` | 1,365,244 | `4738949d8113d7cfbaa78d1e187dbfcdebe92eff5f09010f0b7ddd0fca93beff` | research-data `timesfm/round2/features_mo.csv.gz` |
| `groups.csv` | 2,949,874 | `6c566205855d3bfb760f0ef89b31e4d70dcb042330b67605b4934e2fd8ca036f` | research-data `timesfm/round2/groups.csv` |
| `meta2.json` | 752 | `b7c7fe304f96dc96f9d6766aa59f078ea9daf8306ad696e6f1ba93ef3a19661d` | research-data `timesfm/round2/meta2.json` |
| `meta_feat.json` | 232 | `f0f9fa3da166a700b30bd5ec738ae0f6d3059d4172688da92230cb44798d2707` | research-data `timesfm/round2/meta_feat.json` |
| `monthly2.csv.gz` | 4,169,272 | `de9fdf705ba1e3ca88070c9583b97b46fbbf4419667fa4f7d5444c5d041fad48` | research-data `timesfm/round2/monthly2.csv.gz` |
| `reread-output.txt` | 6,821 | `d67e3a799a390bb7f200cf623d645bd21e7c42a36e53e7a919e772c260a34f3b` | research-data `timesfm/round2/reread-output.txt` |
| `reread.json` | 9,802 | `c2b80cb74b74ed03758b7062494f7c177feba87bb0f92ac1f07802c2d9ac222a` | research-data `timesfm/round2/reread.json` |
| `reread_round1.py` | 5,647 | `5db7985b5b7e31639f81e0c8b58f2a61ddc15a0bd54837bde509095fa82cce05` | research-data `timesfm/round2/reread_round1.py` |
| `run-features-output.txt` | 490 | `4db726e4327aeff5c298cffbcb1a2af46ed5f5aa7cd1884faf78a03d8459e9c4` | research-data `timesfm/round2/run-features-output.txt` |
| `run-output.txt` | 1,667 | `96dd64172ea3646cec7b87e54ed224b3c6f50f6be1a5725a9d3105a6d8f5f381` | research-data `timesfm/round2/run-output.txt` |
| `run_features_vm.py` | 8,318 | `23a5632761e4c890b6fae86455f6af5139addb176aacc89480ccc524d70023c0` | research-data `timesfm/round2/run_features_vm.py` |
| `run_round2_vm.py` | 14,536 | `ab00000c628310e130eb64341377a1dfc315e53ef48627c8bfd6ce46c1030ee8` | research-data `timesfm/round2/run_round2_vm.py` |
| `session-log.txt` | 1,298 | `282ec292817f5395233de7fa1f1213c64e2de4049db26f7c56bd7ca83bee6f9b` | research-data `timesfm/round2/session-log.txt` |
| `summary2.json` | 19,324 | `94542f7570432c48c8948eac5924b63ddb60a36aa4f047f27fc396c6bd14e4c8` | research-data `timesfm/round2/summary2.json` |
| `ROUND2_DEEP_DIVE.md` | (this file) | in `SHA256SUMS` + PR mirror | research-data `timesfm/round2/ROUND2_DEEP_DIVE.md`; PR `knowledge/timesfm-round2-2026-12.md` |
| `SHA256SUMS` | (manifest) | — | research-data `timesfm/round2/SHA256SUMS`; mirror PR `knowledge/timesfm/sha256_round2.txt` |