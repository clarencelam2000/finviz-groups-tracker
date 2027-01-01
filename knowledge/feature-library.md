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
| Moves with SPY (`corr60`), 0.5 or more | Top 30, every entry tried; ranks 51-100 | Top 30 breaks +0.58 vs −0.05R, 21EMA U&Rs +0.80 vs +0.20R; ranks 51-100 undercuts +0.32 vs −0.02R | Level with the same day's others on 51-100 breaks; 21EMA U&Rs on 31-50 reversed |
| **Moves on its own** (`corr60` under 0.2) | Ranks 1-100, breaks and undercuts | Breaks −0.29 vs +0.08R, undercuts −0.19 vs +0.26R; behind the same day's others in all six cuts | Biotech, drug and diagnostics stocks on the Top 30: the other way round |
| $1B+ a day (`dvol`) | Top 30 breakouts only | +0.69 vs +0.05R | Failed off the Top 30: 0.00 vs −0.03R |
| **#1 RS in its own industry** (`ind_first`) | Top 30 entries and off-list 21EMA U&Rs, also against the same day's others | Top 30 21EMA U&R +0.91 vs −0.17R; off-list reclaims +0.42 vs +0.11R | Off-list reclaims and ranks 31-50, against the same day's others |
| #1 in its industry **and top 10 by RS** | Top 30, three entries | +1.27R vs −0.38R for top 10 but not #1 (21EMA U&R) | Fresh trades |
| Quiet last week (`w_vol10`), volume in up weeks (`w_updown_vol10`) | Off-list stocks | Quietest fifth +0.90 vs +0.25R; most up-week volume +1.11 vs +0.23R | Reversed or flat on some Top 30 sets |
| **Stretched is worse**, at every level (`m40`, `etf_ext50`, `ext_s50`, `ind_order`) | Opens over the prior high, Top 30 and ranks 31–100, 2008–26 (`gap`, `gap08`) | Its ETF 7%+ over its 50-day −0.19R; with the Nasdaq's distance from its high it makes the three checks, +0.73 vs −0.17R | Two per-stock checks alone on ranks 31–100, same evening |
| **Nasdaq 4–15% below its high** (`qqq_dd`) | Every Top 30 and 31–100 entry, 2002–26 | Ahead in 18 of 18 comparisons; over 20% below −0.38R | The exact edges; part is the index's own rebound |
| **Nasdaq back over a falling 50-day** (`qqq_turn50`) | Opens over the prior high, Top 30 and ranks 31–100, 2002–26; breaks | +1.02 / +0.36 / +0.83R vs +0.02 / +0.08 / +0.09R | Undercuts in 2008–17 |
| **Calm** (`atr_pct` 4 or less) | Same trades, inside the three checks | In the zone +0.99 / +0.71 / +0.58R vs +0.52 / +0.13 / +0.12R | Softer since 2018: one stock makes the lead, 3.5% turns it; $5B+; ranks 31–100 |
| QQQ stretched (`qqq_rsi`, `qqq_ext21`) | Both Top 30 sets | Most stretched fifth loses, −0.18 to −0.51R | Weak on off-list stocks |

Sources: `gap-trend-width-2026-12.md`, `gap-filters-2026-12.md`, `winners-losers-2026-12.md`, `rank-volume-study-2026-12.md`, `big-volume-breakout-2026-12.md`, `spy-linked-study-2026-12.md`. Earlier feature studies: `rs-winners-losers-features-2026-12.md` (Top 20),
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
| Tried 2026-12-30 on opens over the high, no help: peers opening over too, how the last 5–20 sessions' gaps did | Kept so nobody repeats it; code in `analyze_gap_filters.own_reads` | - |
| Number of industry peers also reclaiming that day | Group move or one stock | - |
| Correlation with its industry basket | The corr60 idea, one level down | - |
| VIX level and change; new highs minus lows trend; put/call | Fear at the entry | VIX is on Yahoo |
| Interest rates, dollar, oil over 20 sessions | What the group really trades on | On Yahoo |
| Options: implied move, skew | Expected move at the entry | Paid history |

## The list

