# Review checks on the account and sizing studies (PR #722, 2026-12-24)

## 1. Fill order and the stop-width rule

E5 fills on any day whose range spans the prior low; the order of the low and the fill isn't visible on daily bars. Open < prior low: the day opened under it, so the fill is a reclaim and the open's part of the undercut came first. Open >= prior low: the fill is the first touch on the way down; the whole undercut (the stop width) came after it.

### brk_all: trade-level R by stop-width bucket (all years; owner stop, 50SMA exit)

| group | n | mean R | <=0.3 ATR | 0.3-0.5 | 0.5-0.7 | >0.7 | <=0.7 vs >0.7 | halves <=0.7 vs >0.7 (2017-21; 2022-26) |
|---|---|---|---|---|---|---|---|---|
| open < prior low | 1379 | 0.17 | 1.35 (144) | 0.62 (321) | -0.00 (307) | -0.26 (607) | 0.51 (772) vs -0.26 (607) | 0.79 vs -0.25; 0.39 vs -0.28 |
| open >= prior low | 3607 | 0.70 | 1.98 (1239) | 0.51 (927) | -0.08 (645) | -0.42 (796) | 1.02 (2811) vs -0.42 (796) | 1.19 vs -0.33; 0.93 vs -0.47 |
| all | 4986 | 0.56 | 1.91 (1383) | 0.54 (1248) | -0.05 (952) | -0.35 (1403) | 0.91 (3583) vs -0.35 (1403) | 1.12 vs -0.30; 0.80 vs -0.39 |

Open < prior low only, by the LIVE-KNOWABLE width (prior low - open + 0.1 ATR): <=0.3 0.27R (815); 0.3-0.5 0.03R (296); 0.5-0.7 -0.05R (153); >0.7 0.08R (115). Share of fills that opened under the prior low: 28%.

### brk_g3: trade-level R by stop-width bucket (all years; owner stop, 50SMA exit)

| group | n | mean R | <=0.3 ATR | 0.3-0.5 | 0.5-0.7 | >0.7 | <=0.7 vs >0.7 | halves <=0.7 vs >0.7 (2017-21; 2022-26) |
|---|---|---|---|---|---|---|---|---|
| open < prior low | 710 | 0.21 | 1.51 (74) | 0.86 (184) | -0.12 (173) | -0.36 (279) | 0.58 (431) vs -0.36 (279) | 1.32 vs -0.52; 0.34 vs -0.26 |
| open >= prior low | 1811 | 1.03 | 2.43 (607) | 0.93 (481) | 0.06 (342) | -0.19 (381) | 1.36 (1430) vs -0.19 (381) | 1.76 vs 0.11; 1.16 vs -0.35 |
| all | 2521 | 0.80 | 2.33 (681) | 0.91 (665) | -0.00 (515) | -0.27 (660) | 1.18 (1861) vs -0.27 (660) | 1.68 vs -0.18; 0.96 vs -0.31 |

Open < prior low only, by the LIVE-KNOWABLE width (prior low - open + 0.1 ATR): <=0.3 0.36R (439); 0.3-0.5 0.04R (167); 0.5-0.7 -0.11R (67); >0.7 -0.17R (37). Share of fills that opened under the prior low: 28%.

### Account: the stop-width rule (<= 0.7 ATR -> 0.5%, wider -> 0.1%) on honest inputs

