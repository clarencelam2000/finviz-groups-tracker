# Setup ledger — every entry/exit/market combination we have tested, in one table

> Started 2026-12-17 (owner ask: "a table … that future Claude sessions can keep adding to").
> **Add a row whenever a study tests a setup.** Keep the columns. Put the definition of any new
> list, entry, stop, exit or market rule in § Definitions, and how to rerun it in § Replicate.
> Read `knowledge/alpha-study-working-agreement.md` first: it says how the owner wants this
> work done (tune the conditions, report the shape, halves are a check not a veto).

## How to read a row

- **R / trade** = average R per trade after 0.02 ATR slippage per side, no cap on winners. A row
  is one way to trade one list: which stocks (list), when to buy (entry), where the stop goes,
  when to sell (exit), and in which market.
- **Win / avg win / avg loss / 10R+** = the shape. The owner trades for the tail (Martin Luk lost
  731 trades in 2025 and still set the record: small losses, big winners). A 12% win rate with
  +13R average wins is the target shape, not a weakness.
- **Halves** = R / trade in 2017–21 and 2022–26. A sanity check: a big gap means say so and look at
  the years. It is not a veto.
- 10 years = Yahoo daily bars, 2016-12 → 2026-12, ~2,300 stocks in today's radar industry/theme
  member lists (survivorship: today's members; the same bias is in the "all gated stocks" control
  rows, so compare against them).

## The table

Defaults unless the row says otherwise: entry bought at the trigger day's close, stop = that day's
low, list membership and market state decided at the prior close, max hold 120 sessions.