Gap = R/trade with the app's exits, top fifth of the feature minus bottom fifth. "Own luck" ignores how many features were
tried; treat a single 1-5% as nothing. Sets: `off` and `rec` off-list reclaims, `on` Top 30 reclaims, `uar21` and `u21` Top 30 21EMA U&Rs, `uar` other Top 30 U&Rs, `pdh` Top 30
prior-day-high breaks, `off21` off-list 21EMA U&Rs. (`rec`, `u21`: ranked as the app ranks.) `gap`, `gap08`: Top 30 opens over the prior high, 2018–26 and 2008–17, first close under the 50-day.

<!-- table:start -->

### Strength (19)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `rs` | RS rating, 1-99 | 8 | pdh1b +0.42 (1.5%) | no |
| `rs_chg5` | RS rating now minus 5 sessions ago | 8 | pdh1b +0.43 (0.1%) | no |
| `rs_chg20` | RS rating now minus 20 sessions ago | 8 | pdh1b +0.43 (2.3%) | no |
| `rs_max60` | Highest RS rating in 60 sessions | 8 | pdh1b +0.51 (0.5%) | no |
| `ret5` | 1-week return, % | 8 | uar21 -1.47 (0.1%) | no |
| `ret21` | 1-month return, % | 8 | pdh1b +0.46 (5.5%) | no |
| `ret63` | 3-month return, % | 8 | broke50 -0.66 (1.1%) | no |
| `ret126` | 6-month return, % | 8 | broke50 -0.48 (5.9%) | no |
| `ret252` | 12-month return, % | 8 | off +0.40 (3.3%) | no |
| `ret_12_1` | 12-month return leaving out the last month, % | 8 | pdh1b +0.31 (31.5%) | no |
| `accel` | 1-month return minus a third of the 3-month return | 8 | broke50 +0.50 (4.1%) | no |
| `m40` | Close / 40-day average (Stockbee momentum) | 8 | uar21 +0.93 (4.2%) | no |
| `rsl_off` | RS line vs SPY, % below its 252-session high | 8 | pdh1b +0.35 (11.1%) | no |
| `rsl_slope20` | RS line vs SPY, % change over 20 sessions | 8 | pdh1b +0.50 (2.1%) | no |
| `rsl_above21` | RS line above its own 21EMA (1/0) | 8 | on +0.39 (5.4%) | no |
| `beta60` | Beta to SPY over 60 sessions | 8 | pdh +0.35 (0.5%) | no |
| `corr60` | Correlation with SPY over 60 sessions | 8 | pdh +0.85 (0.0%) | yes |
| `rs_downdays` | Mean daily gain over SPY on SPY's down days, last 40 sessions, % | 8 | pdh -0.21 (10.7%) | no |
| `up_share60` | Share of the last 60 sessions that closed up | 8 | off -0.51 (0.1%) | no |

### Trend (21)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `ext_e9` | Close above the 9EMA, ATR | 8 | pdh1b +0.32 (13.6%) | no |
| `slope_e9` | 9EMA change over 5 sessions, ATR | 8 | uar21 -0.94 (4.5%) | no |
| `ext_e21` | Close above the 21EMA, ATR | 8 | pdh1b +0.37 (10.4%) | no |
| `slope_e21` | 21EMA change over 5 sessions, ATR | 8 | pdh1b +0.30 (24.0%) | no |
| `ext_s50` | Close above the 50-day, ATR | 8 | back30w -0.53 (14.3%) | no |
| `slope_s50` | 50-day change over 10 sessions, ATR | 8 | broke50 -0.41 (9.9%) | no |
| `ext_s200` | Close above the 200-day, ATR | 8 | broke50 -0.68 (1.5%) | no |
| `slope_s200` | 200-day change over 20 sessions, ATR | 8 | broke50 -0.47 (7.6%) | no |
| `e9_e21` | 9EMA above the 21EMA, ATR | 8 | uar21 +0.67 (13.8%) | no |
| `e21_s50` | 21EMA above the 50-day, ATR | 8 | back30w -0.38 (32.2%) | no |
| `s50_s200` | 50-day above the 200-day, % | 8 | off -0.40 (4.0%) | no |
| `mas_up` | How many of the 9, 21, 50 and 200-day averages rose over 5 sessions, 0-4 | 2 | gap +0.06 (1.4%) | no |
| `mas_order` | Averages in order, 9 over 21, 21 over 50, 50 over 200, 0-3 | 2 | gap -0.15 (28.4%) | yes |
| `mas_order_up` | All four averages in order and all rising (1/0) | 2 | gap -0.02 (5.2%) | yes |
| `tt_met` | Trend template checks passed, 0-8 | 8 | broke50 -0.54 (0.5%) | no |
| `off_high` | % below the 52-week closing high | 8 | pdh1b +0.61 (0.5%) | no |
| `since_high` | Sessions since a 52-week closing high | 8 | broke50 +0.52 (3.0%) | no |
| `above50_run` | Sessions in a row above the 50-day | 8 | pdh -0.34 (1.0%) | no |
| `above200_run` | Sessions in a row above the 200-day | 8 | broke50 -0.52 (4.0%) | no |
| `off_low` | % above the 52-week closing low | 8 | off +0.35 (7.6%) | no |
| `age` | Sessions since the stock's first bar (10-year data) | 8 | pdh +0.22 (18.2%) | no |

