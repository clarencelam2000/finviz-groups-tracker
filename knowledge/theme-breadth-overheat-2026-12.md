# Theme breadth "overheat" study (2026-12-10)

**Question (owner, 2026-12-10):** a public post (The Setup Factory / TSF Analytics) claimed that
when too many stocks in a theme are above both their 10 SMA and 21 EMA, the theme tops and then
bases for a couple of weeks before making new highs. Shown for cybersecurity (HACK) with 7 dated
tops. Can we rebuild the method, and does it hold for us, for any theme?

## Their method (reconstructed)

- Theme = a fixed basket of ~40 stocks ("40 constituents").
- Two daily lines: % of constituents closing above their 10-day SMA, and % above their 21-day EMA.
- "Overheated" = both lines in the top band (their circles sit at roughly 85–95%).
- Tops marked on the theme ETF (HACK) by vertical lines.

## Rebuild

- Basket: First Trust CIBR's current holdings (US listings, 41 names), scraped from
  `ftportfolios.com/Retail/Etf/EtfHoldings.aspx?Ticker=CIBR` (plain HTTP works from cloud).
- Bars: Yahoo daily chart API, 2 years, adjusted close.
- `b10` = % of names with close > SMA(10); `b21` = % with close > EMA(21, `adjust=False`).
- Match on 2026-12-09: ours **83% / 80%**, theirs **83% / 85%**. Every date they circled is in a
  ≥ 80% zone in ours. Different 40 names explain the gap; the method is reproduced.

## Test

Nine First Trust theme ETFs, each with its own holdings as the basket: CIBR (cyber), SKYY
(cloud), FDN (internet), QCLN (clean energy), GRID, FTXL (semis), NXTG (5G), AIRR (industrial),
CARZ (autos/EV). ~2 years each, 4,149 theme-days.

- Event = first day both lines ≥ T, with no overheated day in the prior 10 sessions.
- Forward: ETF log return 5/10/20 sessions, excess vs SPY; sessions until the ETF closes above its
  20-day closing high as of the event day (cap 60).
- Baselines: all theme-days, and a single-variable rule (ETF's own trailing 10-day return in its
  top decile).

| T = 85% | n | excess 5d | excess 10d | excess 20d | 20d > 0 | median sessions to new high |
|---|---|---|---|---|---|---|
| Overheat events | 55 | −0.53pp | +0.15pp | +1.41pp | 71% | 2 |
| All theme-days | 4,149 | +0.11pp | +0.19pp | +0.45pp | 59% | 9 |
| ETF top-decile 10d run | 423 | +0.22pp | +0.94pp | +2.17pp | 73% | 2 |

T = 80% and 90% give the same picture.

**By tape (SPY vs its 50 SMA):** SPY above (44 events): 5d −0.10, 10d +0.59, 20d +1.79pp.
SPY below (11 events): 5d −2.26, 10d −1.64, 20d −0.11pp. 11 events, don't size on it.

**Cybersecurity alone** (9 events): 10d −0.69pp, 20d −1.66pp; the two big losers were
2026-10-09 and 2026-10-26 (−19% and −13% over 20 sessions). Semis was the opposite (+3.5pp 20d).

## Findings

1. The breadth measure is easy to rebuild and matches theirs.
2. Across nine themes, overheated breadth did **not** mark tops over 10–20 sessions. It marked
   strength that kept going: better than an average day at 20 sessions, and a new 20-day high in
   a median of 2 sessions. It lost to simply "the ETF ran hard for 10 days".
3. What is real: a small 5-session pause (−0.5pp vs SPY), much bigger when SPY is below its
   50 SMA. Cybersecurity's own 2026 history does fit their story, which is why it looks so clean
   on their chart.
4. Their vertical lines sit at the price top inside each hot zone, which can only be picked in
   hindsight. The first hot day often came before more upside (e.g. cyber 2026-05-21: +8% in 5
   sessions).

## Limits

- Baskets are today's holdings (survivorship in the breadth line; forward returns use the ETF
  itself, so those are unaffected).
- ~2 years, mostly a rising tape.
- Not tried: Finviz industries as baskets (we have no per-industry ticker lists; the Finviz screener
  is Cloudflare-blocked from cloud but works from GitHub Actions).

Build follow-up: SPRINT `THEME-BREADTH`.

## Re-measure after owner pushback (same day)

The owner said the 2026 cyber chart clearly fits the claim, and that the first pass was measuring
the wrong thing. They were right, for three reasons:

1. **Wrong trigger timing.** The first pass measured from the *first* hot day. That day is
   usually early in the run (cyber 2026-05-21: +15% more max gain before the top). The claim
   is about what happens *after* the hot zone ends.
2. **Wrong yardstick.** Average 20-day return vs SPY hides the path. A base is a path
   (drawdown, time to a new high), and the average was moved mostly by two big October events.
3. **Inconsistent call-outs.** 2025-07-03 was also a correct top (−5.8% over 20 sessions; 49
   sessions to a new high) and wasn't highlighted.

**New measures** (on the theme ETF, intraday highs/lows): max gain and max loss over 10/20
sessions, sessions until a close above the high of the hot zone, % of events with a ≥5% drop
before that new high.

**Triggers:** `first_hot`; `every_hot`; `rollover` = first day the 10 SMA line falls below 75%
within 5 sessions of a hot day (known in real time); `price_rollover` = ETF closes below its
own 10 SMA within 5 sessions of a 20-day closing high (price-only control); TSF's own dates
(hindsight, not tradable); all days.

| Cyber 2026 | n | max gain 10d | max loss 10d | sessions to new high | ≥5% drop first |
|---|---|---|---|---|---|
| Breadth rollover | 6 | +1.5% | −7.2% | 24 | 67% |
| Price-only rollover | 5 | +3.3% | −5.5% | 24 | 80% |
| TSF dates (hindsight) | 7 | +0.6% | −10.8% | 26 | 71% |
| All days | 216 | +4.7% | −3.7% | 14.5 | 44% |

| All 9 themes, 2 years | n | max gain 10d | max loss 10d | sessions to new high | ≥5% drop first |
|---|---|---|---|---|---|
| Breadth rollover | 79 | +4.4% | −2.2% | 5 | 22% |
| Price-only rollover | 134 | +3.5% | −2.3% | 10 | 40% |
| All days | 4,149 | +3.4% | −3.0% | 9 | 41% |

**Revised findings.** In cyber 2026 the pattern is real: after breadth rolls over, a multi-week
base with a sizeable shakeout was the norm. The ETF's own chart (losing its 10 SMA right after a
high) gave the same read, usually 1–3 days later. Cyber 2025 and the other 8 themes do not show
it: after a breadth rollover they made new highs faster than on an average day.

**Not yet measured:** constituent-level max gain/loss (the names actually traded); R outcomes of
breakouts taken in hot vs cool themes (R-expectancy harness); length/peak of the hot zone as a
predictor of base length; price-new-high-on-lower-breadth divergence.
