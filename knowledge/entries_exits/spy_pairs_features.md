# The shared feature list on SPY-pair trades

201 features, 20,000 shuffles. Gap = R a trade, top fifth minus bottom fifth (yes minus no). `scripts/analyze_spy_pairs.py features`.

## Top 30 undercuts, held SPY's low (4,139 trades, +0.13R)

| Feature | Gap | Before 2022 / since | Own luck | Luck over all |
|---|---|---|---|---|
| Industry's rank by that return, 1 = best (`ind_rank20`) | -1.42 | -0.98 / -1.68 | 0.0% | 3% |
| Stop width, ATR (`stop_atr`) | +1.21 | +0.69 / +1.52 | 0.0% | 6% |
| Highest RS score in its industry, ties broken by the unrounded score (1/0) (`ind_first`) | +0.91 | +0.77 / +1.01 | 0.0% | 7% |
| Stop width, % of price (`stop_pct`) | +1.10 | +1.19 / +1.04 | 0.1% | 19% |
| Correlation with SPY over 60 sessions (`corr60`) | +1.19 | +0.41 / +1.68 | 0.3% | 35% |
| Sessions since it first joined within the last 250 (`list_first`) | -1.07 | -0.30 / -1.54 | 0.5% | 47% |
| Where it closed in the day's range, 0-1 (`d_close_pos`) | +0.92 | +0.83 / +0.98 | 0.5% | 51% |
| Sessions since the 20-session high (`since_hi20`) | +0.85 | +0.80 / +0.88 | 0.7% | 61% |
| Volume in the last down week / the last up week (`w_down_vol`) | +0.92 | +0.69 / +1.06 | 1.3% | 80% |
| Stocks from its industry on the Top 30 (`ind_on_list`) | -0.71 | -0.60 / -0.77 | 1.4% | 81% |
| The heaviest week of the last 26 closed up (1/0) (`w_heaviest_up`) | +0.63 | +0.27 / +0.84 | 2.0% | 91% |
| Last week's close vs its open, weekly ATRs (`w_body`) | +0.79 | +0.18 / +1.17 | 2.2% | 92% |
| While that holds: close above the stock's first low, ATR (`pair_margin`) | +0.78 | -0.59 / +1.63 | 11.4% | 100% |
| Lower closing high when SPY closed at a higher one, last 20 sessions (1/0) (`pair_high`) | -0.19 | -0.33 / -0.10 | 76.5% | 100% |
| Held a higher closing low when SPY closed at a lower one, last 20 sessions (1/0; blank when SPY made none) (`pair_low`) | +0.13 | – / – | 81.6% | 100% |
| Share of SPY's last 5 lower closing lows it held through (`pair_share5`) | -0.06 | +0.58 / -0.41 | 82.7% | 100% |
| Same as pair_low without the 2-session wait: SPY under its earlier low, the stock over its own (1/0) (`pair_now`) | +0.02 | -0.04 / +0.03 | 97.3% | 100% |

## Top 30 breaks, held SPY's low (7,047 trades, +0.11R)

