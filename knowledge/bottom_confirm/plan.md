# Market-bottom confirmation: frozen plan (2027-01-01 ~16:50 UTC, before any result)
The full plan is the doc section "Market-bottom confirmation: the plan" (Claude Doc "Google AI Pro: use it before it ends", rev 13). Its rules, copied:
- Pullback: index close <= 95% of 252-day closing high; ends at a new closing high. Candidate low = lowest close so far; each lower close replaces it.
- Rows: days 1..15 sessions after the candidate low, closing above it. Depth tiers 5-10 / 10-20 / 20+.
- Unit: the low. Per sign: first day in 1..15 it fires; control = lows where it never fired, same day count.
- Labels: held20 (no close under the low in t+1..t+20, main), held40, fwd20/fwd60 return, trade R (buy close, stop 0.1 ATR14 under the low, exit stop or 20 sessions; R on >= 0.5 ATR risk; 0.02 ATR slippage a side; no cap).
- Markets: S&P 500 main (1985+); repeat: NDX, RUT, DJI, FTSE, DAX, N225, HSI; US-only signs on the 4 US indexes; breadth 2009+ from the frozen 2,153-stock panel (survivor caveat).
- Periods: find 1985-2008; check 2009-2022; holdout 2023-2026 read once after freezing.
- ~300 signs, 8 families (price since low, volume, breadth, volatility, credit, other markets, leadership, the pullback itself), thresholds from a coarse grid set up front; every grid cell counts in the FDR.
- Baselines: B0 (odds by depth tier x day count), B-price (logistic: bounce in ATR, days since low, depth, distance from 50/200-day), Dec 19 price rule (5% off high, 3.4% off 5-day low).
- Sign passes: lift >= 1.15 with quarter-cluster bootstrap CI low > 1.0 (finding years), BH q < 0.10, same direction >= 1.05 in 2009-22, lowers B-price log loss in pullback-grouped CV, same direction in >= 5 of 8 markets. < 15 fired lows in finding years = too rare to judge.
- Combined (finding years only): greedy forward selection w/ restarts (<= 8 signs, count score), sparse logistic, LightGBM; objective = grouped-CV log-loss gain over B-price. Nulls: label shuffle within market x decade (20), random same-size sets (200), signs shifted 20 sessions later. Pass: beat 95th pct of all three nulls, +0.03 AUC over B-price in 2009-22, >= 15 pt held-odds gap top vs bottom third in the worse half of finding years, >= 1.05 on 2023-26 (soft).
- Drop: no sign beats B-price in 2009-22 -> "the price path carries it", only the price version goes forward.
- Next if passing: Top RS list entries in managed R inside vs outside the window.
- Cost: CPU; expected 0 Colab units. Balance 198.18.

## Addendum (written before any result, 2027-01-01 ~17:10 UTC)
Breadth starts 2009, VIX3M 2006, HYG 2007: a sign with < 15 fired lows in 1985-2008 is found on 2009-2015 (pooled US indexes, quarter-cluster resampling) and checked on 2016-2022; repeat rule for US-only signs 3 of 4 US indexes; two combined scores: long-history (find 1985-2008 pooled US, check 2009-2022) and modern (find 2009-2015, check 2016-2022). 2023-26 stays locked for both.

## Deviations, as run
- Control = lows not yet lit at the same day count and depth tier (what is known that evening), not "lows where it never fired" (that uses the future).
- Nulls: signs shuffled between lows in the same market and decade (not labels: the score is a gain over the price path, which needs labels intact); each low given the signs of the low ten places later (not a 20-session shift).
- Review of PR 797: cross-validation folds were grouped by pullback, but the four US indexes sell off together; regrouped by calendar-overlapping selloffs and everything rerun (first run kept in the work folder as results_v1_leakyfolds). The locked years were read again for the corrected scores.
