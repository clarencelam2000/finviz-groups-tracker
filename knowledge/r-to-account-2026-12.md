# Why a much better R hasn't made a much better account (2026-12-25)

**Two answers. Inside one backtest: two thirds of the trades make nothing and fill the account, and a capped position is paid in the stock's own
move, not in R. Separately, both the R and the account were read on today's names, which makes both too high.** The most promising fix so far is to
stop leaving the cash idle: QQQ as the base, with small slices moved into names that meet all 6 checks (§ 5). First pass, ours: every cut, cap and rule here is ours unless marked owner.

The owner's question (doc comment, 2026-12-25), on "pressing the better trades doesn't beat flat": *"I don't think I'm comfortable holding 50%
in a position - too much gap down risk"*, *"We can't force stops to be 0.1 ATR, they're based on the price action"*, *"If the R is so much
better why aren't we making more?"*, *"Would like to challenge assumptions and think outside the box"*. Owner rule used: risk under 0.5% a trade.

The list is the Lab's Top 30 U&R list of `entry-proofs-2026-12.md` § 3 (9,140 trades, 2018–26, bought at the close, stop at that day's low, 50-day
exit), with that study's account rules (0.5% risk, no margin, 5% open risk) and 60 random 80% versions of the list for each account. Winners may run 250 sessions here, not the
Lab's 120; on the Lab's own exits the two main accounts read 17.4% (every signal) and 36.3% (5–6 only).

## 1. A capped position is paid in the stock's move

R says how far a stock went against the stop. The account earns position × move. Two real trades from the list:

| | NVDA, May 4 2023 | CVNA, June 15 2020 |
|---|---|---|
| Stop under the entry | 1.3% | 7.4% |
| Result | +41R | +6.7R |
| The stock's move | +54% | +50% |
| Position that 0.5% risk asks for | 38% | 6.7% |
| Account gain, 10% position cap | +5.4% | +3.4% |

Six times the R, 1.6 times the money. On the whole list a stop up to 0.25 ATR asks for a 47% position (median), and 91% of those trades ask for more than 25%.

## 2. Buying every signal, small positions cost nothing, and big ones break the 0.5% rule on gaps

| Position cap | Return a year | Worst drop | Trades that lost over 0.55% of the account | Worst single trade |
|---|---|---|---|---|
| 5% | 19.8% | −43% | 0.5% | −2.1% |
| 10% | 20.1% | −51% | 3.5% | −4.3% |
| 25% | 19.3% | −52% | 9.9% | −8.5% |
| 50% | 18.0% | −53% | 12.6% | −10.2% |

The worst was AMN: bought May 3 2018 at $64.75 with a stop at $64.01, opened at $48.30 the next day. A 1.1% stop asks for a 40% position; the gap took
10.2% of the account at a 50% cap, 2.6% at 10%, 1.3% at 5%. A tight stop doesn't limit an overnight gap, only position size does. *Why the return
doesn't fall:* cash not tied up in one 40% position buys the next names, and the big moves are spread over many names. *The limit:* a short, better list has
no next name to buy, so for 5–6 checks only a 5% cap costs return on today's names (37.6% to 26.8%), though not on the dated list of § 4 (6.0% and 7.1%). 10% is a middle ground.

## 3. Trades that make nothing fill the book

By the 6 checks: 5–6 met +1.34R and a +5.1% average move; 4 or fewer −0.04R and 0.0%. The second kind is two thirds of the list and takes most of the cash. An account
that buys **only** 5–6 (15% cap) made 37.6% a year (−39%) against 19.9% for every signal, ahead in all 60 versions; the small-size-on-the-rest version 23.5%. Without its best 20 signals 29.2%.
Labels dealt at random inside each month, or slid to other dates, never reached it (300 tries).

**It doesn't survive the next section at that level.**

## 4. The same rules without today's list of names

`checks_dated.py` runs the Lab's own builder on the dated panel of `early-leaders-hold-2026-12.md`: every name that was $1B+ on that day, including those that later shrank or fell off the radar.
Names delisted before 2025 are still missing (all 408 names that end early end in 2025 or 2026), so even these figures may be too high.