### Volatility (26)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `atr_pct` | ATR, % of price | 8 | broke50 +0.59 (2.1%) | no |
| `atr_ratio50` | ATR % vs its own 50-session average | 8 | pdh1b -1.09 (0.0%) | no |
| `contr5_20` | Average true range, last 5 sessions / last 20 | 8 | back30w -0.75 (2.4%) | no |
| `range3` | 3-session high-low range, ATR | 8 | off +0.22 (22.5%) | no |
| `range5` | 5-session high-low range, ATR | 8 | back30w -0.48 (16.6%) | no |
| `range10` | 10-session high-low range, ATR | 8 | pdh1b_fresh -0.40 (2.7%) | no |
| `range20` | 20-session high-low range, ATR | 8 | uar21 +0.90 (5.5%) | no |
| `bbw_pct` | Bollinger width, rank within its last 120 sessions (0-1) | 8 | pdh1b -0.54 (2.1%) | no |
| `nr7` | Prior day had the narrowest range of 7 (1/0) | 8 | pdh1b -0.48 (0.0%) | no |
| `inside` | Prior day was an inside day (1/0) | 8 | pdh1b -0.33 (1.7%) | no |
| `close_tight3` | Spread of the last 3 closes, ATR | 8 | broke50 -0.45 (5.5%) | no |
| `chop14` | Choppiness Index, 14 sessions | 8 | off -0.20 (22.2%) | no |
| `line_slope` | Slope of a 20-session trend line, ATR a day | 8 | pdh1b +0.50 (4.7%) | no |
| `line_dev` | Scatter of closes around that line, ATR | 8 | broke50 +0.40 (10.7%) | no |
| `tr_cv` | Unevenness of daily ranges, 20 sessions | 8 | on -0.55 (5.1%) | no |
| `big_bar` | Largest daily range of 20 sessions, ATR | 8 | pdh1b -0.57 (0.2%) | no |
| `gappiness` | Average overnight gap size, ATR | 8 | pdh1b -0.17 (48.7%) | no |
| `ema_cross40` | Times it crossed the 21EMA in 40 sessions | 8 | pdh1b -0.40 (4.9%) | no |
| `above10_share` | Share of 20 closes above the 10EMA | 8 | uar21 +0.85 (3.9%) | no |
| `ll_breaks` | Share of 20 sessions that broke a 5-day low | 8 | broke50 +0.47 (3.9%) | no |
| `pullback_atr` | Deepest pullback in 40 sessions, ATR | 8 | back30w +0.64 (5.7%) | no |
| `down_up_range` | Range on down days / up days, 20 sessions | 8 | off -0.32 (5.1%) | no |
| `down_up_vol` | Volume on down days / up days, 20 sessions | 8 | off -0.41 (1.4%) | no |
| `orderly` | Orderliness score, 0-1 (radar_measures) | 8 | pdh1b +0.42 (6.5%) | no |
| `bar_atr` | Prior day's high-low range, ATR | 2 | gap08 +0.12 (28.1%) | yes |
| `bar_pct` | Prior day's high-low range, % of price | 2 | gap08 -0.35 (4.4%) | yes |