| run | CAGR | max DD | MAR | MAR 2018-21 / 2022-26 | avg risk asked | vs matched flat (all / 2022-26) | taken |
|---|---|---|---|---|---|---|---|
| brk_all: flat 0.5% | 27.4% | -34% | 0.81 | 1.07 / 0.66 | 0.50% | 2152 |
| brk_all: flat 0.2% | 32.0% | -25% | 1.30 | 1.50 / 1.27 | 0.20% | 3186 |
| brk_all: flat 0.1% | 28.2% | -26% | 1.10 | 1.23 / 1.64 | 0.10% | 4058 |
| brk_all: rule on the full-day width (as published) | 51.1% | -33% | 1.53 | 3.04 / 1.21 | 0.39% | 0.40 / 0.10 | 2302 |
| brk_all: rule on the live-knowable width (prior low - min(open, prior low) + 0.1 ATR) | 28.3% | -34% | 0.83 | 1.16 / 0.71 | 0.49% | 0.00 / 0.02 | 2152 |
| brk_all, open < prior low fills only: flat 0.5% | 1.4% | -47% | 0.03 | 0.11 / -0.01 | 0.50% | 1032 |
| brk_all, open < prior low fills only: rule on the full-day width | 9.7% | -21% | 0.47 | 0.71 / 0.30 | 0.33% | 0.36 / 0.23 | 1084 |
| brk_all, open < prior low fills only: rule on the live-knowable width | 1.7% | -45% | 0.04 | 0.10 / 0.01 | 0.48% | 0.01 / 0.02 | 1041 |
| brk_g3: flat 0.5% | 38.8% | -39% | 0.99 | 1.53 / 0.88 | 0.50% | 1243 |
| brk_g3: flat 0.2% | 30.0% | -31% | 0.97 | 1.27 / 0.95 | 0.20% | 1761 |
| brk_g3: flat 0.1% | 18.2% | -25% | 0.72 | 0.86 / 0.87 | 0.10% | 2066 |
| brk_g3: rule on the full-day width (as published) | 47.4% | -35% | 1.36 | 3.04 / 0.96 | 0.40% | 0.37 / 0.09 | 1265 |
| brk_g3: rule on the live-knowable width (prior low - min(open, prior low) + 0.1 ATR) | 38.5% | -41% | 0.95 | 1.67 / 0.83 | 0.50% | -0.05 / -0.06 | 1239 |
| brk_g3, open < prior low fills only: flat 0.5% | 2.3% | -36% | 0.06 | 0.37 / -0.05 | 0.50% | 554 |
| brk_g3, open < prior low fills only: rule on the full-day width | 7.2% | -24% | 0.30 | 1.03 / 0.07 | 0.35% | 0.19 / 0.08 | 546 |
| brk_g3, open < prior low fills only: rule on the live-knowable width | 3.3% | -35% | 0.09 | 0.45 / -0.04 | 0.49% | 0.03 / 0.01 | 544 |

## 2. Flat 0.5% accounts with shares sized on an entry-knowable width

