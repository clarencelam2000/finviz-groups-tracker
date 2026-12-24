# Feature library: every feature we test on trades

> Owner ask, 2026-12-23: "keep a long running features list and each session that does studies can work off it and keep
> adding to it - sometimes I feel like we don't test or evaluate enough features."

**Every study that compares trades runs this whole list, then adds to it.** Definitions live in one place,
`scripts/feature_library.py`; results in `knowledge/features/results.csv` (one row per feature, trade set and exit).
The table below is redrawn from both.

## How to use it in a study

1. **Run the list on your trades.** Add your trade set to `pick_sets()` in `scripts/analyze_feature_split.py`, then
   `read` and `report --log`. About 2 minutes for all features.
2. **Add at least three features** the list doesn't have: one `yield name, "plain definition", value` line in the right
   family. Take them from *Ideas* below, or from what the winners' charts show. Move a used idea out of the list.
3. **Read it with these rules.**
   - Luck counts across ALL features tried. With this many, about 8 per set look good (own luck <= 5%) by chance alone.
   - A feature is found on one trade set and must hold on trades it wasn't found on.
   - Blind test: picked on earlier years only.
   - Shuffles must outnumber features by 50 to 1 or more, or nothing can reach 5%.
4. **No hindsight.** A test recomputes every feature with later bars cut off. It can't catch data that was rewritten
   afterwards, which is what happened with price (next section).

## Traps already hit

- **Share price from Yahoo is hindsight.** Old prices are divided by later splits, so a stock that soared and split looks
  cheap years before. Off-list reclaims that split later made +0.71R against +0.16R for the rest. The library undoes the splits.
  **Older studies used the adjusted price:** `rs-winners-losers-features-2026-12.md` ("Price < $17.6: +2.50R") and the hill climb
  in `rested-leg-features-2026-12.md` ("price <= $16.41"). Don't quote those price results. Dollar volume, ATR and % moves are unaffected.
- **Compare with the same day's other trades** before a feature becomes a way to pick between tonight's names. `corr60`, and `ind_first` on
  off-list reclaims, looked good over all days and lost it there.
- **Groups are today's members** and the universe is today's listed stocks: group readings lean kind.

## What has held up so far

| Feature | Where | Result | Not yet |
|---|---|---|---|
| Moves with SPY (`corr60`) | Top 30, every entry tried | Closest fifth +1.40R, least-linked −0.38R on 21EMA U&Rs | Nothing on off-list stocks or ranks 31-50; Top 30 gap inside luck against the same day's others |
| **#1 RS in its own industry** (`ind_first`) | Top 30 entries and off-list 21EMA U&Rs, also against the same day's others | Top 30 21EMA U&R +0.91 vs −0.17R; off-list reclaims +0.42 vs +0.11R | Off-list reclaims and ranks 31-50, against the same day's others |
| #1 in its industry **and top 10 by RS** | Top 30, three entries | +1.27R vs −0.38R for top 10 but not #1 (21EMA U&R) | Fresh trades |
| Quiet last week (`w_vol10`), volume in up weeks (`w_updown_vol10`) | Off-list stocks | Quietest fifth +0.90 vs +0.25R; most up-week volume +1.11 vs +0.23R | Reversed or flat on some Top 30 sets |
| QQQ stretched (`qqq_rsi`, `qqq_ext21`) | Both Top 30 sets | Most stretched fifth loses, −0.18 to −0.51R | Weak on off-list stocks |

Sources: `winners-losers-2026-12.md`, `rank-volume-study-2026-12.md`. Earlier feature studies: `rs-winners-losers-features-2026-12.md` (Top 20),
`rested-leg-features-2026-12.md`, `app-feature-inventory.md` (everything the app shows).

## Ideas, not tested yet

Add freely; one line each. "Needs" = data we don't have over 10 years.

