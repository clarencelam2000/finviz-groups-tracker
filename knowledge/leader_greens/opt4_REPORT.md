# Option 4 — Second-wave leaders (leader-greens, 2026-12-24)

A former leader falls hard, loses leadership, bottoms, and leads again (NVDA 2022→23, AMD, SHOP, META, NFLX…), or does
not (ZM, PTON, DOCU, NIO, SMCI 2024, XYZ). Every definition, threshold and tuning below is OURS unless marked "owner".
Owner rules used: the U&R stop 0.1 ATR under the entry day's low; the prior-day low as a stop option; risk < 0.5% per trade.
Survivorship: today's 2,308 radar names only (names that died are missing), so comeback rates — above all after 70%+
falls — are biased UP. State once, applies everywhere.

## Headline

1. **Ex-leaders do come back more often than never-leaders — on the same trigger, in the same month.** Date-matched
   (equal weight per calendar month), ex-leaders that fell 35%+ and lost leadership (RS < 50) vs names that were never
   leaders: second-wave odds (RS >= 90 at a 252-session closing high within 252 sessions) **+7 to +12 points for every
   trigger** (e.g. first 200SMA reclaim 37.6% vs 26.6%, RS crossing up through 80: 56.0% vs 46.1%, RS line at a 252 high
   68.4% vs 56.9%; SE ~3 pts, 95-104 months). **Odds of a 2x leg within 252 sessions roughly double**: 14.8% vs 7.0%
   (200SMA reclaim), 16.9% vs 8.5% (RS up through 70), 17.3% vs 9.9% (RS up through 80); SE ~1.7 pts. Still RS >= 90 126
   sessions later: +4 to +13 pts. Mean 252-session excess vs QQQ +7 to +8 pts for 5 of 9 triggers (SE 4–6 pts each, so only the pooled direction is firm).
   Episode level: 47.6% of ex-leaders that fell 35%+ and lost leadership became leaders again (n=1,500) vs 36.1% of
   never-leaders (n=2,478); deeper falls came back as leaders MORE often (57.7% at 50%+, 60.6% at 70%+) but got back
   above the old peak LESS often (37% / 17%) — a "second wave" is a new 52-week high with top RS, not the old peak.
2. **Through entries it pays, but only via the tail.** Buy the trigger close, owner stop 0.1 ATR under that day's low,
   exit on a close below the 50SMA (main read), strict ex-leaders, 35%+ fall: 200SMA reclaim **+0.45R** (n=1,612; halves
   +0.46 / +0.45), reclaim half the decline **+0.61R** (n=1,138), RS up through 80 **+0.56R** (n=1,114), RS up through 70
   +0.20R, RS line 252 high +0.23R. Never-leaders on the same triggers: +0.10, −0.11, −0.04, −0.12, −0.09. Random liquid
   stock-days with the same entry: −0.08R; random RS >= 90 stock-days: +0.02R. Win 17–21%, median −1R, profit factor
   1.2–1.7; the top 5 trades carry ~90–140% of the total R and 3–5 of 9 years are positive (2020 and 2025 — the two
   V-recoveries — carry most of it). The owner's view applies: the tail is the point, and the tail lives in ex-leaders
   (top trades: LITE 2025, FCX 2020, NVDA 2023, UUUU 2025, TWLO 2020). Pooled over all triggers (35%+ fall, ~10k
   events per group): E0 main **+0.20R vs −0.05R** for never-leaders, E5 PDH break with the prior-day-low stop +0.21 vs
   −0.05, honest U&R E6 +0.12 vs −0.03, E0 with the 8% stop +0.18 vs −0.01; 50R+ trades 19 vs 10 (E0), 16 vs 1 (E5
   prior-low), 12 vs 2 (8% stop).
3. **Best tuned cell (ours, grid of 7,794 cells):** RS crossing up through 80 on a strict ex-leader that fell 50%+, QQQ
   above its 200SMA, entry on the first prior-day-high break within 20 sessions, stop 0.1 ATR under that day's low, 50SMA
   exit: **+2.10R, n=546, halves +2.25 / +2.04, win 14%, 5 of 9 years positive**; never-leaders in the same cell +0.31R.
   With the prior-day-low stop (no intraday-order optimism) the same cell is +0.68R (halves +1.14 / +0.46).
