# Alpha register

**Every finding that sorted trades, with where it is in the app or the task that will put it there.** The owner (2026-12-24): *"hidden alpha (that doesn’t prompt me to act or help me make
better or earlier decisions or surface top options for me to enter) is no alpha. This is a requirement."* How to judge one: `alpha-study-working-agreement.md` rule 17.

A study adds its rows here in the same PR. `tests/test_alpha_register.py` checks that each study and script exists, that the code named under "In the app" is still in the app, that each open task is on the sprint board,
and that every dated study is listed. R = a trade under the study's exits, next to the same trades without the finding; exits and years differ between studies, so compare across a row, not down the column.

## In the app

| Finding | R | Beside | Study | Script | In the app |
|---|---|---|---|---|---|
| Leader's 15% break: half or more of the drop won back, RS 70+, no new high yet; next break of the prior high, 1 ATR stop | +0.35R (6,346, one trade a stock at a time); new high within 120 sessions 71% | RS 70+ alone +0.21R, 49%; half back alone +0.15R; Top 30 by RS +0.16R; an account of it trails QQQ (7.5% vs 17.6%) | `entry-proofs-2026-12.md` | `entry_proofs` | Today's first leader group with tonight's high, leader-health card, Picks chip `leaderHealthWonHtml` `leaderHealthComeback` |
| Ex-leader's 200-day reclaim with the RS line having won back 40%+ of its own drop | +1.27R (335); without Apr-Jun 2025 +0.46R | under 40% −0.21R (736), lost in 7 of 9 years | `entry-proofs-2026-12.md` | `entry_proofs` | Ex-leader card, and Today's list sorted by it `fallenRslHtml` `_flOrder` |
| Top 30 U&R account: 0.5% on 5-6 of 6 checks, 0.1% on the rest | 20.8% a year, worst drop −50%; ahead of flat on 81% of 150 random versions | flat 0.5% 16.9%, −55%; QQQ held 17.6%, −36% | `entry-proofs-2026-12.md` | `entry_proofs` | Checklist tested line `TOP_RS_CHECKS_ACCOUNT` |
| Early-emergence list: 5–6 of six points before RS 90 (option 2 made live) | +0.99R next prior-day-high break (7,352); 12.2% became 2× leaders | rest of the same sample +0.29R; base 1.71% | `leader-edges-2026-12.md` | `leader_edges.py` | Today "Early leaders" with tonight's names, Picks chip, Lookup card `emergenceTodayHtml` `emergenceChipHtml` `emergenceCardHtml` |
| All the tested edges in one list for the next session, with a live record beside past records of the same length | one trade at a time, 2018–26: early leaders +0.74R, health +3 +0.99R, 3+ flags +0.81R, Top 30 boxes +0.82R / +0.52R, rested legs +1.90R | each edge's own baseline | `edge-board-2026-12.md` | `edge_board.py` | Today, on top: names by edge with entry prices, and the live record `edgeBoardHtml` `edgeScoreHtml` |
| Ex-leader's first close back over the 200-day after a 35%+ fall (option 4 made live; noise test failed, p 0.11) | +0.32R (1,071), prior-day-low stop | never-leaders +0.04R | `leader-edges-2026-12.md` | `leader_edges.py` | Today "Ex-leader comebacks" with fired and armed names (the 200-day price), Picks chip, Lookup card `fallenTodayHtml` `fallenChipHtml` `fallenCardHtml` |
| Ex-leader's RS crossing back through 80 (stage 2; 2025 carries it, −0.16R without 2025) | +1.24R at the close (587) | never-leaders +0.14R | `leader-edges-2026-12.md` | `leader_edges.py` | Inside the card only `fallenHistoryHtml`; chips and Today name only the 200-day trigger (an RS-80-only name: plain "↺ ex-leader") |
| Industry in the 80–90th percentile by 200-day trend, RS 90+ member's prior-day-high break | +1.03R (7,166) | top decile +0.34R; bottom half +0.11 to +0.43R | `leader-edges-2026-12.md` | `leader_edges.py` | Themes → Ranks: rank per row, sort, tested pop-up `groupSlopeRowHtml` `groupSlopePopHtml` |
| Theme / industry 200-day trend rank, group level | themes IC +0.215, top decile +1.88 pts; industries IC +0.053 | median group | `leader-edges-2026-12.md` | `leader_edges.py` | Themes → Ranks pop-up (themes marked an upper bound) `groupSlopePopHtml` |
| Leader-health score +3 in a leader's 15% pullback, re-read every close | +1.09R next-session U&R; new high within 120 sessions 76% vs 18% at −2 | all pullback sessions +0.57R, 42% | `leader-greens-2026-12.md` | `leader_greens` | Leader-health card, Picks chip, Today counts `leaderHealthScoreHtml` |
| Leader-health score on a held stock after a 15% drop (sorts new highs, hardly returns; a one-day change means nothing) | 10–15% under the peak at +3: 75% made a new high within 120 sessions | at −2 43%, all scores 60% | `position-health-2026-12.md` | `leader_greens/position_health.py` | Positions card, from a leader's 15% drop to a new high or 126 sessions `posHealthHtml` |
| 3+ green flags on a leader's 15% pullback, tight stop | +1.36R (width seen at the fill, 2024-26) | all pullbacks +0.56R (daily) | `leader-greens-2026-12.md` | `leader_greens` | Leader-health card: per green count `leaderHealthHistoryHtml`, and in the stop-width block under the tested entry `leaderHealthStopWidthHtml` |
| Undercut stop up to 0.5 ATR, filled during the day (first U&R after a leader's 15% break) | +1.26R (daily bars, width known only at the close); by width 0.1–0.25 ATR +2.40R to 1+ ATR −0.49R | wider −0.23R | `leader-greens-2026-12.md` | `leader_greens` | Leader-health card, under the tested entry: this fill's width and its group beside every width, with the caveat (the hourly +1.36R is the read with the width known at the fill; on the Lab's Top 30 it reverses) and that it doesn't pass rule 15 (issue #716) `leaderHealthStopWidthHtml` `LEADER_HEALTH_STOP_WIDTH` |
| A leader's 15% break on heavy volume | final top 41% vs 31% (2022-25), 42% vs 24% (2017-20) | any 15% break | `leader-tops-2026-12.md` | `leader_tops` | Red flag and dose on the leader-health card `leaderHealthAfterHtml` |
| A failed 50-day retest after a leader's peak | +14 points over plain drawdown, both periods | drawdown alone | `leader-tops-2026-12.md` | `leader_tops` | Since-the-break line on the leader-health card `leaderHealthAfterHtml` |
| Top 30, undercut: #1 in industry, RS top 10, moves with SPY | +3.10R | whole list +0.34R | `stacked-edges-study-2026-12.md` | `analyze_stacked_edges.py` | Today map `stackTodayHtml` |
| Top 30, prior-day-high break: the same three | +1.19R | whole list +0.14R | `stacked-edges-study-2026-12.md` | `analyze_stacked_edges.py` | Chart deck `stackDeck` |
| #1 in industry and RS top 10, 21EMA undercut | +1.27R | whole list +0.40R | `rank-volume-study-2026-12.md` | `analyze_rank_volume.py` | Picks / Morning / Watch `stackChipHtml` |
| #1 in industry, 21EMA undercut | +0.91R | the rest −0.17R | `winners-losers-2026-12.md` | `analyze_feature_split.py` | Map rows `STACK_GRID` |
| Correlation with SPY, breaks: under 0.1 to 0.6+ | −0.36R to +0.71R, flat from 0.2 to 0.5 | | `stacked-edges-study-2026-12.md` | `analyze_stacked_edges.py` | Map columns `STACK_LSUB` |
| Moves on its own (under 0.2), breaks | −0.27R | the rest +0.23R | `spy-linked-study-2026-12.md` | `analyze_spy_linked.py` | Picks `ownMovesChipHtml` |
| 21EMA undercut after a close under the 9EMA, in a #1 | +1.35R | straight down +0.25R | `stacked-edges-study-2026-12.md` | `analyze_stacked_edges.py` | Map names `stackDipText` |
| 40%+ of the Top 30 follow SPY, breaks | +0.47R | other evenings +0.01R | `leaders-linked-study-2026-12.md` | `analyze_leaders_linked.py` | Billboard `linkedRead` |
| QQQ pullback above its 200-day, breaks | +0.56R | list +0.09R | `market-breadth-study-2026-12.md` | `analyze_billboard_signs.py` | Billboard `QQQ_PB_TESTED` |
| QQQ overbought after a long calm run, breaks | −0.57R | list +0.09R | `market-breadth-study-2026-12.md` | `analyze_overheat_twin_sweep.py` | Billboard and Picks banner `QQQ_OB_TESTED` |
| Rested leg: 90%+ in 40 sessions, then 3+ quiet ones | +3.27R | Top RS +0.48R | `stockbee-momentum-rank-2026-12.md` | `analyze_rested_leg_robust.py` | Today card and Picks `restedChipHtml` |
| Off the list, back above the 9 or 21EMA after 1-10 closes under | +0.25R | same day +0.08R | `reclaim-study-2026-12.md` | `analyze_reclaim_watch.py` | Today card `reclaimTodayHtml` |
| Top 20 by the prior day's RS | +0.25R | universe −0.04R | `picks-sources-study-2026-12.md` | `analyze_picks_sources.py` | Picks bucket `top_rs` |
| The app's exits against the older ones | +0.23R | +0.05R | `entries-exits-study-2026-12.md` | `analyze_entries_exits.py` | Positions engine `advance.js` |
| 5 or 6 of the 6 Top RS checks (counted out of 6, U&R days) | +1.44R | 4 or fewer −0.06R | `buried-findings-2026-12.md` | `check_buried_findings.py` | Picks pill and Checklist `topRsChecksTestedText` |

## Not in the app the way it should be yet

| Finding | R | Beside | Study | Script | What the app has now | Task |
|---|---|---|---|---|---|---|
| Low near a gap zone without testing it | −0.01R | +0.54R | `gap-zones-study-2026-12.md` | `analyze_gap_zones.py` | The ▭ chip, no result | GAP-NEAR-CARD |
| Follow-through day only, no uptrend | −0.27R | +0.54R | `buried-findings-2026-12.md` | `check_buried_findings.py` | An amber line, no result | BILLBOARD-FTD-ONLY |
| Also top 20 by close ÷ 40-day average | +1.18R | +0.26R | `stockbee-momentum-rank-2026-12.md` | `analyze_momentum_rank.py` | The M40 chip, no result | M40-RESULT |
| Prior-low undercut with the 9EMA falling | −0.12R | rising +0.31R | `entries-exits-study-2026-12.md` | `analyze_entries_exits.py` | "9EMA ↓", no result | UAR-9EMA-RESULT |
| 21EMA undercut 2+ ATR off the 20-day high | +0.59R | +0.23R | `entries-exits-study-2026-12.md` | `analyze_uar21_pullback.py` | Nothing | UAR-DEPTH |
| 3+ green flags as the account's list at 0.5% risk (leader-break U&R) | 38.8% CAGR, Sharpe 1.05 with shares sized on the full-day stop; 11–14% sized on a width known at the fill (review) | all breaks 27.4% (1–8%), QQQ 17.6% | `leader-next-2026-12.md` | `leader_greens/next/portfolio` | Nothing (account result only in the doc) | LEADER-NEXT-LAB |
| Leader-break U&R account sized by stop width (≤ 0.7 ATR full, wider small) | 51.1% CAGR, MAR 1.53 on the full-day width; not yet live-knowable: width known at the fill 28.3%, MAR 0.83 (review); Lab list reverses (+0.33R vs +0.62R) | flat 0.5% 27.4%, MAR 0.81; wider −0.35R | `leader-next-2026-12.md` | `leader_greens/next/sizing` | Stop width, no result | SIZING-CARD-CHECKS |
| Earnings-day volume in the top fifth (honest-price entry) | +0.10R emergence, +0.12R RS 90+ (2022-26 only; within RS and ATR% strata; review fix) | bottom fifth | `leader-next-2026-12.md` | `leader_greens/next/fund` | Nothing | EARNINGS-REACTION-LINE |
| EPS up 25%+ and accelerating / and a beat at a leader's 15% break | +0.06R emergence (honest); +0.69R vs +0.50R at the break | names that fail it | `leader-next-2026-12.md` | `leader_greens/next/fund` | Nothing | EARNINGS-REACTION-LINE |
| Inside a leading group: top 3 by RS, top 3 by ATR% | still RS 90+ at +63 sessions 27%; double within a year 23% | all members 11%; 12% | `leader-greens-2026-12.md` | `leader_greens` | Nothing | LEADING-GROUP-LEADERS |
| Late group milestones: first top-10 group rank, index high after a year-long base | member entries −0.18R, −0.40R (hindsight U&R fill; recheck on honest fills) | same date | `leader-greens-2026-12.md` | `leader_greens` | Nothing; a caution, not an entry | LATE-GROUP-CAUTION |
| Early leaders bought after a washout: 35% or fewer of $1B+ stocks above their 200-day within 126 sessions, then QQQ back over its 200-day; industry in the top 40% by 200-day slope; held a year | Average name +28.5% a year later in 11 washouts, 11 of 11 ahead of QQQ; expect 2–4 points a year over QQQ | QQQ +15.6%, rest of the gate +11.3%; bought in every market the list trails QQQ (7.9% vs 15.6% a year) | `early-leaders-hold-2026-12.md` | `early_leaders_hold` | Nothing (the card lists names in every market) | WASHOUT-SWITCH |
| The same as an account inside the owner's 0.5% rule: 60 slots, 20% stop on a close, one year, idle money in QQQ | 18.3% a year, Sharpe 0.75 (20 slots, no stop 21.4%, breaks his rule) | QQQ 15.6%, 0.69; swing entries on the same names 12.6–15.5%; a weekly buy of the list 0.2–2.1 points behind QQQ | `early-leaders-hold-2026-12.md` | `early_leaders_hold` | Nothing | EARLY-BASKET-VIEW |
| The early-leaders card's trade result on names as they were, not today's radar names | +0.80R vs +0.34R, 2018–26 (8,557); prior-low stop +0.33R vs +0.01R; 2003–17 −0.01R; 2020 and 2025 carry it | card shows +0.99R vs +0.29R, same years | `early-leaders-hold-2026-12.md` | `early_leaders_hold` | The card's old figure | EARLY-CARD-FIX |
| Top RS lists on names as they were | Top 30 U&R at the close +0.16R, prior-day-high break +0.10R (prior-low stop, 2018–26) | same weeks on today's radar names +0.28R, +0.23R | `early-leaders-hold-2026-12.md` | `early_leaders_hold` | Published levels rest on today's names | DATED-UNIVERSE-RERUN |
| Prior-day-high break on a Top 20 / Top 30 or RS 90+ name with the stop up to 0.5 ATR (the undercut half was parked 2026-12-25) | +1.44R (hourly, 2024-26); daily +1.92R, 9 of 9 years | wider stops −0.13 to +0.45R | `leader-greens-2026-12.md` | `leader_greens` | Nothing | UAR-5MIN-RECHECK |
| Size by the batting average of the last 5 sessions' entries | MAR 0.41, ahead on 77% of random versions of the Top 30 U&R list | flat 0.31; doesn't carry to the comeback list | `entry-proofs-2026-12.md` | `entry_proofs` | Nothing | BATTING-AVG-LIVE |
| U&R fills on 5-minute bars against hourly ones | −0.31R; 42% stopped the same day | hourly −0.11R, 25% (Sep 11 to Dec 18, 2026) | `entry-proofs-2026-12.md` | `entry_proofs` | A line in the health card's stop-width block; hourly U&R levels elsewhere read too high | UAR-5MIN-RECHECK |
| A stock on two edge lists the same evening, on leader pullbacks (first pass) | health +3 +1.86R (725), +1.34R without its best stock; early leaders +1.68R, but +1.08R without WDC | on one list +1.05R; +1.00R | `edge-board-2026-12.md` | `edge_board_overlap.py` | Today names the stocks on two lists, with no result | EDGE-OVERLAP |
| 10 groups furthest above their 21EMA, SPY up | +0.17R | any group +0.03R | `theme-radar-study-2026-12.md` | `analyze_group_ev.py` | Themes → Ranks, no result | GROUP-EV-FLOORS |
| Clean growth: sales up 25%+ two quarters running, share count up under 10%, on names still quiet (RS 40–89, no RS 90 in 63 sessions, 0–3 early points) | doubled within a year 4.6%, 2011–26, all three eras, 13 of 15 years | the rest 1.8% | `leader-fundamentals-2026-12.md` | `leader_greens/fundamentals` | Nothing | GROWTH-LIST |
| Clean growth in an industry ranked 0.7–0.9 by 200-day trend, next prior-day-high break | +0.71R owner stop, +0.32R prior-low stop (8,897); 2022–26 +1.09R, 2011–17 +0.20R; without 3 tickers +0.39R | strong industry only +0.35R, +0.04R | `leader-fundamentals-2026-12.md` | `leader_greens/fundamentals` | Nothing | GROWTH-LIST |
| Sales growth paid for with new shares (share count up 10%+): red flag | 40%+ falls within a year +6.5 points, 13 of 15 years | same date, volatility and RS | `leader-fundamentals-2026-12.md` | `leader_greens/fundamentals` | Nothing | DILUTION-FLAG |
| Early-leaders list names whose industry ranks 0.7–0.9 by 200-day trend | +1.36R, +1.33R prior-low stop (1,587 trades; today's names) | other names on the list +0.88R, +0.47R | `leader-fundamentals-2026-12.md` | `leader_greens/fundamentals` | The list and the rank, not joined | EARLY-GROUP-SORT |
| Backlog growing faster than sales | +2.2 points at 126 sessions, basket 14.6% a year (today's names, 9–21% coverage) | backlog slower 9.4% a year | `leader-fundamentals-2026-12.md` | `leader_greens/fundamentals` | Nothing | BACKLOG-LEAD |
| New buys by funds with a record of finding leaders early (13F) | doubled 11.1%, 38 of 38 quarters; no gain in R | the worst fifth of funds 5.5% | `leader-fundamentals-2026-12.md` | `leader_greens/fundamentals` | Nothing | LEADER-FINDER |
| Leaders follow SPY while QQQ is under its 200-day, breaks | +0.33R | −0.39R | `leaders-linked-study-2026-12.md` | `analyze_leaders_linked.py` | The sign, not split | LEADERS-LINKED-RECOVERY |
| Breakout that closes back under the entry: held to the stop | −0.14R | sold that close −0.34R | `big-volume-breakout-2026-12.md` | `analyze_big_volume.py` | No rule sells there; no result | BREAK-HOLD |
| MACD-line divergence before a Top 20 pullback buy | −0.07R | +0.66R | `divergence-study-2026-12.md` | `analyze_divergence.py` | Divergence lines on charts | DIVERGENCE-RS-CARD |
| Price-only dip-and-bounce rule for market bottoms | F1 0.74, 10 of 11 markers, found after the fact | credit/VIX timer F1 0.64, random weights the same | `bottom-timer-2026-12.md` | `bottom_timer` | Nothing; needs a holdout test first | BOTTOM-PRICE-RULE |
| TimesFM scared-model/width/ATR-expansion/greens-mode reads at leader entries (dose-ranked card) | +0.71R / +0.64R / +0.69R / +1.22R top slices | plain leader list +0.28R (7,224) | `timesfm-2026-12.md` | `timesfm` | Nothing (no nightly compute path or licence route yet) | TIMESFM-CARD |
| TimesFM day-3 re-forecast triage | +0.86R scared fifth | entry-day read +0.71R; plain +0.28R | `timesfm-2026-12.md` | `timesfm` | Nothing | TIMESFM-DAY3 |
| TimesFM mid-trade fan width at +2R/+5R | remaining R to +1.49R / +1.17R | remaining-R mean −0.09R / −1.61R | `timesfm-2026-12.md` | `timesfm` | Nothing | TIMESFM-MIDTRADE |
| 291-feature market bottom/top scores + breadth200 forecast | bottom dose SPY60 2.3 → 5.1% | any day; top score inverse | `timesfm-2026-12.md` | `timesfm` | Nothing | TIMESFM-MARKET-GATE |
| Dose-tiered sizing (pessimism/width) in account sim | MAR 1.26–1.36 / 1.18–1.27 | flat 0.25% MAR 0.96; flat 0.5% 1.38 at −77% DD | `timesfm-2026-12.md` | `timesfm` | Nothing | TIMESFM-SIZING |
| Tonight's-list TF card, forward-journalled | 275-candidate prototype 2026-12-18 | no forward record yet | `timesfm-2026-12.md` | `timesfm` | Nothing | TIMESFM-DAILY-RUN |
| TimesFM round-4 mid-trade width dial at +5R/+2R | remaining R −3.76 → +0.22R monotonic (891) | plain remaining −2.47R at +5R | `timesfm-round4-2026-12.md` | `timesfm` | Nothing | TIMESFM-MIDTRADE |
| TimesFM round-4 greens × pessimism rank + chop-drift | 3g 1.03R scared / 4g 0.60R loved; chop-drift top 0.65R | plain leader15 +0.13R | `timesfm-round4-2026-12.md` | `timesfm` | Nothing | TIMESFM-CARD |
| TimesFM round-4 early width doubler list + group width | double-rate 11.9% → 27.4% pre-RS90 | pool double-rate 17.4% at 4pts | `timesfm-round4-2026-12.md` | `timesfm` | Nothing | TIMESFM-CARD |
| 322-feature market gate bottom/top/canary | bottom SPY60 2.4 → 4.9%; washout-on early +1.22R | switch-off +0.41R | `timesfm-round4-2026-12.md` | `timesfm` | Nothing | TIMESFM-MARKET-GATE |
| TimesFM round-1 pulled-back leaders + veto bucket + corr60 habitat | leader favourite fifth +0.737%/20d; corr60>=0.5 IC +0.0511; Q1 veto −1.373% | leader cohort −0.294%; rs63-sorted leaders −1.036% | `timesfm-round1-2026-12.md` | `timesfm` | Nothing (raw tables frozen on research-data `timesfm/round1/`) | TIMESFM-CARD |
| TimesFM round-2 scared-model/width/ignition/greens-mode dial (deep dive) | q10 +0.71R / width +0.64R / ATR +0.69R / 4g+loved +1.22R; 3g+hated +0.83R corrected | plain leader list +0.28R (7,224; forecasts 6,730) | `timesfm-round2-2026-12.md` | `timesfm` | Nothing (raw tables frozen on research-data `timesfm/round2/`) | TIMESFM-CARD |

## Tested, nothing here to act on

Read these before testing the idea again. Several fed a row above; the rest came out flat, or their gain is only in the Lab.

`atrp-regime-study-2026-12.md`, `atrp-run20-2026-12.md`, `atrp-sensitivity-2026-12.md`, `bars-entry-study-2026-12.md`, `divergence-followup-2026-12.md`, `leader-followups-2026-12.md` (first pass, replaced by `entry-proofs-2026-12.md` and `early-leaders-hold-2026-12.md`), `leaders-bottom-up-2026-12.md`, `noise-line-recheck-2026-12.md`,
`r-expectancy-2026-12.md`, `rank-chart-radar-waves-2026-12.md`, `rested-leg-entries-2026-12.md`, `rested-leg-features-2026-12.md`, `rested-leg-price-vs-r-2026-12.md`, `rested-leg-robustness-2026-12.md`, `rmvp-study-2026-12.md`,
`rmvp-tune-study-2026-12.md`, `rs-entry-conditions-2026-12.md`, `rs-lab-round3-2026-12.md`, `rs-lab-round4-2026-12.md`, `rs-lab-round5-3r-2026-12.md`, `rs-winners-losers-features-2026-12.md`, `stockbee-v2-harness-2026-12.md`,
`theme-breadth-overheat-2026-12.md`, `theme-ranks-2026-12.md`

Not a trading study: `ai-model-audit-2026-12.md`.

## Can it be rebuilt from nothing?

Checked 2026-12-24 by reading every dated study for a recipe and for scripts that no longer exist. No script is missing. Studies behind the first table all carry one. Weaker spots, tracked as REPLICATE-OLD:
the round 3 to 5 scripts in `knowledge/picks-sources/` have scratch-folder paths at the top that must be edited; `atrp-run20-2026-12.md` and `rank-chart-radar-waves-2026-12.md` were run inline and no script was
kept (neither is in the tables above).