| Idea | Why it might matter | Needs |
|---|---|---|
| Days to / since earnings; size of the last earnings gap | Fresh earnings gaps drift; a report soon is a coin flip | Dated earnings history |
| Sales and EPS growth, acceleration | O'Neil's first filter | Point-in-time fundamentals |
| Market cap, float, short interest | Small floats move further | Point-in-time share counts |
| Holds the VWAP anchored at the leg's low / the last earnings gap | Where the average buyer sits; the chart draws it | - |
| Sits on a gap zone or an RMVP coil | Already drawn on the chart; confluence of levels | - |
| How the stock's own last 3 undercuts did | Some names respect the 21EMA, some don't | - |
| Volume on the undercut's low vs the reclaim | Sellers done? | 5-minute bars (since 2026-09-11) |
| Time of day of the low; share of the day's volume in the last hour | Late buying | 30- and 5-minute bars |
| RS vs its own theme, not only vs SPY | Leader inside the theme | - |
| Number of industry peers also reclaiming that day | Group move or one stock | - |
| Correlation with its industry basket | The corr60 idea, one level down | - |
| VIX level and change; new highs minus lows trend; put/call | Fear at the entry | VIX is on Yahoo |
| Interest rates, dollar, oil over 20 sessions | What the group really trades on | On Yahoo |
| Options: implied move, skew | Expected move at the entry | Paid history |

## The list

Gap = R/trade with the app's exits, top fifth of the feature minus bottom fifth. "Own luck" ignores how many features were
tried; treat a single 1-5% as nothing. Sets: `off` and `rec` off-list reclaims, `on` Top 30 reclaims, `uar21` and `u21` Top 30 21EMA U&Rs, `uar` other Top 30 U&Rs, `pdh` Top 30
prior-day-high breaks, `off21` off-list 21EMA U&Rs. (`rec`, `u21`: ranked as the app ranks.)

<!-- table:start -->

### Strength (19)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `rs` | RS rating, 1-99 | 3 | on +0.42 (5.7%) | yes |
| `rs_chg5` | RS rating now minus 5 sessions ago | 3 | on +0.17 (31.1%) | no |
| `rs_chg20` | RS rating now minus 20 sessions ago | 3 | uar21 +0.64 (11.1%) | no |
| `rs_max60` | Highest RS rating in 60 sessions | 3 | uar21 +0.24 (56.2%) | yes |
| `ret5` | 1-week return, % | 3 | uar21 -1.47 (0.1%) | yes |
| `ret21` | 1-month return, % | 3 | uar21 +0.81 (8.6%) | yes |
| `ret63` | 3-month return, % | 3 | on +0.44 (15.8%) | no |
| `ret126` | 6-month return, % | 3 | on +0.32 (28.9%) | no |
| `ret252` | 12-month return, % | 3 | off +0.40 (3.3%) | no |
| `ret_12_1` | 12-month return leaving out the last month, % | 3 | off +0.15 (41.2%) | no |
| `accel` | 1-month return minus a third of the 3-month return | 3 | off +0.18 (34.2%) | yes |
| `m40` | Close / 40-day average (Stockbee momentum) | 3 | uar21 +0.93 (4.2%) | yes |
| `rsl_off` | RS line vs SPY, % below its 252-session high | 3 | off -0.18 (32.7%) | no |
| `rsl_slope20` | RS line vs SPY, % change over 20 sessions | 3 | off +0.39 (2.6%) | yes |
| `rsl_above21` | RS line above its own 21EMA (1/0) | 3 | on +0.39 (5.4%) | yes |
| `beta60` | Beta to SPY over 60 sessions | 3 | uar21 +1.19 (1.9%) | yes |
| `corr60` | Correlation with SPY over 60 sessions | 3 | uar21 +1.78 (0.0%) | yes |
| `rs_downdays` | Mean daily gain over SPY on SPY's down days, last 40 sessions, % | 3 | on -0.23 (43.8%) | no |
| `up_share60` | Share of the last 60 sessions that closed up | 3 | off -0.51 (0.1%) | no |