4. **What ranks a second wave (AUC, both halves):** RS line's recovery from its post-peak low 0.70 (0.69 / 0.71), RS
   rating recovery from its low 0.69, RS now 0.69, excess vs QQQ since the low 0.69, % above the 252 low 0.67. For
   getting back above the old peak: share of the decline already won back 0.79 (0.75 / 0.80). **Walk-forward LightGBM (384 features,
   2019–2025): AUC 0.69, lift@10% 1.74; top vs bottom quintile: 2x leg 22% vs 5%, excess vs QQQ +6% vs −11%, R +0.33 vs
   −0.17 (E0), +0.64 vs −0.07 (E2 21EMA reclaim).**
5. **Surprise / caution for every option:** the shared entry E1 (U&R of the prior-day low, filled AT the prior low but
   only on days that CLOSE above it, stop under that day's full low) adds about **+1.3R per trade by construction**:
   random liquid stock-days show +1.28R with E1 and −0.06R with the same U&R filled at the close (E6). Use E6 / E0 / E2.

## Method (all ours unless marked)

- Data: `panel/` daily bars 2016-12-19..2026-12-18, 2,308 names; `lg_core` frames (ATR14 Wilder, RS rating 1–99 = app
  definition, liquid = 50-day $vol >= $20M and price >= $5).
- **Episode machine** (`build_opt4.py`, causal, one open episode per ticker): arm when the close is 25%+ under its 252
  closing high; peak = that high. **Strict ex-leader** = some session in the 126 before the peak was a *qualifying leader
  day* (liquid, RS >= 90, at a 252 closing high). **Broad ex-leader** = a qualifying day in the 504 before the peak
  (META 2021 is neither: its RS peaked at 78 in 2021, so META 2022→23 sits in the never-leader group). **Lost leadership**
  = RS < 50 at some session since the peak; triggers are live only after that. Depth = 1 − (lowest close since the peak)
  / peak; reads at 25 / 35 (main) / 50%. Episode ends when the close gets back above the peak or after 1,008 sessions.
  If, after a trigger fired, the stock makes a new low 10%+ under the low at that time, all triggers re-arm (a failed
  attempt; `attempt` counts them).
- **Triggers** (each fires once per attempt, decided at the close): T200 first close back above the 200SMA; Trs70 / Trs80
  RS crosses up through 70 / 80; Thi63 first 63-session closing high; Thalf close reclaims half the peak→low decline;
  Tbase close above the highest close since the low, that high 15+ sessions old, 30+ sessions since the low; Ttt
  Minervini-style trend template (C > 50 > 150 > 200SMA, 200 rising 21d, C >= 1.3x 252-low, C >= 0.75x 252-high, RS >= 70);
  Trsl RS line (close / SPY) at a 252-session high; Tq first qualifying leader day again (the second wave itself — "is it
  too late to buy when it is a leader again?"). Liquid at the trigger only.
- **Counts**: 7,690 episodes (2,663 strict ex-leader); 31,647 liquid trigger events (12,786 strict, 3,910 broad-only,
  14,951 never-leader). Depth 35%+: e.g. T200 1,612 strict / 1,622 never.
- **Outcomes**: second wave `y_sw126/252` (qualifying day within 126/252 sessions); `y_peak252` (close above the old peak);
  new 252 high within 60/120/250; half the remaining gap back within 126; +3 ATR before −1.5 ATR race (40 sessions);
  forward 63/126/252 return, excess vs QQQ / liquid-universe median / median liquid RS >= 90 name; MFE/MAE; 2x leg in 252;
  RS >= 90/80 at +63/126/252 and share of the next 252 sessions at RS >= 90; days to the second wave; worst drawdown
  before it. Labels are NaN unless the full window exists (fixed during the run: hits-only labels for 2026 events were
  inflating late rates).
- **R** (`g.r_menu`, slippage 0.02 ATR per side): 9 stops (owner 0.1 ATR under day low; owner-ask prior-day low; day low;
  10-session swing low; 7% / 8%; 1 / 1.5 / 2 ATR) x 4 exits (21EMA close, 50SMA close, 3-ATR chandelier, 60-session time)
  + breakeven-after-1R and 10-session time stop. Entries: **E0** buy the trigger close (honest); **E2** first close back
  above the 21EMA within 40 (honest); **E5** first prior-day-high break within 20, fill max(open, PDH) (honest with the
  prior-low / % / ATR stops; the day-low stop is mildly optimistic because the low can print after the entry); **E6** U&R
  of the prior-day low filled at the close (honest, `addon_e6.py`); **E1** the shared U&R filled at the prior low
  (optimistic, kept for comparison only). Full menu on ex-leader events; the never-leader control gets 4 stops x 3 exits.
- **Baselines** (`baseline_opt4.py`): 4,000 random liquid stock-days each for all names / RS >= 90 / RS < 50, same entries.
- **Features: 384** numeric columns at the trigger: `lg_features.read` (~135 incl. VIX), 6 industry-peer + 3 extra peer
  features (peers % above 200SMA, peers' median RS change 63d, # peers RS >= 80), the repo's library (160, `lib_*`), and
  67 own second-wave columns (`ep_*`: depth, days peak→low / since low / since peak, retrace share, rally off the low,
  fall and rally speed, RS at peak / min / recovery / recovery speed, sessions RS < 50 / < 30, RS-low and RS-line-low lead
  vs the price low, RS-line recovery vs price, RS line vs peak, rally-vs-decline volume, up/down volume since the low,
  2x-volume up/down days since the low, capitulation volume at the low, gaps up since the low, trigger-day volume, prior
  run gain / length, RS >= 90 days and qualifying days before the peak, peak extension over the 200SMA, peak liquidity,
  ATR% now vs peak, base length / range / pivot distance, QQQ drawdown at the low, QQQ return since the low, excess vs QQQ
  since the low, QQQ peak→low, stock-low vs QQQ-low lead, bear-market low flag, above 200SMA, 50 vs 200, attempt, triggers
  already fired + days since each, cluster of ex-leader triggers in 21 sessions) + trigger dummies.

## Main R reads (strict ex-leaders, 35%+ fall; full EV notes in `tables/r_main.csv`, `tables/inspect.txt`)

E0 = buy the trigger close, owner stop 0.1 ATR under the day low, 50SMA exit (median stop 0.7–1.05 ATR, median hold 2–7 sessions):

| trigger | n | mean | median | win | avg win | avg loss | max | 5R+ | 10R+ | PF | never-leader mean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T200 | 1612 | +0.45 | −1.0 | 21% | 5.99 | −1.04 | 316 | 5.5% | 3.0% | 1.55 | +0.10 |
| Trs70 | 1380 | +0.20 | −1.0 | 21% | 4.88 | −1.04 | 186 | 4.9% | 2.5% | 1.24 | −0.12 |
| Trs80 | 1114 | +0.56 | −1.0 | 17% | 8.65 | −1.08 | 316 | 4.6% | 2.8% | 1.63 | −0.04 |
| Thi63 | 1624 | −0.10 | −1.0 | 17% | 4.78 | −1.11 | 139 | 4.6% | 2.0% | 0.89 | −0.16 |
| Thalf | 1138 | +0.61 | −1.0 | 20% | 7.28 | −1.05 | 476 | 6.2% | 3.3% | 1.73 | −0.11 |
| Tbase | 1340 | −0.07 | −1.0 | 18% | 4.48 | −1.07 | 111 | 4.8% | 1.7% | 0.93 | −0.01 |
| Ttt | 804 | −0.18 | −1.0 | 12% | 6.50 | −1.13 | 72 | 4.2% | 2.4% | 0.82 | −0.08 |
| Trsl | 601 | +0.23 | −1.0 | 20% | 5.66 | −1.10 | 99 | 5.0% | 1.5% | 1.26 | −0.09 |
| Tq | 415 | −0.07 | −1.0 | 19% | 4.32 | −1.08 | 47 | 4.6% | 2.7% | 0.92 | +0.07 |

Other entries, same stop/exit, strict 35%+ (never-leader in brackets): E5 PDH break T200 +0.75 (+0.39), Trs80 +1.09
(+0.14), Thalf +0.37 (+0.19); E6 honest U&R T200 +0.26 (−0.14), Thi63 +0.33 (−0.23), Tbase +0.14 (−0.15); E2 21EMA
reclaim +0.13 to +0.26 for T200/Trs70/Trs80/Thalf/Trsl/Ttt (never −0.09 to +0.11). Random-stock baselines (all liquid /
RS >= 90): E0 −0.08 / +0.02, E5 +0.26 / +0.45, E6 −0.06 / +0.05, E2 −0.07 / +0.13, E1 +1.28 / +1.36 (the artifact).

Stop / exit grid (`tables/r_grid.csv`, averaged over triggers, E0): day low no buffer + 50SMA +0.21; owner 0.1 ATR + 50SMA
+0.18 (+ 10-session time stop +0.18); 7% + 50SMA +0.18 (win 28%); 8% + 50SMA +0.16; prior-day low + 50SMA +0.12; 10-day
swing low + 50SMA +0.12 (win 34%, median −0.33). The 50SMA exit beats the 21EMA and chandelier for every stop — the trade
needs room for a base-building second wave. The **check run with stops >= 0.1 ATR** changes nothing material (the owner
stop is >= 0.1 ATR by definition; E0 T200 +0.45 → +0.45, Thalf +0.61 → +0.61). Stop-width table (`tables/stop_width.csv`):
E0 0.1–0.25 ATR +1.99R (n=346), 0.5–0.75 +0.77, 1.0–1.5 +0.14, 1.5–2.5 −0.12; E5 0.1–0.25 +3.22, 0.25–0.5 +1.14, 0.5–0.75
−0.03, >1 ATR negative: tight stops carry the R (owner rule 7: real, not a flaw), and they are where E5's intraday-order
optimism is largest.

**0.5%-risk portfolio sim** (`tables/portfolio.csv`; ours: 0.5% of equity per trade, gross exposure <= 100%, P&L at exit):
the tight owner stop makes positions large (0.5% / ~3% stop ≈ 15% of equity each), so the exposure cap skips 40–55% of
signals and the result depends on which tail trades were caught: T200 strict 1.37x over 10 years (3.5%/yr, max realized
DD −54%); first of T200/Trs80/Thalf in a QQQ-above-200 tape 2.33x (9.8%/yr, DD −48%); Trs80 never-leaders 0.88x. With
the 8% stop: 1.57–1.81x, DD −37 to −57%. Read: the summed R is large (70–105R per year across all signals) but a
one-signal-per-name, exposure-capped book catches it unevenly; it is a list to trade with judgment, not a system to run
blind.

## Checks: halves / years / tape (`tables/checks.csv`)

- E0 main: T200 +0.46 / +0.45 (halves), up tape +0.44 / down +0.48; Thalf +0.33 / +0.76, up +0.70 / down +0.16; Trs80
  +0.97 / +0.42, up +0.72 / down +0.14; Trs70 +0.44 / +0.10; Trsl −0.05 / +0.32; Thi63, Tbase, Ttt, Tq ≈ 0 or negative.
- Years (E0 main): positive mainly 2020 and 2025 (e.g. Trs80 2020 +2.44, 2025 +4.57; T200 2025 +2.97); 2021–2024 mostly
  −0.4 to −0.6. Second-wave odds are steady across years (2018-25: T200 0.19–0.48, Trs80 0.40–0.70) — the label works every year,
  the R comes in bursts.
- Tape: second-wave odds higher with QQQ above its 200SMA (Trs80 57% vs 46%, Trs70 49% vs 39%, Trsl 70% vs 60%; T200 and Thalf no difference). Bear-market lows (QQQ
  20%+ off its high at the stock's low) did NOT give more second waves at 35%+ depth (47.6% vs 47.7%), but did at 70%+
  depth (70% vs 53%).

## Ranking quality (family 7)

Feature scan (`an_pooled/features.csv`, 16,696 ex-leader events, all triggers pooled): 167 features have |AUC − 0.5| >= 0.04
with the same sign in both halves for `y_sw252`, 72 for `y_peak252`. Top for second wave: `ep_rsl_rec` 0.703
(0.690 / 0.710), `ep_rs_recovery` 0.693, `rs` 0.693, `ep_xs_qqq_since_low` 0.685, `rs_max21` 0.685, `pct_from_lo252` 0.671,
`ep_rally_off_low` 0.669. For the old peak: `ep_retrace_frac` 0.791 (0.752 / 0.801), `ep_rsl_vs_pk` 0.746; fewer sessions at
RS < 30 / < 50 and a shorter fall help (0.30–0.32 inverted). For 252-session excess vs QQQ (IC, both halves): QQQ return
since the stock's low +0.17, QQQ vs its 200SMA +0.12, theme strength (`lib_th_*`) +0.10–0.12, capitulation volume at the
low +0.10 (0.19 / 0.05); RS line recovering MORE than price −0.16 (a defensive bottom in a falling market lags the rebound).
For R (E0), extension matters most: further above the 50SMA / 21EMA at the trigger → lower R (IC −0.2 both halves).

**Walk-forward** (`wf_light.py` → `tables/wf_light.json`; LightGBM, 384 features, trained on all earlier years, tested
on each year 2019–2025, 13,369 ex-leader trigger events, labels censored):
- Second wave in 252 (`y_sw252`, base 42%): **AUC 0.694**, lift@10% 1.74, lift@20% 1.59; by year 0.60 (2019), 0.66,
  0.65, 0.66, 0.78, 0.80, 0.76 (2025) — it improves as the training set grows; up tape 0.70 / down tape 0.67.
  Calibration is right in the middle and over-confident at the top (top decile predicted 0.88, actual 0.74).
- Top vs bottom prediction quintile (ranked within year): 2x leg in 252 **22% vs 5%**, 252-session excess vs QQQ
  **+6.2% vs −10.7%**, still RS >= 90 at +126 **26% vs 4%**, MFE 252 +78% vs +35%.
- Managed R, top vs bottom quintile: E0 owner stop / 50SMA **+0.33R vs −0.17R** (all +0.23); E5 PDH break with the
  prior-day-low stop **+0.46 vs −0.16**; E2 21EMA reclaim **+0.64 vs −0.07**; E6 honest U&R +0.32 vs +0.01; E0 8% stop
  +0.35 vs −0.07. Median −1R in every bucket (tail game).
- Back above the old peak in 252 (`y_peak252`, base 47%): AUC 0.722 (0.56 → 0.84 by year), lift@10% 1.67.
- Most-used features: RS line recovery since the post-peak low, RS now / RS rank, listing age, prior run length and gain,
  RS recovery, beta, peak extension over the 200SMA, QQQ fall peak→low, fall speed (second wave); retrace share, % under
  the peak, days since half the decline was won back, RS line vs the peak, sessions at RS < 30 (old peak).
- Caveats (ours): several triggers of one episode are separate rows, and a 252-session label of a December event resolves
  in the test year, so the by-year AUC is a little optimistic; the shared analyzer's full run (`../code/analyze_events.py`;
  its feature scan is in `an_pooled/features.csv`) was stopped in its walk-forward step after ~25 min under CPU contention
  (load ~15 on 4 cores) to free the shared machine, so its points score and hill climb were not produced; rerun with
  `python3 -I ../code/analyze_events.py pooled.parquet an_pooled --labels y_sw252,y_peak252 --main-r
  E0_R_st_01atr_daylow_x_s50`. The grid in `tables/grid_hc.csv` (7,794 cells, n >= 80, halves shown) is
  the hill-climb read used above.

## Trader side (family 6, `tables/trader_side.json`)

Entries are available after every flag (E0 100%, E2 ~83%, E5 ~100% within 20 sessions). Buying the trigger close: a
false alarm (no second wave in 252) costs −0.47 to −0.74R on average (median −1R); a hit pays +2.4R (T200), +2.0R
(Thalf), +2.2R (Trs80), +1.2R (Trs70). Break-even second-wave rate: T200 16%, Thalf 23%, Trs80 25%, Trs70 29% — actual
rates 36–54%, so the flags clear it. The miss is the costly side: the second wave's R is far larger than a false alarm's.

## Named examples (`tables/episode_examples.csv`, `tables/examples.csv`; first-attempt trigger dates)

| name | peak → low (fall) | T200 | Trs80 | RS line 252 hi | 2nd wave (Tq) | note |
|---|---|---|---|---|---|---|
| NVDA | 2021-11-29 → 2022-10-14 (66%) | 2022-12-12 | 2023-01-27 | 2023-03-16 | 2023-03-31 | Trs80 + PDH break = +110R |
| NVDA | 2018-10-01 → 2018-12-24 (56%) | 2019-07-22 | 2019-10-25 | 2019-11-25 | 2019-11-25 | |
| AMD | 2021-11 → 2022-10-14 (65%) | 2023-02-01 | 2023-03-16 | 2023-05-23 | 2023-05-25 | 2024-25 again: 63% fall, Tq 2025-07-29 |
| META* | 2021-09-07 → 2022-11-03 (77%) | 2023-02-01 | 2023-02-02 | 2023-04-04 | 2023-04-27 | *never-leader by our rule (RS max 78 in 2021) |
| NFLX* | 2021-11-17 → 2022-05-11 (76%) | 2022-10-21 | 2022-10-26 | 2023-05-30 | 2023-05-18 | *broad ex-leader |
| SHOP | 2021-11 → 2022-10-11 (85%) | 2022-12-01 | 2023-01-25 | 2023-05-04 | 2023-05-04 | |
| CRWD | 2021-11 → 2023-01-06 (68%) | 2022-04-13 (failed) | 2023-09-08 | 2023-10-18 | 2023-10-09 | two failed attempts in 2022 |
| TSLA | 2021-11 → 2023-01-03 (74%) | 2022-02-28 (failed) | 2022-03-18 | 2024-11-11 | 2024-11-08 | 466 sessions low→wave |
| MU | 2018-05 → 2018-12-24 (54%) | 2019-03-21 | 2019-09-04 | 2019-09-09 | 2019-09-09 | 2024-25: no wave by our rule |
| ANF, UBER, NET, MSTR, TTD | 2021 peaks → 2022 lows | | | | 2023-05/07/11 | the 2022→23 cohort |
| ZM | 2020-10 → 2024-08 (90%) | 2021-06-28 | 2024-11-11 | — | — | failed for 4 years |
| PTON | 2021-01 → 2024-08 (98%) | 2021-06-24 | 2023-02-01 | 2024-10-31 | 2024-10-29 | "wave" at a 98% loss — 52-week-high artifact |
| DOCU, XYZ, NIO, SMCI (2024), DELL (2024), TSLA (2024) | | fired | fired | mostly no | — | failures / still open |
| ENPH, SNOW, MRNA | | | | | qualifying day BEFORE a lower low | false second waves |

## Coverage (family 8)

| family | measured | best result (strict ex-leaders, 35%+ unless noted) | flat? |
|---|---|---|---|
| 1 path | 2nd wave 126/252, old peak 252, new 252-high 60/120/250, half-back 126, +3/−1.5 ATR race, dd before wave | 2nd wave +7–12 pts vs never-leaders (matched); race ≈ 0.33–0.37 both groups | not flat (race flat) |
| 2 R through entries | E0/E1/E2/E5/E6 x 9 stops x 4 exits + BE + time stop; >= 0.1 ATR check; stop-width | E0 Thalf +0.61, T200 +0.45, Trs80 +0.56 vs never ≈ 0; tuned cell +2.10R n=546 both halves | not flat |
| 3 distribution | min/median/mean/max, skew, 5R+/10R+, 2x leg, MFE/MAE, top-5 share | 2x leg 15–20% vs 7–12%; median −1R; top 5 trades ≈ all the R | not flat |
| 4 time / opportunity | days to wave, return per day, excess vs QQQ / universe / leaders | mean xs QQQ +7 pts vs never; median xs QQQ −12 to −17% (both groups); vs leaders' median ≈ −4 to +1 | mixed: mean yes, median no |
| 5 leadership | RS >= 90/80 at +63/126/252, share of 252 at RS >= 90, RS line lead | RS >= 90 at +126: +4–13 pts vs never; RS line led price in 52% of waves (median 30 sessions) | not flat |
| 6 trader side | availability, false-alarm vs miss cost, break-even rate | break-even 16–29% vs actual 36–54% (T200/Thalf/Trs80/Trs70); Ttt/Trsl/Thi63/Tbase do not clear it | not flat |
| 7 ranking | AUC both halves, walk-forward LGBM by year, lift, calibration, by tape, grid hill climb | single features AUC 0.69–0.70 both halves; WF AUC 0.69 (0.60→0.80), lift@10 1.74; top-quintile R +0.33 vs −0.17 | not flat |
| 8 baselines | random liquid / RS >= 90 / RS < 50 stock-days through the same entries | E0 −0.08 / +0.02 / −0.12 | (reference) |

No family is flat, so there is no "no edge" claim anywhere. Weak spots: R by year (bursty), median excess vs QQQ.

## Gaps (not tested)

- Survivorship (dead names missing) — biases every comeback rate up, worst for 70%+ falls.
- Fundamentals / earnings (new product cycle, estimate revisions) — the real driver of NVDA 2023; not in the panel.
- Intraday order of fills (E5 with the day-low stop, E1) — daily bars cannot settle it; E6 / E0 / prior-low stops are the
  honest reads.
- Within-episode correlation: several triggers of one episode are separate rows; matched and walk-forward reads are by
  date, not de-duplicated by episode (the portfolio sim takes one per episode).
- Industry membership is today's Finviz map; theme features come from the repo library.
- Weekly-chart patterns (cup-with-handle second bases) were approximated by Tbase, not drawn.

## Surprises (confident)

1. **The shared E1 entry is inflated by ~+1.3R per trade** (random stock-days: E1 +1.28R vs honest close-fill E6 −0.06R,
   n≈4,000; same gap in every subgroup here). Any option that reads E1 should be re-read with E6. (Recommend fixing in
   `code/build_opt1.py`'s E1 or adding E6 next to it.)
2. **Former leaders are about twice as likely to double again** after the same comeback trigger in the same month (2x
   leg in 252: 14.8% vs 7.0% at the 200SMA reclaim, 17.3% vs 9.9% at RS 80; SE ~1.7 pts) and they hold most of the
   giant trades (50R+ trades on ~10k events per group: 16 vs 1 with the PDH break and prior-day-low stop, 12 vs 2 with
   the 8% stop, 19 vs 10 with the owner stop) — the "second-wave tail" is real and concentrated in ex-leaders.
3. **The typical second-wave candidate still lags QQQ over the next year** (median −12 to −17%, ex-leaders and
   never-leaders alike) while the mean is positive for ex-leaders: the whole edge is the tail, so these flags are for
   tight-stop, let-it-run trades, not for buy-and-hold baskets.

## Files

`build_opt4.py` (episodes, events, features, outcomes), `addon_e6.py` (honest U&R), `baseline_opt4.py`, `analyze_opt4.py`
(tables), `inspect_opt4.py`, `episodes_opt4.py`, `portfolio_opt4.py`; data `events.parquet`, `episodes.parquet`,
`lib.parquet`, `addon_e6.parquet`, `baseline*.parquet`, `pooled.parquet`; tables in `tables/`; analyzer output in
`an_pooled/` (features.csv, results.json, r_table.csv).
