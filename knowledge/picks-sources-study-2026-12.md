# Which stocks should reach Picks? (PICKS-SOURCES, 2026-12-16)

Research only. Nothing here goes into app copy (root CLAUDE.md § The app shows facts). Code:
`scripts/analyze_picks_sources.py`. Shipped from it: selector **v7**, the stock-level `top_rs`
bucket (`scripts/collect_picks.py` `select_top_rs`, constants `TOP_RS_*` in `picks_config.py`).

## Owner ask

"Keep Picks and the names that make it in up to date with everything we've added this month
(RS, Leaders, Themes, ETFs, flip charts…). We haven't changed the entry criteria since Rotation.
Find picks to add and picks to trim. Think outside the box, bottom-up is fine."

## The gap

Picks was top-down only: ~27 industries from Finviz group data (v6: rotation 14, sustained
leaders 6+1, emerging 1, accel 1, all_green 4), then every $2B+ / 100K-share stock in them within
20% of its 52-week high. A strong stock in any other industry could not reach Picks.

On 2026-12-15 (radar as of 12-14): 248 stocks passed the full trend template with RS ≥ 80; **39**
were in Picks. Of the 144 stocks with RS ≥ 90 and the template, 17 were in Picks. The radar
already computes RS rating, the template and RS line highs for ~2,300 $1B+ stocks every evening.

## Method

- 10 years of Yahoo daily bars for the radar universe (2,308 symbols, today's member lists =
  survivorship), scored 2018-01-30 → 2026-12-16 after a 280-session warmup.
- Trades: every setup trigger the radar studies use (prior-day-high break; undercut & rally of
  the prior low / 10 EMA / 21 EMA / 50 SMA), stop on, exit on a close below the 21 EMA or the
  50 SMA, uncapped R after 0.02 ATR slippage per side. Every trigger is its own trade. 1.17M trades.
- Set membership is decided at the close before the entry day. Every set gets the same gate at
  that close: 0 < (close − SMA50)/ATR ≤ 4 (Focus R1/R5), $15M+/day, within 20% of the 52-week
  closing high.
- Group selection is a **proxy** of v6 from the same bars (Finviz group data starts mid-2026):
  median-member basket per industry; regime = mean percentile of 1W/1M returns minus 3M/6M/1Y;
  top 14 by regime ∪ top 7 sustained (1M/3M/6M) ∪ top 4 all-up. Real Finviz group perf is
  cap-weighted, so the proxy is not the deployed selector; the real 2026 history is checked
  separately (`--picks`).

## Results (R per trade; 50SMA exit unless said)

| Set | Stocks/day | 21EMA exit | 50SMA exit | 10R+ (50SMA) | Years beating the universe |
|---|---|---|---|---|---|
| Universe (everything gated) | 479 | −0.076 | −0.039 | 2.40% | — |
| Random 20 per day (20 runs) | 20 | −0.077 | −0.038 (p95 −0.017) | 2.42% | — |
| In proxy-selected groups ("picks") | 96 | −0.091 | −0.061 | 2.29% | 5/9 |
| Trend template + RS ≥ 80, all | 127 | −0.084 | −0.051 | 2.34% | 5/9 |
| … inside selected groups | 30 | −0.117 | −0.123 | 2.15% | 3/9 |
| … outside them | 96 | −0.073 | −0.028 | 2.40% | 4/9 |
| **Top 20 by RS, any group** | 20 | **+0.072** | **+0.191** | **2.87%** | **8/9** |
| Top 20 by RS, template only | 20 | +0.046 | +0.168 | 2.79% | 7/9 |
| Top 20 by RS inside selected groups | 20 | −0.049 | +0.007 | 2.42% | 5/9 |
| Top 10 by RS, template, outside groups | 10 | +0.080 | +0.244 | 2.87% | 7/9 |
| Top 40 by RS, template, outside groups | 40 | −0.007 | +0.068 | 2.63% | 5/9 |
| **Live replica: top 20 by yesterday's RS** | ~11 after the gate | +0.067 | **+0.250** | 2.94% | 7/9 |
| Live replica, top 30 | ~17 | +0.070 | +0.175 | 2.82% | 8/9 |
| RS line at a 252-session high | 11 | −0.085 | −0.072 | 2.01% | 6/9 |
| RS line high before price | 2 | −0.031 | −0.060 | 1.92% | 7/9 |
| Picks meeting ≤ 5/8 template criteria (trim?) | 26 | −0.111 | −0.084 | 2.21% | 5/9 |
| Picks with RS < 50 (trim?) | 19 | −0.087 | −0.049 | 2.31% | 4/9 |

