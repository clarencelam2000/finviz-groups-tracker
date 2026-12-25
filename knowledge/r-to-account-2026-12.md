# Why a much better R hasn't made a much better account (2026-12-25)

**Three reasons, in order of size: our R was measured on stocks we know survived, the account fills up with trades that make nothing, and a
capped position is paid in the stock's own move, not in R.** First pass, ours: every cut, cap and rule here is ours unless marked owner.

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

## 2. Small positions cost nothing here, and big ones break the 0.5% rule on gaps

| Position cap | Return a year | Worst drop | Trades that lost over 0.55% of the account | Worst single trade |
|---|---|---|---|---|
| 5% | 19.8% | −43% | 0.5% | −2.1% |
| 10% | 20.1% | −51% | 3.5% | −4.3% |
| 25% | 19.3% | −52% | 9.9% | −8.5% |
| 50% | 18.0% | −53% | 12.6% | −10.2% |

The worst was AMN: bought May 3 2018 at $64.75 with a stop at $64.01, opened at $48.30 the next day. A 1.1% stop asks for a 40% position; the gap took
10.2% of the account at a 50% cap, 2.6% at 10%, 1.3% at 5%. A tight stop doesn't limit an overnight gap, only position size does. *Why the return
doesn't fall:* cash not tied up in one 40% position buys the next names, and the big moves are spread over many names.

## 3. Trades that make nothing fill the book

By the 6 checks: 5–6 met +1.34R and a +5.1% average move; 4 or fewer −0.04R and 0.0%. The second kind is two thirds of the list and takes most of the cash. An account
that buys **only** 5–6 (15% cap) made 37.6% a year (−39%) against 19.9% for every signal, ahead in all 60 versions; the small-size-on-the-rest version 23.5%. Without its best 20 signals 29.2%.
Labels dealt at random inside each month, or slid to other dates, never reached it (300 tries).

**It doesn't survive the next section at that level.**

## 4. The same rules on companies as they were

`checks_dated.py` runs the Lab's own builder on the dated $1B+ panel of `early-leaders-hold-2026-12.md` (names that later sank or were bought included):

