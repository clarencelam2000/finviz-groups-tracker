# Evaluation metrics harness: what every study records (2026-12-20)

**Read this with `knowledge/alpha-study-working-agreement.md` and `knowledge/owner-question-patterns.md`
before any setup, list, scan or feature study.** It is the standard set of measurements. Working agreement
rule 16 has the owner's view on evaluation and success criteria (his words, 2026-12-24); § 7 is our proposed kit. The working
agreement still decides how results are read and reported. Where the two differ, § 5 says which wins.

**The decision rule:** managed R with the EV notes is the main read (working agreement rules 7, 8, 10, 11; pattern 18),
and a "no edge" verdict needs every family in § 7 that applies to the study type flat (owner's yes, 2026-12-24; rule 16).
Lists are tested through entries (rule 10). Everything else in this file describes the path, the market
and the running costs. Pillars 2–3 (MFE / MAE, ATR races) never rank setups whose edge comes from long holds:
the rested leg's winners held a median 52 sessions, past any 20-session window.

**Code:** `scripts/eval_harness.py` (pure functions, tests in `tests/test_eval_harness.py`).
**Worked example:** `scripts/analyze_stockbee_v2.py` runs every pillar on the Stockbee lists, a feature
cohort and the rested-leg trades. Output: `knowledge/stockbee_v2/`. Study: `knowledge/stockbee-v2-harness-2026-12.md`.

## Where it came from

The owner shared a handoff file, "Trading Strategy Evaluation Metrics Harness & Research Rules" (made by
another AI, alongside the Stockbee v2 addendum), and asked on 2026-12-20:

> *"I think the eval metrics harness metrics and info must be added into and committed and saved into our
> codebase so we apply and use these in future as well - under wherever methodology and testing and studies
> guidelines go"*

The metric list below is that file's. The exact definitions, where it left a choice open, are ours and
are marked "our choice".

## 1. Principles

These five are the handoff's "research rules", in our words. They are not owner rulings; where one meets an
owner ruling, § 5 says how the two fit.

1. **Measure the plain baseline first.** Run the simplest form of the signal (the list, or every trigger
   with no extra filter) as the control before adding anything. Our studies already do this; keep doing it.
2. **Test each feature alone first, then stack the survivors** (owner-question pattern 17): winners vs
   losers, bin each feature and check the shape, stack the ones that survive into a points score, drop each
   once (leave-one-out), check by year. What not to do is add five new rules at once and guess afterwards
   which one helped (a machine-searched stack fitted noise in the rested-leg study, −0.23R walk-forward).
   Bucket overlap is a signal, not contamination (rule 2).
3. **Prefer scores and sort orders to stacks of hard cut-offs.** Keep the universe and liquidity as the only
   hard gates where you can; test features as ranks or within-day percentiles so a good setup isn't dropped
   for missing one arbitrary line. When a hard rule wins anyway (the rested-leg label did; its cohort-
   percentile versions didn't help, robustness doc finding 6), keep it and say so.
4. **Long-tail payoffs are the point.** Medians and percentiles are recorded to show how choppy a setup
   feels and what sizing it needs, never as a reason to reject a low-win-rate setup. Same as working
   agreement rule 7.
5. **Test the fill you actually use.** The handoff assumes entries at 3:55 PM ET or in the closing auction,
   which makes C[t] plus 5–15 bps a valid main fill (the owner hasn't said how they fill; our ledger's
   study fill, the close plus 0.02 ATR, is close to it). Run the next open O[t+1] and an intraday buy-stop
   max(O[t+1], trigger) as extra cuts, not replacements.

## 2. The five pillars (record per horizon)

Horizons: **5, 10 and 20 sessions** always; **1 and 3** for follow-through; **40 and 60** for position
trades. For a managed trade (stop + trailing exit), also record the same pillars over the actual hold.

### Pillar 1: the EV notes plus the distribution — `distribution(r, years=, dates=, tail_r=(5, 10))`

Pillar 1 **is** the repo's EV notes (pattern 18, `knowledge/picks-sources/evlib.py` `ev()`) with the
harness's percentiles added. `distribution()` is the one `ev()` for new studies; the older copies stay as
they are. Pass `years=` and `dates=` for every trade set, so the halves, years and streak come with it.

| Metric | Definition |
|---|---|
| n, R per trade, win %, average win, average loss, payoff | as `ev()` |
| 5R+ and 10R+ share (`share_5r`, `share_10r`) | share of trades at or above each (rule 7: the tail is the point) |
| Share of profit from 5R+ (`big_share`) | R from 5R+ trades ÷ R from all winners |
| Halves (`h1`, `h2`) | mean of 2017–21 and 2022–26, NaN under 30 trades (as `ev()`) |
| Years positive, worst year (`years_pos`, `worst_year`) | years with a positive mean, and the lowest yearly mean |
| Longest losing streak (`streak`) | longest run of trades ≤ 0 in entry order |
| Mean and median | arithmetic mean and p50 (the gap between them shows the skew) |
| Percentiles | p10, p25, p50, p75, p90, p95 |
| Max gain, max loss | single best and worst result |
| Win rate | share of results > 0 |
| Average winner, average loser | mean of results > 0 and of results ≤ 0 |
| Payoff ratio | average winner ÷ \|average loser\| |
| Profit factor | sum of wins ÷ \|sum of losses\| |
| Expectancy | win% × avg win − loss% × \|avg loss\| (equals the mean) |
| Tail ratio | p90 ÷ \|p10\| |

Works on % returns and on R alike; for % returns pass `tail_r=()` (the 5R / 10R fields mean nothing there).

**Name map, legacy `ev()` → `distribution()`** (same numbers, different keys; note the win-rate unit):

| `evlib.ev()` | `distribution()` |
|---|---|
| `exp` | `mean` (= `expectancy`) |
| `win` (percent, 0–100) | `win` (**fraction, 0–1**) |
| `avgW`, `avgL` | `avg_win`, `avg_loss` |
| `ge5`, `ge10` (percent) | `share_5r`, `share_10r` (fraction) |
| `big_share` (percent) | `big_share` (fraction) |
| `yrs_pos`, `worst_yr` | `years_pos`, `worst_year` (+ `worst_year_at`, `by_year`) |
| `h1`, `h2`, `streak` | same names |

### Pillar 2: path during the hold (MFE / MAE) — `fwd_window`, `excursions`

| Metric | Definition |
|---|---|
| MFE | max(high over bars t+1..t+k) − entry, in % and in ATR (our choice: the entry bar's own range isn't counted, the fill is its close) |
| MAE | min(low over t+1..t+k) − entry, in % and ATR, reported negative |
| E-ratio | mean(MFE ÷ ATR) ÷ mean(\|MAE\| ÷ ATR) at days 1, 3, 5, 10, 20; where it peaks is where the edge is |
| Time to MFE / MAE | median sessions to the best high and to the worst low inside the window |

ATR is the simple 14-session mean true range read at entry (`analyze_radar_tails.atr`), as in every ledger row.

### Pillar 3: first-passage races — `barrier_race(s)`, `squat`

| Metric | Definition |
|---|---|
| Symmetric race | share reaching +1 ATR before −1 ATR, and share hitting neither (timeout) |
| Uneven races | +2/−1, +3/−1, +2/−1.5, +3/−1.5 ATR |
| Bracket R (`bracket_r_timeout_0`) | R of a fixed stop / target, a timeout counted as 0R; windows that run past the data are left out |
| Squat rate | share closing below the entry day's low within 3 and 5 sessions; share green on day +1 |

Our choices: the window is 20 sessions; a bar that touches both barriers counts as the stop (a daily bar
can't show which came first).

### Pillar 4: against the market, and risk-adjusted — `relative`, `risk_ratios`, `ulcer`

| Metric | Definition |
|---|---|
| Excess return | stock return − SPY over the same days; also − QQQ and − the stock's industry (our choice: the median of its members' returns, the stock included, so one bad print can't swing it). If the stock's return carries trading costs and the benchmark's doesn't, say so: a list's "excess" then starts about one round trip below zero, so read it against the whole-universe control |
| Beta-adjusted alpha | stock return − β × SPY return; our choice: β from the prior 120 sessions of daily returns |
| Volatility-adjusted return | return ÷ ATR% |
| Drawdown and Ulcer index | max fall from a peak, and the root mean square of the drawdown (depth and length together); for trades, on the running sum of R in date order |
| Sharpe and Sortino | mean ÷ std, and mean ÷ downside deviation (Sortino suits right-skewed setups). Our choice: per trade, not annualised, because trades overlap and differ in length. A daily equal-weight portfolio of the signals gets the annualised versions. |

### Pillar 5: running it for real — `operations`

| Metric | Definition |
|---|---|
| Signal count | names a day; share of days with none |
| Concentration | largest one-industry share of a day's names (days with 3+) |
| Turnover | names new since yesterday ÷ today's count |
| Holding overlap | names held at once for a given hold length |
| Entry cuts | C[t] + 5–15 bps (we use 10), O[t+1], buy-stop max(O[t+1], trigger) + slippage |

## 3. Testing a feature

**Run the whole shared list first and add to it:** `knowledge/feature-library.md` (`scripts/analyze_feature_split.py`).

1. **Quintiles inside the day's cohort** (`quintile_table`): each day, rank the cohort (e.g. the top 50 by the
   list's key) by **one** feature, split it into Q1..Q5, and show **all five buckets**: mean and median forward
   return, E-ratio, +2 ATR before −1 ATR. Look for a steady rise or fall, or an inner bucket that wins (an
   inverted U, e.g. Q1 holding dead buyout pins). `monotonic()` labels the shape.
2. **2D grid only after 1D** (`double_sort`): 3 × 3 terciles of two features that each passed alone, to see
   whether the second adds anything or measures the same thing.
3. **Daily rank IC** (`rank_ic`, `ic_summary`): Spearman correlation of feature rank with forward-return rank
   across the day's cohort, then its mean, IC_IR (mean ÷ std) and the share of days above zero. The handoff's
   yardstick for liquid US stocks: a mean of +0.03 to +0.06 is meaningful; IC_IR 0.3–0.5 is steady.
4. **Newey–West t on overlapping horizons** (`newey_west_t`): daily H-day forward returns share H − 1 days,
   which inflates a plain t by about √H. Use lag ≥ H − 1 (9 for 10-day, 19 for 20-day). This is for the daily
   series of a list's or a feature's forward return. It is not a reason to drop or merge trades (working
   agreement rule 6 stands).
   Newey–West replaces the older fix for overlapping windows (the 2026-12-06 rank-new-high study took the
   mean of 10 non-overlapping subsample t-stats) for new work.
5. **More cuts than halves**: the halves (2017–21 / 2022–26) and the tape (QQQ above / below its 200-day, or
   bull / chop / bear) for every headline number, then `scripts/robustness_cuts.py` for the main result:
   odd / even years, leave one year out, 6-month blocks, month bootstrap, random month halves, drop the top
   1 / 3 / 5 stocks. The owner asked for more than halves on 2026-12-20.
6. **Winners vs losers and stacking** (pattern 17): `knowledge/picks-sources/feat*.py`, `mono.py`, `combo.py`.
7. **Facts after entry** (day 1, day 2 close, "did the next session clear the trigger high"):
   `scripts/analyze_r_in_trade.py` is the existing tool. Such a fact is fair for a decision taken at or after
   that close, and is tested as a management rule in R (the rested-leg "next session" result is one).

## 4. What a study records, by study type

On top of working agreement rules 6, 7, 8, 10, 11 and 13. Pillar 1 is always the EV notes (§ 2): call
`distribution(r, years=..., dates=...)` whenever the trade set has years and entry dates, so the halves,
years positive, worst year and the losing streak in entry order are never silently skipped.

| Study type | Main read | Also record | Leave out |
|---|---|---|---|
| Stock setup in R (an entry, stop and exit) | Pillar 1 in R over the managed trade | Pillar 2 E-ratio by day and time to MFE / MAE; pillar 3 squat rate and +2/−1 race; pillar 4 excess vs SPY / QQQ over the hold, beta-adjusted alpha, Sortino, summed-R drawdown / Ulcer; pillar 5 trades a month, zero-signal share, largest industry share, most open at once; entry cuts (close + 10 bps, next open, buy-stop); `robustness_cuts.py` | — |
| Stock list (where to look) | The list **through entries** in managed R, pillar 1 (rule 10) | A fixed-horizon excess read of the list (buy every name at the close, hold h sessions) as an extra view; pillars 4–5 on it | Never the fixed-horizon read as the main one |
| Feature (inside a list or setup) | Pillar 1 by bucket on the setup's managed R; winners vs losers and stacking (pattern 17) | § 3 quintiles, rank IC, IC_IR and Newey–West t on fixed horizons, both halves | The t as a headline (rule 4) |
| Group or theme list (`analyze_signals.py` and kin) | Its existing harness (excess vs the average group, per date) and, for entries, managed R | Pillar 1 fields that apply, halves, tape, pillar 5 counts | Pillars 2–3: they need a stock's high, low and ATR |
| Market-wide gate (a condition every stock shares that day: breadth, tape, FTD; BREADTH-STUDY 2026-12-21) | Pillar 1 on the setup's managed R, trades in vs out of the gate, **on the list the owner trades** (today the radar Top RS list) | A price-only twin of every breadth or composite rule (e.g. "QQQ 8% off its high" for a washout, "QQQ RSI > 70 and no 8% drawdown in 120 sessions" for late overheat); the dose curve of the level; a fair control period for any "after X, Y happens" claim (compare with other weeks like it, e.g. any week QQQ was 10%+ off its high, not the week that produced the reading); pillar 2 MAE and the summed-R drawdown of trades taken under the gate | Rank IC and quintiles inside a day (every stock has the same value) |

Every study type above also ends its report with a **Where each finding goes** table (working agreement rule 15,
FACT-BAR): one row per finding, not only the one the study was about, with its baseline, the floors and checks it
passed, failed or never had, where it goes (billboard, card, marker, fact, Lab, nowhere) and when the owner was
told. A market-wide finding that earns the billboard is added as one sign: `docs/CLAUDE.md` § Billboard signs.
The session's last message to the owner names the findings he hasn't heard ("Found along the way").

## 5. How this sits with the owner's earlier rulings

The working agreement records rulings in the owner's own words. This file adds measurements; it doesn't
take any ruling back. Until the owner says otherwise, studies apply both like this:

| Harness says | Earlier ruling | How studies apply it |
|---|---|---|
| Newey–West t ≥ 2.0 is the minimum bar; 2.5–3.0 out of sample before live risk | Rule 4: no publication vocabulary, no p-values as the headline. Rule 9: a check is not a veto. | Compute and show the t and the IC in one line per feature. They rank features and flag ones that are likely noise. They don't veto a setup, and they're never the headline. |
| Fixed-horizon forward returns (5 / 10 / 20d) | Rule 8: a trader's entry is tested as a managed trade in R. Rule 10: a list is tested through entries, never as "buy every name at the close" | Lists are tested through entries in managed R. A fixed-horizon excess read of a list is an extra view, never the main read. Features get fixed horizons for § 3, beside their bucket results in managed R. |
| Keep an untouched out-of-sample period | Rule 9: tune openly; halves are a check | Tune openly, then show the halves and a walk-forward pick where one is cheap (the rested-leg dry-up cut-off). |
| Score and sort, no boolean stacks | Studies found hard labels that work (rested leg); rule 2 and pattern 17(c) stack features that survive | Test each feature alone, then stack the survivors. Keep what wins and say which. |
| Long-tail payoffs (principle 4) | Rule 7: never penalise the tail; pattern 18: EV notes on every row | Agree. Pillar 1 carries the tail fields; nothing is capped, trimmed or winsorised. |
| Overlap-adjusted t for H-day returns | Rule 6: every valid trigger is its own trade; never dedupe or merge overlapping trades | Newey–West corrects the t of a daily series only. Trade sets stay as they are. |

Whether a Newey–West t ≥ 2 should become a gate is the owner's call; it would reverse rule 4 for features.
The change would be: in `analyze_stockbee_v2.section_b`, a feature that misses |t| ≥ 2 on the 10-day IC is
dropped instead of shown.

## 6. Survivorship and universe

The handoff accepts a small survivorship bias for a $100M+ daily-dollar-volume universe over 2–5 years
(takeovers, rare large-cap collapses) and requires survivorship-free data for sub-$10M small caps. Our bars
are today's radar member lists (~2,300 $1B+ names) over 10 years, so the bias is larger than the handoff's
case. State it once per study and move on (working agreement rule 9).

**Sign flips between lists (BREADTH-STUDY, 2026-12-21).** A gate can read opposite ways on two stock
lists: NDX % above the 50-day ≥ 80 was −0.12R on index-member Top 20 RS entries and +0.68R on the radar
list, and "late overheat" −0.44R vs +0.20R. When the base lists differ, the list the owner trades is the
main read; the other is the sibling (pattern 8). Say the base list's own R next to every gate result.

**Third-party data with history (BREADTH-STUDY).** Before backtesting on a vendor's history files, check
whether past values are rewritten (compare an early copy with today's, or its git history) and whose
member list built them. DeanFi's advance-decline history is rebuilt from today's S&P 500 every run and 17%
of dates moved more than 2 points; the study rebuilt the measures from point-in-time members instead.

## 7. Claude's default metric kit (ours, not the owner's words; item 8 applied on his yes, 2026-12-24)

Why it exists: the owner's view (working agreement rule 16, his words, 2026-12-24) that our results are only as
good as our evaluations and success criteria, and that a real edge must not be marked a false negative
because of our own criteria. This menu was proposed in chat on 2026-12-24 for the leader pullback health check
and as the default kit for studies after it. It is ours: don't quote any item as his words. His reply on 2026-12-24 is in working agreement rule 16.

1. **Path:** a new high within 20, 60 or 120 sessions; half or all of the pullback won back; up X ATR before down Y ATR.
2. **R outcomes:** the 0.1 ATR stop, a wider stop under the pullback low, and exits on the 21EMA, the 50MA or a trailing stop.
3. **Distribution:** min, median, mean and max, plus skew, the odds of a 2x leg, and the worst drawdown before the win.
4. **Time and opportunity cost:** days to a new high, return per day held, and the result against QQQ, the stock's group and the next-best leader.
5. **Leadership itself:** whether it is still in the top RS ranks 4, 8 and 13 weeks later, and whether the RS line makes a new high before price.
6. **Trader-side:** how many good entries it gives after the flag, and what a false alarm costs compared with a missed exit.
7. **Ranking quality:** lift in the top decile, precision in the top 10 and 20, and calibration, split by market regime and tested walk-forward.
8. **Rule (applied on his yes, 2026-12-24):** no "no edge" claim unless every family is flat, plus a table of what was tested and what wasn't.

**Settled (2026-12-24):** item 8 sat against this file's old decision rule ("managed R with the EV notes decides").
Asked whether to merge the rewording so path results can count too, the owner answered "Yes merge it". So managed R
is the main read, but a "no edge" verdict needs every family that applies flat: a path, leadership or ranking result
counts even when managed R is flat (the divergence follow-up's index result, a path read the mean return missed, is
that case). Rule 10 still stands: a list is tested through entries, and § 4's "Leave out" column still says which
read is never the main one. For a market-wide gate, family 7's within-day lift can't be computed (§ 4), so "every
family" means every family that applies to the study type.

**Trims and shuffles (owner, 2026-12-24, working agreement rule 17):** take out as many worst as best trades, stocks or stretches; report it and the shuffle share as footnotes. Neither decides alone.
