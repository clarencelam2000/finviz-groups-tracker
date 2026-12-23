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

## Round 2 (DIVERGENCE-STREAKS, 2026-12-23): distance, strings, weekly, trades back to 2003
Owner asks: 2/3/4/5 ATR above the 50-day; is a 5-day wait too long; SPY / QQQ weekly; strings of higher highs with falling
indicators; a clear opinion. Script `scripts/analyze_divergence_streaks.py`, output `divergence-followup/round2_*.txt`.
Everything here is read at the close of the new high (no wait) unless it says "5 days later".

7. **Extended stocks: a divergence speeds up the trip to the 50-day; a string speeds it up more.** Share at the 50-day within
   20 sessions (matched gap to highs with both indicators higher, in points):

   | At least this far above | Both higher | Both diverging | 2 steps in a row | 3+ in a row |
   |---|---|---|---|---|
   | 2 ATR | 37% | 53% (+11) | 55% (+15) | 62% (+19) |
   | 3 ATR | 34% | 49% (+12) | 52% (+16) | 57% (+19) |
   | 4 ATR | 30% | 44% (+12) | 48% (+17) | 54% (+21, n 512) |
   | 5 ATR | 27% | 38% (+11) | 44% (+17) | 53% (+25, n 181) |

   Both halves agree in every cell. Against an ORDINARY day at the same distance the plain divergence adds little (51 / 44 / 37 /
   32%); part of the gap is that strong highs go back slowly. Price came down about 3 ATR and the average rose about 2 (reviewer, 700 symbols, 3+ ATR). It is about time, not a bigger fall: average 20-session return and
   the average low over 20 sessions are about the same (3 ATR: +0.7% v +0.4%, low -2.8 v -2.7 ATR), and the
   50-day comes before a further 2 ATR gain only 2 points more often. String events use looser swings (1 ATR dip, 3 bars after) than
   the control; the reviewer's like-for-like rerun on 25y bars gives the same picture (3 ATR: +10 / +16 / +18 for 1 / 2 / 3+ steps).
8. **Weekly: larger pullbacks more often on SPY (1993-) and the Nasdaq-100 (1985-), not on QQQ or the longer S&P history, and not a top.** After a weekly new high with both diverging v
   both higher: SPY 8% drop within 13 weeks 24% v 15% (matched +8, 7% of date shifts as high), 5% drop within 8 weeks 34% v
   20%; Nasdaq-100 since 1985 8% drop 34% v 25% (+13, 4%); QQQ since 1999 24% v 25% (+4 matched, 34%); S&P since 1962 16% v
   15%. Returns 13 weeks later stay positive (SPY +1.9% v +2.7%, QQQ +2.6% v +3.4%). S&P 1962-92 goes the other way (matched -11). Shift
   shares are not corrected for five indexes x several outcomes. Weekly strings of 2+ are 19 to 43 events per index.
9. **Daily strings on indexes: no larger drop.** SPY 5% drop within 40 sessions: 30% both higher, 24% one step, 11% 2+ steps.
10. **SPY divergence as a filter for new breakouts: lower in every era, small outside 2017-21.** Top 30 RS prior-day-high breaks
    in the 10 sessions after a same-day SPY divergence -0.01R / 14,119 v +0.23R; worse in 18 of 24 years; 2003-09 -0.07R, 2010-17 -0.22R,
    2018-26 -0.34R relative to other days; 4.6% of date shifts as bad. Holds on Top 10 / 20 / 30 / 50, 3 to 20 sessions after, dips of 1 to
    3 ATR, RSI alone and PPO alone; both indicators higher is not worse (+0.25R). Gone with 10-bar swings and after 30 sessions.
    **But** 2003-17 alone (years round 1 never used): -0.15R, 9 of 15 years, 25% of shifts as bad; 2017-21 is -0.67R, 2022-26
    -0.06R; QQQ read -0.12R (22%). Strings: 2+ -0.05R v +0.20R, 3+ -0.21R v +0.19R (8 years), not steady across eras.
    The sign is on 25% of all sessions, and 2017 sits inside both the 2010-17 and 2017-21 figures.
    U&R: -0.29R relative, 11% of shifts, +0.18R in 2022-26: no claim. Round 1's Top 20 U&R -0.43R (2018-26, 5 days later) is
    +0.63R in 2003-09 and +0.29R in 2010-17: it did not repeat on older data.