| # | List | Entry | Stock trend | Stop cap | Exit | Market | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | Halves | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Top 20 RS | U&R prior low | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | any | 3,370 | +0.41 | 12.7 | 11.5 | −1.19 | 3.8% | +0.47 / +0.37 | [a] |
| 2 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | SPY uptrend | 1,569 | +0.42 | 11.7 | 12.6 | −1.19 | 4.0% | +0.27 / +0.55 | [a] |
| 3 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | SPY FTD window | 845 | +0.75 | 13.8 | 12.9 | −1.20 | 5.2% | +1.44 / +0.34 | [a] |
| 4 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 2,406 | +0.53 | 12.1 | 13.1 | −1.20 | 4.2% | +0.53 / +0.53 | [a] |
| 5 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up | 2,210 | +0.61 | 12.1 | 13.8 | −1.19 | 4.5% | +0.59 / +0.64 | [a] |
| 6 | **Top 20 RS** | **U&R prior low** | **9 & 21 rising** | **≤ 1 ATR** | **close < 50SMA** | **my_up AND up-or-FTD** | **2,002** | **+0.66** | 12.3 | 14.0 | −1.20 | 4.6% | **+0.67 / +0.66** | [b] |
| 7 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | neither up nor FTD | 964 | +0.12 | 14.2 | 7.9 | −1.18 | 2.7% | +0.26 / +0.05 | [a] |
| 8 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | engine (live) | up or FTD | 2,406 | +0.26 | 17.5 | 5.7 | −0.88 | 2.7% | +0.22 / +0.30 | [b] |
| 9 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | engine minus both 20SMA rules | up or FTD | 2,406 | +0.38 | 9.9 | 11.4 | −0.84 | 3.0% | +0.41 / +0.35 | [b] |
| 10 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | engine minus 20SMA rules and breakeven | up or FTD | 2,406 | +0.51 | 14.1 | 11.0 | −1.21 | 4.1% | +0.57 / +0.47 | [b] |
| 11 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | owner trim: 20% at +3R, BE, rest on close < 9EMA | up or FTD | 2,406 | +0.07 | 26.4 | 3.7 | −1.21 | 2.1% | +0.05 / +0.10 | [b] |
| 12 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | trim 10% at +5R, BE, rest on close < 50SMA | up or FTD | 2,406 | +0.49 | 18.1 | 8.2 | −1.21 | 4.0% | +0.45 / +0.52 | [b] |
| 13 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | close < 21EMA | up or FTD | 2,406 | +0.33 | — | — | — | — | — | [b] |
| 14 | Top 20 RS | U&R prior low | 9 & 21 rising | ≤ 1 ATR | close < 9EMA | up or FTD | 2,406 | +0.09 | 22.4 | 4.2 | −1.09 | 2.6% | +0.05 / +0.13 | [b] |
| 15 | Top 20 RS | U&R prior low | 9 & 21 rising | stop < 3% of price | close < 50SMA | up or FTD | 1,434 | +0.48 | — | — | — | — | — | [b] |
| 16 | Top 20 RS | U&R prior low | 9 & 21 rising | none | close < 50SMA | up or FTD | 2,789 | +0.48 | — | — | — | — | — | [b] |
| 17 | Top 20 RS | U&R 9EMA | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 2,001 | +0.71 | 10.9 | 16.2 | −1.19 | 3.8% | **+1.41 / +0.09** | [b] |
| 18 | Top 20 RS | U&R 9EMA | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 1,666 | +0.87 | 10.7 | 18.2 | −1.20 | 4.1% | +1.75 / +0.12 | [b] |
| 19 | Top 20 RS | U&R 9EMA | 9 & 21 rising | stop < 3% | close < 50SMA | up or FTD | 1,156 | +0.44 | — | — | — | — | — | [b] |
| 20 | Top 20 RS | U&R 10EMA | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 1,869 | +0.35 | 10.3 | 14.0 | −1.21 | 3.3% | +0.87 / −0.07 | [b] |
| 21 | Top 20 RS | U&R 21EMA | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 925 | +0.15 | 11.7 | 11.1 | −1.29 | 2.5% | +0.35 / −0.02 | [b] |
| 22 | Top 20 RS | U&R 21EMA | 9 & 21 rising | stop < 3% | close < 50SMA | up or FTD | 500 | −0.27 | — | — | — | — | — | [b] |
| 23 | Top 20 RS | U&R 50SMA | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 211 | −0.21 | 13.7 | 5.2 | −1.07 | 2.8% | −0.14 / −0.28 | [b] |
| 24 | Top 20 RS | U&R 50SMA | 9 & 21 rising | ≤ 1 ATR | close < 9EMA | up or FTD | 211 | +0.19 | 29.9 | 2.9 | −0.98 | 1.9% | +0.13 / +0.26 | [b] |
| 25 | Top 20 RS | prior-day-high break (stop prior low) | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 4,061 | +0.22 | 14.0 | 8.1 | −1.07 | 3.5% | +0.52 / −0.06 | [b] |
| 26 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 7,412 | +0.47 | 11.3 | 13.6 | −1.21 | 3.6% | +0.81 / +0.17 | [b] |
| 27 | Top 50 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up | 18,282 | +0.38 | — | 12.2 | — | — | +0.45 / +0.32 | [b] |
| 28 | RS line new high before price (RSNHBP) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up | 1,524 | +0.58 | — | 10.3 | — | — | +1.00 / +0.12 | [b] |
| 29 | RSNHBP | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 3,206 | −0.16 | — | 7.0 | — | — | +0.27 / −0.45 | [b] |
| 30 | RS line new high (RSNH) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up | 3,934 | +0.11 | — | 11.0 | — | — | +0.31 / −0.05 | [b] |
| 31 | All gated stocks, random 3% (control) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | up or FTD | 10,672 | +0.06 | — | 9.2 | — | — | +0.08 / +0.05 | [b] |
| 32 | Top 20 RS (any setup, no filters) | every trigger | — | none | close < 50SMA | any | 31,206 | +0.28 | 16.0 | 7.5 | −1.10 | 3.0% | +0.37 / +0.20 | [b] |
| 33 | Top 20 RS (any setup, no filters) | every trigger | — | none | engine (live) | any | 31,206 | +0.07 | 23.1 | 2.9 | −0.78 | 1.5% | +0.16 / +0.01 | [b] |
| 34 | Gated universe (no RS) | every trigger | — | none | close < 50SMA | any | 1,170,929 | −0.04 | 15.9 | 5.7 | −1.11 | 2.4% | +0.01 / −0.08 | [a] |
| 35 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 6,110 | +0.61 | 11.1 | 15.2 | — | 3.9% | +1.05 / +0.23 | [c] |
| 36 | Top 20 RS, **RS rating ≥ 98** | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 4,087 | +1.00 | 11.8 | 17.5 | — | 4.7% | +2.04 / +0.38 | [c] |
| 37 | Top 20 RS, RS rating < 98 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 2,023 | −0.19 | 9.6 | 9.5 | — | 2.4% | −0.14 / −0.27 | [c] |
| 38 | Top 20 RS, **$ volume ≥ $125M/day** | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 2,447 | +1.55 | 14.3 | 18.1 | — | 5.9% | +3.03 / +0.54 | [c] |
| 39 | Top 20 RS, $ volume < $125M/day | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 3,663 | −0.02 | 9.0 | 12.0 | — | 2.6% | −0.04 / −0.00 | [c] |
| 40 | Top 20 RS, not crowded (≤ 2 list names in its industry) & not stale (< 17 of last 20 days on the list) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 4,216 | +0.99 | 12.6 | 16.3 | — | 4.9% | +1.41 / +0.63 | [c] |
| 41 | Top 20 RS, universe % above 50SMA up ≥ 10pp in 10 sessions | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 2,144 | +1.09 | 12.5 | 17.2 | — | 5.2% | +1.59 / +0.74 | [c] |
| 42 | Top 20 RS, RS ≥ 98 & $vol ≥ $125M & ≥ 0.45 ATR over 21EMA & stop ≥ 1.5% ("refined") | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 1,256 | +2.23 | 16.0 | 20.0 | — | 6.6% | +5.69 / +0.55 | [c] |
| 43 | same as 42 | U&R prior low | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD | 425 | +1.55 | 16.5 | 15.2 | — | 6.6% | +3.22 / +0.83 | [c] |