The live replica is how v7 runs: the picks job reads the radar from the session before (the radar
runs after picks), pre-filters on what that file carries (52-week distance, $ volume, close above
the 50 SMA), takes the top 20 by RS, and the extension gate applies afterwards (Focus).

**By tape** (50SMA exit): SPY above its 50-day: universe −0.028, top 20 RS +0.183, live replica
+0.270; SPY below: −0.076 / +0.210 / +0.217. Trend-template count above its median: −0.091 /
+0.146 / +0.139; below: +0.043 / +0.234 / +0.335. Positive in every split.

**By year** (live replica vs universe, 50SMA): 2018 −0.37 vs −0.34, 2019 +0.38 vs +0.15, 2020
+1.77 vs +0.34, 2021 −0.40 vs −0.08, 2022 −0.44 vs −0.63, 2023 +0.40 vs +0.03, 2024 +0.51 vs
+0.19, 2025 +1.04 vs +0.07, 2026 −0.18 vs −0.27. 2020 and 2025 carry much of the average; it lost
to the universe in 2018 and 2021.

**By setup** (21EMA exit, top 20 by RS among template stocks outside the selected groups, vs universe): PDH break +0.004 vs −0.114;
U&R 21 EMA +0.129 vs −0.040; U&R prior low +0.084 vs −0.053; U&R 10 EMA +0.005 vs −0.053;
U&R 50 SMA −0.011 vs +0.017 (top-RS names rarely sit at their 50).

**Real 2026 Picks (97 sessions, Jul–Dec 2026)**, 50SMA exit: universe −0.57, real Picks −0.55,
top 20 RS −0.64, live replica n/a (same window). A bad window for every set (trades still open
at the end are closed at the last bar). Top RS did not help in this stretch.

## Reading

- The single variable that moves the result is **how high the stock's own RS rating is**: top 10
  > top 20 > top 30 > top 40, and RS ≥ 80 as a broad cut does nothing. A random 20 does nothing.
- Being inside one of our selected groups does not help a stock on this proxy; the top-RS names
  inside them score about the universe. This is a stock-level read, not a verdict on the group
  buckets, whose group-level evidence (`analyze_signals.py --compare`) stands.
- Trim candidates (weak template, low RS) score about the same as the rest of Picks. No trim
  shipped: nothing here says a Picks name does worse for failing the template.
- RS line high (and "before price") as a source: no better than the universe on mechanical
  entries. Kept as a chip/filter, not a bucket.

## What shipped (v7)

`top_rs`, up to 20 tickers, scraped first by ticker through the same screener block. See
`scripts/CLAUDE.md` § Selector item 7. Every group bucket is unchanged.

## Limits

- Survivorship: today's member lists for 10 years (strong survivors inflate every set alike, but
  most for high-RS sets that grew into the lists).
- Proxy selector, not Finviz's cap-weighted groups.
- Tight U&R stops make R depend on the slippage charge (0.02 ATR per side), same as every R study here.
- 2026's live window was negative for top RS; the edge is concentrated in trend years (2020, 2025).

## Ideas not built (SPRINT PICKS-SOURCES-*)

