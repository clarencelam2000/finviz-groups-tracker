# The app's R figures on companies as they were (2026-12-25)

**First result, the Top RS checklist: 5 or 6 of 6 checks made +0.41R a trade against −0.08R, not +1.44R against −0.06R, and as an account it trails QQQ by a
wide margin.** In 2018–26 the count still sorts trades; in 2008–17 the 5-or-6 line didn't, and only all 6 stood out in both. It isn't a list worth buying on its own. The method, cuts and verdicts here are ours.

Every R in the app was tested on today's ~2,300 radar names, used for past years. A stock that was $0.5B in 2020 and is on the radar today is there because it grew, and
a leader that later sank below $1B is missing. `early-leaders-hold-2026-12.md` measured that on the early-leaders list and asked for this rerun (sprint DATED-UNIVERSE-RERUN).
This file starts with the checklist because its line put a sizing result on the screen. The other cards follow here.

## 1. The six Top RS checks (CHECKS-DATED)

Same builder, checks, entries and exit as the Lab (`scripts/lab_trades.py`), same account as `entry-proofs-2026-12.md` § 3. Only the companies change: those worth $1B or more
that evening, each company once (the price file lists 134 renamed ones under both tickers).

| 2018–26 | Published | Same method, today's names | Companies as they were |
|---|---|---|---|
| 5 or 6 checks, R a trade | +1.44R (3,108) | +1.20R (3,897) | **+0.41R (3,892)** |
| 4 or fewer | −0.06R (6,033) | −0.11R (7,023) | **−0.08R (6,987)** |
| 5 or 6 without 2020 / 4 or fewer | not shown | +0.62R / −0.14R | **−0.03R / −0.17R** |
| Since 2022 | +0.97R / +0.21R | +0.82R / +0.03R | **+0.16R / −0.11R** |
| 5 or 6: won, average win, average loss | 15%, +16.5R, −1.2R | 14%, +15.5R, −1.2R | **11%, +13.1R, −1.2R** |
| Years 5 or 6 did better | 7 of 9 | 7 of 9 | **5 of 9** |
| Account: 0.5% on 5 or 6, 0.1% on the rest | 20.8% a year, worst drop 50% | 19.9%, 53% | **0.7%, 68%** |
| Account: 0.5% on every trade | 16.9%, 55% | 14.7%, 51% | **−3.1%, 71%** |
| Account: only 5 or 6, 0.5% | not shown | 27.5%, 49% | **2.8%, 69%** |
| QQQ held | 17.6%, 36% | 17.6%, 36% | **17.6%, 36%** |

R by checks met, companies as they were (trades; without 2020): 1: −1.24R (48; −1.24R), 2: −0.02R (453; +0.02R), 3: −0.06R (2,157; −0.16R), 4: −0.08R (4,329; −0.18R), 5: +0.18R (3,004; −0.10R), 6: +1.19R (888; +0.20R).

- **What survives.** The order in 2018–26, above all at the top: all 6 made +1.19R over 888 trades and still +0.20R without 2020.
- **What doesn't.** The level and the account. The drop comes from two sides, about evenly: names that were under $1B the evening before, which we hold only because we know they grew, and leaders that have since
  left the radar (split in PR 734's `r-to-account-2026-12.md` § 4).
- **Years its cuts never saw, 2008 to 2017.** 5 or 6 checks 0.00R (2,414) against +0.08R, ahead in 4 of 10 years, and the sized account −2.8% a year against −0.4% at 0.5% on every
  trade and QQQ's 12.4%. The 5-or-6 line did not sort there. All 6 did: +0.59R (340), the best of every count. All 6 is the piece worth proving (CHECKS-DATED, and QQQ-BASE-SIX on PR 734).
- **Why the checks might still carry something.** They ask for the strongest RS, heavy dollar volume and a stock that isn't crowded or stale: the profile of a move that institutions are still building. That is
  a reason to look first, and 1 in 9 of them paid for the rest.
- **How sure.** 2020 made most of it, companies delisted before 2025 are missing from the price file (so even these figures lean high), and the cuts were picked on 2018–26. One company that was bought out can move the other side:
  CDTX made +173R with 3 or 4 checks. PR 734 reran the same idea on its own and got +0.46R against −0.07R and 1.7% a year; it counts renamed companies twice, caps a position at 15% (25% here) and leaves out stocks under $5.
  A reviewer rebuilt the list, checks and account from scratch and matched the trades and R exactly (before the bought-out names were added to the 4-or-fewer side).

## Where each finding goes

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| 5 or 6 of 6 checks on companies as they were | +0.41R vs −0.08R; account 0.7% a year vs QQQ 17.6% | control lands near the published figure ✓, 2008–17 ✗, without 2020 ✗, account ✗ | Picks pill and Checklist tested line (`TOP_RS_CHECKS_HISTORY`, `TOP_RS_CHECKS_ACCOUNT`) | report 2026-12-26 |
| All 6 checks, both eras | +1.19R (888) 2018–26, +0.20R without 2020; +0.59R (340) 2008–17 | few trades, no luck test yet | Lab, first two sections; sprint CHECKS-DATED | report 2026-12-26 |
| New cuts for the checks on dated names, both eras | not tested yet | none yet | Sprint CHECKS-DATED | report 2026-12-26 |

## Rerun

`EL` = the dated panel (`scripts/early_leaders_hold/build_wide_panel.py`, built copy in the channel folder `early-leaders/panel/`; `patch_ended.py` after it). Then `scripts/dated_universe/aliases.py`,
`checklist.py today pub`, `checklist.py dated pub`, `checklist.py dated early` (3 minutes each, 5 GB), and `checklist.py app` to write the app's constants.
Check figures: `knowledge/dated_universe/checklist.json`; `tests/test_dated_checklist.py`.
