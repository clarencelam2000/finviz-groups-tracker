# TimesFM Round 3 — The Deep Dive

## Decision alpha at every stage of a trade's life: entry sorting, day-3 triage, winner management, market dials

This document is the super-detailed record of TimesFM round 3 (run 2026-12-26/27), written at the
owner's instruction to the same standard as the round-1 (11,252 words), round-2 (16,787 words) and
round-4 (15,135 words) deep dives: plain English, headlines and sections, every finding pitched
with examples, dose tables, names and dates from the data, what was checked beyond R, mechanism
hypotheses labelled as hypotheses, how to capture each read in the owner's actual process, and the
weak spots stated in the open. The original round-3 README and chat pitch were 3,077 words; this
deep dive is roughly five times that in narrative and tables together, and every number in it has
been re-audited against `summary3.json` and recomputed from the raw tables
(`setups_with_forecasts.csv.gz`, `forecasts.csv.gz`, `market_daily.csv.gz`, `surprise.csv.gz`).
The audit found real imprecisions — the headline "sign flips by setup" is a property of the
forecast-median read, not of every read, and on the q10 read the MA-tag sign does not flip at all;
the sizing simulation ranked trades using full-sample information; the group top-down table in
`summary3.json` is an error string, not a table. They are listed in the Corrections and Numbers
audit sections, not smoothed away.

And the persistence instruction that governs this series: keeping tables small and not committing
raw results to the `research-data` branch may hurt data persistence; there is no reason to keep
tables small; **persistence wins over tidiness**. That instruction has been acted on literally,
twice in this document's commit. Every round-3 file — the 24 MB setup-with-forecasts table, the
16 MB forecast table, the 291-feature market panel, every script, every log, both AGY prompts and
outputs verbatim including the empty stderr files and the 1-byte `tonight.csv` from the first
failed tonight attempt — is committed to the `research-data` branch under `timesfm/round3/`, with
a sha256 manifest in the appendix and a `SHA256SUMS` file beside the data: 56,527,859 bytes across
26 original files, largest 23,990,086 bytes, no splitting needed under GitHub's 100 MB per-file
limit, only omission the regenerable `__pycache__` bytecode, named rather than silent. The same
commit also completes the owed round-4 raw freeze: all 47 round-4 files, 116,034,381 bytes,
largest 47,517,111 bytes — that one file exceeds the GitHub blob-API upload limit (git push through the sandbox proxy hangs), so it is frozen as two parts `setups_with_forecasts4.csv.gz.part-00/01` (24,000,000 + 23,517,111 bytes; `cat part-*` reconstructs it byte-exact, sha256 verified) — under `timesfm/round4/` with its own `SHA256SUMS` and manifest
(Appendix table J) — a persistence completion, not a new deep dive; the round-4 deep dive already
exists and is frozen byte-exact as found. The PR structure follows the decision already made and
documented in PR #738: one docs PR (#738, branch `claude/timesfm-study`, not merged, merge is the
owner's) carrying this deep dive at `knowledge/timesfm-round3-2026-12.md` plus mirrors of both
sha256 manifests, and the raw data on the separate `research-data` branch. One PR for the docs
because rounds 1–4 share registers (`findings-index`, `alpha-register`, `setup-ledger`, sprint
board) and splitting would multiply register conflicts, including the known setup-ledger
renumber collision with #735; raw tables on `research-data` by that branch's own charter, which
keeps tens of megabytes of binaries out of the docs diff and keeps its merge safe. The owner
delegated that split; the reasoning is recorded here and in the PR body so it can be overruled
with full information.

## The lede, unburied

**Round 3 found more alpha, and it is decision alpha — a sorting, triage, management and sizing
layer on trades you already take, at every stage of a trade's life.** That was the lede of the
original pitch, and this audit, which recomputed every dose from the raw tables, capped the
extreme R values, split the reads by setup and by read type, and re-ran the group merge that
failed in the original analysis, stands behind it with the corrections attached. Plain leader
entries made +0.275R. The same entries sorted by how scared the model was made +0.71R at the
scared end. Re-asked on day 3, the scared end made +0.86R. Winners already at +2R whose forecast
fan was widest kept +1.49R more on average, while the narrowest-fan winners gave back to −0.92R
remaining. Names whose relative-strength forecast responded most to a counterfactual market
scenario made +1.10R. A washed-out-market score sorted forward 60-session SPY returns from 2.3%
to 5.1% step by step. And sizing by dose inside your existing risk cap lifted simulated account
MAR from 0.96 to 1.26–1.36 at shallower drawdown than simply doubling size. None of this asks
you to take different trades. It asks you to weight, hold, cut and time the trades your process
already finds — faster, better, more confident decisions, which is exactly the alpha you said to
champion.

The findings in one breath each. **Sign flips by setup (forecast read):** deep washout setups pay
when the model is pessimistic — leader-break q10 dose 0.71/0.36/0.28/0.11/−0.03R, breakout52
forecast dose 0.46R bottom to 0.085R top, rested-leg 0.55R to 0.065R — while shallow tag setups
pay when the model agrees: 21EMA U&R forecast dose climbs 0.02→0.39R, MA-tag climbs 0.33→0.56R.
The audit correction, stated up front because it changes how you would use it: that flip is clean
on the forecast-median (fc20) read and messy on the downside q10 read, where MA-tag's most-scared
fifth is still its best (0.61R) — so the dial is per-setup *and* per-read, labelled, not one
universal sign. **Best trades work from the start, and day-3 triage is sharper:** 5R+ winners
were green on day +1 88% of the time versus 29% for −1R losers, squatted under the entry low
within 3 days 8% versus 83%, and the day-3 re-forecast dose 0.86/0.29/0.05/0.06/0.12R separates
far better than the entry-day read. **Mid-trade width:** at first +2R touch, remaining R by fan
width −0.92/−0.88/−0.38/+0.22/+1.49R, monotonic; at +5R, −3.36/−2.44/−2.63/−0.81/+1.17R —
wide fan on a winner means room, narrow fan at +5R is where give-back lives. **Market gate,
bottom and top:** a 291-feature daily panel produced bottom/top composite scores with clean
monotonic forward-return doses (bottom SPY60 2.3/2.6/2.7/4.1/5.1%, QQQ60 3.0→6.6%; top inverse
5.2→1.1%), and through leader entries the VIX dose climbs 0.06→0.60R — fear at entry is fuel.
**Counterfactual elasticity:** scenario the SPY covariate up +5% versus down −10% and the names
whose forecast moves most dose to +1.10R top quintile, shuffle 0.0% — coiled beta to a tape turn,
measured before the turn. **Width versus volatility, honestly:** leader fan width correlates
0.744 with ATR%, width divided by ATR is flat, yet inside mid-ATR buckets width still climbs
(spreads +0.62/+0.48R) and the ATR%-series fan width tops at 1.72R on early leaders — partly
volatility in a costume, partly information, pitched as both. **LOCO channels:** the full
8-channel feature stack's bottom quintile made 1.04R; dropping the logRS row destroys the shape
(bottom 0.04R) while dropping any other single row keeps 0.74–1.05R — that row is load-bearing.
**Sizing tiers:** dose-tiered risk inside a 0.5% cap bought most of flat-0.5%'s MAR at materially
shallower drawdown. Around those sit the quieter threads — surprise scanner flat-ish, group
top-down flat through entries while trailing group RS climbs, embeddings exposed via `.model`
but not forced — and a worked tonight-card prototype for 2026-12-18 (275 candidates, top
AMD/FEIM/SMMT/MOD/LSCC) showing what the decision surface would look like nightly. Nothing was
wired into any app, scan or alert, and nothing in this document wires it. It records, pitches
and freezes the evidence so the alpha is not hidden and cannot be lost.

Why it matters, championed plainly: your edge was never direction prediction — it is entry, stop
and tail capture. Round 2 showed a pretrained pattern-reader sorting which leader entries carry
the tail. Round 3 showed the same reader, asked at other moments and in other habitats, sorting
the whole life of the trade: which setups want pessimism and which want agreement, which open
trades deserve confidence on day 3, which winners deserve room at +2R and +5R, which market
weather deserves size, and which names are coiled to a tape turn that has not happened yet. The
beyond-R audit makes the mechanism impossible to miss: in the scared leader quintile the win
rate is only 23.7% but the average win is +6.13R and 6.0% of trades reach 5R+, against 37.6%
wins, +1.25R average wins and 1.3% 5R+ in the model-loved quintile. This is tail concentration,
sorted in advance, repeatedly, at different decision points. That is the alpha. Capture is
dose-ranked sizing and management inside your existing caps and exits — no new strategy, no
thresholds adopted, quintiles as lenses on a card you read nightly.

## What you asked for, in your words

The owner's pitch ask for round 3 (verbatim, 2026-12-27 04:10 HKT, preserved in the round-3
README and frozen on `research-data`), which produced the chat pitch this document expands:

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
> rules or decision making)
>
> Specific examples and names and dates and even charts (if easy or doable) would be appreciated "
>
> And then document my words and your response into the doc
>
> And then give me the next variations menu as numbered list with description, potential reasons
> for trying and against trying, potential alpha for each one
>
> Do plan to also document and open PR for everything into my repo btw, I would like our stuff
> into code base. Lmk your thoughts too

The standing rules the round ran under (owner's rules 16/17/19, as carried in the README and in
both AGY prompts): results are limited by our criteria, tests, evals and creativity — do not
mark real alpha false-negative with narrow measures; do not be by-the-book statisticians, this
is not a stats project; be optimistic, start from "this might work", try the variations a trader
would try (entry, stop, exit, market filter, list, horizon), pitch every finding with concept,
why it might make money, how to capture it, weak spot in one line; don't bury the lede, hidden
alpha is no alpha, champion alpha; big tails and decision focus (faster, better, more confident
decisions) are central; monotonicity and slice/shuffle consistency are one judge among managed
R, tail 5R+, path MFE/MAE, plain baselines, eras and years, and dose shape. The clarifications
that still govern this series: keep the fan wide means keep exploration wide, not that
everything is about forecast-fan width or volatility, and wide fan is not proven good in general
— width may proxy spot volatility, beta or leverage and must be separated before any claim;
weak-tail removal is one focus among many, never a limit; never park, kill or ban anything, no
blanket pessimistic statements, never require cutoffs — dose curves and quintiles as lenses
only; no post-release-window gate; ATR is literally average true range, never ask the model to
beat ATR at being ATR — feed the range/ATR series itself; combinations are hypotheses and can
flip sign; all methodology documented to cold-replication standard; AGY runs use Gemini Neon
High/XHigh explicitly with model and quota logged and reported. Round 3 is the first round that
fully obeyed the AGY logging rule (brainstorm `gemini-4-neon-xhigh`, pitch `gemini-4-neon-high`,
quota tracked 99%/97% → 96%/93% weekly/5-hour remaining), after round 1 did not save prompts and
round 2 did not log the model — both gaps owned in their deep dives. The persistence and
super-detail instructions that produced this document — persistence wins over tidiness, raw
results onto `research-data`, write-ups at least ten times the chat pitch with headlines and
sections, check more than R, PR-structure discretion delegated — are recorded in the opening
section and the PR body.

## How to read this document

### Quintiles are lenses, never cutoffs

Every dose in this document sorts a set of entries (or days, or names) by one read into five
equal groups, lowest read first, and reports the average outcome in each group: Q1→Q5. A dose
that climbs or falls step by step is evidence the read sorts outcomes; it is not a threshold to
adopt, and no quintile boundary in this document is a proposed trading rule. The owner rule is
explicit: never require cutoffs. Capture language throughout ("size by dose within cap", "rank
on the card") means use the read's rank as a continuous dial inside existing risk limits, with
the dose shape telling you which end deserves more weight — not "only take Q1".

### What R means here

R is managed return in units of initial risk. Entry is the entry-day close; stop is the entry
day's low minus 0.1×ATR14; slippage of 0.04×ATR round trip is charged inside R; the trade exits
at the stop if a later low touches it, otherwise on the first close below the 50-day SMA
(`r_50sma`, the headline exit, maximum hold 120 sessions), with 21EMA-exit and 60-day-time-exit
variants saved beside it. R = (exit − entry − 0.04·ATR) / (entry − stop). Because the stop is
tight (entry low minus a tenth of ATR), R values run large: a stock that doubles without
closing below its 50SMA can print 50–200R, and the biggest leader trade in the table, RIOT
entered 2020-11-02 at $3.29, printed +236.0R over 112 sessions. Means are therefore tail-driven
by construction — which is the point of the owner's process (cap the loss near −1R, let the tail
run), and also why this document always shows tail rates, win rates, medians and capped-R
beside every mean. A read that sorts the mean by sorting the tail is doing exactly the job; a
read whose mean survives capping at 10R or 5R is doing something broader. Both facts are
reported, neither is used as a veto.

### What the model reads are

TimesFM 3.0 (`google/timesfm-3.0-pytorch`) is fed a context series — usually 256 sessions of
logRS (log adjusted close minus log SPY adjusted close, i.e. relative strength as a level), or
128 sessions of logATR% or relative volume, or an 8-channel stack of feature rows — and returns
quantile forecasts 20 sessions ahead. The saved reads per job: `fc5/fc10/fc20` (median forecast
at step 5/10/20 minus last context value), `q10_20/q90_20` (10th/90th percentile likewise),
`width20` (q90−q10, fan width), `skew20` ((q90−q50)−(q50−q10)), `early_min_q50/q10` (minimum of
the first five median/downside steps minus base), `early_max_q50`. "Scared model" or
"pessimism" means a low fc20 or low q10_20 — the model expects relative strength to fall.
"Model-loved" means the opposite end. "Width" always means forecast fan width unless it says
ATR-fan width (width of the forecast of the logATR% series). Plain-English translations are
given at each finding; the glossary collects them.

### Shuffle share and monotonicity are judges, not gatekeepers

Shuffle share is the fraction of 200 random permutations of the read whose top-minus-bottom
quintile spread is at least as large as the observed spread. Near 0.0 means label-shuffling
essentially never produces a spread that big; near 0.5 means it often does. Monotonic means the
five dose means step consistently in one direction. Both are one judge among many (owner rule):
a non-monotonic dose with a huge Q1 and flat Q2–Q5 can still be decision alpha (day-3 triage
is exactly that shape), and a monotonic dose on overlapping daily forward returns (market
scores) carries less independent evidence than its shuffle share suggests, because consecutive
days share almost the same forward window. Where that matters, this document says so.

### Mechanism labels

Every "why it might work" in this document is labelled a hypothesis. The data show sorting;
mechanisms — washout gauge, coiled beta, dispersion convexity — are interpretations offered
because the owner asked how the alpha might work and how to capture it, and because a labelled
hypothesis suggests the next variation. None is presented as established, and none is needed
for the capture steps, which are rank-and-size procedures that work or not on the dose evidence
alone.

## Did we check more than just R? Yes — here is exactly what, and where the gaps are

The owner asked, for this series, whether we checked more than R. For round 3 the honest answer
has two parts: what the original round computed, and what this audit recomputed from the frozen
raw tables to answer the question properly.

**Computed in the original round** (in `summary3.json` / `analysis-output.txt`): plain baselines
with win rate and tail5/tail10 shares per setup; tail5 share inside every one of the 54 setup
doses and most other doses; early-path anatomy (MAE/MFE in R over 5 days, green day +1, squat
under entry low at 3/5 days, days to +1R, revisit-entry-after-+1R) for 5R+ winners versus
−0.9R-or-worse losers versus all; loser anatomy means (RS rating, corr60, peer RS, breadth200,
ATR%, risk in ATR, vars126, forecast, width); remaining-R at +2R/+5R touches; forward SPY/QQQ
returns at 20/60 sessions for market scores and market TimesFM reads; surprise-scanner forward
excess; sizing-simulation CAGR, max drawdown, MAR, trades taken, tail trades taken and at full
size; shuffle shares and monotonicity flags on essentially every dose.

**Recomputed in this audit from raw tables** (reported inside each finding and in the audit
section): win rate, median R, tail10 share, capped-R means (cap at 10R and 5R), average win and
average loss, days held, MAE5/MFE5, green-day+1 and squat-3 rates, and forward excess versus
SPY at 20/60 sessions — by quintile, for every headline dose (leader q10/fc/width, each setup's
sign-flip read, day-2/3, mid-trade width and forecast, elasticity, LOCO full stack, group
top-down corrected merge); concentration (top-10 share of total R: 50.3% plain leader, 85.2% in
the scared quintile, 64.0% in the day-3 scared quintile — the tail is the trade, quantified);
year-by-year leader q10 doses 2019–2026; industry concentration of the scared quintile (top
industry Biotechnology 7.7% — no single-industry artefact); plain exit comparison across all six
setups (50SMA vs 21EMA vs 60-day: 21EMA exit is worst on every setup, 60-day best on four of
six — a finding round 4 later made exact); entry spans, ticker and industry counts per setup;
forecast-job counts by kind (177,213 total, reconciled); named-example verification (RIOT,
AXTI, RKLB, ARES, CNC, CVNA all checked row by row — see Finding 1 and Finding 5).

**Gaps, named rather than hidden.** No beta-adjusted or industry-excess returns in round 3
(forward excess versus SPY only; round 4 added beta/industry families). No barrier-race
(first-touch +2R versus −1R) accounting by quintile. No path-by-quintile beyond the 5-day
MAE/MFE/green/squat columns saved at entry — and those columns describe the entry's first week,
so for mid-trade doses they describe the trade's start, not its post-touch path; remaining-R
and days-held carry the mid-trade beyond-R story instead. No fundamentals anywhere (SEC data
still an open family). Market-score doses use overlapping daily forward windows, so effective
sample size is far below the 2,388 daily rows — shapes are evidence, shuffle shares there are
flattering. Sizing simulation approximations are listed in Finding 8, including one the original
README did not state: dose ranks were computed over the full sample, so the tier assignment
used future information about the read distribution. Hourly bars and earnings covariates were
documented as needs, not run (round 4 smoke-tested both). Embeddings were located (`.model`
exposes `TimesFM3Torch`) but not probed (round 4 probed them). None of these gaps is a reason
to discount what was measured; each is a named next variation, and several were in fact run in
round 4 — the menu section tracks which.

