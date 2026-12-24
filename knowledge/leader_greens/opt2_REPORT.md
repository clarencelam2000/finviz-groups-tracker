# Leader-greens option 2: early emergence (2026-12-24)

What a future RS leader looks like 1 to 3 months before it reaches the top of the RS ranks. Research only. Every
definition, threshold and tuning here is OURS unless it says owner. The owner's rules used: the U&R stop 0.1 ATR under
the entry day's low (main stop), the prior-day low as a stop option, and less than 0.5% risk per trade.

## Headline

1. **The flags find tomorrow's model-book leaders early, and the edge is real through entries.** Flag = the top 10% each
   week of a walk-forward model that predicts "becomes a leader (RS >= 90 and a 52-week closing high) within 63
   sessions and then runs 100%+ within a year". Flagged names bought on the first U&R of the prior-day low (owner stop,
   50SMA close exit) made **+1.66R a trade (n 16,166, win 29.5%, avg win +8.45R, avg loss -1.19R, 10R+ 5.5%, max 723R)**,
   against **+1.26R** for unflagged names in the same RS buckets and weeks (n 132,447). Both halves hold (2017-21 era
   +1.93 vs +1.42; 2022-26 +1.56 vs +1.20), and so do both tapes (QQQ above its 200SMA +1.74 vs +1.34, below +1.32 vs +0.94).
   The lift shows under every stop in the menu (1 ATR +0.60 vs +0.35, 7% +0.43 vs +0.16) and on every entry (prior-day-high
   break +0.51 vs +0.29). By year the flag is ahead in 4 of 7 (big in 2020 and 2025; 2022 by only 0.01R) and behind in 2021, 2023 and 2024.
2. **On model-book names it fires early.** In 57 episodes of 2x+ runs from 2020 to 2026 (NVDA, PLTR, MU, HOOD, DELL, HPE,
   ANF, CRWD, LITE and others), the flag fired before the first RS >= 90 day in 91% of them. It fired a median 64
   sessions early, and the price rose a median **+39.5%** from the first flag to that day. Examples: NVDA flagged
   2023-01-11 (19 sessions and +39% before RS 90); MU 2025-06-11 (68 sessions, +46%); PLTR 2023-02-16 (63, +21%); HOOD
   2023-08-17 (124, +33%); DELL 2023-05-30 (66, +44%); HPE 2025-11-24 (123, +78%).
3. **Beyond RS itself the gain is mainly in finding the BIG ones, not in finding who reaches RS 90.** To predict "reaches
   RS 90 / makes a leader high in 63 sessions", the RS rating alone is as good as 347 features at the top of the list:
   20 names a week, precision 47.7% for raw RS against 46.5% for the full model. To predict the 2x model-book leader,
   the full model doubles RS: 12.0% precision@20 against 7.0% for raw RS (8.0x the base rate against 3.5x), walk-forward
   AUC 0.83 against 0.66. Inside 5-point RS bins the AUC is still 0.80.
4. **Waiting for the rank: chasing the RS-90 day is about 0R, and a U&R after it is better per trade.** Buying the close
   of the first RS >= 90 day made +0.08R for flagged names and -0.09R for all names. The first U&R after that day made
   **+2.44R** a trade for flagged names, but with about a tenth of the trades of the early entry. In the names that got
   there, waiting gave up a median +19% (33 sessions).
5. **Surprise (high confidence on the shape): "will it reach RS 90" and "is it a good trade" pull different ways.** Short-term
   momentum (21-day return rank, RS rise, distance above the 50SMA) is the best predictor of reaching RS 90 inside a given
   RS level (AUC about 0.56). Its per-date IC with 126-session forward excess return is NEGATIVE (t about -3, positive in
   only 2 of 9 years): it predicts the RS formula, not returns. Volatility (ATR%) is the biggest "predictor" of reaching
   RS 90 and of 2x legs, but it is dispersion, not direction: median forward excess is flat across ATR% quintiles, the
   odds of -30% in 126 sessions are 6.5x higher in the top quintile, and E1 R is flat across quintiles (+1.29 to +1.40).