### Trend (18)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `ext_e9` | Close above the 9EMA, ATR | 3 | on -0.31 (26.8%) | yes |
| `slope_e9` | 9EMA change over 5 sessions, ATR | 3 | uar21 -0.94 (4.5%) | no |
| `ext_e21` | Close above the 21EMA, ATR | 3 | uar21 -0.58 (20.5%) | no |
| `slope_e21` | 21EMA change over 5 sessions, ATR | 3 | on +0.30 (30.9%) | no |
| `ext_s50` | Close above the 50-day, ATR | 3 | off +0.19 (33.8%) | no |
| `slope_s50` | 50-day change over 10 sessions, ATR | 3 | off -0.12 (54.1%) | no |
| `ext_s200` | Close above the 200-day, ATR | 3 | off -0.30 (12.6%) | no |
| `slope_s200` | 200-day change over 20 sessions, ATR | 3 | uar21 -0.62 (19.9%) | yes |
| `e9_e21` | 9EMA above the 21EMA, ATR | 3 | uar21 +0.67 (13.8%) | yes |
| `e21_s50` | 21EMA above the 50-day, ATR | 3 | off +0.15 (45.7%) | no |
| `s50_s200` | 50-day above the 200-day, % | 3 | off -0.40 (4.0%) | no |
| `tt_met` | Trend template checks passed, 0-8 | 3 | on -0.71 (12.8%) | no |
| `off_high` | % below the 52-week closing high | 3 | uar21 -0.35 (45.6%) | no |
| `since_high` | Sessions since a 52-week closing high | 3 | off +0.34 (5.4%) | yes |
| `above50_run` | Sessions in a row above the 50-day | 3 | on +0.26 (36.1%) | no |
| `above200_run` | Sessions in a row above the 200-day | 3 | on -0.39 (18.5%) | no |
| `off_low` | % above the 52-week closing low | 3 | off +0.35 (7.6%) | no |
| `age` | Sessions since the stock's first bar (10-year data) | 3 | on +0.11 (73.3%) | yes |

### Volatility (24)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `atr_pct` | ATR, % of price | 3 | uar21 +0.91 (6.3%) | yes |
| `atr_ratio50` | ATR % vs its own 50-session average | 3 | uar21 +0.67 (21.5%) | no |
| `contr5_20` | Average true range, last 5 sessions / last 20 | 3 | uar21 +0.24 (61.7%) | yes |
| `range3` | 3-session high-low range, ATR | 3 | off +0.22 (22.5%) | yes |
| `range5` | 5-session high-low range, ATR | 3 | off -0.13 (48.0%) | no |
| `range10` | 10-session high-low range, ATR | 3 | off +0.14 (44.2%) | yes |
| `range20` | 20-session high-low range, ATR | 3 | uar21 +0.90 (5.5%) | no |
| `bbw_pct` | Bollinger width, rank within its last 120 sessions (0-1) | 3 | uar21 +0.27 (58.8%) | yes |
| `nr7` | Prior day had the narrowest range of 7 (1/0) | 3 | on +0.53 (2.9%) | no |
| `inside` | Prior day was an inside day (1/0) | 3 | uar21 +0.36 (37.6%) | no |
| `close_tight3` | Spread of the last 3 closes, ATR | 3 | off +0.22 (20.5%) | no |
| `chop14` | Choppiness Index, 14 sessions | 3 | off -0.20 (22.2%) | no |
| `line_slope` | Slope of a 20-session trend line, ATR a day | 3 | uar21 +0.30 (52.4%) | no |
| `line_dev` | Scatter of closes around that line, ATR | 3 | off +0.10 (55.4%) | yes |
| `tr_cv` | Unevenness of daily ranges, 20 sessions | 3 | on -0.55 (5.1%) | no |
| `big_bar` | Largest daily range of 20 sessions, ATR | 3 | on -0.46 (9.6%) | no |
| `gappiness` | Average overnight gap size, ATR | 3 | on -0.09 (74.7%) | no |
| `ema_cross40` | Times it crossed the 21EMA in 40 sessions | 3 | uar21 -0.39 (32.8%) | no |
| `above10_share` | Share of 20 closes above the 10EMA | 3 | uar21 +0.85 (3.9%) | yes |
| `ll_breaks` | Share of 20 sessions that broke a 5-day low | 3 | off -0.13 (40.2%) | no |
| `pullback_atr` | Deepest pullback in 40 sessions, ATR | 3 | uar21 +0.31 (51.8%) | no |
| `down_up_range` | Range on down days / up days, 20 sessions | 3 | off -0.32 (5.1%) | no |
| `down_up_vol` | Volume on down days / up days, 20 sessions | 3 | off -0.41 (1.4%) | yes |
| `orderly` | Orderliness score, 0-1 (radar_measures) | 3 | on +0.41 (14.5%) | no |