| 2018–26 | Today's names, same data | $1B+ names on the day |
|---|---|---|
| 5–6 checks, R a trade | +1.15R (4,063) | **+0.46R** (4,080), wins 11.8%, average win +13.0R, loss −1.2R |
| 4 or fewer | −0.12R | −0.07R |
| 5–6 without 2020 / 4 or fewer without 2020 | +0.58R / −0.14R | 0.00R / −0.14R |
| 5–6 without its best 3 / best 10 trades | +1.02 / +0.80R | +0.36 / +0.22R |
| Account, every signal | 15.2% a year | −0.7% |
| Account, 0.5% on 5–6 and 0.1% on the rest (the app's checklist line) | 19.1% | 1.7% |
| Account, 5–6 only (2018–21 / 2022–26) | 31.2% | **6.0%** (−1.6 / +11.2%) |
| QQQ, price only (2018–21 / 2022–26) | 17.7% (25.9 / 11.2%) | the same |

**Where the gap comes from** (5–6 checks, R a trade):

| Slice | Trades | R |
|---|---|---|
| Today's names | 4,063 | +1.15 |
| of those, names under $1B the day before (found because we know they grew) | 215 | +7.22 |
| today's names, $1B+ on the day | 3,848 | +0.81 |
| $1B+ names on the day that have since left the radar | 1,184 | −0.36 |
| all $1B+ names on the day | 4,080 | +0.46 |

So today's list flatters the R twice: it holds small names we only know because they grew, and it leaves out leaders that faded. Names that stopped trading aren't the drag (+0.27R, 194).

- *The ladder still climbs:* 3 checks −0.08R, 4 −0.07R, 5 +0.23R, 6 +1.24R (915). 5–6 beat the rest in 5 of 9 years; 2018, 2019, 2021 were worse and 2022 level. 6 of 6 without 2020 is +0.29R (792), without its best 10 +0.21R.
- *Before 2018 the count didn't sort:* 2003–17, 5–6 checks 0.00R (3,512) and 4 or fewer +0.34R (15,301); 6 of 6 +0.47R (488). Their cuts were picked on 2018–26.
- *The middle column is the pipeline check:* the same builder on the same data cut to today's names gives about 80 to 90% of the published levels (+1.15R against +1.44R, 31.2% against 36.3%) in the same order.

## 5. Outside the box, tested on the same entries (today's names, so compare across rows)

| Idea | Return a year / worst drop | Read |
|---|---|---|
| Every signal, 15% cap (baseline) | 19.9% / −52% | |
| Many small positions, 5% cap | 19.8% / −43% | same money, smaller drop; ahead per unit of drop in 70% of versions |
| Stop under the 10-day low, 50-day exit | 14.0% / −35% | smaller drop, less money |
| 1 ATR stop / 2 ATR stop | 15.4% / 9.9% | less |
| Hold 60 / 120 sessions | 17.9% / 13.9% | less |
| 3 ATR trailing exit | 20.4% / −47% | about level |
| Half size, add half at +2 ATR (10% cap) | 17.2% / −48% | less |
| **5–6 checks only** | 37.6% / −39% (6.0% on $1B+ names on the day) | the big lever, and see § 4 |

### The best idea so far: QQQ as the base, slices for 6 of 6 (`checks_six.py`)

Names that meet all 6 checks are rare, so an account that buys only those sits 79% in cash. Parking that cash in QQQ is the outside-the-box answer to "why aren't we making
more": the good trades were never competing with zero, they were competing with owning QQQ. On $1B+ names on the day, 0.5% risk, 10% position cap:

| A year, price only | 2018–26 | 2018–21 | 2022–26 | Without 2020 | Worst drop | 2003–26 |
|---|---|---|---|---|---|---|
| QQQ alone | 17.9% | 26.4% | 11.4% | 14.6% | −36% | 14.9% / −54% |
| 6 of 6 only, rest in cash | 10.1% | 8.6% | 11.8% | 4.1% | −34% | 4.0% / −34% |
| **QQQ base + 6 of 6 slices** | **24.7%** | 31.7% | 19.8% | 15.9% | −44% | **17.3%** / −53% |
| the same, 5% cap | 21.1% | 29.6% | 15.0% | 14.8% | −39% | 16.1% / −53% |
| the same, best 10 trades out | 21.8% | 29.8% | 16.9% | 14.0% | −44% | 16.6% / −54% |
| 5–6 checks instead | 14.6% | 15.0% | 14.5% | 5.0% | −61% | 10.8% / −64% |

- *Why it could make money:* about 100 signals a year, under half of them bought, each at most a 10% slice. Half are out within 2 sessions; the 13% that win run a median 45 sessions and average +17.8R. On an average day 79% of the money still earns QQQ's return.
- *Evals:* ahead of QQQ in both halves and over 2003–26; without 2020, or without its ten best trades, the lead shrinks to about a point (and to nothing with both of those harder cuts on 2018–26 alone).
  The same number of trades a year picked at random from the list reached the 6-of-6 account's 10.1% in fewer than 5 of 100 tries (95th 7.6%), and matched it about 1 time in 20 over 2003–26 (95th 4.1% against 4.0%).
- *What's against it:* picked after seeing the ladder; it drops further than QQQ; names delisted before 2025 are missing; selling QQQ to fund trades is taxed in a normal account and isn't counted; no switching costs on QQQ.
- *To prove it:* sprint QQQ-BASE-SIX: fresh cuts chosen on 2003–17 only, tax and switching costs, the washout switch in place of the QQQ base when it is on, forward log.

What else beat QQQ on dated names is the opposite shape of a tight-stop swing: 60 names at 1.7% each, a 20% stop, held a year, bought only after a washout: 18.3% a year against 15.6% (`early-leaders-hold-2026-12.md`, same
panel and same missing names). Untested (ours): adds on a new base instead of a fixed distance; the 5–6 list traded only while the washout switch is on; options in place of stock for the gap; the 5–6 list on dated names with a 10-day-low stop.

## 6. Do early-leader flags only say the market is good? (`early_flag_weeks.py`)

Partly, but not only. About 21 names a week are flagged with QQQ over its 200-day and 5 or 6 under it (rank correlation 0.44 with QQQ's last 63 sessions, 0.02 with its next 63), so many flags say the market *has been* good.
On the same date and in the same RS band, flagged names still beat unflagged ones by +0.57R on the next prior-day-high break (+0.29R without 2020), ahead in 34% of the pairs: a few big winners make it.

| Weeks with | Flagged | Not flagged | Flagged, without 2020 |
|---|---|---|---|
| few flags | +0.42R (667) | +0.36R | +0.43R (662) |
| some | +0.35R (2,035) | +0.09R | +0.38R (1,970) |
| **many** | **+1.35R** (4,650) | +0.44R | +0.54R (2,325) |

So "wait for a week with many flags" is mostly 2020: half of those flags are from that year. Without it the step from few to many is +0.11R. With a cut you could know that week (against the 52 weeks before) it reads +0.46 / +1.24 / +1.03R,
and +0.46 / +0.33 / +0.53R without 2020. Today's names, 2020–26, weekly; 0.1 ATR stop.

## 7. Why a 60-session hold looks good while dipping under the 50-day (`path_under_50day.py`)

The owner's read is right. After-break entries with half the drop won back and RS 70+: 82% stop out before session 60. Of the 1,046 that last, 62% close under their 50-day on the way. At
that first close they are up a median 8.4%; at session 60, 17.6%; 69% stand higher than at the dip. The 50-day exit sells those. Over all trades it is nearly a wash (+0.39R held, +0.35R with the 50-day exit), because the exit
also cuts the 31% that kept falling.

## Low confidence

- One entry list; the dated panel lacks companies delisted before 2025, so 2018–24 and all of 2003–17 still lean high.
- The dated run ranks RS among $1B+ names that day, not the app's radar list; on today's names that and the data source together cost about a fifth (+1.15R against the published +1.44R).
- The 5–6 cuts were picked on 2018–26, the only years they work, and inside those years 2020 carries most of it.

## Where each finding goes

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| The 6 checks on $1B+ names on the day | 5–6 +0.46R vs −0.07R, 2018–26; no sorting 2003–17; account 6.0% a year vs QQQ 17.7% | pipeline check ✓, eras ✗, without 2020 ✗ | Correct the checklist's tested line: sprint CHECKS-DATED | doc reply 2026-12-25 |
| QQQ as the base, slices for names with all 6 checks | 24.7% vs QQQ 17.9% a year 2018–26; 17.3% vs 14.9% 2003–26 | halves ✓, eras ✓, luck about 1 in 20, without 2020 thin | sprint QQQ-BASE-SIX | doc reply 2026-12-25 |
| Buying only 5–6 checks instead of small size on the rest | 37.6% vs 23.5% and 19.9% a year (today's names); 6.0% vs 1.7% and −0.7% on dated names | luck ✓, best 20 out ✓, dated level ✗ | sprint CHECKS-DATED | doc reply 2026-12-25 |
| Buying every signal, a 5–50% position cap makes the same return; the gap loss doesn't | trades losing over 0.55%: 0.5% at a 5% cap, 12.6% at 50% | one list | The stock's own overnight gaps in R on every chart's Entry & stop (POSITION-GAP-LINE, 2026-12-28) | doc reply 2026-12-25 |
| Wider stops, longer holds, adds at +2 ATR | none beat the baseline | one list | Parked | doc reply 2026-12-25 |
| Early-leader entries in weeks with many flags | +1.35R vs +0.42R in few-flag weeks; without 2020 +0.54R vs +0.43R | mostly 2020 ✗ | sprint EARLY-FLAG-WEEKS | doc reply 2026-12-25 |
| 60-session holds dip under the 50-day and recover | 62% dip, 69% of those end higher | nearly a wash over all trades | Parked | doc reply 2026-12-25 |

## Rerun

`scripts/entry_proofs/` (`EP_DIR` working folder, `LG_ROOT` leader-greens data, `WP` the dated panel folder; numpy, pandas, numba, polars, pyarrow): `build_base.py`, `sizing_facts.py`, then `r_to_account.py` (20 s),
`checks_only.py` (15 s), `checks_dated.py 2016`, `checks_dated.py 2016 today`, `checks_dated.py 2001`, `checks_six.py 2016`, `checks_six.py 2001` (1 to 2 minutes each), `early_flag_weeks.py`, and after `after_break_daily.py`, `path_under_50day.py`.
Check figures: flat 0.5% on the published path 19.9% a year; 5–6 only 37.6%; dated 4,080 trades at +0.46R; today's names 4,063 at +1.15R; QQQ base + 6 of 6 at a 10% cap 24.7%.