## The setups every finding stands on

Six entry sets, 41,452 entries total, all liquid (20-day mean dollar volume at least $20M),
entry at close, stop at entry low minus 0.1×ATR14, headline exit close below 50SMA. Plain
baselines first, because every dose is a sorting of one of these lists: leader_break_ur +0.275R
(n=7,224, win 33.7%, 5R+ 3.3%, 10R+ 1.8%, entries 2018-03-02→2026-09-17, 1,635 tickers);
ema21_ur +0.240R (9,000, win 19.6%, 5R+ 5.3%); breakout52 +0.206R (9,000, win 19.6%, 5R+ 5.9%);
ma_tag21 +0.289R (9,000, win 14.3%, 5R+ 6.0%); rested_leg_proxy +0.306R (4,956, win 12.8%,
5R+ 5.9%); early_leader +0.714R (2,272, win 15.9%, 5R+ 8.1%, 10R+ 4.7%). Read those win rates
carefully: except for the leader break, these are low-win-rate, fat-tail lists — roughly one
trade in five or six wins at all, and the mean is carried by the 5R+ tail. That is the habitat
the model reads sort. A sorting dial here does not need to make losers into winners; it needs to
concentrate size where the tail lives and lighten where it does not.

Definitions, with provenance labelled because it is the round's known weak spot.
**leader_break_ur** (round-2 definition, matches round 2's n=7,224): RS rating maximum over the
prior 126 sessions at least 90, first close at or below 0.85× the 252-day high, first entry
within 40 sessions with low below prior low and close above prior low (the U&R reclaim),
cooldown entry+40. **ema21_ur (ours)**: rating at least 80, low below yesterday's EMA21, close
back above today's EMA21, prior close above prior EMA21, cooldown 20, capped at 9,000 by
chronological stride sample. **breakout52 (ours)**: rating at least 80, close above prior
252-day high, prior close at or below the high before that, cooldown 60, cap 9,000.
**ma_tag21 (ours)**: rating at least 80, entry low within 0.25 ATR of EMA21, close above EMA21,
at least 80% of prior 20 closes above EMA21, cooldown 20, cap 9,000. **rested_leg_proxy (ours,
a proxy, explicitly not repo-exact)**: rating at least 90, close above EMA21 above SMA50, 20-day
log return between −0.05 and +0.10, ATR% below its 126-day median, cooldown 40 — it produced
4,956 entries, so the 9,000 cap never bound. **early_leader**: monthly origins every 21 sessions
from 2020 with at least 560 sessions of history and 130 sessions of forward room, rating 80–97
and rising versus 63 sessions ago, industry-peer median rating at least 75, close above SMA50,
top 30 by rating rise; n=2,272. The three "ours" definitions and the rested proxy are Muse's
constructions, documented exactly so they can be replicated, but they are not the owner's
repo-exact setup definitions — round 4 rebuilt the key habitats repo-exact (leader15 E5/E6,
early3/4/5, breakout, MA-tag) and the sign story survived there in greens-conditioned form,
which is reassuring, but round-3 numbers for ema21/ma_tag/rested should be read as "this
habitat, as defined here", not as the owner's traded setups. That caveat rides on Finding 1
especially.

One more piece of scaffolding: forecast coverage. The leader list has 7,224 entries but only
6,730 have entry logRS forecasts (the 256-session context requirement drops early entries);
day-2/day-3 reads cover 7,216/7,211 because they need only the context at entry+2/+3.
Breakout/ema21/ma_tag/rested forecast doses cover 8,988/8,992/8,990/4,947 of their entries;
logATR and relvol reads (128-session context) cover all 9,000/4,956. Plain baselines are over
the full lists; doses are over the covered subsets, whose plain means differ slightly (leader
forecast subset plain is about +0.28R, close enough that no headline changes, but the audit
states it because round 2's version of this gap mattered). Total forecast jobs: 177,213,
reconciled by kind in the methodology section.

## Finding 1 — Sign flips by setup: washouts pay pessimism, shallow tags pay agreement (forecast read)

### The plain-English version

Ask TimesFM, at the moment of entry, "where is this name's relative strength going over the next
20 sessions?" and sort each setup's entries by the answer. On deep washout entries, the names
the model is most pessimistic about pay best. On shallow pullback entries, the names it agrees
with pay best. Same model, same question, opposite sign — and the habitat decides which.

Leader-break U&R, downside q10 read, dose **0.71/0.36/0.28/0.11/−0.03R**, monotonic, shuffle
0.0%, n=6,730: this reproduces round 2 exactly and remains the cleanest single dose in the
series. The forecast-median read on the same entries doses 0.54/0.32/0.25/0.15/0.15R — same
direction, less separation, which is itself information: the downside tail of the fan carries
more sorting power at washout entries than the median does. Breakout52 forecast dose
**0.46/0.14/0.30/0.06/0.09R** (bottom 0.46R, top 0.085R, shuffle 2.5%, n=8,988) and its q10
dose 0.50/0.20/0.04/0.18/0.12R: pessimism pays at fresh 52-week highs too — the breakouts the
model thinks will fail are the ones that run. Rested-leg forecast dose
**0.55/0.00/0.54/0.38/0.07R** (bottom 0.55R, top 0.065R, shuffle 14%, n=4,947): same direction,
noisier shape, with a strong middle quintile — read it as "loved end is weak" more than "scared
end is magic". Then the flip. EMA21 U&R forecast dose climbs monotonically
**0.02/0.18/0.24/0.38/0.39R** (shuffle 6.0%, n=8,992): agreement pays. MA-tag forecast dose
**0.33/0.03/0.14/0.41/0.56R** (top 0.56R, shuffle 30%): agreement pays, with a soft second
quintile. Early-leader forecast dose is shapeless (0.63/0.59/1.01/0.47/0.88R, shuffle 57%) —
the monthly early list does not sort on entry pessimism, which fits its habitat: these are not
washouts, they are risers bought on a calendar, and other reads (ATR-fan width, Finding 6) sort
them instead.

The audit correction that matters for capture: **the flip is a forecast-median phenomenon, not a
universal pessimism phenomenon.** On the q10 read, EMA21 U&R doses 0.35/0.21/0.28/0.06/0.32R
(shuffle 82.5% — no sorting), and MA-tag q10 doses **0.61/0.25/0.10/0.14/0.36R**: the most-scared
fifth is still the best fifth, exactly as on washouts. So there are really two statements, both
useful, neither to be blurred into the other. Statement one: downside-tail pessimism (q10) pays
or is neutral everywhere it was measured — leader, breakout, rested, MA-tag — and never
significantly hurts. Statement two: median-forecast agreement pays specifically on the shallow
tag/reclaim habitats (EMA21 U&R, MA-tag) while median pessimism pays on washouts. A card that
labels each setup with "its sign" must therefore label the read too: fc-sign per setup, q10 as
the everywhere-lean-scared read. The original pitch's one-dial-two-directions framing survives,
but with the read named on the dial. Round 4 later found the same two-mode structure inside the
leader habitat itself, conditioned on green flags (3 greens pay pessimism 1.03→0.24R, 4 greens
pay agreement −0.29→+0.60R), which strengthens the interpretation that depth/quality of the
reclaim determines which mode you are in — the setup-level flip in round 3 and the
greens-level flip in round 4 are plausibly the same animal at different resolutions. Hypothesis,
labelled.

### Examples, names and dates

Tail monsters from the scared leader quintile, labelled as tail examples, verified row by row in
this audit: **RIOT entered 2020-11-02 at $3.29, +236.0R over 112 sessions**, q10 −0.282;
**AXTI 2025-12-01 at $10.79, +155.6R over 120 sessions** (the 120-session cap — it was still
running when the clock stopped it), q10 −0.329; **RKLB 2024-09-19 at $7.17, +89.3R, 103
sessions**; DDD 2021-01-04 +64.6R; BE 2025-07-18 +60.1R; TWST 2026-05-19 +52.3R; MRNA
2021-05-19 +48.9R. The model-loved quintile has monsters too — ENPH 2020-09-18 +33.0R, SMCI
2023-04-27 +28.8R, HOOD 2024-11-01 +20.0R — but fewer and smaller, and its typical trade is
worse in the specific way that matters: loved-end losers ARES 2021-12-28 −1.35R and CNC
2022-09-27 −1.34R are ordinary stop-outs, while the scared end's edge is that its winners are
enormous. Nobody is claiming the model "knew" RIOT would 70×. The claim is distributional: the
scared quintile contained a materially higher density of such outcomes (tail5 6.0% vs 1.3%,
tail10 3.6% vs 0.7%), sorted in advance by a read available at entry.

### Beyond R in this finding

Leader q10 quintiles, audit-recomputed: win rate rises as pessimism falls (23.7% → 37.6%) while
mean R collapses (0.71 → −0.03) — the classic tail-sorting signature. Average win falls
+6.13R → +1.25R across quintiles; average loss barely moves (−0.98R → −0.80R); median R is
negative everywhere (−1.05R scared, −0.34R loved — the loved end's typical trade is better, its
tail is worse). Capped at 10R, quintile means are −0.01/+0.02/+0.06/−0.01/−0.09R: essentially
all of the scared end's mean advantage lives above 10R, i.e. in the monsters. That is not a
weakness of the finding; it is the finding, stated honestly — if your process caps winners
early, this dial does nothing for you; if your process lets 50SMA exits run to 100R, it is the
whole game. Days held fall 10.1 → 3.4 sessions across quintiles (scared entries that work, work
long). Forward excess versus SPY at 20/60 sessions is slightly negative in every quintile
(−0.7%/−0.8% scared) — these entries do not beat SPY on a fixed calendar window; they pay
through the managed exit and the tail, another reason fixed-horizon excess alone would have
marked this alpha false-negative (owner rule 16 in action). Year by year, leader q10 bottom
quintile: 2019 +0.66R, 2020 +2.22R, 2021 +0.72R, 2022 −0.35R, 2023 −0.09R, 2024 +0.45R, 2025
+1.40R, 2026 −0.09R — strong in washout-and-recovery years, flat-to-negative in 2022/2023/2026;
the top quintile is never the best year slice. Concentration: top-10 trades are 85.2% of the
scared quintile's total R. Industry concentration is diffuse (Biotechnology 7.7% of scared
entries, Oil & Gas E&P 6.1%, Capital Markets 4.9%). For the flip habitats: EMA21 fc quintiles
win 19.8%→19.6% (flat), tail5 4.5%→5.0%, average win 4.20R→6.07R — agreement sorts winner
size, not win rate. MA-tag fc: win 15.9%→13.4%, tail5 5.6%→6.9%, average win 7.77R→11.16R.
Breakout fc: win 27.3%→16.9%, squat-3 rate 31.3%→47.1% (loved breakouts squat back under entry
far more often — early-path confirmation of the pessimism read), days held 24.4→15.1. Rested
fc: win 14.4%→10.8%, tail5 flat ~6%→5.2%, average win ~10R everywhere — the rested dose is
mostly win-rate and days-held sorting, the weakest of the five sign reads.

### Mechanism hypothesis (labelled) and capture

Hypothesis: the model, trained on generic series, reads a deep relative-strength washout as
"more downside coming" — it is gauging washout depth and capitulation completeness, which is
precisely what a U&R entry buys; the more complete the washout the model sees, the more
convexity the reclaim has. On a shallow tag, there is no washout to gauge; the series is a
healthy uptrend pausing at its EMA, and the model's median agreement instead gauges trend
health — continuation quality. Depth of pullback determines which gauge you are reading.
Capture: tonight's card sorts by setup first, then by that setup's fc sign, with q10 shown as
the everywhere read; size by dose rank within the 0.5% cap (Finding 8 puts account numbers on
the leader version). Weak spots: ema21/ma_tag/rested definitions are ours; MA-tag fc shuffle is
30% and rested fc 14% — those two flips are leads with the right shape, not settled dials;
stride-capped 9,000-entry samples for three setups. Next variations then and now: repo-exact
definitions (round 4 did leader/early/breakout/MA-tag), sign-by-washout-depth curve (round 4's
greens flip is a step), fc-versus-q10 read selection per habitat as its own dose.

## Finding 2 — Best trades work from the start, and day-3 triage is sharper than entry day

### The plain-English version

The top-trader saying — the best trades work immediately and never come back to your entry — is
literally in the data, with numbers big enough to run a ritual on. Among leader entries, compare
the 5R+ winners with the −0.9R-or-worse losers. Green on day +1: **88.3% versus 29.4%** (all
entries 50.3%). Squat back under the entry low within 3 days: **8.3% versus 82.8%** (all
53.3%); within 5 days 9.2% versus 88.6%. MAE over the first 5 days: −0.1R versus −2.9R (all
−1.9R). MFE over 5 days: +5.6R versus +1.8R. Revisit the entry price after first touching +1R:
37.9% versus 99.9% (all 83.9%) — losers that briefly touched +1R essentially always came back.
One number in the original table needs its definition attached or it misleads: days-to-+1R
averages 1.90 for winners and 1.77 for losers, which looks like losers get there faster — that
average is over trades that touched +1R at all, and most losers never did; conditional on
touching, the timing is similar, the touch rate is the separator. Loser anatomy beside it:
losers entered with lower RS rating (78.4 vs 81.9 for 5R+), lower peer RS (59.3 vs 62.6),
slightly lower corr60 (0.411 vs 0.433), similar breadth200 (0.517 vs 0.522), slightly lower
ATR% (6.0% vs 6.4%), tighter risk in ATR (0.62 vs 0.68), higher entry forecast (+0.009 vs
−0.006 — model-loved, again) and narrower fan (0.401 vs 0.425). None of those entry-state gaps
is huge alone; the early-path gaps are enormous. The trade tells you what it is within three
sessions. The question round 3 asked is whether re-asking the model after two or three sessions
of tape tells you sooner or better than price alone.

It does, and day 3 is the sharp one. Day+2 re-forecast (context through entry+2, forecast fc20)
dose **0.69/0.38/0.08/0.09/0.15R**, shuffle 0.5%, n=7,216. **Day+3 dose
0.86/0.29/0.05/0.06/0.12R**, shuffle 0.0%, n=7,211 — the scared quintile at day 3 is the
single best entry-adjacent slice in the round, better than entry-day q10 (0.71R) on a larger
sample. The shape is a cliff, not a staircase: Q1 is special, Q2 is decent, Q3–Q5 are all
mediocre (0.05–0.12R). Read as a lens, that says day-3 model pessimism identifies a distinct
animal — names that have had three sessions to prove themselves, where the model still expects
relative-strength downside, and which then run. Entry-day early-path reads point the same way:
early_min_q10 (minimum downside step in the first five forecast steps) doses
0.72/0.31/0.34/0.07/−0.02R, shuffle 0.0% — nearly as sharp as q10_20 itself; fc5 doses
0.48/0.25/0.42/0.13/0.15R. The model's near-term downside path, not just its 20-day endpoint,
carries the washout gauge.

### Beyond R in this finding

Day-3 quintiles audit-recomputed: win 29.2% (Q1) versus 32–38% elsewhere — again tail sorting,
not win sorting. Tail5 6.8% versus 1.7–4.1%; tail10 3.7% versus 0.8–2.1%; average win +5.21R
versus +1.53–2.47R; capped-at-10R mean +0.16R in Q1 versus −0.15 to +0.08R elsewhere — unlike
entry q10, day-3 Q1 keeps an edge even with monsters capped at 10R, because three sessions of
tape have already filtered some pure-luck tails. Days held 10.2 versus 4.1–6.7. Green day+1
52.2% in Q1 (highest), squat-3 52.6% (near lowest), MAE5 −1.75R (shallowest), MFE5 +2.46R
(highest) — the day-3 scared quintile is also the best early-path quintile on plain price
measures, which cuts both ways: it confirms the read, and it warns that part of the read is
price progress already visible. Era split: day-3 Q1 made +1.71R pre-2022 (n=509) and +0.39R
from 2022 (n=934) — still the best quintile in both halves, but the modern-era edge is thinner;
day-2 Q1 +1.42R/+0.29R likewise. Concentration: top-10 trades 64.0% of day-3 Q1 total R (RIOT
is in there — it was still scared-looking on day 3). Forward excess20 in Q1 is +0.1%, the only
non-negative quintile — day-3 sorting shows up even on a fixed calendar window, unlike entry
sorting.

### Mechanism hypothesis (labelled), capture, weak spots

Hypothesis: by day 3 the context series contains the reclaim's first evidence — whether the
bounce has follow-through volume/relative-strength shape or is already failing — and the model
reads that shape better than a green/red flag does; its continued pessimism after a working
reclaim marks the names where positioning is still washed out and convexity remains. Capture:
a day-2/day-3 triage ritual on open leader entries — re-forecast, then add or hold with
confidence at the scared end, cut faster or refuse adds at the loved end; the decision being
bought is confidence and speed, not a new entry signal. Weak spot, stated in the original and
confirmed here: day-2/3 reads partly encode price already moved (Q1's early-path stats prove
overlap), so the incremental value over a plain price-progress rule was not separated in round
3. Round 4 ran exactly that separation — price-progress buckets first, model read inside the
bucket — and the model still sorted inside buckets (best day-3 bucket q10 dose 5.17→1.63R,
tail5 22%→2.3%), so the ritual survived its hardest test. Next: add-on sizing rules at day 3,
day-3 read on other setups, triage at MA tests mid-trade.

## Finding 3 — Mid-trade width: stay in the monsters

### The plain-English version

You are already winning. The trade has touched +2R, or +5R. Should you trim, tighten, or let it
run? Round 3 re-forecast every leader entry at its first +2R touch (n=2,730) and first +5R
touch (n=1,499), context through the touch, and sorted what happened next — remaining R,
defined approximately as final r_50sma minus the multiple touched. The fan-width answer is the
cleanest management dial in the series. At +2R, remaining R by width dose
**−0.92/−0.88/−0.38/+0.22/+1.49R**, monotonic, shuffle 0.0%. At +5R,
**−3.36/−2.44/−2.63/−0.81/+1.17R**, shuffle 0.0% (one quintile step out of order, Q2/Q3).
Plain remaining-R means are −0.09R at +2R and −1.61R at +5R: the average winner gives back.
But the widest-fan fifth at +2R kept +1.49R more on average, and at +5R kept +1.17R more —
while the narrowest-fan fifth at +5R gave back 3.36R of the 5. When you are already winning
and the fan is wide, the trade still has room; don't sell the monster early. Narrow fan at +5R
is where give-back lives. The forecast read at the touch sorts too, in the scared direction:
at +2R, fc dose for remaining R is **+1.36/−0.62/−0.30/−0.65/−0.25R** (most-pessimistic keeps
+1.36R more; the original pitch quoted this as "model-loved gives back", which undersold that
Q1 is the whole story and Q2–Q5 are uniformly negative); at +5R fc dose
+0.12/−1.27/−2.26/−3.18/−1.48R, shuffle 11%. ATR-forecast at the touch does not sort remaining
R (+2R shuffle 17.5%, +5R shuffle 81%) — it is the relative-strength fan, not the volatility
fan, that carries the management read.

### Beyond R in this finding

Audit-recomputed by width quintile. At +2R: share finishing above +5R (tail5 of final R) rises
2.9% → 13.4% across width quintiles; tail10 1.3% → 7.7%; win rate on remaining R (finishing
above +2R) 14.5% → 27.7%; median remaining R is about −1.6 to −1.75R everywhere (most +2R
touches still give back most of it — the dial sorts the tail of winners, not the typical
outcome); days held 6.7 → 22.8 sessions; forward excess60 −2.2% → +9.7% — the wide-fan winners
genuinely outperform on a calendar window too. At +5R: tail5-of-final 2.7% → 15.0%, tail10
1.0% → 9.7%, remaining-win 8.0% → 27.7%, days held 9.6 → 30.8, excess60 +5.3% → +22.6%. The
fc-read quintiles show the same tail structure (at +2R, scared Q1 tail5 13.7% versus 4.2–5.3%
elsewhere). Capped remaining R (cap final at 10R) still climbs with width at both touches
(+2R: −1.05 → −0.16R; +5R: −3.55 → −1.40R) — the dial is not only monsters, though monsters
amplify it. Note the entry-week path columns (green/squat/MAE5) by mid-trade quintile describe
the trade's first week, not post-touch behaviour; they are near-flat across width quintiles,
which is useful: mid-trade width is not just re-labelling trades that started well.

### Mechanism hypothesis (labelled), capture, weak spots

Hypothesis: fan width at a profit touch measures how many distinct futures the pattern still
admits — a wide fan on a winner marks a name still in a dispersive, trending regime where the
50SMA exit has room to compound; a narrow fan marks a name whose move the model sees as
complete and mean-reverting, where the trailing exit mostly harvests give-back. With downside
already cushioned by open profit, dispersion is convexity you own. Capture: re-forecast open
winners at +2R/+5R touches and at MA tests; wide fan = let it run, consider add; narrow fan at
+5R = trim or tighten with a clear conscience. Winner management is where accounts are made,
and this is a measured dial for it rather than a feeling. Weak spots: remaining-R arithmetic is
approximate (final R minus multiple, ignoring that the touch price and the exit path interact;
round 4 recomputed exact remaining R from touch price and the +5R width dose became monotonic
−3.76→+0.22R on its repo-exact leader set — direction confirmed, levels shifted, as expected
when accounting gets exact); touch is defined on intraday high versus entry risk, so some
"+2R touches" were momentary; only leader entries were re-forecast mid-trade in round 3 (round
4 added rested/early habitats). Next: chandelier/21EMA exit interaction, add-at-+2R dose,
width dial at first MA test after +2R.

## Finding 4 — Market gate, bottom and top: 291 features, clean composite doses

### The plain-English version

Round 3 built the market-conditions panel the owner asked for: 291 daily features with formulas
saved in `feature_defs.json` — VIX/VIX3M/VIX9D/VVIX/SKEW levels, changes, percentiles and term
ratios; SPY/QQQ/TQQQ/IWM returns, extension versus SMAs, RSI5/14, drawdown from 252-day high,
and volume-ratio sweeps (mean volume over X days divided by mean volume over Y days for
X in 1,2,3,5,10 and Y in 10,20,50,100, plus volume ROC variants — the Xd/Yd sweeps the owner
specifically requested); breadth at 5/10/20/50/200 days with changes, advance fraction, new-high
and new-low fractions, NH−NL, up/down volume ratio, McClellan oscillator and sum, Stockbee 4%
up/down ratio and net, deep-washout percentage, median return, dispersion, median ATR%,
percent RSI5 above 70; credit and cross-asset ratios (HYG/LQD, HYG/IEF, TLT/IEF, IWM/SPY,
QQQ/SPY, GLD/UUP, TQQQ/QQQ log ratios and 21/63/126-day returns); rates (10Y, 10Y−3M curve);
and relative-strength returns for RSP, SMH, ARKK, FFTY, KRE, XLY/XLP, XLK/XLU, XBI, CPER/GLD,
BTC/QQQ. Every feature was dosed against forward SPY20 (daily rows, 2,388 usable), the top 30
by spread saved, a selection dosed through leader entries, and two hand-built composites —
bottom score and top score, ours, formulas below — dosed against forward SPY/QQQ and through
entries. Market series were also forecast with TimesFM at weekly origins.

The composites are the headline. **Bottom score** (rank-average of VIX, VIX/VIX3M ratio,
inverted breadth200, inverted breadth50, inverted SPY drawdown, new-low fraction, inverted
Stockbee net, inverted McClellan oscillator — high means washed out) doses against forward
SPY60 **2.3/2.6/2.7/4.1/5.1%**, monotonic; QQQ60 3.0/3.6/3.6/5.7/6.6%, monotonic; SPY20
1.2/0.7/0.5/1.5/1.8%. **Top score** (rank-average of breadth200, SPY versus SMA200, SPY RSI14,
new-high fraction, inverted VIX, QQQ versus SMA50, inverted dispersion — high means stretched
and calm) doses inversely: SPY60 **5.2/4.3/3.1/3.1/1.1%**, QQQ60 6.8→1.9% monotonic, SPY20
1.8→0.3%. Washed-out tape pays roughly double the forward 60-session return of stretched tape,
step by step. Through leader entries the picture is more nuanced and the audit states it
plainly: bottom score through entries doses 0.08/0.09/0.49/0.62/0.19R (peak in Q4, shuffle
56.5%) and top score through entries 0.05/0.69/0.38/0.25/0.10R (shuffle 82.5%) — the composites
sort index forward returns cleanly but do not sort leader-entry R cleanly, plausibly because
leader entries already condition on washout (a 15% break and reclaim), so market washout is
partly in the entry definition. Single features through entries sort better: **VIX dose
0.06/0.18/0.31/0.33/0.60R, monotonic**, shuffle 1.0%; VIX/VIX3M 0.11/0.27/0.20/0.39/0.50R;
VIX9D 0.01→0.48R; breadth50 0.05/0.61/0.28/0.11/0.42R (mid-dose peak 0.61R — some breadth,
not maximum breadth, is the sweet spot through entries); SPY 126-day return 0.15→0.67R at the
top quintile; BTC/QQQ 10-day 0.34→0.75R top. Fear at entry is fuel, measured through your own
entries, not just index returns.

The single-feature scan against forward SPY20 (top 30 in Appendix table F) is a lead list, not
a ranking to adopt: TQQQ/QQQ log ratio (dose 2.5%→0.1%), TQQQ/QQQ and TQQQ 126-day returns
(monotonic inverse), IWM volume ratios 10d/100d and 5d/100d (monotonic, 0.3%→2.4% — small-cap
volume awakening precedes index strength), HYG/LQD 126-day inverse, SPY 126-day inverse,
new-high fraction inverse, BTC/QQQ 10-day (0.7%→2.6%), VIX family top-quintile jumps
(1.0%→2.7%). With 291 features scanned, luck across features is real — but note the families
that recur (leverage-ratio exhaustion, small-cap volume, credit, fear level) are the families a
trader would nominate in advance, and several dose monotonically. Market TimesFM reads at
weekly origins (n=325 usable): breadth200 forecast dose versus forward SPY20
**−0.7/1.6/1.2/1.2/2.2%** and its fan width **−0.2/0.7/0.9/1.7/2.5% monotonic**, shuffle
0.0%; breadth50 width, median-ATR width, VIX-log width and VIX-ratio width all dose upward to
2.5–3.9% top quintile; NH−NL forecast monotonic −0.1→1.7%. The model on market series says:
when breadth is forecast to recover, and when the breadth/volatility fan is wide, forward index
returns are better. Width sorting forward returns at market level rhymes with width sorting
remaining R at trade level — dispersion as convexity, at two scales. Hypothesis, labelled.

### Beyond R, capture, weak spots

Beyond R here is forward index return itself (20/60 sessions, SPY and QQQ), tail5 through
entries (VIX quintiles' tail5 not saved in summary; bottom-score leader tail5
4.1/2.6/4.5/4.0/1.7% — the most washed-out quintile has the fattest tail but Q4 the best mean,
another cliff-versus-staircase shape), and the overlap warning: daily forward windows overlap,
so 2,388 rows contain perhaps 40 independent 60-session blocks; shapes and spreads are the
evidence, shuffle 0.0% on market rows is flattering and this document does not lean on it.
Capture: a tonight-level gate dial — size up in washed-out tape (high bottom score, high VIX),
ease off in top-score tape, time early-leader basket entries by bottom score; the dial adjusts
size within caps, it does not veto entries (no cutoffs, no bans). Weak spots: composites are
our first draft with hand-chosen parts and equal rank weights; feature scan luck; through-entry
composite doses are weak (stated above, not hidden); yfinance extra tickers are a second data
source beside bars10y. Round 4 expanded to 322 features, added canary/leader-health features,
and found the gate sorting through repo-exact setups (VIX sorts early PDH entries
0.50→1.53R monotonic; washout-on early entries +1.22R versus off +0.41R) — the gate got
stronger when the habitats got exact. Next: feature-family stacks with leave-one-family-out,
bottom/top through early-leader basket entries specifically, multivariate bottom/top panels
with leader-canary rows.

## Finding 5 — Counterfactual SPY elasticity: scenario sensitivity is alpha

### The plain-English version

TimesFM accepts past-future covariates: series whose future you specify. Round 3 used that to
ask a question no plain feature can ask. Take a leader entry (every third entry, n=1,500),
target its logRS, and give the model logSPY as a covariate with three scripted futures over 20
sessions: flat, +5% linear, −10% linear. Mean forecasts respond sensibly (calm +0.020, up
+0.043, down −0.020 in logRS units — the covariate is being read). **Elasticity** is the
up-scenario forecast minus the down-scenario forecast: how much this name's relative-strength
outlook moves when you scenario the market. Elasticity dose
**−0.005/0.41/0.36/0.30/1.10R**, shuffle 0.0%. The most scenario-sensitive fifth made +1.10R;
the least sensitive made nothing. Plain English: names whose RS forecast *responds* to the
market scenario carry the tail — coiled beta to a tape turn, measurable before the turn, from
the shape of the name's own history rather than from a regression beta. The scenario doses
themselves are instructive: down-scenario forecast dose 0.91/0.64/0.48/−0.01/0.14R (names the
model thinks hold RS even if SPY falls 10% — or rather, names it is most pessimistic about in
the down scenario, pay best; the scared sign again), calm dose shapeless
(0.49/0.91/0.21/0.34/0.21R, shuffle 48%), up dose shapeless (shuffle 83%). Elasticity, the
difference, sorts where neither level does cleanly. That is a genuinely new measurement
surface: not "what will happen" but "what is this name sensitive to".

### Examples and beyond R

Top-elasticity examples include losers — the original pitch named CVNA 2023-07-21 −1.1R, and
the audit confirms the dose-not-destiny character: elasticity Q5 win rate 37.7% (not the best;
Q3 is 40.7%), median −0.51R, tail5 5.7% (best), tail10 4.0% (best by 2×), average win +4.37R
(best), capped-at-10R mean +0.28R (best, and positive — elasticity sorting survives capping
better than entry q10 does), days held 9.5 (longest), MAE5 −1.52R (shallowest), squat-3 46.3%
(lowest). Q1 (insensitive names): tail5 2.0%, average win +1.55R, excess20 −2.1%. The
elasticity dial sorts tail density, winner size, early-path quality and holding duration
together. Forward excess60 is negative in all quintiles (−1.4% Q5) — again, managed-R tail
alpha, not calendar-window alpha.

### Mechanism hypothesis (labelled), capture, weak spots

Hypothesis: elasticity identifies names whose relative strength is levered to market direction
through positioning and sponsorship — when the tape turns, these are the names flows chase
first; the model infers that coupling from the joint shape of name and index history in a way a
static beta does not. Capture: elasticity rank on tonight's card; scenario the tape you
actually expect (the covariate future is yours to script — V-recovery, grind-down, chop);
combine with the gate dial (Finding 4): high-elasticity names sized up when bottom score says
washout, lightened when top score says stretch. Weak spots: n=1,500 subset, one scenario shape
(linear +5%/−10% — asymmetric by design, so elasticity mixes upside and downside sensitivity),
leader habitat only. Round 4 tested scenario shapes and found plain elasticity faded on its
repo-exact set while a chop-drift variant (forecast under a chopping, drifting market) dosed
monotonically −0.16→0.65R — the counterfactual surface is real, the exact script matters, and
that is a variation axis, not a refutation. Next: scenario-shape family, elasticity × greens,
elasticity on breakout/early habitats, downside-only versus upside-only sensitivity split.

## Finding 6 — Width versus volatility, honestly: partly costume, partly information

### The plain-English version

The owner demanded this separation explicitly: wide fan is not proven good in general and may
proxy spot volatility, beta or leverage. Round 3 ran it. Leader fan width correlates **0.744**
with spot ATR%. Width divided by ATR% doses flat (0.20/0.19/0.47/0.37/0.19R, shuffle 94%).
Spot ATR% itself doses 0.11/0.20/0.19/0.33/0.55R (shuffle 2.0%) — volatile leader entries pay
better, full stop, and much of width's 0.08→0.64R dose is that fact wearing a model costume.
But not all of it. Inside ATR% quartiles, width dose spreads are: quartile 1 (calmest)
+0.07R flat; quartile 2 **−0.01/0.12/0.10/0.37/0.61R, spread +0.62R**, shuffle 4.0%; quartile 3
spread +0.48R with a strong second quintile; quartile 4 (wildest) noisy with a 1.55R
mid-dose. In the middle volatility habitats, width still sorts after volatility is held roughly
constant. Across all setups pooled (n=40,919), width doses 0.22/0.20/0.24/0.21/0.58R with
corr(width, ATR%) 0.538 and width/ATR flat — pooled width is mostly a top-quintile effect.
And the cleaner instrument: **ATR-fan width** — forecast the logATR% series itself and take its
fan width — tops at **early leaders 1.72R** (dose 0.37/0.55/0.05/0.88/1.72R, shuffle 0.5%),
rested leg 0.94R (shuffle 0.0%), MA-tag 0.66R (shuffle 0.0%), breakout 0.53R (shuffle 1.0%),
while on leader entries ATR-fan width is flat (shuffle 95.5%) and ATR-expansion forecast
(logatr fc20) doses −0.03/0.36/0.08/0.33/0.69R. So: no, not "just buy volatile names" — and
not pure information either. Width is a volatility-loaded read whose residual sorting is real
in mid-ATR habitats and whose ATR-series cousin is the sharper tool on early/rested/tag
habitats.

### Beyond R, capture, weak spots

Early-leader ATR-fan width quintiles audit-recomputed: win 13.8%→19.6%, tail5 6.6%→10.5%,
tail10 4.0%→6.6%, average win 9.32R→13.13R, capped-at-10R mean −0.16R→+0.32R (survives
capping), days held 12.3→16.1, MAE5 −2.60R→−2.21R, squat-3 62.6%→56.5%, excess60 −0.4%→+0.8%.
Leader width quintiles: win falls 36.7%→24.8% as mean rises — tail sorting again. Capture:
read width inside ATR context (the card shows width percentile and ATR% side by side; the
tonight prototype does exactly this), prefer ATR-fan reads on early/rested/tag lists, and never
present width alone as a quality score. Weak spots: beta and leverage separation not done in
round 3 (leveraged ETFs in universe could inflate width doses — round 4 residualised width on
ATR%/beta and found early-habitat residual width still sorts +0.83/+0.73R while breakout
residual width is costume, −0.32R — habitat matters again); within-quartile doses still mix
ATR variation inside the quartile. Next: width residualised on ATR% and beta as a standard
card column, leveraged-ETF exclusion check, width × elasticity interaction.

## Finding 7 — LOCO feature rows: the logRS row is load-bearing

### The plain-English version

Multivariate TimesFM takes a stack of feature rows as the prompt. Round 3 built an 8-channel
stack for leader entries (every fourth entry, n=1,600): [logRS, RS rating/100, corr60,
extension versus SMA50 in ATR units clipped, relative volume, breadth200, peer rating/100,
vars126], 128-session context, first variate read. Full-stack forecast dose
**1.04/−0.08/0.24/−0.08/0.26R** — the scared quintile at 1.04R is the best entry-day slice in
the round, better than univariate q10's 0.71R, on a subset. Then leave-one-channel-out: drop
logRS and the shape is destroyed (**0.04/1.04/0.18/0.07/0.04R**, shuffle 98.5% — the best
quintile becomes the second, sorting gone); drop any other single channel and the bottom
quintile stays 0.74–1.05R (drop corr60: 1.05R; drop breadth200: 0.99R; drop vars126: 0.98R;
drop relvol: 0.98R; drop rating: 0.93R, n=1,629; drop ext50: 0.80R; drop peer: 0.74R,
n=1,731 — sample sizes vary because dropping a row with missing values admits more entries, an
audit footnote the original table did not state). Adding two extra rows (ind_first proxy,
above-200 flag; 10 channels) keeps the shape: bottom 1.00R. Plain English: the relative-
strength series itself is the load-bearing row; your feature library as extra rows seasons the
read and may lift the scared slice, but no single seasoning row is required, and without logRS
the stack is reading everything except the thing that matters.

### Beyond R, capture, weak spots

Full-stack Q1 audit-recomputed: win 35.0%, tail5 5.3%, tail10 2.5%, average win +4.68R,
capped-at-10R +0.18R, days held 9.0, green day+1 55.9% — a broader-based slice than univariate
scared (win 23.7%), suggesting the stack's scared quintile mixes washout convexity with
feature-confirmed quality. Shuffle shares on LOCO doses are 16–47% except drop-logRS at 98.5%:
the subset is small (320 per quintile) and the dose shape is cliff-like, so shuffle — a
spread-based judge — understates the Q1 effect; tail and capped-R say the slice is real, size
says hold it as a lead. Capture: keep the logRS row always; treat other rows as seasoning to
explore (green-component rows, leader-health row), not requirements; if compute is scarce,
univariate logRS is the last thing to cut. Weak spots: one subset, one context length (128),
first-variate read only — the other variates' forecasts were computed and discarded, a free
variation. Round 4 compared logRS alone versus stacks head-to-head and found logRS128 forecast
spread (−0.90R) beats stacks, stacks adding width only — so the stack's 1.04R here should be
read as "promising slice, subset, habitat-specific", with round 4's cleaner comparison
tempering it. Next: channel pairs, reading non-first variates, green-component and
leader-health rows, stack on early habitat.

## Finding 8 — Sizing tiers account simulation: dose-tiered risk buys MAR at shallower drawdown

### The plain-English version

Sorting is only alpha if sizing converts it. Round 3 simulated a leader-entry account:
chronological entries with forecasts (n=6,730 candidates), maximum 20 concurrent positions,
risk per trade tiered by dose rank between 0.1% and 0.5% of equity, never above cap; equity
compounds trade by trade. Flat 0.25% risk: MAR 0.96, max drawdown −51.6%, CAGR 49.5%, 4,784
trades taken. Pessimism-tiered (more risk to scared entries): MAR **1.26** (gentle tiers,
maxDD −51.0%) to **1.36** (steep tiers, maxDD −58.7%). Width-tiered: MAR 1.18–1.27, maxDD
−49.9%/−58.1%. Flat 0.5%: MAR 1.38 but maxDD −76.9%. Plain English: tiering by dose buys most
of flat-0.5%'s return-per-drawdown at materially shallower drawdown — decision-quality alpha,
the conversion of Finding 1's sorting into account terms. Tail accounting: 142 of the taken
trades reached 5R+ under every variant (concurrency cap binds identically); flat 0.5% has all
142 at full size, tiered variants only 2–4 at the 0.5% cap — tiering's MAR comes from weighting
the broad middle correctly, not from maxing the monsters, which also means steeper tiers or a
higher cap for top-dose trades is unexplored headroom, stated as a variation not a
recommendation.

### Approximations, stated in full (audit)

The original README said "approx, documented"; this audit lists every approximation found in
`analyze_round3.py`. (1) Exit-date concurrency approximated as entry date plus
r_50sma_days×1.4 calendar days. (2) Equity compounds sequentially per taken trade — concurrent
positions do not share capital in the simulation; it is a compounding ladder, not a portfolio
accounting. (3) No position-size dollar cap modelling (a 25% cap is mentioned in a code comment
and not implemented). (4) **Dose ranks computed over the full sample** — tier assignment for a
2019 trade used the read distribution of 2019–2026; a live version must rank against trailing
history only. This is the approximation most likely to flatter tiering, and the original README
did not state it; it is corrected here and in the registers. (5) CAGR annualised over entry-date
span; final equities ($2.19M flat-0.25 to $25.3M flat-0.5 from $100k) are simulation artefacts
of compounding uncapped tail R at fixed risk fractions — read MAR and drawdown comparisons,
not levels. Round 4 re-ran sizing repo-exact with trailing ranks: leader width-tier MAR 1.31
versus flat 1.05 — the tiering conclusion survived exact accounting. Capture: dose-ranked
sizing inside the existing 0.5% cap, trailing-rank implementation, steepness as an owner dial.
Next: fewer-trades variants (does tiering plus a smaller list beat tiering alone), tiering on
day-3 read for adds, gate-conditioned tier steepness.

## Finding 9 — Quieter threads, pitched as leads: surprise, group top-down, embeddings, tonight card

**Surprise scanner.** Monthly origins, top-200 dollar-volume names, logRS forecast; surprise =
actual 20-session RS change minus forecast. Dose versus forward excess (sessions 21–60):
−1.7/−1.7/−1.5/−0.3/−2.3%, shuffle 32%, n=7,800; outside-the-fan names (actual beyond
q10/q90) forward −1.31% versus inside −1.55%. Flat-ish, reported as flat: fan breaks on a
calendar scan do not sort forward excess in this formulation. It stays on the menu as an
attention/early-warning surface (fan break plus setup tag, not fan break alone), not as a
return dial. Round 4's surprise work was likewise quiet — two rounds of flat is information
about the formulation, not a ban on the idea (owner rule: never ban; vary the formulation).

**Group top-down.** Industry-group RS forecasts from round 2, merged as-of onto leader entries
by industry. In `summary3.json` this block is an error string — the merge failed on dtype in
`analyze_round3.py` and the summary preserved the exception verbatim (Appendix table G) — a
small persistence virtue: the failure is in the record, not smoothed. The corrected merge
(recomputed in this audit, n=5,741 entries with a prior group read): group forecast dose
**0.28/0.38/0.16/0.33/0.13R**, shuffle would be high — flat through entries; trailing group
RS63 dose **0.22/0.06/0.15/0.15/0.70R** — climbs to 0.70R at the top. Sign differs list-level
versus through-entries: at monthly list level (round 2) group forecast IC was +0.039 while
trailing group RS inverted; through leader entries, trailing group strength pays and group
forecast is flat. A variation to explore — habitat determines sign, the round's recurring
lesson — not a verdict on either read. Beyond R: trailing-group top quintile tail5 4.0%,
average win +3.84R, days held 7.9, MAE5 shallowest (−1.70R); group-forecast quintiles show no
tail sorting (tail5 4.4%→2.0% falling).

**Embeddings, LoRA, hourly, earnings.** The forecaster exposes `.model` (a `TimesFM3Torch`
module) — internal representations exist to probe; round 3 documented the access path and did
not force it. Round 4 probed embeddings (twins spread 0.65R, n=416) and smoke-tested hourly
bars and earnings covariates at small n. LoRA needs were documented (training loop on
leader/group/breadth series, adapter config, eval through entries) and remain a sketch;
licence care applies (below). Documenting needs without running them was the right call in a
round already carrying 177k forecasts; the menu keeps them ranked by trader-logic × cheapness.

**Tonight's-list card prototype (worked example, 2026-12-18 last bar).** 275 candidates
(RS rating at least 80, liquid, tagged with setups or early-leader pool) with logRS/logATR/
relvol reads, percentiles, mode label (snapback-watch versus continuation-watch), industry, RS
rating, stop reference, breadth200 context (0.426 that day — a washed-out tape reading, gate
dial would say size up). Top of card by pessimism×width: **AMD** (Semiconductors, early pool,
rating 90.9, pessimism percentile 0.996, snapback-watch), **FEIM** (Communication Equipment,
breakout today, rating 96.5, 0.993, continuation-watch), **SMMT** (Biotechnology, leader-break
today, rating 94.3, 0.989), **MOD** (Building Products, 0.985), **LSCC** (Semiconductors,
breakout today, width percentile 1.000, 0.982). Mock/example only, nothing wired, not advice —
its value is showing the decision surface: one ranked list, setup tag and sign labelled, dose
percentiles visible, stop reference attached. The first tonight attempt produced a 1-byte
`tonight.csv` (candidates query returned zero rows in the main job); the rerun
(`run_tonight_vm.py`, 27 seconds) produced `tonight2.csv` and the card — both artefacts frozen,
failure included, because persistence means the record shows how the card actually got made.

## Corrections owned — what round 3 got wrong or imprecise, in the open

1. **"Sign flips by setup" needs the read named.** Clean on fc20; on q10, EMA21 shows no
   sorting (shuffle 82.5%) and MA-tag's scared fifth is still best (0.61R). The pitch's
   one-dial framing is corrected in Finding 1 and the registers: fc-sign per setup, q10
   lean-scared everywhere measured.
2. **Sizing tiers used full-sample dose ranks.** Tier assignment saw the future read
   distribution. Corrected disclosure in Finding 8; round 4's trailing-rank rerun (MAR 1.31 vs
   flat 1.05) is the trustworthy version of the claim.