Survivorship (once): the panel is today's 2,308 radar names, so names that died are missing. Fills are at the close or at
the U&R level, with 0.02 ATR slippage per side. Results lean on that slippage charge for tight stops.

## Method (all ours unless marked)

- **Sample**: every 5th session from 2018-01-02 to 2026-12-18; liquid (50d $vol >= $20M, price >= $5); app RS rating 40-89;
  and RS < 90 on every one of the last 63 sessions (a fresh emergence; returning ex-leaders excluded). SPY and QQQ
  excluded. **248,996 stock-weeks, 1,861 tickers, 440 dates.** Decision at t's close; features use rows <= t.
- **Labels**: `lbl_rs90_63` reaches RS >= 90 within 63 sessions (11.7%); `lbl_leader63` RS >= 90 on a 252-session
  closing-high day within 63 (9.0%); `lbl_big` = leader63 plus a 100%+ rise (max high / close at t) within 252 (1.5%,
  the "model-book leader"); plus `lbl_2x252`, `lbl_big50`, `lbl_rs90_126`, `lbl_leader126`. Base rates by RS bucket:
  leader63 3.1% / 7.4% / 23.7% and big 0.9% / 1.5% / 3.0% for 40-59 / 60-74 / 75-89.
- **Continuous outcomes**: forward 21/63/126/252 returns; excess vs QQQ, vs the liquid-universe median and vs the median
  RS >= 90 name; MFE 252; new 52-week high in 20/60/120/250; +2/-1, +3/-1 and +3/-1.5 ATR races over 20 sessions; RS >= 90
  / >= 80 at +21/63/126; days to the first RS 90; early premium (return from t to that day); drawdown before it; RS
  persistence 63 sessions after it.
- **Features: 347** = 135 shared (`lg_features.read`, incl. VIX) + 47 own emergence features (RS acceleration, RS line new
  highs before price, first close above the 200SMA after a long stay below, base depth and length, 2-year and panel highs,
  volume expansion, earnings-gap proxies (1+ ATR gap up on 2x volume, gap held, follow-through), weekly tightness,
  trend template, pocket pivots, IPO age, cross-sectional return ranks, market-wide new-leader counts) + 11 group
  features (6 shared + 5 own: group RS change, % rising, % at 63-day highs, rank in group, group new RS-90 names) + 160
  repo library features. Definitions are in `feature_meta.json` / `lib_meta.json`.
- **Entries** (within 20 sessions after the flag): E1 U&R of the prior-day low (fill at the prior low) = main; E2 first
  close back above the 21EMA; E3 prior-day-high break (fill max(open, prior high)); E0 close at the flag (reference); E4
  close of the first RS >= 90 day (within 126); E5 first U&R after that day. R comes from the full menu: 9 stops x 4 exits
  plus breakeven-after-1R and a 10-session time stop. The simulator is a numba port of `lg_core.r_menu`, checked equal on
  258 random trades (`build_opt2.py --check`). Trades are deduplicated by (ticker, entry bar).
  Note: the prior-day-low stop is undefined for E1 (the fill is at the prior-day low), so it shows as n/a there.
- **Models**: LightGBM, walk-forward by year 2020-2026, training on earlier years with a horizon purge, 30k-row cap per
  fit (CPU was shared). Three feature sets: RS-only (RS, its changes, max/min, rank, 63-252d returns), all (the 160 with
  the largest RS-controlled edge plus RS-only), and all minus anything RS-like (|Spearman with RS| >= 0.5).
  Baseline: the raw RS rating. **Flags**: the per-date top 10% of a model's score, also the top 20 names per date, and
  the top 10% inside each (date, RS bucket).
- **Incremental tests beyond RS**: AUC inside RS buckets, AUC inside 5-point RS bins (weighted mean, "aucRS"), inside RS bin
  x ATR% quintile strata ("aucRSV", `feature_scan_rs_vol.csv`), model with vs without RS-type features, and precision@k
  against raw RS.

## Ranking quality (family 7), walk-forward 2020-2026, n about 200k

