# Market breadth study: DeanFi's advance-decline data, Nasdaq-100 washouts and overheat (2026-12-21)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

**Owner ask (2026-12-21):** take a deep look at https://github.com/DeanFinancials/deanfi-data/tree/main/advance-decline,
every data set in it, every way we can use it. Starting idea, his: *"constituents of the QQQ under their 50
moving average … if that is under like 20 or something, or under in the teens or under 10, that's commonly a
pretty good way to know that everything is washed out. And at least in the short term, we should expect the
selling to decrease because there are no more sellers left."* Build the best of it into the app.

Study ID `BREADTH-STUDY`; app feature `MARKET-BREADTH`. Code: `scripts/market_breadth.py` (definitions),
`scripts/breadth_bars.py` (bar cache), `scripts/analyze_market_breadth.py` (index events + stock trades),
`scripts/analyze_market_breadth_gates.py` (stock-entry gates, robustness, sibling, thesis, exits),
`scripts/market_breadth_live.py` (the app's evening file). Outputs: `knowledge/market_breadth/`.

## Headline

1. **Late overheat (a breadth reading) hurt index-member entries; on the list the app picks from it is mixed;
   a price version hurt every list.** Rechecked after review (§ 4b). On index-member Top 20 RS, 80%+ of
   Nasdaq-100 names above their 50-day with no washout (a close under 20%) in 120 sessions: undercut-and-rally
   **−0.44R** a trade (1,261, 3 of 15 years positive), prior-day-high breaks −0.28R. On the radar **Top 30 RS
   list the app uses**, undercut-and-rally made **+0.23R vs +0.23R** for the list (451 trades), but +0.09R
   without its best trade (NIO, +61R), below the list in 4 of 7 years, −0.17R in 2022–26; prior-day-high
   −0.03R vs +0.09R (below the list in 6 of 7 years); on the Top 20 list +0.06R vs +0.21R. With the 21 EMA exit
   it read higher than the list (+0.51R vs +0.17R). The price-only twin the reviewer proposed, **QQQ RSI(14) >
   70 with no 8% QQQ drawdown in 120 sessions**, is negative on every list, setup and exit: Top 30
   undercut-and-rally **−0.19R vs +0.23R** (555, below the list in all 6 years it occurs), prior-day-high
   **−0.57R vs +0.09R** (1,112, negative in all 6 years, month bootstrap 0.00). It is on 6% of sessions since
   2017 and overlaps late overheat only partly (Jaccard 0.31). Late overheat without the twin was positive on
   the app's list. QQQ itself did about as well as on any day after the first close over 85 or 90.
2. **The owner's washout marks the zone, not the low.** First close under 20% (56 times since 2004): QQQ's
   60-session return beat the all-sessions average by +3.2 points, but it fell a further 6.0% on average inside 20
   sessions (MAE20), and buying that close with a stop under the 10-day low lost −0.85R. Under 10 (30 times)
   is not better: 2008, March 2020 and 2022 kept falling.
3. **Selling eases from the panic, not to normal.** In the 5 sessions after the first close under 20, QQQ's
   summed down days were −4.02% vs −6.12% in the 5 before (lighter in 79% of cases), but the 5 before always
   hold the selloff that made the reading. Against the fair control, any week with QQQ 10%+ off its high
   (−3.55%), selling after a washout was slightly heavier, and well above an ordinary week (−2.21%). The episode's lowest close came within 5 sessions in 59% of cases, a median 2.3% lower, after a
   median 4 sessions. Under 10: 50% within 5 sessions, median −3.3%.
4. **For his stock entries the washout window helps a little, and a price rule does as well.**
   Entries within 20 sessions after a close under 20: **+0.18R** (uar_pdl, 4,930 trades) vs +0.09R for all,
   15 of 20 years better; on the app's radar list +0.40R vs +0.28R. "QQQ was 8% off its 52-week closing high
   in the last 20 sessions" gives +0.21R. Under 25 is best (+0.28R); under 10 is worse (−0.10R).
5. **Turns and thrusts beat the dip for an index trade** (but the thrust adds little over any pullback and nothing on
   the app's list: § 4d). "Under 15, then back over 20" +0.40R a QQQ trade
   (51, half won, 12 of 19 years); "under 20 to over 60 within 15 sessions" (a breadth thrust, 25 times):
   QQQ up 20 sessions later 76% of the time, MAE20 only −2.9%, +0.51R, 14 of 18 years.
6. **DeanFi's files are a good live feed and a poor history.** Everything is rebuilt from today's S&P 500
   list every 15 minutes, past values are rewritten (17% of dates moved > 2 points on % above the 200-day),
   and the A/D line's level restarts each download window. Its git history, though, is an intraday archive
   (4,849 snapshots since Nov 2025).

What shipped (PR, owner tier): a **Market breadth** card on Today (Nasdaq-100 and S&P 500: % above the
20/50/200-day, up/down, last washout and how long ago, last thrust, a run of 80%+, a 1-year chart, a live S&P
500 line from DeanFi in market hours), the evening job that writes it, and a Lab section with the results.
Facts only on the card; backtest numbers in the Lab tab.

## 1. Data set coverage (every file in the folder)

| File | What it holds | History | Used? | How |
|---|---|---|---|---|
| `daily_breadth.json` | latest S&P 500 session: advances/declines, up/down volume, near 52-week high/low counts, % above 20/50/200-day | 1 session, refreshed every 15 min 8am–5pm ET + post-close | **Yes** | the card's live S&P 500 line (client-side fetch from raw.githubusercontent.com, CORS open); the evening job stores its latest reading as a cross-check |
| `ad_line_historical.json` | advances, declines, net, A/D line | 501 sessions (Dec 2024 →) | Checked, not used live | our rebuild matches its advances at 0.998 correlation (median 6 names off); its A/D line level restarts at 0 per download, so use net advances |
| `ma_percentage_historical.json` | % above 20/50/200-day | 303 sessions | Checked, not used live | our rebuild: corr 0.999 / 0.998 / 0.990; DeanFi reads ~1 / 1.5 / 3 points higher (dividend-adjusted prices lower old averages) |
| `highs_lows_historical.json` | % within 1% of the 52-week high / low (intraday high/low, 252 rows) | 302 sessions | Checked | corr 0.993 / 0.984 with our rebuild; "near" ≠ "new" high |
| `volume_metrics_historical.json` | up / down / total volume, up-volume % | 60 sessions | Checked | corr 0.999 with our rebuild |
| `README.md` | update schedule, access URL (r2.deanfi.com, blocked from our cloud sessions; raw.githubusercontent.com works) | — | read | |

The audit (`knowledge/market_breadth/deanfi-audit.md`, by a subagent) read DeanFi's collector code
(`deanfi-collectors/advancedecline`, file:line cited there): today's Wikipedia S&P 500 list for all history
(survivorship; GOOG/GOOGL and other share classes count twice, 503 names), yfinance `auto_adjust=True`,
SMA of adjusted closes with "above" = strictly greater, a name too young for an average counted "not above"
but kept in the denominator, intraday readings use the live partial bar, everything recomputed each run.
Revisions (first after-close read vs today's file): % above 50-day median 0.65 points, p90 1.6, 5% of dates
over 2 points; % above 200-day 17% over 2 points; single dates moved up to 54 points (2026-07-28 17.5 → 71.9)
when a run priced few names. Two price caches disagreed Sep 9 – Nov 18 2026 and the published history flipped
twice a day for ten weeks. **So the history files are not as-of-the-day.** Defects to filter in the archive:
1,008 snapshots priced < 500 names (9 under 100), filter `total_stocks >= 495`.

**Other DeanFi folders (out of scope, deferred):** implied-volatility (15-min ATM IV for VIX, SPY/QQQ/IWM/DIA
and 11 sector ETFs; its git history is an intraday IV archive since Nov 2025) and etf-fund-flows (daily ETF
creations/redemptions, 250 days) are worth a later look; major-indexes, meanreversion, economy-breadth
(FRED macro, not stock breadth), supportresistence, whale trades, fundamentals and news are low value for us.

## 2. Method

- **Rebuild, not DeanFi's history.** DeanFi has no Nasdaq-100 and 1–2 years of revised S&P 500 history, too
  few washouts to test a level. We rebuilt the same measures (`scripts/market_breadth.py`) from Yahoo daily
  bars, 2000 → 2026-12-18, with **point-in-time members**: Nasdaq-100 from jmccarrell/n100tickers (2003 →,
  replays every dated change, checked TSLA 2013, ARM 2024, PLTR/MSTR/AXON Dec 2024; committed as
  `data/market/ndx_membership.csv`), S&P 500 from fja05680/sp500 `sp500_ticker_start_end.csv` (committed as
  `data/market/sp500_membership.csv`). Yahoo no longer serves many delisted members: coverage of the
  members of each date is ~46–58% in 2003–08, 61–70% 2009–15, 76–90% 2016–19, 90%+ since 2020 (both indices).
  The early years lean to survivors (survivors are stronger, so early washout readings are less deep).
- **Definitions** (per session, members with a close that day): % above N = close strictly above its own
  simple N-session average (N = 20/50/200); a name with fewer than N closes counts "not above" (DeanFi's rule);
  adv/dec vs the prior close; near high = close ≥ 0.99 × highest intraday high of 252 sessions (DeanFi's);
  new high/low = a 252-session closing high/low; McClellan = EMA19 − EMA39 of 1000·net/(adv+dec); Zweig EMA =
  EMA10 of adv/(adv+dec); up-volume % = up volume ÷ (up + down volume).
- **Index events** (`analyze_market_breadth.py`): one per episode, read at the close; forward QQQ (Nasdaq-100
  breadth) or SPY (S&P 500) returns 5/10/20/40/60 sessions vs every session since 2004, MAE/MFE over 20
  sessions, and a managed ETF trade (entry at the signal close + 0.02 ATR, stop 0.1 ATR under the 10-session
  low, exit at the first close under the 21 EMA after a close above it, 60 sessions max, 0.02 ATR slippage).
- **Stock entries** (`stock_trades`, the main read, working agreement rules 7/8/10): every S&P 500 /
  Nasdaq-100 member on the entry date, Focus gate at the prior close (0 < (close − SMA50)/ATR ≤ 4, $15M+/day,
  within 20% of the 52-week closing high), top 20 by the radar's RS raw score at the prior close; entries
  `uar_pdl` (undercut & rally of the prior low, stop = the day's low) and `pdh` (prior-day-high break, stop =
  prior low); exits a close under the 50 SMA (main) or 21 EMA; 0.02 ATR slippage a side, no cap; every trigger
  its own trade; 2005–2026, 79,402 trades. Market condition read at the session BEFORE entry (no look-ahead).
- **Sibling** (owner pattern 8): the same trades on the app's radar list (2,302 names today, 2016–2026,
  survivorship), and "radar breadth" (% of radar names above their 50-day) as the gate.
- **Checks**: `eval_harness.distribution` EV notes on every row (halves for the index-member trades are
  2005–15 / 2016–26; radar trades 2016–21 / 2022–26), per-date means, `robustness_cuts.suite` (odd/even years,
  leave one year out, 6-month blocks, month bootstrap, random halves, drop top 1/3/5 names), dose curves.

## 3. Index-level results (QQQ after Nasdaq-100 breadth signals, 2004–2026)

Full tables: `knowledge/market_breadth/events_ndx.md` and `events_spx.md`. Baseline: QQQ +1.14% over 20
sessions (up 64%), MAE20 −3.91%; managed trade every 5th session +0.23R.

| Signal (Nasdaq-100 % above 50-day) | Events | Excess 20 / 60 (pp) | Up at 20 | MAE20 | Managed R | Win | Years + |
|---|---|---|---|---|---|---|---|
| first close under 25 | 70 | +0.84 / +1.74 | 65% | −5.8% | −0.55 | 23% | 6/21 |
| first close under 20 (owner's level) | 56 | +1.16 / +3.22 | 66% | −6.0% | −0.85 | 23% | 7/21 |
| first close under 15 | 44 | +1.80 / +4.31 | 68% | −5.7% | −1.09 | 23% | 5/18 |
| first close under 10 | 30 | +0.43 / +2.19 | 67% | −5.9% | −1.24 | 17% | 2/13 |
| under 20, then back over 25 | 67 | +1.25 / +2.09 | 70% | −5.1% | +0.29 | 48% | 15/21 |
| under 15, then back over 20 | 51 | +0.98 / +1.77 | 63% | −5.3% | +0.40 | 51% | 12/19 |
| thrust: under 20 → over 60 within 15 sessions | 25 | +1.96 / +2.02 | 76% | −2.9% | +0.51 | 72% | 14/18 |
| Zweig breadth thrust | 48 | +0.04 / −0.23 | 75% | −4.1% | +0.10 | 44% | 9/18 |
| first close over 85 | 58 | −0.55 / +0.69 | 62% | −3.6% | +0.09 | 40% | 11/20 |

Index-level exits: after the first close over 85 (58), QQQ +0.6 / +2.3 / +4.2% over 20/40/60 sessions vs
+1.1 / +2.3 / +3.5% for all sessions, MAE40 −5.1%; over 90 (27) +1.6 / +4.4 / +4.6% (`part_exits.md`). No drawdown
avoided: **breadth overheat is not a reason to sell the index.** The "dip" rows lose in managed R because the
stop under the 10-session low sits close and the selling usually goes on (losses average −2.7R: gaps through
the stop, e.g. 2025-04-07 −9.8R).

## 4. Stock entries (the owner's setups) by market breadth at the prior close

Exit a close under the 50 SMA. Full table (both exits, all conditions, share of sessions on):
`knowledge/market_breadth/part_gates.md`; generated report `report.md`.

| Rule (prior close) | Setup | Trades | R | Per date | Win | Avg win / loss | 10R+ | Halves | Years + | Sessions on |
|---|---|---|---|---|---|---|---|---|---|---|
| all | U&R prior low | 22,757 | +0.09 | +0.07 | 15% | 7.2 / −1.18 | 3.2% | +0.10 / +0.08 | 10/22 | 100% |
| within 20 of NDX % above 50 < 20 | U&R prior low | 4,930 | **+0.18** | +0.29 | 19% | 5.8 / −1.17 | 3.4% | +0.06 / +0.31 | 14/20 | 23% |
| QQQ ≥ 8% off its high within 20 (price control) | U&R prior low | 9,244 | +0.21 | +0.25 | 17% | 6.7 / −1.16 | 3.7% | +0.18 / +0.24 | 14/21 | 41% |
| NDX % above 50 ≥ 80 | U&R prior low | 4,085 | −0.12 | −0.15 | 13% | 7.2 / −1.21 | 3.2% | −0.07 / −0.19 | 6/21 | 17% |
| ≥ 80 and no washout in 120 (late overheat) | U&R prior low | 1,261 | **−0.44** | −0.43 | 9% | 7.1 / −1.20 | 2.1% | −0.44 / −0.43 | 3/15 | 5% |
| ≥ 80 and a washout within 60 (early overheat) | U&R prior low | 1,959 | −0.14 | −0.26 | 14% | 6.9 / −1.25 | 3.3% | −0.21 / −0.05 | 5/20 | 8% |
| QQQ RSI(14) > 70 (price control) | U&R prior low | 2,512 | −0.09 | −0.12 | 11% | 9.2 / −1.24 | 3.3% | +0.21 / −0.36 | 6/20 | 11% |
| the app's follow-through-day window | U&R prior low | 5,446 | +0.07 | +0.10 | 16% | 6.8 / −1.18 | 3.4% | +0.01 / +0.12 | 10/21 | 24% |
| all | prior-day-high break | 56,629 | −0.02 | −0.12 | 18% | 4.7 / −1.03 | 2.1% | +0.01 / −0.06 | 10/22 | 100% |
| within 20 of a washout | prior-day-high break | 13,433 | +0.12 | −0.03 | 22% | 4.2 / −1.02 | 2.0% | +0.11 / +0.12 | 12/20 | 23% |
| late overheat | prior-day-high break | 3,041 | **−0.28** | −0.32 | 13% | 4.7 / −1.05 | 1.5% | −0.19 / −0.40 | 3/15 | 5% |
| QQQ RSI(14) > 70 | prior-day-high break | 6,149 | −0.24 | −0.22 | 14% | 4.8 / −1.06 | 1.7% | −0.07 / −0.37 | 4/20 | 11% |

Robustness (`part_robust.md`): late overheat beat the base in 2/14 (uar) and 2/15 (pdh) years and 4/17 and
4/19 six-month blocks, month bootstrap P(rule beats base) 0.00 / 0.00, dropping its top 5 names leaves
−0.65 / −0.39 edge. Washout window: bootstrap 0.80 / 0.92, blocks 24/30 and 25/31. Plain ≥ 80: bootstrap
0.05 / 0.25, 6/33 and 9/36 blocks. Dose: washout window 5/10/15/20 sessions all
+0.15–0.18R, fading at 30–40; washout level under 25 +0.28R, under 30 +0.26R, under 10 −0.10R (deeper is
worse for entries); overheat is not a straight line: 80–90 −0.22R, 90+ +0.34R (777 trades, 5/14 years).

Breadth vs a price rule (working agreement § 3, "does our filter beat a simpler one?"): **for the washout,
no** — QQQ 8% off its high within 20 sessions matches it, and they agree most of the time ("washout without
an 8% QQQ drop": +0.62R but 314 trades from 8 episodes, mostly March 2007; don't size on it). **For overheat,
no either** (corrected 2026-12-21, § 4b): this paragraph first said the late-overheat split "is what breadth
adds", but no price version of it had been tested. The reviewer's price twin (QQQ RSI > 70 and no 8% QQQ
drawdown in 120 sessions) was also negative on index members (undercut-and-rally −0.18R vs −0.44R for late
overheat; prior-day-high −0.43R vs −0.28R, 2005–26) and is the consistent negative on the app's list, where
late overheat is mixed.

**Sibling, the radar list** (`part_sibling.md`; 2,302 names, 39,500 trades 2016–26, today's members): the
washout window replicates (uar +0.40 vs +0.28 rest, 8/10 years; pdh +0.35 vs +0.10, 9/10). Plain overheat
flips sign (NDX ≥ 80: +0.68 vs +0.25, bootstrap 0.91) because of 2021 and 2024 (RIOT, PLUG, DQ, NIO, NVDA).
Late overheat stays below the rest: uar +0.20 vs +0.31 (beat the base 1 of 6 years, drop the top name
−0.25 edge), pdh −0.11 vs +0.17 (1 of 7). The index-member trades since 2016 read plain ≥ 80 −0.19R and late
overheat −0.43R, but index members inside the radar run did well at ≥ 80 too (uar +1.25R vs +1.04R, 151
trades). So the flip comes from which stocks each run picks (top 20 RS among ~2,300 names vs ~550), not
from index membership: the wider list's leaders are higher-momentum names, and the 2020–21 and 2024 runs
favoured them. Survivorship of today's list inflates the 2020–21 mania tail. Radar breadth tracks NDX breadth
(corr 0.87); its ≥ 80 reading looked strong (+1.87R) but from ~9 episodes.

## 4b. Late overheat on the app's list (review follow-up, BREADTH-LATE-OVERHEAT-CHECK, 2026-12-21)

**Why:** a review (relayed by the owner) pointed out that the −0.44R headline was on index-member Top 20 RS,
whose own base is only +0.09R, while the sibling radar run already read +0.20R vs +0.31R. It asked for the
cut on the list the app actually picks from, a price-only twin, and the harness pillars
(`knowledge/eval-metrics-harness.md` § 4, market-wide gate row, added by PR #635).

**Lists** (`scripts/analyze_late_overheat.py`; all after the same Focus gate at the prior close: 0 < (close −
SMA50) / ATR ≤ 4, $15M+/day, within 20% of the 52-week closing high):
- **radar Top 30** (main read): the deployment replica of the Picks `top_rs` bucket
  (`analyze_picks_sources.build_sets` `live_rs_top30`): rank on the **prior day's** RS rating among today's
  ~2,300 radar names above their 50 SMA, $15M+/day, within 20% of the high; take 30 (selector v9, 2026-12-17).
- **radar Top 20**: the same with 20 (the review's number; selector v7–v8).
- **index Top 20**: PR #634's list (raw RS among S&P 500 / Nasdaq-100 members on the date), reported 2017+
  next to the radar lists and 2005+ as in PR #634.
- Gaps: no market-cap history, so the app's $2B floor is replaced by the $15M/day floor every earlier study
  used; the radar names are today's members (survivorship).
- Timing: the list is built in the evening from the radar file of the session before, so on the entry day
  the RS rank is two sessions old (as deployed); the Focus gate and the market reading are at the prior close.
- One-group universe: every radar name is eligible (the earlier `analyze_picks_sources` runs dropped names
  in industries with fewer than 5 priced members and theme-only names), which is closer to the app.

Trades 2017-01 → 2026-12, every trigger its own trade, 0.02 ATR slippage a side, uncapped. Each trade's R
was rebuilt from the bars and matched the list builder's R on every trade (recompute check in the output).

**Main read, radar Top 30, exit a close under the 50 SMA** (both exits and all lists:
`knowledge/market_breadth/late_overheat.md`):

| Condition (prior close) | Setup | Trades | R | Per date | Win | Avg win / loss | 10R+ | 2017–21 / 2022–26 | Years + | Losing run | MAE mean (ATR) | E-ratio 20d | Summed-R max DD | Trades a month (active / span) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all (base) | U&R prior low | 10,821 | +0.23 | +0.26 | 15% | 8.3 / −1.16 | 3.4% | +0.23 / +0.22 | 6/10 | 176 | −0.62 | 1.24 | −1,124R | 90 / 90.2 |
| late overheat | U&R prior low | 451 | +0.23 | +0.31 | 12% | 9.9 / −1.15 | 4.4% | +0.29 / −0.17 | 5/7 | 49 | −0.63 | 1.14 | −106R | 28 / 3.8 |
| NDX % above 50 ≥ 80 | U&R prior low | 1,142 | +0.48 | +0.44 | 14% | 10.4 / −1.15 | 4.7% | +0.58 / +0.18 | 4/9 | 72 | −0.60 | 1.37 | −220R | 30 / 9.5 |
| **QQQ RSI > 70, no 8% drawdown in 120** | U&R prior low | 555 | **−0.19** | −0.33 | 8% | 10.2 / −1.13 | 2.5% | −0.10 / −0.89 | 2/6 | 54 | −0.66 | 0.89 | −235R | 29 / 4.6 |
| QQQ ≥ 3 ATR over 50 SMA, no 8% drawdown in 120 | U&R prior low | 1,045 | −0.17 | −0.27 | 10% | 9.1 / −1.15 | 2.5% | −0.17 / −0.16 | 2/7 | 126 | −0.64 | 0.92 | −342R | 44 / 8.7 |
| all (base) | prior-day-high break | 24,169 | +0.09 | −0.01 | 17% | 5.6 / −1.04 | 2.6% | +0.21 / −0.02 | 6/10 | 232 | −0.87 | 1.26 | −3,068R | 201 / 201.4 |
| late overheat | prior-day-high break | 968 | −0.03 | −0.16 | 16% | 5.4 / −1.05 | 2.7% | +0.06 / −0.59 | 2/7 | 77 | −0.89 | 1.43 | −351R | 60 / 8.1 |
| NDX % above 50 ≥ 80 | prior-day-high break | 2,539 | +0.12 | −0.01 | 17% | 5.9 / −1.03 | 2.6% | +0.24 / −0.24 | 4/9 | 62 | −0.85 | 1.48 | −363R | 67 / 21.2 |
| **QQQ RSI > 70, no 8% drawdown in 120** | prior-day-high break | 1,112 | **−0.57** | −0.61 | 9% | 4.4 / −1.04 | 1.2% | −0.59 / −0.44 | 0/6 | 86 | −0.92 | 0.79 | −652R | 56 / 9.3 |
| QQQ ≥ 3 ATR over 50 SMA, no 8% drawdown in 120 | prior-day-high break | 2,241 | −0.45 | −0.49 | 11% | 4.5 / −1.04 | 1.4% | −0.44 / −0.51 | 0/7 | 143 | −0.92 | 0.93 | −1,061R | 93 / 18.7 |

21 EMA exit, same list: base +0.17 (U&R) / +0.02 (pdh); late overheat +0.51 / +0.12; twin −0.14 / −0.45.

**Every list, R a trade (50 SMA exit / 21 EMA exit), base next to each:**

| List | Setup | Base | Late overheat | Twin: QQQ RSI > 70, no 8% drawdown in 120 |
|---|---|---|---|---|
| radar Top 30 (app) | U&R prior low | +0.23 / +0.17 | +0.23 / +0.51 (451) | −0.19 / −0.14 (555) |
| radar Top 30 (app) | prior-day-high | +0.09 / +0.02 | −0.03 / +0.12 (968) | −0.57 / −0.45 (1,112) |
| radar Top 20 | U&R prior low | +0.21 / +0.14 | +0.06 / +0.50 (297) | −0.13 / −0.10 (362) |
| radar Top 20 | prior-day-high | +0.11 / +0.01 | +0.07 / +0.21 (631) | −0.63 / −0.48 (713) |
| index Top 20, 2017+ | U&R prior low | +0.03 / −0.01 | −0.43 / −0.37 (558) | −0.26 / −0.39 (628) |
| index Top 20, 2017+ | prior-day-high | −0.08 / −0.09 | −0.40 / −0.39 (1,333) | −0.43 / −0.36 (1,558) |
| index Top 20, 2005+ | U&R prior low | +0.09 / −0.01 | −0.44 / −0.46 (1,261) | −0.18 / −0.41 (864) |
| index Top 20, 2005+ | prior-day-high | −0.02 / −0.09 | −0.28 / −0.39 (3,041) | −0.43 / −0.40 (2,114) |

**By year, radar Top 30, 50 SMA exit, twin vs the list that year:** U&R 2017 +0.33 vs +0.73, 2018 −0.52 vs
−0.30, 2019 +0.11 vs +0.24, 2020 −1.00 vs +1.07, 2021 −0.60 vs −0.45, 2024 −0.89 vs +1.05 (below the list in
all 6 years); prior-day-high −0.46 / −0.58 / −0.30 / −0.95 / −0.86 / −0.44 (negative in all 6). Late
overheat U&R by year (list in brackets): 2017 +0.19 (+0.73), 2018 −0.46 (−0.30), 2019 +0.31 (+0.24), 2020
+0.75 (+1.07), 2021 +0.59 on 11 trades (−0.45), 2023 −0.82 (+0.42), 2024 +12.01 on 3 trades (+1.05): below the
list in 4 of 7 years; without its best trade (NIO 2020-10-13, +61R) +0.09R. Prior-day-high: below the list
in 6 of 7 years. The twin without its best trade (NVDA 2017-05-08, +106R): U&R −0.38R. All by-year rows:
`late_overheat.md` § By year.

**Robustness** (`robustness_cuts.suite`, base = all trades of the list and setup, 50 SMA exit), radar Top 30:
twin U&R edge −0.42, halves −0.32 / −1.11, odd/even years −0.12 / −0.99, beat the base 0 of 6 years, 1 of 8
six-month blocks, month bootstrap P(rule beats base) 0.02, dropping its top 5 names −0.82; twin prior-day-high
edge −0.66, halves −0.79 / −0.42, 0 of 6 years, 1 of 8 blocks, bootstrap 0.00. Late overheat U&R edge +0.00,
bootstrap 0.48, 2 of 6 years; prior-day-high edge −0.13, bootstrap 0.30, 1 of 7 years.

**Dose (ours), radar Top 30, 50 SMA exit, U&R / prior-day-high:** RSI > 65 −0.06 / −0.45; RSI > 70 −0.19 /
−0.57; RSI > 75 −0.14 / −0.62. Calm 60 sessions −0.32 / −0.41; 120 −0.19 / −0.57; 250 −0.08 / −0.50 (106 / 244
trades). 10% drawdown instead of 8%: −0.21 / −0.57. QQQ RSI > 70 alone (no calm cut): −0.06 / −0.23, so the
calm part matters, mostly for the undercut-and-rally entry.

**Breadth vs the twin, split:** both on (2.6% of sessions since 2017): U&R −0.29R, prior-day-high −0.56R;
late overheat without the twin: +0.87 / +0.44 (202 / 507 trades); the twin without late overheat: −0.11 /
−0.58 (306 / 651). On the app's list the damage follows QQQ's RSI after a calm run, not the breadth reading.

**What this changes:** the late-overheat headline (−0.44R) holds on index members. On the list the app
picks from it is mixed (at the list's average on undercut-and-rally only with one +61R trade, under it on
breakouts, above it with the 21 EMA exit), and the price twin is the reading that lines up with worse entries.
Where the twin's losses come from: fewer winners (8–9% win vs 15–17%) and smaller ones on breakouts (avg win
4.4R vs 5.6R), with E-ratio under 1 over 20 sessions (0.79–0.89 vs 1.24–1.26). The worst low while in the
trade is a little deeper (MAE mean −0.66 vs −0.62 ATR on undercut-and-rally, −0.92 vs −0.87 on breakouts); its
median in R is −1.0 everywhere, since a losing trade stops at about −1R. `BREADTH-ENTRY-GATE` (a Picks note) stays an owner call; if it
is built, the twin, not breadth, is the reading the tests support.

**Low confidence:** the twin is on in ~19 short runs since 2017 (6 calendar years: 2017, 2018, 2019, 2020,
2021, 2024), so its 2022–26 half is one episode (mid-2024). The RSI 70 / 8% / 120 numbers came from the
review before any test, which helps; the dose rows are ours. Survivorship of today's radar names and the
missing $2B floor (above) apply.

## 4c. The twin's settings swept (TWIN-SWEEP, owner ask 2026-12-21)

**Why:** § 4b checked the twin one setting at a time. The owner asked whether other values of the RSI level,
the calm stretch and the Top N would hold up, read as monotonic curves. `scripts/analyze_overheat_twin_sweep.py`
crosses QQQ RSI(14) above 55 / 60 / 65 / 70 / 75 / 80 (or any) × calm 0 / 30 / 60 / 90 / 120 / 180 / 250
sessions × drawdown 6 / 8 / 10 / 12% × the radar Top 10 / 20 / 30 / 50 (same deployment replica as § 4b),
both setups and both exits, 2017–26. Each cell's **edge** = its R minus the list's own R. A noise line comes from
rolling the cell's on-sessions to 200 random places in the calendar (same number and length of runs): a cell
"clears noise" when its edge is below the 5th percentile. Full curves and grids: `knowledge/market_breadth/
twin_sweep.md`; every cell: `twin_sweep.csv`.

**Prior-day-high breaks: worse step by step, not one lucky cell.** Top 30, 50 SMA exit (list +0.09R), calm 120,
8% drop, edge by RSI level: 55 −0.27, 60 −0.43, 65 −0.54, 70 −0.66, 75 −0.71, 80 −0.74 (65–75 clear noise).
By calm length at RSI 70: none −0.32, 30 −0.44, 60 −0.51, 90 −0.53, 120 −0.66, 180 −0.69, 250 −0.59 (30–120
clear noise; 180 and 250 rest on 7 and 5 runs).
From RSI 60 up, both halves are negative in every one of those cells (at RSI 55 the 2022–26 half is
+0.33), and the cells sit under the list in 6 of 6 years at the review's setting and 6–8 of 7–9 years at the
looser ones.
Same sign and clears noise on every list, strongest on the shortest: −0.80 / −0.73 / −0.66 / −0.53 for Top 10 /
20 / 30 / 50. A 6, 8 or 10% drop reads about the same (−0.59 / −0.66 / −0.66); 12% (which counts smaller dips as
calm) is weaker (−0.46). Along RSI the edge deepens steadily on every list. Along calm it is less tidy: Top 10/20
are flat to 90 sessions and step down at 120 (Top 10 −0.33 / −0.39 / −0.34 / −0.31 / −0.80 for calm 0–120), and
Top 50 moves within −0.35 to −0.53. So the review's cell (RSI 70, calm 120, 8%) sits at that step, not inside a plateau; the calm
length matters mainly at Top 20/30.

**Undercut-and-rally: negative from RSI 60 up, flatter and noisier.** Top 30, 50 SMA exit (list +0.23R),
calm 120: RSI 55 +0.10, 60 −0.31, 65 −0.29, 70 −0.42, 75 −0.37, 80 −1.40 (54 trades). Most of these do not
clear the noise line (its 5th percentile is about −0.5); the ones that do are RSI 60–70 with a calm run of
30–60 sessions, and RSI 80. Halves
are negative from RSI 60 up. Read it as "worse, less sure" for this entry.

**The pieces** (Top 30, U&R / breakouts, 50 SMA exit): calm alone (any RSI, no 8% drop in 120 sessions, 5 runs)
is not bad: +0.26 / +0.06 edge. QQQ RSI > 70 alone (calm 0) already costs −0.28 / −0.32 on 64 runs, though
neither clears noise on its own (5th percentiles −0.39 / −0.33); the calm stretch deepens it. So the hurt comes from
QQQ being short-term overbought, and more so after a long calm run.

**Rested leg** (`knowledge/market_breadth/rested_twin.md`; the label's trades rebuilt with
`analyze_rested_leg_features.py`, Top 20 RS n 522, +3.27R, = the study's check figure): the twin is too rare
there to say anything, 2 trades (the label starts mid-2018 and the twin's biggest year was 2017). Plain QQQ
RSI > 70 at the prior close covers 50 of the 522: **−0.29R vs +3.65R** for the other 472 (50 SMA exit; 21 EMA
exit −0.19R vs +1.34R), 3 of 7 years positive, 2 of the 50 at 10R+. Inside the card's on state (QQQ above its
200-day) it is the same 50 trades: −0.29R vs +4.03R. Why so little overlap (end of `rested_twin.md`): rested legs cluster in rebounds after a correction (101 / 104 / 92 Top 20 RS trades in 2020 / 2025 / 2026, when the twin was on 0 sessions in 2025–26 and only Jan–Feb in 2020); about 16 overlaps were expected if the two were unrelated, 2 were seen; the 50 RSI > 70 trades came a median 48 sessions after an 8% QQQ drop. That is the one reading worth a look for the rested leg,
with low confidence: 50 trades in a payoff that lives on a few 10R+ winners.

**Low confidence:** the noise line is wide (±0.5R) because any condition on a few percent of sessions picks
up whatever those weeks did; 2022–26 has one episode (May–Jul 2024) at the review's cell, and looser cells
(calm 60/90, RSI 60) add late 2025; cells above RSI 75 or calm 180 rest on 5–8 runs. "Clears noise" is a
one-sided 5% test repeated over 2,784 correlated cells, so some stars are chance: we report curves and did not
pick a best cell. "Years under" counts a year even when the cell has one trade in it. Settings: `NOISE_SHIFTS`
200 shifts, `NOISE_MIN_SHIFT` 60 sessions, `NOISE_SEED` 11, `MIN_CELL_TRADES` 30 for a half's edge. QQQ readings
(RSI, drawdown, the rested leg's QQQ > 200-day) are all at the prior close.

**App display (working agreement rule 15, FACT-BAR; the first worked case; every finding's row is in § Where each finding goes):**
- *Breakouts under the twin* (50 SMA exit): passes. Both halves negative, clears noise at RSI 65–75 and calm 30–120 (Top 30),
  a curve over RSI on every list, neighbours of each threshold keep the sign, RSI alone points the same way,
  6 of 6 years under the list (5 of 6 with the 21 EMA exit). Levels 3 and 4: a billboard post with the results, plus a Picks banner while it is on (first proposed as a marker on breakout rows; the owner chose banner only, see *Built*).
- *U&R under the twin*: fails the noise floor (most cells inside the line). No card or marker on U&R rows;
  the twin's shared facts still show.
- *Rested leg*: not tested enough (2 overlapping trades). Nothing on the rested-leg card.
- *Late breadth overheat*: fails the bar (mixed on the radar Top 30 list, rests on one +61R trade). The
  80%+ streak already on the Market breadth card goes on FACT-AUDIT (its direction is not plain: high breadth
  reads strong, the study finds late overheat mixed); nothing removed without the owner.
- *Facts shown on the twin's card whatever the state*: QQQ RSI(14), % below its 52-week closing high, sessions
  since its last 8% drop, twin on / off. Not standalone fact lines: a momentum trader could read a high RSI
  either way, so they show inside the card. Also a candidate sign for the top detector (issue #646).
- *Tags* (rule 15: the study picks them): **short-term overbought** (the owner's words) and **late in a long run**
  (ours). Not a top warning: no top was tested (issue #646).
- *Built* (TWIN-DISPLAY, 2026-12-22): data `market_state.json` `qqq_overbought` (`scripts/market_state.py` `OB_*`;
  matches the study's mask on 486 sampled sessions, 0 mismatches); Today billboard (one light line when off),
  a pop-up with the RSI curve and Top N line, and a Picks banner while on. The owner chose **banner only** over a
  per-row breakout marker (a market-wide marker would read the same on every breakout row; issue #647), and the
  app calls it "QQQ overbought after a long calm run" (the study's "twin" is a temporary name).

## 4d. Thrust, pullback and the overbought sign's clock, on the app's list (BILLBOARD-SIGNS, 2026-12-23)

The owner asked whether the breadth thrust is worth posting, and whether counting from the *last* 8% close makes
sense for the overbought sign. Radar Top 30 by the prior day's RS, trades 2017–26, 50 SMA exit unless said, every sign
read at the prior close. Full tables (four list sizes, both exits, neighbours, years):
`knowledge/market_breadth/billboard_signs.md`.

| Sign | Breakouts (list +0.09R) | U&R (list +0.22R) | Verdict |
|---|---|---|---|
| Breadth thrust, 20 sessions | +0.12R (1,964), halves of the edge +0.35 / −0.16 | +0.18R (1,000), +0.29 / −0.26 | fails: halves flip, inside noise, neighbours change sign |
| QQQ 8% off its high in the last 20 | +0.16R (10,078), +0.40 / −0.07 | +0.25R (4,478), +0.28 / −0.10 | fails: halves flip, inside noise |
| Same, **with QQQ above its 200-day** | **+0.56R** (5,133), +0.57 / +0.34 | **+0.63R** (2,223), +0.31 / +0.51 | passes |
| Same, QQQ below its 200-day | −0.25R (4,945), −0.04 / −0.33 | −0.13R (2,255), +0.21 / −0.50 | inside noise; U&R halves flip |
| Washout (under 20%), last 20 | +0.22R (6,035), +0.18 / +0.14, 8/9 years | +0.28R (2,623), +0.02 / +0.08 | consistent for breakouts but inside noise |

- **The thrust's 76% was mostly the pullback.** QQQ was up 20 sessions later 75% of the time after a thrust (24
  events here; 76% of 25 in § 3, one more event and slightly different members), 64% after any session, but **68%
  after any session with QQQ 8% off its high in the last 20**, and a thrust nearly always follows one. The neighbours run from
  62% to 77% up. The index-member stock result (§ 4, +0.24R vs +0.08R) did not carry to the app's list.
- **Pullback in an uptrend passes.** Clears the noise line for both entries with the 50 SMA and the 21 EMA exit; both
  halves; 7 of 9 years better (6 of 9 for breakouts on the 21 EMA exit); +0.43R of breakout edge and +0.26R of U&R edge without the best 3 trades. All 12
  neighbours (drop 5–12%, window 0–60 sessions, 100/150/250-day) keep a positive edge for both entries and
  both exits, though for U&R only 3 of them clear the noise line (1 with the 21 EMA exit). Breakouts clear noise on Top 20, 30 and 50 with the 50 SMA exit; U&R on Top 30 and 50. The pieces: each alone is inside the noise, and
  "above the 200-day with no pullback" is slightly under the list for breakouts (+0.03R), so it is the combination.
  Why a trader would expect it: leaders holding up through an index shakeout, inside a long uptrend.
- **Its weak spots.** On Top 10 neither entry clears noise, and U&R there made −0.04R in 2022–26. It was the best of about a dozen combinations tried that day, so expect less live. 2020
  carries a lot (breakouts +1.62R, 1,168 trades); without 2020 it is +0.24R vs −0.03R (breakouts) and +0.49R vs +0.14R
  (U&R). 2021 was −0.54R / −0.34R, 2026 so far −0.19R / −0.35R (vs the list's −0.36R / −0.33R). Wins stay rare: 20% and 16%.
- **The clock.** Breakouts, RSI over 70 and more than 120 sessions since: the last 8% close (shipped) −0.57R; the
  low of the drop −0.57R; the recovery to a new high −0.59R; the **first** 8% close −0.31R. The 459 trades the
  first-close clock adds made +0.33R. "Last" is the complacency reading: nobody has been through an 8% drop for
  about six months. Counting from the first close can call a market calm while it is still down. Kept as shipped.

State 2026-12-22: QQQ 669.19, 11.9% off its high, under its 200-day (687.84). A close over the 200-day would turn the
pullback sign on while the last 8% close is 20 or fewer sessions back. Last on: Nov 11–12, 2026; before that Oct 30–Nov 4 and Jul 24–Aug 27.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| QQQ overbought after a long calm run (§ 4c) | Breakouts −0.57R vs +0.09R | Passed for breakouts; U&R inside noise | Billboard and Picks banner (built) | 2026-12-21 |
| QQQ pullback above its 200-day (§ 4d) | Breakouts +0.56R vs +0.09R; U&R +0.63R vs +0.22R | Passed: halves, noise, top trades, neighbours keep the sign, Top 20–50 lists, 7/9 years. Weak: Top 10, U&R neighbours mostly inside noise, 2020 heavy, best of about a dozen tried | **Billboard**, tag `washout` (washout / reset); built (`QQQ_PB_TESTED`, BILLBOARD-WATCHLIST) | 2026-12-23, chat |
| Breadth thrust | QQQ up 75–76% vs 64% any day, 68% after any pullback; no edge on the app's list | Failed: halves, noise, neighbours | Lab, with the baseline; Today's bare "last thrust" line goes on FACT-AUDIT | 2026-12-23, chat |
| Washout (under 20%) helps entries | Breakouts +0.22R vs +0.09R; U&R +0.28R vs +0.22R | Failed: noise. Passed: halves, 8/9 years (breakouts) | Lab; the washout line on Today goes on FACT-AUDIT | not yet |
| A washout marks the zone, not the low | QQQ fell another 6.0% on average inside 20 sessions | An index fact, no entry rule | Lab | 2026-12-21 |
| Late breadth overheat (80%+, no washout in 120) | U&R +0.23R vs +0.23R; −0.44R on index members only | Failed: mixed, one trade | Lab; the 80%+ streak on Today is on FACT-AUDIT | 2026-12-21 |
| "Under 15%, back over 20%" QQQ trade | +0.40R vs +0.23R (51) | Not run: noise, top trades (sprint THRUST-SIBLINGS) | Lab until run | not yet |

## 5. Concepts identified, how each did, chosen or not

| Concept | Source | Tested? | Result | Chosen |
|---|---|---|---|---|
| % above 50-day washout (under 20 / teens / 10), Nasdaq-100 | owner | yes | zone, not the low; index dip-buy −0.85R; entries after it +0.18R | **card: last washout + sessions since** (facts) |
| Washout then turn back up | ours | yes | +0.29 to +0.40R QQQ trades | Lab only |
| Breadth thrust (under 20 → over 60 in 15) | ours (Whaley-style) | yes | best index signal, 25 events, 76% up at 20 | **card: last thrust** (facts) |
| Zweig breadth thrust (EMA10 of adv share 0.40 → 0.615 in 10) | Zweig | yes | nothing at 20–60 sessions | no |
| Overheat (% above 50 ≥ 80/85/90) | DeanFi interpretation text, ours | yes | entries −0.12R; late overheat −0.44R on index members, mixed on the app's Top 30 list (+0.23R vs +0.23R, +0.09R without one trade, § 4b); index: nothing | **card: run of 80%+ sessions** (facts) |
| Price twin: QQQ RSI > 70, no 8% drawdown in 120 | review of PR #634 | yes (§ 4b) | negative on every list, setup and exit; app list U&R −0.19R vs +0.23R, prior-day-high −0.57R vs +0.09R | Lab only; candidate for BREADTH-ENTRY-GATE (owner call) |
| % above 20-day under 15/10/5 | DeanFi field | yes | like the 50-day, noisier | chart toggle only |
| % above 200-day under 30/20 | DeanFi field | yes | 16–21 events, mixed | chart toggle only |
| A/D line, net advances | DeanFi file | rebuilt | used in McClellan; divergence not tested | up/down count on the card |
| McClellan oscillator < −80 | classic | yes | −1.03R index trade, 5/23 years | no |
| 90% down days, 90% up day after one (Lowry) | classic, DeanFi volume | yes | up-90 after down-90: +0.23R, 14/21 | no (≈ baseline) |
| New 52-week lows > 20% / > 10% within 20 | DeanFi highs/lows | yes | −0.17R on pdh entries | no |
| Near 52-week high share (DeanFi's "near") | DeanFi | rebuilt | tracked, not tested as a signal | in the JSON, not on the card |
| Up-volume % | DeanFi volume file | rebuilt | used in the 90% days | latest in the JSON |
| Intraday breadth (15-min) | DeanFi daily_breadth + git history | archive found | not tested (DEFERRED) | live S&P 500 line on the card |
| A/D line vs index divergence | DeanFi interpretation | **not tested** (DEFERRED) | | |
| SPX breadth vs NDX breadth | sibling | yes | similar; NDX slightly stronger on entries | both on the card |
| Radar-universe breadth | sibling | yes | corr 0.87 with NDX; few episodes | no |

## 6. Decisions we made ourselves (not the owner's)

- Rebuild from Yahoo with point-in-time members instead of using DeanFi's history (it is revised and short).
- Washout rearm: a new "first close under X" needs the reading back at X + 10 first (`REARM_GAP`).
- The thrust definition (under 20 → over 60 within 15 sessions) and the 80% overheat level are ours, picked
  from the study; 20 is the owner's number. The card shows all three as facts.
- "Late overheat" = ≥ 80 with no close under 20 in 120 sessions: added while tuning, after the overheat row
  turned out to be carried by the late cases.
- Index trade rules (stop under the 10-session low − 0.1 ATR, exit on a close under the 21 EMA after one
  above it, 60 sessions max); halves for the index-member trades split at 2016; the thesis episode ends at a
  close back over 50 (cap 120). Event sets get halves at ≥ 10 events each (`min_half=10`).
- The app's file uses **today's members** (not point-in-time) over its 1-year window; the study uses
  point-in-time members. Bars are split-adjusted, not dividend-adjusted (DeanFi reads ~1.5 points higher on
  the 50-day).
- The live S&P 500 line reads DeanFi's file in the browser and hides when DeanFi priced < 495 names.
- The Nasdaq-100 member refresh applies only changes dated on or before the run, each with its own date.
- What the card does NOT say: no "buy", "washout = bottom", "overheated = don't buy". Facts only, per the
  owner directive; the backtest numbers are in the Lab tab.

## 7. Low confidence / open to interpretation

- Early years lean to survivors (coverage ~50% of members 2003–08). Old washouts read shallower than they were.
- Late overheat: 1,261 / 3,041 trades on 274 / 289 entry dates (5% of sessions) on index members. On the
  app's radar Top 30 list it is mixed (+0.23R vs +0.23R undercut-and-rally, +0.09R without one +61R trade;
  breakouts −0.03R vs +0.09R; § 4b); the earlier sibling (+0.20R vs +0.31R) was the study's own top-20
  rebuild with RS at the prior close.
- The price twin (§ 4b) rests on 6 calendar years of episodes; its 2022–26 half is one run (mid-2024).
- Plain overheat (≥ 80) has opposite signs on index members (−0.12R) and on the wider radar list (+0.68R).
- 90%+ above the 50-day did well (+0.34R, 777 trades) while 80–90 did badly: the overheat isn't one line.
- Index event counts are 25–70; the managed index trade is one rule we chose; other stops would read differently.
- Our S&P 500 numbers sit ~1–3 points under DeanFi's (dividends), so a DeanFi live 20.5 and our 19.0 can
  both be "right".

## 8. Deferred (tracked in SPRINT)

- `BREADTH-INTRADAY`: test DeanFi's intraday archive (does the 3:30 PM breadth reading predict the close, the
  next day?). Needs `total_stocks ≥ 495` filtering; dense data only since Sep 2026.
- `BREADTH-DIVERGENCE`: A/D line or % near highs vs the index at a 52-week high (a top warning).
- `BREADTH-ENTRY-GATE` (closed: the QQQ read shipped as the Billboard sign, § 4c): whether the app should show a Lab-style note on Picks (an owner call; the card shows
  the breadth facts today). After § 4b, the reading the tests support is the price twin (QQQ RSI > 70 with no
  8% drawdown in 120 sessions), not late overheat.
- `DEANFI-IV` / `DEANFI-FLOWS`: DeanFi's implied-volatility archive and ETF fund flows.
- Rerun the rested leg with the price twin (the rested leg's QQQ-200 switch is the current market rule
  there). The Top RS radar trades are done (§ 4b).
- `PIT-MEMBERS-EPIC` (#636): rerun the stock studies on dated index members.

## Rerun

```bash
# 1. bars (~10 min; Yahoo rate-limits, rerun until nothing new loads; cached per symbol)
python3 scripts/breadth_bars.py --cache CACHE --file SYMS.txt   # SYMS = every ticker in data/market/*_membership.csv + QQQ SPY
#    (+ the radar names, keys of data/themes/radar_recent.json "names", for the sibling part)
# 2. breadth panels (point-in-time members) -> BREADTH_DIR/breadth_ndx.csv, breadth_spx.csv
python3 scripts/analyze_market_breadth.py --build --breadth-dir BREADTH_DIR --bars-cache CACHE
# 3. index events -> events_ndx.md/json, events_spx.md/json
python3 scripts/analyze_market_breadth.py --breadth-dir BREADTH_DIR --bars-cache CACHE --out OUT
# 4. stock trades -> BREADTH_DIR/stock_trades.pkl (~1 min)
python3 scripts/analyze_market_breadth.py --trades --breadth-dir BREADTH_DIR --bars-cache CACHE
# 5. gates, robustness, thesis, exits, sibling (sibling needs the radar names in CACHE too)
python3 scripts/analyze_market_breadth_gates.py --breadth-dir BREADTH_DIR --cache CACHE --out OUT --parts gates,robust,thesis,exits
python3 scripts/analyze_market_breadth_gates.py --breadth-dir BREADTH_DIR --cache CACHE --out OUT --parts sibling
# 6. late overheat on the app's list (§ 4b; ~6 min; radar trades cached in OUT2 as radar_trades_late.pkl)
python3 scripts/analyze_late_overheat.py --breadth-dir BREADTH_DIR --cache CACHE --out OUT2
# 7. the twin sweep (§ 4c; ~6 min first run, trades cached in OUT3 as radar_trades_topn.pkl)
python3 scripts/analyze_overheat_twin_sweep.py --breadth-dir BREADTH_DIR --cache CACHE --out OUT3
```
```bash
# 8. thrust, pullback, clocks on the app's list (§ 4d; ~1 min once the bars are in; needs steps 1-2 only, and only
#    Nasdaq-100 members + radar names + QQQ SPY; add --gap 0.9 to step 1 if Yahoo answers 429: ~40 min)
python3 scripts/analyze_billboard_signs.py --breadth-dir BREADTH_DIR --cache CACHE --out OUT4
```
Step 8 check: Top 30, pdh, 50 SMA exit, clock "last": n 1,112, −0.57R. Bars to 2026-12-22 (main loop, no subagent).
Check figures: step 3, `p50_below_20` 56 events, MAE20 −6.0%; step 5, uar_pdl r_sma50 "NDX p50 >= 80"
n 4,085, −0.116R; late overheat n 1,261, −0.436R; all uar_pdl n 22,757, +0.090R. Rebuild check vs DeanFi: S&P 500 % above 50-day corr 0.998,
median gap 1.5 points (303 sessions to 2026-12-18). Step 6: radar Top 30 uar_pdl r_sma50 base n 10,821,
+0.225R; late overheat n 451, +0.229R; twin n 555, −0.192R; recompute check share_off 0.0 on every list.
The committed `knowledge/market_breadth/late_overheat.{md,json}` are the files step 6 writes (compact JSON).
Step 7: Top 30, pdh, r_sma50, RSI 70 / calm 120 / 8% → n 1,112, −0.57R (= § 4b's twin); the
committed `knowledge/market_breadth/twin_sweep.{md,csv}` and `rested_twin.md` are copies of what it writes to OUT3.
Rested-leg split: add `--rested /tmp/rl_out/rl_trades.pkl`
after `python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out /tmp/rl_out` (its own
10-year bar cache, fetched by `analyze_momentum_rank.py --prefetch`); check: Top 20 RS n 522, +3.27R.

**Who ran what.** Main loop (Opus 5.5): plan, `market_breadth.py`, `breadth_bars.py`, the rebuild check,
index events, `stock_trades`, the first gate tables, `market_breadth_live.py`, this doc. Subagents (same
model, default effort): (1) DeanFi audit (full git history, collector code, revisions, intraday archive;
re-checked: its definitions match our rebuild at 0.998); (2) Nasdaq-100 point-in-time members (re-checked:
101 members today, matches the n100tickers 2026 file replay); (3) `analyze_market_breadth_gates.py` (ported
the main loop's exploratory gate scripts; re-checked: its first-run figures matched the main loop's to 3 dp;
the published numbers are a full rerun by the main loop on the final bar cache, which had a few more members);
(4) the PWA card (re-checked: tests, screenshots). § 4b (review follow-up) was written and run by the main
loop; no subagent.

Data snapshot used: bars to 2026-12-18, members as of 2026-12-21 (n100tickers commit of 2026-12-18; fja05680
commit of 2026-12-20). Survivorship notes above.
