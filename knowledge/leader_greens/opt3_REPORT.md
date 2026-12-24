# Option 3 — Group ignition (leader-greens, 2026-12-24)

Question: when a theme or industry starts leading together, can we catch it early, and does it help the trader's
entries? (The flip of the leader-tops finding that MU, SNDK and HPE topped because their whole group topped.)

## Headline

1. **Groups do turn up together, and the turn persists at the group level.** The group's own long trend is the best
   group-level forecaster we found: the 21-session slope of the group index's 200-day average has a per-date rank IC of
   +0.115 with the group's next-63-session excess over the median group (+0.154 at 126), positive on 73-75% of weekly
   dates and in both halves (2017-21 +0.111, 2022-26 +0.117). 162 groups, ~450 weekly dates.
2. **Ignition events add a modest lift at the group level** (each event against same-date groups in the same 63-day
   return quintile): a first 252-day high of the group index after >= 63 sessions without one (n=724) gives a new
   index high within 63 sessions 60% of the time vs 36% matched (above the same-date control in 9 of 9 years) and +0.9pp excess at 63/126;
   a group RS-line (vs QQQ) 252-day high after a >= 126-session base (n=368) gives +1.6pp at 126 and 58% vs 41% new highs.
3. **Through the trader's entries the payoff is EARLY, not late.** Top-RS members (RS >= 80, liquid) bought on U&R of
   the prior-day low / 21EMA reclaim / 50SMA U&R, owner stop 0.1 ATR under the entry-day low, 50SMA exit:
   in the 63 sessions after an in-group **breadth thrust** (% members above 50SMA from <= 40% to >= 80% within 10
   sessions; ours) n=46,168 trades average **+1.83R vs +1.09R** for the same entries outside ignited groups on the same
   dates (win 25.0% vs 26.7%, avg win 10.7R vs 7.1R, 10R+ 6.3% vs 4.7%). Same-date matched difference +0.31R; first 5
   sessions after the thrust +0.62R. Inside beats outside in every stop-width bin and at 1-2 ATR / 7-8% stops
   (+0.07-0.08R same-date). It is an up-tape effect (QQQ > 200SMA: +1.02R pooled; down tape +0.01R); same-date by
   year 4/9 positive, with 2024-25 the big years (+1.2R, +2.7R); pooled by year 6/9.
4. **The "it's already leading" milestones do not help entries.** First time in the top 10 groups by 63-day return:
   -0.18R same-date (3/9 years); index high after a year-long base -0.40R; members of top-decile-momentum groups
   average 1.02R vs 1.28-1.30R for the rest. Consistent with the tops study: by the time a group is obviously leading it
   is closer to the group top than the start.
5. **Leaders of the leading group:** no predictor ranks the eventual biggest winner inside an ignited group (within-event
   rank IC of every predictor with fwd-126 return within +-0.03). But the top-3 by RS are the ones that **stay leaders**
   (RS >= 90 63 sessions later 27% vs 11% for all members) and the top-3 by ATR% are the ones that **can double**
   (2x within 252 sessions 23% vs 12%).

6. **A walk-forward model ranks groups, but the plain 200-day trend ranks them better** (model rank IC +0.056 vs
   +0.115; top predicted decile +1.0pp excess at 63 vs +0.3pp for top-decile momentum, 1.55x lift in staying top
   decile). Through entries the second-ranked tier (70-90th pct) beats the top decile (1.40R vs 1.21R).

## Method (every choice OURS unless marked owner)

- Data: shared panel, 2,308 of today's radar names, 2016-12-19..2026-12-18, Yahoo daily, split-adjusted.
  **Survivorship: today's members only** (dead names and past group members are missing; group lists are today's).
- Groups: 122 Finviz industries + 40 Finviz themes with >= 5 members that have bars. Themes use the app's fallback
  de-dup rule (`theme_breadth.dedupe_themes`, THEME_MAX_SHARED = 3): a name in more than 3 themes is dropped from all
  themes (no sub-theme file in the panel, so the home-theme rule could not run). This drops multi-theme megacaps
  (NVDA, MSFT, ...) from themes; they stay in their industry.