| target | ranker | AUC | AUC inside RS bins | precision@10 / @20 / @50 a week | lift@20 | top-decile rate |
|---|---|---|---|---|---|---|
| leader63 (base 11.6%) | raw RS rating | 0.767 | n/a | 55.1% / 47.7% / 36.6% | 5.4x | 32.5% |
| | RS-only model | 0.788 | 0.627 | 53.0 / 47.1 / 36.8 | 5.4x | 32.9% |
| | all features | 0.792 | 0.652 | 53.4 / 46.5 / 37.0 | 5.3x | 33.9% |
| | no RS-like | 0.762 | 0.625 | 47.1 / 42.4 / 34.7 | 4.7x | 31.5% |
| big (base 2.0%) | raw RS rating | 0.662 | n/a | 8.2 / 7.0 / 5.3 | 3.5x | 4.8% |
| | RS-only model | 0.735 | 0.692 | 9.5 / 8.6 / 7.3 | 5.8x | 6.8% |
| | all features | 0.830 | 0.804 | 14.0 / 12.0 / 9.2 | 8.0x | 8.6% |
| | no RS-like | 0.825 | 0.804 | 13.6 / 11.7 / 9.0 | 7.4x | 8.6% |

- By year (leader63, all features) AUC runs 0.72 to 0.85 and p@20 0.35 to 0.68; it rises over time. The RS-only model is
  within about ±0.03 every year. The big model holds in both tapes (AUC 0.83 up, 0.83 down; p@20 13.2% up, 7.2% down).
- Calibration (big, all features): the top decile is predicted 7.7% and comes in at 7.7%. The lower deciles are
  under-predicted (actual about 2-3x the prediction) because the walk-forward training years had lower base rates.
- IC per date of the model score against forward excess: leader63 models about 0 (t -0.5 to -1.6); big all +0.022
  (t 2.1), big no-RS +0.035 (t 3.3); against MFE 252, +0.23 (t 29).
- Transparent points score (8 features picked on one half, signs from that half, tested on the other): big AUC 0.77
  (h1 to h2) and 0.87 (h2 to h1), p@20 9.6% and 8.3% (6.5x and 7.6x). Top-decile E1 R +1.42 vs +1.22 for the rest, and
  +1.52 vs +1.46.
- Feature scan: 79 / 156 / 85 features keep an RS-controlled AUC edge of 0.03+ with the same sign in both halves, for
  leader63 / big / rs90_63. Top by RS-controlled AUC for leader63: 63-day realised vol 0.634, ATR% 0.629, ADR 0.629,
  40-day leg size 0.622, 60-day bursts 0.619, 63-day base depth 0.611. Lower is better for: lowest RS in 126 sessions
  0.400 (came from far down), RS-line drawdown 0.411. For big, vol63 reaches 0.835.

## Through entries in R (family 2): main read, full EV notes

Flag = top 10% a week of the all-feature big model; control = unflagged names, same RS buckets and dates. Owner stop
(0.1 ATR under the entry-day low), 50SMA close exit, 0.02 ATR slippage per side, deduplicated trades.

| entry | group | n | mean R | median | win | avg win | avg loss | 5R+ | 10R+ | max | PF | 2017-21 / 2022-26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 U&R prior-day low | flagged | 16,166 | **+1.66** | -1.00 | 29.5% | +8.45 | -1.19 | 9.4% | 5.5% | 723 | 2.97 | +1.93 / +1.56 |
| | control | 132,447 | +1.26 | -1.00 | 32.4% | +6.37 | -1.19 | 9.0% | 4.9% | 656 | 2.57 | +1.42 / +1.20 |
| E1, top 20 names a week | flagged | 5,682 | **+1.82** | -1.00 | 27.9% | +9.55 | -1.17 | 9.2% | 5.6% | 723 | 3.15 | +2.06 / +1.72 |
| E3 prior-day-high break | flagged | 19,419 | +0.51 | -1.00 | 20.7% | +6.53 | -1.07 | 6.0% | 3.5% | 276 | 1.60 | +0.73 / +0.43 |
| | control | 171,836 | +0.29 | -1.00 | 22.4% | +4.91 | -1.05 | 5.4% | 2.9% | 290 | 1.35 | +0.38 / +0.25 |
| E2 21EMA reclaim | flagged | 7,714 | +0.16 | -1.00 | 23.7% | +3.53 | -0.90 | 4.6% | 2.1% | 230 | 1.23 | +0.34 / +0.09 |
| | control | 57,539 | +0.03 | -1.00 | 24.9% | +2.77 | -0.88 | 4.0% | 1.6% | 134 | 1.04 | +0.16 / -0.02 |
| E0 close at the flag | flagged | 19,837 | +0.18 | -1.00 | 19.0% | +5.77 | -1.13 | 4.6% | 2.6% | 587 | 1.20 | +0.39 / +0.11 |
| | control | 176,608 | -0.06 | -1.00 | 20.5% | +4.04 | -1.12 | 4.2% | 2.0% | 191 | 0.93 | +0.03 / -0.09 |

