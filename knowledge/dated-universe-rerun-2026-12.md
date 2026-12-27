# The app's R figures on companies as they were (2026-12-25)

**Of 23 tested edges in the app, 15 keep their gap over what they're compared with, 6 keep a smaller one and 2 lose it. Most levels drop, typically by about a third.** The app now shows the new figures.
The method, cuts and verdicts here are ours.

Every R in the app was tested on today's ~2,300 radar names, used for past years. A stock that was $0.5B in 2020 and is on the radar today is there because it grew, and
a leader that later sank below $1B is missing. `early-leaders-hold-2026-12.md` measured that on the early-leaders list and asked for this rerun (sprint DATED-UNIVERSE-RERUN).

How to read an edge here: the level (R a trade) is what the trades made, the gap is what the edge added. A flattered list lifts both sides, so an edge can lose half its level and still sort as well as before.
"Keeps" = at least half of the old gap, "smaller" = same way but under half, "gone" = under 0.05R or the other way (`verdict()` in `side_by_side.py`).

## 1. The six Top RS checks (CHECKS-DATED)

**5 or 6 of 6 checks made +0.41R a trade against −0.08R, not +1.44R against −0.06R, and as an account it trails QQQ by a wide margin.** In 2018–26 the count still sorts trades;
in 2008–17 the 5-or-6 line didn't, and only all 6 stood out in both. It isn't a list worth buying on its own.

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

## 2. Every edge, old and new

Same scripts, rules, entries and exits as each study; only the companies change ($1B+ that evening, each company once). As a check on the method, the same code on today's names lands on or near the published figures (`today` in `top_rs.json`).
The 2008–17 column is years none of these cuts were picked on; "same way" = a gap of 0.05R or more on the side the edge says. Early-leader rows start in 2020.