### Volume (16)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `dvol` | 20-session average dollar volume, $M | 8 | back30w +0.92 (0.6%) | no |
| `dvol_rank` | Dollar volume against all stocks that day, 0 to 1 (1 = most traded) | 10 | pdh1b +0.62 (0.1%) | no |
| `dvol_growth` | Dollar volume, 20 sessions / 120 sessions | 8 | pdh1b_fresh -0.58 (0.5%) | no |
| `dvol_yr` | Dollar volume, 20 sessions / the 20 a year (252 sessions) earlier | 5 | pdh1b_fresh -0.52 (2.2%) | no |
| `dvol_rank_chg60` | Change in dollar volume rank over 60 sessions, 0 to 1 scale (+ = climbing) | 5 | back30w -0.61 (4.8%) | no |
| `dvol_new1b` | Sessions of the last 252 at $1B or more a day (20-session average) | 5 | pdh +0.54 (0.1%) | yes |
| `price` | Share price on the screen that day, $ (later splits undone) | 8 | off -0.47 (0.7%) | no |
| `vdry3` | 3-day volume / 50-day average | 8 | back30w -0.84 (1.0%) | no |
| `vol10_50` | 10-day volume / 50-day average | 8 | pdh1b -0.53 (0.8%) | no |
| `rvol_prior` | Prior day's volume / 50-day average | 8 | pdh -0.15 (16.9%) | no |
| `distribution25` | Distribution days (down on higher volume) in 25 sessions | 8 | uar21 -0.62 (7.0%) | no |
| `accumulation25` | Up days on higher volume in 25 sessions | 8 | back30w -0.45 (9.5%) | no |
| `clv5` | Where the last 5 closes sat in their ranges, -1 to +1 | 8 | on -0.50 (7.9%) | no |
| `clv20` | Same over 20 sessions | 8 | pdh1b_fresh +0.26 (20.0%) | no |
| `money_flow20` | Chaikin money flow, 20 sessions | 8 | pdh1b +0.32 (17.0%) | no |
| `bigvol_up` | The heaviest day of the last 40 closed up (1/0) | 8 | pdh1b -0.33 (0.9%) | no |

### Pullback (18)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `depth20` | Prior close below the 20-session high, ATR | 8 | pdh1b -0.61 (0.6%) | no |
| `low_depth10` | 10-session low below the 40-session high, ATR | 8 | back30w -0.70 (4.0%) | yes |
| `since_hi20` | Sessions since the 20-session high | 8 | pdh1b -0.48 (2.1%) | no |
| `since_hi60` | Sessions since the 60-session high | 8 | broke50 +0.42 (5.5%) | no |
| `down_days10` | Down closes in the last 10 sessions | 8 | pdh1b_fresh +0.26 (8.6%) | no |
| `down_run` | Down closes in a row | 8 | back30w +0.29 (27.8%) | no |
| `rsi14` | RSI(14) | 8 | pdh1b +0.37 (12.2%) | no |
| `rsi2` | RSI(2) | 8 | on -0.51 (6.2%) | no |
| `leg40` | 40-session high / low | 8 | off +0.39 (3.7%) | no |
| `leg_retraced` | Share of the 40-session range given back at the 10-session low | 8 | pdh1b -0.59 (2.7%) | no |
| `low10_vs50` | 10-session low above the 50-day, ATR | 8 | broke50 -0.43 (8.6%) | no |
| `worst_day10` | Worst one-day drop in 10 sessions, ATR | 8 | pdh1b -0.48 (2.1%) | no |
| `spike40` | Largest one-day gain in 40 sessions, ATR | 8 | pdh1b -0.68 (0.1%) | no |
| `gaps_up60` | Up gaps of 0.5 ATR or more left open that day, 60 sessions | 8 | pdh1b_fresh -0.33 (6.0%) | no |
| `gaps_dn60` | Down gaps of 0.5 ATR or more left open that day, 60 sessions | 8 | off +0.20 (17.5%) | no |
| `bursts60` | Days up 4%+ on higher volume in 60 sessions | 8 | on +0.69 (1.3%) | no |
| `higher_low` | 10-session low above the 10 sessions before it (1/0) | 8 | pdh1b +0.31 (6.5%) | no |
| `tests50` | Days whose low came within 0.25 ATR of the 50-day, 40 sessions | 8 | pdh1b_fresh -0.34 (6.3%) | no |