- PICKS-SOURCES-LIVE: after a few weeks of v7 rows, rerun the real-history check on `top_rs` rows.
- PICKS-SOURCES-RS-CHIP: show each pick's own RS rating (1–99) on Picks rows (needs the per-name `rs`
  in `radar_waves.json` or a lazy load of `radar_recent.json`).
- PICKS-SOURCES-FOCUS: Focus weighs group strength; a top_rs name in a weak group is demoted. Whether
  to score top_rs names differently is the owner's call.

## Follow-up cuts (2026-12-17, owner questions after v7 merged)

Same trades (1.17M, 50SMA exit), cut by time and tape. Script: the scratch cuts below were run on
the study's sets with `analyze_picks_sources.build_sets` / `build_trades`; regimes are read at
the prior close (no look-ahead).

**Why 209 of 248 strong names were missing.** Rechecked on the regenerated radar: 2026-12-15, 185
of 219 template-8 / RS ≥ 80 names were not in Picks; **180 of those 185 sat in industries the
selector did not pick** (57 different industries: Biotechnology 15, Software - Infrastructure
15, Diagnostics & Research 11, Medical Devices 9 ...). Only 5 were in a selected group and cut
by a filter or the page cap. Finviz group performance is cap-weighted, so an industry whose mid
caps lead while its largest names lag never ranks, and the selector takes 27 of ~145 groups.
On 2026-12-16 (first v7 day) 56 of 229 were in Picks, up from 34 of 219.

**Top-N size curve** (R per trade; rank slices are the names added by going wider):

| Set | R | 10R+ % | names/day |
|---|---|---|---|
| top 10 | +0.44 | 3.16 | 5 |
| top 20 | +0.25 | 2.94 | 11 |
| ranks 21–30 | +0.04 | 2.59 | 6 |
| ranks 31–50 | +0.07 | 2.73 | 13 |
| ranks 51–100 | +0.03 | 2.51 | 32 |
| ranks 101–150 | −0.08 | 2.29 | 33 |

Names past 20 add little edge per trade (still above the −0.04 universe up to rank 100).
Top 20 outside the selected groups +0.29; inside them +0.15.

**Concentration.** By month, top 20 beat the universe in 62 of 108 months (median gap +0.06R).
Its total was 6,558R; the best 5 months (2025-12, 2025-11, 2020-05, 2023-11, 2020-06) gave 5,418R.
The edge is a tail-capture edge that pays in a few strong runs; most months it is close to even.

**Tape** (R per trade, top 20 vs universe): QQQ above 200SMA +0.36 vs 0.00; QQQ stage 4 −0.39 vs
−0.43 (everything loses; 3% of trades); SPY stage 2 (clean uptrend) only +0.04 vs −0.09; SPY
rebound (an 8%+ drawdown in the last 60 sessions, now above a rising 21EMA) +0.75 vs +0.22. The
biggest edge is coming out of corrections, not in mature uptrends.

**RS line, conditional on the tape (owner hypothesis).** Unconditioned, RS-line highs (−0.07) and
"before price" (−0.06) look like nothing, because "before price" fires mostly when the market is
falling (17k of its 21k trades were with SPY under its 50SMA: −0.12). In an up tape (SPY and QQQ
above their 50SMA, or either rebounding as above): RS-line high +0.07 (7/9 years beat the
universe), **before price +0.26R, 10R+ 2.91%, 7/9 years**, ~6 trades/day on ~30% of days; top 20
RS in the same tape +0.30 (5/9 years). The tape definition was chosen after looking at the cuts
(about 16 regimes tried), so this is a candidate, not a finding of the same weight as top 20:
SPRINT PICKS-SOURCES-RSLP-TAPE.

**Themes as a source:** members of the 5 themes with the best 1-month basket return, +0.02R; the
top 20 RS inside them −0.03R. No better than the universe. ETFs are not a stock source (no
holdings data reachable here); they remain a group read.

**Lag.** The study's same-day RS top 20 scored +0.19; the one-day-lagged list (what runs) +0.25.
Running the radar before picks would not help on this evidence.