3. **Group top-down in `summary3.json` is an error string**, not a table. Corrected merge
   recomputed in this audit (Finding 9): group fc flat 0.28→0.13R, trailing group RS climbs
   to 0.70R, n=5,741. The README's corrected numbers (0.28/0.38/0.16/0.33/0.13 and 0.70 top)
   verify exactly.
4. **Forecast-subset n's were easy to misread as full-list n's.** Leader doses are n=6,730
   (day-2/3: 7,216/7,211), not 7,224; setup-ledger rows 284/291 said ~1,445 per quintile
   where q10 quintiles are 1,346 and day-3 quintiles 1,443 — registers corrected in this
   commit. LOCO drop-peer (1,731) and drop-rating (1,629) n's exceed the full-stack 1,600
   because dropping a missing-value row admits entries; unstated originally, stated now.
5. **Mid-trade fc read was undersold.** "+2R most-pessimistic keeps +1.36R more" is a Q1
   cliff (1.36/−0.62/−0.30/−0.65/−0.25R), not a staircase; Finding 3 states the shape.
6. **Market composite through-entry weakness was in the tables but not the pitch.** Bottom/top
   scores sort index forward returns monotonically; through leader entries they do not sort
   (shuffle 56.5%/82.5%). Finding 4 states both. Shuffle shares on overlapping daily forward
   windows flatter separation throughout the market section.
