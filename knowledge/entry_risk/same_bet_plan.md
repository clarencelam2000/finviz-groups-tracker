# Step 1: which Picks are the same bet (fixed before running, 2027-01-01)
Question: do names that moved together (60-day SPY-residual correlation) also stop out together in the next 10 sessions? If yes, a "same bet" group badge on Picks is a real risk fact.
Lists: (a) his logged Picks history (all categories, unique tickers per date), by selector version period: v1-v2, v3, v4-v10; (b) rule-free: each date, top 300 by 126-session return among tickers with 20-day median $ volume >= $20M (drawn from the 1,629 tickers that ever appeared on Picks; caveat noted).
Dates: list dates with >= 10 forward sessions and 60 back (<= 2026-12-16).
Grouping: residual returns r - beta*r_SPY over prior 60 sessions (beta from same window, adj close); average-linkage clustering on 1 - rho, cut at rho 0.5 (sensitivity 0.4, 0.6). Groups of 1 = "alone".
Stop: entry at close of date d; stop = Low_d - 0.1*ATR14 (Wilder); stopped if any Low in d+1..d+10 <= stop. (Simplification: entry at close, not a breakout trigger.)
Metric: over ordered pairs (A,B) same date, A stopped: P(B stopped | same group) vs P(B stopped | different group); ratio = lift. Also base P(stop).
Inference: block bootstrap by ISO week (2,000 draws), 95% CI of lift.
Success (display is meaningful): lift >= 1.3 with CI lower bound > 1.0 in every list/period; reported at all three cut levels.
Drop: if lift < 1.15 or CI crosses 1 in the rule-free list, don't build the badge.

## Result of the pre-set test, and addendum (written before running the addendum)
The pre-set stop event hit a ceiling: with entry at the close and the stop 0.1 ATR under that day's low, ~80% of names are stopped within 10 sessions, so the largest possible lift is ~1.25 and the 1.3 bar could never be met. That is a flaw in my design, not a result about the stocks.
Addendum A (loss event without the ceiling): event = any close in d+1..d+10 at or below Close_d - 1.0*ATR14 (a real loss, not a tick under the day's low). Same lift, CI, periods and cuts. Bar: lift >= 1.3, CI low > 1.0.
Addendum B (co-movement): per date, z = cross-sectional standardized next-10-session SPY-residual return; mean of z_A*z_B over same-group pairs vs different-group pairs (the forward covariance of standardized moves). Reported as is, no bar.