Sources: [a] `knowledge/rs-entry-conditions-2026-12.md` § 3 (`knowledge/picks-sources/tune.py`,
`tune_results.csv`). [b] same doc § Round 2 (`knowledge/picks-sources/exits.py` + `cuts*.py`,
`grid_*.csv`, `cuts.json`). [c] `knowledge/rs-winners-losers-features-2026-12.md` (`feat.py`, `feat_an.py`, `feat2.py`, `feat2_out.txt`). "—" = not pulled for that row yet; the CSVs have it.

## Definitions

**Lists** (membership at the prior close):
- *Gated universe*: radar-universe stock, close above its 50SMA and ≤ `EXT_MAX_ATR` ATR above it,
  ≥ $ volume floor, within the near-high band of its 52-week high (`analyze_picks_sources.build_sets`).
- *Top N RS*: the N highest radar RS ratings (`theme_radar` RS, 1–99) from the session BEFORE the
  prior close (the live pipeline reads a radar one session old), pre-filtered on close > 50SMA, $
  volume, near-high; then the gate. = the live `top_rs` Picks bucket (N = 20).
- *RSNH*: RS line (close ÷ SPY) at its 252-session high, and gated. *RSNHBP*: RS line at a high
  while the close is not at its 52-week closing high. Both are **lists**, not entries: the entry
  is still a U&R or a prior-day-high break.

**Entries** (`exits.py` triggers, levels from the prior bar):
- *U&R prior low*: today's low < yesterday's low and today's close > yesterday's low. Buy at the
  close, stop = today's low.
- *U&R 9EMA / 10EMA / 21EMA / 50SMA*: same with yesterday's EMA/SMA value as the level.
- *Prior-day-high break*: buy at max(open, yesterday's high) when today's high > yesterday's
  high, stop = yesterday's low; a same-day stop-out counts.
- *9 & 21 rising*: the stock's EMA9 and EMA21 at the prior close are above their values 5 sessions
  earlier.
- *Stop cap*: (entry − stop) ÷ ATR14 ≤ x, or (entry − stop) ÷ entry < x %.

**Exits:**
- *close < MA*: sell at the close of the first day that closes below that line; the stop stays at
  the entry-day low.
- *engine (live)*: port of `worker-positions/src/advance.js`: breakeven once the high reaches +1R;
  stop trails the 20SMA until the 50SMA is above entry, then the 50SMA; sell on 2 closes in a row
  below the 20SMA, a close below the 50SMA, or a 3-ATR one-day drop; trim 10% of what's left at
  each whole ATR ≥ 7 above the 50SMA.
- *engine minus both 20SMA rules*: no 20SMA trail (stop sits at the initial stop/breakeven until
  the 50SMA trail starts) and no 2-closes-below-20SMA exit.
- *owner trim* (`own_<k>R_<pct>_<pre>_<post>`): sell pct at +kR (intraday high reaches it; a gap
  above fills at the open), move the stop to entry, sell the rest at the first close below `post`.
  Before the trim the trade exits on the stop or a close below `pre` (`stop` = stop only).

**Markets** (decided at the prior close, `tune.py`):
- *SPY uptrend* (owner's definition): close > EMA21, EMA21 > its value 5 sessions earlier, EMA21 >
  SMA50, SMA50 > its value 5 sessions earlier.
- *FTD window*: SPY (or QQQ) closes ≥ 8% under its 252-session closing high (correction); on day
  4+ of the rally attempt (day 1 = the lowest close) the index closes up ≥ 1.25% on higher volume
  than the day before. The window lasts 40 sessions, or until a close under the rally low. It re-arms
  only after the rally low breaks or a new 252-session high. SPY had 16 FTDs in 10 years, QQQ 26.
- *up or FTD*: SPY or QQQ in an uptrend, or either in an FTD window. 72% of sessions.
- *my_up*: (SPY close > SMA50 and QQQ close > SMA50), or either index fell ≥ 8% from its
  252-session closing high in the last 60 sessions and now closes above a rising EMA21. 68% of
  sessions.
- *my_up AND up-or-FTD*: both true. 62% of sessions.

## Replicate

```bash
# 10 years of daily bars for the radar universe (~2,300 symbols, ~25 min, cached)
python3 knowledge/picks-sources/fetch10y.py     # or scripts/analyze_picks_sources.py --fetch
python3 knowledge/picks-sources/exits.py        # triggers x exits -> exits_trades.pkl (~2 min, 4 cores)
python3 knowledge/picks-sources/cuts.py         # grids -> grid_*.csv, cuts.json
python3 knowledge/picks-sources/tune.py         # market x stock-condition grid -> tune.csv (round 1)
```
Paths at the top of each script point at a scratch folder; change `OUT`/`CACHE`. The scripts are
research copies; the reusable pieces live in `scripts/analyze_picks_sources.py`,
`scripts/analyze_radar_stages.py` (`setup_triggers`) and `scripts/analyze_r_expectancy.py`
(`_manage_engine`, `ENGINE_*`).

## Backlog

`SETUP-LEDGER-BACKFILL` (SPRINT): go through `knowledge/` and earlier PRs and add their setups
here. Many earlier studies used methods the owner has since rejected (pp buy-and-hold, capped
stops, 1-day horizons, a shuffled-noise line or the worse half as the ranking). Rerun those with
this table's method before adding them, or add them marked "old method".