7. **Days-to-+1R loser/winner comparison** (1.77 vs 1.90) is conditional on touching +1R;
   unconditional touch rate is the separator. Finding 2 attaches the definition.
8. **CU was an estimate, labelled estimate** (~0.5–0.7 CU; balance endpoint not exposed by the
   CLI that run). It remains an estimate in this document; elapsed T4 time (~35 min including
   setup/download, main job 1,361s + tonight 27s on VM) is the measured fact.
9. **Setup definitions ema21_ur/ma_tag21/rested_leg_proxy are Muse's**, documented exactly,
   not repo-exact — the round's stated weak spot, carried on every affected finding. Rested
   is a proxy by name. Early-leader is a monthly list construction, not a traded entry rule.
10. **Tonight card mode labels** (snapback-watch/continuation-watch) are prototype labelling
    from the card script, not validated modes; the card is a worked example, not advice, and
    its top-5 ordering is pessimism×width percentile arithmetic, not a tested ranking.

No headline number in the README failed verification against `summary3.json`: plain baselines,
leader q10 dose, breakout/rested/ema21/ma_tag fc doses, day-2/3 doses, mid-trade width doses,
bottom/top SPY60/QQQ60 doses, VIX gate dose, elasticity dose and shuffle, width corr 0.744 and
within-bucket spreads, LOCO bottoms, sizing MAR/DD, surprise means, tonight top-5 and
percentiles, check figures (41,452 setups; 177,213 forecasts; 291 features; 275 tonight
candidates on 2026-12-18) all re-read or recomputed exact. The corrections are about framing,
conditioning and disclosure — which, for decision alpha, are part of the number.

## Coverage check — every idea on the table in round 3, where it landed

The AGY brainstorm menu (owner-liked, wide fan) and where each item landed. Market-conditions
gate 100+ features: **ran, 291 features**, Finding 4. Market bottom/top indicators:
**ran**, composites + market TimesFM panels, Finding 4. Loser anatomy / early path / day-2/3
re-forecast: **ran**, Finding 2. Other setups ported (21EMA U&R, breakout, rested, early
basket, MA-tag): **ran**, Finding 1, definitions ours where noted. Mid-trade re-forecast at
+2R/+5R: **ran**, Finding 3 (MA-test touches not run). Input upgrades: LOCO **ran** (Finding
7); counterfactual SPY covariates **ran** (Finding 5); ind_first/above200 extra rows **ran**;
green-component/leader-health rows **not run**; earnings covariates **documented, not run**;
hourly **documented, not run**. Group top-down: **ran, merge bug, corrected in audit**
(Finding 9). Washout multivariate panel: **ran** (mkt_washout_mv, quiet: fc dose shuffle
81.5%, width dose 1.1%→1.9%). Forecast-surprise scanner: **ran, flat** (Finding 9).
Width-versus-vol separation: **ran**, Finding 6 (beta/leverage leg deferred to round 4).
Sizing tiers: **ran**, Finding 8. Embeddings/LoRA feasibility: **access path documented**
(`.model` = TimesFM3Torch), probe deferred to round 4. Tonight card: **ran**, 275 candidates.
AGY creative families beyond the menu (leader-canary features, family stacks) were carried into
round 4's 322-feature gate. Nothing on the menu was silently dropped; deferrals are named with
their round-4 outcomes in the menu section.

## Methodology — cold replication

**Data.** (1) bars10y: `https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/research-data/bars10y/`
parts part-00..02 + SHA256SUMS, sha256 printed in run log; Yahoo chart JSON per ticker,
adjusted close, high/low scaled by adj/close ratio, raw close×volume = dollar volume.
Universe: files with at least 400 bars aligned to SPY timestamps, SPY/QQQ excluded from the
stock universe → 2,192 names, 2016-12-19→2026-12-18, survivorship = today's names, stated
once and applicable everywhere. (2) Industry map:
`.../claude/elegant-babbage-hlxnfy/data/themes/industry_members.json` (144 industries, 2,084
mapped). (3) yfinance on VM, Adj Close + Volume, tickers ^VIX ^VIX3M QQQ TQQQ HYG LQD TLT IEF
UUP GLD IWM DIA ^TNX ^IRX SQQQ SPXL ^VIX9D ^VVIX ^SKEW RSP SMH ARKK FFTY KRE XLY XLP XLK XLU
XBI SOXL CPER BTC-USD, 2016-12-01→2026-12-31, reindexed to SPY dates (finite counts in
`meta3.json`: all 2,514 except ^VVIX 2,506, ^SKEW 2,461). Data fetched **on VM only**; small
scripts up, small results down, no credentials on VM.

**Derived series (exact).** logRS = log(adj close) − log(SPY adj close). ATR14 = 14-day rolling
mean true range (min_periods convention in `roll()`/`rolls()` in `run_round3_vm.py`);
atrpct = ATR14/close; logatr = log(max(atrpct,1e-5)). relvol = log(max(vol,1)/max(vol50,1)),
vol50 = 50-day mean volume. RS score = (2·Δ63 + Δ126 + Δ189 + Δ252 log close)/5; RS rating =
daily cross-sectional percentile×99 from session 260. corr60 = 60-day rolling Pearson of stock
versus SPY log returns (cumsum method, NaN→0). breadthK = fraction close above SMAK. ext50 =
clip((close−SMA50)/ATR14, −10, 10)/5. vars126 = 126-day mean of [stock ret/atrpct > SPY
ret/SPY atrpct]. peer_rating = industry median RS rating. Market features: every formula in
`feature_defs.json` (291 features; generation code in the market-panel section of
`run_round3_vm.py`; volume ratios = mean vol a-day / mean vol b-day for a in {1,2,3,5,10},
b in {10,20,50,100}, a<b, plus ROC variants). Bottom/top composite parts are listed in
Finding 4; rank01 is full-sample percentile rank — composites are descriptive sorts, and a
live version must rank trailing, same disclosure as sizing.

**Setups, exits, path columns.** As in "The setups every finding stands on" above; liquid =
20-day mean dollar volume at least $20M; entry = close; stop = entry low − 0.1·ATR14;
slippage 0.04·ATR round trip in R; exits: first low at/below stop → stop, else close below
50SMA (r_50sma, max 120 sessions) / close below 21EMA (r_21ema) / 60-session time (r_60d).
Early path: mae/mfe 5-day in R, green_d1, squat3/5 (min low next 3/5 sessions below entry
low), days_to_1/2/5R (first high at/above entry+multiple·risk before stop, within 120
sessions), revisit entry after +1R (min low after touch at/below entry, to +60 sessions),
fwd_excess20/60 versus SPY.