- **RS-only flag vs full flag on the same entry (E1)**: RS-only top decile +1.41R, all-feature +1.66R, no-RS-like +1.72R.
  Names the full model flags and RS-only does not: **+1.76R** (n 9,124; leader63 18.7%, big 6.9%). Names RS-only flags
  and the full model does not: +1.31R (n 9,311; big 3.4%).
- **Inside RS buckets** (top 10% per date and bucket, vs the rest of that bucket): 75-89 **+1.83 vs +1.20** (RS-only
  flag +1.48); 60-74 +1.53 vs +1.34 (RS-only +1.32); 40-59 +1.53 vs +1.24 (RS-only +1.44).
- **Stop menu (E1, flagged vs control, 50SMA exit)**: day low +2.79 vs +2.41; owner stop +1.66 vs +1.26; swing-10 low +0.70
  vs +0.50; 1 ATR +0.60 vs +0.35; 1.5 ATR +0.46 vs +0.24; 2 ATR +0.36 vs +0.18; 7% +0.43 vs +0.16; 8% +0.39 vs +0.14.
  The 3-ATR chandelier gives +1.56 vs +1.30, the 21EMA exit +1.32 vs +1.19, a 60-session time exit +1.64 vs +1.44, and
  breakeven after 1R +1.55 vs +1.26.
- **Stop width (flagged, owner stop)**: 0.1-0.25 ATR +2.17R (n 6,554); 0.25-0.5 +1.61 (6,438); 0.5-1 +0.68 (2,911); 1+
  +0.75 (263). The control's same bins are +2.04 / +0.88 / +0.40 / +0.15. The owner stop is never under 0.1 ATR (it
  sits 0.1 ATR under the day's low), so the ">= 0.1 ATR" check run equals the main run. Median stop 0.29 ATR (about
  1.2% of price).
- **How trades end (flagged, main)**: 65% at the stop (mean -1.26R, median hold 2 sessions) and 35% on a 50SMA close
  (mean +7.14R). Median hold is 2 sessions overall; 10R+ winners are held a median 64 sessions.
- **By year, flagged vs control, E1 main**: 2020 +3.34 / +1.86; 2021 +0.65 / +1.03; 2022 +0.58 / +0.57; 2023 +1.00 / +1.60;
  2024 +1.28 / +1.46; 2025 +3.68 / +1.58; 2026 +0.73 / +0.60. Both groups are positive every year. The flag earns its
  keep in speculative, high-beta years.
