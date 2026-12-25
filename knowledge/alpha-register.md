# Alpha register

**Every finding that sorted trades, with where it is in the app or the task that will put it there.** The owner (2026-12-24): *"hidden alpha (that doesn’t prompt me to act or help me make
better or earlier decisions or surface top options for me to enter) is no alpha. This is a requirement."* How to judge one: `alpha-study-working-agreement.md` rule 17.

A study adds its rows here in the same PR. `tests/test_alpha_register.py` checks that each study and script exists, that the code named under "In the app" is still in the app, that each open task is on the sprint board,
and that every dated study is listed. R = a trade under the study's exits, next to the same trades without the finding; exits and years differ between studies, so compare across a row, not down the column.

## In the app

| Finding | R | Beside | Study | Script | In the app |
|---|---|---|---|---|---|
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
| Top 30 U&R account at full size only when 65%+ of leaders are above their 50-day | MAR 0.64 (2022-26 1.05); without its 3 best trades 0.54 | flat MAR 0.36 (0.53; 0.27) | `leader-next-2026-12.md` | `leader_greens/next/sizing` | Nothing | SIZING-CARD-CHECKS |
| Top 30 U&R account at full size on 5-6 of 6 checks | MAR 0.54 (2022-26 0.90); without its 3 best trades 0.44 | flat MAR 0.36 (0.53; 0.27) | `leader-next-2026-12.md` | `leader_greens/next/sizing` | Checklist chip with the per-trade result, not the account | SIZING-CARD-CHECKS |
| Earnings-day volume in the top fifth (honest-price entry) | +0.10R emergence, +0.12R RS 90+ (2022-26 only; within RS and ATR% strata; review fix) | bottom fifth | `leader-next-2026-12.md` | `leader_greens/next/fund` | Nothing | EARNINGS-REACTION-LINE |
| EPS up 25%+ and accelerating / and a beat at a leader's 15% break | +0.06R emergence (honest); +0.69R vs +0.50R at the break | names that fail it | `leader-next-2026-12.md` | `leader_greens/next/fund` | Nothing | EARNINGS-REACTION-LINE |
| Level entry on a Top 20 / Top 30 or RS 90+ name with the stop up to 0.5 ATR | U&R +1.17R, prior-day-high break +1.44R (hourly, 2024-26); daily +1.32R / +1.92R, 9 of 9 years | wider stops −0.13 to +0.45R | `leader-greens-2026-12.md` | `leader_greens` | Stop width; the tested block is on the leader-health card only | STOP-WIDTH-ALL |
| Group index's first 252-day high after a 63-session base | new high within 63 sessions 60%; after a 3-5 month base 81%, after 16+ months 10% (first pass) | same-return groups 36% | `leader-greens-2026-12.md` | `leader_greens` | Nothing | GROUP-BASE-HIGH |
| Inside a leading group: top 3 by RS, top 3 by ATR% | still RS 90+ at +63 sessions 27%; double within a year 23% | all members 11%; 12% | `leader-greens-2026-12.md` | `leader_greens` | Nothing | LEADING-GROUP-LEADERS |
| Late group milestones: first top-10 group rank, index high after a year-long base | member entries −0.18R, −0.40R (hindsight U&R fill; recheck on honest fills) | same date | `leader-greens-2026-12.md` | `leader_greens` | Nothing; a caution, not an entry | LATE-GROUP-CAUTION |
| Fallen leaders ranked by RS-line recovery from the post-peak low | AUC 0.70 both halves; top fifth 2x legs 22%, +0.33R | bottom fifth 5%, −0.17R | `leader-greens-2026-12.md` | `leader_greens` | Fallen-leader card, not sorted by it | FALLEN-RS-LINE-SORT |
| Leader-health read with QQQ over its 200-day | score +3 +1.37R; 3+ green account 47.3% a year | QQQ under it +0.03R; 9.1% | `leader-next-2026-12.md` | `leader_greens/next/sizing` | Health card, no tape line | HEALTH-CARD-TAPE |
| After a leader's 15% break, days 21-120: higher low then a prior-day-high break; half the drawdown won back | +0.58R (both halves); +0.32R (halves +0.30 / +0.33); first pass | same entries days 1-20 +0.49R; +0.03R | `leader-followups-2026-12.md` | `leader_greens/followups` | Nothing | AFTER-BREAK-ENTRIES |
| After a leader's 15% break, buy only above the 50-day | U&R at the close +0.26R; half drawdown +0.21R (first pass) | under the 50-day −0.05R; −0.21R | `leader-followups-2026-12.md` | `leader_greens/followups` | Nothing | AFTER-BREAK-ENTRIES |
| After a leader's 15% break, hold 60 sessions instead of the 50-day exit | higher-low prior-day-high break +0.83R (first pass) | 50-day exit +0.58R | `leader-followups-2026-12.md` | `leader_greens/followups` | Nothing | AFTER-BREAK-ENTRIES |
| U&R that opens 0 to 0.25 ATR above the prior low | +1.26R, 21% same-day stop-outs (hourly, Top 30, 2024-26; first pass) | 0.25+ ATR above +0.79 to +0.82R | `leader-followups-2026-12.md` | `leader_greens/followups` | Nothing | UAR-OPEN-GRADE |
| A stock on two edge lists the same evening, on leader pullbacks (first pass) | health +3 +1.86R (725), +1.34R without its best stock; early leaders +1.68R, but +1.08R without WDC | on one list +1.05R; +1.00R | `edge-board-2026-12.md` | `edge_board_overlap.py` | Today names the stocks on two lists, with no result | EDGE-OVERLAP |
| Early-leaders list held as an equal-weight basket, or with a 1 ATR stop | 21.5% a year 2020-26 (tranches 21.9%, drawdown −37%); 1 ATR stop +0.61R (first pass, survivorship) | QQQ 18.5%; unflagged −0.02R | `leader-followups-2026-12.md` | `leader_greens/followups` | Nothing | EARLY-BASKET |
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

