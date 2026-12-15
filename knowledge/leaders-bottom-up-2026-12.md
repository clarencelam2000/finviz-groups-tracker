# Leaders bottom-up (Minervini trend template → groups), 2026-12-15

Research only. None of these findings go into app copy (root CLAUDE.md § The app shows facts).
Code: `scripts/theme_radar.py` (radar schema 4: `trend_template()`, `rs_rating()`),
`scripts/analyze_leaders.py` (this study), PWA Themes → Leaders.

## Owner ask

"Use the theme → stocks and industry → stocks maps more. Can we do screeners with the data we
have? A bottom-up view: which stocks start to meet a criteria or show strength, then which themes
and industries they belong to, like Mark Minervini does."

## Where the maps were already used (before this work)

Lookup "Inside <industry>" (members, participation, radar), Lookup Finviz themes, Themes → Radar /
Participation / Ranks, rank-chart breadth + bursts, Movers/Momentum card % > 21EMA, Picks ⚡ wave
chip, AI brief participation. All of them start from the **group** and look in. Nothing started
from the **stock** and looked out, and nothing measured a trend template or an RS rating per stock.

## What was built

- The radar already pulls 2 years of Yahoo daily bars for every member (~2,300 $1B+ stocks:
  top 40 per Finviz industry + every Finviz theme member). So the trend template and RS rating
  cost no new requests: ~10 s of extra compute in the nightly run.
- Per stock (today): RS rating 1–99, template criteria met 0–8, % below 52-week closing high,
  new-high flag. Per industry / theme per session (130): passing count, members with a read,
  new 52-week closing highs.
- Themes → Leaders: a screen (template, new high, ⚡ burst, ★ +15%/10d, ◆ volume surge, RS ≥,
  off high ≤, $ volume ≥; all AND), then groups ranked by how many members pass (or share), with
  the passing tickers as chips; Stocks mode lists the passers with their industry and themes.
  A market line: stocks passing the template per day (sum of industries) and new highs.
- Lookup "Radar today": the stock's RS, template score and distance from the 52-week high.

## Choices made without the owner (all reversible, display-only)

| Choice | Picked | Why / alternative |
|---|---|---|
| Template criteria | Minervini's 8 as published | His own list; only "200-day rising" needs a length: 21 sessions (his minimum; he prefers 4–5 months) |
| 52-week high / low | Closing prices | The chart cache keeps closes only. Finviz's 52W High uses intraday highs, so our "% off high" reads a bit smaller |
| RS rating | 2·r63 + r126 + r189 + r252, percentile × 99 | The common public approximation of IBD's RS. Universe = the radar's ~2,300 $1B+ stocks, not the whole market, so 70 here is a stiffer bar than IBD 70 |
| Stocks with < 273 sessions | No read (not counted, not in the denominator) | 200-day SMA + 21-session slope + 252-session RS need it. Hides recent IPOs, which Minervini likes; a separate IPO screen would be needed |
| Default screen | Trend template on, everything else Any | The owner's stated style is "leaders in leading groups" |
| History (Δ, line, Rising sort) | Only template-alone and new-highs-alone | Only those are stored per session; storing every combination would multiply the file |
| Themes | After the 4+-theme de-dup (same as radar/breadth) | So one mega cap can't count in 17 themes. Means mega caps don't appear under themes; industries have them |

## Bug found on the way (fixed in the same PR): RADAR-THIN-LAST

On 2026-12-14 at ~20:40 ET, Yahoo's daily chart had a 2026-12-14 bar with a **null close for all
but 8 of 2,306 symbols**. The radar would have written 2026-12-14 as its last session priced on 8
stocks, so every count (bursts, leaders) read ~0 for "today". `trim_thin_sessions()` now drops
trailing sessions priced on under `MIN_SESSION_PRICED_SHARE` (50%) of symbols; the PWA's
existing "radar prices stop at …" line then says the file is a day behind. Unknown how often this
happens on the 17:xx ET Actions run (the 22:20Z run on 12-14 got real closes).

## Numbers today (radar as of 2026-12-11 close, from a local run)

- 296 of 2,236 stocks with a year of prices pass the template (13%); the count was 380–395 in
  June–August, 225 at the end of September, ~280–350 since. 19 new 52-week closing highs on 12-11.
- Most passing members: Biotechnology 18/39 (+5 in 10 sessions), Entertainment 15/25, Software –
  Infrastructure 13/38, Software – Application 12/37, Diagnostics & Research 11/28. REIT – Hotel &
  Motel 9/9. Themes: Healthcare & Biotech 15/75, Software 9/44.
- NVDA (RS 9, 47% off its closing high) and GOOGL (RS 19) fail; LLY passes (RS 89); MU has
  RS 94 but only 4/8 (38% off its high).

## Outcome study (`python scripts/analyze_leaders.py --bars-cache DIR`)

46 dates (every 5th session, 2026-01-05 → 2026-11-25), 136 industries with ≥ 8 members read.
Excess = forward basket return (median-member index) minus the median industry, pp.

**Group ranking: top 10 industries by each signal**

| Signal | 10 sessions | Days > 0 | 20 sessions | Days > 0 |
|---|---|---|---|---|
| Share passing (`share`) | +0.05 | 48% | −0.53 | 55% |
| Passing count change over 10 sessions (`count_chg`) | −0.23 | 43% | −0.40 | 36% |
| Both (`share+chg`) | −0.13 | 54% | −0.15 | 55% |
| Baseline: 1-month basket return (`ret_1m`) | −0.07 | 52% | +0.13 | 57% |

Nothing separates from the median industry in this year, including the plain momentum baseline,
so the leader count is **not** a better group-ranking input than what the app already has. Split by
SPY above/below its 50-day: `share`, `ret_1m` and `share+chg` change sign between regimes,
`count_chg` is negative in both (table in the script output), 20–26 dates per side.

**Leaders in leading groups: template stocks by their industry's share**

Among stocks passing the template on a date, median forward return of those whose industry is in
the top third by share minus those in the bottom third:

| Horizon | All | Days > 0 | SPY > 50SMA | SPY < 50SMA | Dates | Stocks per side |
|---|---|---|---|---|---|---|
| 10 sessions | +0.43 | 66% | +0.28 | +0.96 | 32 | 279 / 19 |
| 20 sessions | +0.53 | 58% | +0.50 | +0.67 | 31 | 280 / 20 |

Positive in both regimes: a template stock in a group where many members also pass did better
than one standing alone. 32 dates, overlapping windows, ~20 stocks on the thin side, one year:
don't size on it. It supports showing the group context next to a stock, not a scoring change.

## Limits

- Today's member lists for the whole history (survivorship), same as breadth and radar.
- One year of template history (2 years of bars minus warmup). The 10-year rerun the radar study
  did would need the probe cache (`knowledge/theme-radar-probe/`).
- One bad Yahoo bar (unadjusted split) moves that stock's SMAs and 52-week range until it rolls
  out; it moves a group count by at most 1.

## Ideas not built (tracked in SPRINT)

- LEADERS-TAPE: the market-wide passing count as a tape read (Minervini watches the number of
  stocks meeting the template). Needs the owner's yes and a look at how it lines up with the
  Today tape states.
- LEADERS-IPO: a screen for stocks with < 1 year of prices (new issues), which the template can't read.
- LEADERS-PICKS: show a pick's industry "N of M pass the template" on Picks rows (display only).