### Volume (13)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `dvol` | 20-session average dollar volume, $M | 3 | off -0.21 (21.0%) | no |
| `dvol_rank` | Dollar volume against all stocks that day, 0 to 1 (1 = most traded) | 5 | off21 -1.26 (0.8%) | no |
| `dvol_growth` | Dollar volume, 20 sessions / 120 sessions | 3 | off -0.13 (48.5%) | no |
| `price` | Share price on the screen that day, $ (later splits undone) | 3 | off -0.47 (0.7%) | yes |
| `vdry3` | 3-day volume / 50-day average | 3 | on -0.40 (16.4%) | yes |
| `vol10_50` | 10-day volume / 50-day average | 3 | off -0.33 (6.9%) | no |
| `rvol_prior` | Prior day's volume / 50-day average | 3 | off -0.15 (38.1%) | no |
| `distribution25` | Distribution days (down on higher volume) in 25 sessions | 3 | uar21 -0.62 (7.0%) | no |
| `accumulation25` | Up days on higher volume in 25 sessions | 3 | off +0.06 (67.7%) | yes |
| `clv5` | Where the last 5 closes sat in their ranges, -1 to +1 | 3 | on -0.50 (7.9%) | yes |
| `clv20` | Same over 20 sessions | 3 | off +0.04 (83.2%) | no |
| `money_flow20` | Chaikin money flow, 20 sessions | 3 | on +0.13 (66.5%) | no |
| `bigvol_up` | The heaviest day of the last 40 closed up (1/0) | 3 | uar21 +0.68 (2.9%) | yes |

### Pullback (18)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `depth20` | Prior close below the 20-session high, ATR | 3 | uar21 +0.63 (17.9%) | yes |
| `low_depth10` | 10-session low below the 40-session high, ATR | 3 | uar21 -0.66 (16.3%) | yes |
| `since_hi20` | Sessions since the 20-session high | 3 | off -0.11 (49.5%) | no |
| `since_hi60` | Sessions since the 60-session high | 3 | off +0.19 (26.9%) | no |
| `down_days10` | Down closes in the last 10 sessions | 3 | off +0.16 (21.7%) | no |
| `down_run` | Down closes in a row | 3 | on +0.20 (41.3%) | yes |
| `rsi14` | RSI(14) | 3 | uar21 -0.28 (54.4%) | no |
| `rsi2` | RSI(2) | 3 | on -0.51 (6.2%) | yes |
| `leg40` | 40-session high / low | 3 | off +0.39 (3.7%) | yes |
| `leg_retraced` | Share of the 40-session range given back at the 10-session low | 3 | uar21 -0.70 (14.8%) | yes |
| `low10_vs50` | 10-session low above the 50-day, ATR | 3 | uar21 +0.63 (17.6%) | no |
| `worst_day10` | Worst one-day drop in 10 sessions, ATR | 3 | uar21 -0.38 (42.2%) | yes |
| `spike40` | Largest one-day gain in 40 sessions, ATR | 3 | uar21 -0.44 (35.6%) | no |
| `gaps_up60` | Up gaps of 0.5 ATR or more left open that day, 60 sessions | 3 | uar21 -0.33 (29.4%) | yes |
| `gaps_dn60` | Down gaps of 0.5 ATR or more left open that day, 60 sessions | 3 | off +0.20 (17.5%) | no |
| `bursts60` | Days up 4%+ on higher volume in 60 sessions | 3 | on +0.69 (1.3%) | yes |
| `higher_low` | 10-session low above the 10 sessions before it (1/0) | 3 | on +0.38 (9.0%) | yes |
| `tests50` | Days whose low came within 0.25 ATR of the 50-day, 40 sessions | 3 | off +0.16 (29.8%) | no |

