# Task: dynamic risk per trade, tested in the account (leader-greens next/sizing, 2026-12-24)

> **Erratum (review, 2026-12-24; this report is otherwise the study's unchanged text).** (1) On the break lists the stop
> width is read from the E5 fill day's full low, known only at its close; on 72% of fills the day opened at or above the
> prior low, so the low came after the fill. With a width known at the fill the stop-width rule makes 28.3% CAGR, MAR 0.83
> vs flat 0.81 (matched +0.00); on the Lab list, where the stop is known at entry, ≤ 0.5 ATR is +0.33R vs +0.62R. The
> stop-width, combo and learned results below are not yet live-knowable. (2) "Drop top 3" removed the list's 3 best
> signals by R, not the account's 3 best trades; on the Lab list it was a no-op. Fixed and rerun (other columns reproduced
> exactly): all-breaks stop width 45.7% / MAR 1.24 vs flat 23.5% / 0.60; combo MAR 1.33 vs 0.60; 3+ greens throttle 0.87
> vs 0.73; Lab breadth 0.54 vs 0.27; Lab checklist 0.44 vs 0.27. `chosen.csv` and `tables.md` here carry the fixed
> columns. Details: `knowledge/leader-next-2026-12.md` § 2 and `sizing/review/review.md`.

Research only. **Owner rule:** he risks less than 0.5% of the account per trade, at most; never 1% (his words). So every
rule here sizes each trade between a floor and **0.5%, never above**: floor 0.2% (main) or 0.1% (variant).
**Owner idea under test (his words):** "not every trade needs to be 0.5% risk, maybe some can be 0.2% or 0.3% ... based on
RS score, different features, checks that we have championed in Lab tab, market conditions, last ten trades, last twenty
trades, current week batting avg, which type of entries are working better". **Every rule, threshold, mapping, split and
test below is ours.** Account rules are `../portfolio/sim_portfolio.py`'s, unchanged and reproduced exactly (all breaks
0.5%: 27.4% CAGR / −33.9% DD; 3+ greens 38.8% / −39.2%; all breaks 0.25%: 32.9% / −26.2%). Survivorship: today's names
only, so read gaps between rules, not CAGR levels.

## Headline

Three lists (all 15% leader breaks, E5 U&R, 4,986 signals; the 3+-green-flag subset, 2,521; the app Lab's Top 30 RS
U&R rows, 9,140), 7 rule families (each with many settings, both directions, two floors), 855 account runs, each rule's setting picked on 2018–21 and 2022–26 left untouched,
200-shuffle test, matched-risk flat, drop-top-3, Monte Carlo.

1. **The first lever is the average risk, not the rule.** With his 0.1 ATR stop the 25% position cap sets most sizes, so
   a lower flat risk buys more names, not smaller bets. All breaks: flat 0.2% → **32.0% CAGR, −25% DD, MAR 1.30, P(30%
   DD) 2%** vs flat 0.5% → 27.4%, −34%, MAR 0.81, P(30% DD) 67% (month-block Monte Carlo). 3+ greens: flat (MAR 0.97–1.07
   from 0.2% to 0.5%). Lab Top 30: 0.4–0.5% is best (MAR 0.36–0.40); lower hurts. So every rule is judged against the
   **flat run at the same average risk** (matched flat), not only against 0.5%. Most single rules lose that test.
