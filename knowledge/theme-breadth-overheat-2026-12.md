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
