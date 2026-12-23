# Divergence follow-up: RSI + PPO, chart-style (DIVERGENCE-FOLLOWUP, 2026-12-23)

Owner questions after the review of PR #655 (`divergence-study-2026-12.md`, unmerged at the time of writing): why count
from 5 days after the high; do divergences usually resolve at the 50-day; study RSI + PPO on SPY / QQQ further; does the
bullish mirror work with a real entry. Script: `scripts/analyze_divergence_followup.py`. Output: `divergence-followup/*.txt`.

## Findings
1. **The 5-day wait was inherited, not tuned.** PR #655 defined a swing as 5 bars each side and the follow-up checks kept
   it. On stocks no wait (0, 1, 2, 3, 5, 8 bars) gives a useful gap. On indexes the wait hides the effect (finding 3).
2. **50-day: yes, usually, but confirmed highs go back too; a divergence gets there sooner.** Stocks >= 1 ATR above the
   50-day, wait 5, low within 0.25 ATR of it: in 10 sessions 49.5% v 32.5% (matched +9.5 points), 20 sessions 70.6% v
   56.9%, 40 sessions 89.0% v 84.4%. Median 11 v 18 sessions unmatched (divergences start closer: 2.2 v 2.8 ATR); 9 v 12
   for events 1-3 ATR away. Both halves agree. Ordinary days >= 1 ATR above the 50-day: 37.4% / 59.3% / 84.2%, so reaching
   the 50-day within 40 sessions is normal; divergence adds +5 points in 10 sessions matched on distance. Price made a new high before the touch
   more often than not (50-day first: 46% v 43%). After the touch, up 2 ATR before down 2 ATR: 52% v 52.5% (no difference).
   Bullish mirror (rally up to the 50-day): 52.9% v 33.2% in 10 sessions (matched +11.2), 92.3% v 88.6% in 40.
3. **SPY / QQQ "may stall" on a confirmed swing: not supported.** S&P 500 since 1962, wait 5: new high in 20 sessions 61% v
   68%, matched -1.8 (SE 5.8); 41% of random label shifts do as well. Nasdaq-100: matched +6.3 the other way. Strongest cell
   for a stall: S&P new high in 10 sessions 47% v 62%, matched -12.3 (5.7), median 13 v 6 sessions to the next high; the
   Nasdaq-100 does not repeat it (+2.0). A 24-ETF check that suggested a stall was exploratory and is not in the repo.
4. **Read at the close of the new high itself (wait 0), index divergences do carry risk.** Down 3 ATR before up 3 ATR within
   40 sessions: S&P 45% v 31.5%, Nasdaq-100 42% v 34%, Nasdaq Composite 41% v 34%; matched +10 to +12 points; higher in
   every S&P (1962-) and Nasdaq-100 (1985-) era; about 1% of label shifts match it. Exception: Composite 1985-98 (27% v
   31%). SPY itself since 1993: 39% v 34%, matched
   +5.7 (SE 6.0), matched by 17% of shifts, so not clear; QQQ since 1999: 41% v 34%, +9.3 (6.3), 7% of shifts. The indexes overlap. Six waits and several outcomes were tried, and the 1% does not correct for that.
   Overall it is under half (S&P 1978-92 55% and Composite
   1999-2009 51% are above). New highs within 20 sessions stay above 90% in both groups.
5. **Long entries after an index divergence were weaker, but not beyond luck once the grid is counted.** Table below.
6. **Bullish divergence with an entry: no useful gain.** wait 5, ledger exit (first close below the 50SMA): U&R of the
   prior low +0.02R v +0.06R without a divergence; prior-day-high break -0.13R v -0.11R; U&R of the swing low -0.09R v
   -0.05R; confirmation close -0.01R v -0.01R. At wait 2 no cell is more than 0.02R better. With the 50SMA exit used only
   after a close above it (most entries start below it): U&R +0.15R v +0.21R, prior-day-high -0.08R v +0.01R. R is raw,
   not matched on distance to the 50SMA.

