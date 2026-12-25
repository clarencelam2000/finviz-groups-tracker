# Which leader entries hold on fills you could have had (2026-12-25)

**Corrected 2026-12-25 (`dated-universe-rerun-2026-12.md`).** The 5-or-6-checks account (§ 3) was tested on today's stock list for past years. On companies as they were, 5 or 6 checks made +0.41R a trade against −0.08R, and the account 0.7% a year against QQQ's 17.6%. The app shows those.

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

**Two things hold well enough for the cards: a broken leader that is halfway back with its RS still 70+, and the same question asked of
an ex-leader's RS line. The 5-to-6-checks sizing beats flat sizing as an account. The rest is narrowed or parked.** Every rule, cut and verdict
here is ours unless it says "owner".

This takes the first passes from `leader-followups-2026-12.md` (the owner's Dec 25 doc comments) and the open checks from
`leader-next-2026-12.md` § 2 and runs them on realistic fills, both halves, luck tests and an account. Code:
`scripts/entry_proofs/` (§ Rerun). Numbers the app quotes: `knowledge/entry_proofs/card_numbers.json`.

| Idea | Verdict | In one line |
|---|---|---|
| Later entries after a leader's 15% break | **Holds, as two reads that add up** | Half the drop won back and RS 70+: +0.35R a trade; RS 70+ alone +0.21R; half back alone +0.15R; neither +0.05R |
| Higher low before the break of the prior high | Parked | Adds nothing over a plain break of the prior high |
| Only above the 50-day | Narrowed | Real, but share won back already covers it |
| Hold 60 sessions instead of the 50-day exit | Parked | Equal or worse once the stock is over its 50-day |
| QQQ-200-day line on the health card | Narrowed | Stretches, not a rule; said on the card as stretches |
| Ex-leaders sorted by RS-line recovery | **Holds, as a sort** | 40%+ of its own drop won back: +1.27R vs −0.21R; much of it April to June 2025 |
| Full size only on 5 or 6 of 6 checks | **Holds against flat sizing** | 20.8% a year vs 16.9% flat, ahead on 81% of random versions; QQQ 17.6% with a smaller drop |
| Full size only when 65%+ of leaders are over their 50-day | Parked | The published gap was mostly one lucky path |
| Size by recent results (owner's idea) | Narrowed | This week's batting average helps the Top 30 U&R list, not the comeback list |
| U&R open close to the prior low | Narrowed | +1.08R vs +0.80R; luck 11.5% on the Top 30; gone with a fixed 1 ATR stop |
| Stop within 0.5 ATR on every U&R | Parked | On 5-minute bars the ladder nearly flattens |
| Group base length | Parked | The 81% vs 10% came from how the outcome counted new highs |

**What isn't covered.** Today's member lists only (names that died are missing), so levels are flattered; compare across a row. Hourly
bars start in 2024 and 5-minute bars on 2026-09-11. No costs beyond 0.02 ATR a side.

## 1. How much has it won back? (AFTER-BREAK-ENTRIES: holds)

**The pitch.** When a leader breaks 15%, everyone who bought near the top is waiting to get out even. Each point it wins back means
someone absorbed that supply. Once it has retraced half the drop with its RS still 70+, the sellers have had their chance and the
buyers are winning, the old high is near, and the next break of a prior day's high is a push toward it. Under halfway the same break is
usually a bounce inside a downtrend. The first pass's winners (later entries, higher lows, above the 50-day) were all measuring this one
thing from different sides.

**The rule tested.** Share won back = (tonight's close − lowest low since the break) ÷ (old peak − that low), for one of the 4,989
leader breaks of `leader-greens-2026-12.md` option 1 that hasn't closed over its old peak yet, sessions 21 to 120 after the break. Buy the
next session's break of tonight's high; stop 1 ATR under the fill, known before the order; a day that touches both counts as stopped; sell
on a close under the 50-day once the stock has closed above it.

**One trade a stock at a time** (how you'd hold it; a new entry only after the last closed), 2018–26:

| Tonight | Trades | R a trade | 2018–21 / 2022–26 | 60-session exit |
|---|---|---|---|---|
| **Half or more back and RS 70+** | 6,346 | **+0.35R** | +0.56 / +0.23 | +0.39R |
| RS 70+, under half back | 9,864 | +0.21R | +0.37 / +0.14 | +0.29R |
| Half or more back, RS under 70 | 2,555 | +0.15R | +0.33 / −0.01 | +0.19R |
| Neither | 15,239 | +0.05R | +0.22 / −0.03 | +0.06R |
| Baseline: same entry on the Top 30 by RS | 5,741 | +0.16R | +0.29 / +0.06 | +0.23R |

The ladder by share won back, inside RS 70+:

| Won back | Trades | R a trade | 2018–21 / 2022–26 | New high within 120 sessions of the entry |
|---|---|---|---|---|
| under 25% | 5,148 | +0.17R | +0.39 / +0.10 | 42% |
| 25–50% | 7,592 | +0.24R | +0.37 / +0.17 | 54% |
| 50–75% | 5,713 | +0.37R | +0.61 / +0.24 | 69% |
| 75%+ | 3,503 | +0.38R | +0.61 / +0.24 | 86% |

The new-high column is partly mechanical: a stock nearer its old high needs less to reach it. The R column isn't.

**The evals.**
- *Which part does the work:* about half is RS. Like for like, both RS 70+, half back adds **+0.14R** with a 90% range of 0.00 to +0.26R (whole months redrawn 2,000 times). Against
  every under-half name the gap is +0.27R (0.09 to 0.44). RS inside half back: under 50 +0.09R, 50s and 60s +0.14R, 70s +0.36R, 80s +0.38R, 90+ +0.44R.
- *Payoff shape:* median −1R; 22% won, +5.15R on average, held a median 48 sessions; 66% stopped for a full loss, 12% sold under the 50-day for a smaller one, out in a median 3 sessions. 2.8% ran to 10R+. Without the best 3 trades
  +0.29R, and the same with the worst 3 out too. With every winner capped at 10R it is +0.10R, against +0.04R under half: the long runs matter, so an exit that cuts them gives the edge back.
- *Luck:* breaks swapped won-back histories with breaks of the same quarter 60 times (all RS). None reached the real 0.21R gap; the average swap gave 0.09R, so part of the gap is market timing. On the 60-session exit 1.7% did.
- *The same night:* among RS 70+ names, half back was ahead by +0.13R on average but on only 42% of nights. It's a reason to act on a name when it gets there more than a way to rank two names tonight.
- *Against the app's health score:* on every signal, at +2 and +3 the half-back names made +0.58 / +0.59R and the rest +0.13 / +0.09R. At score 0 there's no difference (+0.20 vs +0.18R).
- *Every signal counted* (a name can trigger many days running): +0.57R (25,711), Top 30 +0.18R. Higher because long winners repeat. The app quotes the one-at-a-time figures.
- *Hourly fills, 2024–26, one at a time:* +0.41R (2,379) vs +0.22R for RS 70+ under half (4,250), Top 30 +0.18R. By year +0.14 / +1.32 / −0.10R vs +0.15 / +0.66 / −0.05R: the gap is all 2025. The daily "touched both = stopped" rule was a little harsher than the hourly
  truth (12% vs 9% same-day stops).

**Where it's weak.**
- *Years:* +0.79 / +1.13 / +0.54 / +0.29 / +1.24R in 2019, 2020, 2023, 2024 and 2025, ahead of RS 70+ under half each time (+0.67 / +1.07 / +0.48 / +0.10 / +0.57). It lost in 2018 (−0.21R), 2022 (−0.46R) and 2026 (−0.13R) and was flat in 2021, and in those four years
  under half did a little better. 2026 lost while QQQ rose: breaks of the prior high lost across the board that year (Top 30 −0.15R on hourly fills), so it isn't this read alone. Why 2026 differs is open.
- *QQQ's 200-day:* +0.41R over it, +0.17R under. By stretch, on every signal with a 60-session exit: +1.3R November 2018 to February 2019 and March to May 2025; −0.7R April 2022 to January 2023; −0.4R early 2022; about 0 since mid November 2026.
- *As an account by itself it trails QQQ.* Bought at random when more fire than fit, 0.5% risk, 25% position cap: 7.5% a year, worst drop −51%, vs −1.8% for RS 70+ under half, −2.6% for Top 30 breaks and 17.6% (−36%) for QQQ held. 2022–26 −3.3% a year. The trades it could fit averaged +0.20R:
  signals bunch in the strong months, when the book can take only about one in six, so the weak months weigh more. A 3 ATR trailing exit did best (12.8%). It times an entry on a name you already want; it isn't a system.
- *Before session 21 the edge is thin:* sessions 6 to 20, RS 70+, +0.12R vs +0.05R.
- The half and RS 70 cuts were picked on these same years.

**Real trades** (`examples.py`, split-adjusted, 1 ATR stop):
- **DASH, 2024.** Peaked at $140.95 on April 11, broke 15% on May 2. Six breaks of the prior high with under half won back, June to August: −1.00, −1.00,
  −1.00, −1.00, +0.32, −2.44R. On August 5 it closed with 53% won back and RS 83. August 6 opened over the prior high at $122.49, dipped to $120.91 in the
  first hour, held the $117.07 stop and closed at $122.62. Sold December 18: **+7.58R**.
- **S (SentinelOne), this month.** Peaked at $26.27 on October 9, broke on October 16. Under half: +0.49R, −1.00R. November 27, 62% back, RS 93: opened at $24.27, low $23.96, never
  near the $22.79 stop. +6.26R at the December 18 close, still open.
- **AVGO, 2025: the cost of waiting.** Nine under-half tries between February 26 and April 11, 2025 lost about 1R each. The tenth, April 22 at 25% back, made +14.40R. The rule
  would have skipped all ten. It would then have bought May 2 at 53% back: +13.4R.
- **PLTR, 2025: a near miss.** April 21 at 47% back made +7.65R. The line at half isn't magic; read the ladder.

**The other after-break ideas.**
- *Higher low first:* +0.20R vs +0.22R for the plain break (first trigger per break, bought at the close). The first pass's edge came partly from
  reading the entry day's own low when it decided the higher low was in. Fixed here.
- *Above the 50-day:* on hourly fills +0.66R vs +0.20R (owner stop, every signal), but names over halfway are mostly over the 50-day already.
- *60-session hold:* looked better because entries under the 50-day get sold the next day by a 50-day exit. Armed only after a close above it, the two exits
  are close (+0.35 vs +0.39R).
- *A break of the prior high with the stop under that day's low* depends on which came first inside the hour (same-day stops 25% on the kind read, 64% on the
  strict one). The study uses 1 ATR or the prior day's low.

## 2. The same question for ex-leaders (FALLEN-RS-LINE-SORT: holds, as a sort)

**The pitch.** A stock that fell 35%+ and closes back over its 200-day is two very different things: one the market is bidding for again, or one lifted by the
tide. The RS line (price ÷ SPY) takes the tide out. If it has won back 40%+ of its own drop by the time price reclaims the 200-day, money is
choosing this stock over the index.

**The rule.** The ex-leader comeback of `leader-edges-2026-12.md`, at its 200-day reclaim: (RS line tonight − its low since the price peak) ÷ (its high up to the
peak − that low). Next prior-day-high break within 20 sessions, prior-day-low stop, 50-day exit.

| RS line won back | Trades | R a trade | 2018–21 / 2022–26 | Without the best 3 |
|---|---|---|---|---|
| **40% or more** | 335 | **+1.27R** | +1.48 / +1.14 | +0.50R |
| Under 40% | 736 | −0.21R | +0.09 / −0.32 | −0.31R |
| All | 1,071 | +0.25R (stops counted from the entry day; the published +0.32R starts them the day after) | | |

- *Same direction* with a 1 ATR stop (+1.01 vs −0.25R) and a 60-session exit (+0.70 vs −0.24R).
- *Luck,* shuffling names inside each quarter 500 times: 2.6% / 0.2% / 1.2% for the three versions. The gap's 90% range, months redrawn, is 0.3 to 2.9R (outside review). Five trades made 73% of the 40%+ side's total.
- *Under 40% lost in 7 of 9 years.* That half is the steadier finding.
- **Where it's weak:** April to June 2025 made much of it (STX, WDC, EME). Without those months +0.46R vs −0.21R; also without the best 3 left on each side (1 ATR stop) +0.17
  vs −0.37R. Without those months the 90% range includes zero. Level in 2019; the 40%+ side did worse in 2021 (2 trades), 2022 and 2024 (8 trades), and both lost in 2026. It's flat under 40% and then steps up, and 40% was picked here: at 50% the direction
  holds but luck reaches it 25 / 22 / 4% of the time, at 60% 55 / 41 / 14%. The share of *price* won back is weaker (25 to 63% at 40 and 50%; 3 to 30% at 60%, 88 trades).
- **Real trades, May 2025:** NVDA (54%) +6.46R, TSM (42%) +5.52R, STX (55%) +36.54R; ASML (20%) −1.11R, MU (24%) −1.00R, DELL (24%) −1.00R, 1 ATR stop. And the misses: COIN (51%) −1.00R, LRCX
  (29%) +4.24R.

## 3. Sizing (SIZING-CARD-CHECKS)

The Lab's Top 30 U&R list (9,140 trades, bought at the close with the stop known). A single account path is one draw, so each rule ran on 150 random versions of the list (80% of
the signals, same-day order shuffled), against flat 0.5% on the same versions. The sim reproduces the published paths first (flat 19.9% a year, MAR 0.36).

| Rule | Return a year | Worst drop | MAR | Ahead of flat | By half | Pattern slid to random dates |
|---|---|---|---|---|---|---|
| QQQ held | 17.6% | −36% | 0.50 | | | |
| Flat 0.5% (baseline) | 16.9% | −55% | 0.31 | | | |
| **0.5% on 5–6 of 6 checks, else 0.1%** | 20.8% | −50% | 0.41 | 81% | 72% / 75% | 4% |
| 0.5% when 65%+ of leaders are over their 50-day, else 0.2% | 18.3% | −51% | 0.36 | 66% | 51% / 65% | 46% |
| 0.5% when 20%+ of the last 5 sessions' entries are ahead, else 0.2% | 19.8% | −51% | 0.41 | 77% | 70% / 70% | 0.8%* |
| Win rate of the last 20 entries, hot = 0.5% | 19.0% | −50% | 0.38 | 69% | 55% / 74% | 5%* |

*Luck run on the version with a moving median as the cut.

- **Checklist: beats flat sizing.** It returned more than QQQ with a deeper drop, so QQQ still made more per unit of drop. It was the best of about 40 rules tried here, and the 4% luck figure doesn't allow for that. Fewer checks means a stop inside the noise, an extended entry or a crowded group; the small size keeps those from filling the book. Against a flat account at
  the same average risk it's ahead 93% of the time. Same at 15, 25, 35 and 50% position caps.
- **Leader breadth: parked.** The published MAR 0.64 vs 0.36 was mostly one lucky path. 60, 70 and 75% don't beat flat, and random dates match it about half the time.
- **Recent results (the owner's idea): narrowed.** Counted fairly (entries by date, marked to last night's close, not "last 10 closed", which is mostly quick losers), the week's
  batting average helped this list. It didn't carry to the comeback list (36% ahead at the same cut), and R per trade is about level hot or cold in most years. It helps the
  account's timing, not the pick. Not on a card yet.
- **Position cap:** 15 to 50% makes no difference, so our 25% cap wasn't hiding a pressing edge. Pressing with a wider stop wasn't tested.

## 4. Intraday fills: a correction (UAR-OPEN-GRADE, STOP-WIDTH-ALL)

**Hourly bars flatter the undercut-and-rally.** Same signals, RS top 300, September 11 to December 18, 2026, hourly against 5-minute bars:

| | Hourly | 5-minute |
|---|---|---|
| Signals that filled | 72% | 83% |
| Median stop width | 0.29 ATR | 0.21 ATR |
| Stopped the same day | 25% | 42% |
| R a trade, all fills | −0.11R | −0.31R |
| Break of the prior high, 1 ATR stop | −0.44R | −0.44R |

An hourly bar hides quick dips and reclaims, and most of the hidden ones fail. So published hourly U&R levels (the health card's +1.36R, STOP-WIDTH-ALL's +1.17R) are too high. Fourteen weeks of a falling
stretch is a small sample, but the fill and stop counts don't depend on the market. Breaks of the prior high read the same on both with a 1 ATR or prior-day-low stop; with the stop under that day's own low they are flattered too (same-day stops 25% vs 39%).

- **Open near the prior low: narrowed.** Hourly 2024–26, Top 30: open up to 0.25 ATR over the prior low (or under it) +1.08R (3,753), 0.25 to 1 ATR +0.80R (2,878), over 1 ATR +0.58R (248). Ahead in each year. Luck 11.5% (Top 20
  27.5%, Top 100 4%). With a fixed 1 ATR stop the gap is 0.00R, so it is the closer stop, not a better stock. It doesn't carry to leader-break trades, and ten years of U&Rs bought at the close show no ladder. On 5-minute bars the 0 to 0.25 band was
  still best (−0.11R vs −0.40 / −0.25 / −0.81R further up).
- **Tight stops everywhere: parked for undercuts.** On 5-minute bars the undercut ladder by width was −0.23, −0.24, −0.36, −0.34, −0.38, −0.31R. The health card's stop-width block now says so. The other half of STOP-WIDTH-ALL, breaks of the prior high with a stop within 0.5 ATR (+1.44R hourly), wasn't rechecked by width here and stays open (UAR-5MIN-RECHECK).

## 5. Group bases (GROUP-BASE-HIGH: parked)

"81% after a 3-to-5-month base vs 10% after 16 months" counted a new *all-time* high of the index as the hit. A group already at its all-time high needs one uptick (96 to 100% hit); one under an older peak needs to clear it (10 to 46%). Long bases
are mostly the second kind. Measured from the breakout level (up 10% before down 5% within 126 sessions), by base length from shortest to longest: 33, 26, 29, 39, 38, 31, 33%. No pattern. The older "60% vs 36% for same-return groups" row has the same problem: against
groups with the same 63-day return that were also at a high, the race is 32.1% vs 31.9%, and 63-day excess is +1.21 vs +1.31 points.

## Outside review (2026-12-25)

A fresh reviewer rebuilt §§ 1 and 2 from the definitions without our code: 6,323 trades at +0.36R against our 6,346 at +0.35R, the ladder within 0.02R a step, ex-leaders identical at 40%+. No look-ahead found. The review is why § 1 leads with the four-way split: our
first headline set half-back names with RS 70+ against under-half names of any RS, which gave RS's share of the edge to the won-back read.

## Low confidence, and calls we made

- Hourly data covers three years and one strong one (2025). What half back adds to RS 70+ needs the live record.
- The one-at-a-time count takes the first signal in each group; a trader who re-enters differently will differ.
- Our calls: the half and RS 70 cuts, session 21, the 40% RS-line cut, the 1 ATR stop, sorting the pullback list by share won back.

## Where each finding goes

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| Half or more of the drop won back, RS 70+, no new high yet | +0.35R vs +0.21R for RS 70+ alone, +0.15R for half back alone, Top 30 +0.16R | halves ✓, drop top 3 ✓, dose ✓, luck inside the quarter ✓ (all RS), like-for-like range 0.00 to 0.26R (thin), years 5 of 9 ahead, account trails QQQ | Leader-health card, Picks chip, Today list with tonight's high (`leaderHealthWonHtml`) | Claude Doc and report 2026-12-25 |
| QQQ vs its 200-day on those trades | +0.41R above, +0.17R under | stretches, not a rule | A line inside the same block | Claude Doc 2026-12-25 |
| Higher low; above the 50-day; 60-session hold | 0.20 vs 0.22R; covered; +0.39 vs +0.35R | parked / narrowed / parked | Doc only | Claude Doc 2026-12-25 |
| Ex-leader RS line won back 40%+ | +1.27R vs −0.21R | halves ✓, drop top 3 ✓, luck 2.6% ✓, without Apr–Jun 2025 +0.46 vs −0.21R | Ex-leader card, Today list sorted by it (`fallenRslHtml`) | Claude Doc and report 2026-12-25 |
| 0.5% on 5–6 checks, 0.1% on the rest | 20.8% a year vs 16.9%, MAR 0.41 vs 0.31; QQQ 17.6%, 0.50 | halves ✓, luck 4% ✓ (best of ~40 rules), caps ✓ | Checklist tested line (`topRsChecksTestedText`) | Claude Doc and report 2026-12-25 |
| Leader breadth 65% | MAR 0.36 vs 0.31 | luck 46% ✗ | Doc only | Claude Doc 2026-12-25 |
| Batting average of the last 5 sessions' entries | MAR 0.41 vs 0.31 on one list | second list ✗ | Doc; sprint BATTING-AVG-LIVE | Claude Doc 2026-12-25 |
| U&R fills on hourly bars are flattered | −0.11R hourly vs −0.31R on 5-minute bars | 14 weeks | Stop-width block on the health card; sprint UAR-5MIN-RECHECK | Claude Doc and report 2026-12-25 |
| U&R open within 0.25 ATR of the prior low | +1.08R vs +0.80R | luck 11.5% ✗, 1 ATR stop ✗ | Doc only | Claude Doc 2026-12-25 |
| Group base length | no pattern on a fair outcome | parked | Corrected in the register and index | Claude Doc 2026-12-25 |

## Rerun

`scripts/entry_proofs/`, in this order; each prints its tables. `EP_DIR` = working folder, `LG_ROOT` = the leader-greens data folder (`paths.py`). Needs numpy, pandas, numba, polars, requests (and pytz or tzdata for
New York time). About 15 minutes after the download.

1. `build_base.py` (panel to arrays), `rs_ranks.py`; `fetch_hourly.py` (Yahoo, network; about 730 sessions back from the day you run it, so later runs lose early 2024), `hourly_bars.py`.
2. § 1: `after_break_triggers.py`, `after_break_daily.py`, `after_break_one_at_a_time.py`, `after_break_hourly.py`, `after_break_account.py`, `after_break_first_pass.py`.
3. § 2: `fallen_sort.py`. § 3: `sizing_facts.py`, `sizing_paths.py`, `sizing_tiers.py`, `sizing_caps.py`, `sizing_luck.py`, `sizing_second_list.py`.
4. § 4: `ur_open.py`, `five_minute_check.py` (after `git fetch --depth 1 origin bars`). § 5: `group_base.py`.
5. `examples.py`, then `card_numbers.py`, which writes `knowledge/entry_proofs/card_numbers.json` and prints the constants for `docs/index.html`.

Check figures: 4,989 breaks; one at a time 6,346 trades at +0.35R and 9,864 at +0.21R; ex-leaders 335 at +1.27R and 736 at −0.21R; flat 0.5% account 19.9% a year on the published path. The hourly bars and results of the 2026-12-25 run are kept in the
channel folder `/mnt/project-files/entry-proofs/`.