11. **The billboard's QQQ overbought sign repeats on years it was not built on.** 2003-16, prior-day-high breaks relative to other days: Top 10
    -0.47R, Top 20 -0.56R, Top 30 -0.45R / 548, Top 50 -0.53R; on in only 4 years (2004, 2007, 2013, 2014 with 20+ trades), lower in 3
    (2007 flat); 6% to 18% of shifts as bad. All years 2003-26: -0.46R v +0.20R / 1,755, 9 of 10 years, 0.5% of shifts. A SPY divergence
    on top adds nothing (-0.49R with both on). U&R 2003-16: Top 30 +0.10R v +0.40R (37% of shifts), Top 20 -0.42R relative (31%): no claim.

## Round 3 (DIVERGENCE-USE, 2026-12-23): strings as trades, last 10 years first
Owner asks: can the extended-stock / string finding be used; is data back to 1999 needed. Main read 2017–26, halves 2017–21 /
2022–26, with 2003–16 as a repeat check. Same script, modes `usebuild`, `use`, `sell`, `dip`, `week10`; outputs `round3_*.txt`.

12. **Selling at a string made less than holding, because of a few very big winners.** Top 30 RS trades, sold at the close of the first 2+ string while 3+ ATR above
    the 50-day, v held to the first close under the 50-day, the stop or 120 sessions: prior-day-high breaks +4.71R v +5.36R (1,924), U&R +9.01R v +10.36R (702).
    Lower in both halves and in 2003–16 for both entries. Half off costs half of that; switching to a close under the 21EMA
    after the signal also lost (-0.44R / -0.94R over 10 years; U&R in 2017–21 alone gained, +0.27R). Levels are high because only trades that ran far enough to print
    a string count; read the gap.
    **Why it looks like it works:** selling was the better choice in 68% of the breaks and 69% of the U&Rs, saving 2.5R / 4.4R.
    In the other third it gave up 7.3R / 13.8R. A new high with both indicators HIGHER shows the same pattern (`round3_sell.txt`), so the
    string adds no sell information. **The gap sits in about 4% of trades:** 83 breakouts / 37 U&Rs reached the 120-session cap, held +31R / +52R; in the rest
    selling was better by 0.27R / 0.49R (this split uses the outcome, so it explains the gap, it is not a rule). Reviewer's rerun without the cap: gaps -0.75R /
    -1.37R. Selling was better in 3 of 10 / 4 of 10 years (breakouts 2021, 2022, 2026); 6% of month draws at or above zero; U&R 2017–21 only
    -0.19R. List size, breakouts: Top 10 -1.40, Top 20 -0.99, Top 30 -0.65, Top 50 -0.66. Tape at entry: QQQ over its 200-day -0.86R / -1.76R, under it selling was BETTER
    by +0.34R / +0.40R (334 / 132 trades; not checked further). The 1,924 trades are 663 stock-months in 306 stocks (`round3_sellcuts.txt`).
    Missing failed stocks favour holding. 3+ steps (365 / 153 trades) flips sign between halves: no claim.
13. **Buying a stretched stock on a string: weaker over 10 years, not solid.** U&R, 2-4 ATR above the 50-day, last new high in 10
    sessions: 2+ string -0.27R / 470 v both higher +0.62R / 3,339 (+0.47R without its top 3). Lower in both halves (-0.61, -1.14),
    7 of 10 years, stops >= 0.1 ATR the same. Against it: about 6 to 9% of label shuffles are as bad (their centre is -0.16R, so part of the gap is month mix); without 2020 the gap is -0.49R;
    the 1-2 ATR band goes the other way (+0.91R / 161 v -0.05R) (labels swapped between stocks
    in the same month, 300 runs), Top 20 29% and Top 10 14%, one step shows nothing (-0.07R), 3+ is milder than 2, 2003–16 shows no gap
    (-0.06R), and prior-day-high breaks -0.23R with 30%. At 4+ ATR breaks go the other way (+0.77R v +0.12R; 2003–16 -0.36R v -0.01R).
14. **Waiting for the pullback after a string: nothing extra.** U&R of the 21EMA or 50SMA within 20 sessions of a new high made 3+ ATR
    up: after a 2+ string +0.40R / 311 v +0.30R / 1,011; -0.37R without its top 3.
15. **SPY / QQQ weekly, last 10 years: no useful warning.** 8% drop within 13 weeks, diverging v both higher: SPY 24% v 19%, QQQ 32% v 27%.
    A 10% drop within 26 weeks was LESS common after a divergence (19 v 22%, 26 v 34%). Average 13 weeks later SPY +2.3% v +1.5%, QQQ
    +3.4% v +3.0%. Only 15 to 19 separate legs in each group. The SPY gap in finding 8 mostly comes from before 2017.

