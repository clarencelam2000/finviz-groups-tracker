# Rested-leg label: other ways to cut the history, and Gemini's addendum (STOCKBEE-ROBUST, 2026-12-20)

> **2026-12-31, companies as they were:** quiet rests with QQQ over its 200-day made **+1.06R** a trade since 2018 (194, one at a time), heavy ones −0.27R. The +6.47R / +5.93R / +3.27R below count overlapping trades on today's
> companies, with RIOT and AXTI entering under $1B. The app quotes the dated numbers: `rest-takeoff-2026-12.md`.

Research only. Nothing here goes into app copy as a verdict unless it passes the bar (working agreement rule 15; root CLAUDE.md § The app shows facts).
Written so another session can rerun every number, review the method and change it. Parent studies:
`knowledge/stockbee-momentum-rank-2026-12.md` § 5 (the label, ledger row 111) and
`knowledge/rested-leg-features-2026-12.md` (winners vs losers inside the label).

Code: `scripts/robustness_cuts.py` (the cuts, pure functions, tested in `tests/test_robustness_cuts.py`),
`scripts/analyze_rested_leg_robust.py` (sections A–G), `scripts/analyze_rested_leg_features.py` (builds the
trade table with the addendum's features), `scripts/analyze_rested_leg_outcomes.py` (§ Outcomes). Outputs:
`knowledge/rested_leg/robust_out.txt`, `outcomes_out.txt`, `outcomes.json`. Ledger rows 122–126 (source [j]).

**Start here if you are another session picking this up.** This file is the entry point for the whole
Stockbee / rested-leg line of work (2026-12-19 → 20). Read it, then § Outcomes, § The app (live), § Reviews,
and the parent docs it names. Everything is rerunnable from the cached bars (§ Rerun).

## The asks (owner, 2026-12-20, his words)

- "write up detailed methodology, findings, etc enough that another Claude can replicate, review, revise"
- On the second handoff ("Stockbee Momentum Ranking Quant Addendum", Gemini): "take a look and do
  whatever you need to do with it ... don't be afraid to try anything and everything"
- "if our blind testing methodology and cutting between years might be kind of flawed or can at least try
  other cuts, rather than first five years and next five years"

The addendum is quoted material: its features and guardrails were tested, its claims were not taken as
findings. It says itself that its example thresholds (contraction < 0.65, dry-up < 0.70, CLV > 0.5,
RVOL > 2) are low confidence and should not be used; it recommends ranking within a top-100 cohort instead.

## Headline

**1. The owner's worry about the halves is right, and the fix is not more cuts.** One split (2018–21 vs
2022–26) can put one lucky stretch on either side, so the suite below adds seven other cuts. But the
robust hill climb over all 105 features (section E) found a rule that passes EVERY cut in sample (both
halves, odd and even years, worst year-out +7.52, bootstrap P 1.00, random halves 0.99, drop the top 5
stocks still +0.28) and then lost money walk-forward: **−0.23R over 166 trades vs +1.69R for the plain
label** in the same years. Cuts of the data a rule was picked on are not blind, however many there are.
What is blind: a rule or threshold fixed before looking, or one picked on earlier years only and scored
on the next year (walk-forward). The cuts are for asking how a result depends on when and on whom.

**2. The addendum's volume dry-up is the best thing in it, and it survives a blind threshold pick.**
Mean volume of the last 5 sessions ÷ mean of the 15 before them, ≤ 0.8, at the prior close, inside label
& Top 20 RS: **+5.93R over 252 trades vs +3.27R for the label** (ledger row 122). It passes every cut:
halves +2.71 / +2.41 edge, odd / even +1.89 / +3.37, worst year-out +1.63, 7 of 8 years, bootstrap
P 1.00 (5th–95th +0.83 to +4.72), random halves 0.99, drop top 1 / 3 / 5 stocks +1.71 / +0.66 / +0.35.
Picked walk-forward from a fixed grid (0.5–1.2) on earlier years only, the cut-off came out 0.8 in every
test year from 2021 on, and scored **+3.58R over 185 trades vs +1.69R for the label in 2021–26**; the
label's other 217 trades in those years made **+0.08R** (row 123). In those years, the label's edge is the
dry-up subset.