**Model jobs (177,213 forecasts, reconciled by kind).** Checkpoint
`google/timesfm-3.0-pytorch`, `TimesFM3Evaluator`, per_core_batch_size=64, device=cuda,
horizon=20, return_quantiles=True, make_positive=False, symmetric averaging default. Reads
saved per job as defined in How to read. Jobs: per-setup entry logrs256 (40,919), logatr128
(40,958), relvol128 (40,958); leader day+2 (7,216) and day+3 (7,211) logrs256; leader
mid-trade first +2R (2,730×2 series) and +5R (1,499×2) logrs256+logatr128; market weekly
origins every 5 sessions from 2020, nine series (breadth200/50, log VIX, VIX/VIX3M, QQQ
extension, SPY relvol, NH−NL, median ATR%, washout multivariate stack
[breadth200, breadth50, logVIX, QQQ/SMA200−1]) 337 each; surprise monthly 42-session origins,
top-200 dollar volume (7,800); LOCO leader every-4th entry 8-channel stack 128 context, full
+ leave-one-out + extra 10-channel (1,600–1,731 each); counterfactual leader every-3rd
(n=1,500) target logRS128, past-future covariate logSPY with future drift 0 / +5% / −10%
linear over 20 sessions (1,500×3). Multivariate batches grouped by context×channels; first
variate read. Tonight job: last bar date, liquid rating≥80 tagged candidates,
logrs256/logatr128/relvol128 reads (`run_tonight_vm.py`). Batch timings in `meta3.json` log:
univariate 128-context 86,145 jobs in 349s; 256-context 70,071 in 474s; multivariate 7-channel
12,960 in 298s; model load 106s; main job elapsed 1,361.4s.

**Analysis.** `analyze_round3.py`: dose = quintile means, shuffle share from 200 permutations
(seed 7), monotonic flag, tail5 share; sizing sim and composites as described; known bug:
group_topdown merge failed on dtype, error string preserved in `summary3.json`, corrected
merge-asof in this audit. `summary3.json` + `analysis-output.txt` hold the original tables;
Appendix tables A–H reproduce them and the audit recomputations are in the findings.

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
Or skip the VM entirely: every raw table is frozen on `research-data` `timesfm/round3/` with
hashes, so analysis reruns byte-for-byte from the frozen artefacts. Licence footnote: TimesFM
3.0 weights are non-commercial/non-production; live use would distil into native features or
run under a licence check (BigQuery `AI.FORECAST` is the other named path). Nothing wired into
app/scans/alerts.

**AGY and CU log.** Brainstorm `gemini-4-neon-xhigh` (prompt/output saved verbatim; first
attempt auto-denied for tool permission, rerun text-only plan mode — both noted in README),
pitch `gemini-4-neon-high` (text-only instruction inside prompt). Quota: before brainstorm
weekly 99% / 5-hour 97% remaining; after brainstorm 98% / 94%; after pitch 97% / 93%; final
check **96% weekly / 93% 5-hour remaining** (weekly resets 2027-01-02). AGY creative output
strong both rounds; no by-the-book framing to set aside. Compute: one Colab T4 session
`timesfm3`, main job 1,361s on VM + tonight job 27s, ~35 min total T4 including
setup/download, session stopped and verified no active sessions. CU: balance endpoint not
exposed by CLI this run; comparable to round 2's measured 0.52 CU session — **~0.5–0.7 CU,
labelled estimate, not a read.**

## Where each finding goes

Nothing in round 3 was wired to a trading screen; each finding below was carried into round 4
or a sprint task so it is tracked, not buried. Raw evidence for every row is frozen on
`research-data` `timesfm/round3/` (round-4 freeze: `timesfm/round4/`).

| Finding | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Sign flips by setup, fc read (Finding 1) | leader q10 0.71→−0.03R vs plain +0.275R; ema21 fc 0.02→0.39R; ma_tag fc 0.33→0.56R | leader monotonic + shuffle 0.0 passed; q10 flip failed on ma_tag, corrected; definitions ours, stated | sprint TIMESFM-CARD; ledger 283–297 | 2026-12-27 pitch + deep dive |
| Day-2/3 triage (Finding 2) | day-3 Q1 +0.86R vs entry q10 +0.71R | shuffle 0.0 passed; price-progress separation not run in round 3 (round 4 passed) | sprint TIMESFM-DAY3; ledger 291 | 2026-12-27 pitch + deep dive |
| Mid-trade width +2R/+5R (Finding 3) | remaining R −0.92→+1.49R / −3.36→+1.17R vs means −0.09/−1.61R | shuffle 0.0 passed; remaining-R approx, exact in round 4 | sprint TIMESFM-MIDTRADE | 2026-12-27 pitch + deep dive |
| Market gate/bottom/top, 291 features (Finding 4) | bottom SPY60 2.3→5.1%; VIX through entries 0.06→0.60R | index doses monotonic passed; composite through entries failed, stated; overlap flatters shuffle | sprint TIMESFM-MARKET-GATE | 2026-12-27 pitch + deep dive |
| Counterfactual elasticity (Finding 5) | top quintile +1.10R vs plain +0.275R | shuffle 0.0 passed; one scenario shape, subset n=1,500 stated | sprint TIMESFM-CARD; ledger 292 | 2026-12-27 pitch + deep dive |
| Width vs vol / ATR-fan (Finding 6) | width corr 0.744 ATR%; early ATR-fan top 1.72R vs plain +0.714R | width/ATR flat failed as pure information, reported; beta separation round 4 | sprint TIMESFM-CARD; ledger 297 | 2026-12-27 pitch + deep dive |
| LOCO logRS load-bearing (Finding 7) | full-stack Q1 1.04R; drop logRS Q1 0.04R | subset n=1,600, shuffle 16–47% stated; round-4 stacks tempered | doc only, channel pairs open | 2026-12-27 pitch + deep dive |
| Sizing tiers (Finding 8) | tiered MAR 1.26–1.36 vs flat 0.96 | full-sample ranks failed disclosure, corrected; round-4 trailing-rank MAR 1.31 vs 1.05 | sprint TIMESFM-SIZING | 2026-12-27 pitch + deep dive |
| Surprise / group / tonight card (Finding 9) | surprise flat; group fc flat, trailing RS top 0.70R; card 275 names | group merge bug preserved + corrected; card example only | sprint TIMESFM-DAILY-RUN | 2026-12-27 pitch + deep dive |

## The menu as it stood, and what actually happened in round 4

The numbered menu pitched after round 3 (description, for, against, potential alpha), with the
round-4 outcome appended — because a menu is a promise and this series keeps receipts.

1. **Repo-exact setups + sign-by-depth.** For: definitions ours; exact entries make it
   tradeable truth. Against: plumbing time. Alpha: sign dial you can trust nightly.
   *Round 4: done — leader15/early/breakout/MA-tag repo-exact; sign flip reappeared conditioned
   on greens (3g pessimism, 4g agreement).*
2. **Day-2/3 add/cut vs price-progress controls.** For: triage is the sharpest read; must
   separate model from plain progress. Against: overlap. Alpha: add/cut confidence, weak-tail
   removal early. *Round 4: done — model sorts inside progress buckets.*
3. **Exact remaining-R mid-trade + chandelier exits.** For: +1.49/+1.17R reads deserve exact
   accounting. Against: path dependence. Alpha: winner management, give-back reduction.
   *Round 4: done — +5R width monotonic −3.76→+0.22R exact; 120d/chandelier beat 50SMA,
   21EMA exit is a leak.*
4. **Market family stacks + leader-canary + bottom/top through early basket.** For: 291
   features barely stacked. Against: luck across features. Alpha: market dial + basket timing.
   *Round 4: largely done — 322 features, canary, gate through setups sorts.*
5. **Counterfactual scenario shapes × greens × setups.** For: elasticity +1.10R from one
   shape. Against: subset size. Alpha: scenario-conditional sizing. *Round 4: done — plain
   elasticity faded, chop-drift monotonic −0.16→0.65R.*
6. **Beta/leverage width separation.** For: answers the costume question cleanly. Against: may
   shrink the width claim. Alpha: honest width dial. *Round 4: done — early residual width
   sorts, breakout residual is costume.*
7. **Channel pairs + green-component/leader-health rows.** For: LOCO showed seasoning matters.
   Against: combinatorics. Alpha: better prompt, better reads. *Round 4: channels compared —
   logRS alone beats stacks; pairs/green rows still open.*
8. **Embeddings probe via `.model`.** For: representation features could stack with hand
   features. Against: API unknown. Alpha: new feature family. *Round 4: done — twins spread
   0.65R (n=416).*
9. **LoRA sketch.** For: adapt to leader/breadth/group series. Against: training data and
   licence care. Alpha: domain-tuned reads. *Still open — needs owner call on licence route.*
10. **Hourly bars + earnings covariates.** For: entry timing + known-future events. Against:
    data plumbing. Alpha: intraday entry quality. *Round 4: smoke tests at small n, honestly
    labelled; full run still open.*
11. **Forward journal + daily CPU timing test.** For: live evidence + automation path.
    Against: slow accumulation. Alpha: process integration, nightly decision card. *Round 4:
    CPU ~1–2 min/night extrapolated; journal awaits nightly compute + licence route.*
12. **Forecast-surprise scanner.** For: fan breaks equal attention. Against: noise. Alpha:
    early warning, new setups. *Round 4: quiet again in calendar formulation; setup-tagged
    formulation still open.*

Still open after round 4, for the owner's next menu: LoRA/licence route, hourly and earnings
at scale, channel pairs and green-component rows, setup-tagged surprise, fundamentals (SEC)
family, forward journal. Nothing parked, nothing banned — wide fan, as instructed.

## Glossary, plain English

- **Dose / quintile dose:** sort entries by a read into five equal groups, average outcome per
  group, Q1 lowest read to Q5 highest. A staircase shape means the read sorts outcomes.
  Quintiles are lenses, never cutoffs.
- **fc20:** median forecast 20 sessions ahead minus today's value — "where the model thinks
  relative strength goes". Low fc20 = model pessimism.
- **q10 / q90:** 10th/90th percentile forecast — the downside/upside edge of the fan. Low q10 =
  scared model. **Width** = q90−q10, how wide the fan is. **Skew** = upside room minus
  downside room.
- **logRS:** log price minus log SPY price — relative strength as a level series. The
  load-bearing row.
- **ATR% / logATR:** average true range as a percent of price; its log is the volatility series
  fed to the model. ATR-fan width = width of the forecast of that series.
- **R / tail5 / tail10:** managed return in initial-risk units; share of trades reaching at
  least 5R / 10R. **MAE/MFE:** worst/best excursion in R over a window. **Squat:** price
  trades back under the entry low within N days.
- **Shuffle share:** how often random relabelling produces a quintile spread as big as
  observed. Near 0 = sorting is real; near 0.5 = could be luck. One judge among many.
- **Elasticity:** up-scenario forecast minus down-scenario forecast under scripted SPY futures
  — scenario sensitivity of a name's RS outlook.
- **LOCO:** leave-one-channel-out — drop one feature row from the multivariate stack, see what
  breaks.
- **MAR:** CAGR divided by max drawdown in the sizing simulation. **Bottom/top score:** hand-
  built washed-out / stretched market composites (parts in Finding 4).
- **CU:** Colab compute units. Round 3's ~0.5–0.7 is a labelled estimate from elapsed T4 time,
  not a balance read.

## Appendix — full tables

Appendix tables A–H reproduce every dose table in `summary3.json` (54 setup reads, width
separation, early path, mid-trade, market gate/top-30/composites/market-TimesFM,
counterfactual/LOCO/surprise, sizing) so no number in this document depends on a file the
reader cannot see; tables I–J are the raw-results manifests for rounds 3 and 4.
### Appendix table A — plain setup baselines (managed R, 50SMA exit, audit-verified)
| Setup | n | Mean R | Win | Tail 5R+ | Tail 10R+ | Entry span (audit) |
|---|---:|---:|---:|---:|---:|---|
| breakout52 | 9000 | 0.206 | 0.196 | 0.059 | 0.025 | 2019-03-14→2026-09-10 |
| early_leader | 2272 | 0.714 | 0.159 | 0.081 | 0.047 | 2020-01-02→2026-06-10 |
| ema21_ur | 9000 | 0.240 | 0.196 | 0.053 | 0.027 | 2019-03-14→2026-09-10 |
| leader_break_ur | 7224 | 0.275 | 0.337 | 0.033 | 0.018 | 2018-03-02→2026-09-17 |
| ma_tag21 | 9000 | 0.289 | 0.143 | 0.060 | 0.034 | 2019-03-14→2026-09-10 |
| rested_leg_proxy | 4956 | 0.306 | 0.128 | 0.059 | 0.033 | 2019-03-14→2026-09-10 |

