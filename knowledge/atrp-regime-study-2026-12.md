# ATRP vs own 50-day average: do elevated-ATRP picks fail more? (2026-12-04)

> **Preliminary, superseded in part (2026-12-05).** The −3.2pp / −4.6% streak figures here weight
> busy dates heavily. With one number per date the 21+ streak is −1.2pp, about zero since
> September, and ratio ≥ 1.2 shows no edge. See `knowledge/atrp-sensitivity-2026-12.md`. The
> "fade/skip flag" recommendation below was not adopted: the app shows facts only.


## Headline

**Mostly yes at the 10-session hold, and it survives the ATR-unit view; it is a regime story at 5 sessions.**
Picks whose ATRP is 1.2x+ its own 50d average lose about 3.5% over 10 sessions vs -1.25% for the whole pick pool,
and in ATR units about -0.4 vs -0.29 for the pool. The cleanest version of the claim is the **streak**:
names with ATRP above average for **21+ sessions in a row** are the worst bucket (-4.6% / -0.61 ATR at 10d, hit rate 34% vs 44% pool).
**Regime matters:** with SPY above its 50d SMA the damage is bigger (5d: -3.1% for elevated vs -0.8% pool, -0.36 ATR vs -0.14).
With SPY below its 50d SMA, elevated names did *better* over 5 sessions (+1.4% vs +0.25% pool, 24 dates) and then gave it back by 10d.
Do not read this as "ATRP above average is bad": mild elevation (1.0-1.2) is the best bucket, better than the pool.

Decision for you: **treat 21+ day above-average ATRP streaks (or ratio >= 1.2) as a fade/skip flag for 10-session holds in a SPY-above-50d tape; do not size on it in a SPY-below-50d tape.** Cost of not deciding: you keep taking ~1,400 of 21,000 events (7%) that were the pool's worst.
Note the whole pool is negative over this window (picks averaged -1.25% at 10d), so everything here is "less bad vs more bad", not "winners vs losers".

## Robustness check (main session, 2026-12-04)

The pool numbers above weight a ticker by how many days it was picked, and big pick days can
dominate. Re-cut from the same `events.csv`: each event's 10-session return minus the mean of
all picks **on the same date** (same-day spread), then also averaged **per ticker** first.

| Flag | events (10d settled) | tickers | same-day spread | per-ticker spread | dates beating that day's pool |
|---|---|---|---|---|---|
| Streak 21+ above avg | 898 | 443 (all horizons) | −3.16pp | −3.20pp | 33 / 80 |
| Ratio ≥ 1.2 | 798 | 322 (all horizons) | −1.90pp | −1.08pp | 43 / 76 |
| Mild 1.0–1.2 | 3,948 | — | +0.70pp | −0.71pp | 47 / 80 |

What this changes:
- **The 21+ streak flag holds up.** About −3.2pp vs the same day's pool whichever way it is
  averaged, spread across 443 tickers, so it isn't a handful of names repeating. It lags the
  pool on 47 of 80 dates, so the average comes partly from big losing days rather than a steady
  drag: it is a skip-or-size-down tilt, not a sure loser.
- **Ratio ≥ 1.2 alone is weaker:** −1.08pp per ticker. Fine as a display chip, weaker as a filter.
- **"Mild elevation is the best bucket" does not survive:** it flips to −0.71pp per ticker. Ignore it.
- Window caveat, once: 89 dates in one stretch (Jun–Dec 2026) in which the whole pool lost money,
  and the 10-session windows overlap. Direction probably real, size not; don't size on −3.2pp.

## Setup

- Picks `data/picks/picks.csv`, dates 2026-06-25 to 2026-12-03, deduped to unique (date, ticker): 21,585 events, 1,575 tickers.
- 36 tickers failed to fetch from Yahoo (delisted/renamed/odd symbols, e.g. K, X, N, Y, QRVO, TECH). 21,173 events usable (enough bars for ratio and a SPY regime), 89 distinct dates.
- Regime: 65 dates SPY above its 50d SMA, 24 below. Events: 16,370 above, 4,803 below.
- Baseline = the whole pick pool on the same dates. ATR-unit return = forward % / ATRP (so a 1.0 means the stock moved one typical daily range per day-ATR of price).
- Reproduce: `python3 scripts/analyze_atrp.py` (bars cached in `exports/atrp_yahoo_cache/`, gitignored; override with `--cache`).