**3. The cut-off is a plateau, not a point, but the addendum's own 0.7 is off it.** Edge vs the label:
≤ 0.6 +0.45, ≤ 0.65 +0.23, ≤ 0.7 +0.93 (halves −1.99 / +2.86), ≤ 0.75 +2.69, ≤ 0.8 +2.67, ≤ 0.85 +1.97,
≤ 0.9 +1.39, ≤ 1.0 +0.83. The band (0.7, 0.8] holds +9.23R a trade over 87 trades, and NIO (+332R) and
RIOT (+156R) are most of it. Without NIO, AXTI and RIOT, dry-up ≤ 0.8 still beats the rest of the label
(+1.43R vs +0.77R, edge +0.66, both halves, bootstrap P 0.96): it shrinks, it does not flip.

**4. My earlier 3-day / 50-day dry-up (row 119, +7.89R on 114) has the bigger number and the weaker
evidence.** Bootstrap P 0.93, random halves 0.74, drop top 5 −0.39; picked walk-forward its cut-off
moved (0.7, 0.6, 0.6, 0.6, 0.6, 0.5) and left 40 trades in six years. Without NIO, AXTI and RIOT it holds
better than the addendum's (+2.35R vs +0.77R). Both say the same thing (a rest on light volume); the
addendum's form is the one to trust for a fixed rule.

**5. Buying the next open instead of the trigger close changes nothing.** The addendum asked for this as a
guardrail against close-to-close fills. Label & Top 20 RS: +3.36R (473) at the open vs +3.27R (522) at
the close (row 124); with the dry-up +6.12R (226) vs +5.93R (252). The open skips the trades that open at
or below the stop, so n drops.

**6. The rest of the addendum did not help or was carried by a few stocks.** Cohort-percentile versions
were weaker than fixed thresholds for every read tried (dry-up: edge +1.15 vs +2.67). CLV ≥ 0.5 at the
prior close hurt (−0.72). Up/down volume, median $ volume and ATR-scaled momentum (C − SMA40)/ATR did
nothing (the last had no trades at ≥ 4, because the gate caps extension). Range contraction ≤ 0.8 and the
5-day CLV looked good (+2.48, +2.64) but lost money with the top 3 stocks out. RVOL ≤ 0.8 (a quiet prior
day) passed most cuts (+1.79, bootstrap 0.98) and went to zero without NIO, AXTI and RIOT.

**7. Machine search still loses to the hand-picked label.** Robust climbs per family, walk-forward, vs the
label's +1.69R in 2021–26: volume +0.47R (expanding) / +1.24R (sliding 4-year); addendum features
+1.73R / +0.70R; tape +1.48R / +1.04R; all 105 features −0.23R / +1.17R. Only the addendum family's
expanding run matched the label, and its rules changed every year.

**8. Market conditions: QQQ above its 200SMA is the one tape rule that holds, and it is small because the
label almost never fires below it.** Label & Top 20 RS with QQQ above its 200SMA: +3.57R (477); below:
+0.04R (45, and 29 of those in 2022). With the dry-up: +6.47R (228) above vs +0.79R (24) below (row 126).
Inside the label the edge is steady but small (+0.30; bootstrap P 0.99, random halves 0.96; it "wins"
only 3 of 8 years because in most years every label trade is already above), since it removes 9% of trades: the label needs a stock near its high after a 90% leg, which
is rare in a bear market, so it filters itself. The shorter tape reads did not separate: with the dry-up,
QQQ below its 50SMA +6.84R (49) and below its 21EMA +5.76R (60), about the same as above. Breadth above
the 50SMA ≥ 70% looked better (+5.08R vs +2.68R) but is not monotone at 30–50%. The tape-family climb
lost walk-forward (headline 7). So: QQQ above its 200SMA as an on/off switch, nothing finer.

## Outcomes: what trading it felt like (`analyze_rested_leg_outcomes.py`, owner ask 2026-12-20)

Owner: "It's real but streaky ... Say more? Give me all the deets", "which combination or combinations",
"which factors seem to boost EV". Every combination's trades in date order, 1R risk each, every trigger
counted (full output: `knowledge/rested_leg/outcomes_out.txt`).