| Edge | Compared with | Before, 2018–26: with / without | As they were, 2018–26 | Trades | The gap | As they were, 2008–17 | Same way there |
|---|---|---|---|---|---|---|---|
| Checklist 5–6 of 6, undercuts | 4 or fewer | +1.44R / −0.06R | +0.41R / −0.08R | 3,892 | smaller | +0.00R / +0.08R | no |
| QQQ pullback above its 200-day, breaks | whole list | +0.56R / +0.09R | +0.41R / −0.01R | 5,474 | keeps | +0.22R / +0.05R | yes |
| QQQ pullback above its 200-day, undercuts | whole list | +0.63R / +0.22R | +0.56R / +0.10R | 2,163 | keeps | +0.17R / +0.18R | no |
| QQQ overbought, breaks | whole list | −0.57R / +0.09R | −0.60R / −0.01R | 509 | keeps | −0.32R / +0.05R | yes |
| Leaders move with the market, breaks | whole list | +0.47R / +0.11R | +0.34R / −0.01R | 4,312 | keeps | +0.02R / +0.03R | no |
| Leaders move with the market, undercuts | whole list | +0.55R / +0.30R | +0.58R / +0.11R | 2,372 | keeps | +0.07R / +0.13R | no |
| Best box (#1, RS top 10, with SPY), undercuts | whole list | +3.10R / +0.34R | +1.45R / +0.11R | 402 | smaller | +0.28R / +0.14R | yes |
| Best box, breaks | whole list | +1.19R / +0.14R | +0.57R / −0.01R | 721 | keeps | −0.07R / +0.03R | no |
| #1 in its industry, 21EMA undercuts | the rest | +0.91R / −0.15R | +0.31R / −0.06R | 1,700 | smaller | +0.07R / +0.25R | no |
| Moves on its own, breaks (a red flag) | the rest | −0.27R / +0.23R | −0.26R / +0.11R | 3,328 | keeps | −0.03R / +0.05R | yes |
| Moves on its own, undercuts (a red flag) | the rest | −0.21R / +0.52R | −0.31R / +0.35R | 2,003 | keeps | +0.18R / +0.12R | no |
| #1s: 21EMA dip after a close under the 9EMA | straight down | +1.35R / +0.25R | +0.19R / +0.51R | not counted | gone | +0.13R / −0.05R | yes |
| Off the list, coming back | same day's others | +0.25R / +0.08R | +0.12R / +0.03R | 10,562 | keeps | +0.09R / −0.04R | yes |
| Rested leg, quiet, QQQ over its 200-day | whole list | +6.47R / +0.48R | +1.33R / +0.10R | 303 | smaller | +0.19R / +0.05R | yes |
| Rested leg, heavy volume | whole list | +0.78R / +0.48R | −0.14R / +0.10R | 388 | gone | −0.25R / +0.05R | no |
| Early leaders, next break | all others | +0.99R / +0.29R | +0.72R / +0.26R | 7,736 | keeps | not run | not run |
| Early leaders, prior-low stop | all others | +0.66R / −0.02R | +0.46R / −0.04R | not counted | keeps | not run | not run |
| Health score +3 in a 15% pullback | every score | +1.09R / +0.57R | +0.60R / +0.48R | 9,728 | smaller | not run | not run |
| 3–4 green flags at the 15% break | 0–2 flags | +0.80R / +0.31R | +0.46R / +0.31R | 3,111 | smaller | not run | not run |
| Half the drop won back, RS 70+ | under half, RS 70+ | +0.35R / +0.21R | +0.27R / +0.10R | 7,433 | keeps | not run | not run |
| Ex-leader back over its 200-day | never-leaders | +0.32R / +0.04R | +0.17R / +0.00R | 1,323 | keeps | not run | not run |
| Ex-leader, RS line 40%+ back | under 40% | +1.27R / −0.21R | +0.91R / −0.25R | 413 | keeps | not run | not run |
| Ex-leader, RS back over 80 | never-leaders | +1.24R / +0.14R | +0.98R / +0.00R | 738 | keeps | not run | not run |

On 2008–17 the leader cards (early leaders, health, green flags, comebacks) are not run yet: sprint LEADER-CARDS-EARLY.

Live edges' yardstick, one trade a stock at a time (`edge_board_replay.py`, 2018–26), before → now: Top 30 best box undercuts +0.82R → +0.26R, breaks +0.52R → +0.29R; early leaders +0.74R → +0.60R; 3+ green flags +0.81R → +0.52R;
health +3 +0.99R → +0.79R; rested legs +1.90R → +0.22R; ex-leaders +0.32R → +0.17R; off-list +0.20R → +0.08R; industry take-offs −0.12R → −0.14R. The card now lists the edges by this figure, highest first.

## 3. The ones worth leaning on, and why they might work

The reasons are our ideas; the numbers are tested.

- **Early leaders hold up.** 5 or 6 of the six points and the next break of the prior day's high: +0.72R a trade (7,736, 2020–26) against +0.26R for every other stock tested the same way. Random labels match that gap 0.3% of the time and it is still +0.63R without its best 3 trades. That stop sits under the entry day's low, known only at the close;
  with the stop at the prior day's low, known the night before, it made +0.46R against −0.04R, the same gap. 10.8% went on to at least double as model-book leaders against 1.67%. The six points find stocks whose price has turned violently while the 12-month RS number still looks backward, in an industry where others are already at RS 90. Buyers who screen on RS haven't arrived yet; that is who
  you sell to. It pays in bursts: ahead of the rest in 3 of 7 years (2020, 2025 and 2026), and about zero with QQQ under its 200-day.
- **Buy QQQ's pullbacks above its 200-day.** Top 30 breaks +0.41R against −0.01R, and +0.22R against +0.05R in 2008–17. Selling clears out weak holders while the long trend still brings buyers back. The gap goes the same way in the earlier decade, though thinner: 8 of 12 nearby settings were ahead then, and only 1 was clearly more than luck (9 of 12 on 2018–26).
- **Stand aside when QQQ is stretched after a calm run.** Breaks −0.60R against −0.01R; −0.32R against +0.05R in 2008–17. The late buyers are already in. Undercuts in 2008–17 went the other way (+0.45R against +0.18R), so it is a caution for breaks.
  It rests on 13 stretches, and at the app's own setting (RSI 70) luck could explain the gap in both periods; on 2018–26 it can't at 55 and 60.
- **Moves with SPY, or on its own.** This one got cleaner. Top 30 breaks climb from −0.30R when a stock's daily moves have under 0.1 correlation with SPY's to +0.62R at 0.6 or more; undercuts from −0.51R to +1.00R. A stock that follows the market gets
  its push; one that doesn't has to do it alone. In 2008–17 the steps showed no pattern, and stocks moving on their own trailed only slightly on breaks (−0.03R against +0.05R).
- **Health score in a leader's pullback.** It still sorts what happens next: a new high within 120 sessions 69% at +3 against 17% at −2. The trade gap is smaller (+0.60R against +0.48R for every score), and without the 3 best trades it is gone (+0.46R against +0.46R): the score says who recovers, not which dip pays.
- **Ex-leaders whose RS line has won back 40% or more.** +0.91R (413) against −0.25R. The market is paying for them again relative to everything else, not just lifting them with the tide. RS back over 80: +0.98R (738) against 0.00R, but 2025 made most of it.
- **Half the drop won back with RS 70+.** +0.27R (7,433) against +0.10R. A leader that has already recovered half has shown who is in charge. As an account it makes 3.1% a year against QQQ's 17.6%, so it ranks names; it isn't a portfolio.
- **Off-list stocks coming back over the 9 or 21EMA.** +0.12R (10,562) against +0.03R, and +0.09R against −0.04R in 2008–17. Small, steady, both decades.

## 4. The ones that lost their footing

- **Rested leg.** Quiet rests fell from +6.47R to +1.33R (303), and outside 2020 it lost money (−0.49R over 231 trades). The big winners were companies under $1B at the time: RIOT and AXTI were $0.4B to $0.7B. Ranked without the
  $1B line, rested legs on $0.3B to $1B companies made +6.13R (163), +2.97R without the 3 best trades, against +0.44R (644) for the bigger ones on that list. AXTI and RIOT made 85% of it, and small companies are only in the file if they lived, so it is a lead, not
  a result: sprint RESTED-UNDER-1B. Inside $1B+ the split goes the other way: $10B+ names +3.20R (163; NIO in 2020 made most), $1B to $10B −0.24R (547). Heavy-volume rests lose now (−0.14R).
- **The best box** (#1 in its industry, RS top 10, moves with SPY): +1.45R (402) on undercuts, +0.61R without VRT and +0.08R without its 3 best stocks, against +0.11R for the list. Being #1 by itself is worth +0.31R against −0.06R, and in 2008–17 it was worth nothing.
- **The 21EMA dip that closed under the 9EMA first**, in #1 stocks: it reverses (+0.19R against +0.51R straight down). Taken off the map card.
- **Industry 200-day trend rank.** It sorts industries better than before (rank correlation 0.086, was 0.053; top tenth +1.36 points over the median industry in 63 sessions, bottom tenth −1.89), but no longer sorts the trades of their RS 80+ members (top fifth +0.25R, the rest +0.37R).
  The first dated reading came out far too good, because a daily rebalanced index of small bouncing stocks compounds the bounces; an industry's return is now the median of what its members that evening went on to make. Weekly dates overlap, so t 7.5 is about 2 on separate dates.
  Themes, measured the same way, read 0.062 (was 0.215), and theme lists are still today's.

## 5. Fills: what a U&R on daily or hourly bars flatters

Two separate things made these figures too good, and PR 726 found the second: an undercut fill is dated before that day's low is known. We priced the leader-health and green-flag entries at the close instead, when the day's low is a fact (`at_the_close.py`):

| Bought at | Health +3 | +2 | −2 | Every score | 4 green flags | Every 15% break |
|---|---|---|---|---|---|---|
| The prior low, during the day (the study's fill) | +0.62R | +0.72R | +0.32R | +0.48R | +0.58R | +0.39R |
| The close | +0.19R | +0.29R | −0.04R | +0.08R | +0.21R | −0.04R |

(The daily files round prices to cents here, so +3 reads +0.62R where the card says +0.60R.)
Health still sorts at the close (+2 and +3 best, −2 worst) and the level drops by about 0.4R. The flags hardly do: 3 or 4 green made +0.03R (1,587) against −0.12R for 0 to 2, and only 4 of 4 stands out. The card says so. The 5-minute check from PR 726 (−0.31R against −0.11R on hourly bars, 14 weeks) uses recent bars and today's names, too short to rerun. Breaks of the prior day's high avoid it when the stop is the prior day's low, known the night before: early leaders made +0.46R against −0.04R that way.

## 6. What isn't covered

- Companies delisted before 2025 aren't in the price file, so these levels still lean high.
- Industry labels are today's.
- Not rerun: the Top 20 against the universe by the prior day's RS, the app's exits against the older ones, the four Billboard signs that failed, and on the leader-health card the hourly read, the split by width at the fill, the account test, the 5-minute check and the tops study's signs. The app labels the Billboard and
  leader-health ones (sprint DATED-REST).
- A company with no share count in the file is let in on $20M a day instead of the $1B line: 54 of 10,879 checklist trades.
- The nightly early-leader model (`emergence_model.json`) and every live rule are unchanged. Only the figures moved.
- 134 companies were in the price file twice (old and new ticker). They count once (`aliases.json`).

## Where each finding goes

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| 5 or 6 of 6 checks on companies as they were | +0.41R vs −0.08R; account 0.7% a year vs QQQ 17.6% | control lands near the published figure ✓, 2008–17 ✗, without 2020 ✗, account ✗ | Picks pill and Checklist tested line (`TOP_RS_CHECKS_HISTORY`, `TOP_RS_CHECKS_ACCOUNT`) | report 2026-12-26 |
| All 6 checks, both eras | +1.19R (888) 2018–26, +0.20R without 2020; +0.59R (340) 2008–17 | few trades, no luck test yet | Lab, first two sections; sprint CHECKS-DATED | report 2026-12-26 |
| New cuts for the checks on dated names, both eras | not tested yet | none yet | Sprint CHECKS-DATED | report 2026-12-26 |
| Early leaders, next break of the prior day's high | +0.72R (7,736) vs +0.26R | noise p 0.003 ✓, without best 3 +0.63R ✓, 3 of 7 years ✗, 2008–17 not run | Today's card, chip, Live edges (`EMERGENCE` figures in `LEADER_EDGES`) | report 2026-12-26 |
| Leader health, green flags, stop width, won-back share, comebacks | table in § 2 | at the close § 5; 2008–17 not run | Leader-health card, ex-leader card, Today's groups (`LEADER_HEALTH_AT_CLOSE` and the cards' constants); sprint LEADER-CARDS-EARLY | report 2026-12-26 |
| QQQ pullback and overbought signs, leaders move with the market | table in § 2 | 2008–17: breaks ✓ ✓ ✗; overbought at RSI 70 inside luck in both periods ✗ | Billboard pop-ups, with 2008–17 beside them (`EARLY_YEARS`) | report 2026-12-26 |
| Stacked map, #1 chip, moves on its own | table in § 2 | 2008–17 weak | Today's map and Picks chips, with 2008–17 (`STACK_GRID`, `ownMovesChipHtml`) | report 2026-12-26 |
| Rested leg quiet / heavy, breakout line | +1.33R / −0.14R; breakout +0.25R (614), −0.23R without NIO | 2020 made it ✗, 2008–17 ✗ | Rested card says so; moved down in Live edges | report 2026-12-26 |
| Rested legs on $0.3–1B companies | +6.13R (163) vs +0.44R at $1B+ on the same list; early leaders there +0.20R | AXTI and RIOT made 85% ✗, only survivors ✗ | Sprint RESTED-UNDER-1B | report 2026-12-26 |
| Industry 200-day trend rank | sorts industries (0.086) and themes (0.062), not members' trades | overlap: t about 2 | Themes → Ranks pop-up `groupSlopePopHtml` | report 2026-12-26 |
| Ex-leader 200-day line, cuts around it (fall of 30, 40, 50%; RS stage at 75, 85) | all five ahead of never-leaders, +0.04R to +0.48R; best with RS 75: +0.49R vs +0.01R | no luck test on RS 75 | Sprint COMEBACK-RS75 | report 2026-12-26 |

## Rerun

`EL` = the dated panel (`scripts/early_leaders_hold/build_wide_panel.py`, built copy in the channel folder `early-leaders/panel/`; `patch_ended.py` after it). Run the heavy steps one at a time (4 to 6 GB each).

1. `scripts/dated_universe/aliases.py`; then for the checklist `checklist.py today pub`, `checklist.py dated pub`, `checklist.py dated early` and `checklist.py app`.
2. Top 30: `build_lab.py`, `run_lab.py dated|today pub|early OUT`, `run_script.py` for the linked, stacked and rested scripts, `rested_numbers.py`, `app_numbers.py dated|today pub|early OUT`, then `gather.py` → `knowledge/dated_universe/top_rs.json`.
3. Leaders: `build_leader_root.py DST`, `run_leaders.sh DST` (about an hour), `run_position.py`, `run_entry_proofs.py`, `at_the_close.py`, `run_replay.py`.
4. `to_app.py` writes the constants, `side_by_side.py` the table above. Tests: `tests/test_dated_universe.py`, `tests/test_dated_checklist.py`, and each card's own test reads its constant.