### Entry day (18)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `d_change` | Entry day's change, ATR | 3 | uar21 +0.59 (20.8%) | yes |
| `d_gap` | Entry day's opening gap, ATR | 3 | uar21 +0.40 (38.6%) | no |
| `d_range` | Entry day's range, ATR | 3 | off +0.22 (20.4%) | no |
| `d_close_pos` | Where it closed in the day's range, 0-1 | 3 | uar21 +0.73 (10.7%) | no |
| `d_body` | Close minus open, ATR | 3 | off +0.29 (8.8%) | yes |
| `d_rvol` | Entry day's volume / 50-day average | 3 | uar21 +0.24 (59.0%) | yes |
| `d_vol_vs_prior` | Entry day's volume / the day before's | 3 | off +0.29 (8.2%) | yes |
| `d_over_pdh` | Closed over the prior day's high (1/0) | 3 | off +0.20 (7.1%) | no |
| `d_over_hi5` | Closed over the 5-day high (1/0) | 3 | uar21 +0.11 (23.1%) | yes |
| `d_under_pdl` | Went under the prior day's low (1/0) | 3 | uar21 -0.52 (8.0%) | no |
| `d_vs_spy` | Entry day's % change minus SPY's | 3 | off +0.31 (7.5%) | yes |
| `d_mas_above` | Averages it closed above (9, 21, 50, 200) | 3 | off +0.21 (9.2%) | no |
| `d_mas_won` | Averages it closed above that it was under the day before | 3 | on -0.24 (25.5%) | no |
| `d_ext21` | Entry close above the 21EMA, ATR | 3 | off +0.29 (12.4%) | yes |
| `d_ext50` | Entry close above the 50-day, ATR | 3 | off +0.14 (47.9%) | yes |
| `d_spy` | SPY's change that day, % | 3 | uar21 +1.36 (0.3%) | no |
| `d_breadth` | Share of all stocks up that day | 3 | uar21 +0.89 (5.7%) | yes |
| `d_weekday` | Day of the week, Monday 0 | 3 | uar21 +0.60 (7.1%) | no |

### Group (21)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `ind_ret20` | Industry's 20-session return, % | 3 | uar21 -1.08 (4.2%) | no |
| `ind_rank20` | Industry's rank by that return, 1 = best | 3 | uar21 -1.11 (2.1%) | no |
| `ind_p21` | Industry: % of stocks above the 21EMA | 3 | off -0.23 (33.6%) | yes |
| `ind_p21_chg10` | Industry: change in that share over 10 sessions | 3 | off -0.18 (40.2%) | yes |
| `ind_p50` | Industry: % of stocks above the 50-day | 3 | off -0.17 (51.7%) | no |
| `ind_hi20` | Industry: % of stocks at a 20-session high | 3 | uar21 -0.42 (33.6%) | no |
| `ind_ext21` | Industry basket above its 21EMA, % | 3 | uar21 -0.84 (11.5%) | yes |
| `ind_flow` | Industry: share of dollar volume on up days | 3 | on +0.32 (32.7%) | no |
| `ind_dvol` | Industry: dollar volume, 10 / 50 sessions | 3 | uar21 -0.99 (5.9%) | yes |
| `ind_leader` | Stock's RS rank inside its industry, 1 = best | 3 | on +0.64 (1.0%) | yes |
| `ind_first` | Highest RS score in its industry, ties broken by the unrounded score (1/0) | 3 | uar21 +1.08 (0.0%) | yes |
| `ind_on_list` | Stocks from its industry on the Top 30 | 3 | off +0.15 (21.3%) | no |
| `th_ret20` | Best theme's 20-session return, % | 3 | on -0.34 (46.4%) | no |
| `th_rank20` | Best theme's rank by that return, 1 = best | 3 | on +0.90 (1.5%) | yes |
| `th_p21` | Best theme: % of stocks above the 21EMA | 3 | on -0.76 (7.9%) | no |
| `th_p21_chg10` | Best theme: change in that share over 10 sessions | 3 | on -0.67 (9.9%) | no |
| `th_p50` | Best theme: % of stocks above the 50-day | 3 | on -0.44 (33.8%) | no |
| `th_hi20` | Best theme: % of stocks at a 20-session high | 3 | uar21 -0.99 (13.7%) | no |
| `th_ext21` | Best theme basket above its 21EMA, % | 3 | on -1.20 (0.9%) | no |
| `th_flow` | Best theme: share of dollar volume on up days | 3 | uar21 -0.72 (31.0%) | no |
| `th_dvol` | Best theme: dollar volume, 10 / 50 sessions | 3 | on -0.48 (26.3%) | no |