## Definitions
Round 3: "2+ string" = the newest new-high close with 2+ diverging steps; entry state read at the prior close, last new high no
more than 10 sessions back; a sale is at the signal day's close with 0.02 ATR slippage.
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
Round 2 (25y bars: the same symbols fetched with `theme_radar.fetch_one(sym, rng="25y", cache_dir=...)`, ~10 min):
```bash
python3 scripts/analyze_divergence_streaks.py dist   --bars /tmp/bars10y
python3 scripts/analyze_divergence_streaks.py index  --idx /tmp/idx
python3 scripts/analyze_divergence_streaks.py build  --bars /tmp/bars25y --out /tmp/tr25.pkl    # ~2 min
python3 scripts/analyze_divergence_streaks.py trades --idx /tmp/idx --bars /tmp/bars25y --trades /tmp/tr25.pkl   # Top 20/30/50; --top N for one
python3 scripts/analyze_divergence_streaks.py bar    --idx /tmp/idx --bars /tmp/bars25y --trades /tmp/tr25.pkl
```
Round 3 (~3 min to build, seconds to read):
```bash
python3 scripts/analyze_divergence_streaks.py usebuild --bars /tmp/bars25y --out /tmp/use.pkl
for m in use sell dip; do python3 scripts/analyze_divergence_streaks.py $m --trades /tmp/use.pkl; done
python3 scripts/analyze_divergence_streaks.py sellcuts --trades /tmp/use.pkl --idx /tmp/idx
python3 scripts/analyze_divergence_streaks.py week10 --idx /tmp/idx
```
Check figure: `sell`, "pdh 2+ steps 3+ ATR": n 1924, hold +5.36, sell +4.71.
Check figure: `bar`, first table, Top 30: -0.01 v +0.23, 14,119 trades. Round 2 `matched` = 50-day distance and
year block only; string swings are 5 bars before, 3 after. A string step = higher price high AND lower RSI and PPO
than the high before it, dip >= 1 ATR, highs <= 60 sessions (40 weeks) apart. Weekly swings: 3 weeks before, 2 after.
The 25y trade list ranks today's members by RS with the same gate as `analyze_picks_sources`; survivorship is
heavier in the early years (levels too high; the comparison is between days, same names).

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
table starts in 2018). Weekly charts and intraday not in this script. Wait-0 index sales or trims not tested as trades. Round 3: no account-level drawdown, groups, themes or winners v losers; overlapping trades in one stock count separately.
No year-by-year trade table, winners v losers,
or price-only twin for the index gate. Owner's named charts were read by hand in the session, not scored here. SEs are
clustered by month, so 40-session outcomes overlap and their SEs are probably too small. All numbers by the main session.

Round 3 was run by the main session. One fresh subagent, same model, reviewed it read-only (prompt: look-ahead, timing, controls, shuffles,
every number, owner patterns): it rebuilt 12 trades from raw bars with its own code (all string states and sale R matched), and its wording and context points are applied above.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Selling a stretched stock at two or more divergences in a row | +4.71R vs +5.36R held (1,924 breakouts) | Passed: halves, U&R agrees, all list sizes. Weak: selling better in 3 of 10 years, gap sits in 4% of trades, 6% of month draws | Lab only: normal new highs show the same | 2026-12-23, chat |
| The same sale when bought with QQQ under its 200-day | sold +4.02R vs held +3.68R (334); U&R +6.19R vs +5.79R (132) | Not run: halves, noise, top trades. A cut found after the fact | Lab line; SPRINT SELL-WEAK-TAPE | 2026-12-23, chat |
| Buying a dip 2 to 4 ATR above the 50-day after such a string | −0.27R vs +0.62R (470) | Passed: halves. Failed: noise on most list sizes, 2003–16, 1 to 2 ATR band goes the other way | Lab only | 2026-12-23, chat |
| Back at the 50-day within 20 sessions after a string, 3+ ATR up | 52% vs 34% after a normal new high, 44% any day | Passed: halves, distance bands. No entry made money from it (finding 14) | Lab only | 2026-12-23, chat |
| SPY / QQQ weekly divergence, last 10 years | 8% drop in 13 weeks: SPY 24% vs 19%, QQQ 32% vs 27% | Failed: few legs (15 to 19), 26-week drops go the other way | Lab only | 2026-12-23, chat |
| SPY daily divergence, then Top 30 breakouts | −0.01R vs +0.23R (14,119) | Passed: noise on the full span (4.6%). Failed: 2003–17 alone 25%, 2022–26 near nothing | Not on the billboard | 2026-12-23, chat |
| QQQ overbought sign on 2003–16, breakouts | −0.23R vs +0.23R (548) | Lower on every list size; 6 to 18% of shifts as bad, 4 active years | Already on the billboard; SPRINT BILLBOARD-QQQ-2003 parked | 2026-12-23, chat |