2. **What beat matched flat, in both halves and against 200 shuffles:**
   - **Stop-width tiering on the break lists** (stop ≤ 0.7 ATR → 0.5%, wider → 0.1%): all breaks **51.1% CAGR, −33% DD,
     MAR 1.53** (matched flat +0.40; 2022–26 MAR 1.21 vs 0.66 at flat 0.5%, matched +0.10; shuffle 100th pctile; drop the
     3 best signals: 46% CAGR vs 23% flat 0.5%). 3+ greens 47.4% / −35% / MAR 1.36 vs 38.8% / −39% / 0.99. Trade level
     ≤ 0.7 ATR +0.91R vs −0.35R, both halves. **Flattered by daily bars** (the fill day's low is known at the close; the
     study's hourly recheck of its stop ≤ 0.5 ATR cell kept +1.36R of +1.63R with the stop known at the fill). On the Lab list (stop known at entry)
     it does nothing.
   - **Combination on all breaks** (stop width + high-VIX press + strategy-stream + journal, mean of tiers, floor 0.1%):
     **43.3% CAGR, −25% DD, MAR 1.71, Sharpe 1.37, worst 12 months −10%, P(30% DD) 3%**; 2022–26 MAR 1.48 (matched +0.24).
     Without stop width: MAR 1.26, matched −0.02, i.e. nothing.
   - **Learned rule** (walk-forward LightGBM, P(R ≥ 3), terciles, floor 0.1%): all breaks 48.1% / −32% / MAR 1.48,
     2022–26 MAR 1.46 (matched **+0.50**); 3+ greens 42.1% / −29% / 1.44, 2022–26 1.36 (+0.57). **Remove stop width from
     its inputs and it beats nothing** (matched −0.21 / −0.04 / −0.15 in 2022–26 on the three lists).
   - **Lab Top 30: breadth and the checklist.** Leaders above their 50SMA ≥ 65% → 0.5%, else 0.2%: **32.3% CAGR vs 19.9%**,
     −51% vs −56% DD, MAR 0.64 vs 0.36, 2022–26 MAR **1.05 vs 0.53** (matched +0.54, shuffle 100th). Checklist ≥ 5 of 6 →
     0.5%, else 0.1%: 30.4% CAGR, MAR 0.54, 2022–26 0.90 (matched +0.34, shuffle 95th), and it puts **1.31x** the average
     risk on the 10R+ winners. Neither fixes the Lab list's −50%+ drawdowns.
3. **Hot hand / cold hand (last 10 / 20 / 50 / 100 trades, week batting average, losing streak, drawdown): no stable
   direction.** The 2018–21 pick pressed when hot on one list and when cold on another (week batting: hot on 3+ greens
   +0.14 matched in 2022–26, cold on the Lab +0.30). One rule held up on one list: **cut to 0.2% when equity is 8%+ under
   its 20-day high** (3+ greens: MAR 1.24 vs 0.99, 2022–26 1.05 vs 0.88, shuffle 99th); on all breaks the same family
   picked the opposite. Only 11–41% of journal settings beat matched flat.
4. **Entry-type momentum (Lab list): flat.** Best setting +0.11 matched over the whole run, −0.17 in 2022–26; the per-trade
   split flips sign between halves.
5. **Up-weighting "better" trades (RS, LH score, #1 in industry, green count) mostly fails in the account** although the
   trades are better (RS rank ≤ 20 +1.22R vs +0.43R; LH +3 +1.29R vs +0.47R): those trades' size is already set by the 25%
   position cap, and pressing them fills the book so later signals are skipped. Cutting the bad trades (wide stops) is
   what frees capacity. Rules that cut the big winners: drawdown-from-peak press (−28% risk on 10R+ signals; 3+ greens
   24.5% CAGR vs 38.8%), RS rank inverse (−15%), breadth inverse (−12%).

## Method (all ours unless marked owner)

- Lists (`prep_sizing.py`): (a) `brk_all` = `../score/trades_e5_15.parquet` (first E5 fill within 40 sessions of each 15%
  break, filled at the prior low, **owner** stop 0.1 ATR under the fill day's low); (b) `brk_g3` = its rows with 3+ green
  flags; (c) `lab30` = the repo's `data/research/lab_trades.json` rows with `rk1 ≤ 30` (every market): bought at the entry
  day's close, stop at its low (≤ 1 ATR), exit at the first close under the 50SMA or 120 sessions. Lab R and hold days are
  the Lab's; prices are our panel's (stop = close − `sta` × our ATR; median gap to our day low 0.13%); the sim's R equals
  the Lab's `r` by construction. 9,140 of 9,141 rows mapped.
- Facts at entry, all read at the prior close (or at the break, which comes before the entry): green count, LH score at
  the break and nightly at the prior close (`../score` rule), RS rating, RS rank among liquid names, RS rank inside the
  Finviz industry, 60-day correlation with SPY, stop width in ATR, QQQ vs its 200SMA, the Lab's QQQ "twin" (RSI14 > 70, no
  8% drawdown in 120 sessions; matches the Lab file's flag exactly), % of liquid RS ≥ 90 names above their 50SMA, % of all
  liquid names above their 50SMA, VIX close, the strategy stream (every signal of the list closed by the prior close: mean
  R / win rate of the last 10 / 20), Lab fields (checklist points, tiebreaks, market segment, M40, rested leg, entry type).
- Account (`sizing_lib.run`): as `sim_portfolio.py` (owner cap; $100k 2018-01-02 → 2026-12-18; risk on the prior close's
  equity; 0.02 ATR a side; 25% position cap; 100% gross; 5% open-risk cap; trims under 1% value / 0.05% risk skipped; one
  position per ticker; 50SMA exit). Same-day order is the list's base order (greens then RS; Lab rk1 then RS) for every
  rule, so only the size changes. Journal rules read the account's own closed trades and equity up to the prior close.
- Rules: tier 0..1 → risk = floor + tier × (0.5% − floor), floor 0.2% (`f20`) or 0.1% (`f10`). Each threshold run in
  both directions (`+` = more risk when the fact is true; `inv` = the opposite), since either could be real.
  Learned: LightGBM (200 trees, 7 leaves, min 40/leaf), trained each year on signals whose exit came before that year,
  tiers from the training predictions' terciles / quintiles; 2018 at mid tier. Combos: mean tier of the 2018–21 winners of
  signal + market + stream (+ journal at 25% weight), with and without stop width.
- Selection: per rule, the setting with the best 2018–21 MAR (CAGR / max DD) on the 2018–21 slice of the full run; the
  2022–26 slice is reported as is. Matched flat: flat MAR / CAGR interpolated at the rule's average asked risk on the flat
  frontier (0.1%, 0.15% … 0.5%). Shuffle: the rule's own assigned tiers permuted across signals, 200 times, full account
  each time; percentile of the real rule. Drop top 3: the list's three best signals removed, rule vs flat 0.5%. Monte
  Carlo: (i) closed trades' return on entry equity resampled with replacement and compounded in sequence (ignores overlap:
  a stress read), (ii) 6-month blocks of monthly returns; 1,000 each; P(drawdown ≥ 30% / 50%).

## Findings for the owner

**Finding 1: size by stop width on the break lists (cut the wide-stop trades).**
CONCEPT: On a leader-break U&R, when the fill day's stop (0.1 ATR under its low) sits within 0.7 ATR of the fill, risk the
full 0.5%; when the day undercut deeply and the stop is wider, risk 0.1%.
WHY IT MIGHT MAKE MONEY: A shallow undercut that snaps back to the prior low is a clean shakeout: sellers were absorbed
fast, and the stop is close, so a resuming leader pays many R. A deep undercut means real supply; it resumes less often
and the R per dollar is smaller. In this account a tight-stop trade's size is set by the 25% position cap anyway, so the
rule mostly shrinks the wide-stop trades, and that frees gross exposure for the next signal. It adds risk to the tails:
10R+ signals got 1.22x the average risk.
EVALS: All breaks 51.1% CAGR, −33% DD, MAR 1.53, Sharpe 1.34, Sortino 1.77 vs flat 0.5% 27.4% / −34% / 0.81; matched flat
+0.40 MAR; 2018–21 MAR 3.04, 2022–26 1.21 (flat 0.5% 0.66, matched +0.10); shuffle 100th pctile (2022–26 99th); drop the
3 best signals 46.1% CAGR vs 23.0%; P(30% DD) 0% trade-MC / 26% month-MC vs 22% / 67% flat 0.5%. 3+ greens 47.4% / −35% /
1.36 vs 38.8% / −39% / 0.99, 2022–26 0.96 vs 0.88. Trade level (all breaks) ≤ 0.7 ATR +0.91R (n 3,583) vs −0.35R (1,403);
≤ 0.3 ATR +1.91R vs +0.04R; both halves. What failed or is soft: the 2022–26 gain over matched flat is small (+0.09 to
+0.10 MAR) against a huge 2018–21 gain; the fill day's low is known only at that day's close on daily bars (the study's
hourly recheck of its 3+-flag, stop ≤ 0.5 ATR cell kept +1.36R of +1.63R with the stop width known at the fill), so the live version sizes off the low so
far at the fill; on the Lab list, where the stop is known at entry, wider stops were not worse (≤ 0.5 ATR +0.33R vs
+0.62R) and the rule's pick there (wide → more) is +0.05 matched in 2022–26: no edge on that entry.

**Finding 2: the combination on all breaks (best risk-adjusted account).**
CONCEPT: Average three tiers: stop width (above), VIX above 25 (press, `inv` of "VIX ≤ 25"), the list's last 20 closed
signals winning under 10% (press); then blend in, at a quarter weight, the account's last 100 closed trades averaging
under 0R (press); floor 0.1%.
WHY IT MIGHT MAKE MONEY: Stop width carries the trade-quality part. The other three all say the same thing from three
angles: leader breaks bought in fear, after the strategy has been losing, are the ones that resume (the pullback is a
shakeout in a washed-out tape), so lean in then and stay small in calm, crowded tapes. The averaging keeps the average
risk near 0.2%, which by itself suits this capacity-bound book.
EVALS: 43.3% CAGR, −25% DD, MAR 1.71, Sharpe 1.37, Sortino 1.75, worst 12 months −10%, longest underwater 352 days, P(30%
DD) 0% / 3%; 2022–26 MAR 1.48 (flat 0.5% 0.66; matched +0.24); shuffle 100th; drop top 3 MAR 1.54 vs 0.62. Every year
positive (2018 +22%, 2022 +16%, 2024 +11%). Without stop width the same combo is MAR 1.26, matched −0.02: the combo is
stop width plus a lower average risk, and the three "press when washed out" parts alone do not beat matched flat
(VIX `inv` 2022–26 matched −0.35; stream +0.04; last-100 −0.05). On 3+ greens the combo is MAR 1.32 (matched +0.25, 2022–26
+0.19); on the Lab list 0.50 (+0.12 / +0.04).

**Finding 3: a learned rule finds stop width and nothing else.**
CONCEPT: Each year a model trained only on earlier closed signals scores every new signal's chance of making 3R+; top
third 0.5%, middle 0.3%, bottom 0.1%.
WHY IT MIGHT MAKE MONEY: It can weigh 40 facts at once. If anything beyond stop width carried a sizing edge, it should find it.
EVALS: All breaks 48.1% / −32% / MAR 1.48, 2022–26 MAR 1.46 (matched +0.50, shuffle 100th); 3+ greens 42.1% / −29% /
1.44, 2022–26 1.36 (+0.57). It puts 1.23–1.33x the average risk on 10R+ signals. Without stop width among its inputs:
all breaks 0.93 (matched −0.20; 2022–26 −0.21), 3+ greens 2022–26 0.77 (−0.04), Lab 0.52 (−0.15). That is the test result: no other
entry-time fact sizes these lists better than chance once average risk is matched.

**Finding 4: Lab Top 30, size by breadth and by the checklist.**
CONCEPT: (a) When at least 65% of liquid RS ≥ 90 names close above their 50SMA, risk 0.5%; otherwise 0.2%. (b) When the
Lab checklist scores 5 or 6 of 6, risk 0.5%; otherwise 0.1%.
WHY IT MIGHT MAKE MONEY: (a) A Top-30 U&R is a bet that a leader's trend continues; continuation works when leadership is
broad and fails in clusters when leaders roll over together, which is when this list's losses bunch. (b) The checklist
already separates the tail-makers (6/6 + 2 tiebreaks +3.94R vs +0.24R per signal); sizing by it presses exactly the
trades that make the 10R+ tail (1.31x average risk on them).
EVALS: (a) 32.3% CAGR vs 19.9% flat 0.5%, −51% vs −56% DD, MAR 0.64 vs 0.36, Sharpe 0.88 vs 0.64; 2022–26 MAR 1.05 vs 0.53
(matched +0.54); shuffle 100th; drop top 3 MAR 0.64. Odd part: per signal in 2022–26 the weak-breadth trades were better
(+0.64R vs +0.48R); the account gain then came from being small when losses cluster, not from better trades. The break
lists picked the opposite direction (press when breadth is weak), consistent with a pullback strategy. (b) 30.4% CAGR, −57%
DD, MAR 0.54, 2022–26 0.90 (matched +0.34), shuffle 95th; R count-weighted +0.28 vs risk-weighted +0.86 (the size went to
the right trades). What failed: both keep the Lab list's −50%+ drawdown, 1,000+ days underwater, and P(30% DD) ≈ 90% in
the month Monte Carlo; the RS-99 rule's account pick was the inverse of its trade-level read (RS 99 +1.53R vs +0.27R per
signal, yet sizing them down scored better: capacity again).

**Finding 5: own recent results (hot hand / cold hand).**
CONCEPT: Change risk from the account's own record: last 10 / 20 trades' win rate, last 10 / 20 / 50 / 100 trades' mean
R, this week's batting average, losing streak, equity vs its 20-day high and its peak; each tested both ways.
WHY IT MIGHT MAKE MONEY: If results cluster (a strategy's regime is on or off), pressing when hot and cutting when cold
rides the clusters; if they mean-revert, the opposite. A drawdown throttle also caps damage when something breaks.
EVALS: No direction holds across lists and halves. The 2018–21 picks: all breaks press when cold (last-100 mean R < 0:
MAR 1.59, matched +0.41, but 2022–26 −0.05); 3+ greens press after wins (losing streak < 5: +0.14 / +0.08; week batting:
+0.18 / +0.14); Lab press when this week went badly (+0.13 / +0.30). The one rule that is both logical and held up out of
sample: **3+ greens, cut to 0.2% when equity is 8%+ under its 20-day high** (38.6% CAGR, −31% DD, MAR 1.24 vs 0.99;
2022–26 1.05 vs 0.88, matched +0.18; shuffle 99–100th; drop top 3 MAR 0.82 vs 0.58), but on all breaks the same family's
pick was the reverse (press in a 3% dip, 2022–26 −0.47). A pitfall worth knowing for a journal: on the Lab list (stop at
the entry day's low) the "last 10 closed" signals are mostly quick stop-outs because winners close late, so the last-10
win rate averages 6% (median 0%) against a 12% win rate over all signals; a recent-trades read there is a picture of recent losers, not of the
strategy's health. (On the break lists the last-10 rate matches the base rate, 31–35%.)

**Finding 6: entry-type momentum (Lab list).**
CONCEPT: Up-weight the entry type (prior-low, 9/10/21EMA, 50SMA undercut) whose last 20 / 50 closed signals made the most R.
WHY IT MIGHT MAKE MONEY: Different tapes favour shallow or deep undercuts; a recent-results read could follow that.
EVALS: Flat. Best setting (own type's last 50 mean R ≤ 0 → more, i.e. fade) +0.11 matched MAR over the whole run, −0.17
in 2022–26; per-signal split +0.22R vs +0.63R in 2018–21, then +1.02R vs +0.10R in 2022–26 (sign flip).

## Which rules cut the big winners (10R+ signals' asked risk ÷ the average)

| Rule (list) | risk on 10R+ | CAGR | MAR |
|---|---|---|---|
| drawdown from peak > 10% → press (3+ greens) | 0.72 | 24.5% | 0.88 |
| RS rank ≤ 30 → smaller (3+ greens) | 0.85 | 27.1% | 0.92 |
| last 10 mean R ≤ 0 → press (all breaks) | 0.86 | 31.5% | 1.08 |
| leaders above 50SMA ≥ 80% → smaller (3+ greens) | 0.88 | 34.6% | 1.12 |
| flat 0.5% (all breaks / 3+ greens / Lab) | 1.00 | 27.4 / 38.8 / 19.9% | 0.81 / 0.99 / 0.36 |
| stop width ≤ 0.7 ATR → 0.5% (all breaks) | 1.22 | 51.1% | 1.53 |
| LightGBM terciles (all breaks) | 1.33 | 48.1% | 1.48 |
| Lab checklist ≥ 5 (Lab) | 1.31 | 30.4% | 0.54 |
| LH prior close 3-tier (all breaks) | 1.49 | 35.4% | 0.94 |

Every rule that cut risk on the 10R+ winners lost CAGR against flat 0.5% on its list; the winners all pressed them. LH
3-tier presses the tails hardest yet fails matched flat (−0.35): it adds risk where the 25% cap already binds and spends
capacity. Full table per pick in `tables.md` (all 117 picks and flats).

## Halves, years, tape

- 2018–21 vs 2022–26 MAR for the main picks: stop width 3.04 / 1.21 (all breaks), 3.04 / 0.96 (3+ greens); combo 2.50 /
  1.42; learned 2.27 / 1.46; Lab breadth 0.52 / 1.05; Lab checklist 0.73 / 0.90; 3+ greens 20-day throttle 1.66 / 1.05.
  Flat 0.5%: 1.07 / 0.66, 1.53 / 0.88, 0.43 / 0.53.
- Years (`years.csv`): all-breaks combo 2018 +22%, 2019 +26%, 2020 +144%, 2021 +38%, 2022 +16%, 2023 +86%, 2024 +11%,
  2025 +46%, 2026 +40% vs flat 0.5% −8%, +16%, +116%, +40%, +2%, +53%, 0%, +48%, +19%. Stop width (all breaks) beat flat
  0.5% in all 9 years.
- Coverage of out-of-sample wins (share of every setting run that beat matched flat in 2022–26): all breaks signal 14%,
  market 16%, stream 28%, journal 12%, learned 31%, combo 88%; 3+ greens 26 / 27 / 38 / 49 / 25 / 75%; Lab 46 / 46 / 31 /
  25 / 25 (learned) / 100% (combo), entry type 29%.

## Coverage

| Family | Measured | Best result (2022–26 vs matched flat) | Flat? |
|---|---|---|---|
| Signal quality (greens, LH, RS, rank, stop, industry #1, SPY link, Lab checks) | 272 account runs + per-signal splits | stop width +0.10 (all breaks); Lab checklist +0.34 | no (stop width; Lab checklist) |
| Market (QQQ 200, twin, breadth ×2, VIX) | 136 runs | Lab breadth ≥ 65% +0.54 | no on Lab; mixed on breaks |
| Strategy stream (last 10/20 signals) | 96 runs | +0.04 to +0.19 | mostly flat |
| Own journal (last 10/20/50/100, week, streak, drawdown) | 228 runs | 3+ greens 20-day throttle +0.18 | weak, direction unstable |
| Entry-type momentum | 24 runs (Lab) | −0.17 | flat |
| Learned (walk-forward LightGBM) | 48 runs | +0.50 / +0.57 with stop width; ≤ 0 without | = stop width |
| Combos | 24 runs | +0.24 (all breaks) | no (carried by stop width) |
| Account metrics | CAGR, max DD, MAR, Sharpe, Sortino, worst month, worst 12m, underwater, % months +, by year | | |
| Robustness | 2018–21 pick → 2022–26, matched flat, 200 shuffles, drop top 3, 2 Monte Carlos, tail weight, R count vs risk-weighted | | |

Not "no edge": two families (signal: stop width / Lab checklist; market: Lab breadth) beat matched flat out of sample and
against shuffles; hot/cold hand and entry-type momentum are flat or unstable here.

## Gaps

- Stop width on the break lists uses the fill day's full low (daily bars); a live rule must size off the low so far at the
  fill. Needs the hourly re-run the study already has for R (`issue 710` follow-up) before it becomes a sizing rule.
- Survivorship (today's names), no commissions, no liquidity cap on size, one path of same-day ordering; the 2018–21
  selection window holds 2020's outsized year; the shuffle permutes tiers across all years (not within year); the
  trade-order Monte Carlo ignores overlap between open positions.
- The matched-flat line is not smooth (all breaks 2022–26 flat MAR: 0.1% 1.64, 0.2% 1.27, 0.3% 0.90, 0.5% 0.66), so
  small matched gaps (±0.1) are inside the noise of where on that line a rule lands.
- Lab list: our panel's prices for marking (stop matches the Lab's to a median 0.13%); "#1 in industry" uses today's Finviz
  members and our RS rating over all panel names, not the Lab's exact list.

## Surprises

1. On the all-breaks list the **lowest** flat risk did best out of sample: 0.1% per trade had 2022–26 MAR 1.64 vs 0.66
   at 0.5%. With a 0.1 ATR stop and a 25% position cap, risk per trade mostly decides how many names you can hold.
2. A model given 40 entry-time facts rediscovered one: stop width. Take it away and the model sizes no better than chance.
3. Pressing the better trades (RS, LH, industry #1) fails in the account even though those trades are better per signal;
   cutting the worse trades (wide stops) works. In a capacity-bound book the sizing edge is on the downside.

Rerun: `python3 -I prep_sizing.py && python3 -I sim_sizing.py && python3 -I tables.py > tables.md &&
python3 -I signal_splits.py` (sim_sizing about 15 min per list on one core; `SETS=lab30` runs one list).
Files: `results_all.csv` (855 runs), `chosen.csv` (2018–21 picks + flats with every eval), `shuffle.csv`, `years.csv`,
`signal_splits.csv` (per-signal tiers by half), `summary.json` (combo components), `equity_curves.csv` (117 daily equity
curves, one column per list × run), `curves/`, `lgbm_preds_*.parquet` (walk-forward P(R ≥ 3) per signal), `tables.md`.