## By ratio (ATRP / its 50d average), all dates

| Bucket | n | dates | 5d mean % | 5d med % | 5d hit % | 5d ATR-units | 10d mean % | 10d med % | 10d hit % | 10d ATR-units | stopped 1 ATR/5d % | median MAE (ATR) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| POOL | 21173 | 89 | -0.58 | -0.40 | 46.5 | -0.12 | -1.25 | -1.12 | 43.8 | -0.29 | 51.8 | 1.04 |
| normal <1.0 | 15180 | 89 | -0.58 | -0.47 | 45.9 | -0.13 | -1.36 | -1.27 | 43.0 | -0.34 | 53.5 | 1.09 |
| mild 1.0-1.2 | 5020 | 89 | -0.33 | -0.11 | 49.0 | -0.06 | -0.40 | -0.26 | 48.4 | -0.06 | 46.5 | 0.93 |
| elevated 1.2-1.5 | 882 | 85 | -1.72 | -0.87 | 45.0 | -0.18 | -3.53 | -3.81 | 37.5 | -0.44 | 50.2 | 1.01 |
| very >=1.5 | 91 | 39 | -2.09 | -1.71 | 38.5 | -0.25 | -3.16 | -4.55 | 31.8 | -0.37 | 44.0 | 0.93 |

## By ratio, SPY above 50d SMA (65 dates)

| Bucket | n | dates | 5d mean % | 5d hit % | 5d ATR | 10d mean % | 10d hit % | 10d ATR | stopped % | med MAE |
|---|---|---|---|---|---|---|---|---|---|---|
| POOL | 16370 | 65 | -0.77 | 45.4 | -0.14 | -1.25 | 44.2 | -0.26 | 51.6 | 1.04 |
| normal | 12558 | 65 | -0.70 | 45.3 | -0.14 | -1.35 | 43.3 | -0.31 | 53.1 | 1.08 |
| mild | 3167 | 65 | -0.62 | 47.7 | -0.09 | -0.34 | 49.3 | -0.01 | 45.3 | 0.91 |
| elevated | 564 | 62 | -3.13 | 38.7 | -0.36 | -3.80 | 36.2 | -0.45 | 53.7 | 1.07 |
| very | 81 | 31 | -2.45 | 35.8 | -0.31 | -3.40 | 29.6 | -0.42 | 43.2 | 0.92 |

## By ratio, SPY below 50d SMA (24 dates)

| Bucket | n | dates | 5d mean % | 5d hit % | 5d ATR | 10d mean % | 10d hit % | 10d ATR | stopped % | med MAE |
|---|---|---|---|---|---|---|---|---|---|---|
| POOL | 4803 | 24 | 0.25 | 50.8 | -0.03 | -1.25 | 41.9 | -0.45 | 52.7 | 1.06 |
| normal | 2622 | 24 | 0.06 | 49.2 | -0.08 | -1.40 | 40.6 | -0.53 | 55.7 | 1.13 |
| mild | 1853 | 24 | 0.36 | 52.2 | 0.02 | -0.62 | 45.1 | -0.26 | 49.4 | 0.98 |
| elevated | 318 | 23 | 1.38 | 58.8 | 0.23 | -2.47 | 42.5 | -0.40 | 42.4 | 0.83 |
| very | 10 | 8 | 0.85 | 60.0 | 0.24 | -0.37 | 57.1 | 0.19 | 50.0 | 1.03 |

(The "very" bucket in the weak tape is 10 events: ignore it.)

## By streak (consecutive sessions with ATRP above its 50d average), all dates