### Market (24)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `spy_ext21` | SPY above its 21EMA, % | 3 | on -0.75 (4.5%) | yes |
| `spy_ext50` | SPY above its 50-day, % | 3 | on -0.75 (5.6%) | yes |
| `spy_ext200` | SPY above its 200-day, % | 3 | off -0.35 (18.7%) | yes |
| `spy_ret20` | SPY 20-session return, % | 3 | on -0.48 (21.0%) | yes |
| `spy_dd` | SPY below its 52-week closing high, % | 3 | off -0.36 (17.6%) | yes |
| `spy_vol20` | SPY daily volatility, 20 sessions, % | 3 | uar21 +0.53 (45.1%) | yes |
| `qqq_ext21` | QQQ above its 21EMA, % | 3 | on -1.21 (0.1%) | yes |
| `qqq_ext50` | QQQ above its 50-day, % | 3 | on -1.11 (0.4%) | yes |
| `qqq_ext200` | QQQ above its 200-day, % | 3 | on -0.50 (22.6%) | yes |
| `qqq_ret20` | QQQ 20-session return, % | 3 | on -1.00 (0.9%) | yes |
| `qqq_dd` | QQQ below its 52-week closing high, % | 3 | on -0.63 (11.4%) | yes |
| `qqq_vol20` | QQQ daily volatility, 20 sessions, % | 3 | uar21 +0.59 (39.6%) | no |
| `qqq_rsi` | QQQ RSI(14) | 3 | uar21 -1.83 (0.4%) | yes |
| `qqq_vs_spy20` | QQQ minus SPY, 20-session return | 3 | uar21 -1.79 (0.2%) | yes |
| `breadth21` | % of all stocks above the 21-day | 3 | on -0.63 (9.0%) | no |
| `breadth21_chg10` | Change in that share over 10 sessions | 3 | on -0.39 (22.9%) | yes |
| `breadth50` | % of all stocks above the 50-day | 3 | on -0.20 (64.9%) | no |
| `breadth50_chg10` | Change in that share over 10 sessions | 3 | on -0.66 (5.5%) | no |
| `breadth200` | % of all stocks above the 200-day | 3 | uar21 -0.84 (19.8%) | yes |
| `breadth200_chg10` | Change in that share over 10 sessions | 3 | on -0.69 (4.2%) | no |
| `nh_nl` | % of all stocks at a 52-week high minus % at a low | 3 | uar21 -1.01 (7.5%) | yes |
| `list_ret20` | Top 30 list: median 20-session return, % | 3 | uar21 -0.99 (10.0%) | yes |
| `list_under21` | Top 30 list: share under the 21EMA | 3 | uar21 +0.96 (6.1%) | yes |
| `list_follow5` | How the Top 30 of 5 sessions ago has done since, median % | 3 | uar21 -1.40 (0.7%) | yes |

### List (6)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `since_list` | Sessions since it was on the Top 30 (0 = on it) | 3 | off -0.08 (63.7%) | no |
| `list_days20` | Days on the Top 30 in the last 20 | 3 | off +0.27 (6.3%) | no |
| `list_days120` | Days on the Top 30 in the last 120 | 3 | off -0.20 (24.0%) | no |
| `list_first` | Sessions since it first joined within the last 250 | 3 | uar21 -0.50 (28.7%) | yes |
| `rs_off_best25` | RS rating below its best of 25 sessions | 3 | on -0.58 (0.3%) | yes |
| `vs_last_list` | Price vs its last close on the Top 30, ATR | 3 | off +0.11 (51.3%) | yes |