### Appendix table B — every setup read in summary3.json (54 doses: 6 setups × 9 reads)
Dose = quintile means of managed R (50SMA exit), lowest read quintile first. Tail5 = share reaching 5R+. Shuffle = share of 200 label permutations with |top−bottom spread| at least the observed. Monotonic = dose strictly non-decreasing or non-increasing across all five quintiles. Quintiles are lenses, never cutoffs.
| Setup / read | n | Dose Q1→Q5 (R) | Tail5 Q1→Q5 | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| breakout52 / logrs256_fc20 | 8988 | 0.460 / 0.136 / 0.295 / 0.061 / 0.085 | 0.061 / 0.054 / 0.072 / 0.061 / 0.049 | -0.376 | 0.025 | no |
| breakout52 / logrs256_q10_20 | 8988 | 0.500 / 0.196 / 0.041 / 0.184 / 0.117 | 0.065 / 0.055 / 0.049 / 0.062 / 0.066 | -0.383 | 0.025 | no |
| breakout52 / logrs256_width20 | 8988 | 0.122 / 0.179 / 0.200 / 0.066 / 0.471 | 0.070 / 0.058 / 0.057 / 0.051 / 0.060 | 0.350 | 0.015 | no |
| breakout52 / logrs256_skew20 | 8988 | 0.227 / 0.156 / 0.276 / 0.161 / 0.217 | 0.068 / 0.063 / 0.065 / 0.053 / 0.046 | -0.009 | 0.935 | no |
| breakout52 / logrs256_early_min_q50 | 8988 | 0.415 / 0.290 / 0.081 / 0.185 / 0.066 | 0.061 / 0.060 / 0.061 / 0.060 / 0.054 | -0.349 | 0.025 | no |
| breakout52 / logatr128_fc20 | 9000 | -0.001 / 0.221 / 0.213 / 0.392 / 0.207 | 0.046 / 0.058 / 0.065 / 0.069 / 0.058 | 0.208 | 0.16 | no |
| breakout52 / logatr128_width20 | 9000 | 0.129 / 0.086 / 0.096 / 0.194 / 0.528 | 0.062 / 0.050 / 0.054 / 0.059 / 0.071 | 0.400 | 0.01 | no |
| breakout52 / relvol128_fc20 | 9000 | 0.413 / 0.250 / 0.129 / 0.189 / 0.051 | 0.052 / 0.064 / 0.052 / 0.065 / 0.063 | -0.362 | 0.005 | no |
| breakout52 / relvol128_width20 | 9000 | 0.101 / 0.367 / -0.036 / 0.303 / 0.298 | 0.056 / 0.072 / 0.049 / 0.064 / 0.054 | 0.198 | 0.2 | no |
| early_leader / logrs256_fc20 | 2272 | 0.625 / 0.589 / 1.006 / 0.465 / 0.884 | 0.079 / 0.075 / 0.079 / 0.081 / 0.088 | 0.259 | 0.57 | no |
| early_leader / logrs256_q10_20 | 2272 | 0.845 / 1.228 / 0.708 / 0.578 / 0.210 | 0.086 / 0.079 / 0.090 / 0.088 / 0.059 | -0.635 | 0.195 | no |
| early_leader / logrs256_width20 | 2272 | 0.366 / 0.343 / 0.826 / 1.063 / 0.970 | 0.066 / 0.086 / 0.070 / 0.097 / 0.084 | 0.604 | 0.245 | no |
| early_leader / logrs256_skew20 | 2272 | 1.875 / 0.517 / 0.020 / 0.307 / 0.846 | 0.112 / 0.075 / 0.064 / 0.064 / 0.088 | -1.030 | 0.04 | no |
| early_leader / logrs256_early_min_q50 | 2272 | 0.525 / 0.714 / 0.657 / 0.736 / 0.935 | 0.075 / 0.077 / 0.077 / 0.075 / 0.099 | 0.410 | 0.425 | no |
| early_leader / logatr128_fc20 | 2272 | 1.080 / 0.571 / 1.229 / 0.510 / 0.179 | 0.103 / 0.066 / 0.093 / 0.075 / 0.066 | -0.901 | 0.075 | no |
| early_leader / logatr128_width20 | 2272 | 0.373 / 0.550 / 0.051 / 0.877 / 1.715 | 0.066 / 0.097 / 0.051 / 0.084 / 0.105 | 1.342 | 0.005 | no |
| early_leader / relvol128_fc20 | 2272 | 0.761 / 1.007 / 0.871 / 0.296 / 0.633 | 0.099 / 0.084 / 0.084 / 0.062 / 0.075 | -0.128 | 0.81 | no |
| early_leader / relvol128_width20 | 2272 | 0.894 / 0.851 / 0.252 / 1.058 / 0.513 | 0.068 / 0.088 / 0.068 / 0.086 / 0.092 | -0.381 | 0.495 | no |
| ema21_ur / logrs256_fc20 | 8992 | 0.022 / 0.175 / 0.241 / 0.376 / 0.392 | 0.045 / 0.053 / 0.058 / 0.058 / 0.050 | 0.370 | 0.06 | yes |
| ema21_ur / logrs256_q10_20 | 8992 | 0.347 / 0.205 / 0.281 / 0.056 / 0.316 | 0.055 / 0.054 / 0.055 / 0.047 / 0.054 | -0.031 | 0.825 | no |
| ema21_ur / logrs256_width20 | 8992 | 0.302 / 0.115 / 0.180 / 0.210 / 0.400 | 0.053 / 0.052 / 0.055 / 0.052 / 0.052 | 0.098 | 0.675 | no |
| ema21_ur / logrs256_skew20 | 8992 | 0.575 / 0.127 / 0.358 / 0.113 / 0.032 | 0.065 / 0.052 / 0.052 / 0.050 / 0.046 | -0.543 | 0.015 | no |
| ema21_ur / logrs256_early_min_q50 | 8992 | 0.100 / 0.231 / 0.291 / 0.195 / 0.390 | 0.050 / 0.047 / 0.057 / 0.060 / 0.051 | 0.290 | 0.12 | no |
| ema21_ur / logatr128_fc20 | 9000 | 0.190 / 0.143 / 0.191 / 0.361 / 0.316 | 0.051 / 0.047 / 0.058 / 0.051 / 0.058 | 0.126 | 0.57 | no |
| ema21_ur / logatr128_width20 | 9000 | 0.462 / -0.133 / 0.175 / 0.208 / 0.490 | 0.053 / 0.041 / 0.049 / 0.054 / 0.068 | 0.029 | 0.87 | no |
| ema21_ur / relvol128_fc20 | 9000 | -0.002 / 0.490 / 0.344 / 0.431 / -0.061 | 0.048 / 0.066 / 0.047 / 0.060 / 0.043 | -0.059 | 0.8 | no |
| ema21_ur / relvol128_width20 | 9000 | 0.154 / 0.283 / 0.216 / 0.131 / 0.417 | 0.053 / 0.049 / 0.051 / 0.051 / 0.061 | 0.263 | 0.21 | no |
| leader_break_ur / logrs256_fc20 | 6730 | 0.544 / 0.317 / 0.253 / 0.151 / 0.154 | 0.058 / 0.041 / 0.036 / 0.019 / 0.018 | -0.389 | 0.04 | no |
| leader_break_ur / logrs256_q10_20 | 6730 | 0.706 / 0.359 / 0.278 / 0.108 / -0.031 | 0.060 / 0.041 / 0.034 / 0.023 / 0.013 | -0.737 | 0.0 | yes |
| leader_break_ur / logrs256_width20 | 6730 | 0.077 / 0.103 / 0.212 / 0.387 / 0.640 | 0.027 / 0.025 / 0.029 / 0.036 / 0.054 | 0.563 | 0.0 | yes |
| leader_break_ur / logrs256_skew20 | 6730 | 0.461 / 0.302 / 0.067 / 0.294 / 0.295 | 0.039 / 0.033 / 0.024 / 0.039 / 0.037 | -0.166 | 0.475 | no |
| leader_break_ur / logrs256_early_min_q50 | 6730 | 0.323 / 0.371 / 0.353 / 0.259 / 0.112 | 0.055 / 0.036 / 0.040 / 0.027 / 0.013 | -0.211 | 0.31 | no |
| leader_break_ur / logatr128_fc20 | 6730 | -0.033 / 0.357 / 0.079 / 0.325 / 0.691 | 0.016 / 0.027 / 0.035 / 0.037 / 0.056 | 0.724 | 0.0 | no |
| leader_break_ur / logatr128_width20 | 6730 | 0.268 / 0.142 / 0.459 / 0.299 / 0.251 | 0.039 / 0.025 / 0.033 / 0.031 / 0.043 | -0.017 | 0.955 | no |
| leader_break_ur / relvol128_fc20 | 6730 | 0.179 / 0.217 / 0.146 / 0.325 / 0.553 | 0.022 / 0.031 / 0.032 / 0.036 / 0.051 | 0.374 | 0.065 | no |
| leader_break_ur / relvol128_width20 | 6730 | 0.185 / 0.191 / 0.175 / 0.379 / 0.488 | 0.031 / 0.029 / 0.032 / 0.039 / 0.041 | 0.303 | 0.14 | no |
| ma_tag21 / logrs256_fc20 | 8990 | 0.325 / 0.025 / 0.139 / 0.409 / 0.557 | 0.056 / 0.053 / 0.060 / 0.063 / 0.069 | 0.232 | 0.3 | no |
| ma_tag21 / logrs256_q10_20 | 8990 | 0.614 / 0.251 / 0.097 / 0.137 / 0.355 | 0.059 / 0.058 / 0.059 / 0.058 / 0.067 | -0.258 | 0.24 | no |
| ma_tag21 / logrs256_width20 | 8990 | 0.242 / 0.136 / 0.132 / 0.271 / 0.674 | 0.062 / 0.057 / 0.062 / 0.061 / 0.059 | 0.432 | 0.025 | no |
| ma_tag21 / logrs256_skew20 | 8990 | 0.473 / 0.278 / 0.269 / 0.213 / 0.221 | 0.066 / 0.064 / 0.057 / 0.057 / 0.057 | -0.251 | 0.215 | no |
| ma_tag21 / logrs256_early_min_q50 | 8990 | 0.275 / 0.247 / 0.259 / 0.086 / 0.589 | 0.052 / 0.058 / 0.058 / 0.059 / 0.073 | 0.314 | 0.155 | no |
| ma_tag21 / logatr128_fc20 | 9000 | 0.020 / 0.316 / 0.373 / 0.243 / 0.495 | 0.049 / 0.060 / 0.068 / 0.061 / 0.062 | 0.475 | 0.005 | no |
| ma_tag21 / logatr128_width20 | 9000 | -0.036 / 0.297 / 0.217 / 0.306 / 0.662 | 0.052 / 0.058 / 0.057 / 0.057 / 0.076 | 0.698 | 0.0 | no |
| ma_tag21 / relvol128_fc20 | 9000 | 0.149 / 0.314 / 0.474 / 0.346 / 0.165 | 0.054 / 0.062 / 0.064 / 0.064 / 0.057 | 0.015 | 0.93 | no |
| ma_tag21 / relvol128_width20 | 9000 | 0.069 / 0.047 / 0.284 / 0.460 / 0.587 | 0.049 / 0.051 / 0.065 / 0.071 / 0.066 | 0.517 | 0.025 | no |
| rested_leg_proxy / logrs256_fc20 | 4947 | 0.549 / 0.002 / 0.539 / 0.377 / 0.065 | 0.060 / 0.059 / 0.068 / 0.059 / 0.052 | -0.484 | 0.14 | no |
| rested_leg_proxy / logrs256_q10_20 | 4947 | 0.563 / 0.154 / 0.264 / 0.291 / 0.260 | 0.061 / 0.057 / 0.062 / 0.058 / 0.060 | -0.302 | 0.275 | no |
| rested_leg_proxy / logrs256_width20 | 4947 | 0.389 / 0.212 / 0.227 / 0.164 / 0.539 | 0.065 / 0.054 / 0.060 / 0.063 / 0.056 | 0.150 | 0.655 | no |
| rested_leg_proxy / logrs256_skew20 | 4947 | 0.602 / 0.010 / 0.168 / 0.665 / 0.088 | 0.079 / 0.049 / 0.056 / 0.065 / 0.048 | -0.514 | 0.115 | no |
| rested_leg_proxy / logrs256_early_min_q50 | 4947 | 0.494 / 0.008 / 0.536 / 0.120 / 0.374 | 0.065 / 0.049 / 0.064 / 0.057 / 0.063 | -0.120 | 0.71 | no |
| rested_leg_proxy / logatr128_fc20 | 4956 | 0.564 / 0.409 / 0.239 / 0.108 / 0.210 | 0.060 / 0.069 / 0.054 / 0.055 / 0.058 | -0.355 | 0.245 | no |
| rested_leg_proxy / logatr128_width20 | 4956 | -0.151 / 0.054 / 0.379 / 0.308 / 0.941 | 0.050 / 0.046 / 0.068 / 0.055 / 0.077 | 1.092 | 0.0 | no |
| rested_leg_proxy / relvol128_fc20 | 4956 | 0.257 / 0.338 / 0.395 / 0.147 / 0.393 | 0.050 / 0.065 / 0.062 / 0.062 / 0.059 | 0.137 | 0.71 | no |
| rested_leg_proxy / relvol128_width20 | 4956 | 0.094 / 0.277 / 0.304 / 0.124 / 0.731 | 0.050 / 0.064 / 0.065 / 0.054 / 0.064 | 0.637 | 0.04 | no |

### Appendix table C — width-versus-volatility separation (leader + all setups)
| Slice / read | n | Dose Q1→Q5 (R) | Tail5 Q1→Q5 | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| leader / width | 6730 | 0.077 / 0.103 / 0.212 / 0.387 / 0.640 | 0.027 / 0.025 / 0.029 / 0.036 / 0.054 | 0.563 | 0.005 | yes |
| leader / width_over_atr | 6730 | 0.203 / 0.194 / 0.470 / 0.366 / 0.186 | 0.024 / 0.030 / 0.045 / 0.034 / 0.039 | -0.018 | 0.94 | no |
| leader / atrpct | 7224 | 0.109 / 0.204 / 0.185 / 0.327 / 0.549 | 0.028 / 0.031 / 0.021 / 0.039 / 0.048 | 0.440 | 0.02 | no |
| leader / width within ATR quartile 1 | 1627 | -0.062 / 0.289 / 0.127 / 0.013 / 0.005 | 0.018 / 0.037 / 0.037 / 0.025 / 0.028 | 0.067 | 0.755 | no |
| leader / width within ATR quartile 2 | 1637 | -0.007 / 0.117 / 0.101 / 0.372 / 0.608 | 0.021 / 0.028 / 0.015 / 0.037 / 0.046 | 0.615 | 0.04 | no |
| leader / width within ATR quartile 3 | 1700 | -0.026 / 0.499 / 0.023 / 0.224 / 0.452 | 0.015 / 0.035 / 0.026 / 0.032 / 0.041 | 0.478 | 0.15 | no |
| leader / width within ATR quartile 4 | 1766 | 0.362 / 0.285 / 1.549 / 0.151 / 0.484 | 0.031 / 0.040 / 0.062 / 0.042 / 0.065 | 0.122 | 0.865 | no |
| leader / corr(width, ATR%) | — | 0.744 | — | — | — | — |
| all / width | 40919 | 0.215 / 0.195 / 0.238 / 0.206 / 0.576 | 0.059 / 0.055 / 0.052 / 0.053 / 0.057 | 0.361 | 0.0 | no |
| all / width_over_atr | 40919 | 0.329 / 0.357 / 0.230 / 0.252 / 0.262 | 0.053 / 0.058 / 0.055 / 0.056 / 0.053 | -0.067 | 0.545 | no |
| all / atrpct | 41452 | 0.127 / 0.250 / 0.138 / 0.335 / 0.566 | 0.056 / 0.056 / 0.050 / 0.055 / 0.056 | 0.439 | 0.0 | no |
| all / width within ATR quartile 1 | 10332 | 0.046 / 0.293 / 0.051 / 0.100 / 0.317 | 0.060 / 0.062 / 0.052 / 0.056 / 0.057 | 0.271 | 0.095 | no |
| all / width within ATR quartile 2 | 10216 | 0.308 / -0.007 / 0.151 / 0.281 / 0.233 | 0.055 / 0.051 / 0.053 / 0.054 / 0.053 | -0.074 | 0.76 | no |
| all / width within ATR quartile 3 | 10148 | 0.431 / 0.221 / 0.330 / 0.076 / 0.360 | 0.062 / 0.053 / 0.051 / 0.050 / 0.056 | -0.071 | 0.72 | no |
| all / width within ATR quartile 4 | 10223 | 0.289 / 0.204 / 0.920 / 0.625 / 0.496 | 0.048 / 0.051 / 0.064 / 0.056 / 0.058 | 0.207 | 0.305 | no |
| all / corr(width, ATR%) | — | 0.538 | — | — | — | — |

### Appendix table D — early path, loser anatomy, day-2/3 doses
| Measure | 5R+ winners | −0.9R-or-worse losers | All leader entries |
|---|---:|---:|---:|
| mae5_r | -0.1 | -2.945 | -1.901 |
| mfe5_r | 5.623 | 1.761 | 2.115 |
| green_d1 | 0.883 | 0.294 | 0.503 |
| squat3 | 0.083 | 0.828 | 0.533 |
| squat5 | 0.092 | 0.886 | 0.615 |
| days_to_1r | 1.896 | 1.768 | 2.648 |
| revisit_entry_after_1r | 0.379 | 0.999 | 0.839 |
| Loser-anatomy mean | Losers | 5R+ | — |
| rs_rating | 78.414 | 81.994 | — |
| corr60 | 0.411 | 0.433 | — |
| peer_rs | 59.28 | 62.618 | — |
| breadth200 | 0.517 | 0.522 | — |
| atrpct_e | 0.06 | 0.064 | — |
| risk_atr | 0.616 | 0.683 | — |
| vars126 | 0.49 | 0.49 | — |
| logrs256_fc20 | 0.009 | -0.006 | — |
| logrs256_width20 | 0.401 | 0.425 | — |

| Early/day dose | n | Dose Q1→Q5 (R) | Tail5 Q1→Q5 | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| dose_logrs256_early_min_q50 | 6730 | 0.323 / 0.371 / 0.353 / 0.259 / 0.112 | 0.055 / 0.036 / 0.040 / 0.027 / 0.013 | -0.211 | 0.295 | no |
| dose_logrs256_early_min_q10 | 6730 | 0.716 / 0.312 / 0.341 / 0.070 / -0.020 | 0.062 / 0.037 / 0.038 / 0.024 / 0.011 | -0.736 | 0.0 | no |
| dose_logrs256_fc5 | 6730 | 0.479 / 0.245 / 0.417 / 0.127 / 0.150 | 0.056 / 0.039 / 0.041 / 0.020 / 0.016 | -0.329 | 0.12 | no |
| dose_logrs256_d2_fc20 | 7216 | 0.685 / 0.375 / 0.077 / 0.088 / 0.149 | 0.064 / 0.037 / 0.026 / 0.020 / 0.019 | -0.535 | 0.005 | no |
| dose_logrs256_d3_fc20 | 7211 | 0.856 / 0.285 / 0.054 / 0.062 / 0.119 | 0.068 / 0.041 / 0.021 / 0.020 / 0.017 | -0.737 | 0.0 | no |

### Appendix table E — mid-trade remaining R (r_50sma − multiple, approximate accounting)
| Touch / read | n | Dose Q1→Q5 (remaining R) | Tail5 | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| plus2r remain mean | 2730 | -0.093 | — | — | — | — |
| plus2r / fc_dose | 2730 | 1.355 / -0.622 / -0.295 / -0.651 / -0.254 | — / — / — / — / — | -1.608 | 0.0 | no |
| plus2r / width_dose | 2730 | -0.916 / -0.883 / -0.378 / 0.221 / 1.489 | — / — / — / — / — | 2.404 | 0.0 | yes |
| plus2r / atr_fc_dose | 2730 | -0.412 / 0.017 / 0.142 / -0.599 / 0.385 | — / — / — / — / — | 0.797 | 0.175 | no |
| plus5r remain mean | 1499 | -1.612 | — | — | — | — |
| plus5r / fc_dose | 1499 | 0.119 / -1.271 / -2.255 / -3.182 / -1.475 | — / — / — / — / — | -1.594 | 0.11 | no |
| plus5r / width_dose | 1499 | -3.357 / -2.437 / -2.628 / -0.808 / 1.166 | — / — / — / — / — | 4.522 | 0.0 | no |
| plus5r / atr_fc_dose | 1499 | -1.654 / -1.441 / -1.979 / -1.094 / -1.895 | — / — / — / — / — | -0.241 | 0.81 | no |

### Appendix table F — market gate: top-30 features vs forward SPY20, gate through leader entries, bottom/top scores, market TimesFM
Forward-return doses on daily rows overlap heavily (a 20/60-session forward window on consecutive days shares almost all its sessions), so shuffle shares here flatter separation; read shapes and spreads, not shuffle, for market rows.
| Feature vs fwd SPY20 | — | Dose Q1→Q5 | — | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| tqqq_qqq_logratio | — | 0.025 / 0.010 / 0.003 / 0.017 / 0.001 | — | -0.025 | 0.0 | no |
| tqqq_qqq_ret126 | — | 0.017 / 0.017 / 0.014 / 0.013 / -0.005 | — | -0.023 | 0.0 | yes |
| iwm_vol_10d_100d | — | 0.003 / 0.004 / 0.006 / 0.018 / 0.024 | — | 0.022 | 0.0 | yes |
| tqqq_ret126 | — | 0.017 / 0.016 / 0.016 / 0.011 / -0.004 | — | -0.021 | 0.0 | yes |
| iwm_vol_5d_100d | — | 0.004 / 0.005 / 0.006 / 0.016 / 0.024 | — | 0.021 | 0.0 | yes |
| hyg_lqd_ret126 | — | 0.022 / 0.011 / 0.011 / 0.010 / 0.002 | — | -0.020 | 0.0 | no |
| spy_ret126 | — | 0.025 / 0.011 / 0.014 / 0.000 / 0.006 | — | -0.019 | 0.0 | no |
| iwm_volroc20 | — | 0.004 / 0.006 / 0.014 / 0.009 / 0.023 | — | 0.019 | 0.0 | no |
| newhigh_frac | — | 0.022 / 0.011 / 0.011 / 0.009 / 0.003 | — | -0.019 | 0.0 | yes |
| btc_qqq_ret10 | — | 0.007 / 0.007 / 0.007 / 0.010 / 0.026 | — | 0.019 | 0.0 | no |
| tqqq_ret63 | — | 0.020 / 0.015 / 0.010 / 0.009 / 0.002 | — | -0.018 | 0.0 | yes |
| tqqq_qqq_ret63 | — | 0.020 / 0.016 / 0.010 / 0.008 / 0.002 | — | -0.018 | 0.0 | yes |
| iwm_vol_3d_100d | — | 0.005 / 0.003 / 0.008 / 0.017 / 0.022 | — | 0.017 | 0.0 | no |
| vix9d | — | 0.009 / 0.005 / 0.011 / 0.006 / 0.026 | — | 0.017 | 0.0 | no |
| spy_vs_sma200 | — | 0.019 / 0.013 / 0.010 / 0.011 / 0.003 | — | -0.016 | 0.0 | no |
| spy_dd252 | — | 0.020 / 0.012 / 0.013 / 0.007 / 0.004 | — | -0.016 | 0.0 | no |
| qqq_ret63 | — | 0.019 / 0.016 / 0.011 / 0.008 / 0.003 | — | -0.016 | 0.0 | yes |
| vix | — | 0.010 / 0.005 / 0.008 / 0.006 / 0.027 | — | 0.016 | 0.0 | no |
| vix_log | — | 0.010 / 0.005 / 0.008 / 0.006 / 0.027 | — | 0.016 | 0.0 | no |
| vix3m | — | 0.010 / 0.004 / 0.010 / 0.006 / 0.026 | — | 0.016 | 0.0 | no |
| vix3m_log | — | 0.010 / 0.004 / 0.010 / 0.006 / 0.026 | — | 0.016 | 0.0 | no |
| median_atrpct | — | 0.009 / 0.006 / 0.015 / 0.002 / 0.025 | — | 0.016 | 0.0 | no |
| xbi_spy_ret21 | — | 0.006 / 0.008 / 0.009 / 0.010 / 0.022 | — | 0.016 | 0.0 | yes |
| spy_ret63 | — | 0.021 / 0.012 / 0.010 / 0.007 / 0.006 | — | -0.015 | 0.0 | yes |
| tqqq_ret50 | — | 0.022 / 0.013 / 0.007 / 0.008 / 0.006 | — | -0.015 | 0.0 | no |
| iwm_ret126 | — | 0.028 / 0.003 / 0.011 / 0.003 / 0.012 | — | -0.015 | 0.0 | no |
| iwm_vol_1d_100d | — | 0.004 / 0.008 / 0.009 / 0.016 / 0.018 | — | 0.015 | 0.0 | yes |
| iwm_vol_2d_100d | — | 0.006 / 0.004 / 0.009 / 0.016 / 0.021 | — | 0.015 | 0.0 | no |
| gld_uup_ret126 | — | 0.006 / 0.008 / 0.004 / 0.017 / 0.021 | — | 0.015 | 0.0 | no |
| xlk_xlu_ret21 | — | 0.004 / 0.008 / 0.009 / 0.016 / 0.019 | — | 0.015 | 0.0 | yes |

