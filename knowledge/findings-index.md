# Findings index: every study, every finding, where it lives and whether it reaches the app (FINDINGS-AUDIT, 2026-12-24)

Owner, 2026-12-24 (working agreement rules 17 and 18, his words): *"We must ensure that any and all alpha is never lost and that
our good work is well documented end to end"* and *"hidden alpha (that doesn’t prompt me to act or help me make better or
earlier decisions) is no alpha"*. This file is how we keep the first half (the method is ours, rule 18 § How we carry it out): every finding of every study, flat ones too, where its evidence lives and whether it reruns from the repo alone. **Where a finding is in the app, the authority is `alpha-register.md`** (rule 17, guarded by `tests/test_alpha_register.py`); the "In the app" column below was checked 2026-12-24 and updated for PR #719.

**Keep it current.** A study adds its rows here in the same PR as its doc (one row per finding in the doc's `## Where
each finding goes` table, at least the ones with an edge). `tests/test_repo_guards.py` fails if a study doc in
`knowledge/` isn't named here, and `tests/test_findings_tracked.py` fails when a row's last cell doesn't say where the finding is: app code that exists, a sprint task that is still
open, or a plain verdict (parked, superseded, nowhere, Lab, facts). "Not shown", "doc only" and "in progress" need an open task. Columns:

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

## TimesFM

| Study (doc) | Finding | Result vs baseline | Reruns from the repo | In the app |
|---|---|---|---|---|
| TimesFM rounds 1–4 (PR 738, `timesfm-2026-12.md`) | Scared model at leader breaks, width at +5R | Survivor names 2016–26; both partly a day-1 50SMA exit (see TFM-DATED) | VM scripts, frozen raw tables | Retested in TFM-DATED; sprint TFM-SKEW-LAB |
| TimesFM dated retest (`timesfm-dated-2026-12.md`) | Fan skew at entry; day-3 read in working trades; +5R fast-bounce check; plain pick score (live cut); leader breaks above the 50SMA; avoid what the model loves | +0.84R vs +0.16R (PDH 15%); +6.64R vs +5.07R; −0.5R vs +1.7R; +1.94R vs +0.59R; +1.03R vs +0.27R; +0.51R vs +0.21R after plain columns (all plain means) | `scripts/timesfm_dated/` + Colab T4 | Not yet: sprint TFM-DATED-POS5R, TFM-DATED-PICKSCORE and TFM-SKEW-LAB |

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
| Winners vs losers | QQQ stretched above its 21EMA | Top 30 −0.35R vs +0.82R | yes | Not shown: sprint QQQ-STRETCH-21 |

## Which stocks (lists and stock-level facts)

| Study (doc) | Finding | Result vs baseline | Reruns from the repo | In the app |
|---|---|---|---|---|
| Picks sources (`picks-sources-study-2026-12.md`) | Top 20 by RS beats the picks list | +0.19R vs −0.04R universe, 8/9 years | partly (old scratch path; sprint RERUN-RS-LAB) | Top RS list (built, selector v7) |
| Stockbee momentum rank (`stockbee-momentum-rank-2026-12.md`) | Momentum rank ≈ RS; rested-leg triage | Top 20 RS label +3.27R (522) | yes | Rested legs card (built) |
| Rested leg features / robustness (`rested-leg-features-2026-12.md`, `rested-leg-robustness-2026-12.md`; other entries: `rested-leg-alt-entries-replication.md`) | Volume dry-up during the rest | +5.93R vs +3.27R (252), blind threshold | yes | Rested card's "quiet rest" state (built) |
| Rested leg features / robustness | Hill climbs over 76–105 features | Walk-forward −0.43R / −0.23R vs +1.69R plain label | yes | Nowhere (overfit) |
| Stockbee v2 harness (`stockbee-v2-harness-2026-12.md`) | Next session above the trigger day's high | +11.0R vs +0.57R (rested leg, quiet, QQQ above 200-day) | yes | Rested card fact (built); buy-stop over the high tested worse, also on the card |
| Stockbee v2 harness | Stockbee ranking alone, v2's 16 features, "don't chase" | About zero; no feature reaches t 2 | yes | Nowhere (failed) |
| Rested leg entries (`rested-leg-entries-2026-12.md`) | Breakout line for top 10 by RS | +2.0R (436); ranks 11–20 +0.3R | yes | Top 10 built; top 20 waits on PR #642 (owner merge): sprint RESTED-LEG-TOP20 |
| Rested leg price vs R (`rested-leg-price-vs-r-2026-12.md`) | Stop is hit before the move most of the time | 65% of rising trades stopped first | yes | Lab |
| RS winners vs losers (`rs-winners-losers-features-2026-12.md`) | RS 98–99; $125M+/day; not crowded / not stale; rising breadth | +1.00R vs −0.19R; +1.55R vs −0.02R; +0.99R; +1.09R | partly (sprint RERUN-RS-LAB) | Parts of the 6-point checklist chip (built, no result shown) |
| Buried findings | 5 or 6 of the 6 Top RS checks | +1.44R vs −0.06R (3,108), 7/9 years | yes | Checklist's tested line (`topRsChecksTestedText`), on today's names: sprint CHECKS-DATED |
| Buried findings | Low near a gap zone without testing it | −0.01R vs +0.54R (1,413), 0/9 years better | yes | The ▭ chip without the result: sprint GAP-NEAR-CARD (PR #684) |
| Buried findings | Also top 20 by close ÷ 40-day average | +1.18R vs +0.27R | yes | Lab; the rested card carries the stronger form |
| Winners vs losers (`winners-losers-2026-12.md`) | #1 RS stock of its industry | +0.91R vs −0.17R (Top 30 21EMA U&R) | yes | Picks "#1 in industry" chip (built) |
| Rank-volume (`rank-volume-study-2026-12.md`) | #1 in industry and top 10 by RS | +1.27R vs +0.15R | yes | Picks mark "RS top 10" (built) |
| SPY-linked (`spy-linked-study-2026-12.md`) | Moves on its own (correlation under 0.2) | Breaks −0.29R vs +0.08R, undercuts −0.19R vs +0.26R | yes | Picks "Moves on its own" chip (built) |
| Big-volume breakout (`big-volume-breakout-2026-12.md`) | $1B+ a day on breakouts | Top 30 +0.69R vs +0.05R; fails on fresh stock-days | yes | Lab (corrected) |
| Big-volume breakout | Breakout closes back under the entry: hold | −0.14R held vs −0.34R sold | yes | Lab (the app has no rule that sells there) |
| Leader greens (`leader-greens-2026-12.md`) | Four green flags at a leader's 15% break | New high in 120: 72% vs 37%; first U&R +0.96R vs +0.27R; rule 15 floors (drop top 1 / top 3, noise) not run: sprint LEADER-GREENS-FLOORS | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Leader-health card (`leaderHealthHistoryHtml`) |
| Leader greens | Early-emergence flag | Flags future 2x leaders a median 64 sessions early; entries +0.51R vs +0.29R | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Today, Picks chip, Lookup (`emergenceCardHtml`) as the six-point list: `leader-edges-2026-12.md` |
| Leader greens | Second-wave ex-leaders | 47.6% vs 36.1% lead again; 200SMA reclaim +0.45R | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Today, Picks chip, Lookup (`fallenCardHtml`), failed noise stated: `leader-edges-2026-12.md` |
| Leader edges (`leader-edges-2026-12.md`) | Early-emergence list, 5–6 of six points | 12.2% became 2× leaders vs 1.71%; next prior-day-high break +0.99R vs +0.29R (7,352); noise p 0.003; 4 of 7 years | yes (`scripts/leader_greens/edges/`, `LG_ROOT`; tables in `knowledge/leader_greens/edges/`) | Today, Picks chip, Lookup card (`emergenceCardHtml`) |
| Leader edges | Ex-leader comeback (first close over the 200-day after a 35%+ fall; RS 80 cross) | +0.32R vs +0.04R (1,071), 7 of 9 years, noise failed (p 0.11); RS 80 +1.24R vs +0.14R, 2025 carries it (without 2025 −0.16R) | yes (same) | Today, Picks chip, Lookup card (`fallenCardHtml`), failed noise stated; RS 80 named only inside the card |
| Leader edges | Group 200-day trend rank; take-off top 3 | industries IC +0.053, themes +0.215 (upper bound); RS 90+ members' breaks decile 9 +1.03R vs decile 10 +0.34R (noise p 0.08); take-off top 3 first-20-session entries −0.12R vs +0.29R (229 take-offs, rule fixed 2026-12-25) | yes (same) | Themes → Ranks (`groupSlopePopHtml`, `groupTakeoffHtml`) |
| Edge board (`edge-board-2026-12.md`) | Every edge replayed with the live rules, one trade per stock at a time | early leaders +0.74R, health +3 +0.99R, 3+ flags +0.81R, Top 30 boxes +0.82R undercut / +0.52R break, rested +1.90R, ex-leaders +0.32R, off-list +0.20R, take-offs −0.12R; every-signal numbers equal each study's | yes (`scripts/edge_board_replay.py`, `LG_ROOT`; `knowledge/edge_board/backtest.json`) | Today → Live edges (`edgeBoardHtml`) and its live record (`edgeScoreHtml`) |
| Edge board | Stocks on two edge lists the same evening (first pass) | better on leader pullbacks (health +3 +1.86R vs +1.05R, +1.34R without its best stock); early leaders lean on one stock (+1.08R without WDC vs +1.00R); nothing on breaks | yes (`scripts/edge_board_overlap.py`) | Names only; sprint EDGE-OVERLAP |
| Edge board | Industry take-off names on four entries | −0.12R next break, −0.11R 1 ATR stop, −0.04R next open; +0.81R at the close is one trade | yes (`scripts/edge_board_replay.py`, `scripts/edge_board_takeoffs.py`) | Record line on Today's Live edges (`edgeScoreHtml`); kept off the entry list |
| Position health (`position-health-2026-12.md`) | The leader-health level on a held leader in a 15% pullback; its one-day change; the score in an ordinary open trade | new high within 120 sessions at the same distance from the peak: 75% at +3 vs 43% at −2 (10–15% under); returns vs SPY mostly 2020 and 2025; change means nothing; ordinary trades little to sort | yes (`scripts/leader_greens/position_health.py`, `LG_ROOT`) | Positions card (`posHealthHtml`); the one-day change and ordinary trades parked, little to sort |
| Leader next (`leader-next-2026-12.md`) | Earnings-day volume in the top fifth (honest-price entry) | +0.10R emergence, +0.12R RS 90+ (2022–26 only) within strata, after the after-hours report-date fix (review 2026-12-24; was +0.14); study's hindsight-fill +0.30R | refetch (Yahoo earnings calendar; per-file sha256 kept; code in `scripts/leader_greens/next/fund/`) | Not shown: sprint EARNINGS-REACTION-LINE |
| Leader next | EPS 25%+ and accelerating; and a beat at a 15% break | +0.06R emergence (honest); +0.69R vs +0.50R at the break; −0.17R for accelerating at the break | refetch (as above) | Not shown: sprint EARNINGS-REACTION-LINE |
| Leader next | EPS features in a ranking model; losing-money companies and 2x runs | AUC 0.811 vs 0.819 price-only (no lift); 2x 6.8% vs 1.2%, era-bound | refetch (as above) | Lab only (sprint LEADER-NEXT-LAB) |
| Leader next | Chart-picture and sequence CNNs vs hand features | AUC 0.558 / 0.726 vs 0.755 (new high); residual flat | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Lab only (sprint LEADER-NEXT-LAB) |
| Leader next | tsfresh's 1,500 generic features vs hand features; blends vs a seed control | 0.743 vs 0.761; RS 90 blend 0.767 vs seed control 0.772 and hand alone as a per-date rank 0.768 (`seed_control3.py`, review); echo residual +0.31R vs +0.04R, 2025-heavy, not live-computable | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Lab only (sprint LEADER-NEXT-LAB) |
| Leader next | Green-flag count vs every model on 15% breaks | new high in 120 AUC 0.61 vs 0.54–0.55; E5 top fifth +1.20R vs +0.24R | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Leader-health card (`leaderHealthHistoryHtml`) carries the count |
| Leader fundamentals (`leader-fundamentals-2026-12.md`) | Clean growth: sales up 25%+ on the year two quarters running, share count up under 10% | Quiet names (RS 40–89, no RS 90 in 63 sessions, 0–3 early points) doubled within a year 4.6% vs 1.8%, $1B+ on the date, 2011–26, 3 of 3 eras, 13 of 15 years (3.1 vs 1.7 without the ten most frequent doublers); any RS, same date, volatility and RS +2.0 points (noise 3%); 36% of big leaders had sales +25% a year before their breakout vs 16% of the market. Basket 15.8% vs 8.1% a year 2018–26, 7.8% vs 12.6% 2011–17 | refetch (SEC; `scripts/leader_greens/fundamentals/run_all.sh`, own contact email; dated panel from PR 727) | Today → Sales growers, Lookup, open Picks row, Lab `leader-fundamentals`; live log |
| Leader fundamentals | Clean growth in an industry ranked 0.7–0.9 by 200-day trend, next prior-day-high break | +0.71R / +0.32R (owner / prior-low stop, 8,897) vs +0.35R / +0.04R; 2022–26 +1.09R, 2011–17 +0.20R; 7 of 16 years; without 3 tickers +0.39R vs +0.31R | refetch (same) | Not a card of its own: any RS, and quiet names carry none of it; the app shows the RS 90+ cell below on Today → Sales growers (`growthLeadTestedHtml`) |
| Leader fundamentals | Growers at RS 90+ in an industry ranked 0.7–0.9, next prior-day-high break, read on the filing day (`filed.py`) | +1.45R / +0.98R (owner / prior-low stop, 2,450) vs +0.57R / +0.22R; same evening +0.64R (−0.10 to +1.52); without 3 stocks +0.62R vs +0.35R; 10 of 16 years. RS 90+ in other industries: +0.41R vs +0.48R under rank 0.7, +0.07R vs +0.35R over 0.9. While quiet +0.35R vs +0.33R | refetch (same) | Today → Sales growers, Lookup, open Picks row, Lab `leader-fundamentals`; live log |
| Leader fundamentals | Sales growth paid for with new shares (count up 10%+) | 40%+ falls a year later +6.5 points vs same date, volatility and RS, 13 of 15 years; read on the filing day with basic shares: 27.5% vs 12.4% at some close within a year, +5.2 points (+3.0 to +7.3), 14 of 15 years. RS 90+ break +0.17R (2,844) vs +0.50R, same evening −0.29R (−0.57 to 0.00) | refetch (same) | Lookup, Picks chip and card, Today → Sales growers, Lab |
| Leader fundamentals | Early-leaders list by industry 200-day trend rank | rank 0.7–0.9 +1.36R / +1.33R vs +0.88R / +0.47R (1,604 of 7,437 list rows; today's names) | refetch (same) | Not shown: sprint EARLY-GROUP-SORT |
| Leader fundamentals | Backlog growing faster than sales | +2.2 points at 126 sessions; basket 14.6% vs 9.4%, no lift in doubling; 9–21% coverage, today's names | refetch (same) | Not shown: sprint BACKLOG-LEAD |
| Leader fundamentals | Funds with a record of finding leaders early (13F) | Best fifth's new buys doubled 11.1% vs 5.5%, 38 of 38 quarters; no gain in R | refetch (same) | Not shown: sprint LEADER-FINDER |
| VARS (`vars-rs-2026-12.md`) | VARS days inside RS 90+ (his RS-day example, counted over 126 sessions) | Top fifth +1.7% vs bottom −3.9% over the next 126 sessions vs QQQ; 30% falls 21% vs 30%; high third ahead in 4 of 4 eras, 18 of 24 years, walk-forward 14 of 16; use the nightly rank, not a high fixed level; in R +0.10 / +0.14, 10–11 of 24 years (not proven) | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/`, order in the doc) | Built 2026-12-28: Lookup card, Leaders sort and mark |
| VARS | Wild leaders (top third by ATR%) with many VARS days | Doubled within a year 21.8% vs 16.9%, 19 of 23 years; next 126 sessions +6.5 points | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/`, order in the doc) | Built 2026-12-28: Lab section `vars-days` |
| VARS | RS built on a few big days (47% or fewer VARS days); RS Top 30 with VARS 126 under 0 | Fell 30%+ 34% vs 23%; 42% vs 30% | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/`, order in the doc) | Built 2026-12-28: Lookup note and Leaders mark |
| Price file check (`investigations/delisted-coverage-2026-12-28.md`) | Companies missing from the price file, by size | June 2018 list: 21% have no bars at $1B+, 12% at $5B+, 11% at $10B+; about 98% of the ones that left were bought | yes (`scripts/delisted/`; SEC filings refetched) | Facts: a check on our data, nothing to trade (next step: sprint, DELISTED-PRICES) |
| VARS | Ex-leader 200-day reclaims by VARS % rank | Highest third +0.63R vs lowest −0.20R; RS-line share +0.39R vs 0.00R; since 2018, reversed in 2003–12 | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/`, order in the doc) | Not shown: sprint VARS-COMEBACK-SORT |
| VARS | Industries by median member VARS % | Rank correlation 0.054 vs 0.029 for the 200-day slope (126 sessions; at 63 the slope led in 3 of 4 eras); worse as the washout basket's filter (16.6% vs 21.4% a year) | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/`, order in the doc) | Not shown: sprint VARS-GROUP-RANK |
| VARS | VARS as the Top 30 list, Jeff Sun's 50 / 20 / 14 included | Undercut R: VARS % 126 +0.21, RS +0.13, VARS 50 +0.05; walk-forward 5 of 16 years; the lookback, not the adjusting, is what hurts at 50 | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/`, order in the doc) | Parked: the list stays on RS |
| VARS | The four VARS states on the RS Top 30 | Above 0 and under its average +0.21R vs +0.06R above it (undercut); small | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/`, order in the doc) | Not shown: sprint VARS-CHART |
| VARS | VARS for early detection, new highs after a 15% drop, washout basket order | AUC 0.837 vs 0.836; 0.51–0.57 vs the flags' 0.60; 20.6% vs 21.4% a year | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/`, order in the doc) | Parked: flat |
| VARS | VARS days thirds below RS 90 (2026-12-28) | High minus low third over 126 sessions vs QQQ +0.8 to +1.6 points; 30%+ falls 3–8 points fewer in every band (RS 80–89 11% vs 18%); doubles fewer | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/followups.py`) | Not shown: sprint VARS-DAYS-BANDS |
| VARS | VARS days inside RS 90+ at $5B / $10B floors (2026-12-28) | High minus low third +4.1 / +5.1 / +5.9 points at $1B / $5B / $10B; 2003–17 at $5B +2.1 | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/followups.py`) | Facts (robustness of the built VARS days read) |
| VARS | Plain VARS-day counts inside RS 90+ (2026-12-28) | 50 or fewer of 126: −11.9% vs QQQ, 51% fell 30%+; 68–71: +0.1%, 20%; 72+: −1.1%, doubles 8% | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/followups.py`) | Facts (why the app ranks and marks 59 or fewer) |
| VARS | VARS days for a steady-leader target, RS 40–89 (2026-12-28) | AUC 0.50 (ATR% 0.64, RS 0.54) | refetch (dated panel of `early-leaders-hold`; `scripts/vars_rs/followups.py`) | Parked: flat |
| VARS | Three green flags plus both VARS reads at a 15% drop | +2.2% vs −6.0% over 126 sessions; 35% vs 41% fell 30%+; no gain at four flags | refetch (`scripts/vars_rs/health.py`) | Not shown: sprint VARS-HEALTH-LINE |
| Leader fundamentals | Sales acceleration, net new 13F holders, insider clusters, 79 fundamentals added to the 347-input price model | No lead time; trades 0; −1.6 points; AUC 0.816 → 0.818 | refetch (same) | Nowhere (tested, nothing to act on) |
| Leader fundamentals | Clean growth on quiet names, true and false positives (2026-12-28) | Precision 4.6%, recall 11.7%, false alarms 4.8%, lift 2.4 (name-weeks); company-years 11.0% / 18.1%; 40% down at the year's end 7.4% vs 5.4% matched | refetch (`scripts/leader_greens/fundamentals/followups_dec28.py`) | Facts |
| Leader fundamentals | Clean growth in the calmest two volatility fifths (2026-12-28) | Doubled 1.4% vs 0.2% and 2.3% vs 1.1%, 40% falls 1.3% vs 1.3% and 3.4% vs 2.6% | refetch (`scripts/leader_greens/fundamentals/followups_dec28.py`) | Not shown: sprint FUND-CALM-GROWERS |
| Leader fundamentals | Big leaders the flag missed, size at the breakout (2026-12-28) | Median $3.8B and $49M a day vs $3.3B and $51M for the caught ones; top misses loss-making story stocks | refetch (`scripts/leader_greens/fundamentals/followups_dec28.py`) | Facts (research: sprint STORY-LEADERS) |
| Leader greens | Group breadth thrust | Entry lift gone on honest fills (+0.06R) | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Group fact only |
| Leader greens | Model-book list (3,176 runs, 797 core) | — | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Model-book Lab tab (built, PR #720) |
| Leader tops (`leader-tops-2026-12.md`) | Heavy-volume 15% break | Final 41% vs 31% (2022–25), 42% vs 24% (2017–20) | yes (rerun 2026-12-24, all check figures match) | Red flag on the leader-health card (`leaderHealthAfterHtml`) |
| Leader tops | Failed 50-day retest after the peak | +14 points above plain drawdown, both periods | yes, except the halves table's script (sprint LEADER-TOPS-HALVES) | Since-the-break line on the leader-health card (`leaderHealthAfterHtml`) |
| Leader tops | Classic topping candles and divergences | Lift 0.87x to 1.09x | yes | Nowhere (failed) |
| Leader tops | Sell only heavy-volume breaks (holder) | −5 / −9 points of mean return, median drop halved | yes | Heavy volume shows as a red flag on the leader-health card (`leaderHealthAfterHtml`); as an exit rule parked, exits are the owner's |
| Leaders bottom-up (`leaders-bottom-up-2026-12.md`) | Leading / mediocre / lagging maps | Facts; outcome study `analyze_leaders.py` | yes | Radar view (built) |
| Theme radar (`theme-radar-study-2026-12.md`) | Top 10 groups by g_ext21, up tape, U&R | +0.17R vs +0.03R (55,913); noise not run | yes | Lab; sprint GROUP-EV-FLOORS |
| Theme radar | Group new burst wave | +2.06pp over 10 sessions but +0.02 to −0.21R as trades | yes | ⚡ chip on FACT-AUDIT |
| Theme ranks (`theme-ranks-2026-12.md`) | Theme ranking from the radar basket | Facts (and a bad-bar fix) | yes (app data) | Themes table (built) |
| Divergence (`divergence-study-2026-12.md`) | RSI / MACD-histogram divergence at a 60-day high with the RS line down | −0.54R vs +0.53R (302); dose curve not run | yes | Sprint DIVERGENCE-RS-CARD |
| Divergence | MACD-line divergence before a Top 20 RS pullback buy | −0.07R vs +0.66R; fails on breakouts | yes | Lab |
| Divergence | Any divergence alone | Same as other new highs | yes | Nowhere |
| SPY lower low, stock higher low (PR #714, not merged) | The chart's "Tall RS" mark as trades | +0.13R vs +0.21R; no version beats luck | yes, on its branch | Nowhere (no version beat luck); PR #714 open |
| Enhanced volume (PR #666, not merged) | Heavy volume with a weak close the day before | Cuts breakouts and U&R (numbers in the PR) | yes, on its branch | Waits on PR #666 merge, then sprint ENHANCED-VOL |
| Divergence pivots (PR #582, not merged) | PeopleWish's divergence pivot | Break-even alone; works when many converge after a market low | yes, on its branch | Parked: break-even alone; PR #582 open |
| SPY-linked | Moves with SPY and #1 in its industry | Top 30 undercuts +1.50R vs neither −0.17R | yes | Today map `stackTodayHtml` (built, PR #719: with RS top 10, +3.10R) |
| SPY-linked | Moves with SPY (linked) on Top 30 undercuts | +0.80R vs +0.14 to +0.20R | yes | Map columns `STACK_LSUB` (built, PR #719) |
| Winners vs losers | Top 30 stocks that move with SPY, 21EMA undercuts | +1.40R closest fifth vs −0.38R least linked | yes | Map columns `STACK_LSUB` (built, PR #719) |
| Big-volume breakout | Calm $1B+ stocks on breakouts | +1.94R vs +0.25R | yes | Parked: failed on fresh stock-days |
| Big-volume breakout | Moves with SPY, on breakouts | +0.61R vs −0.02R | yes | Map columns `STACK_LSUB` (built, PR #719) |
| Rank-volume | $1B+ a day on 21EMA undercuts | +1.06R vs +0.25R; "not settled" in the doc | yes | Lab (rank-volume) |
| Buried findings | RS 98+ on Top 30 U&R | +0.89R vs +0.13R | yes | One of the six checks (`topRsChecks`) |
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
| Leader greens option 5 | Stop ≤ 0.5 ATR at the first U&R after a leader's 15% break, with 3+ green flags (width known at the fill) | +1.36R hourly (462); daily +1.63R (1,346), 9/9 years. Tested only on leaders after a 15% break; any flag count there: stop ≤ 0.5 ATR +1.26R vs −0.23R | partly (scripts read `/mnt/project-files/leader-greens/` paths; sprint LEADER-GREENS-RERUN) | Leader-health card, under the tested entry (`leaderHealthStopWidthHtml`): this fill's width, every width's R, the hourly read and the fill-order / Lab Top 30 caveats; stated as a tested fact, not past rule 15 |
| Leader next (`leader-next-2026-12.md`) § 1 | 3+ green flags as an account's list at 0.5% risk (owner cap) | 38.8% CAGR, −39% DD, Sharpe 1.05 vs all breaks 27.4% / −34% / 0.86, QQQ 17.6%; rerun from the repo copy matched; shares sized on the full-day stop: 10.7–14.1% (all breaks 1.0–8.0%) on a width known at the fill (`sizing/review_checks.py`, review) | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Not shown: sprint LEADER-NEXT-LAB |
| Leader next § 2 | Size the leader-break U&R by stop width (≤ 0.7 ATR 0.5%, wider 0.1%) | 51.1% CAGR, MAR 1.53 vs flat 0.5% 27.4% / 0.81 on the full-day width (known only at the close); width known at the fill 28.3% / 0.83, matched +0.00; Lab list (stop known at entry) +0.33R vs +0.62R (review) | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Parked: no gain once the width is known at the fill (entry-proofs § 3) |
| Leader next § 2 | Lab Top 30 sized by leader breadth (65%+ above the 50-day) / by the 6-point checklist | MAR 0.64 / 0.54 vs flat 0.36; 2022–26 1.05 / 0.90 vs 0.53; without each account's own 3 best trades 0.54 / 0.44 vs 0.27 (review fix of drop-top-3) | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) (reads `data/research/lab_trades.json`) | Breadth parked (mostly one lucky path); the checks are on the checklist line (`TOP_RS_CHECKS_ACCOUNT`); both read too high on today's names: sprint CHECKS-DATED |
| Leader next § 2 | Hot hand / cold hand, week batting, entry-type momentum, pressing better trades | No stable direction; pressing RS / LH / #1 fails in a capacity-bound book | partly (code in `scripts/leader_greens/next/`, data location `LG_ROOT`; inputs from the option 1 / 2 builds and the score build in PR #720) | Lab only (tested, nothing to act on) |
| Reclaim (`reclaim-study-2026-12.md`) | Off-list reclaims after 1–10 closes under | +0.20R vs +0.04R same day (10,279) | yes | Today reclaim card (built) |
| Reclaim | Buy the 21EMA cross vs the close | −0.02R vs +0.36R at the close | yes | Lab; the app's rule buys the close |
| Entries / exits (`entries-exits-study-2026-12.md`) | 21EMA U&R after a close under the 9EMA | +0.71R vs −0.21R; failed noise | yes | Today map names `stackDipText` (built, PR #719, in a #1 of its industry +1.35R) |
| Entries / exits | Prior-low U&R while the 9EMA is falling | −0.12R vs +0.31R | yes | Picks "9EMA ↓" chip as a fact (built) |
| Entries / exits | Drop the two-close exit | +0.23R vs +0.11R | yes | Done: owner dropped it (TWO-CLOSE-RULE) |
| Noise-line recheck (`noise-line-recheck-2026-12.md`) | 50-day U&R beats the same days' trades | +0.08R vs −0.02R, luck < 1% | yes | App setup (built) |
| Bars entry (`bars-entry-study-2026-12.md`) | U&R at the prior-day low on 30-minute bars | Race 60% vs 55% | yes (`bars` branch) | Briefs' U&R rule (built, owner's) |
| R expectancy (`r-expectancy-2026-12.md`) | On the picks list no entry pays with fixed MA exits; RSI(3) ≥ 70 PDH −0.37R | 38–89 dates | yes (app data) | Superseded by the 10-year ledger; RSI(3) not rechecked there (sprint RSI3-RECHECK) |
| RS entry conditions (`rs-entry-conditions-2026-12.md`) | Engine exit over 10 years; owner's uptrend + FTD | Ledger rows 1–9 | partly (sprint RERUN-RS-LAB) | Positions engine and market state (built) |
| RS-lab rounds 4–5 (`rs-lab-round4-2026-12.md`, `rs-lab-round5-3r-2026-12.md`) | 6/6 checklist double count fixed; 3R+ hill climbs overfit | 6/6 +2.64R one position per stock | partly (sprint RERUN-RS-LAB) | Checklist chip (built) |
| RMVP (`rmvp-study-2026-12.md`, `rmvp-tune-study-2026-12.md`) | RMVP pivot breaks | No better than a random prior-high break | yes | Chart lines as facts (owner's spec) |
| Gap zones (`gap-zones-study-2026-12.md`) | Gap zones as entries | Facts; no entry edge | yes | Chart boxes (built) |
| ATRP (`atrp-regime-study-2026-12.md`, `atrp-sensitivity-2026-12.md`, `atrp-run20-2026-12.md`) | ATRP above its 50-day for 21+ sessions; top-20% 20-day runners | −1.2pp per date, about zero since September; runners −1.55pp | partly (`knowledge/investigations/atrp-sensitivity/README.md`) | Raw ATRP facts only (owner: facts) |
| Lab trades (PR #685, not merged) | Second entry and other exits for every Lab finding | — | yes, on its branch | Lab, once PR #685 is merged: sprint LAB-TRADES-EXITS |
| Leader follow-ups (`leader-followups-2026-12.md`) | Higher low then prior-day-high break, days 21-120 after a leader break (first pass, superseded) | +0.58R vs +0.49R days 1-20; halves positive | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | Half the drawdown won back, days 21-120 (first pass, superseded) | +0.32R vs +0.03R; halves +0.30 / +0.33 | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | Above vs under the 50-day after a break (first pass, superseded) | U&R +0.26 vs −0.05R | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | 60-session hold vs 50-day exit after a break (first pass, superseded) | +0.83R vs +0.58R | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | U&R open 0-0.25 ATR above the prior low (first pass, superseded) | +1.26R vs +0.79 to +0.82R | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | Group base length at a base high (first pass, superseded) | 3-5 months 81% vs 16+ months 10% | no (run inline) | Superseded by entry proofs, below |
| Leader follow-ups (`leader-followups-2026-12.md`) | Early-leaders basket and 1 ATR stop (first pass) | 21.5% a year vs QQQ 18.5%; +0.61R vs −0.02R: **mostly today's-names hindsight**, see the next rows | partly (code in `scripts/leader_greens/followups/`, data location `/mnt/project-files/leader-greens/`) | Superseded by `early-leaders-hold-2026-12.md` |
| Entry proofs (`entry-proofs-2026-12.md`) | Half or more of a broken leader's drop won back, RS 70+: next break of the prior high, 1 ATR stop | +0.35R (6,346) vs +0.21R for RS 70+ alone, +0.15R half back alone, Top 30 +0.16R; like-for-like gap 0.14R (90% range 0.00 to 0.26); account 7.5% a year vs QQQ 17.6% | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Leader-health card, Today, Picks chip (built) |
| Entry proofs (`entry-proofs-2026-12.md`) | Higher low; above the 50-day; 60-session hold after a break | 0.20 vs 0.22R (parked); covered by share won back (narrowed); +0.39 vs +0.35R (parked) | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Parked |
| Entry proofs (`entry-proofs-2026-12.md`) | Ex-leader 200-day reclaim, RS line won back 40%+ | +1.27R (335) vs −0.21R (736); without Apr–Jun 2025 +0.46 vs −0.21R | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Ex-leader card and Today sort (built) |
| Entry proofs (`entry-proofs-2026-12.md`) | Top 30 U&R sized by the 6 checks (0.5 / 0.1%) | 20.8% a year vs 16.9% flat, QQQ 17.6% with a smaller drop; ahead on 81% of 150 random versions | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Checklist tested line (built) |
| Entry proofs (`entry-proofs-2026-12.md`) | Same list sized by leader breadth 65% | MAR 0.36 vs 0.31; random dates match it 46% of the time | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Parked |
| Entry proofs (`entry-proofs-2026-12.md`) | Same list sized by the last 5 sessions' batting average | MAR 0.41 vs 0.31; no gain on the comeback list | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Not shown: sprint BATTING-AVG-LIVE |
| Entry proofs (`entry-proofs-2026-12.md`) | U&R open within 0.25 ATR of the prior low | +1.08R vs +0.80R hourly; luck 11.5%; 0.00R gap with a 1 ATR stop | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Parked: the gain is the closer stop |
| Entry proofs (`entry-proofs-2026-12.md`) | Hourly bars flatter U&R fills | −0.11R hourly vs −0.31R on 5-minute bars, same signals; stop ladder nearly flat on 5-minute bars | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Line on the health card (built); sprint UAR-5MIN-RECHECK |
| Entry proofs (`entry-proofs-2026-12.md`) | Group base length at a base high | No pattern on a fair outcome (up 10% before down 5%: 26 to 39%) | yes, with the leader-greens data folder and Yahoo hourly bars (`scripts/entry_proofs/`) | Parked |
| R to account (`r-to-account-2026-12.md`) | The 6 checks and the account that buys only 5–6, on $1B+ names on the day | +0.46R vs −0.07R (0.00R without 2020) and 6.0% a year vs QQQ 17.7%, 2018–26; no sorting 2003–17; on today's names 37.6% vs 19.9% | yes, with the leader-greens and early-leaders data folders (`scripts/entry_proofs/`) | Not shown: sprint CHECKS-DATED |
| R to account | QQQ as the base, slices of at most 10% in names with all 6 checks | 24.7% a year vs QQQ 17.9%, 2018–26; 17.3% vs 14.9%, 2003–26; without 2020 15.9% vs 14.6%; drop −44% vs −36% | yes (same) | Not shown: sprint QQQ-BASE-SIX |
| R to account | Position caps from 5 to 50% on the Top 30 U&R list | 18.0 to 20.1% a year at every cap; trades losing over 0.55% of the account 0.5% at a 5% cap, 12.6% at 50% | yes (same) | Overnight gaps against the stop in every chart's Entry & stop `pcGapLineHtml` |
| R to account | 10-day-low, 1 and 2 ATR stops, 60 and 120 session holds, half size with an add at +2 ATR | 9.9 to 17.9% a year vs 19.9% | yes (same) | Parked |
| R to account | Early-leader entries by how many names flag that week | many +1.35R, some +0.35R, few +0.42R (without 2020 +0.54 / +0.38 / +0.43R); same date and RS band, flagged +0.57R ahead of the rest (+0.29R without 2020) | yes (same) | Not shown: sprint EARLY-FLAG-WEEKS |
| R to account | 60-session holds dip under the 50-day and recover | 62% of those that last dip, 69% of them end higher than at the dip; over all trades +0.39R vs +0.35R | yes (same) | Parked |
| Leader greens | Ex-leader wins back half of its decline | +0.61R vs −0.11 to +0.10R for never-leaders; 2020 and 2025 carry it | partly (sprint LEADER-GREENS-RERUN) | Not shown: sprint FALLEN-HALF-BACK |
| Leader greens | Two more green flags at the break: gave back 30% or less of the run, RS still 85+ | all six: new high 72%, final top 13%; the first four alone 72%, 14% | partly (sprint LEADER-GREENS-RERUN) | Not shown: sprint HEALTH-FLAGS-MORE |
| Leader next | Earnings surprise, and an earnings gap in the 30 days before, at a leader's 15% break | +0.56R top over bottom fifth (whole-year cuts, not knowable live yet), −0.34R after the gap; both halves for each | refetch (as above) | Not shown: sprint EARNINGS-REACTION-LINE |
| How to hold early leaders (`early-leaders-hold-2026-12.md`) | Bought after a washout once QQQ is back over its 200-day, industry in the top 40%, held a year | +28.5% vs QQQ +15.6%, 11 of 11 washouts; account 18.3% a year inside his 0.5% rule (20 slots, no stop 21.4%) vs QQQ 15.6%; refit across eras +2.4 / +2.9 points | refetch (Hugging Face + Yahoo; built panel in the channel folder) | Not shown: sprint WASHOUT-SWITCH, EARLY-BASKET-VIEW |
| How to hold early leaders | The list in every market | 7.9% a year vs QQQ 15.6%; one-year hold +22.7% vs QQQ +21.8% (2020–25 flags); doubles 18.5% vs 2.4% | refetch | On the card without a market read: WASHOUT-SWITCH |
| How to hold early leaders | Published entry on names as they were | 2018–26 +0.80R vs +0.34R (radar names +0.99R vs +0.29R); 2003–26 +0.66R vs +0.41R | refetch | Sprint EARLY-CARD-FIX |
| How to hold early leaders | Top 20 / Top 30 RS entries on names as they were | Top 30 +0.28R → +0.16R (U&R), +0.23R → +0.10R (prior-day-high break) | refetch | Sprint DATED-UNIVERSE-RERUN |
| How to hold early leaders | Swing entries, weekly DCA, stops, trims, trailing exits, 1/volatility, 21-day spike, RS line at a high | None beats holding the basket a year | refetch | Lab with EARLY-BASKET-VIEW |
| Entries / exits | 21EMA U&R 2+ ATR below the 20-day high | +0.59R vs +0.23R | yes | Not shown: sprint UAR-DEPTH |
| Entries / exits | Sell all at 7 ATR over the 50-day | +0.35R vs +0.25R | yes | Lab (entries-exits); exit rules are the owner's |
| Entries / exits | First close back over the 9EMA after 1–10 closes under | +0.13R vs −0.01R since 2022 | yes | Lab (entries-exits) |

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