### Entry day (18)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `d_change` | Entry day's change, ATR | 8 | pdh +1.61 (0.0%) | no |
| `d_gap` | Entry day's opening gap, ATR | 8 | pdh +0.22 (2.1%) | no |
| `d_range` | Entry day's range, ATR | 8 | broke50 -0.48 (3.7%) | no |
| `d_close_pos` | Where it closed in the day's range, 0-1 | 8 | pdh +1.34 (0.0%) | no |
| `d_body` | Close minus open, ATR | 8 | pdh +1.54 (0.0%) | no |
| `d_rvol` | Entry day's volume / 50-day average | 8 | pdh +0.25 (1.7%) | no |
| `d_vol_vs_prior` | Entry day's volume / the day before's | 8 | pdh +0.34 (0.0%) | no |
| `d_over_pdh` | Closed over the prior day's high (1/0) | 8 | pdh +0.97 (0.0%) | no |
| `d_over_hi5` | Closed over the 5-day high (1/0) | 8 | pdh +0.74 (0.0%) | no |
| `d_under_pdl` | Went under the prior day's low (1/0) | 8 | pdh -1.38 (0.0%) | no |
| `d_vs_spy` | Entry day's % change minus SPY's | 8 | pdh +1.38 (0.0%) | no |
| `d_mas_above` | Averages it closed above (9, 21, 50, 200) | 8 | pdh +0.74 (0.0%) | no |
| `d_mas_won` | Averages it closed above that it was under the day before | 8 | pdh +0.42 (0.0%) | no |
| `d_ext21` | Entry close above the 21EMA, ATR | 8 | pdh +0.89 (0.0%) | no |
| `d_ext50` | Entry close above the 50-day, ATR | 8 | pdh +0.67 (0.0%) | no |
| `d_spy` | SPY's change that day, % | 8 | pdh +0.71 (0.0%) | no |
| `d_breadth` | Share of all stocks up that day | 8 | pdh +0.59 (0.0%) | yes |
| `d_weekday` | Day of the week, Monday 0 | 8 | uar21 +0.60 (7.1%) | no |