| Entered within 10 sessions of a SPY divergence (wait 5) | After divergence | All other days | Worse years | Halves after divergence |
|---|---|---|---|---|
| Top 20 RS, any U&R (ledger rule) | -0.43R / 764, win 8.9%, 10R+ 2.0% | about +0.6R, 10R+ 4.0% | 7 of 9 | -0.66 / -0.23 |
| Top 20 RS, prior-day-high break | -0.19R / 1,662, win 15.3%, 10R+ 1.4% | about +0.25R, 10R+ 2.9% | 8 of 9 | -0.12 / -0.25 |

Against it: 6 windows x 3 waits x 2 indexes were tried; the best cell of the whole grid is matched by 6% to 26% of random
calendar shifts depending on the list; 29 separate runs only; the effect fades at 20 sessions for SPY wait 5 (Top 20 U&R
+0.27R). For it: nearly every cell is lower after a divergence; stops >= 0.1 ATR agree; removing price-twin days changes little.

## Definitions
Swing high = highest high of 5 bars before and `wait` bars after. First peak = the highest confirmed swing high 5-60 sessions
back. Event = higher high with a >= 2 ATR dip between. Divergence = RSI(14) (peak within a bar of the swing) and PPO(12,26)
line both lower; control ("conf") = both higher. Lows mirror it. PPO = MACD as % of the 26 EMA. Everything is read at the close
of swing + wait; the entry state for longs is the prior close. Wait 0 fires on many highs that are soon exceeded; that is what a
trader sees live. Matched = same quartile of distance below the high and above the 50-day, same year block; SE by month.
U&R = close back above the undercut low, bought at the close, stop at that day's low. Prior-day-high = bought at the break or
the open, stop at the prior day's low (a low through it the same day counts as stopped). Slippage 0.02 ATR a side.
Stocks: today's ~2,300 $1B+ names, 2016-12 to 2026-12, >= $15M a day. Survivorship: failed companies are missing.

## Rerun
```bash
# stock bars: 10y Yahoo cache as in analyze_momentum_rank.py (--bars-cache; one JSON per symbol, SPY.json included)
python3 scripts/analyze_momentum_rank.py --bars-cache /tmp/bars10y --out /tmp/mom          # writes momrank_trades.pkl
mkdir -p /tmp/idx
python3 scripts/analyze_divergence_followup.py index  --idx /tmp/idx --fetch               # ~1 min
python3 scripts/analyze_divergence_followup.py stocks --bars /tmp/bars10y                  # ~3 min; --quick ~1 min
python3 scripts/analyze_divergence_followup.py gate   --idx /tmp/idx --bars /tmp/bars10y --trades /tmp/mom/momrank_trades.pkl
```
Check figures: stocks "bear wait 5" 12910/25196, ma10 49.5 v 32.5. Gate "Top 20 U&R, SPY wait 5 K10" -0.43R / 764. Index
"GSPC all" wait 0: 714/923, against 45.2 v 31.5.

## What was dropped or corrected
- First run of the prior-day-high entry used the entry day's final low as the stop (unknown when buying) and showed +1.57R.
  Fixed to the prior day's low; the number is void.
- Independent review (fresh subagent on the PR diff, read-only; prompt: look-ahead, stops, matching, every number, owner
  patterns) found that section 4 used the later-exit rule without saying so, and that SPY / QQQ were missing from finding 4.
  Both fixed; the main session reran `index` and `stocks`. No look-ahead found.
- The chat's "RSI + PPO on SPY / QQQ daily is a fair may-stall note" is withdrawn (finding 3).
- RSI only, PPO only, the 70 rule, RSI 5+ / 10+ lower, dips of 1 / 3 / 4 ATR, look-backs of 30 / 90: in `index.txt`, no stable gap.

## Gaps
Exit mix, hold times and the full standard-metrics harness are not reported. Gate halves are 2018-21 / 2022-26 (the trade
table starts in 2018). Weekly charts and intraday not in this script. Wait-0 index sales or trims not tested as trades.
No year-by-year trade table, winners v losers,
or price-only twin for the index gate. Owner's named charts were read by hand in the session, not scored here. SEs are
clustered by month, so 40-session outcomes overlap and their SEs are probably too small. All numbers by the main session.

## App display
Nothing on the trading screens. Finding 5 fails the noise floor of working-agreement rule 15; finding 4 is an index-path fact
that has not been tested as a trade. Follow-up: SPRINT DIVERGENCE-LIVE-GATE.