## Tested, nothing here to act on

Read these before testing the idea again. Several fed a row above; the rest came out flat, or their gain is only in the Lab.

`atrp-regime-study-2026-12.md`, `atrp-run20-2026-12.md`, `atrp-sensitivity-2026-12.md`, `bars-entry-study-2026-12.md`, `divergence-followup-2026-12.md`, `leaders-bottom-up-2026-12.md`, `noise-line-recheck-2026-12.md`,
`r-expectancy-2026-12.md`, `rank-chart-radar-waves-2026-12.md`, `rested-leg-entries-2026-12.md`, `rested-leg-features-2026-12.md`, `rested-leg-price-vs-r-2026-12.md`, `rested-leg-robustness-2026-12.md`, `rmvp-study-2026-12.md`,
`rmvp-tune-study-2026-12.md`, `rs-entry-conditions-2026-12.md`, `rs-lab-round3-2026-12.md`, `rs-lab-round4-2026-12.md`, `rs-lab-round5-3r-2026-12.md`, `rs-winners-losers-features-2026-12.md`, `stockbee-v2-harness-2026-12.md`,
`theme-breadth-overheat-2026-12.md`, `theme-ranks-2026-12.md`

Not a trading study: `ai-model-audit-2026-12.md`.

## Can it be rebuilt from nothing?

Checked 2026-12-24 by reading every dated study for a recipe and for scripts that no longer exist. No script is missing. Studies behind the first table all carry one. Weaker spots, tracked as REPLICATE-OLD:
the round 3 to 5 scripts in `knowledge/picks-sources/` have scratch-folder paths at the top that must be edited; `atrp-run20-2026-12.md` and `rank-chart-radar-waves-2026-12.md` were run inline and no script was
kept (neither is in the tables above).