| Gate feature through leader entries | n | Dose Q1→Q5 (R) | Tail5 Q1→Q5 | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| breadth200 | 6937 | 0.251 / 0.247 / 0.606 / 0.127 / 0.221 | 0.033 / 0.029 / 0.038 / 0.027 / 0.041 | -0.030 | 0.905 | no |
| breadth50 | 6937 | 0.047 / 0.606 / 0.278 / 0.113 / 0.424 | 0.014 / 0.031 / 0.035 / 0.034 / 0.056 | 0.378 | 0.09 | no |
| tqqq_qqq_logratio | 6937 | 0.271 / 0.149 / 0.579 / 0.497 / -0.030 | 0.029 / 0.030 / 0.041 / 0.047 / 0.023 | -0.300 | 0.155 | no |
| tqqq_qqq_ret126 | 6937 | 0.080 / 0.504 / 0.161 / 0.202 / 0.520 | 0.019 / 0.055 / 0.025 / 0.025 / 0.045 | 0.440 | 0.03 | no |
| iwm_vol_10d_100d | 6937 | -0.020 / 0.165 / 0.583 / 0.465 / 0.275 | 0.023 / 0.033 / 0.040 / 0.047 / 0.026 | 0.295 | 0.13 | no |
| tqqq_ret126 | 6937 | 0.040 / 0.500 / 0.187 / 0.189 / 0.556 | 0.017 / 0.053 / 0.028 / 0.024 / 0.047 | 0.516 | 0.015 | no |
| iwm_vol_5d_100d | 6937 | 0.039 / 0.339 / 0.511 / 0.471 / 0.103 | 0.025 / 0.037 / 0.040 / 0.043 / 0.024 | 0.064 | 0.74 | no |
| hyg_lqd_ret126 | 6937 | 0.430 / 0.376 / 0.288 / 0.210 / 0.162 | 0.048 / 0.035 / 0.038 / 0.022 / 0.027 | -0.268 | 0.17 | yes |
| spy_ret126 | 6937 | 0.147 / 0.399 / 0.127 / 0.128 / 0.668 | 0.032 / 0.036 / 0.026 / 0.032 / 0.043 | 0.521 | 0.005 | no |
| iwm_volroc20 | 6937 | 0.196 / 0.192 / 0.399 / 0.401 / 0.278 | 0.037 / 0.033 / 0.037 / 0.040 / 0.023 | 0.082 | 0.63 | no |
| newhigh_frac | 6937 | 0.204 / 0.664 / 0.285 / 0.200 / 0.127 | 0.022 / 0.040 / 0.034 / 0.035 / 0.039 | -0.077 | 0.62 | no |
| btc_qqq_ret10 | 6937 | 0.342 / 0.084 / 0.263 / 0.025 / 0.752 | 0.032 / 0.035 / 0.035 / 0.019 / 0.048 | 0.410 | 0.04 | no |
| tqqq_ret63 | 6937 | 0.155 / 0.623 / -0.086 / 0.417 / 0.360 | 0.027 / 0.032 / 0.024 / 0.040 / 0.047 | 0.204 | 0.32 | no |
| tqqq_qqq_ret63 | 6937 | 0.135 / 0.666 / 0.024 / 0.287 / 0.356 | 0.027 / 0.035 / 0.026 / 0.035 / 0.047 | 0.221 | 0.23 | no |
| iwm_vol_3d_100d | 6937 | 0.228 / 0.087 / 0.436 / 0.526 / 0.190 | 0.031 / 0.031 / 0.034 / 0.045 / 0.029 | -0.039 | 0.82 | no |
| vix9d | 6937 | 0.006 / 0.212 / 0.273 / 0.497 / 0.482 | 0.032 / 0.027 / 0.038 / 0.041 / 0.031 | 0.475 | 0.01 | no |
| spy_vs_sma200 | 6937 | 0.102 / 0.401 / 0.544 / 0.294 / 0.126 | 0.022 / 0.039 / 0.038 / 0.031 / 0.038 | 0.023 | 0.915 | no |
| vix | 6937 | 0.058 / 0.176 / 0.305 / 0.331 / 0.598 | 0.031 / 0.028 / 0.034 / 0.040 / 0.036 | 0.540 | 0.01 | yes |
| vix_vix3m_ratio | 6937 | 0.113 / 0.269 / 0.204 / 0.386 / 0.495 | 0.036 / 0.029 / 0.038 / 0.040 / 0.027 | 0.382 | 0.09 | no |
| qqq_vol_3d_20d | 6937 | 0.532 / 0.065 / 0.380 / 0.311 / 0.177 | 0.043 / 0.031 / 0.037 / 0.031 / 0.027 | -0.356 | 0.045 | no |
| tqqq_vol_3d_20d | 6937 | 0.407 / 0.104 / 0.574 / 0.369 / 0.011 | 0.044 / 0.030 / 0.048 / 0.031 / 0.017 | -0.396 | 0.065 | no |

| Bottom/top score | n | Dose Q1→Q5 | Tail5 Q1→Q5 | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| bottom_score / spy20 | 2388 | 0.012 / 0.007 / 0.005 / 0.015 / 0.018 | — / — / — / — / — | 0.006 | 0.015 | no |
| bottom_score / spy60 | 2388 | 0.023 / 0.026 / 0.027 / 0.041 / 0.051 | — / — / — / — / — | 0.028 | 0.0 | yes |
| bottom_score / qqq60 | 2388 | 0.030 / 0.036 / 0.036 / 0.057 / 0.066 | — / — / — / — / — | 0.036 | 0.0 | yes |
| bottom_score / leader_r | 6937 | 0.077 / 0.087 / 0.492 / 0.624 / 0.187 | 0.041 / 0.026 / 0.045 / 0.040 / 0.017 | 0.110 | 0.565 | no |
| top_score / spy20 | 2388 | 0.018 / 0.016 / 0.009 / 0.010 / 0.003 | — / — / — / — / — | -0.015 | 0.0 | no |
| top_score / spy60 | 2388 | 0.052 / 0.043 / 0.031 / 0.031 / 0.011 | — / — / — / — / — | -0.041 | 0.0 | no |
| top_score / qqq60 | 2388 | 0.068 / 0.060 / 0.042 / 0.036 / 0.019 | — / — / — / — / — | -0.049 | 0.0 | yes |
| top_score / leader_r | 6937 | 0.051 / 0.685 / 0.379 / 0.248 / 0.104 | 0.014 / 0.044 / 0.039 / 0.028 / 0.044 | 0.053 | 0.825 | no |

| Market TimesFM read vs fwd SPY20 | n | Dose Q1→Q5 | Tail5 | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| mkt_breadth200 / fc20_vs_spy20 | 325 | -0.007 / 0.016 / 0.012 / 0.012 / 0.022 | — / — / — / — / — | 0.029 | 0.005 | no |
| mkt_breadth200 / width_vs_spy20 | 325 | -0.002 / 0.007 / 0.009 / 0.017 / 0.025 | — / — / — / — / — | 0.028 | 0.0 | yes |
| mkt_breadth50 / fc20_vs_spy20 | 325 | 0.009 / 0.007 / 0.018 / 0.011 / 0.011 | — / — / — / — / — | 0.002 | 0.805 | no |
| mkt_breadth50 / width_vs_spy20 | 325 | -0.011 / 0.002 / 0.027 / 0.023 / 0.016 | — / — / — / — / — | 0.027 | 0.0 | no |
| mkt_median_atr / fc20_vs_spy20 | 325 | 0.018 / -0.002 / 0.021 / 0.004 / 0.014 | — / — / — / — / — | -0.004 | 0.655 | no |
| mkt_median_atr / width_vs_spy20 | 325 | -0.003 / 0.008 / 0.008 / 0.005 / 0.039 | — / — / — / — / — | 0.042 | 0.0 | no |
| mkt_nh_nl / fc20_vs_spy20 | 325 | -0.001 / 0.013 / 0.013 / 0.015 / 0.017 | — / — / — / — / — | 0.018 | 0.06 | yes |
| mkt_nh_nl / width_vs_spy20 | 325 | 0.016 / 0.011 / -0.001 / 0.009 / 0.022 | — / — / — / — / — | 0.006 | 0.605 | no |
| mkt_qqq_ext / fc20_vs_spy20 | 325 | 0.008 / 0.013 / 0.006 / 0.007 / 0.023 | — / — / — / — / — | 0.015 | 0.115 | no |
| mkt_qqq_ext / width_vs_spy20 | 325 | 0.015 / 0.007 / 0.014 / 0.007 / 0.013 | — / — / — / — / — | -0.002 | 0.83 | no |
| mkt_spy_relvol / fc20_vs_spy20 | 325 | 0.013 / 0.011 / 0.015 / -0.001 / 0.019 | — / — / — / — / — | 0.006 | 0.515 | no |
| mkt_spy_relvol / width_vs_spy20 | 325 | 0.015 / 0.013 / 0.001 / 0.000 / 0.027 | — / — / — / — / — | 0.012 | 0.16 | no |
| mkt_vix_log / fc20_vs_spy20 | 325 | 0.014 / 0.019 / 0.004 / 0.015 / 0.005 | — / — / — / — / — | -0.009 | 0.38 | no |
| mkt_vix_log / width_vs_spy20 | 325 | 0.010 / 0.002 / 0.015 / -0.002 / 0.032 | — / — / — / — / — | 0.023 | 0.0 | no |
| mkt_vix_ratio / fc20_vs_spy20 | 325 | 0.010 / 0.016 / 0.009 / 0.007 / 0.014 | — / — / — / — / — | 0.004 | 0.635 | no |
| mkt_vix_ratio / width_vs_spy20 | 325 | 0.009 / 0.011 / 0.009 / -0.002 / 0.030 | — / — / — / — / — | 0.021 | 0.015 | no |
| mkt_washout_mv / fc20_vs_spy20 | 325 | 0.020 / 0.002 / 0.002 / 0.016 / 0.017 | — / — / — / — / — | -0.002 | 0.815 | no |
| mkt_washout_mv / width_vs_spy20 | 325 | 0.011 / -0.000 / 0.010 / 0.015 / 0.019 | — / — / — / — / — | 0.008 | 0.395 | no |

### Appendix table G — counterfactual SPY scenarios, LOCO channels, surprise scanner
| Read | n | Dose Q1→Q5 (R unless noted) | Tail5 Q1→Q5 | Spread | Shuffle | Monotonic |
|---|---:|---|---|---:|---:|---|
| counterfactual calm mean fc | 1500 | 0.0197 | — | — | — | — |
| counterfactual calm fc dose | 1500 | 0.493 / 0.905 / 0.213 / 0.344 / 0.205 | 0.057 / 0.057 / 0.027 / 0.037 / 0.030 | -0.288 | 0.48 | no |
| counterfactual up mean fc | 1500 | 0.0432 | — | — | — | — |
| counterfactual up fc dose | 1500 | 0.339 / 0.370 / 0.184 / 0.854 / 0.413 | 0.047 / 0.037 / 0.040 / 0.047 / 0.037 | 0.073 | 0.83 | no |
| counterfactual down mean fc | 1500 | -0.02 | — | — | — | — |
| counterfactual down fc dose | 1500 | 0.906 / 0.644 / 0.480 / -0.005 / 0.135 | 0.063 / 0.053 / 0.043 / 0.017 / 0.030 | -0.771 | 0.035 | no |
| elasticity (up−down) | 1500 | -0.005 / 0.408 / 0.358 / 0.304 / 1.095 | 0.020 / 0.047 / 0.043 / 0.040 / 0.057 | 1.099 | 0.0 | no |
| loco_drop_breadth200 | 1600 | 0.994 / -0.073 / 0.260 / -0.043 / 0.241 | 0.053 / 0.031 / 0.025 / 0.009 / 0.031 | -0.753 | 0.2 | no |
| loco_drop_corr60 | 1600 | 1.049 / -0.006 / 0.181 / -0.037 / 0.192 | 0.056 / 0.031 / 0.022 / 0.013 / 0.028 | -0.858 | 0.165 | no |
| loco_drop_ext50 | 1600 | 0.795 / 0.070 / 0.178 / 0.083 / 0.253 | 0.041 / 0.041 / 0.022 / 0.016 / 0.031 | -0.542 | 0.325 | no |
| loco_drop_logrs | 1600 | 0.038 / 1.039 / 0.184 / 0.074 / 0.044 | 0.031 / 0.047 / 0.031 / 0.025 / 0.016 | 0.006 | 0.985 | no |
| loco_drop_peer_rs | 1731 | 0.743 / 0.112 / 0.365 / -0.041 / 0.370 | 0.040 / 0.038 / 0.029 / 0.012 / 0.035 | -0.373 | 0.47 | no |
| loco_drop_rating | 1629 | 0.927 / -0.053 / 0.143 / 0.073 / 0.318 | 0.046 / 0.031 / 0.022 / 0.021 / 0.031 | -0.609 | 0.22 | no |
| loco_drop_relvol | 1600 | 0.975 / -0.026 / 0.109 / 0.055 / 0.266 | 0.050 / 0.031 / 0.025 / 0.013 / 0.031 | -0.709 | 0.215 | no |
| loco_drop_vars126 | 1600 | 0.983 / -0.013 / -0.021 / 0.210 / 0.219 | 0.050 / 0.031 / 0.025 / 0.016 / 0.028 | -0.764 | 0.17 | no |
| loco_extra | 1600 | 0.999 / -0.098 / 0.008 / 0.186 / 0.284 | 0.056 / 0.022 / 0.025 / 0.016 / 0.031 | -0.715 | 0.22 | no |
| loco_full | 1600 | 1.036 / -0.082 / 0.243 / -0.076 / 0.258 | 0.053 / 0.031 / 0.025 / 0.009 / 0.031 | -0.777 | 0.175 | no |
| surprise dose vs fwd excess 21–60 | 7800 | -0.017 / -0.017 / -0.015 / -0.003 / -0.023 | — / — / — / — / — | -0.006 | 0.32 | no |
| surprise outside-fan mean fwd | 7800 | -0.0131 | — | — | — | — |
| surprise inside-fan mean fwd | 7800 | -0.0155 | — | — | — | — |
| group_topdown in summary3.json | — | error string preserved verbatim: `Incompatible merge dtype, dtype('O') and dtype('O'), both sides must have numeric dtype` — corrected merge-asof dose in Finding 9 / audit table H | — | — | — | — |

### Appendix table H — sizing-tier account simulation (approximate; see Finding 8 for every approximation)
| Variant | Taken | Final equity (from 100k) | CAGR | Max DD | MAR | 5R+ taken | 5R+ at full size |
|---|---:|---:|---:|---:|---:|---:|---:|
| flat025 | 4784 | 2186548 | 0.495 | -0.516 | 0.96 | 142 | 0 |
| flat05 | 4784 | 25340287 | 1.058 | -0.769 | 1.38 | 142 | 142 |
| pessimism_q10_steep0.5 | 4784 | 4521421 | 0.644 | -0.51 | 1.26 | 142 | 2 |
| pessimism_q10_steep1.0 | 4784 | 8906900 | 0.795 | -0.587 | 1.36 | 142 | 4 |
| width_steep0.5 | 4784 | 3450363 | 0.587 | -0.499 | 1.18 | 142 | 2 |
| width_steep1.0 | 4784 | 7022399 | 0.741 | -0.581 | 1.27 | 142 | 4 |