### Group (32)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `ind_ret20` | Industry's 20-session return, % | 8 | uar21 -1.08 (4.2%) | no |
| `ind_rank20` | Industry's rank by that return, 1 = best | 8 | uar21 -1.11 (2.1%) | no |
| `ind_p21` | Industry: % of stocks above the 21EMA | 8 | back30w +0.39 (28.9%) | no |
| `ind_p21_chg10` | Industry: change in that share over 10 sessions | 8 | back30w +0.36 (35.7%) | no |
| `ind_p50` | Industry: % of stocks above the 50-day | 8 | broke50 -0.27 (35.5%) | no |
| `ind_hi20` | Industry: % of stocks at a 20-session high | 8 | back30w +0.42 (26.8%) | no |
| `ind_ext21` | Industry basket above its 21EMA, % | 8 | uar21 -0.84 (11.5%) | no |
| `ind_flow` | Industry: share of dollar volume on up days | 8 | pdh1b +0.37 (14.8%) | no |
| `ind_dvol` | Industry: dollar volume, 10 / 50 sessions | 8 | pdh -0.34 (1.9%) | yes |
| `ind_leader` | Stock's RS rank inside its industry, 1 = best | 8 | pdh +0.31 (0.1%) | no |
| `ind_first` | Highest RS score in its industry, ties broken by the unrounded score (1/0) | 8 | pdh +0.32 (0.0%) | no |
| `ind_on_list` | Stocks from its industry on the Top 30 | 8 | pdh1b +0.65 (0.0%) | no |
| `ind_med5` | Industry's median stock: 5-session return, % | 2 | gap +0.13 (27.8%) | no |
| `ind_med20` | Industry's median stock: 20-session return, % | 2 | gap +0.13 (2.2%) | no |
| `vs_ind_med20` | Stock's 20-session return minus its industry's median stock's, points | 2 | gap -0.22 (8.1%) | yes |
| `ind_med60` | Industry's median stock: 60-session return, % | 2 | gap -0.31 (0.4%) | yes |
| `ind_med_ext50` | Industry's median stock: distance above its 50-day, ATR | 2 | gap -0.17 (0.4%) | yes |
| `ind_med_slope50` | Industry's median stock: 50-day change over 10 sessions, % | 2 | gap -0.31 (0.7%) | yes |
| `ind_med_rs` | Industry's median stock: RS rating | 2 | gap -0.17 (15.2%) | yes |
| `ind_p200` | Industry: % of stocks above the 200-day | 2 | gap -0.57 (0.5%) | yes |
| `ind_order` | Industry: % of stocks with 21 over 50 over 200-day | 2 | gap -0.57 (0.4%) | yes |
| `ind_up50` | Industry: % of stocks whose 50-day is rising | 2 | gap -0.45 (1.9%) | yes |
| `ind_up1` | Industry: % of stocks that closed up the day before | 2 | gap +0.01 (85.8%) | yes |
| `th_ret20` | Best theme's 20-session return, % | 8 | back30w -1.10 (2.9%) | no |
| `th_rank20` | Best theme's rank by that return, 1 = best | 8 | on +0.90 (1.5%) | no |
| `th_p21` | Best theme: % of stocks above the 21EMA | 8 | on -0.76 (7.9%) | no |
| `th_p21_chg10` | Best theme: change in that share over 10 sessions | 8 | pdh -0.34 (8.0%) | no |
| `th_p50` | Best theme: % of stocks above the 50-day | 8 | back30w -1.24 (1.6%) | no |
| `th_hi20` | Best theme: % of stocks at a 20-session high | 8 | uar21 -0.99 (13.7%) | no |
| `th_ext21` | Best theme basket above its 21EMA, % | 8 | on -1.20 (0.9%) | no |
| `th_flow` | Best theme: share of dollar volume on up days | 8 | back30w -0.80 (9.9%) | no |
| `th_dvol` | Best theme: dollar volume, 10 / 50 sessions | 8 | on -0.48 (26.3%) | no |