| 2018–26 | Today's names, same data | Companies as they were |
|---|---|---|
| 5–6 checks, R a trade | +1.15R (4,063) | **+0.46R** (4,080) |
| 4 or fewer | −0.12R | −0.07R |
| Account, every signal | 15.2% a year | −0.7% |
| Account, 0.5% on 5–6 and 0.1% on the rest (the app's checklist line) | 19.1% | 1.7% |
| Account, 5–6 only | 31.2% | **6.0%** |
| QQQ, price only | 17.7% | 17.7% |

- *The ladder still climbs:* 3 checks −0.08R, 4 −0.07R, 5 +0.23R, 6 +1.24R (915). The direction holds since 2018; the level doesn't.
- *Before 2018 the checks didn't sort:* 2003–17, 5–6 checks 0.00R (3,512) and 4 or fewer +0.34R (15,301); 6 of 6 +0.47R (488). Their cuts were picked on 2018–26.
- *Why so different:* a list of the strongest stocks is where companies later delisted, diluted or bought are most common, and today's names leave those out. The middle column is the pipeline check: the same data cut to today's names gives the published picture.

So "why aren't we making more?" is mostly "the backtest's R was too high". No account version of this list beat QQQ on companies as they were.

## 5. Outside the box, tested on the same entries (today's names, so compare across rows)

| Idea | Return a year / worst drop | Read |
|---|---|---|
| Every signal, 15% cap (baseline) | 19.9% / −52% | |
| Many small positions, 5% cap | 19.8% / −43% | same money, smaller drop; ahead per unit of drop in 82% of versions |
| Stop under the 10-day low, 50-day exit | 14.0% / −35% | smaller drop, less money |
| 1 ATR stop / 2 ATR stop | 15.4% / 9.9% | less |
| Hold 60 / 120 sessions | 17.9% / 13.9% | less: slow money blocks new entries |
| 3 ATR trailing exit | 20.4% / −47% | about level |
| Half size, add half at +2 ATR | 17.2% / −48% | less |
| **5–6 checks only** | 37.6% / −39% (6.0% on companies as they were) | the only big lever, and see § 4 |

What did beat QQQ on companies as they were is the opposite shape of a tight-stop swing: 60 names at 1.7% each, a 20% stop, held a year, bought only after a washout:
18.3% a year against 15.6% (`early-leaders-hold-2026-12.md`). Untested (ours): adds on a new base instead of a fixed distance; the 5–6 list traded only while the
washout switch is on; options in place of stock for the gap; the 5–6 list on dated names with a 10-day-low stop.

## 6. Do early-leader flags only say the market is good? (`early_flag_weeks.py`)

Partly. About 21 names a week are flagged with QQQ over its 200-day and 5 or 6 under it (rank correlation 0.44 with QQQ's last 63 sessions, 0.02 with its next 63). But on the
same dates and RS bands flagged names still beat the rest by +0.58R on the next prior-day-high break, ahead on 38% of dates (a few big winners). Unflagged names don't get better in weeks with many flags.

| Weeks with | Flagged | Not flagged |
|---|---|---|
| few flags | +0.42R (667) | +0.36R |
| some | +0.35R (2,035) | +0.09R |
| **many** | **+1.35R** (4,650) | +0.44R |

So the edge sits in the weeks when many names flag together, the same picture as the washout finding. Today's names; weekly, 2020–26; 0.1 ATR stop (with the prior-day-low stop +1.02R vs +0.09R in the many-flag weeks).

## 7. Why a 60-session hold looks good while dipping under the 50-day (`path_under_50day.py`)

The owner's read is right. After-break entries with half the drop won back and RS 70+: 82% stop out before session 60. Of the 1,046 that last, 62% close under their 50-day on the way. At
that first close they are up a median 8.4%; at session 60, 17.6%; 69% stand higher than at the dip. The 50-day exit sells those. Over all trades it is nearly a wash (+0.39R held, +0.35R with the 50-day exit), because the exit
also cuts the 31% that kept falling and frees the cash.

## Low confidence

- One entry list; the dated panel still lacks some companies bought or closed before 2024.
- The dated run ranks RS among $1B+ names that day, not the app's radar list; the pipeline check says that matters little (+1.15R against the published +1.44R on today's names).
- The 5–6 cuts were picked on 2018–26, the only years they work.

## Where each finding goes

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| The 6 checks on companies as they were | 5–6 +0.46R vs −0.07R, 2018–26; no sorting 2003–17; account 6.0% a year vs QQQ 17.7% | pipeline check ✓, eras ✗ | Correct the checklist's tested line: sprint CHECKS-DATED | doc reply 2026-12-25 |
| Buying only 5–6 checks instead of small size on the rest | 37.6% vs 23.5% and 19.9% a year (today's names); 6.0% vs 1.7% and −0.7% as they were | luck ✓, best 20 out ✓, dated level ✗ | sprint CHECKS-DATED | doc reply 2026-12-25 |
| Position cap 5–50% makes the same return; the gap loss doesn't | trades losing over 0.55%: 0.5% at a 5% cap, 12.6% at 50% | one list | The position and gap beside the stop: sprint POSITION-GAP-LINE | doc reply 2026-12-25 |
| Wider stops, longer holds, adds at +2 ATR | none beat the baseline | one list | Parked | doc reply 2026-12-25 |
| Early-leader entries in weeks with many flags | +1.35R vs +0.42R in few-flag weeks | weekly, today's names; halves not run | sprint EARLY-FLAG-WEEKS | doc reply 2026-12-25 |
| 60-session holds dip under the 50-day and recover | 62% dip, 69% of those end higher | nearly a wash over all trades | Parked | doc reply 2026-12-25 |

## Rerun

`scripts/entry_proofs/` (`EP_DIR` working folder, `LG_ROOT` leader-greens data, `WP` the dated panel folder; numpy, pandas, numba, polars, pyarrow): `build_base.py`, `sizing_facts.py`, then `r_to_account.py` (20 s),
`checks_only.py` (15 s), `checks_dated.py 2016`, `checks_dated.py 2016 today`, `checks_dated.py 2001` (1 to 2 minutes each), `early_flag_weeks.py`, and after `after_break_daily.py`, `path_under_50day.py`.
Check figures: flat 0.5% on the published path 19.9% a year; 5–6 only 37.6%; dated 4,080 trades at +0.46R; today's names 4,063 at +1.15R.