- Group index = the app's basket index: compounds the MEDIAN member's daily return.
- Daily group measures (16): % above 21EMA/50SMA/200SMA, % at 252 closing high, share and count RS >= 80/90, median /
  mean / top-3 RS, 63-day return dispersion, median 21/63-day return, median volume ratio, # members gapping >= 1 ATR
  on >= 2x volume. Each with 5/10/21/63 changes, 21/63 min/max and 252 z-score; plus index returns, drawdowns, highs,
  RS line vs QQQ and its highs, sessions since highs, MA extensions/slopes, cross-group ranks, market context:
  **228 group features** (build_groups.py), plus 37 group-state features on each trade and 21 event-age features.
- Ignition candidates (21, grid): A RS>=80 share jump (from <= x% to >= y% within 21 sessions; x,y in 10/30, 10/40,
  15/35, 20/40, 20/50); B index 252-day high after >= 63/126/252 sessions without one; C breadth thrust (% above 50SMA
  from <= a to >= b within n: 30/70/10, 30/70/21, 20/80/21, 40/80/10); D group RS line 252 high after >= 63/126 sessions;
  E first time top-10 groups by 63-day return after 63/126 sessions; F five combos. One event per group per definition
  per 126 sessions.
- Group outcomes: index fwd 21/63/126/252 % and excess vs the median group and vs QQQ; top-decile / top-quintile rank of
  63-day return at +21/+63/+126 ("keeps leading"); new index high within 21/63/126; MAE/MFE 63; 1.5x leg within 252;
  # members that newly reach RS >= 90 within 63/126; change in RS >= 90 count. Controls: all same-date groups with no
  event of that definition in the last 126 sessions, and a matched control in the same 63-day-return quintile.