The trade still exits at its real stop (0.1 ATR under the fill day's full low), so realised risk can pass 0.5%. The trimmed rows size at the fill on the planned width, then at the fill day's close (its low, so the stop, now known) sell any shares above 0.5% risk at that close; they never add.

| list | shares sized on | CAGR | max DD | MAR | Sharpe | taken | realised risk mean / p95 / max | trades > 0.5% / > 1% |
|---|---|---|---|---|---|---|---|---|
| brk_all | real stop (as published) | 27.4% | -34% | 0.81 | 0.86 | 2152 | 0.38% / 0.50% / 0.5% | 0% / 0% |
| brk_all | fixed 0.5 ATR | 3.6% | -50% | 0.07 | 0.27 | 2209 | 0.45% / 1.11% / 3.2% | 32% / 7% |
| brk_all | fixed 1.0 ATR | 1.0% | -49% | 0.02 | 0.16 | 3062 | 0.26% / 0.59% / 1.7% | 9% / 0% |
| brk_all | max(0.5 ATR, live-knowable width) | 4.4% | -50% | 0.09 | 0.30 | 2233 | 0.44% / 1.07% / 2.1% | 33% / 6% |
| brk_all | fixed 0.5 ATR, trimmed to 0.5% at the fill day's close | 6.9% | -47% | 0.15 | 0.37 | 2330 | 0.34% / 0.50% / 0.5% | 0% / 0% |
| brk_all | fixed 0.25 ATR, trimmed to 0.5% at the fill day's close | 8.0% | -53% | 0.15 | 0.39 | 1969 | 0.38% / 0.50% / 0.5% | 0% / 0% |
| brk_g3 | real stop (as published) | 38.8% | -39% | 0.99 | 1.05 | 1243 | 0.41% / 0.50% / 0.5% | 0% / 0% |
| brk_g3 | fixed 0.5 ATR | 11.8% | -47% | 0.25 | 0.50 | 1334 | 0.47% / 1.09% / 2.4% | 35% / 6% |
| brk_g3 | fixed 1.0 ATR | 11.1% | -33% | 0.34 | 0.56 | 1703 | 0.26% / 0.58% / 1.3% | 9% / 0% |
| brk_g3 | max(0.5 ATR, live-knowable width) | 10.7% | -47% | 0.23 | 0.47 | 1346 | 0.46% / 1.06% / 1.9% | 36% / 6% |
| brk_g3 | fixed 0.5 ATR, trimmed to 0.5% at the fill day's close | 13.8% | -47% | 0.29 | 0.56 | 1401 | 0.36% / 0.50% / 0.5% | 0% / 0% |
| brk_g3 | fixed 0.25 ATR, trimmed to 0.5% at the fill day's close | 14.1% | -48% | 0.29 | 0.54 | 1201 | 0.40% / 0.50% / 0.5% | 0% / 0% |

## 3. Owner-question patterns

### Account by tape (QQQ over / under its 200SMA at the prior close) and the best 5 months

| account | days up tape | ann. return up tape / down tape | QQQ up / down | best 5 months' share of the log gain | CAGR without the best 5 months |
|---|---|---|---|---|---|
| all breaks 0.5% | 80% | 28.6% / 22.9% | 18.1% / 15.6% | 56% | 11.2% |
| 3+ greens 0.5% | 80% | 47.3% / 9.1% | 18.1% / 15.6% | 45% | 19.7% |

### Exit reasons and hold times, 3+ greens 0.5% account (50SMA exit)

| exit | trades | share | mean hold (sessions) | median hold | win rate | share of $ P&L |
|---|---|---|---|---|---|---|
| ma | 522 | 42% | 10 | 1 | 71% | 219% |
| open | 4 | 0% | 17 | 10 | 75% | 14% |
| stop | 717 | 58% | 2 | 1 | 0% | -133% |

Winners: 375, mean hold 13 sessions (median 1); losers: 868, mean hold 2 (median 1). Same-day losses (stop the session after the fill): 71% of trades. 50SMA exits on the session after the fill (the stock already closed under its 50SMA): 69% of them. Hold p90 12 sessions; the 10 best trades by $ held 80 sessions on average (min 45).

### Signals vs trades (0.5% main accounts)

| account | signals from 2018 | taken | skipped for capacity | skipped, ticker already held | not sized (bad stop) |
|---|---|---|---|---|---|
| all breaks 0.5% | 4986 | 2152 | 2754 | 80 | 0 |
| 3+ greens 0.5% | 2521 | 1243 | 1218 | 60 | 0 |
| Lab Top 30 0.5% | 9140 | 1328 | 5343 | 2469 | 0 |

### Dose curves (published runs, results_all.csv; '+' = more risk when the fact holds)

| list | rule | setting | dir | floor | CAGR | MAR | MAR 2018-21 / 2022-26 | vs matched flat (all / 2022-26) |
|---|---|---|---|---|---|---|---|---|
| brk_all | stop_width | 3tier | + | f10 | 52.0% | 1.85 | 2.58 / 1.70 | 0.79 / 0.74 |
| brk_all | stop_width | <=0.3ATR | + | f10 | 52.7% | 2.02 | 2.04 / 2.34 | 0.74 / 1.10 |
| brk_all | stop_width | <=0.5ATR | + | f10 | 56.3% | 1.68 | 2.95 / 1.52 | 0.66 / 0.56 |
| brk_all | stop_width | <=0.7ATR | + | f10 | 51.1% | 1.53 | 3.04 / 1.21 | 0.40 / 0.10 |
| brk_all | stop_width | 3tier | + | f20 | 45.6% | 1.34 | 1.97 / 1.27 | 0.24 / 0.19 |
| brk_all | stop_width | <=0.3ATR | + | f20 | 42.3% | 1.54 | 1.60 / 1.66 | 0.46 / 0.67 |
| brk_all | stop_width | <=0.5ATR | + | f20 | 44.0% | 1.23 | 1.95 / 1.08 | 0.10 / -0.05 |
| brk_all | stop_width | <=0.7ATR | + | f20 | 50.2% | 1.30 | 2.39 / 1.18 | 0.21 / 0.13 |
| brk_all | stop_width | 3tier | inv | f10 | 2.9% | 0.06 | 0.17 / 0.02 | -0.96 / -0.94 |
| brk_all | stop_width | <=0.3ATR | inv | f10 | 6.8% | 0.15 | 0.31 / 0.10 | -0.98 / -1.02 |
| brk_all | stop_width | <=0.5ATR | inv | f10 | 1.0% | 0.02 | 0.13 / -0.06 | -1.07 / -1.06 |
| brk_all | stop_width | <=0.7ATR | inv | f10 | 1.6% | 0.03 | 0.11 / -0.00 | -1.26 / -1.26 |
| brk_all | stop_width | 3tier | inv | f20 | 17.4% | 0.48 | 0.61 / 0.42 | -0.65 / -0.71 |
| brk_all | stop_width | <=0.3ATR | inv | f20 | 18.7% | 0.49 | 0.76 / 0.38 | -0.59 / -0.66 |
| brk_all | stop_width | <=0.5ATR | inv | f20 | 15.0% | 0.37 | 0.50 / 0.40 | -0.73 / -0.67 |
| brk_all | stop_width | <=0.7ATR | inv | f20 | 15.7% | 0.40 | 0.49 / 0.54 | -0.68 / -0.45 |
| brk_g3 | stop_width | 3tier | + | f10 | 42.1% | 1.44 | 2.06 / 1.36 | 0.47 / 0.58 |
| brk_g3 | stop_width | <=0.3ATR | + | f10 | 45.6% | 1.26 | 1.44 / 1.73 | 0.29 / 0.82 |
| brk_g3 | stop_width | <=0.5ATR | + | f10 | 47.9% | 1.27 | 2.70 / 1.17 | 0.26 / 0.35 |
| brk_g3 | stop_width | <=0.7ATR | + | f10 | 47.4% | 1.36 | 3.04 / 0.96 | 0.37 / 0.09 |
| brk_g3 | stop_width | 3tier | + | f20 | 41.2% | 1.19 | 2.07 / 1.06 | 0.15 / 0.21 |
| brk_g3 | stop_width | <=0.3ATR | + | f20 | 41.4% | 1.12 | 1.38 / 1.31 | 0.15 / 0.52 |
| brk_g3 | stop_width | <=0.5ATR | + | f20 | 42.3% | 1.11 | 2.47 / 0.97 | 0.06 / 0.09 |
| brk_g3 | stop_width | <=0.7ATR | + | f20 | 47.8% | 1.24 | 2.36 / 1.02 | 0.23 / 0.14 |
| brk_g3 | stop_width | 3tier | inv | f10 | 11.7% | 0.31 | 0.64 / 0.20 | -0.67 / -0.60 |
| brk_g3 | stop_width | <=0.3ATR | inv | f10 | 15.8% | 0.35 | 0.85 / 0.24 | -0.65 / -0.63 |
| brk_g3 | stop_width | <=0.5ATR | inv | f10 | 9.1% | 0.24 | 0.58 / 0.09 | -0.73 / -0.69 |
| brk_g3 | stop_width | <=0.7ATR | inv | f10 | 9.7% | 0.27 | 0.63 / 0.13 | -0.70 / -0.81 |
| brk_g3 | stop_width | 3tier | inv | f20 | 21.6% | 0.57 | 0.92 / 0.41 | -0.48 / -0.47 |
| brk_g3 | stop_width | <=0.3ATR | inv | f20 | 24.2% | 0.59 | 1.08 / 0.39 | -0.43 / -0.49 |
| brk_g3 | stop_width | <=0.5ATR | inv | f20 | 21.4% | 0.64 | 0.95 / 0.42 | -0.40 / -0.43 |
| brk_g3 | stop_width | <=0.7ATR | inv | f20 | 20.5% | 0.64 | 0.90 / 0.48 | -0.33 / -0.31 |
| lab30 | stop_width | 3tier | + | f10 | 17.2% | 0.37 | 0.16 / 0.71 | 0.02 / 0.09 |
| lab30 | stop_width | <=0.3ATR | + | f10 | 3.1% | 0.05 | -0.08 / 0.16 | -0.17 / -0.35 |
| lab30 | stop_width | <=0.5ATR | + | f10 | 10.9% | 0.19 | 0.19 / 0.34 | -0.18 / -0.34 |
| lab30 | stop_width | <=0.7ATR | + | f10 | 23.5% | 0.61 | 0.34 / 0.85 | 0.23 / 0.35 |
| lab30 | stop_width | 3tier | + | f20 | 13.5% | 0.31 | 0.15 / 0.55 | -0.06 / -0.13 |
| lab30 | stop_width | <=0.3ATR | + | f20 | 10.8% | 0.21 | 0.04 / 0.51 | -0.14 / -0.10 |
| lab30 | stop_width | <=0.5ATR | + | f20 | 19.6% | 0.35 | 0.33 / 0.62 | -0.02 / -0.05 |
| lab30 | stop_width | <=0.7ATR | + | f20 | 18.7% | 0.33 | 0.30 / 0.57 | -0.06 / 0.05 |
| lab30 | stop_width | 3tier | inv | f10 | 17.3% | 0.38 | 0.41 / 0.52 | 0.01 / -0.16 |
| lab30 | stop_width | <=0.3ATR | inv | f10 | 15.6% | 0.32 | 0.31 / 0.52 | -0.05 / 0.02 |
| lab30 | stop_width | <=0.5ATR | inv | f10 | 24.2% | 0.52 | 0.45 / 0.84 | 0.16 / 0.17 |
| lab30 | stop_width | <=0.7ATR | inv | f10 | 17.1% | 0.34 | 0.49 / 0.54 | 0.13 / 0.05 |
| lab30 | stop_width | 3tier | inv | f20 | 19.8% | 0.41 | 0.44 / 0.59 | 0.04 / -0.03 |
| lab30 | stop_width | <=0.3ATR | inv | f20 | 19.4% | 0.43 | 0.42 / 0.61 | 0.04 / 0.10 |
| lab30 | stop_width | <=0.5ATR | inv | f20 | 15.3% | 0.33 | 0.24 / 0.50 | -0.04 / -0.17 |
| lab30 | stop_width | <=0.7ATR | inv | f20 | 20.0% | 0.42 | 0.38 / 0.76 | 0.08 / 0.14 |
| brk_all | leaders_above50 | >=50 | + | f10 | 28.5% | 0.78 | 1.13 / 0.66 | -0.18 / -0.22 |
| brk_all | leaders_above50 | >=65 | + | f10 | 25.6% | 0.67 | 0.46 / 1.00 | -0.47 / -0.13 |
| brk_all | leaders_above50 | >=80 | + | f10 | 25.8% | 0.84 | 0.93 / 0.97 | -0.42 / -0.20 |
| brk_all | leaders_above50 | >=50 | + | f20 | 29.5% | 0.81 | 1.22 / 0.68 | -0.09 / -0.12 |
| brk_all | leaders_above50 | >=65 | + | f20 | 29.6% | 0.84 | 0.79 / 0.93 | -0.25 / -0.12 |
| brk_all | leaders_above50 | >=80 | + | f20 | 28.4% | 0.90 | 1.35 / 0.73 | -0.14 / -0.26 |
| brk_all | leaders_above50 | >=50 | inv | f10 | 30.4% | 1.18 | 1.35 / 1.61 | 0.04 / 0.11 |
| brk_all | leaders_above50 | >=65 | inv | f10 | 32.1% | 1.13 | 1.62 / 0.95 | -0.09 / -0.35 |
| brk_all | leaders_above50 | >=80 | inv | f10 | 32.0% | 1.18 | 1.64 / 0.86 | 0.03 / -0.19 |
| brk_all | leaders_above50 | >=50 | inv | f20 | 33.0% | 1.33 | 1.58 / 1.25 | 0.05 / 0.03 |
| brk_all | leaders_above50 | >=65 | inv | f20 | 32.1% | 1.14 | 1.71 / 0.86 | -0.08 / -0.26 |
| brk_all | leaders_above50 | >=80 | inv | f20 | 31.1% | 1.06 | 1.35 / 0.94 | -0.04 / -0.14 |
| brk_g3 | leaders_above50 | >=50 | + | f10 | 37.4% | 1.04 | 1.55 / 0.88 | 0.01 / -0.01 |
| brk_g3 | leaders_above50 | >=65 | + | f10 | 31.5% | 0.85 | 1.01 / 0.87 | -0.17 / -0.01 |
| brk_g3 | leaders_above50 | >=80 | + | f10 | 24.2% | 0.92 | 1.28 / 0.64 | -0.05 / -0.17 |
| brk_g3 | leaders_above50 | >=50 | + | f20 | 37.5% | 1.04 | 1.59 / 0.86 | 0.02 / -0.03 |
| brk_g3 | leaders_above50 | >=65 | + | f20 | 33.3% | 0.91 | 1.27 / 0.87 | -0.10 / -0.01 |
| brk_g3 | leaders_above50 | >=80 | + | f20 | 28.8% | 0.95 | 1.34 / 0.67 | -0.05 / -0.14 |
| brk_g3 | leaders_above50 | >=50 | inv | f10 | 18.2% | 0.72 | 0.83 / 0.91 | -0.06 / 0.05 |
| brk_g3 | leaders_above50 | >=65 | inv | f10 | 24.7% | 0.88 | 1.25 / 0.72 | -0.04 / -0.16 |
| brk_g3 | leaders_above50 | >=80 | inv | f10 | 33.1% | 1.14 | 1.40 / 1.01 | 0.17 / 0.23 |
| brk_g3 | leaders_above50 | >=50 | inv | f20 | 30.4% | 0.98 | 1.23 / 0.99 | 0.01 / 0.09 |
| brk_g3 | leaders_above50 | >=65 | inv | f20 | 33.6% | 1.05 | 1.50 / 0.78 | 0.08 / -0.01 |
| brk_g3 | leaders_above50 | >=80 | inv | f20 | 34.6% | 1.12 | 1.64 / 1.00 | 0.05 / 0.12 |
| lab30 | leaders_above50 | >=50 | + | f10 | 22.8% | 0.46 | 0.40 / 0.72 | 0.07 / 0.20 |
| lab30 | leaders_above50 | >=65 | + | f10 | 28.9% | 0.61 | 0.40 / 1.02 | 0.24 / 0.35 |
| lab30 | leaders_above50 | >=80 | + | f10 | 16.2% | 0.33 | 0.23 / 0.63 | 0.02 / 0.05 |
| lab30 | leaders_above50 | >=50 | + | f20 | 21.8% | 0.39 | 0.52 / 0.53 | -0.00 / -0.00 |
| lab30 | leaders_above50 | >=65 | + | f20 | 32.3% | 0.64 | 0.52 / 1.05 | 0.27 / 0.54 |
| lab30 | leaders_above50 | >=80 | + | f20 | 19.7% | 0.33 | 0.23 / 0.74 | -0.04 / 0.06 |
| lab30 | leaders_above50 | >=50 | inv | f10 | 8.7% | 0.19 | 0.08 / 0.38 | 0.07 / 0.12 |
| lab30 | leaders_above50 | >=65 | inv | f10 | 11.3% | 0.24 | 0.20 / 0.47 | 0.09 / 0.11 |
| lab30 | leaders_above50 | >=80 | inv | f10 | 6.4% | 0.13 | 0.11 / 0.23 | -0.16 / -0.33 |
| lab30 | leaders_above50 | >=50 | inv | f20 | 12.2% | 0.23 | 0.18 / 0.45 | -0.04 / -0.10 |
| lab30 | leaders_above50 | >=65 | inv | f20 | 10.6% | 0.20 | 0.26 / 0.34 | -0.13 / -0.26 |
| lab30 | leaders_above50 | >=80 | inv | f20 | 11.7% | 0.24 | 0.25 / 0.38 | -0.13 / -0.30 |
| lab30 | lab_checklist | 3tier | + | f10 | 23.2% | 0.39 | 0.48 / 0.72 | 0.19 / 0.27 |
| lab30 | lab_checklist | 6/6+tb>=2 | + | f10 | 17.1% | 0.30 | 0.41 / 0.51 | 0.18 / 0.25 |
| lab30 | lab_checklist | pts>=5 | + | f10 | 30.4% | 0.54 | 0.73 / 0.90 | 0.24 / 0.34 |
| lab30 | lab_checklist | pts>=6 | + | f10 | 17.4% | 0.30 | 0.42 / 0.48 | 0.18 / 0.21 |
| lab30 | lab_checklist | 3tier | + | f20 | 26.8% | 0.52 | 0.51 / 0.88 | 0.18 / 0.27 |
| lab30 | lab_checklist | 6/6+tb>=2 | + | f20 | 21.7% | 0.38 | 0.41 / 0.71 | 0.11 / 0.15 |
| lab30 | lab_checklist | pts>=5 | + | f20 | 23.9% | 0.50 | 0.64 / 0.64 | 0.13 / -0.04 |
| lab30 | lab_checklist | pts>=6 | + | f20 | 16.2% | 0.28 | 0.41 / 0.40 | -0.01 / -0.16 |
| lab30 | lab_checklist | 3tier | inv | f10 | 14.3% | 0.30 | 0.11 / 0.57 | -0.07 / 0.08 |
| lab30 | lab_checklist | 6/6+tb>=2 | inv | f10 | 13.4% | 0.28 | 0.07 / 0.59 | -0.10 / 0.06 |
| lab30 | lab_checklist | pts>=5 | inv | f10 | 8.0% | 0.15 | 0.02 / 0.36 | -0.22 / -0.32 |
| lab30 | lab_checklist | pts>=6 | inv | f10 | 10.8% | 0.22 | 0.22 / 0.33 | -0.17 / -0.20 |
| lab30 | lab_checklist | 3tier | inv | f20 | 15.5% | 0.29 | 0.25 / 0.49 | -0.09 / -0.02 |
| lab30 | lab_checklist | 6/6+tb>=2 | inv | f20 | 16.5% | 0.33 | 0.28 / 0.56 | -0.04 / 0.03 |
| lab30 | lab_checklist | pts>=5 | inv | f20 | 10.0% | 0.19 | 0.04 / 0.38 | -0.18 / -0.17 |
| lab30 | lab_checklist | pts>=6 | inv | f20 | 12.8% | 0.27 | 0.19 / 0.44 | -0.11 / -0.09 |

### His variant: a 3-tier 0.2 / 0.3 / 0.5% map (cut points ours, set after seeing the dose curves: in-sample)

| run | CAGR | max DD | MAR | MAR 2018-21 / 2022-26 | avg risk asked | vs matched flat (all / 2022-26) | taken |
|---|---|---|---|---|---|---|---|
| brk_all: flat 0.5% | 27.4% | -34% | 0.81 | 1.07 / 0.66 | 0.50% | 2152 |
| brk_all: stop width <= 0.3 ATR 0.5%, <= 0.7 0.3%, wider 0.2% (full-day width) | 44.3% | -33% | 1.34 | 1.97 / 1.30 | 0.33% | 0.28 / 0.27 | 2594 |
| brk_all: same on the live-knowable width | 29.5% | -33% | 0.90 | 1.25 / 0.77 | 0.48% | 0.03 / 0.02 | 2215 |
| brk_all: leaders above 50SMA >= 65% 0.5%, 50-65% 0.3%, < 50% 0.2% | 29.8% | -36% | 0.82 | 0.97 / 0.80 | 0.43% | -0.18 / -0.14 | 2318 |
| brk_all: same, inverted (weak breadth 0.5%) | 32.1% | -27% | 1.17 | 1.61 / 0.94 | 0.23% | -0.09 / -0.25 | 3029 |
| brk_g3: flat 0.5% | 38.8% | -39% | 0.99 | 1.53 / 0.88 | 0.50% | 1243 |
| brk_g3: stop width <= 0.3 ATR 0.5%, <= 0.7 0.3%, wider 0.2% (full-day width) | 40.6% | -34% | 1.21 | 2.07 / 1.07 | 0.33% | 0.19 / 0.24 | 1441 |
| brk_g3: same on the live-knowable width | 38.6% | -41% | 0.95 | 1.75 / 0.83 | 0.48% | -0.07 / -0.06 | 1267 |
| brk_g3: leaders above 50SMA >= 65% 0.5%, 50-65% 0.3%, < 50% 0.2% | 35.8% | -37% | 0.97 | 1.40 / 0.88 | 0.44% | -0.07 / -0.01 | 1313 |
| brk_g3: same, inverted (weak breadth 0.5%) | 31.8% | -31% | 1.02 | 1.37 / 0.83 | 0.23% | 0.05 / -0.03 | 1687 |
| lab30: flat 0.5% | 19.9% | -56% | 0.36 | 0.43 / 0.53 | 0.50% | 1328 |
| lab30: stop width <= 0.3 ATR 0.5%, <= 0.7 0.3%, wider 0.2% (full-day width) | 22.0% | -53% | 0.42 | 0.25 / 0.85 | 0.32% | 0.05 / 0.17 | 1814 |
| lab30: leaders above 50SMA >= 65% 0.5%, 50-65% 0.3%, < 50% 0.2% | 26.3% | -45% | 0.59 | 0.51 / 0.80 | 0.42% | 0.21 / 0.29 | 1495 |
| lab30: same, inverted (weak breadth 0.5%) | 11.9% | -48% | 0.25 | 0.23 / 0.42 | 0.23% | -0.05 / -0.14 | 2055 |
| lab30: checklist 6/6 0.5%, 5/6 0.3%, <= 4 0.2% | 21.1% | -55% | 0.39 | 0.40 / 0.68 | 0.25% | 0.05 / 0.09 | 2017 |