| Combination | n | ~/yr | R/trade | median | win | avg win | 10R+ | top 5 trades' share | longest losing run | deepest fall |
|---|---|---|---|---|---|---|---|---|---|---|
| All Top 20 RS U&R | 6,332 | 704 | +0.48 | −1.04 | 12.2% | 12.84 | 3.7% | 27% | 168 | −1,105R |
| Rested leg (row 111) | 522 | 58 | +3.27 | −1.04 | 17.2% | 24.82 | 7.3% | 49% | 40 | −112R |
| + QQQ > 200SMA | 477 | 60 | +3.57 | −1.04 | 17.2% | 26.62 | 7.5% | 49% | 54 | −119R |
| + quiet (row 122) | 252 | 28 | +5.93 | −1.04 | 19.0% | 36.42 | 10.7% | 56% | 41 | −50R |
| + quiet + QQQ > 200SMA (row 126) | 228 | 28.5 | +6.47 | −1.04 | 18.9% | 39.64 | 11.0% | 57% | 48 | −62.5R |
| rested leg WITHOUT quiet | 270 | 30 | +0.78 | −1.04 | 15.6% | 11.56 | 4.1% | 113% | 31 | −76R |

Row 126 in more detail: losers out in a median 2 sessions, winners held a median 52; without the best 10% of
trades the rest average −0.64R; median 3 trades between 10R+ winners (longest gap 51); 88 distinct stocks;
first entry per stock per 60 days only: +5.75R over 122. **2020 and 2025 made 95% of the R**; the other six
years made +0.56R a trade over 125 trades (the whole Top RS list: about −0.05R in those years). Calendar years
that lost: 2018, 2021, 2023 (2022 had no trades: QQQ below its 200-day). A resampled 28-trade "year" ended below
zero 7.7% of the time, but that resamples trades independently and ignores clustering: quote the calendar fact.

Boosters inside the label (with / without, then the same with NIO, AXTI, RIOT removed):
- quiet volume +5.93 / +0.78; ex-top-3 +1.43 / +0.18 → real (and picked walk-forward, § F).
- QQQ > 200SMA +3.57 / +0.04 (45 trades, 29 of them 2022) → a market switch, not a per-stock booster.
- RS rank ≤ 10 +4.43 / +1.20; ex-top-3 **+0.47 / +1.26 (reverses)** → don't show or use.
- price ≤ $20, RVOL ≤ 0.8, breadth50 ≥ 70%: big with the top 3, nothing or reversed without → no.
- Booster count (quiet, QQQ): 0 of 2 −0.82R (21 trades), 1 of 2 +0.90R (273), 2 of 2 +6.47R (228). With RS ≤ 10
  as a third, 3 of 3 +9.08R (143): not used, because RS ≤ 10 fails without the top 3.

## Reviews (2026-12-20)

The owner asked for reviewers, advisors and mock users before the app surface was built. Four subagents
read a design brief (`knowledge/rested_leg/surface_brief.md`) and the outcomes; their reports are
summarised in `knowledge/rested_leg/surface_reviews.md`. Role-played, not real users. What changed:
- No A/B/C tiers (quant): two states, "quiet rest" and "volume still heavy"; QQQ below its 200-day greys both.
- Never show the average alone: always with the typical trade (−1R), "4 in 5 lost", the lumpy years, the
  longest losing run.
- Trigger levels as prices the evening before (the owner is in Hong Kong; the US close is 5am there); a
  chart overlay of the leg, the rest and the lines; a live, never-edited signal log.
- Not built yet (next): a 15:30 ET push when a forming setup is dipping under its line; a "signals you
  skipped" tally from the log; a sell-at-+5R/+10R counterfactual (needs each trade's best R, not in the tables).

## Before a pitch (quant reviewer, ranked)

1. Rerun row 126 on a point-in-time universe that includes delisted stocks (survivorship sits under the tail).
2. Portfolio simulation: fixed % risk, open-position cap, one entry per leg, real overlap, % drawdown, a
   stock-clustered bootstrap. A 48-trade losing run at 1% risk is roughly a 40% drawdown.