### Weekly (27)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `w_vol10` | Last week's volume / its 10-week average (per session) | 5 | uar -0.67 (0.6%) | no |
| `w_vol3_10` | Last 3 weeks' volume / 10-week average | 5 | uar -0.30 (25.6%) | no |
| `w_vol_low10` | Last week's volume was the lowest of 10 weeks (1/0) | 5 | pdh +0.21 (3.9%) | no |
| `w_updown_vol10` | Share of 10 weeks' volume traded in up weeks | 5 | off21 +1.18 (1.8%) | no |
| `w_accum10` | Up weeks minus down weeks on above-average volume, last 10 | 5 | off21 +0.96 (1.6%) | yes |
| `w_heaviest_up` | The heaviest week of the last 26 closed up (1/0) | 5 | pdh -0.12 (8.4%) | no |
| `w_since_heaviest` | Weeks since the heaviest week of the last 26 | 5 | off21 -0.73 (11.8%) | no |
| `w_dvol4_26` | Dollar volume, last 4 weeks / 26 weeks | 5 | pdh -0.14 (22.8%) | no |
| `w_down_vol` | Volume in the last down week / the last up week | 5 | rec -0.24 (19.9%) | no |
| `wtd_vol` | This week so far: volume per session / 10-week average | 5 | uar -0.55 (2.9%) | yes |
| `wtd_ret` | This week so far, % (for a Monday entry, the full week before) | 5 | uar -0.42 (10.0%) | no |
| `w_run_up` | Weeks up in a row | 5 | uar +0.11 (58.0%) | no |
| `w_run_down` | Weeks down in a row | 5 | pdh +0.06 (35.6%) | yes |
| `w_up13` | Up weeks in the last 13 | 5 | rec -0.15 (36.1%) | no |
| `w_ext10` | Close vs the 10-week average, weekly ATRs | 5 | uar +0.47 (9.4%) | no |
| `w_slope10` | 10-week average, % change over 4 weeks | 5 | pdh -0.36 (4.6%) | no |
| `w_ext40` | Close vs the 40-week average, % | 5 | uar +0.58 (7.3%) | no |
| `w_above10_run` | Weeks in a row closing above the 10-week average | 5 | uar -0.41 (10.6%) | no |
| `w_test10` | Weeks of the last 10 that touched the 10-week average and closed above it | 5 | off21 -0.58 (13.5%) | no |
| `w_inside` | Last week traded inside the week before (1/0) | 5 | uar +0.16 (49.2%) | no |
| `w_tight3` | Spread of the last 3 weekly closes, weekly ATRs | 5 | u21 +0.40 (39.8%) | no |
| `w_range` | Last week's range / its 10-week average | 5 | rec -0.33 (11.2%) | no |
| `w_close_pos` | Where last week closed in its range, 0 low to 1 high | 5 | u21 -1.23 (0.9%) | no |
| `w_body` | Last week's close vs its open, weekly ATRs | 5 | u21 -0.61 (20.9%) | no |
| `w_since_hi52` | Weeks since the highest weekly close of 52 | 5 | pdh +0.27 (0.7%) | no |
| `w_rsi14` | Weekly RSI(14) | 5 | pdh -0.26 (8.7%) | no |
| `w_rsl_hi26` | RS line vs SPY at a 26-week weekly high (1/0) | 5 | uar +0.25 (14.7%) | no |

### Trade (5)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `stop_atr` | Stop width, ATR | 3 | uar21 +0.57 (19.4%) | yes |
| `stop_pct` | Stop width, % of price | 3 | uar21 +0.85 (5.6%) | yes |
| `days_under` | Closes under the average before the reclaim | 2 | on +0.13 (57.8%) | yes |
| `is_e21` | Reclaimed the 21EMA, not only the 9EMA (1/0) | 2 | off +0.08 (45.1%) | yes |
| `same_day` | Trades of this set that day | 3 | uar21 +0.79 (5.0%) | yes |
<!-- table:end -->