| Feature | Gap | Before 2022 / since | Own luck | Luck over all |
|---|---|---|---|---|
| Where it closed in the day's range, 0-1 (`d_close_pos`) | +1.29 | +1.18 / +1.35 | 0.0% | 1% |
| Entry day's change, ATR (`d_change`) | +1.59 | +1.66 / +1.55 | 0.0% | 1% |
| Closed over the prior day's high (1/0) (`d_over_pdh`) | +0.94 | +0.97 / +0.92 | 0.0% | 1% |
| Averages it closed above (9, 21, 50, 200) (`d_mas_above`) | +0.89 | +1.00 / +0.81 | 0.0% | 1% |
| Went under the prior day's low (1/0) (`d_under_pdl`) | -1.38 | -1.46 / -1.33 | 0.0% | 1% |
| Entry day's % change minus SPY's (`d_vs_spy`) | +1.25 | +1.14 / +1.32 | 0.0% | 1% |
| Close minus open, ATR (`d_body`) | +1.37 | +1.43 / +1.34 | 0.0% | 1% |
| Entry close above the 21EMA, ATR (`d_ext21`) | +0.91 | +1.16 / +0.76 | 0.0% | 1% |
| Correlation with SPY over 60 sessions (`corr60`) | +0.85 | +0.57 / +1.04 | 0.0% | 2% |
| Closed over the 5-day high (1/0) (`d_over_hi5`) | +0.67 | +0.90 / +0.53 | 0.0% | 2% |
| Sessions since it first joined within the last 250 (`list_first`) | -0.81 | -0.32 / -1.13 | 0.0% | 2% |
| SPY's change that day, % (`d_spy`) | +0.65 | +0.57 / +0.71 | 0.1% | 17% |
| While that holds: close above the stock's first low, ATR (`pair_margin`) | +0.51 | -0.29 / +1.04 | 9.3% | 100% |
| Lower closing high when SPY closed at a higher one, last 20 sessions (1/0) (`pair_high`) | +0.13 | +0.90 / -0.49 | 71.2% | 100% |
| Same as pair_low without the 2-session wait: SPY under its earlier low, the stock over its own (1/0) (`pair_now`) | +0.13 | -0.52 / +0.46 | 71.7% | 100% |
| Share of SPY's last 5 lower closing lows it held through (`pair_share5`) | -0.05 | +0.29 / -0.24 | 72.1% | 100% |
| Held a higher closing low when SPY closed at a lower one, last 20 sessions (1/0; blank when SPY made none) (`pair_low`) | +0.11 | – / – | 86.6% | 100% |

## Top 30 undercuts, all (13,818 trades, +0.29R)

| Feature | Gap | Before 2022 / since | Own luck | Luck over all |
|---|---|---|---|---|
| Stock's RS rank inside its industry, 1 = best (`ind_leader`) | +0.90 | +0.39 / +1.27 | 0.0% | 1% |
| Highest RS score in its industry, ties broken by the unrounded score (1/0) (`ind_first`) | +0.78 | +0.47 / +1.02 | 0.0% | 1% |
| Correlation with SPY over 60 sessions (`corr60`) | +1.13 | +0.69 / +1.46 | 0.0% | 5% |
| Stop width, ATR (`stop_atr`) | +0.75 | +0.34 / +1.05 | 0.0% | 7% |
| Beta to SPY over 60 sessions (`beta60`) | +0.85 | +1.19 / +0.60 | 0.1% | 11% |
| RS line vs SPY, % change over 20 sessions (`rsl_slope20`) | +0.71 | +0.57 / +0.81 | 0.3% | 35% |
| SPY's change that day, % (`d_spy`) | +0.66 | +0.52 / +0.77 | 0.4% | 41% |
| 1-month return, % (`ret21`) | +0.73 | +0.50 / +0.90 | 0.6% | 53% |
| Stop width, % of price (`stop_pct`) | +0.63 | +0.97 / +0.37 | 0.6% | 54% |
| Days up 4%+ on higher volume in 60 sessions (`bursts60`) | +0.75 | +1.57 / +0.17 | 0.7% | 57% |
| Where it closed in the day's range, 0-1 (`d_close_pos`) | +0.57 | +0.53 / +0.60 | 0.8% | 62% |
| 10-session low above the 10 sessions before it (1/0) (`higher_low`) | +0.56 | +0.80 / +0.37 | 0.8% | 63% |
| While that holds: close above the stock's first low, ATR (`pair_margin`) | +0.78 | -0.59 / +1.63 | 13.5% | 100% |
| Share of SPY's last 5 lower closing lows it held through (`pair_share5`) | +0.26 | +0.09 / +0.46 | 16.7% | 100% |
| Same as pair_low without the 2-session wait: SPY under its earlier low, the stock over its own (1/0) (`pair_now`) | -0.19 | +0.23 / -0.48 | 36.5% | 100% |
| Held a higher closing low when SPY closed at a lower one, last 20 sessions (1/0; blank when SPY made none) (`pair_low`) | -0.08 | +0.15 / -0.23 | 68.0% | 100% |
| Lower closing high when SPY closed at a higher one, last 20 sessions (1/0) (`pair_high`) | -0.03 | +0.27 / -0.25 | 92.5% | 100% |