| Bucket | n | 5d mean % | 5d hit % | 5d ATR | 10d mean % | 10d med % | 10d hit % | 10d ATR | stopped % | med MAE |
|---|---|---|---|---|---|---|---|---|---|---|
| POOL | 21173 | -0.58 | 46.5 | -0.12 | -1.25 | -1.12 | 43.8 | -0.29 | 51.8 | 1.04 |
| 0 | 15180 | -0.58 | 45.9 | -0.13 | -1.36 | -1.27 | 43.0 | -0.34 | 53.5 | 1.09 |
| 1-5 | 1775 | -0.04 | 48.7 | -0.02 | 0.35 | 0.22 | 51.2 | 0.07 | 47.7 | 0.95 |
| 6-20 | 2400 | -0.09 | 51.3 | 0.00 | -0.39 | -0.46 | 47.6 | -0.08 | 44.0 | 0.87 |
| 21+ | 1407 | -2.42 | 41.3 | -0.32 | -4.64 | -4.53 | 33.6 | -0.61 | 52.0 | 1.05 |

## Streak by regime (5d / 10d mean %, 10d ATR-units, 10d hit %)

| Bucket | SPY>50d n | 5d % | 10d % | 10d ATR | 10d hit % | SPY<50d n | 5d % | 10d % | 10d ATR | 10d hit % |
|---|---|---|---|---|---|---|---|---|---|---|
| POOL | 16370 | -0.77 | -1.25 | -0.26 | 44.2 | 4803 | 0.25 | -1.25 | -0.45 | 41.9 |
| 0 | 12558 | -0.70 | -1.35 | -0.31 | 43.3 | 2622 | 0.06 | -1.40 | -0.53 | 40.6 |
| 1-5 | 1267 | -0.13 | 0.65 | 0.16 | 52.7 | 508 | 0.21 | -0.59 | -0.23 | 46.3 |
| 6-20 | 1489 | -0.60 | -0.42 | -0.07 | 47.9 | 911 | 0.92 | -0.25 | -0.16 | 46.5 |
| 21+ | 804 | -3.40 | -4.64 | -0.57 | 34.5 | 603 | 0.37 | -4.60 | -0.90 | 26.6 |

## What the numbers say in trader terms

- **Chop-back, not glide:** 21+ streak names are down at 10d in both tapes (-4.6%), hit rate 27-34%. In the weak tape they bounce for 5 sessions (+0.4%) and then fade, which fits "chops back to value".
- **Stops:** the 1-ATR stop is hit about 52% of the time for the 21+ streak and normal names alike (pool 52%). So the damage is in where it ends up after 10 sessions, not in a higher chance of tagging a 1-ATR stop within 5 sessions. Median MAE is ~1.0 ATR everywhere. The claim "breakouts fail more" shows up in 10d outcome, not in the early stop.
- **Ratio 1.0-1.2 and short streaks (1-5, 6-20) beat the pool**, i.e. mildly rising volatility looks like normal breakout expansion, and only sustained elevation is the problem.
- ATR-unit view does not erase the effect (elevated 10d -0.44 vs pool -0.29; 21+ streak -0.61 vs -0.29), so it is not just "bigger names move more".

## Caveats

Picks repeat across days and the same tape drives everyone, so the effective sample is the distinct dates (89, only 24 in the weak regime; "very elevated" is 91 events over 39 dates), and the pool itself is negative this window; don't size on this.

## What would change the conclusion

- A rerun over a window where the pool is positive over 10d (a real thrust): if elevated/long-streak names still lag the pool, the rule is robust; if they match it, this was a weak-tape artifact.
- Collapsing to one number per date and finding the streak 21+ gap shows up on fewer than ~60% of dates would mean a few big days drive the average.
- Excluding earnings gaps (ATRP spikes after a gap and mean-reverts mechanically) could shrink the effect; not tested here.
- If the "stopped at 1 ATR" rate for the flagged buckets were materially different from the pool on a longer sample, the early-stop framing would matter; right now it does not.