3. Months of the live signal log (`data/themes/rested_signals.csv`, from app PR #617).

## The app (live, PR #617)

`scripts/theme_radar.py` (radar schema 8) computes the setup each evening: `rested_leg_item()` and
`rested_legs()` (constants `RL_*`), states running / forming / triggered, trigger lines, the quiet read, the
study's ATR (simple 14-session mean true range) for the gate and the stop cap. On the cached bars it
reproduces all 522 study trades of row 111 (same line, same quiet flag), given the RS rank. Differences: the
live RS rank is tonight's radar (the study's list used the radar one session older). `market_state.py` adds
`above_sma200`. Triggered rows are appended to `data/themes/rested_signals.csv`. The PWA (`RESTED_*` in
`docs/index.html`) shows a chip, a card (story, what to look for with prices, the reads, the history block
from `RESTED_HISTORY`, which copies this file's numbers: update both together), a Today card, a chart
overlay, a Positions line and a Guide entry. The owner relaxed the facts-only rule for this setup
(root CLAUDE.md § The app shows facts). Preview: the examples artifact's "In the app" page.

## Method

### Data and trades (shared with the parent studies)

- Bars: 10 years of daily OHLCV for the radar universe, cached once as JSON per symbol in
  `/tmp/bars10y` (saved as `stockbee/cache/bars10y.tar.gz` in the project files folder, 130 MB). Nothing
  here fetches.
- Trade (ledger columns "setup" to "exit"): any U&R (undercut and reclaim of the prior low, EMA9, EMA10,
  EMA21 or SMA50) on the trigger day, EMA9 and EMA21 rising, buy the trigger close, stop at the trigger
  day's low, stop ≤ 1 ATR, exit on a close below the 50SMA, 0.02 ATR slippage a side, 120-session cap,
  R uncapped. Re-entries count as their own trades. Every feature is read at the prior close.
- Label (row 111): in the gate, at the prior close: 40-day high ≥ 1.9× 40-day low, ≥ 3 sessions since the
  10-day high, no single day's log gain ≥ 60% of the 40-day log move. Top 20 RS = radar RS rank ≤ 20.
- Two trade tables, both rebuilt from the cache by the scripts named in Rerun:
  - `triage_trades.pkl` (every Top 20 RS trigger, ~28 MB): section A.
  - `rl_trades.pkl` (every labelled trade over every gated name, 1,076 rows, ~105 features plus `r_s50`,
    `r_open`): sections B–F. Top 20 RS rows: 522 with `r_s50`.

### The addendum's features as built (`analyze_rested_leg_features.py`, `build()`)

| Column | Definition | Note |
|---|---|---|
| `clv` | ((C − L) − (H − C)) / (H − L), −1 to +1 | NaN on a zero-range bar |
| `clv5` | 5-session mean of `clv` (≥ 3 values) | |
| `contr5_20` | mean true range of 5 sessions ÷ of 20 | simple means, not Wilder; the addendum's ATR5/C ÷ ATR20/C, the C cancels |
| `vdu_add` | mean V[t−4..t] ÷ mean V[t−19..t−5] | the addendum's "flag volume dry-up" |
| `updn_vol20` | volume on up closes ÷ volume on down closes, 20 sessions | |
| `rvol` | V ÷ 20-session mean V (bar included) | |
| `vnm10/20/40/120` | (C − SMA_n) ÷ ATR | ATR as in the ledger (14-session) |
| `mdv20` | 20-session median of C × V, $M | |
| `gap_open` | O ÷ prior C − 1 | |
| `pct_vol_dry3`, `pct_vdu_add`, `pct_contr5_20`, `pct_clv`, `pct_vol_dry`, `pct_tight5` | percentile rank of that read among the day's top 100 by RS inside the pre-filter | the addendum's cohort ranking |
| `r_open` | same trade bought at the next session's open, same stop, stop checked on the entry day; NaN if it opens at or below the stop | the addendum's fill guardrail |

All are taken at index p = j − 1 (the prior close) like every other feature; `r_open` is the only column
that uses session j + 1.

### The cuts (`robustness_cuts.py`)

Every check compares a rule (a subset of trades) with its base (all the trades it is picked from), in R
per trade. "Edge" = rule mean − base mean, with the rule's trades inside the base, so it understates the
rule against the rest.

| Cut | What it is | What it answers |
|---|---|---|
| halves | edge in 2018–21 and in 2022–26 | the repo's old check |
| odd / even | edge in odd years and in even years | the same with the years interleaved, so 2020 and 2025 can't both be "the first half" |
| worst year-out | the edge with each year removed in turn; the lowest, and which year | how much one year carries |
| years won | years with ≥ 5 rule trades where the edge is > 0 | how often it works |
| 6-month blocks | the same in 6-month blocks (≥ 5 rule trades) | finer than years |
| bootstrap | resample calendar months with replacement 2,000 times (seed 11); share where the rule beats the base, and the 5th–95th percentile of the edge | months, not trades, are the unit, because trades in a month move together |
| random halves | split the months at random into two halves 500 times; share where the rule wins in both | "halves" without choosing where to cut |
| drop top 1 / 3 / 5 | the edge with the rule's top stocks by summed R removed from rule and base | concentration (working agreement rule 7: report it, never trim it out of a headline) |

None is a veto (working agreement § 9). The blind checks are separate:

- **Walk-forward rule climb** (`walk_forward`): for each test year 2021–2026, climb on the earlier years
  (expanding) or on the four before (sliding), apply the rule to the test year. Robust climb objective:
  the worst of the four split edges (h1, h2, odd, even), n ≥ 100 and ≥ 20 trades in each split, up to 3
  thresholds from decile edges (`climb_robust`).
- **Walk-forward threshold** (`walk_forward_threshold`): one feature, `<= t`, t from (0.5, 0.6, 0.7, 0.8,
  0.9, 1.0, 1.2); each test year takes the t with the best R per trade on the earlier years (≥ 30 trades).

### What I chose, and where the choices came from

- CANDIDATES in the robust script use round numbers and the addendum's own framing, chosen before
  section B was run: 0.7 for my 3-day / 50-day read (the earlier study's), 0.8 for the 5-session reads,
  0.3 for the cohort percentiles, 0.5 for CLV, 1.2 for up/down volume, 4 for (C − SMA40)/ATR, $50M,
  $20, RS rank 10.
- 0.8 for the addendum's dry-up was one of those round numbers. The dose curve in section F was run
  after it, and showed 0.8 at the top of a plateau (0.75–0.85). That is why the walk-forward threshold
  check exists: it picked 0.8 from 2018–2020 data alone.
- About 30 candidate rules were tested in B and F. At that count a bootstrap P of 0.93–0.98 is
  expected somewhere by chance; P 1.00 with a walk-forward confirmation is the bar used here.
- The robust-climb objective (worst split) was mine, picked to answer the owner's point about halves.

### Not done, open for review

- The dry-up outside the label (all Top 20 RS trades): the triage table does not carry `vdu_add`. The
  earlier study found the 3/50 read did nothing outside the label (+0.36R); the addendum's form is
  untested there.
- Survivorship: today's member lists. The tail is a few dozen trades in about 20 stocks; NIO, AXTI and
  RIOT are the largest share in every table.
- 2023 lost money with or without the dry-up (−1.22R, 19 trades), and 2021 too; the blind result rests
  on 2022, 2024, 2025 and 2026.
- No sizing, no open-position limit, no portfolio test.

## Results tables (from `robust_out.txt`)

Section A, the label vs every Top 20 RS trade (base +0.48R):

| Rule | n | R | edge | halves | odd / even | worst year-out | boot P | rand halves | drop top 5 |
|---|---|---|---|---|---|---|---|---|---|
| label (row 111) | 522 | +3.27 | +2.78 | +4.55 / +1.78 | +2.29 / +3.14 | +1.62 (2020) | 1.00 | 0.99 | +0.24 |
| big leg alone | 1,205 | +2.29 | +1.80 | +3.80 / +0.89 | +1.50 / +2.03 | +0.95 | 1.00 | 1.00 | +0.18 |
| rested alone | 2,891 | +0.86 | +0.38 | +0.33 / +0.41 | +0.25 / +0.48 | +0.28 | 1.00 | 1.00 | +0.14 |

Section B, single reads inside label & Top 20 RS (base +3.27R):

| Read | n | R | edge | halves | odd / even | boot P | rand halves | drop top 5 |
|---|---|---|---|---|---|---|---|---|
| addendum dry-up ≤ 0.8 | 252 | +5.93 | +2.67 | +2.71 / +2.41 | +1.89 / +3.37 | 1.00 | 0.99 | +0.35 |
| 3-day / 50-day ≤ 0.7 | 114 | +7.89 | +4.62 | +1.64 / +7.06 | +5.42 / +4.03 | 0.93 | 0.74 | −0.39 |
| price ≤ $20 | 185 | +8.30 | +5.03 | +6.28 / +4.31 | +5.15 / +5.00 | 1.00 | 0.99 | −0.05 |
| RVOL ≤ 0.8 | 291 | +5.06 | +1.79 | +1.94 / +1.43 | +1.11 / +2.37 | 0.98 | 0.95 | −0.33 |
| RS rank ≤ 10 | 334 | +4.43 | +1.16 | +1.80 / +0.61 | +1.16 / +1.19 | 0.98 | 0.94 | −0.45 |
| range contraction ≤ 0.8 | 87 | +5.75 | +2.48 | +3.02 / +0.97 | +1.28 / +3.38 | 0.82 | 0.55 | −1.94 |
| CLV 5-day ≥ 0.2 | 79 | +5.91 | +2.64 | +3.14 / +1.64 | +1.33 / +3.65 | 0.78 | 0.49 | −1.68 |
| dry-up, cohort pct ≤ 0.3 | 242 | +4.42 | +1.15 | +0.08 / +1.66 | +1.86 / +0.64 | 0.86 | 0.65 | −0.04 |
| QQQ above its 200-day | 477 | +3.57 | +0.30 | +0.07 / +0.31 | +0.20 / +0.41 | 0.99 | 0.96 | +0.03 |
| up/down volume ≥ 1.2 | 406 | +3.17 | −0.09 | −1.62 / +0.78 | +0.86 / −0.79 | 0.50 | 0.00 | −0.07 |
| CLV ≥ 0.5 | 92 | +2.54 | −0.72 | +0.17 / −1.26 | −2.75 / +0.54 | 0.32 | 0.00 | −2.31 |

Price ≤ $20 is as strong as the dry-up on the time cuts and falls apart on the stock cut; it is the same
few small caps. Dry-up ≤ 0.8 and price ≤ $20 together: +13.90R over 96 trades, drop top 5 +0.18 (run by
hand, not in the script; not a candidate).

Sections D, F and G are quoted in the headline; section E's climbed rules and their year-by-year
walk-forward rules are in the output file.

## How to revise

- Add a read: compute it in `build()` of `analyze_rested_leg_features.py` at the prior close, rebuild
  the trade table (Rerun step 2), add it to CANDIDATES (with the threshold fixed before running) and,
  if it belongs to a family, to FAMILIES.
- Add a cut: a pure function `(d, m) -> dict` in `robustness_cuts.py`, called in `suite()`, printed in
  `fmt()`, with a test in `tests/test_robustness_cuts.py`.
- Change the trade: the label and trade rules live in `analyze_momentum_rank_triage.py` (TUNED,
  EVENT_GAP) and in `work()` of the features script; both tables must be rebuilt.
- Report a new result with its walk-forward or its pre-set threshold, not with the cuts alone.

## Rerun

```bash
git fetch origin research-data:refs/remotes/origin/research-data && git archive origin/research-data bars10y | tar x -C /tmp && cat /tmp/bars10y/bars10y.tar.gz.part-* | tar xz -C /tmp   # frozen copy in the repo (knowledge/findings-index.md § Data); same file as the quant channel's cache
# or, from the quant channel folder: tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp                       # the bar cache; no fetching
python3 scripts/analyze_momentum_rank_triage.py --bars-cache /tmp/bars10y --out knowledge/stockbee > knowledge/stockbee/triage_out.txt   # ~2 min, writes triage_trades.pkl
python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg > knowledge/rested_leg/rl_out.txt      # the longest step; writes rl_trades.pkl
python3 scripts/analyze_rested_leg_robust.py --triage knowledge/stockbee/triage_trades.pkl \
    --label knowledge/rested_leg/rl_trades.pkl > knowledge/rested_leg/robust_out.txt
python3 scripts/analyze_rested_leg_outcomes.py --triage knowledge/stockbee/triage_trades.pkl \
    --label knowledge/rested_leg/rl_trades.pkl --json knowledge/rested_leg/outcomes.json > knowledge/rested_leg/outcomes_out.txt
python3 -m pytest tests/test_robustness_cuts.py -q
```
To skip the rebuild, use the copies in the project files folder: `stockbee/momrank/triage_trades.pkl`
and `stockbee/momrank/rl_trades.pkl` (or `--trades-in` on the features script). The pickles are not
committed. Check figures: section A's first row n 522, rule +3.27; section B's addendum dry-up row
n 252, +5.93; section F's vdu_add walk-forward "picked n 185 +3.58R vs label n 402 +1.69R"; outcomes row 126 "n 228 (~28.5 a year) +6.47R". The bootstrap
and random halves use seed 11, so they repeat exactly.

Who ran what: every number here came from the main session's scripts above. The four reviewer subagents (§ Reviews) read the brief and outputs and produced no numbers.