### Appendix table I — raw-results manifest: every round-3 file, size, sha256, where it lives
All 26 original round-3 files are frozen on the **`research-data`** branch under **`timesfm/round3/`** (plus this deep dive and a `SHA256SUMS` covering every file including this one, and a row in that branch's README table). This deep dive also lives on PR #738 at `knowledge/timesfm-round3-2026-12.md`; `knowledge/timesfm/sha256_round3.txt` mirrors the manifest there. The research-data copies are the byte-exact originals. This file's own sha256 is in `SHA256SUMS` and the PR mirror (a file cannot list its own final hash inside itself). `__pycache__/run_round3_vm.cpython-312.pyc` (59,400 bytes, regenerable bytecode) is inventoried below and deliberately not frozen — the only omission, named rather than silent. Total original frozen: 56,527,859 bytes across 26 files. Largest file `setups_with_forecasts.csv.gz` at 23,990,086 bytes — no gzip/splitting needed beyond the tables' existing `.csv.gz` form, under GitHub's 100 MB per-file limit.
| File | Bytes | sha256 | Location |
|---|---:|---|---|
| `README.md` | 23,211 | `8fbfcf78d15ffabec67bce40c2086fe95af259a8c5a0b3b10f7ac471bb3b6f5c` | research-data `timesfm/round3/README.md` |
| `__pycache__/run_round3_vm.cpython-312.pyc` | 59,400 | `6656547d80a35b9600a40e027169f0b3082751c752323bd9902bc49b9dfc9f0e` | not frozen (regenerable bytecode, named omission) |
| `agy-round1-brainstorm-output.txt` | 70,929 | `18b39c9f77caa71e3e3ffe64fbf20e2b1b80e0bf453c4dd1f5af4422101acaeb` | research-data `timesfm/round3/agy-round1-brainstorm-output.txt` |
| `agy-round1-brainstorm-prompt.txt` | 4,597 | `a5a4ead0ca6912a34d6f50f07f429e418f1bb972f1a3b2b58d783de7b7658424` | research-data `timesfm/round3/agy-round1-brainstorm-prompt.txt` |
| `agy-round1-brainstorm-stderr.txt` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | research-data `timesfm/round3/agy-round1-brainstorm-stderr.txt` |
| `agy-round2-pitch-output.txt` | 32,764 | `cfa970e948d64aef0ac2c8fb4130960d802d68998d5118c954067f919a379afd` | research-data `timesfm/round3/agy-round2-pitch-output.txt` |
| `agy-round2-pitch-prompt.txt` | 3,195 | `119d3a9d33d73ea99e9f608d79b146517592e7b2a8b6cdfe324bb3859592119f` | research-data `timesfm/round3/agy-round2-pitch-prompt.txt` |
| `agy-round2-pitch-stderr.txt` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | research-data `timesfm/round3/agy-round2-pitch-stderr.txt` |
| `analysis-output.txt` | 12,632 | `6c5a4f29f79b267ace0d7af89bc139637420c92552c6df942747f0ef48477389` | research-data `timesfm/round3/analysis-output.txt` |
| `analyze_round3.py` | 11,181 | `6a5de8225d7b003d8f1f546c998ae4607e96291e19f535d0247a2748d825f190` | research-data `timesfm/round3/analyze_round3.py` |
| `dose_curves.png` | 87,078 | `e397f3b270c75750e6983931c0383fdc2c2470f4820fa78be68ac340c2c74c1c` | research-data `timesfm/round3/dose_curves.png` |
| `feature_defs.json` | 12,608 | `bcad9cb37ca45abcefb76099bc1922bb31b60aa1df6400e1f7460f49c19676a0` | research-data `timesfm/round3/feature_defs.json` |
| `forecasts.csv.gz` | 16,088,803 | `52b44d3e5fcbec0758a9c5ec352478d75e42cd06cd57b80b0276b41a925cb4d1` | research-data `timesfm/round3/forecasts.csv.gz` |
| `market_daily.csv.gz` | 6,063,496 | `5249f1a206ff60521870d0936d4ed092d705d108c97889848a03f2c6c837c0ab` | research-data `timesfm/round3/market_daily.csv.gz` |
| `meta3.json` | 2,347 | `ec6c9e15adc9834111460774b362649572d95d3f6a3e9a16629b2d5acd503f3c` | research-data `timesfm/round3/meta3.json` |
| `run-output.txt` | 73,474 | `6ff47cd043ee611ca59fb9401436dd7f3adf3d23691fdb5fb12002566cc9f226` | research-data `timesfm/round3/run-output.txt` |
| `run_round3_vm.py` | 27,944 | `db2a5ea43f40443766435f1acb72e8e23d5f49ad119aa67c4b98f448b54386da` | research-data `timesfm/round3/run_round3_vm.py` |
| `run_tonight_vm.py` | 4,400 | `5f87bf54ea82117fe4eca4c4c47d482f9304001e266d532674db339d2e31b040` | research-data `timesfm/round3/run_tonight_vm.py` |
| `session-log.txt` | 5,392 | `48f05b3f9d2b1cd009ce1a769acf3c36fe91f1bf40e23f5a7af0c9c183cbc6c2` | research-data `timesfm/round3/session-log.txt` |
| `setups.csv.gz` | 9,493,250 | `2467d3444e8de3f0b7d40400d3cfb780472fe557f6895e0b9e0eb28ed9c3c8cd` | research-data `timesfm/round3/setups.csv.gz` |
| `setups_with_forecasts.csv.gz` | 23,990,086 | `9165f9a92853f9f3af977b222314a7bbcd710ca8b55eba93c74a42c6b92c120c` | research-data `timesfm/round3/setups_with_forecasts.csv.gz` |
| `summary3.json` | 56,401 | `7d678af2928c8f05b9a71c40a6e7c06190a0b130c588b67e7516ae66fffd4570` | research-data `timesfm/round3/summary3.json` |
| `surprise.csv.gz` | 252,876 | `022c7614b06cd597c0b7d4488d9ed63bbf6b82d1ebab78c88af6c7cbbe421fbc` | research-data `timesfm/round3/surprise.csv.gz` |
| `tonight-output.txt` | 258 | `a18b53f38869c59246511fe4211cecd0a581625796e7d0f86ddcba54447740d2` | research-data `timesfm/round3/tonight-output.txt` |
| `tonight.csv` | 1 | `01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b` | research-data `timesfm/round3/tonight.csv` |
| `tonight2.csv` | 92,763 | `335abc3d6ace4ad7a623d8f8aa50062fe7f1160a3b11ce90aeb925a30fdfa78e` | research-data `timesfm/round3/tonight2.csv` |
| `tonight_card.csv` | 118,173 | `44572f58f2fcc141fbf66294cd20051583f6459bb166f17ae6ea069d069ea63b` | research-data `timesfm/round3/tonight_card.csv` |
| `ROUND3_DEEP_DIVE.md` | (this file) | in `SHA256SUMS` + PR mirror | research-data `timesfm/round3/ROUND3_DEEP_DIVE.md`; PR `knowledge/timesfm-round3-2026-12.md` |
| `SHA256SUMS` | (manifest) | — | research-data `timesfm/round3/SHA256SUMS`; mirror PR `knowledge/timesfm/sha256_round3.txt` |

### Appendix table J — round-4 raw freeze manifest (persistence audit completion; round-4 deep dive already exists)
All 47 round-4 files (116,034,381 bytes, largest `setups_with_forecasts4.csv.gz` at 47,517,111 bytes — under GitHub's 100 MB per-file limit, but over the blob-API upload limit, so frozen as `setups_with_forecasts4.csv.gz.part-00` (24,000,000 bytes, sha256 `a65232f361504939bbe576e191191e0be2574189095d724457aada6a1ca2f11f`) + `.part-01` (23,517,111 bytes, sha256 `e7bd6c6647db3ae6e867c09b244932f408e596a0e3d35061bb30f056d2eb0769`); `cat setups_with_forecasts4.csv.gz.part-* > setups_with_forecasts4.csv.gz` reconstructs it byte-exact) are frozen on **`research-data`** under **`timesfm/round4/`** with `SHA256SUMS`; mirror at PR `knowledge/timesfm/sha256_round4.txt`. No omissions: round 4 had no `__pycache__`. This is a freeze, not a new deep dive — `ROUND4_DEEP_DIVE.md` (15,135 words) is included byte-exact as found.
| File | Bytes | sha256 | Location |
|---|---:|---|---|
| `README.md` | 22,000 | `dff54086dae8e44c728f5c703abdeae0cb3bf05afa35b780a12d4e1e8176e4bb` | research-data `timesfm/round4/README.md` |
| `ROUND4_DEEP_DIVE.md` | 94,042 | `2a6b274342e44b0bda25b4cc38dbbdf1638ca7e84ab2b67d9c9feac2bf2e36c9` | research-data `timesfm/round4/ROUND4_DEEP_DIVE.md` |
| `agy-round1-brainstorm-output.txt` | 64,204 | `d6741543266aba0fce82a66aa84ee55a9a3cbc6b4f96740ef769392542eedc75` | research-data `timesfm/round4/agy-round1-brainstorm-output.txt` |
| `agy-round1-brainstorm-prompt.txt` | 6,927 | `f710709cdf13cb3e9e67194c6fd7e33078177e87ed710e3443955641461165c2` | research-data `timesfm/round4/agy-round1-brainstorm-prompt.txt` |
| `agy-round1-brainstorm-stderr.txt` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | research-data `timesfm/round4/agy-round1-brainstorm-stderr.txt` |
| `agy-round2-pitch-output.txt` | 23,239 | `fe760ec5a8a882e61d8cf6c74251bd20d084f54ec17066cbcf74809d5046d63c` | research-data `timesfm/round4/agy-round2-pitch-output.txt` |
| `agy-round2-pitch-prompt.txt` | 4,495 | `6cbde29243b61eb7331e41fc72cd0e1808976a6cf7ba8eeeb9265b8007a57860` | research-data `timesfm/round4/agy-round2-pitch-prompt.txt` |
| `agy-round2-pitch-stderr.txt` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | research-data `timesfm/round4/agy-round2-pitch-stderr.txt` |
| `analysis-output.txt` | 6,904 | `07a840198efa07ca548a3e5e5893189578adeab724f30cb0ed194dcb8fa7af90` | research-data `timesfm/round4/analysis-output.txt` |
| `analyze_round4.py` | 27,966 | `f2e8f7ae36a4640e960a6d3c15d425f1a225b08f45f58e45cee869f49d8e7bc2` | research-data `timesfm/round4/analyze_round4.py` |
| `cpu_timing.py` | 1,522 | `21a35a026127ffd77ff7d12e03ecc6f8d122677a3ec270eb8ab1333ccbce53db` | research-data `timesfm/round4/cpu_timing.py` |
| `cpu_timing_output.txt` | 138 | `485974aecf06b32cc5c83033a3d92c0efa1442ca7d8fdda4e041620ae362ff44` | research-data `timesfm/round4/cpu_timing_output.txt` |
| `digest.txt` | 26,589 | `fb7c0147c46d6ea473a87ef4fbfe31ffab903bcc5fdf2835cd635176407fdcb6` | research-data `timesfm/round4/digest.txt` |
| `dose_curves.png` | 273,902 | `815f32ef08c8d821deef61d013a288db43409c8da478128d33ccba439c4c3c20` | research-data `timesfm/round4/dose_curves.png` |
| `early_pool.csv.gz` | 1,496,810 | `8fb08caf5bf76389676b1e48077f0acbc4f843c938116fd17e0182858fa1d2e1` | research-data `timesfm/round4/early_pool.csv.gz` |
| `early_pool_with_forecasts.csv.gz` | 1,987,294 | `025dff653d01c20c8a103ba88b5f69f79df2223150993cd2e3fe2d7a04dd252b` | research-data `timesfm/round4/early_pool_with_forecasts.csv.gz` |
| `embeddings4.csv.gz` | 82,902 | `4c3adc48c551b99ae1cbd215039c9801c257e7aa371665bb13085fbba3996ab9` | research-data `timesfm/round4/embeddings4.csv.gz` |
| `example_stock_charts.png` | 194,917 | `1e099b41b49f7f5cccfe2d0fccab71cd2c6fb5c2ac19b93182c6d6f9fcd0deb3` | research-data `timesfm/round4/example_stock_charts.png` |
| `feature_defs4.json` | 11,438 | `0ecd93357452d554c58bc32ec15c92248ca7e6a7f1f33ca47c3733585b58fb15` | research-data `timesfm/round4/feature_defs4.json` |
| `forecasts4.csv.gz` | 17,695,985 | `ab7b02898db7c9c89343694443b04eb2cc76dfa492fb7bc540aebecd9908e34f` | research-data `timesfm/round4/forecasts4.csv.gz` |
| `groups4.csv.gz` | 296,919 | `1f96273ca186738e5e651e4ac67a3f8b7f40bf6d1ed96341d58cc5e232345d97` | research-data `timesfm/round4/groups4.csv.gz` |
| `groups_with_forecasts.csv.gz` | 621,070 | `129c86d3f1471d58978475a07e6705d530fc312804452cc6a470335623777da9` | research-data `timesfm/round4/groups_with_forecasts.csv.gz` |
| `hourly_rows4.csv` | 8,104 | `6cebb44b1e2b37d43d58e993ddd7f674ef519928e607fc8857abcedfdc8bfb0c` | research-data `timesfm/round4/hourly_rows4.csv` |
| `leader_embeddings.csv.gz` | 1,159,157 | `400fc1ccbda62b84484cfd5aa248f54d7e750903582087e920a4d73e05645047` | research-data `timesfm/round4/leader_embeddings.csv.gz` |
| `local_reread.json` | 26,276 | `865cb4d81e58e44306adba642575f3a0288425373760a69ebf294be435a495d9` | research-data `timesfm/round4/local_reread.json` |
| `local_reread.py` | 6,084 | `8ae9191c13de1daae72b28934c60d6084b48b9a5fdf203a8ca91696e3b9aa3b9` | research-data `timesfm/round4/local_reread.py` |
| `local_reread_output.txt` | 9,001 | `6d4f20bb3c73194311877d6d5510c84ed9ac7accd29128652e3a692ce5edca42` | research-data `timesfm/round4/local_reread_output.txt` |
| `market_daily4.csv.gz` | 6,079,266 | `cafe896a305a9f8b0c445cda9aa090374b25ad4365176a471a778d2685881e72` | research-data `timesfm/round4/market_daily4.csv.gz` |
| `meta4.json` | 6,466 | `9e27c3a2d480ed3ffce2197b4e1a62ded8b1665e69d63e133a4d8793bad7b515` | research-data `timesfm/round4/meta4.json` |
| `numbers-digest4.md` | 114,389 | `4a61e6c15e395ebcae3bc191982fa6291f4a523af7248681407f6f57a9344fc3` | research-data `timesfm/round4/numbers-digest4.md` |
| `probe4.json` | 3,167 | `8a45a4227e58ab5f2d0540312fc323e6e020b6649dfb4b0aa867941e046a89c0` | research-data `timesfm/round4/probe4.json` |
| `results_tables.csv` | 8,740 | `a0a508b5e68b47c7bdc2aa846ac68bb5d965f92a2142635957458db392af9cdc` | research-data `timesfm/round4/results_tables.csv` |
| `run-output.txt` | 87,377 | `a3ce27fac0d395a2020086e0d092b03bbfe3f990cbfd8feb307f75cf315c117c` | research-data `timesfm/round4/run-output.txt` |
| `run-output2.txt` | 86,687 | `93518b262e989dbd4f431bf2d7212da8cb5b809133fc46859185d6ca0fd8d93c` | research-data `timesfm/round4/run-output2.txt` |
| `run-output3.txt` | 87,429 | `298007bf9e35ca8ea2de6ce52ee97d704c375130aef20feb5873422bc6936eb9` | research-data `timesfm/round4/run-output3.txt` |
| `run-output4.txt` | 87,457 | `7ca1be570d9223dd19ccee9cc487fb6f7d411ee9041b98f5f4d38296a69b90ad` | research-data `timesfm/round4/run-output4.txt` |
| `run-output5.txt` | 88,273 | `1c923ba9d2b7ed4977af8090eb0987183bcf541ca2e1257fae5977be58b2e524` | research-data `timesfm/round4/run-output5.txt` |
| `run4_chain.sh` | 961 | `d24364bdc83e85eee00167194d292c95c099dcb46787ca18ff553fdac8b15864` | research-data `timesfm/round4/run4_chain.sh` |
| `run_round4_vm.py` | 58,129 | `442679bae561db34453e6c50d3cdf9b071e99408cc81007c2974b69669c022b1` | research-data `timesfm/round4/run_round4_vm.py` |
| `session-log.txt` | 11,620 | `261a7f56d55bba5271669c4890d2902b42e279027d4c8f2431f7d1847adc86f5` | research-data `timesfm/round4/session-log.txt` |
| `setups4.csv.gz` | 35,862,620 | `61d722335469ab5c56d69890cc01837db364fe5fca0f2663c9b0b31491b8ec50` | research-data `timesfm/round4/setups4.csv.gz` |
| `setups_with_forecasts4.csv.gz` | 47,517,111 | `3308e2cfcbafa70ede96907015b5bca8f06574f859adbb2bd957db3c0b103069` | research-data `timesfm/round4/setups_with_forecasts4.csv.gz` |
| `summary4.json` | 300,977 | `9ffcabf9cd69a50432788959436e0780264a11366d3d8541595b9ccf177d2371` | research-data `timesfm/round4/summary4.json` |
| `surprise4.csv.gz` | 303,848 | `e0f80dee17caa022ce64dd123426dc76f1bf9272a8fd1e24f66996b14668a24a` | research-data `timesfm/round4/surprise4.csv.gz` |
| `surprise_with_forecasts.csv.gz` | 1,020,879 | `79d42284c13c7520981a154ab3115191a5b5216d013bd057697daf1808b2f10a` | research-data `timesfm/round4/surprise_with_forecasts.csv.gz` |
| `tonight4.csv` | 44,988 | `590c499afd045d8bf7228f2a32d1ee5524bcb4db4fa6dd01f00b73616be6fd41` | research-data `timesfm/round4/tonight4.csv` |
| `tonight_card4.csv` | 116,112 | `ce967eade75a7b2535419872276d607f67dcccb640d26ed661f40f4be0a5e165` | research-data `timesfm/round4/tonight_card4.csv` |
| `SHA256SUMS` | (manifest) | — | research-data `timesfm/round4/SHA256SUMS`; mirror PR `knowledge/timesfm/sha256_round4.txt` |
