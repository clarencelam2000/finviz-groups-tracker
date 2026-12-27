# Findings index: every study, every finding, where it lives and whether it reaches the app (FINDINGS-AUDIT, 2026-12-24)

Owner, 2026-12-24 (working agreement rules 17 and 18, his words): *"We must ensure that any and all alpha is never lost and that
our good work is well documented end to end"* and *"hidden alpha (that doesn’t prompt me to act or help me make better or
earlier decisions) is no alpha"*. This file is how we keep the first half (the method is ours, rule 18 § How we carry it out): every finding of every study, flat ones too, where its evidence lives and whether it reruns from the repo alone. **Where a finding is in the app, the authority is `alpha-register.md`** (rule 17, guarded by `tests/test_alpha_register.py`); the "In the app" column below was checked 2026-12-24 and updated for PR #719.

**Keep it current.** A study adds its rows here in the same PR as its doc (one row per finding in the doc's `## Where
each finding goes` table, at least the ones with an edge). `tests/test_repo_guards.py` fails if a study doc in
`knowledge/` isn't named here. Columns:

- **Reruns from the repo**: yes = code, run order and inputs are in the repo or on the `research-data` branch; partly =
  the code is here but something (run order, an input, a path) is missing, said in the row; refetch = the inputs are
  refetched from Yahoo, so a rerun is close but not byte-identical.
- **In the app**: where it shows as something that prompts a decision (card, chip, billboard sign, banner), or why not.
  "Lab" means the Lab tab only. "In progress" names the open PR, issue or thread.
- Numbers are copied from the study doc. Read the doc before quoting one; this index is a map, not the source.

## Data (frozen inputs)

| Input | Where | Used by |
|---|---|---|
| 10-year Yahoo daily bar cache (2,308 symbols, 2016-12-21 → 2026-12-18) | `research-data` branch, `bars10y/` (3 parts, sha256 in `SHA256SUMS`; joined `ec18998…84e8`). Same file as the quant channel's `stockbee/cache/bars10y.tar.gz`. | setup ledger, stockbee, rested leg, divergence, entries/exits, reclaim, winners/losers, rank-volume, SPY-linked, leaders-linked, big-volume, leader tops, leader greens, lab trades |
| Bottom-timer series and screenshots | `research-data` branch, `bottom_timer/` | bottom timer |
| 30-minute / 5-minute bar archive | `bars` branch (app archive, weekly) | bars-entry, reclaim (5-minute) |
| App history (picks, snapshots, deltas, themes) | default branch `data/` | picks-sources, r-expectancy, ATRP, theme radar, rotation |
| Dated index members | `data/market/ndx_membership.csv`, `sp500_membership.csv` | market breadth |
| Breadth bar cache 2000–2026 | refetched by `scripts/breadth_bars.py`; only copy in the finviz-app-development folder (`breadth-study/cache/`) | market breadth (sprint FREEZE-BREADTH-CACHE) |
| Derived trade tables (momrank, triage, rested-leg pickles) | rebuilt by the committed scripts from the bar cache (minutes); copies in the quant channel folder | stockbee, rested leg, divergence |

Fetch the bar cache: `git fetch origin research-data:refs/remotes/origin/research-data && git archive origin/research-data bars10y | tar x -C /tmp &&
cat /tmp/bars10y/bars10y.tar.gz.part-* | tar xz -C /tmp` → `/tmp/bars10y/<TICKER>.json`.

## Market-wide reads

| Study (doc) | Finding | Result vs baseline | Reruns from the repo | In the app |
|---|---|---|---|---|
| Market breadth (`market-breadth-study-2026-12.md`) | QQQ overbought after a long calm run | Breakouts −0.57R vs +0.09R | refetch | Billboard sign + Picks banner (built) |
| Market breadth | QQQ pullback above its 200-day | Breakouts +0.56R vs +0.09R; U&R +0.63R vs +0.22R | refetch | Billboard "Signs we watch" (built) |
| Market breadth | Breadth thrust | QQQ up 75–76% vs 64% any day; no edge on the list | refetch | Lab; Today's "last thrust" line on FACT-AUDIT |
| Market breadth | Washout under 20% | Breakouts +0.22R vs +0.09R; failed noise | refetch | Lab; washout line on FACT-AUDIT |
| Market breadth | "Under 15%, back over 20%" QQQ | +0.40R vs +0.23R (51); noise not run | refetch | Sprint THRUST-SIBLINGS |
| Market breadth | Late overheat (80%+, no washout 120) | Mixed | refetch | Lab; 80%+ streak on FACT-AUDIT |
| Buried findings (`buried-findings-2026-12.md`; floors table `buried-findings-checks.md`, written by `scripts/check_buried_findings.py`) | Follow-through window with no uptrend | −0.27R vs +0.54R (972); noise borderline | yes (`lab_trades.json` committed) | Amber line on Picks / Morning with no result; sprint BILLBOARD-FTD-ONLY (dose curve first) |
| Rs-lab round 3 (`rs-lab-round3-2026-12.md`) | "Both" market (my_up and up-or-FTD) | "Both" +0.61R (6,110) vs "any" +0.39R (10,799), Top 20 RS U&R; prior-low U&R alone +0.66R vs +0.41R is ledger row 6 (`rs-entry-conditions`) | partly (scripts in `knowledge/picks-sources/` hard-code an old scratch path, no run order; sprint RERUN-RS-LAB) | Market state line (built, with the amber states) |
| Leaders-linked (`leaders-linked-study-2026-12.md`) | 40%+ of the Top 30 follow SPY | Breaks +0.47R vs +0.01R; fails without the best 3 stretches | yes | Billboard `linkedRead` (built, PR #719) |
| Leaders-linked | Same, with QQQ under its 200-day | +0.33R vs −0.39R; found by slicing | yes | Sprint LEADERS-LINKED-RECOVERY |
| Divergence follow-up (`divergence-followup-2026-12.md`) | SPY daily divergence before Top 30 breakouts | −0.01R vs +0.23R; fails 2003–17 | yes | Not on the billboard (failed) |
| Divergence follow-up | Selling stretched winners with QQQ under its 200-day | +4.02R vs +3.68R held (334); checks not run | yes | Sprint SELL-WEAK-TAPE |
| Bottom timer (`bottom-timer-2026-12.md`) | Credit / VIX / breadth bottom timer | 20-day +2.3% vs +1.6% on any 5% dip day; random weights score the same | partly (rerun works with the doc's path rewrite; `read_markers_chart2.py` reads an upload path, the image is `omega_chart_fullres.jpeg` on `research-data`) | Nowhere (failed). Corrects the round-1 note used by #637 |
| Bottom timer | Price-only dip-and-bounce rule | F1 0.74, 10 of 11 Omega markers; found after the fact | partly (rerun works with the doc's path rewrite; `read_markers_chart2.py` reads an upload path, the image is `omega_chart_fullres.jpeg` on `research-data`) | Sprint BOTTOM-PRICE-RULE (locked 2023–26 holdout first) |
| Theme breadth overheat (`theme-breadth-overheat-2026-12.md`) | The Setup Factory's breadth tops | No top edge 2015–26 in 5 themes | refetch | Nowhere (failed) |
| Rank chart / radar waves (`rank-chart-radar-waves-2026-12.md`) | Group rank waves | Facts only, few months | yes (app data) | Radar view facts |
| Rotation depth (`rotation-depth-recheck-2026-12-11.md`) | Top 10 groups by regime_short_long | +1.25pp over 10 sessions (103 dates) | yes (app data) | The rotation ranking itself (built) |
| Divergence follow-up | Back at the 50-day within 20 sessions after 2+ divergences in a row | 52% vs 34% (any new high) | yes | Lab (divergence) |
| Divergence follow-up | Weekly divergence before an 8% drop in 13 weeks | SPY 24% vs 19%, QQQ 32% vs 27% | yes | Lab (divergence); not on the billboard |
| Winners vs losers | QQQ stretched above its 21EMA | Top 30 −0.35R vs +0.82R | yes | Not shown: doc only; issue #716 |

## Which stocks (lists and stock-level facts)

| Study (doc) | Finding | Result vs baseline | Reruns from the repo | In the app |
|---|---|---|---|---|
| Picks sources (`picks-sources-study-2026-12.md`) | Top 20 by RS beats the picks list | +0.19R vs −0.04R universe, 8/9 years | partly (old scratch path; sprint RERUN-RS-LAB) | Top RS list (built, selector v7) |
| Stockbee momentum rank (`stockbee-momentum-rank-2026-12.md`) | Momentum rank ≈ RS; rested-leg triage | Top 20 RS label +3.27R (522) | yes | Rested legs card (built) |
| Rested leg features / robustness (`rested-leg-features-2026-12.md`, `rested-leg-robustness-2026-12.md`; other entries: `rested-leg-alt-entries-replication.md`) | Volume dry-up during the rest | +5.93R vs +3.27R (252), blind threshold | yes | Rested card's "quiet rest" state (built) |
| Rested leg features / robustness | Hill climbs over 76–105 features | Walk-forward −0.43R / −0.23R vs +1.69R plain label | yes | Nowhere (overfit) |
| Stockbee v2 harness (`stockbee-v2-harness-2026-12.md`) | Next session above the trigger day's high | +11.0R vs +0.57R (rested leg, quiet, QQQ above 200-day) | yes | Rested card fact (built); buy-stop over the high tested worse, also on the card |
| Stockbee v2 harness | Stockbee ranking alone, v2's 16 features, "don't chase" | About zero; no feature reaches t 2 | yes | Nowhere (failed) |
| Rested leg entries (`rested-leg-entries-2026-12.md`) | Breakout line for top 10 by RS | +2.0R (436); ranks 11–20 +0.3R | yes | Top 10 built; top 20 waits on PR #642 (owner merge) |
| Rested leg price vs R (`rested-leg-price-vs-r-2026-12.md`) | Stop is hit before the move most of the time | 65% of rising trades stopped first | yes | Lab |
| RS winners vs losers (`rs-winners-losers-features-2026-12.md`) | RS 98–99; $125M+/day; not crowded / not stale; rising breadth | +1.00R vs −0.19R; +1.55R vs −0.02R; +0.99R; +1.09R | partly (sprint RERUN-RS-LAB) | Parts of the 6-point checklist chip (built, no result shown) |
| Buried findings | 5 or 6 of the 6 Top RS checks | +1.44R vs −0.06R (3,108), 7/9 years | yes | In progress: PR #717 puts the result on the "n/6" chip and Checklist, waits on owner merge |
| Buried findings | Low near a gap zone without testing it | −0.01R vs +0.54R (1,413), 0/9 years better | yes | In progress: PR #684 (second pass + mock), waits on owner |
| Buried findings | Also top 20 by close ÷ 40-day average | +1.18R vs +0.27R | yes | Lab; the rested card carries the stronger form |
| Winners vs losers (`winners-losers-2026-12.md`) | #1 RS stock of its industry | +0.91R vs −0.17R (Top 30 21EMA U&R) | yes | Picks "#1 in industry" chip (built) |
| Rank-volume (`rank-volume-study-2026-12.md`) | #1 in industry and top 10 by RS | +1.27R vs +0.15R | yes | Picks mark "RS top 10" (built) |
| SPY-linked (`spy-linked-study-2026-12.md`) | Moves on its own (correlation under 0.2) | Breaks −0.29R vs +0.08R, undercuts −0.19R vs +0.26R | yes | Picks "Moves on its own" chip (built) |
| Big-volume breakout (`big-volume-breakout-2026-12.md`) | $1B+ a day on breakouts | Top 30 +0.69R vs +0.05R; fails on fresh stock-days | yes | Lab (corrected) |
| Big-volume breakout | Breakout closes back under the entry: hold | −0.14R held vs −0.34R sold | yes | Lab (the app has no rule that sells there) |
| Leader greens (`leader-greens-2026-12.md`) | Four green flags at a leader's 15% break | New high in 120: 72% vs 37%; first U&R +0.96R vs +0.27R; rule 15 floors (drop top 1 / top 3, noise) not run: sprint LEADER-GREENS-FLOORS | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | In progress: leader health card, thread "Build on the leader green-flag study" |
| Leader greens | Early-emergence flag | Flags future 2x leaders a median 64 sessions early; entries +0.51R vs +0.29R | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Made live as the six-point list: `leader-edges-2026-12.md` (below) |
| Leader greens | Second-wave ex-leaders | 47.6% vs 36.1% lead again; 200SMA reclaim +0.45R | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Made live with its floors run (noise failed): `leader-edges-2026-12.md` (below) |
| Leader edges (`leader-edges-2026-12.md`) | Early-emergence list, 5–6 of six points | 12.2% became 2× leaders vs 1.71%; next prior-day-high break +0.99R vs +0.29R (7,352); noise p 0.003; 4 of 7 years | yes (`scripts/leader_greens/edges/`, `LG_ROOT`; tables in `knowledge/leader_greens/edges/`) | Today, Picks chip, Lookup card (`emergenceCardHtml`) |
| Leader edges | Ex-leader comeback (first close over the 200-day after a 35%+ fall; RS 80 cross) | +0.32R vs +0.04R (1,071), 7 of 9 years, noise failed (p 0.11); RS 80 +1.24R vs +0.14R, 2025 carries it (without 2025 −0.16R) | yes (same) | Today, Picks chip, Lookup card (`fallenCardHtml`), failed noise stated; RS 80 named only inside the card |
| Leader edges | Group 200-day trend rank; take-off top 3 | industries IC +0.053, themes +0.215 (upper bound); RS 90+ members' breaks decile 9 +1.03R vs decile 10 +0.34R (noise p 0.08); take-off top 3 first-20-session entries −0.12R vs +0.29R (229 take-offs, rule fixed 2026-12-25) | yes (same) | Themes → Ranks (`groupSlopePopHtml`, `groupTakeoffHtml`) |
| Edge board (`edge-board-2026-12.md`) | Every edge replayed with the live rules, one trade per stock at a time | early leaders +0.74R, health +3 +0.99R, 3+ flags +0.81R, Top 30 boxes +0.82R undercut / +0.52R break, rested +1.90R, ex-leaders +0.32R, off-list +0.20R, take-offs −0.12R; every-signal numbers equal each study's | yes (`scripts/edge_board_replay.py`, `LG_ROOT`; `knowledge/edge_board/backtest.json`) | Today → Live edges (`edgeBoardHtml`) and its live record (`edgeScoreHtml`) |
| Edge board | Stocks on two edge lists the same evening (first pass) | better on leader pullbacks (health +3 +1.86R vs +1.05R, +1.34R without its best stock); early leaders lean on one stock (+1.08R without WDC vs +1.00R); nothing on breaks | yes (`scripts/edge_board_overlap.py`) | Names only; sprint EDGE-OVERLAP |
| Edge board | Industry take-off names on four entries | −0.12R next break, −0.11R 1 ATR stop, −0.04R next open; +0.81R at the close is one trade | yes (`scripts/edge_board_replay.py`, `scripts/edge_board_takeoffs.py`) | Scoreboard line; kept off the entry list |
| Position health (`position-health-2026-12.md`) | The leader-health level on a held leader in a 15% pullback; its one-day change; the score in an ordinary open trade | new high within 120 sessions at the same distance from the peak: 75% at +3 vs 43% at −2 (10–15% under); returns vs SPY mostly 2020 and 2025; change means nothing; ordinary trades little to sort | yes (`scripts/leader_greens/position_health.py`, `LG_ROOT`) | Positions card (`posHealthHtml`); the other two not shown |
| Leader next (`leader-next-2026-12.md`) | Earnings-day volume in the top fifth (honest-price entry) | +0.10R emergence, +0.12R RS 90+ (2022–26 only) within strata, after the after-hours report-date fix (review 2026-12-24; was +0.14); study's hindsight-fill +0.30R | refetch (Yahoo earnings calendar; per-file sha256 kept; code in `scripts/leader_greens/next/fund/`) | Not shown: sprint EARNINGS-REACTION-LINE |
| Leader next | EPS 25%+ and accelerating; and a beat at a 15% break | +0.06R emergence (honest); +0.69R vs +0.50R at the break; −0.17R for accelerating at the break | refetch (as above) | Not shown: sprint EARNINGS-REACTION-LINE |
| Leader next | EPS features in a ranking model; losing-money companies and 2x runs | AUC 0.811 vs 0.819 price-only (no lift); 2x 6.8% vs 1.2%, era-bound | refetch (as above) | Lab only (sprint LEADER-NEXT-LAB) |
| Leader next | Chart-picture and sequence CNNs vs hand features | AUC 0.558 / 0.726 vs 0.755 (new high); residual flat | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Lab only (sprint LEADER-NEXT-LAB) |
| Leader next | tsfresh's 1,500 generic features vs hand features; blends vs a seed control | 0.743 vs 0.761; RS 90 blend 0.767 vs seed control 0.772 and hand alone as a per-date rank 0.768 (`seed_control3.py`, review); echo residual +0.31R vs +0.04R, 2025-heavy, not live-computable | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Lab only (sprint LEADER-NEXT-LAB) |
| Leader next | Green-flag count vs every model on 15% breaks | new high in 120 AUC 0.61 vs 0.54–0.55; E5 top fifth +1.20R vs +0.24R | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Leader health card (PR #720) carries the count |
| Leader fundamentals (`leader-fundamentals-2026-12.md`) | Clean growth: sales up 25%+ on the year two quarters running, share count up under 10% | Quiet names (RS 40–89, no RS 90 in 63 sessions, 0–3 early points) doubled within a year 4.6% vs 1.8%, $1B+ on the date, 2011–26, 3 of 3 eras, 13 of 15 years (3.1 vs 1.7 without the ten most frequent doublers); any RS, same date, volatility and RS +2.0 points (noise 3%); 36% of big leaders had sales +25% a year before their breakout vs 16% of the market. Basket 15.8% vs 8.1% a year 2018–26, 7.8% vs 12.6% 2011–17 | refetch (SEC; `scripts/leader_greens/fundamentals/run_all.sh`, own contact email; dated panel from PR 727) | Not shown: sprint GROWTH-LIST |
| Leader fundamentals | Clean growth in an industry ranked 0.7–0.9 by 200-day trend, next prior-day-high break | +0.71R / +0.32R (owner / prior-low stop, 8,897) vs +0.35R / +0.04R; 2022–26 +1.09R, 2011–17 +0.20R; 7 of 16 years; without 3 tickers +0.39R vs +0.31R | refetch (same) | Not shown: sprint GROWTH-LIST |
| Leader fundamentals | Sales growth paid for with new shares (count up 10%+) | 40%+ falls within a year +6.5 points vs same date, volatility and RS; 13 of 15 years, 3 of 3 eras | refetch (same) | Not shown: sprint DILUTION-FLAG |
| Leader fundamentals | Early-leaders list by industry 200-day trend rank | rank 0.7–0.9 +1.36R / +1.33R vs +0.88R / +0.47R (1,604 of 7,437 list rows; today's names) | refetch (same) | Not shown: sprint EARLY-GROUP-SORT |
| Leader fundamentals | Backlog growing faster than sales | +2.2 points at 126 sessions; basket 14.6% vs 9.4%, no lift in doubling; 9–21% coverage, today's names | refetch (same) | Not shown: sprint BACKLOG-LEAD |
| Leader fundamentals | Funds with a record of finding leaders early (13F) | Best fifth's new buys doubled 11.1% vs 5.5%, 38 of 38 quarters; no gain in R | refetch (same) | Not shown: sprint LEADER-FINDER |
| Leader fundamentals | Sales acceleration, net new 13F holders, insider clusters, 79 fundamentals added to the 347-input price model | No lead time; trades 0; −1.6 points; AUC 0.816 → 0.818 | refetch (same) | Nowhere (tested, nothing to act on) |
| Leader greens | Group breadth thrust | Entry lift gone on honest fills (+0.06R) | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Group fact only |
| Leader greens | Model-book list (3,176 runs, 797 core) | — | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | In progress: model-book Lab tab (same thread) |
| Leader tops (`leader-tops-2026-12.md`) | Heavy-volume 15% break | Final 41% vs 31% (2022–25), 42% vs 24% (2017–20) | yes (rerun 2026-12-24, all check figures match) | In progress: red flag on the leader health card |
| Leader tops | Failed 50-day retest after the peak | +14 points above plain drawdown, both periods | yes, except the halves table's script (sprint LEADER-TOPS-HALVES) | Not shown: issue #716 (FINDINGS-SURFACE) (health card "since the break" line, Positions) |
| Leader tops | Classic topping candles and divergences | Lift 0.87x to 1.09x | yes | Nowhere (failed) |
| Leader tops | Sell only heavy-volume breaks (holder) | −5 / −9 points of mean return, median drop halved | yes | Not shown: doc only, not in the Lab; exit rules are the owner's; issue #716 |
| Leaders bottom-up (`leaders-bottom-up-2026-12.md`) | Leading / mediocre / lagging maps | Facts; outcome study `analyze_leaders.py` | yes | Radar view (built) |
| Theme radar (`theme-radar-study-2026-12.md`) | Top 10 groups by g_ext21, up tape, U&R | +0.17R vs +0.03R (55,913); noise not run | yes | Lab; sprint GROUP-EV-FLOORS |
| Theme radar | Group new burst wave | +2.06pp over 10 sessions but +0.02 to −0.21R as trades | yes | ⚡ chip on FACT-AUDIT |
| Theme ranks (`theme-ranks-2026-12.md`) | Theme ranking from the radar basket | Facts (and a bad-bar fix) | yes (app data) | Themes table (built) |
| Divergence (`divergence-study-2026-12.md`) | RSI / MACD-histogram divergence at a 60-day high with the RS line down | −0.54R vs +0.53R (302); dose curve not run | yes | Sprint DIVERGENCE-RS-CARD |
| Divergence | MACD-line divergence before a Top 20 RS pullback buy | −0.07R vs +0.66R; fails on breakouts | yes | Lab |
| Divergence | Any divergence alone | Same as other new highs | yes | Nowhere |
| SPY lower low, stock higher low (PR #714, not merged) | The chart's "Tall RS" mark as trades | +0.13R vs +0.21R; no version beats luck | yes, on its branch | Waits on PR #714 merge |
| Enhanced volume (PR #666, not merged) | Heavy volume with a weak close the day before | Cuts breakouts and U&R (numbers in the PR) | yes, on its branch | Waits on PR #666 merge, then sprint ENHANCED-VOL |
| Divergence pivots (PR #582, not merged) | PeopleWish's divergence pivot | Break-even alone; works when many converge after a market low | yes, on its branch | Waits on PR #582 merge |
| SPY-linked | Moves with SPY and #1 in its industry | Top 30 undercuts +1.50R vs neither −0.17R | yes | Today map `stackTodayHtml` (built, PR #719: with RS top 10, +3.10R) |
| SPY-linked | Moves with SPY (linked) on Top 30 undercuts | +0.80R vs +0.14 to +0.20R | yes | Map columns `STACK_LSUB` (built, PR #719) |
| Winners vs losers | Top 30 stocks that move with SPY, 21EMA undercuts | +1.40R closest fifth vs −0.38R least linked | yes | Map columns `STACK_LSUB` (built, PR #719) |
| Big-volume breakout | Calm $1B+ stocks on breakouts | +1.94R vs +0.25R | yes | Not shown: doc only; issue #716 |
| Big-volume breakout | Moves with SPY, on breakouts | +0.61R vs −0.02R | yes | Not shown: doc only; issue #716 |
| Rank-volume | $1B+ a day on 21EMA undercuts | +1.06R vs +0.25R; "not settled" in the doc | yes | Lab (rank-volume) |
| Buried findings | RS 98+ on Top 30 U&R | +0.89R vs +0.13R | yes | Part of the checklist chip (one check); the split alone isn't shown |
| Buried findings | Low tested a gap zone | +0.86R vs +0.39R | yes | Lab (gap zones); the Picks ▭ chip shows the zone, not this result (sprint GAP-NEAR-CARD) |
| Picks alpha assessment (`investigations/picks-alpha-assessment-2026-07-14.md`) | Group-selection alpha, Jun–Jul 2026 | No edge; point estimates negative at tiny N | no (code ran in a session scratchpad, not committed) | Nowhere (no edge) |
| Picks alpha audit (`investigations/picks-alpha-2026-09-05-significance-audit.md`) | What `evaluate_picks.py` measures; three corrections | Raw "negative at every horizon" overstated | yes (`scripts/evaluate_picks.py`) | Nowhere (method note) |
| RS alpha retrospective (`investigations/rs-alpha-retrospective-2026-12-17.md`) | Top 20 RS prior-low U&R, "both" market | +0.66R (2,002), both halves; ledger row 6 | partly (sprint RERUN-RS-LAB) | Top RS list and checklist (built) |
| Stacked edges (`stacked-edges-study-2026-12.md`) | Top 30 undercut that is #1 in industry, RS top 10 and moves with SPY | +3.10R vs whole list +0.34R | yes | Today map (built, PR #719) |
| Stacked edges | Prior-day-high break with the same three | +1.19R vs +0.14R | yes | Chart deck (built, PR #719) |
| Stacked edges | Correlation with SPY, breaks, in steps | −0.36R to +0.71R; flat from 0.2 to 0.5 | yes | Map columns (built, PR #719) |

## Entries, stops and exits

| Study (doc) | Finding | Result vs baseline | Reruns from the repo | In the app |
|---|---|---|---|---|
| Leader greens option 5 | Stop ≤ 0.5 ATR at the first U&R after a leader's 15% break, with 3+ green flags (width known at the fill) | +1.36R hourly (462); daily +1.63R (1,346), 9/9 years. Tested only on leaders after a 15% break; any flag count there: stop ≤ 0.5 ATR +1.26R vs −0.23R | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Leader-health card, under the tested entry (`leaderHealthStopWidthHtml`, issue #716 STOP-WIDTH-FACT): this fill's width, every width's R, the hourly read and the fill-order / Lab Top 30 caveats; stated as a tested fact, not past rule 15 |
| Leader next (`leader-next-2026-12.md`) § 1 | 3+ green flags as an account's list at 0.5% risk (owner cap) | 38.8% CAGR, −39% DD, Sharpe 1.05 vs all breaks 27.4% / −34% / 0.86, QQQ 17.6%; rerun from the repo copy matched; shares sized on the full-day stop: 10.7–14.1% (all breaks 1.0–8.0%) on a width known at the fill (`sizing/review_checks.py`, review) | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Not shown: sprint LEADER-NEXT-LAB |
| Leader next § 2 | Size the leader-break U&R by stop width (≤ 0.7 ATR 0.5%, wider 0.1%) | 51.1% CAGR, MAR 1.53 vs flat 0.5% 27.4% / 0.81 on the full-day width (known only at the close); width known at the fill 28.3% / 0.83, matched +0.00; Lab list (stop known at entry) +0.33R vs +0.62R (review) | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Not shown: sprint SIZING-CARD-CHECKS |
| Leader next § 2 | Lab Top 30 sized by leader breadth (65%+ above the 50-day) / by the 6-point checklist | MAR 0.64 / 0.54 vs flat 0.36; 2022–26 1.05 / 0.90 vs 0.53; without each account's own 3 best trades 0.54 / 0.44 vs 0.27 (review fix of drop-top-3) | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) (reads `data/research/lab_trades.json`) | Not shown: sprint SIZING-CARD-CHECKS |
| Leader next § 2 | Hot hand / cold hand, week batting, entry-type momentum, pressing better trades | No stable direction; pressing RS / LH / #1 fails in a capacity-bound book | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Lab only (tested, nothing to act on) |
| Reclaim (`reclaim-study-2026-12.md`) | Off-list reclaims after 1–10 closes under | +0.20R vs +0.04R same day (10,279) | yes | Today reclaim card (built) |
| Reclaim | Buy the 21EMA cross vs the close | −0.02R vs +0.36R at the close | yes | Lab; the app's rule buys the close |
| Entries / exits (`entries-exits-study-2026-12.md`) | 21EMA U&R after a close under the 9EMA | +0.71R vs −0.21R; failed noise | yes | Today map names `stackDipText` (built, PR #719, in a #1 of its industry +1.35R) |
| Entries / exits | Prior-low U&R while the 9EMA is falling | −0.12R vs +0.31R | yes | Picks "9EMA ↓" chip as a fact (built) |
| Entries / exits | Drop the two-close exit | +0.23R vs +0.11R | yes | Done: owner dropped it (TWO-CLOSE-RULE) |
| Noise-line recheck (`noise-line-recheck-2026-12.md`) | 50-day U&R beats the same days' trades | +0.08R vs −0.02R, luck < 1% | yes | App setup (built) |
| Bars entry (`bars-entry-study-2026-12.md`) | U&R at the prior-day low on 30-minute bars | Race 60% vs 55% | yes (`bars` branch) | Briefs' U&R rule (owner's) |
| R expectancy (`r-expectancy-2026-12.md`) | On the picks list no entry pays with fixed MA exits; RSI(3) ≥ 70 PDH −0.37R | 38–89 dates | yes (app data) | Superseded by the 10-year ledger; RSI(3) not rechecked there (sprint RSI3-RECHECK) |
| RS entry conditions (`rs-entry-conditions-2026-12.md`) | Engine exit over 10 years; owner's uptrend + FTD | Ledger rows 1–9 | partly (sprint RERUN-RS-LAB) | Positions engine and market state (built) |
| RS-lab rounds 4–5 (`rs-lab-round4-2026-12.md`, `rs-lab-round5-3r-2026-12.md`) | 6/6 checklist double count fixed; 3R+ hill climbs overfit | 6/6 +2.64R one position per stock | partly (sprint RERUN-RS-LAB) | Checklist chip (built) |
| RMVP (`rmvp-study-2026-12.md`, `rmvp-tune-study-2026-12.md`) | RMVP pivot breaks | No better than a random prior-high break | yes | Chart lines as facts (owner's spec) |
| Gap zones (`gap-zones-study-2026-12.md`) | Gap zones as entries | Facts; no entry edge | yes | Chart boxes (built) |
| ATRP (`atrp-regime-study-2026-12.md`, `atrp-sensitivity-2026-12.md`, `atrp-run20-2026-12.md`) | ATRP above its 50-day for 21+ sessions; top-20% 20-day runners | −1.2pp per date, about zero since September; runners −1.55pp | partly (`knowledge/investigations/atrp-sensitivity/README.md`) | Raw ATRP facts only (owner: facts) |
| Lab trades (PR #685, not merged) | Second entry and other exits for every Lab finding | — | yes, on its branch | Waits on PR #685 merge |
| Leader follow-ups (`leader-followups-2026-12.md`) | Higher low then prior-day-high break, days 21-120 after a leader break (first pass, superseded) | +0.58R vs +0.49R days 1-20; halves positive | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | Half the drawdown won back, days 21-120 (first pass, superseded) | +0.32R vs +0.03R; halves +0.30 / +0.33 | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | Above vs under the 50-day after a break (first pass, superseded) | U&R +0.26 vs −0.05R | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | 60-session hold vs 50-day exit after a break (first pass, superseded) | +0.83R vs +0.58R | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | U&R open 0-0.25 ATR above the prior low (first pass, superseded) | +1.26R vs +0.79 to +0.82R | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | Group base length at a base high (first pass, superseded) | 3-5 months 81% vs 16+ months 10% | no (run inline) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | Early-leaders basket and 1 ATR stop (first pass) | 21.5% a year vs QQQ 18.5%; +0.61R vs −0.02R: **mostly today's-names hindsight**, see the next rows | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Not shown; replaced by `early-leaders-hold-2026-12.md` |
| Entry proofs (`entry-proofs-2026-12.md`) | Half or more of a broken leader's drop won back, RS 70+: next break of the prior high, 1 ATR stop | +0.35R (6,346) vs +0.21R for RS 70+ alone, +0.15R half back alone, Top 30 +0.16R; like-for-like gap 0.14R (90% range 0.00 to 0.26); account 7.5% a year vs QQQ 17.6% | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Leader-health card, Today, Picks chip (built) |
| Entry proofs (`entry-proofs-2026-12.md`) | Higher low; above the 50-day; 60-session hold after a break | 0.20 vs 0.22R (parked); covered by share won back (narrowed); +0.39 vs +0.35R (parked) | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Doc only |
| Entry proofs (`entry-proofs-2026-12.md`) | Ex-leader 200-day reclaim, RS line won back 40%+ | +1.27R (335) vs −0.21R (736); without Apr–Jun 2025 +0.46 vs −0.21R | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Ex-leader card and Today sort (built) |
| Entry proofs (`entry-proofs-2026-12.md`) | Top 30 U&R sized by the 6 checks (0.5 / 0.1%) | 20.8% a year vs 16.9% flat, QQQ 17.6% with a smaller drop; ahead on 81% of 150 random versions | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Checklist tested line (built) |
| Entry proofs (`entry-proofs-2026-12.md`) | Same list sized by leader breadth 65% | MAR 0.36 vs 0.31; random dates match it 46% of the time | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Parked |
| Entry proofs (`entry-proofs-2026-12.md`) | Same list sized by the last 5 sessions' batting average | MAR 0.41 vs 0.31; no gain on the comeback list | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Not shown: sprint BATTING-AVG-LIVE |
| Entry proofs (`entry-proofs-2026-12.md`) | U&R open within 0.25 ATR of the prior low | +1.08R vs +0.80R hourly; luck 11.5%; 0.00R gap with a 1 ATR stop | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Doc only |
| Entry proofs (`entry-proofs-2026-12.md`) | Hourly bars flatter U&R fills | −0.11R hourly vs −0.31R on 5-minute bars, same signals; stop ladder nearly flat on 5-minute bars | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Line on the health card (built); sprint UAR-5MIN-RECHECK |
| Entry proofs (`entry-proofs-2026-12.md`) | Group base length at a base high | No pattern on a fair outcome (up 10% before down 5%: 26 to 39%) | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Parked |
| How to hold early leaders (`early-leaders-hold-2026-12.md`) | Bought after a washout once QQQ is back over its 200-day, industry in the top 40%, held a year | +28.5% vs QQQ +15.6%, 11 of 11 washouts; account 18.3% a year inside his 0.5% rule (20 slots, no stop 21.4%) vs QQQ 15.6%; refit across eras +2.4 / +2.9 points | refetch (Hugging Face + Yahoo; built panel in the channel folder) | Not shown: sprint WASHOUT-SWITCH, EARLY-BASKET-VIEW |
| How to hold early leaders | The list in every market | 7.9% a year vs QQQ 15.6%; one-year hold +22.7% vs QQQ +21.8% (2020–25 flags); doubles 18.5% vs 2.4% | refetch | On the card without a market read: WASHOUT-SWITCH |
| How to hold early leaders | Published entry on names as they were | 2018–26 +0.80R vs +0.34R (radar names +0.99R vs +0.29R); 2003–26 +0.66R vs +0.41R | refetch | Sprint EARLY-CARD-FIX |
| How to hold early leaders | Top 20 / Top 30 RS entries on names as they were | Top 30 +0.28R → +0.16R (U&R), +0.23R → +0.10R (prior-day-high break) | refetch | Sprint DATED-UNIVERSE-RERUN |
| How to hold early leaders | Swing entries, weekly DCA, stops, trims, trailing exits, 1/volatility, 21-day spike, RS line at a high | None beats holding the basket a year | refetch | Lab with EARLY-BASKET-VIEW |
| Entries / exits | 21EMA U&R 2+ ATR below the 20-day high | +0.59R vs +0.23R | yes | Not shown: doc only; issue #716 |
| Entries / exits | Sell all at 7 ATR over the 50-day | +0.35R vs +0.25R | yes | Lab (entries-exits); exit rules are the owner's |
| Entries / exits | First close back over the 9EMA after 1–10 closes under | +0.13R vs −0.01R since 2022 | yes | Lab (entries-exits) |

## TimesFM 3.0 rounds 1–3 (`timesfm-2026-12.md`, 2026-12-27)

| Study (doc) | Finding | Result vs baseline | Reruns from the repo | In the app |
|---|---|---|---|---|
| TimesFM (`timesfm-2026-12.md`) | Scared-model q10 dose at leader-break U&R (7,224) | +0.71R most-pessimistic fifth → −0.03R most-loved; plain +0.28R | yes (raw frozen on `research-data` `timesfm/round3/` + rounds 1–2; scripts `scripts/timesfm/`) | Not shown: sprint TIMESFM-CARD |
| TimesFM | Fan width dose at leader entries | 0.08 → 0.64R, monotonic; width/ATR flat, corr 0.744 with ATR% | yes (as above) | Not shown: TIMESFM-CARD |
| TimesFM | ATR%-series expansion forecast | top fifth +0.69R vs plain +0.28R; monthly realised-ATR dose monotonic 7/7 years | yes (as above) | Not shown: TIMESFM-CARD |
| TimesFM | Greens × forecast two modes | 4 greens + agrees +1.22R (220); 3 greens + disagrees +0.83R (491; corrected 2026-12-27 audit, was +0.94R conflated with feature-stack slice) | yes (as above) | Not shown: TIMESFM-CARD |
| TimesFM | Sign flips by setup | washouts pay pessimism, shallow tags pay agreement — fc20 read; q10 lean-scared everywhere (corrected 2026-12-27 deep-dive audit) | yes (raw frozen on `research-data` `timesfm/round3/`; 3 setup definitions ours) | Not shown: TIMESFM-CARD |
| TimesFM | Day-3 re-forecast triage | dose 0.86 → 0.12R | yes (as above) | Not shown: sprint TIMESFM-DAY3 |
| TimesFM | Mid-trade width at +2R/+5R | remaining R −0.92 → +1.49R / −3.36 → +1.17R | yes (raw frozen `timesfm/round3/`; remaining-R approx, exact in round 4) | Not shown: sprint TIMESFM-MIDTRADE |
| TimesFM | 291-feature market bottom/top | bottom SPY60 dose 2.3 → 5.1%; top inverse 5.2 → 1.1% | yes (raw frozen on `research-data` `timesfm/round3/` + rounds 1–2; scripts `scripts/timesfm/`) | Not shown: sprint TIMESFM-MARKET-GATE |
| TimesFM | Counterfactual SPY elasticity | dose to +1.10R top fifth (1,500) | yes (as above) | Not shown: TIMESFM-CARD |
| TimesFM | Sizing tiers account sim | pessimism-tiered MAR 1.26–1.36 vs flat 0.25% 0.96 | yes (raw frozen on `research-data` `timesfm/round3/` + rounds 1–2; scripts `scripts/timesfm/`) | Not shown: sprint TIMESFM-SIZING |
| TimesFM | Monthly ranking, pulled-back leaders, group RS, breadth200 | IC +0.0256 (incr +0.0199); leader top fifth +0.74%/20d; group IC +0.039; breadth200 beats AR(1) | yes (as above) | Not shown: TIMESFM-MARKET-GATE |
| TimesFM | Tonight-card prototype 2026-12-18 | 275 candidates ranked (example only) | yes (raw frozen on `research-data` `timesfm/round3/` + rounds 1–2; scripts `scripts/timesfm/`) | Not shown: sprint TIMESFM-DAILY-RUN |

### Round 4 (`timesfm-round4-2026-12.md`, 2026-12-27)

| Study (doc) | Finding | Result vs baseline | Reruns from the repo | In the app |
|---|---|---|---|---|
| TimesFM round 4 | Mid-trade width at +5R/+2R, exact remaining R | +5R dose −3.76 → +0.22R monotonic (891, shuffle 0.0); +2R −1.01 → +0.69R (1,641) | yes (raw frozen on `research-data` `timesfm/round4/`; scripts `scripts/timesfm/round4/`) | Not shown: TIMESFM-MIDTRADE |
| TimesFM round 4 | Entry pessimism, greens sign flip | 3 greens fc 1.03 → 0.24R; 4 greens −0.29 → +0.60R; leader15 fc Q1 0.44R vs plain 0.13R | yes (as above) | Not shown: TIMESFM-CARD |
| TimesFM round 4 | Day-2/3 triage inside progress buckets | best day-3 bucket q10 5.17 → 1.63R, tail5 22% → 2.3% | yes (raw frozen `timesfm/round4/`) | Not shown: TIMESFM-DAY3 |
| TimesFM round 4 | Exits: 120d/chandelier vs 50SMA, 21EMA leak | 120d beats 50SMA 20/21 setups; 21EMA worst 19/21 | yes (raw frozen `timesfm/round4/`) | Not shown: doc only |
| TimesFM round 4 | 322-feature market gate + canary, through setups | bottom SPY60 2.4 → 4.9% monotonic; VIX sorts early3 PDH 0.50 → 1.53R monotonic; washout-on early +1.22R vs off +0.41R | yes (raw frozen `timesfm/round4/`) | Not shown: TIMESFM-MARKET-GATE |
| TimesFM round 4 | Chop-drift counterfactual | leader dose −0.16 → 0.65R monotonic (1,094); plain elasticity faded, reported | yes (raw frozen `timesfm/round4/`) | Not shown: TIMESFM-CARD |
| TimesFM round 4 | Width separation | early residualised +0.83/+0.73R; breakout residualised −0.32R (costume) | yes (raw frozen `timesfm/round4/`) | Not shown: TIMESFM-CARD |
| TimesFM round 4 | Channels: logRS alone vs stacks | logRS128 fc spread −0.90R beats stacks; stacks add width only | yes (raw frozen `timesfm/round4/`) | Not shown: doc only |
| TimesFM round 4 | Finding leaders early: width doublers, group width | early4 width double-rate 11.9% → 27.4% pre-RS90; group width beats slope-rank | yes (raw frozen `timesfm/round4/`) | Not shown: TIMESFM-CARD |
| TimesFM round 4 | Embeddings twins, sizing, tonight card, CPU | twins spread 0.65R (416); leader width-tier MAR 1.31 vs flat 1.05; 300-name card; CPU ~1–2 min/night extrapolated | yes (raw frozen `timesfm/round4/`) | Not shown: TIMESFM-DAILY-RUN |

### Round 1 deep dive (`timesfm-round1-2026-12.md`, 2026-12-27)

| Study | Finding | Headline | Rerunnable? | Shown / sprint |
|---|---|---|---|---|
| TimesFM round 1 | Monthly RS ranking: veto bucket + pulled-back leaders | IC +0.0256 (incr +0.0199); dose −1.373 → −0.440%; leader favourite fifth +0.737%/20d vs cohort −0.294% | yes (raw tables frozen on `research-data` `timesfm/round1/`, sha256 manifest; scripts `scripts/timesfm/round1/`) | Not shown: TIMESFM-CARD |
| TimesFM round 1 | Corr60 habitat + breadth200 + canary | corr60>=0.5 IC +0.0511 stable halves; breadth200 MAE 7.43 vs AR(1) 7.78; canary +0.0356/+0.0398 symmetric | yes (as above) | Not shown: TIMESFM-MARKET-GATE |

### Round 2 deep dive (`timesfm-round2-2026-12.md`, 2026-12-27)

| Study | Finding | Headline | Rerunnable? | Shown / sprint |
|---|---|---|---|---|
| TimesFM round 2 | Scared-model q10 + fan width + ATR ignition at leader entries | q10 0.71 → −0.03R; width 0.08 → 0.64R (width/ATR flat, partly vol costume); ATR-expansion top +0.69R, monthly 7/7 years | yes (raw tables frozen on `research-data` `timesfm/round2/`, sha256 manifest; scripts `scripts/timesfm/round2/`) | Not shown: TIMESFM-CARD |
| TimesFM round 2 | Greens × forecast modes + group rotation | 4g+loved +1.22R (220); 3g+hated +0.83R (491, corrected); group IC +0.039 vs trailing −0.059 | yes (as above) | Not shown: TIMESFM-CARD |

### Round 3 deep dive (`timesfm-round3-2026-12.md`, 2026-12-27) + round-4 raw freeze

| Study | Finding | Headline | Rerunnable? | Shown / sprint |
|---|---|---|---|---|
| TimesFM round 3 | Decision alpha: sign flips (fc), day-3 triage, mid-trade width, elasticity, gate, sizing | leader q10 0.71 → −0.03R; day-3 0.86R; +2R width remaining −0.92 → +1.49R; elasticity top +1.10R; bottom SPY60 2.3 → 5.1%; tiered MAR 1.26–1.36 (full-sample ranks, corrected disclosure) | yes (raw tables frozen on `research-data` `timesfm/round3/`, 26 files 56,527,859 bytes, sha256 manifest; scripts `scripts/timesfm/round3/`) | Not shown: TIMESFM-CARD/DAY3/MIDTRADE/MARKET-GATE/SIZING |
| TimesFM round 4 | Raw-results persistence freeze (audit completion, no new deep dive) | 47 files, 116,034,381 bytes frozen byte-exact incl. `ROUND4_DEEP_DIVE.md` | yes (`research-data` `timesfm/round4/`, sha256 manifest) | Not shown: as round-4 rows above |

## Studies outside `knowledge/` before this audit

| Study | Was | Now |
|---|---|---|
| Leader tops (quant-2, 2026-12-23/24) | chat folder + claude.ai page only | `scripts/leader_tops/`, `knowledge/leader-tops-2026-12.md`, rerun verified |
| Bottom timer (main chat, 2026-12-19) | chat folder + zip + two claude.ai pages | `scripts/bottom_timer/`, `knowledge/bottom_timer/`, `knowledge/bottom-timer-2026-12.md`, round 1 tables rerun |
| Setup Factory breadth replication (main chat, 2026-12-10, `breadth/breadth.py`) | chat folder | Same question as `theme-breadth-overheat-2026-12.md` (in the repo, same result); the main-chat script stays there |
| Focus-list check of a trader's names (main chat, 2026-12-16) | chat folder | A one-day read of one trader's list, no finding to keep |

## Who ran this audit

FINDINGS-AUDIT, 2026-12-24, one thread session (Claude, default effort), no subagents. It read every study doc's
headline and findings table, the sprint board and the open PRs; it did not reread every number in every doc, so a row's
numbers are as the doc states them. Grandfathered docs (no `## Where each finding goes` table) got their rows here instead
of a new table in each doc.