### Market (40)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `spy_ext21` | SPY above its 21EMA, % | 8 | on -0.75 (4.5%) | no |
| `spy_ext50` | SPY above its 50-day, % | 8 | back30w -1.07 (4.3%) | yes |
| `spy_ext200` | SPY above its 200-day, % | 8 | back30w -1.35 (0.3%) | yes |
| `spy_ret20` | SPY 20-session return, % | 8 | on -0.48 (21.0%) | no |
| `spy_dd` | SPY below its 52-week closing high, % | 8 | broke50 -0.92 (0.6%) | yes |
| `spy_slope21` | SPY's 21-day average, % change over 5 sessions | 2 | gap +0.31 (47.8%) | no |
| `spy_slope50` | SPY's 50-day average, % change over 10 sessions | 2 | gap -0.40 (73.7%) | no |
| `spy_slope200` | SPY's 200-day average, % change over 20 sessions | 2 | gap -0.33 (61.0%) | no |
| `spy_order` | SPY: price over 21, 21 over 50, 50 over 200-day, 0-3 | 2 | gap -0.43 (17.8%) | yes |
| `spy_off_low60` | SPY above its 60-session closing low, % | 2 | gap +0.56 (97.0%) | no |
| `spy_worst60` | SPY's deepest drop from a 52-week high within the last 60 sessions, % | 2 | gap -0.69 (59.6%) | no |
| `spy_vol20` | SPY daily volatility, 20 sessions, % | 8 | broke50 +0.84 (1.3%) | yes |
| `qqq_ext21` | QQQ above its 21EMA, % | 8 | on -1.21 (0.1%) | no |
| `qqq_ext50` | QQQ above its 50-day, % | 8 | on -1.11 (0.4%) | yes |
| `qqq_ext200` | QQQ above its 200-day, % | 8 | back30w -1.32 (0.3%) | yes |
| `qqq_ret20` | QQQ 20-session return, % | 8 | on -1.00 (0.9%) | no |
| `qqq_dd` | QQQ below its 52-week closing high, % | 8 | broke50 -0.76 (2.7%) | yes |
| `qqq_slope21` | QQQ's 21-day average, % change over 5 sessions | 2 | gap +0.29 (67.6%) | no |
| `qqq_slope50` | QQQ's 50-day average, % change over 10 sessions | 2 | gap -0.23 (43.9%) | yes |
| `qqq_slope200` | QQQ's 200-day average, % change over 20 sessions | 2 | gap +0.63 (51.3%) | no |
| `qqq_order` | QQQ: price over 21, 21 over 50, 50 over 200-day, 0-3 | 2 | gap -0.04 (37.3%) | yes |
| `qqq_off_low60` | QQQ above its 60-session closing low, % | 2 | gap +0.43 (31.5%) | no |
| `qqq_worst60` | QQQ's deepest drop from a 52-week high within the last 60 sessions, % | 2 | gap -0.45 (66.7%) | no |
| `qqq_vol20` | QQQ daily volatility, 20 sessions, % | 8 | broke50 +0.76 (2.1%) | no |
| `qqq_rsi` | QQQ RSI(14) | 8 | uar21 -1.83 (0.4%) | no |
| `qqq_vs_spy20` | QQQ minus SPY, 20-session return | 8 | uar21 -1.79 (0.2%) | no |
| `breadth21` | % of all stocks above the 21-day | 8 | on -0.63 (9.0%) | no |
| `breadth21_chg10` | Change in that share over 10 sessions | 8 | broke50 +0.56 (8.2%) | no |
| `breadth50` | % of all stocks above the 50-day | 8 | back30w -1.17 (3.7%) | no |
| `breadth50_chg10` | Change in that share over 10 sessions | 8 | on -0.66 (5.5%) | no |
| `breadth200` | % of all stocks above the 200-day | 8 | back30w -1.40 (0.2%) | yes |
| `breadth200_chg10` | Change in that share over 10 sessions | 8 | on -0.69 (4.2%) | no |
| `nh_nl` | % of all stocks at a 52-week high minus % at a low | 8 | back30w -1.12 (1.7%) | no |
| `list_ret20` | Top 30 list: median 20-session return, % | 8 | uar21 -0.99 (10.0%) | no |
| `list_under21` | Top 30 list: share under the 21EMA | 8 | uar21 +0.96 (6.1%) | no |
| `list_follow5` | How the Top 30 of 5 sessions ago has done since, median % | 8 | uar21 -1.40 (0.7%) | no |
| `spy_turn50` | SPY back over a 50-day average that still falls (1/0) | 2 | gap +0.97 (4.8%) | yes |
| `spy_trend` | SPY: 1 = price, 21, 50, 200-day in order and all rising, -1 = the reverse, all falling, else 0 | 2 | gap08 +0.18 (35.9%) | yes |
| `qqq_turn50` | QQQ back over a 50-day average that still falls (1/0) | 2 | gap +1.00 (2.3%) | yes |
| `qqq_trend` | QQQ: 1 = price, 21, 50, 200-day in order and all rising, -1 = the reverse, all falling, else 0 | 2 | gap08 +0.51 (15.1%) | yes |

### List (6)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `since_list` | Sessions since it was on the Top 30 (0 = on it) | 8 | pdh1b -0.53 (0.4%) | no |
| `list_days20` | Days on the Top 30 in the last 20 | 8 | broke50 +0.90 (2.2%) | no |
| `list_days120` | Days on the Top 30 in the last 120 | 8 | off -0.20 (24.0%) | no |
| `list_first` | Sessions since it first joined within the last 250 | 8 | broke50 +1.57 (1.9%) | no |
| `rs_off_best25` | RS rating below its best of 25 sessions | 8 | on -0.58 (0.3%) | no |
| `vs_last_list` | Price vs its last close on the Top 30, ATR | 8 | pdh1b +0.66 (0.2%) | no |