- Member trades (build_trades.py): every session k where the name was liquid ($20M 50d $vol, $5) and RS >= 80 at the
  prior close. Entries (opt1's): E1 U&R of the prior-day low (fill at the prior low), E2 first close back above the
  21EMA (fill at close), E3 50SMA U&R (fill at the 50SMA). 184,497 trades (E1 122,871 / E2 30,063 / E3 31,563),
  2018-2026. Full stop x exit menu (9 stops incl. **owner: 0.1 ATR under the entry-day low** and **owner ask: prior-day
  low**; exits 21EMA close, 50SMA close, 3-ATR chandelier, 60-session time; breakeven after +1R; 0.02 ATR slippage per
  side). The vectorized simulator (fastsim.py) matches lg_core.r_menu exactly (11,475 checks, 0 mismatches).
  Main read: owner stop, 50SMA exit (`R_st_01atr_daylow_x_s50`). The owner stop is >= 0.1 ATR by construction, so the
  ">= 0.1 ATR" check run equals the main read. Note: with E1 filled at the prior low, the prior-low stop does not exist
  (stop >= entry), so the prior-low stop is read on E2/E3.
- Inside = an event of that definition in any of the name's groups (industry + de-duplicated themes) in the 63
  sessions before entry; outside = none in 126 sessions; outside restricted to dates with an inside trade; "same-date
  matched" = per-date inside mean minus outside mean, weighted by inside count.

## 1. Group-level results (ign_grid.csv; lift = event mean minus matched-control mean)

| definition | n | xs vs median group @63 (lift) | @126 (lift) | new index high in 63 | keeps top decile @63 | new RS90 members in 126 |
|---|---|---|---|---|---|---|
| B idx 252 high after >= 63 | 724 | +1.21pp (+0.89) | +1.69 (+0.95) | 60% vs 36% (9/9 yrs) | 11.3% vs 11.3% | 3.6 vs 3.4 |
| B after >= 252 | 261 | +1.12 (+0.98) | +0.89 (+0.47) | 28% vs 43% | 10.3% vs 11.0% | 3.6 vs 3.3 |
| C thrust 40->80 in 10 | 1,285 | +0.71 (+0.97) | +1.49 (+1.64) | 35% vs 29% | 11.8% vs 8.6% | 2.8 vs 4.0 |
| C thrust 20->80 in 21 | 1,200 | +0.77 (+0.97) | +1.78 (+1.91) | 32% vs 29% | 12.5% vs 8.4% | 2.9 vs 3.9 |
| D RS line high after >= 126 | 368 | +0.62 (+0.31) | +2.13 (+1.60) | 58% vs 41% | 12.2% vs 11.7% | 4.0 vs 3.5 |
| E first top-10 (63) | 732 | +0.54 (-0.11) | +0.83 (-0.50) | 47% vs 48% | 15.6% vs 10.8% (8/9 yrs) | 3.5 vs 3.6 |
| A RS80 share 20->50 | 323 | -1.31 (-1.57) | -1.24 (-2.31) | 46% vs 44% | 12.4% vs 10.5% | 3.2 vs 3.7 |
| F idx high 63 + thrust | 267 | +1.13 (+0.86) | +2.59 (+1.64) | 63% vs 41% (9/9) | 10.1% vs 10.5% | 3.2 vs 3.5 |
| F RS80 jump + idx high | 155 | +0.23 (-0.09) | +2.50 (+1.72) | 71% vs 49% (9/9) | 11.6% vs 11.0% | 3.7 vs 3.5 |

Halves (lift @63 vs all-control): B63 +1.56 / +1.18; C40-80 +0.59 / +0.92; D126 -0.35 / +1.39. Tape: B63 +1.36 up /
+0.99 down; thrusts +0.7 up / +1.0 down. Themes lift more than industries for B and D (B63 vs the same-date control: themes +2.96pp, industries
+0.70pp at 63).

Group-level feature scan (feat_scan_groups.csv, 228 features, per-date rank IC, weekly): top g_ma200_slope21 (+0.115 @63,
+0.154 @126), g_ret252 / g_xsq252 (+0.095 / +0.137), g_lo_up252 (+0.090 / +0.142), m_pct_ab200_max21 (+0.083 / +0.118),
g_ext200 (+0.083 / +0.134); every top feature is positive in both halves. Negative: in-group dispersion of 63-day
returns (-0.081 @63, both halves), sessions since the group was last top-10/top-20 (-0.06 / -0.08), counts of
1-ATR gap-ups on 2x volume (-0.044). Short-window group return is ~0 (g_ret21 +0.021, g_ret5 -0.004). The thrust flags
read ~0 rank IC as daily features (rare binary flags rank badly) although the same thrusts lead the R table: another
case where the metric, not the signal, decides.

## 2. Member trades through entries (trades_ign.csv, trades_best.json)

Best definition by same-date matched difference (n_in >= 1,000): **C thrust 40->80 in 10 sessions**. Full EV notes,
main R (owner stop, 50SMA exit), all entries:

| | n | mean | median | win | avg win | avg loss | p90 | max | 5R+ | 10R+ | PF |
|---|---|---|---|---|---|---|---|---|---|---|---|
| inside (event in prior 63) | 46,168 | +1.83 | -1.00 | 25.0% | 10.72 | -1.14 | 4.92 | 1,351 | 9.9% | 6.3% | 3.14 |
| outside, same dates | 94,600 | +1.09 | -1.00 | 26.7% | 7.11 | -1.11 | 3.59 | 567 | 8.0% | 4.7% | 2.34 |
| E1 inside / outside | 32,537 / 61,701 | +2.14 / +1.27 | -1 / -1 | 25.0 / 27.8% | 12.20 / 7.67 | -1.21 / -1.20 | | | 10.7 / 8.6% | 7.0 / 5.1% | 3.36 / 2.46 |
| E3 inside / outside | 6,809 / 16,921 | +1.94 / +1.39 | -1 / -1 | 28.3 / 26.3% | 9.39 / 8.08 | -1.00 / -1.00 | | | 10.6 / 9.1% | 7.0 / 5.8% | 3.71 / 2.89 |
| E2 inside / outside | 6,822 / 15,975 | +0.23 / +0.08 | -1 / -1 | 22.1 / 23.1% | 4.40 / 3.37 | | | | 5.7 / 4.3% | 2.4 / 2.0% | |
| 1 ATR stop, all | 46,168 / 94,600 | +0.65 / +0.33 | -0.58 / -0.45 | 33.5 / 33.6% | 3.64 / 2.60 | -0.86 / -0.82 | | 221 / 129 | 7.2 / 5.1% | 2.7 / 2.0% | 2.14 / 1.61 |

Average risk: stop 1.26% of price inside vs 1.33% outside (median). How trades end (main): inside 67% stop (avg -1.23R),
33% 50SMA close (avg +8.0R); median hold 2 sessions, 63 sessions for the 10R+ trades. Biggest trades are real moves,
not data errors (LITE June-July 2025 entries: 1,351R on a 0.12-ATR stop = ~214R on a 1-ATR stop; CIEN, WDC same
period).

Same-date matched difference (main R) by definition (top and bottom): C40-80/10 +0.31 · A15-35 +0.22 · C30-70/21 +0.15 ·
C30-70/10 +0.12 · F rsl126 & ab50>=70 +0.11 · D rsl126 +0.10 (7/9 years) · B63 +0.04 · E first top10 (63) -0.18 ·
B252 -0.40 · F top10 & nh20 -0.40.

Checks for C40-80/10 (main R):
- Age after the thrust (same-date): 0-5 sessions +0.62R, 5-21 +0.37R, 21-63 +0.25R; 63-126 sessions the members
  average 0.80R vs 1.09R outside (pooled) — the edge is gone by 3 months.
- Halves (pooled diff): 2017-21 +0.96R, 2022-26 +0.61R. Tape: up +1.02R (same-date +0.43), down +0.01 (same-date
  +0.11). Same-date by year: 2018 -0.35, 2019 +0.58, 2020 -0.39, 2021 -0.16, 2022 +0.13, 2023 -0.53, 2024 +1.18,
  2025 +2.69, 2026 -0.32 (4/9; by month 44% positive). Pooled by year 6/9.
- Stop width (inside vs outside mean R): 0.1-0.25 ATR +3.27 vs +2.06 (n 15,506 / 30,590); 0.25-0.5 +1.57 vs +0.94;
  0.5-1 +0.65 vs +0.36; 1+ +0.31 vs +0.11. No trades under 0.1 ATR (owner stop has the 0.1 ATR buffer).
- Other stops / exits (same-date): day low +0.42 · 0.1 ATR + chandelier +0.23 · breakeven after 1R +0.26 · 21EMA exit
  +0.05 · 1 ATR +0.08 · 7%/8% +0.07 · 2 ATR +0.07 · swing low +0.08 · E2/E3 prior-day low: pooled +0.26 / +0.49R.

D RS-line high after a >= 126 base: smaller R lift (+0.10R) but the most consistent: 7/9 years at the owner stop,
6-7/9 at 1 ATR / 8% / 2 ATR (+0.06-0.08R).

## 3. Other families on the same member trades (trades_extra.csv, same-date matched)

| definition | fwd 63 excess (vs QQQ, univ, leaders: same) | new 252 high in 60 | +3 ATR before -1 ATR | RS>=90 at +21 / +63 / +126 |
|---|---|---|---|---|
| F RS line high + ab50 >= 70 | **+4.5pp** | +9.6pp | +0.6pp | +3.6 / +5.2 / +5.1pp |
| D RS line high >= 126 | +3.1pp | +7.7pp | +0.1 | +2.6 / +2.9 / +3.6 |
| F idx high 126 + RS80 >= 30% | +2.2pp | +3.5pp | 0 | +5.8 / +5.8 / +7.0 |
| B idx high >= 63 | +0.8pp | +5.2pp | +0.3 | +1.3 / +0.6 / +3.0 |
| C thrust 40->80/10 | +1.0pp | +3.0pp | +0.7 | -2.2 / -1.1 / -1.8 |
| E first top-10 (63) | -0.4pp | +3.1pp | -0.6 | +1.8 / +1.4 / +2.2 |
| A RS80 share 20->50 | -2.6pp | +0.6pp | -2.8 | -12.4 / -8.9 / -3.3 |

So the families disagree, which is the point of measuring all of them: **RS-line breakouts of the group** pick members
that drift more and stay leaders; **breadth thrusts** pick members whose managed trades have fatter tails.

## 4. Leaders of the leading group (leaders_scan.csv, leader_members.parquet; all 21 definitions pooled)

| top-3 members by (at the event close) | mean fwd 126 | median | in group's top quartile | bottom quartile | RS>=90 at +63 | 2x in 252 |
|---|---|---|---|---|---|---|
| RS rating | 11.3% | 4.3% | 33.6% | 22.6% | 27.1% | 13.9% |
| days at RS >= 90 in last 63 (first to 90) | 12.0% | 4.9% | 34.6% | 20.6% | 24.4% | 14.7% |
| ATR % | 23.3% | 3.3% | 37.1% | 29.2% | 18.7% | 23.0% |
| 63-day return | 10.7% | 3.5% | 32.2% | 23.3% | 23.1% | 13.8% |
| 50-day $ volume (size proxy; no cap history) | 6.9% | 3.8% | 27.2% | 18.8% | 9.5% | 7.3% |
| RS line high before price | 9.2% | 5.7% | 30.9% | 14.0% | 9.1% | 7.7% |
| all members | 11.0% | 4.0% | 25% | 25% | 11.1% | 11.9% |

Through entries inside thrusted groups: trades in the top-3-by-RS members average 1.61R vs 2.05R for the other members;
top-3 by ATR% 2.02R vs 1.77R; top-3 by $ volume 1.77R vs 1.85R.

## 5. Trader side and hill climb

- C40-80/10: 1,320 events, median 20 member entries per event within 63 sessions (mean 39). 46% of events are
  "false alarms" at the group level (group lags the median group over 63 sessions); their member trades still average
  +0.82R vs +2.91R in the good events (sum per event +26R vs +138R). A false alarm costs little in managed R.
- Rough portfolio view (ours): every inside trade at 0.4% risk (under his 0.5% max), no capacity cap, no compounding —
  not a tradeable sim (3,400-7,100 inside trades a year); see trades_best.json.portfolio_0p4pct.
- Hill climb on group state + event ages (hc_trades.json), main R: trained on 2022-26, best rule "thrust within 50
  sessions & market's median group >= 67% above 50SMA" = 5.4R train, **1.76R on 2017-21** (base 1.32R, n 1,866).
  Trained on 2017-21, the rules pick early-cycle states (group >= 61 sessions since its last high, <= 2 groups at highs,
  group 126-day return < 25%): 3.65R train, 1.26R on 2022-26 (base 1.14R, n 24,527).
- Trade-level single-feature scan (trade_feat_scan.csv): group % above 50SMA has rank IC -0.20 with trade R (both
  halves) yet its top quintile averages 1.40R vs 1.04R and has 5.9% vs 3.6% 10R+ trades. See Surprise 1.

## 6. Walk-forward ranking of groups per date (wf_groups.json)

LightGBM regressor on all 228 group features + 4 market features, target = group's next-63-session excess over the
median group, trained on all weekly rows ending 63 sessions before each test year, tested 2019-2026 (388 weekly dates,
~7,700 group-dates a year). Single-threaded (multi-threaded fits stalled on the shared box).

- Per-date rank IC +0.056 (positive on 67% of dates); up tape +0.058, down +0.051; by year 2019 +0.045, 2020 -0.040,
  2021 +0.025, 2022 +0.021, 2023 +0.136, 2024 +0.156, 2025 +0.075, 2026 +0.026.
- Top predicted decile: +1.01pp excess at 63 sessions vs +0.32pp for the simple top decile by 63-day return
  (momentum baseline); keeps-top-decile hit 16.0% vs 10.3% base (lift 1.55x). Positive top-decile excess 6/8 years.
- Calibration (decile of prediction -> realised excess pp): -1.30, -0.07, +0.17, +0.25, +0.18, +0.24, +0.56, +0.62,
  +0.82, +0.96 (monotone outside the middle; hit rate 10.7% bottom, 16.0% top).
- The model (IC +0.056) is weaker than the single feature g_ma200_slope21 (IC +0.115): the group's long trend is the
  signal; the rest is noise at this target. Top importances: wf_groups.json.
- **Through member entries** (wf_trades.json; trade gets its industry's latest out-of-sample rank): top predicted
  decile 1.21R (n 16,676), 70-90th pct 1.40R, middle 1.29R, 10-30th 1.11R, bottom decile 0.98R (1-ATR stop: 0.43 /
  0.45 / 0.41 / 0.39 / 0.32R). Top-minus-rest positive 5/8 years. Ranking by the 200-day slope alone: top decile 1.02R,
  70-90th 1.48R, bottom 1.17R. In both, the very top bucket is worse than the second tier — the same "late is worse"
  pattern as § 2.

## Coverage table

| family | measured | best result | flat? |
|---|---|---|---|
| 1 Path | group new index high 21/63/126; member new 252 high in 60; +3/-1 ATR race; MAE/MFE 63 | B63 group nh63 60% vs 36% (9/9 yrs); F rsl+ab50 members nh60 +9.6pp | not flat |
| 2 R through entries | 3 entries x 9 stops x 4 exits + BE/time; inside vs outside, same date | thrust +1.83R vs +1.09R (same-date +0.31R; +0.62R first 5 days); D rsl +0.10R 7/9 yrs | not flat (year-concentrated for thrust) |
| 3 Distribution | win, avg win/loss, p10/p90, max, skew, 5R+/10R+, PF, 1.5x group leg, 2x member leg | 10R+ 6.3% vs 4.7%, avg win 10.7 vs 7.1R; ATR top-3 2x odds 23% vs 12% | not flat |
| 4 Time / opportunity | fwd 63 excess vs QQQ, universe median, median RS>=90 name; group xs vs median group & QQQ; R per day | members +4.5pp/63 (F rsl+ab50); group +1.6pp/126 (thrust, D) | not flat |
| 5 Leadership | group keeps top decile @21/63/126; new RS90 members; member RS>=90/80 @21/63/126 | E first top-10 keeps top decile 15.6% vs 10.8% (8/9); F idx126+RS80 members RS90 +7pp @126 | not flat |
| 6 Trader side | entries per event; false-alarm vs good-event R | median 20 entries/event; false alarm +0.82R/trade | measured |
| 7 Ranking quality | group-level per-date rank IC (228 features, halves); WF LightGBM (IC, top-decile lift, calibration, tape, through entries); trade-level IC | g_ma200_slope21 IC +0.115 / +0.154, 73-75% dates; WF IC +0.056, top-decile hit lift 1.55x | not flat |
| 8 Rule | no "no edge" written; every family above measured | — | — |

## Gaps (not tested or limited)

- Survivorship: today's members and today's group lists (a group that died is missing; past members are missing).
- No market-cap history: 50-day $ volume stands in for "largest cap".
- Median-member index misses concentrated leadership (semis 2023: NVDA's run is not the median semi's run). A
  cap-weighted or top-5 index would flag different dates; not built.
- Theme de-dup drops megacaps that sit in > 3 themes (the app's fallback rule; the home-theme rule needs the sub-theme
  file).
- Event-to-event overlap across groups (one name sits in an industry and up to 3 themes) — counted as the owner wants
  (every trigger a trade), not deduped.
- No intraday data: E1/E3 fills at the level assume the reclaim filled there.
- Portfolio sim with capacity (max open positions, 0.5% risk) not built; only the rough R-per-year view.

## Surprises (high confidence)

1. **Rank metrics call the strongest groups a negative; the tail calls them a positive.** For member entries, the
   group's % of members above the 50SMA has a rank IC of -0.20 with trade R in both halves (more stop-outs when the
   group is stretched), yet the top quintile averages 1.40R vs 1.04R and has 64% more 10R+ trades. A rank-IC or
   win-rate screen would have marked group breadth as a false negative — exactly the owner's warning.
2. **Late "leading group" milestones lose; early breadth thrusts win.** First entry into the top-10 groups, an index
   high after a year-long base, and top-decile group momentum all give member entries LOWER managed R than the same
   entries elsewhere on the same dates (-0.18R, -0.40R, 1.02R vs 1.28R), while a breadth thrust from a washed-out
   group pays most in its first 5 sessions (+0.62R same-date) and fades by 63 sessions. This is the mirror of the
   leader-tops finding: when everyone can see the group leading, it is nearer its group top.
3. **Inside a leading group, RS tells you who stays a leader, ATR% tells you who can double, and nothing tells you who
   wins most.** Top-3 by RS: 27% still RS >= 90 three months later vs 11%; top-3 by ATR%: 23% double within a year vs
   12%; within-event rank IC of every predictor with 6-month return is within +-0.03.

## Files (all in /mnt/project-files/leader-greens/opt3/)

Scripts (Rerun in order): `build_groups.py` (~1 min) → `analyze_groups.py` (~10-25 min on a shared box; writes
ign_grid.csv, feat_scan_groups.csv, wf_groups.json, wf_group_preds.parquet) → `wf_trades.py` (~1 min) → `analyze_leaders.py` (~4 min) →
`build_trades.py` (~4 min; check: 184,497 trades) → `analyze_trades.py` (~5 min; check: C_thrust_40_80_10 ALL main R
inside 1.829R n 46,168) → `trades_extra.py` (~3 min) → `examples.py`. `fastsim.py` self-checks against lg_core.r_menu.
Outputs: gfeat.parquet (session x group features and outcomes), gevents.parquet, gidx.parquet (group indices),
groups.json, ign_grid.csv, feat_scan_groups.csv, wf_groups.json, trades.parquet, trades_ign.csv, trades_best.json,
trades_extra.csv, wf_trades.json, hc_trades.json, trade_feat_scan.csv, leader_members.parquet, leaders_scan.csv, examples.csv.

## Named examples (examples.csv; group fwd 126 % and excess vs median group)

- Semiconductors (industry): RS-line high after base 2022-12-08 (+19%, xs +18, 12 new RS90 members); thrust 2025-05-09
  (+24%); thrust 2025-12-08 (+35%, 19 new RS90); RS-line high 2026-01-21 (+20%). Semi equipment: thrust 2025-05-12
  (+43%), index high 2025-09-18 (+41%), RS-line high 2025-12-08 (+67%), thrust 2025-12-09 (+83%).
- Computer Hardware (DELL, SNDK, WDC, STX, SMCI...): thrust 2025-05-12 (+28%); index high 2026-05-22 (-50%) and first
  top-10 2026-06-02 (-42%) — the late milestones fired near the group top, as in the tops study.
- AI power / electrical: Electrical Equipment thrust 2025-05-14 (+31%), first top-10 2025-08-11 (+45%), thrust
  2025-12-04 (+50%); Independent Power Producers RS-line high 2024-03-28 (+29%), thrust 2025-05-12 (+41%), later
  milestones 2025-08/10 negative.
- Nuclear: Uranium thrust 2023-05-17 (+61%), thrust 2025-04-24 (+132%), index high 2025-07-17 (+68%).
- Defense: Aerospace & Defense RS-line high 2025-04-03 (+40%, xs +24), thrust 2025-05-02 (+30%), index high
  2025-05-15 (+20%).
- Crypto & Blockchain theme: thrust 2025-05-02 (+29%); index highs 2024-11-11 (-23%) and 2025-10-09 (-30%).
- Metals: Silver thrust 2023-11-17 (+62%), index high 2025-06-05 (+74%), thrust 2025-08-04 (+146%); Gold thrust
  2025-02-04 (+33%), index high 2025-03-27 (+54%).
- Misses (flagged, then fell): Quantum Computing theme RS-line high 2024-12-17 (-60%), thrusts 2025-09-12 (-40%) and
  2026-04-15 (-50%); Space Tech index high 2026-05-22 (-57%).