- **Portfolio sim at 0.5% risk, max 20 open (ours)**: not informative. These are thousands of 2-day probe trades
  compounded at a fixed fraction, so the absolute numbers explode. A random same-size draw of control trades came out
  higher (mean CAGR above the flag's in 5 draws; drawdowns about -55% both). I'd read nothing from it either way. A
  proper sim needs a per-day cap on new entries and a rule for which flagged name to take, which I did not build.

## Other families

- **Path (1)**: flagged names are further from their highs. A new 52-week high within 20 sessions: 24.8% vs 33.7% for
  control; within 250: 71% vs 77%. The +2/-1 ATR race is flat (34.7% vs 35.8%). So the flag is not a near-term
  breakout signal. It is a "big leg later" signal.
- **Distribution (3)**: MFE 252 mean 63% vs 32%, median 40% vs 23%. Odds of a 2x leg within 252: 18.7% vs 3.8%. Forward
  126 median +4.1% vs +4.3% (the same): both tails are wider. Worst drawdown before the first RS 90 day for flagged names
  that got there: median -6.5%.
- **Time / opportunity (4)**: excess over the liquid-universe median at 126 sessions +6.8 vs +1.8 points (mean); over the
  median RS >= 90 name ("next-best leader") +5.4 vs +0.5; over QQQ +0.7 vs -4.3; return per day held, 126 sessions,
  0.087% vs 0.047%.
- **Leadership (5)**: reaches RS 90 within 63: 30.7% vs 7.7%; RS >= 80 at +126: 29% vs 14%. Of flagged names that reach
  RS 90, 33.6% are still >= 90 63 sessions later (control 18%). For every name that touches RS 90, only 22% hold it
  63 sessions later.
- **Trader side (6)**: E1 (U&R within 20 sessions) exists for 99% of flags. Cost of waiting: in names that got there,
  the median move from the flag to the first RS 90 day is +19% (flagged), +29% from the 40-59 bucket, +11% from 75-89.
  Buying the close of the RS-90 day = about 0R (E4: flagged +0.08R, n 1,521; all -0.09R, n 2,603). The first U&R after
  it (E5) = +2.44R flagged (n 1,514, win 20.6%, avg win +16.5R, 10R+ 7.3%), +1.88R for all names, under 1 ATR stops
  +0.78R. A false alarm costs about -1.2R (the median trade is a -1R stop-out). A missed winner averages +8.5R (flagged
  avg win).

## Simple rules (hill climb, train one half, test the other; thresholds ours)

- Big (base 1.3% / 1.7%): `ATR% >= 4.2 AND close >= 17.7% above the 100SMA AND < 9 new 52-week closing highs in the last
  63`: train 14.8% (n 1,540), test **14.0%** (n 2,521), about 9x. A fast, volatile name well above its 100SMA that has
  not yet been making new highs.
- Leader63 (base 9.3% / 8.8%): `RS >= 81 AND 21-day return in the universe's top 11% AND 42-day return >= 14%`: train
  48.9%, test **47.8%** (n 3,299), about 5.4x.
- E1 R (base +1.46 / +1.25): `60-day correlation with QQQ >= 0.77 AND 21-day return >= 9% AND < 136 of the last 252 closes
  under the 200SMA`: train +4.28R (n 1,050), test **+4.01R** (n 1,202). Checked over all years (`rule_check.json`): +3.33R
  vs +1.29R for the rest (n 3,266, 731 tickers, 10R+ 10.1%). Positive in 6 of 9 years (negative in 2021, 2022, 2026).
  The rule beats the rest under the 1 ATR stop (+1.53 vs +0.36), 7% (+0.96 vs +0.17) and the chandelier (+2.77 vs +1.40).
  Correlation alone (>= 0.75): +2.16R vs +1.29, positive in all 9 years, ahead of the rest in 7 of 9.

## Coverage table (rule 8)

| family | what was measured | best result | flat? |
|---|---|---|---|
| 1 path | new high 20/60/120/250, ATR races | flag lowers 20-day new-high odds (24.8% vs 33.7%); races flat | flat / slightly negative short-term |
| 2 R through entries | 6 entries x 9 stops x 4 exits + BE + time stop; flag vs same-bucket control; RS-only vs full; by bucket, half, year, tape, stop width | E1 +1.66 vs +1.26R; top-20 +1.82; in the 75-89 bucket +1.83 vs +1.20; correlation rule +3.3R | **not flat** |
| 3 distribution | MFE, 2x odds, fwd median, drawdown before | 2x odds 18.7% vs 3.8%; median fwd the same | not flat (tails) |
| 4 time / opportunity | excess vs QQQ / universe / next-best leader, return per day, date IC | +6.8 pts vs universe at 126; big model IC +0.02 to +0.035 | weakly not flat |
| 5 leadership | reach RS 90, RS at +21/63/126, persistence after 90 | 30.7% vs 7.7%; persistence 34% vs 18% | **not flat** |
| 6 trader side | entries available, cost of waiting (E4/E5 vs E1), early premium, false alarm vs miss | RS-90-day close about 0R; U&R after +2.44R; early premium +19% | not flat |
| 7 ranking | AUC, AUC inside RS bins and RS x vol, p@10/20/50, lift vs raw RS, calibration, year, tape, points score | big: p@20 12.0% vs 7.0% raw RS, AUC 0.83 (0.80 inside RS); leader63: no gain over raw RS | not flat (big); flat beyond RS (leader63 top-k) |
| 8 rule | every family checked | | |

## Gaps (not tested or not testable here)

- SNDK has RS only from 2026-02-17 (RS needs 252 closes after the 2025 spin-off), so its 2025 run can't be scored. The
  same holds for any IPO in its first year. That is a real blind spot for model-book IPO leaders.
- APP and PLTR 2024 and HOOD 2025 are not emergences in this design: they were already at RS >= 90 within the prior 63
  sessions (APP spent 99% of mid-2023 to 2024 at RS >= 90). They belong to option 1, the returning or ongoing leader.
  Their earlier emergences (NVDA 2023-01, PLTR 2023-02, HOOD 2023-08, APP 2023-05) are covered above.
- No fundamentals (EPS / sales acceleration, the O'Neil C and A), no market cap, no institutional ownership. Earnings
  were proxied only by 1+ ATR gaps on 2x volume.
- No real portfolio sim (see above). Industry and theme membership is today's (Finviz).
- Models are capped at 30k training rows and 160 features for CPU. A bigger fit may add a little.
- The flag is broad: a weekly top decile is about 45 names. Top-20 a week is the tighter list (+1.82R, p@20 12% for big).

## Surprises (up to 3, high confidence)

1. **The RS-90 crossing day is the worst time to buy, at the close.** About 0R (n 2,603) against +1.26R for a random U&R
   in the same pool. A U&R after it is +1.9 to +2.4R. Wait for the first pullback-and-reclaim after the rank day; don't
   buy the rank day.
2. **What predicts the rank does not predict the return.** Short-term momentum features lift the odds of reaching RS 90
   inside every RS level, but have negative forward-excess IC (positive in only 2 of 9 years). What does carry forward
   excess, per-date IC, in 7-9 of 9 years: the stock's industry being on the app's list (t 12.5, 9 of 9), the RS line
   holding up better than price from its 52-week high (t 9.5), and peers in the group already at RS >= 90 (t 7.7). Group
   strength is the forward-return tell, more than the stock's own sprint.
3. **Emerging names that move with QQQ trade better, though they are less likely to reach RS 90.** 60-day correlation with
   QQQ >= 0.75 lowers the odds of reaching RS 90 (AUC 0.43) but gives +2.16R vs +1.29R per E1 trade, positive in every
   year and ahead in 7 of 9, under every stop. One caveat on what it may be: high correlation clusters after market-wide
   selloffs, so part of this is buying emergences on the market's rebound.

## Files (all in /mnt/project-files/leader-greens/opt2/)

`build_opt2.py` (events, features, outcomes, R), `fastsim.py` (numba R menu), `analyze_opt2.py` (scan, walk-forward,
flags, R, wait cost, points, hill climb, model book, portfolio), `extra_opt2.py` (volatility quintiles, RS x vol
controlled AUC, early premium by bucket), `ic_followup.py`, `rule_check.py`. Outputs: `events.parquet`, `lib.parquet`,
`feature_scan.csv`, `feature_scan_rs_vol.csv`, `wf.json`, `results.json`, `r_compare.csv` (every entry x stop x exit x
flag), `wait_cost.csv`, `hill_climb.json`, `modelbook.csv`, `vol_quintiles.csv`, `ic_followup*.csv`, `rule_check.json`,
`extra.json`, `preds.parquet`.

Rerun:
```
pip install numba
python3 -I /mnt/project-files/leader-greens/opt2/build_opt2.py      # ~3 min (+ --check to verify the simulator)
python3 -I /mnt/project-files/leader-greens/opt2/analyze_opt2.py    # ~15-25 min on a shared box; --refit / --rescan to redo cached steps
python3 -I /mnt/project-files/leader-greens/opt2/extra_opt2.py
python3 -I /mnt/project-files/leader-greens/opt2/ic_followup.py
python3 -I /mnt/project-files/leader-greens/opt2/rule_check.py
```
Who ran it: a Claude Opus 5.5 subagent, 2026-12-24.