### Weekly (27)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `w_vol10` | Last week's volume / its 10-week average (per session) | 10 | pdh1b -0.80 (0.0%) | no |
| `w_vol3_10` | Last 3 weeks' volume / 10-week average | 10 | pdh1b -0.58 (0.2%) | no |
| `w_vol_low10` | Last week's volume was the lowest of 10 weeks (1/0) | 10 | pdh1b +0.65 (0.1%) | no |
| `w_updown_vol10` | Share of 10 weeks' volume traded in up weeks | 10 | off21 +1.18 (1.8%) | no |
| `w_accum10` | Up weeks minus down weeks on above-average volume, last 10 | 10 | off21 +0.96 (1.6%) | no |
| `w_heaviest_up` | The heaviest week of the last 26 closed up (1/0) | 10 | pdh -0.12 (8.4%) | no |
| `w_since_heaviest` | Weeks since the heaviest week of the last 26 | 10 | pdh1b_fresh +0.60 (0.5%) | no |
| `w_dvol4_26` | Dollar volume, last 4 weeks / 26 weeks | 10 | pdh1b_fresh -0.59 (0.4%) | no |
| `w_down_vol` | Volume in the last down week / the last up week | 10 | rec -0.24 (19.9%) | no |
| `wtd_vol` | This week so far: volume per session / 10-week average | 10 | back30w -0.95 (0.2%) | no |
| `wtd_ret` | This week so far, % (for a Monday entry, the full week before) | 10 | uar -0.42 (10.0%) | no |
| `w_run_up` | Weeks up in a row | 10 | pdh1b_fresh +0.18 (18.9%) | no |
| `w_run_down` | Weeks down in a row | 10 | back30w +1.36 (11.9%) | no |
| `w_up13` | Up weeks in the last 13 | 10 | back30w -0.62 (4.2%) | no |
| `w_ext10` | Close vs the 10-week average, weekly ATRs | 10 | uar +0.47 (9.4%) | no |
| `w_slope10` | 10-week average, % change over 4 weeks | 10 | broke50 -0.61 (1.7%) | no |
| `w_ext40` | Close vs the 40-week average, % | 10 | broke50 -0.49 (7.0%) | no |
| `w_above10_run` | Weeks in a row closing above the 10-week average | 10 | uar -0.41 (10.6%) | no |
| `w_test10` | Weeks of the last 10 that touched the 10-week average and closed above it | 10 | broke50 -0.31 (7.9%) | no |
| `w_inside` | Last week traded inside the week before (1/0) | 10 | pdh1b_fresh +0.27 (9.9%) | no |
| `w_tight3` | Spread of the last 3 weekly closes, weekly ATRs | 10 | broke50 +0.58 (2.1%) | no |
| `w_range` | Last week's range / its 10-week average | 10 | pdh1b -0.52 (1.2%) | no |
| `w_close_pos` | Where last week closed in its range, 0 low to 1 high | 10 | u21 -1.23 (0.9%) | no |
| `w_body` | Last week's close vs its open, weekly ATRs | 10 | u21 -0.61 (20.9%) | no |
| `w_since_hi52` | Weeks since the highest weekly close of 52 | 10 | pdh +0.27 (0.7%) | no |
| `w_rsi14` | Weekly RSI(14) | 10 | broke50 -0.58 (3.3%) | no |
| `w_rsl_hi26` | RS line vs SPY at a 26-week weekly high (1/0) | 10 | uar +0.25 (14.7%) | no |

### Character (7)

| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |
|---|---|---|---|---|
| `cc50_res` | Times the 50-day has held the stock down in this stretch under it | 2 | broke50 +0.27 (15.2%) | yes |
| `cc50_sup` | Times the 50-day has held the stock up in this stretch over it | 2 | back30w -0.14 (57.0%) | no |
| `cc21_res` | Times the 21EMA has held the stock down in this stretch under it | 2 | back30w -0.81 (21.7%) | no |
| `cc21_turn` | 21EMA's last change of character still stands: 1 now support, -1 now resistance | 2 | back30w -0.25 (35.9%) | yes |
| `w30_ext` | Last week's close vs the 30-week average, weekly ATRs | 1 | back30w +0.01 (98.8%) | no |
| `w30_run` | Weeks in a row closing above the 30-week average (minus = below) | 1 | back30w +0.48 (87.6%) | no |
| `w30_before` | While above the 30-week average: weeks in a row it had closed below before | 1 | back30w -0.06 (83.6%) | no |
<!-- table:end -->
