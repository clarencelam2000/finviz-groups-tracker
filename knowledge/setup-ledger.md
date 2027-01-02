# Setup ledger — every entry/exit/market combination we have tested, in one table

> **Note (2026-12-23, #670):** "engine (live)" in this table means the rules live when each row was run (stop trailed on the 20/50-day, breakeven at +1R). The live engine changed on 2026-12-23; rerun old rows with `ENGINE_RULES=v1`. The new rules have not been tested yet.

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
| 44 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 10,799 | +0.39 | 12.3 | 11.7 | −1.20 | 3.4% | +0.56 / +0.27 | [d] |
| 45 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | my_up AND up-or-FTD ("both") | 6,110 | +0.61 | 11.1 | 15.2 | −1.21 | 3.9% | +1.05 / +0.23 | [d] |
| 46 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | Webster up or FTD, SPY or QQQ | 7,255 | +0.35 | 11.0 | 13.0 | −1.21 | 3.6% | +0.73 / +0.06 | [d] |
| 47 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | Webster FTD state, SPY or QQQ | 3,566 | +0.58 | 12.0 | 13.8 | −1.22 | 4.4% | +1.09 / +0.29 | [d] |
| 48 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | Webster trouble, both indices (first-FTD line) | 326 | −0.42 | 7.4 | 7.8 | −1.07 | 0.3% | −0.15 / −0.87 | [d] |
| 49 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | Webster out or rally, both indices | 2,084 | +0.82 | 18.6 | 9.7 | −1.20 | 4.2% | −0.04 / +1.51 | [d] |
| 50 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | Webby 21EMA bullish stage 3, SPY or QQQ | 4,781 | +0.78 | 12.5 | 14.6 | −1.20 | 4.4% | +1.15 / +0.37 | [d] |
| 51 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA, or sell when neither index is Webster up/FTD | both | 6,110 | +0.13 | 17.2 | 6.5 | −1.19 | 3.0% | +0.34 / −0.04 | [d] |
| 52 | Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA, or sell on QQQ close < 50SMA | both | 6,110 | +0.29 | 16.2 | 7.9 | −1.19 | 3.4% | +0.62 / +0.02 | [d] |
| 53 | Top 20 RS | U&R 21EMA, first touch after a 3+ ATR run in 20 sessions | 9 & 21 rising | none | close < 50SMA | any | 235 | +1.44 | 16.6 | 15.0 | −1.25 | 3.8% | +1.95 / +0.97 | [d] |
| 54 | Top 20 RS | U&R 21EMA, later touch after a 3+ ATR run | 9 & 21 rising | none | close < 50SMA | any | 328 | +0.31 | 15.5 | 9.0 | −1.29 | 3.0% | +0.03 / +0.56 | [d] |
| 55 | Top 20 RS | U&R 21EMA, first touch after a 2+ ATR run | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 364 | +0.90 | 12.6 | 16.1 | −1.30 | 3.0% | +0.95 / +0.87 | [d] |
| 56 | Top 20 RS | U&R 9EMA, later touch after a 2+ ATR run | 9 & 21 rising | none | close < 50SMA | any | 1,201 | +1.01 | 15.5 | 12.7 | −1.14 | 4.5% | +1.46 / +0.65 | [d] |
| 57 | Top 20 RS, prior close 0.3–0.6 ATR above the 9EMA | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 1,278 | +1.40 | 11.6 | 21.6 | −1.24 | 5.7% | +1.82 / +0.99 | [d] |
| 58 | Top 20 RS, **checklist 6 of 6** | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 860 | **+3.31** | 18.4 | 23.3 | −1.19 | 8.7% | +7.48 / +1.28 | [d] |
| 59 | Top 20 RS, checklist 5 of 6 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 2,041 | +1.12 | 12.6 | 17.1 | −1.19 | 5.5% | +1.92 / +0.63 | [d] |
| 60 | Top 20 RS, checklist ≤ 4 of 6 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 3,209 | −0.44 | — | — | — | — | — | [d] |
| 61 | Top 20 RS, checklist 6 of 6 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 1,236 | +2.19 | 16.4 | 19.5 | −1.21 | 6.4% | +5.28 / +0.73 | [d] |
| 62 | Top 20 RS, checklist 5 of 6 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 3,333 | +0.87 | 13.3 | 14.1 | −1.17 | 5.0% | +1.31 / +0.62 | [d] |
| 63 | Top 20 RS, all checklist items except $vol | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 2,101 | +2.12 | 14.8 | 21.1 | −1.17 | 6.9% | +3.65 / +1.27 | [d] |
| 64 | Top 20 RS, checklist 6 of 6, **one position per stock** | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 240 | +2.64 | 20.0 | 17.7 | −1.13 | 9.6% | +4.37 / +1.81 | [e] |
| 65 | Top 30 RS, checklist 6 of 6, one position per stock | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 273 | +2.52 | 20.1 | 17.0 | −1.14 | 9.2% | +4.10 / +1.86 | [e] |
| 66 | Top 30 RS, 6 of 6 + **2+ tiebreaks** (RS 99, stop ≥ 3.4%, template streak < 47, market template count rising) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 217 | **+3.40** | 24.4 | 17.4 | −1.13 | 11.5% | +5.63 / +2.48 | [e] |
| 67 | Same as 66, without 2020 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 185 | +2.07 | 22.2 | 13.3 | −1.14 | 9.7% | +0.02 / +2.48 | [e] |
| 68 | Top 30 RS, checklist ≥ 5 + 2+ tiebreaks | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 781 | +1.78 | 18.2 | 15.1 | −1.17 | 6.8% | +2.65 / +1.32 | [e] |
| 69 | Top 20 RS, one position per stock | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 1,622 | +0.48 | 11.0 | 14.3 | −1.24 | 4.1% | +0.42 / +0.53 | [e] |
| 70 | Top 30 RS, one position per stock | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 2,529 | +0.46 | 11.0 | 14.4 | −1.26 | 3.7% | +0.28 / +0.61 | [e] |
| 71 | Top 50 RS, one position per stock | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 4,247 | +0.38 | 12.1 | 12.1 | −1.24 | 3.8% | +0.37 / +0.39 | [e] |
| 72 | Top 30 RS, one position per stock | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | FTD only | 621 | −0.36 | 10.6 | 7.1 | −1.25 | 1.9% | −0.23 / −0.45 | [e] |
| 73 | Top 30 RS, checklist 6 of 6, one position per stock | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | neither | 98 | −0.37 | 15.3 | 4.6 | −1.26 | 2.0% | — / −0.11 | [e] |
| 74 | Top 30 RS, 6 of 6 + 2+ tiebreaks, **independent entries** (re-entries count) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 429 | +4.86 | 22.8 | 25.3 | −1.18 | 11.4% | +11.62 / +1.79 | [f] |
| 75 | Same as 74 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 21EMA | both | 429 | +2.35 | 28.4 | 11.2 | −1.16 | 11.2% | +4.30 / +1.46 | [f] |
| 76 | Same as 74 | any U&R | 9 & 21 rising | ≤ 1 ATR | **close < 21EMA until +5R, then < 50SMA** | both | 429 | **+4.89** | 24.9 | 23.1 | −1.15 | 11.2% | +11.66 / +1.82 | [f] |
| 77 | Same as 76, breakeven stop at +1R | any U&R | 9 & 21 rising | ≤ 1 ATR | 21EMA → 50SMA at +5R, BE at 1R | both | 429 | +3.81 | 18.4 | — | — | — | +8.52 / +1.67 | [f] |
| 78 | Top 30 RS, checklist 6 of 6, independent entries | any U&R | 9 & 21 rising | ≤ 1 ATR | 21EMA → 50SMA at +5R | both | 577 | +3.69 | 21.5 | 21.6 | −1.21 | 9.0% | +8.33 / +1.51 | [f] |
| 79 | Beam-search rules, walk-forward 2021–26 (each year's rule trained on earlier years; plain 6/6 same years +1.58R on 428) | any U&R | 9 & 21 rising | ≤ 1 ATR | per rule | both | 270 | −0.19 | — | — | — | — | — | [f] |
| 80 | Top 10 groups by g_ext21 (group 21EMA extension) | U&R (any line) | — | none | 50SMA close | SPY > 50SMA, 21EMA rising | 55,913 | +0.174 | 17.1 | 6.72 | -1.18 | 3.11% | +0.017 / +0.284 | analyze_group_ev.py s11 |
| 81 | Top 10 groups by g_ext21 | U&R (any line) | — | none | 21EMA close | SPY > 50SMA, 21EMA rising | 55,917 | +0.058 | 19.6 | 4.99 | -1.15 | 2.63% | -0.056 / +0.137 | analyze_group_ev.py s11 |
| 82 | Top 20 groups by g_ext21 | U&R (any line) | — | none | 50SMA close | SPY > 50SMA, 21EMA rising | 127,195 | +0.124 | 17.4 | 6.28 | -1.18 | 2.88% | -0.013 / +0.222 | analyze_group_ev.py s11 |
| 83 | g_ext21 top fifth | U&R (any line) | — | none | 50SMA close | SPY > 50SMA, 21EMA rising | 189,722 | +0.115 | 17.9 | 6.01 | -1.17 | 2.87% | -0.004 / +0.203 | analyze_group_ev.py s11 |
| 84 | g_ext21 bottom fifth | U&R (any line) | — | none | 50SMA close | SPY > 50SMA, 21EMA rising | 200,282 | -0.028 | 25.4 | 2.85 | -1.01 | 1.65% | -0.004 / -0.050 | analyze_group_ev.py s11 |
| 85 | Any group (baseline for 80–84) | U&R (any line) | — | none | 50SMA close | SPY > 50SMA, 21EMA rising | 1,133,149 | +0.032 | 21.1 | 4.22 | -1.09 | 2.26% | +0.034 / +0.030 | analyze_group_ev.py s11 |
| 86 | Same as 74 | any U&R | 9 & 21 rising | ≤ 1 ATR | **close < 20SMA until +5R, then < 50SMA** (engine version, TOP-RS-EXIT-SWITCH) | both | 429 | +4.80 | 27.3 | 20.6 | −1.10 | 11.0% | +11.23 / +1.88 | r5_exit20.py |
| 87 | Same as 74 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 20SMA | both | 429 | +2.47 | 31.2 | 10.3 | −1.10 | 10.5% | +4.27 / +1.66 | r5_exit20.py |
| 88 | Top 30 RS | any U&R whose low **tested an unfilled up-gap zone and closed above it** (class `test`, DRENDEL-SPEC close model) | 9 & 21 rising | ≤ 1 ATR | 50SMA close | both | 751 | +1.13 | 12.4 | 18.2 | −1.28 | 4.9% | +1.23 / +1.05 | analyze_gap_zones.py E |
| 89 | Top 30 RS | same as 88, **and no unfilled down gap within 3 ATR above** | 9 & 21 rising | ≤ 1 ATR | 50SMA close | both | 385 | +1.43 | 13.5 | 18.7 | −1.28 | 5.7% | +1.84 / +1.08 | analyze_gap_zones.py E (pickle cut) |
| 90 | Top 30 RS | any U&R with the low **near an up-gap zone (≤ 0.25 ATR) but not into it** (class `near`) | 9 & 21 rising | ≤ 1 ATR | 50SMA close | both | 841 | −0.16 | 9.3 | 11.4 | −1.34 | 3.1% | +0.29 / −0.58 | analyze_gap_zones.py E |
| 91 | Top 30 RS | any U&R, one trade per stock-day (baseline for 88–90) | 9 & 21 rising | ≤ 1 ATR | 50SMA close | both | 5,436 | +0.65 | 11.4 | 15.5 | −1.25 | 4.1% | +0.77 / +0.55 | analyze_gap_zones.py G |
| 92 | Top 20 RS | same as 88 (the exception: below Top 20's other U&R days, +0.81) | 9 & 21 rising | ≤ 1 ATR | 50SMA close | both | 480 | +0.40 | 10.4 | 15.0 | −1.29 | 3.5% | +0.63 / +0.25 | analyze_gap_zones.py E |
| 93 | Top 30 RS | support-gap test, U&R or not (`sg_test`: low into the zone, close at or above its top) | 9 & 21 rising | ≤ 1 ATR | 50SMA close | both | 1,171 | +1.01 | 10.6 | 20.8 | −1.33 | 4.3% | +0.67 / +1.27 | analyze_gap_zones.py B |
| 94 | Top 30 RS | up-gap day, buy the close (`gap_day`) | 9 & 21 rising | ≤ 1 ATR | 50SMA close | both | 2,108 | +0.05 | 10.1 | 12.1 | −1.30 | 3.5% | +0.28 / −0.16 | analyze_gap_zones.py B |
| 95 | Top 30 RS | undercut a gap's base, close back above the zone (`sg_ur_above`; closing back inside, `sg_ur`: −0.30, n 507) | 9 & 21 rising | ≤ 1 ATR | 50SMA close | both | 1,231 | +0.26 | 11.8 | 11.1 | −1.19 | 3.8% | +0.43 / +0.11 | analyze_gap_zones.py B |
| 96 | Top 20 RS, same-session rank (STOCKBEE-MOMRANK harness; one trade per stock-day) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 6,332 | +0.48 | 12.2 | 12.8 | −1.23 | 3.7% | +0.62 / +0.38 | [g] |
| 97 | **Top 20 RS AND top 20 by C/SMA40 ("stack")** | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 1,515 | **+1.18** | 13.7 | 16.5 | −1.25 | 4.7% | +1.31 / +1.07 | [g] |
| 98 | Stack (row 97) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 738 | **+2.26** | 14.9 | 22.2 | −1.24 | 6.4% | +3.03 / +1.61 | [g] |
| 99 | Top 20 RS, NOT top 20 by C/SMA40 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 4,817 | +0.26 | 11.8 | 11.5 | −1.23 | 3.4% | +0.38 / +0.18 | [g] |
| 100 | Top 20 RS AND top 10 by C/SMA40 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 789 | +1.57 | 14.2 | 18.4 | −1.22 | 5.3% | +1.88 / +1.28 | [g] |
| 101 | Stack, one position per stock | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 830 | +0.56 | 13.4 | 12.3 | −1.25 | 3.9% | +0.41 / +0.69 | [g] |
| 101b | Rest of Top 20 RS (not stack), one position per stock | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 2,116 | +0.16 | 11.8 | 10.6 | −1.23 | 3.2% | +0.25 / +0.10 | [g] |
| 102 | Stack, both lists one session old | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 1,925 | +1.06 | 14.3 | 14.8 | −1.22 | 4.6% | +1.02 / +1.10 | [g] |
| 103 | Top 20 by C/SMA40, NOT in Top 20 RS | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 1,887 | +0.25 | 12.9 | 10.6 | −1.28 | 4.7% | +0.35 / +0.17 | [g] |
| 104 | Top 10 by C/SMA40, ranked after the gate (equal size to row 105) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 5,928 | +0.39 | 11.9 | 12.6 | −1.25 | 3.9% | +0.43 / +0.36 | [g] |
| 105 | Top 10 RS, ranked after the gate | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 5,554 | +0.51 | 11.9 | 13.4 | −1.24 | 3.7% | +0.64 / +0.41 | [g] |
| 106 | Top 10 by C/SMA120, ranked after the gate | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 5,875 | +0.58 | 12.2 | 13.6 | −1.23 | 4.1% | +0.76 / +0.43 | [g] |
| 107 | Top 10 by C/SMA10, ranked after the gate (Stockbee's short list) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 3,656 | +0.06 | 11.9 | 9.8 | −1.25 | 3.6% | +0.18 / −0.03 | [g] |
| 107b | Top 20 by C/SMA120 among Stockbee's own pre-filter (close ≥ $3, 100k shares), then the gate | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 2,777 | +1.14 | 13.7 | 16.0 | −1.22 | 5.2% | +1.51 / +0.88 | [g] |
| 107c | Top 20 by RS among the same pre-filter, then the gate (control for 107b) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 3,285 | +0.76 | 12.3 | 14.9 | −1.23 | 4.1% | +1.28 / +0.41 | [g] |
| 108 | Random 20 gated names a day (control) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 10,573 | −0.00 | 11.9 | 9.5 | −1.28 | 3.3% | +0.09 / −0.07 | [g] |
| 109 | Top 20 RS AND big leg (40-day high ≥ 1.9x 40-day low) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 1,205 | **+2.29** | 14.7 | 22.5 | −1.20 | 6.9% | +4.42 / +1.27 | [h] |
| 110 | Row 109 AND rested (3+ sessions since the 10-day high) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 654 | +2.77 | 16.2 | 23.3 | −1.21 | 7.2% | +4.98 / +1.56 | [h] |
| 111 | **Row 110 AND no event gap (no single day ≥ 60% of the 40-day log move): "triage"** | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 522 | **+3.27** | 17.2 | 24.8 | −1.22 | 7.3% | +5.17 / +2.16 | [h] |
| 112 | Row 111 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | both | 379 | +3.53 | 16.4 | 27.8 | −1.21 | 7.1% | +6.77 / +1.47 | [h] |
| 113 | Stack (row 97) WITHOUT a big leg | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 866 | −0.13 | 12.5 | 7.9 | −1.27 | 2.5% | −0.33 / +0.10 | [h] |
| 114 | Top 20 by C/SMA40 in Stockbee's pre-filter (c ≥ 3, 100k shares), NO gate, + triage (row 111's three items) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 1,465 | +1.84 | 14.0 | 20.6 | −1.21 | 5.2% | +2.54 / +1.41 | [h] |
| 115 | Top 20 RS, big leg & rested | flag breakout (buy the 5-session high, stop = flag low; median stop 1.74 ATR) | 9 & 21 rising | none | close < 50SMA | any | 326 | +1.07 | 34.7 | 4.8 | −0.92 | 4.6% | +1.72 / +0.72 | [h] |
| 116 | Top 20 RS | flag breakout (same; median stop 2.25 ATR, 12% of price) | 9 & 21 rising | none | close < 50SMA | any | 5,717 | +0.23 | 30.3 | 2.7 | −0.82 | 1.5% | +0.31 / +0.17 | [h] |
| 117 | Top 20 RS, rested names, keep the 1 with the biggest 40-day leg each day | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 523 | +2.56 | — | — | — | — | +3.64 / +1.63 | [h] |
| 118 | Rested-leg label (row 111's three items) over EVERY gated name, any RS rank | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 1,075 | +1.59 | 14.8 | 17.7 | −1.20 | 5.6% | +2.74 / +0.95 | [i] |
| 119 | **Row 111 AND volume dry (3-day avg ≤ 0.7× 50-day avg, prior close)** | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 114 | **+7.89** | 22.8 | 38.5 | −1.16 | 13.2% | +6.81 / +9.22 | [i] |
| 120 | Row 119 AND QQQ above its 200-day | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 107 | +8.29 | 23.4 | 39.2 | −1.14 | 13.1% | +6.94 / +10.16 | [i] |
| 121 | Row 111 with a hill-climbed 4-threshold rule, **walk-forward** (each year's rule fit on earlier years), 2021–26 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 186 | −0.43 | 11.3 | 6.2 | −1.27 | 2.7% | −0.47 / −0.41 | [i] |
| 122 | **Row 111 AND volume dry-up, the addendum's form (mean volume of the last 5 sessions ≤ 0.8× the 15 before, prior close)** | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 252 | **+5.93** | 19.0 | 36.4 | −1.24 | 10.7% | +7.88 / +4.56 | [j] |
| 123 | Row 122 with the cut-off picked **walk-forward** (best of 0.5–1.2 on earlier years; it picked 0.8 every year), 2021–26 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 185 | +3.58 | 15.1 | 30.4 | −1.20 | 7.0% | −0.38 / +4.56 | [j] |
| 124 | Row 111, bought at the next session's open (same stop; skipped if it opens at or below the stop) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 473 | +3.36 | 19.0 | 22.3 | −1.10 | 7.4% | +5.42 / +2.12 | [j] |
| 125 | Row 111 with a robust hill climb (best worst-split edge, 105 features), **walk-forward** (expanding), 2021–26 | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 166 | −0.23 | — | — | — | — | — | [j] |
| 126 | Row 122 AND QQQ above its 200SMA | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | QQQ > 200SMA | 228 | +6.47 | 18.9 | 39.6 | −1.23 | 11.0% | +8.06 / +5.19 | [j] |
| 127 | Row 126 inside the v2 universe (median 20-day $ volume ≥ $100M) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | QQQ > 200SMA | 127 | +6.91 | 19.7 | 40.2 | −1.25 | 12.6% | +15.91 / +1.06 | [k] |
| 128 | Row 126, filled at the close + 10 bps a side (the v2's 3:55 PM / closing-auction fill) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | QQQ > 200SMA | 228 | +6.76 | 18.9 | 41.0 | −1.21 | 11.0% | +8.43 / +5.40 | [k] |
| 129 | Row 126, bought at the next session's open (row 124's rule) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | QQQ > 200SMA | 206 | +6.59 | 20.9 | 35.8 | −1.11 | 11.7% | +8.43 / +5.04 | [k] |
| 130 | Row 126, **buy-stop** over the trigger day's high the next session (fills 57%) | U&R, then a break of its high | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | QQQ > 200SMA | 129 | +4.60 | 28.7 | 18.6 | −1.04 | 11.6% | +6.90 / +3.05 | [k] |
| 131 | Row 126, sold at the next close when the next session doesn't trade above the trigger day's high | any U&R | 9 & 21 rising | ≤ 1 ATR | next-day check, then close < 50SMA | QQQ > 200SMA | 228 | +5.92 | 25 | — | — | — | +7.75 / +4.43 | [k] |
| 132 | Row 111, stop at entry − 1 ATR instead of the trigger day's low | any U&R | 9 & 21 rising | ≤ 1 ATR entry filter; stop as named | close < 50SMA | any | 522 | +1.79 | 26.6 | 9.5 | −0.99 | 5.9% | +3.07 / +1.05 | [l] |
| 133 | Row 111, stop at entry − 1.5 ATR | any U&R | 9 & 21 rising | ≤ 1 ATR entry filter; stop as named | close < 50SMA | any | 522 | +1.50 | 33.7 | 6.2 | −0.87 | 5.7% | +2.29 / +1.04 | [l] |
| 134 | Row 111, stop at entry − 2 ATR | any U&R | 9 & 21 rising | ≤ 1 ATR entry filter; stop as named | close < 50SMA | any | 522 | +1.10 | 36.0 | 4.4 | −0.75 | 4.8% | +1.69 / +0.76 | [l] |
| 135 | Row 111, stop at the low of the rest (lowest low since the 10-day high) | any U&R | 9 & 21 rising | ≤ 1 ATR entry filter; stop as named | close < 50SMA | any | 522 | +2.01 | 23.9 | 11.8 | −1.08 | 6.7% | +3.48 / +1.16 | [l] |
| 136 | Row 111's label (Top 20 RS, big leg, rested, no event gap) | **prior-day-high buy stop**, stop = prior-day low | none | none | close < 50SMA | any | 1,069 | +1.21 | 21.5 | 9.4 | −1.03 | 4.7% | +1.88 / +0.84 | [m] |
| 137 | **Row 136 AND RS rank ≤ 10** | prior-day-high buy stop, stop = prior-day low | none | none | close < 50SMA | any | 693 | **+1.83** | 21.8 | 12.1 | −1.04 | 5.8% | +2.66 / +1.35 | [m] |
| 138 | Row 111's label | buy the next open, stop = prior-day low | none | ≤ 1 ATR | close < 50SMA | any | 1,588 | +1.33 | 13.2 | 17.5 | −1.11 | 4.7% | +1.86 / +1.00 | [m] |
| 139 | Row 111's label | close over the prior-day high, stop = that day's low | none | none | close < 50SMA | any | 570 | +0.87 | 18.9 | 9.3 | −1.11 | 4.4% | +2.29 / +0.10 | [m] |
| 140 | Row 111's label | pocket pivot at the close, stop = that day's low | none | none | close < 50SMA | any | 139 | +2.05 | 25.9 | 11.2 | −1.15 | 7.9% | +6.09 / −0.08 | [m] |
| 141 | Row 111's label | buy stop over the nearest live RMVP level, stop = prior-day low | none | ≤ 2 ATR | close < 50SMA | any | 327 | +1.70 | 22.3 | 11.2 | −1.03 | 6.7% | +3.80 / +0.57 | [m] |
| 142 | Row 136 on setups that never had a row-111 trade ("never dipped") | prior-day-high buy stop, stop = prior-day low | none | none | close < 50SMA | any | 336 | +0.27 | 24.7 | 4.2 | −1.03 | 2.7% | +0.69 / +0.06 | [m] |
| 143 | Row 111's label, best of the breakout cells picked **walk-forward** each year, 2020–26 | as picked | as picked | as picked | as picked | any | 320 | +2.01 | 29.4 | 9.5 | −1.09 | 6.2% | +2.65 / −0.10 | [m] |
| 144 | Row 136 with a greedy 3-filter stack picked **walk-forward** each year, 2021–26 (unfiltered, same years: +0.69R) | prior-day-high buy stop, stop = prior-day low | as picked | none | close < 50SMA | as picked | 131 | +1.44 | 26.7 | 8.4 | −1.09 | 6.1% | +0.21 / +2.02 | [m] |
| 145 | **Row 137 AND EMA9 & EMA21 rising (the app's rested card, PR #633)** | prior-day-high buy stop, stop = prior-day low | 9 & 21 rising | none | close < 50SMA | any | 436 | **+2.01** | 24.3 | 11.5 | −1.05 | 7.1% | +3.68 / +0.99 | [m] |
| 146 | Row 111, only the **first trade of each setup** (a setup ends after the label is off 5+ sessions; the examples pages' grouping) | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 290 | +1.89 | 16.6 | 17.4 | −1.19 | 5.9% | +3.32 / +1.01 | [m] |
| 147 | Row 111, skipping entries after 3+ up closes in a row | any U&R | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 504 | +3.39 | 17.3 | 25.5 | −1.22 | 7.5% | +5.38 / +2.22 | [m] |
| 148 | Top 20 RS among **S&P 500 / Nasdaq-100 members on the day**, Focus gate, 2005–26 (control for 149–153) | U&R prior low | none | none | close < 50SMA | any | 22,757 | +0.09 | 15.2 | 7.2 | −1.18 | 3.2% | +0.10 / +0.08 | [n] |
| 149 | Row 148 | U&R prior low | none | none | close < 50SMA | within 20 sessions of NDX % above 50-day < 20 (washout) | 4,930 | +0.18 | 19.2 | 5.8 | −1.17 | 3.4% | +0.06 / +0.31 | [n] |
| 150 | Row 148 | U&R prior low | none | none | close < 50SMA | QQQ ≥ 8% under its 52-week closing high within 20 sessions (price control) | 9,244 | +0.21 | 17.3 | 6.7 | −1.16 | 3.7% | +0.18 / +0.24 | [n] |
| 151 | Row 148 | U&R prior low | none | none | close < 50SMA | NDX % above 50-day ≥ 80 | 4,085 | −0.12 | 13.0 | 7.2 | −1.21 | 3.2% | −0.07 / −0.19 | [n] |
| 152 | Row 148 | U&R prior low | none | none | close < 50SMA | **NDX % above 50-day ≥ 80, no washout in 120 sessions (late overheat)** | 1,261 | **−0.44** | 9.2 | 7.1 | −1.20 | 2.1% | −0.44 / −0.43 | [n] |
| 153 | Row 148 | prior-day-high break, stop = prior low | none | none | close < 50SMA | late overheat (as row 152) | 3,041 | −0.28 | 13.4 | 4.7 | −1.05 | 1.5% | −0.19 / −0.40 | [n] |
| 154 | Top 20 RS among today's radar names passing the Focus gate (study rebuild, RS at the prior close), 2016–26 | U&R prior low | none | none | close < 50SMA | within 20 sessions of a washout | 2,488 | +0.40 | 18.0 | 7.5 | −1.15 | 4.0% | +0.52 / +0.29 | [n] |
| 155 | Row 154 | U&R prior low | none | none | close < 50SMA | late overheat (as row 152) | 547 | +0.20 | 12.0 | 10.5 | −1.16 | 3.8% | +0.27 / −0.26 | [n] |
| 156 | **Top 30 RS among today's radar names, ranked on the prior day's RS (the app's `top_rs` bucket replica, `live_rs_top30`)**, Focus gate, 2017–26 (control for 157–161) | U&R prior low | none | none | close < 50SMA | any | 10,821 | +0.23 | 14.7 | 8.3 | −1.16 | 3.4% | +0.23 / +0.22 | [o] |
| 157 | Row 156 | U&R prior low | none | none | close < 50SMA | late overheat (as row 152) | 451 | +0.23 | 12.4 | 9.9 | −1.15 | 4.4% | +0.29 / −0.17 | [o] |
| 158 | Row 156 | U&R prior low | none | none | close < 50SMA | **QQQ RSI(14) > 70, no 8% QQQ drawdown in 120 sessions (price twin)** | 555 | **−0.19** | 8.3 | 10.2 | −1.13 | 2.5% | −0.10 / −0.89 | [o] |
| 159 | Row 156 | prior-day-high break, stop = prior low | none | none | close < 50SMA | any | 24,169 | +0.09 | 17.0 | 5.6 | −1.04 | 2.6% | +0.21 / −0.02 | [o] |
| 160 | Row 156 | prior-day-high break, stop = prior low | none | none | close < 50SMA | late overheat (as row 152) | 968 | −0.03 | 15.6 | 5.4 | −1.05 | 2.7% | +0.06 / −0.59 | [o] |
| 161 | Row 156 | prior-day-high break, stop = prior low | none | none | close < 50SMA | **price twin (as row 158)** | 1,112 | **−0.57** | 8.6 | 4.4 | −1.04 | 1.2% | −0.59 / −0.44 | [o] |
| 162 | Row 156 with 20 names (`live_rs_top20`; base +0.21R, 7,070 trades) | U&R prior low | none | none | close < 50SMA | late overheat (as row 152) | 297 | +0.06 | 10.4 | 10.1 | −1.11 | 3.4% | +0.25 / −1.11 | [o] |
| 298 | Top 30 by RS, every listed night, 2018–26 | over the prior day's high within 5 sessions, stop that day's low | above 50 | none | close < 50SMA | any | 64,375 | +0.11 (+0.17 vs the same night's stocks) | 18 | 5.3 | −1.0 | 2.6% | +0.20 / +0.04 | [pb] |
| 299 | industry buckets rebuilt from prices (rotation, leaders, all green), 2018–26 | over the prior day's high within 5 sessions, stop that day's low | above 50 | none | close < 50SMA | any | 261,648 | −0.13 (−0.02) | 16 | 4.5 | −1.0 | 1.8% | −0.18 / −0.09 | [pb] |
| 300 | every real pick, 2026-06-25 to 12-22 | over the prior day's high within 5 sessions, stop that day's low | above 50 | none | close < 50SMA | any | 16,921 | −0.54 (−0.03) | 13 | 2.6 | −1.0 | 0.5% |  | [pb] |
| 301 | row 265 with a stop hit on the entry day counted | next prior-day-high break within 20 sessions, stop = prior-day low | none | none | close < 50SMA | any | 1,077 | +0.25 (never-leaders −0.01) | 23 | 4.4 | −1.0 | 2.5% | +0.60 / +0.09 | [fs] |
| 163 | Row 162's list | U&R prior low | none | none | close < 50SMA | price twin (as row 158) | 362 | −0.13 | 8.6 | 10.5 | −1.12 | 1.9% | −0.05 / −0.80 | [o] |
| 164 | Row 156 | U&R prior low | none | none | close < 50SMA | **QQQ 8%+ off its 252-session closing high within 20 sessions, and above its 200SMA** | 2,223 | **+0.63** | 16.5 | 9.8 | −1.18 | 4.4% | +0.53 / +0.73 | [p] |
| 165 | Row 156 | prior-day-high break, stop = prior low | none | none | close < 50SMA | as row 164 | 5,133 | **+0.56** | 19.9 | 7.1 | −1.06 | 4.6% | +0.77 / +0.32 | [p] |
| 166 | Row 156 | U&R prior low | none | none | close < 50SMA | QQQ 8%+ off within 20 sessions (no trend condition) | 4,478 | +0.25 | 16.1 | 7.6 | −1.17 | 3.5% | +0.50 / +0.11 | [p] |
| 167 | Row 156 | prior-day-high break, stop = prior low | none | none | close < 50SMA | as row 166 | 10,078 | +0.16 | 18.4 | 5.5 | −1.05 | 3.0% | +0.60 / −0.10 | [p] |
| 168 | Row 156 | U&R prior low | none | none | close < 50SMA | within 20 sessions of a breadth thrust (Nasdaq-100 % above 50-day, under 20 → over 60 in 15) | 1,000 | +0.18 | 11.3 | 10.4 | −1.13 | 4.1% | +0.52 / −0.04 | [p] |
| 169 | Row 156 | prior-day-high break, stop = prior low | none | none | close < 50SMA | as row 168 | 1,964 | +0.12 | 15.2 | 6.5 | −1.03 | 3.1% | +0.55 / −0.19 | [p] |
| 170 | Top 20 RS (momrank `rs20`), 2017–26 (control: row 96, base +0.48R, 6,332) | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | **MACD-line bearish divergence at a swing high (piv5) signalled within 10 sessions** | 961 | **−0.07** | 10.0 | 10.7 | −1.31 | 2.8% | +0.37 / −0.40 | [dv1] |
| 171 | Row 170's list | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | a higher swing high within 10 sessions that MACD **confirmed** | 2,037 | +0.66 | 13.0 | 13.6 | −1.22 | 3.7% | +0.43 / +0.85 | [dv1] |
| 172 | Top 30 RS (momrank `rs30`; base +0.38R, 9,701) | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | MACD-line bearish divergence (as row 170) | 1,534 | +0.07 | 11.0 | 11.4 | −1.27 | 3.2% | +0.01 / +0.12 | [dv1] |
| 173 | Row 172's list | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | higher swing high MACD confirmed (as row 171) | 2,995 | +0.52 | 13.0 | 12.8 | −1.25 | 3.6% | +0.41 / +0.61 | [dv1] |
| 174 | Row 170's list | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | **RSI or MACD-histogram bearish divergence at a 60-day closing high within 20 sessions, RS line lower than 20 sessions back** | 302 | **−0.54** | 10.0 | 5.3 | −1.18 | 2.0% | −0.53 / −0.55 | [dv1] |
| 175 | Row 170's list | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | as row 174 with the RS line **higher** than 20 sessions back | 4,067 | +0.53 | 12.0 | 13.8 | −1.24 | 3.7% | +0.52 / +0.54 | [dv1] |
| 176 | Rested leg (row 111) | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | MACD-line bearish divergence (as row 170) | 33 | −0.55 | 9.0 | 8.4 | −1.44 | 3.0% | — / — | [dv1] |
| 177 | Rested leg (row 111) | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | MACD-line bearish divergence with a 3-bar swing window (piv3): **flips sign vs row 176** | 88 | +4.47 | 18.0 | 30.1 | −1.24 | 9.1% | — / +0.05 | [dv1] |
| 178 | Row 170's list (base +0.48R) | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA, **or sell at the close of the first MACD-line bearish divergence (piv5) after entry** | any | 6,332 | +0.35 | — | — | — | — | +0.46 / +0.26 | [dv1] |
| 179 | Row 170's list | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA, stop moved to the low of the first MACD-line divergence day after entry | any | 6,332 | +0.47 | — | — | — | — | +0.63 / +0.34 | [dv1] |
| 180 | Row 170's list | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA, or sell at the close of the first swing high MACD **confirmed** after entry (control for 178) | any | 6,332 | +0.03 | — | — | — | — | +0.02 / +0.03 | [dv1] |
| 181 | Top 20 RS by prior day | any U&R | 9 & 21 EMA rising | <= 1 ATR | close < 50SMA | SPY RSI + PPO bearish divergence confirmed (wait 5) in the last 10 sessions | 764 | **−0.43** | 8.9 | 8.2 | −1.28 | 2.0% | −0.66 / −0.23 | [dv2] |
| 182 | Row 181 | prior-day-high break, stop = prior low | none | none | close < 50SMA | as row 181 | 1,662 | −0.19 | 15.3 | 4.4 | −1.01 | 1.4% | −0.12 / −0.25 | [dv2] |
| 183 | Stocks with a bullish RSI + PPO divergence (wait 5), next 10 sessions | U&R of the prior day low | none | none | close < 50SMA | none | 9,814 | +0.02 (no divergence: +0.06) | 33 | 2.1 | −1.02 | 1.2% | +0.13 / −0.02 | [dv2] |
| 184 | Row 183 | prior-day-high break, stop = prior low | none | none | close < 50SMA | none | 10,620 | −0.13 (no divergence: −0.11) | 33 | 1.3 | −0.84 | 0.5% | −0.05 / −0.16 | [dv2] |
| 185 | Top 30 RS by prior day, 25y bars (2003–26) | prior-day-high break, stop = prior low | none | none | close < 50SMA | SPY RSI + PPO divergence read the same day, last 10 sessions | 14,119 | −0.01 (other days +0.23) | 17 | 4.9 | −1.04 | 2.2% | −0.23 / −0.04 | [dv3] |
| 186 | Row 185 | prior-day-high break, stop = prior low | none | none | close < 50SMA | QQQ RSI > 70, no 8% drop in 120 sessions, 2003–16 only | 548 | −0.23 (other days +0.23) | n/r | n/r | n/r | n/r | n/a | [dv3] |
| 187 | Top 30 RS by prior day, 2017–26, trades that print a 2+ RSI + PPO string 3+ ATR above the 50SMA | prior-day-high break, stop = prior low | none | none | **sell at the string's close** (held to close < 50SMA: +5.36) | any | 1,924 | +4.71 | 98 | 4.8 | −0.21 | 13.2% | +4.39 / +5.02 (held +5.06 / +5.66) | [dv3] |
| 188 | Top 30 RS by prior day, 2017–26, 2–4 ATR above the 50SMA | any U&R | 9 & 21 EMA rising | ≤ 1 ATR | close < 50SMA | 2+ RSI + PPO string at the last new high, within 10 sessions | 470 | −0.27 (both higher +0.62) | 9 | 9.4 | −1.17 | 2.6% | −0.05 / −0.46 | [dv3] |
| 189 | Top 30 RS by prior day (Focus gate), 2018–26 | any U&R (prior low, 9EMA, 21EMA, 50SMA), once per stock-day | 9 & 21 rising | ≤ 1 ATR | close < 50SMA | any | 10,943 | +0.31 | 12 | 11.8 | −1.24 | 3.5% | +0.38 / +0.25 | [ee] |
| 190 | Top 30 RS by prior day (Focus gate), 2018–26 | same as above | 9 & 21 rising | ≤ 1 ATR | app's exit rules before 2026-12-23 | any | 10,943 | +0.10 | 19 | 4.6 | −0.93 | 2.1% | +0.18 / +0.05 | [ee] |
| 191 | Top 30 RS by prior day (Focus gate), 2018–26 | same as above | 9 & 21 rising | ≤ 1 ATR | **app's live exit rules** | any | 10,943 | +0.17 | 14 | 7.9 | −1.06 | 3.2% | +0.24 / +0.11 | [ee] |
| 192 | Top 30 RS by prior day (Focus gate), 2018–26 | same as above | 9 & 21 rising | ≤ 1 ATR | live rules without the two-closes-under-the-20-day exit | any | 10,943 | +0.26 | 10 | 12.4 | −1.05 | 3.0% | +0.30 / +0.23 | [ee] |
| 193 | Top 30 RS by prior day (Focus gate), 2018–26 | same as above | 9 & 21 rising | ≤ 1 ATR | live rules plus the 15% trim at +3R | any | 10,943 | +0.13 | 27 | 3.8 | −1.22 | 2.9% | +0.19 / +0.09 | [ee] |
| 194 | Top 30 RS by prior day (Focus gate), 2018–26 | same as above | 9 & 21 rising | ≤ 1 ATR | sell all at 7 ATR over the 50SMA, else close < 50SMA | any | 10,943 | +0.33 | 12 | 11.9 | −1.24 | 4.0% | +0.32 / +0.35 | [ee] |
| 195 | On that Top 30 at any of the last 25 closes, 2018–26 | any close (control for the rows below) | none | none | close < 50SMA (once it has been above) | any | 130,164 | +0.17 | 14 | 10.0 | −1.47 | 3.2% | +0.41 / −0.01 | [ee] |
| 196 | On that Top 30 at any of the last 25 closes, 2018–26 | **first close back above the 9EMA after 1–10 closes under** | none | none | close < 50SMA (once it has been above) | any | 12,544 | +0.31 | 20 | 5.9 | −1.09 | 3.0% | +0.55 / +0.13 | [ee] |
| 197 | On that Top 30 at any of the last 25 closes, 2018–26 | same, 4–10 closes under | none | none | close < 50SMA (once it has been above) | any | 4,205 | +0.33 | 22 | 5.2 | −1.06 | 2.9% | +0.45 / +0.25 | [ee] |
| 198 | On that Top 30 at any of the last 25 closes, 2018–26 | same, 11–20 closes under | none | none | close < 50SMA (once it has been above) | any | 1,281 | −0.17 | 24 | 3.1 | −1.21 | 1.6% | +0.07 / −0.33 | [ee] |
| 199 | On that Top 30 at any of the last 25 closes, 2018–26 | first close back above the 21EMA after 1–20 closes under | none | none | close < 50SMA (once it has been above) | any | 8,390 | +0.27 | 21 | 5.4 | −1.05 | 2.8% | +0.40 / +0.17 | [ee] |
| 200 | On that Top 30 at any of the last 25 closes, 2018–26 | first close back above the 50SMA after 1–20 closes under | none | none | close < 50SMA (once it has been above) | any | 3,910 | +0.15 | 18 | 5.0 | −0.94 | 2.6% | +0.33 / +0.00 | [ee] |
| 201 | On that Top 30 at any of the last 25 closes, 2018–26 | buy stop over the high of 1–20 days under the 9EMA, stop = base low | none | none | close < 50SMA (once it has been above) | any | 9,143 | +0.12 | 24 | 3.4 | −0.91 | 1.9% | +0.31 / −0.02 | [ee] |
| 202 | On that Top 30 at any of the last 25 closes, 2018–26 | buy stop over the high of 1–20 days under the 21EMA, stop = base low | none | none | close < 50SMA (once it has been above) | any | 6,289 | +0.08 | 24 | 3.0 | −0.84 | 1.5% | +0.22 / −0.02 | [ee] |
| 203 | Top 30 RS by prior day (Focus gate), 2018–26 | U&R 21EMA | 21 rising, **9 falling** | ≤ 1 ATR | close < 50SMA | any | 1,241 | +0.81 | 14 | 12.8 | −1.15 | 3.8% | +0.46 / +1.07 | [ee] |
| 204 | Top 30 RS by prior day (Focus gate), 2018–26 | U&R prior low | 21 rising, **9 falling** | ≤ 1 ATR | close < 50SMA | any | 1,277 | −0.14 | 13 | 6.8 | −1.14 | 2.5% | −0.15 / −0.12 | [ee] |
| 205 | Top 30 RS by prior day (Focus gate), 2018–26 | U&R 21EMA | 21 rising, **1+ closes under the 9EMA before it** | ≤ 1 ATR | close < 50SMA | any | 2,335 | +0.57 | 15 | 10.8 | −1.21 | 3.7% | +0.38 / +0.71 | [ee] |
| 206 | Top 30 RS by prior day (Focus gate), 2018–26 | U&R 21EMA | 21 rising, **straight down from above the 9EMA** | ≤ 1 ATR | close < 50SMA | any | 1,411 | −0.10 | 11 | 9.8 | −1.28 | 2.3% | +0.04 / −0.21 | [ee] |
| 207 | Off the Top 30 RS but on it within 25 closes, 2018–26 | first close back above the 9 or 21EMA after 1–10 closes under, once per stock-day | none | none | close < 50SMA (once it has been above) | any | 10,279 | +0.33 | 21 | 5.7 | −1.08 | 3.0% | +0.57 / +0.15 | [rw] |
| 208 | Off the Top 30 RS but on it within 25 closes, 2018–26 | same | none | none | app rules (no two-close) | any | 10,279 | +0.20 | 21 | 4.4 | −0.92 | 2.3% | +0.36 / +0.08 | [rw] |
| 209 | Off the Top 30 RS but on it within 25 closes, 2018–26 | first close back above the 9EMA after 11–20 closes under | none | none | close < 50SMA (once it has been above) | any | 1,247 | −0.15 | 25 | 3.1 | −1.22 | 1.6% | +0.09 / −0.32 | [rw] |
| 210 | Off the Top 30 RS but on it within 25 closes, 2018–26 | any close (control) | none | none | close < 50SMA (once it has been above) | any | 73,988 | +0.15 | 15 | 10.0 | −1.54 | 3.3% | +0.42 / −0.03 | [rw] |
| 211 | Top 30 RS by prior day (Focus gate), 2024–26 hourly bars | undercut of the 21EMA, bought **as price crosses back over**, 0.05 ATR slippage in (best-case fills +0.13R) | none | none | close < 50SMA (once it has been above) | any | 2,524 | −0.02 | 11 | 8.9 | −1.16 | 2.5% | +0.28 / −0.51 | [mc] |
| 212 | Top 30 RS by prior day (Focus gate), 2024–26 hourly bars | same, bought **at 3:30pm if above** | none | none | close < 50SMA (once it has been above) | any | 1,541 | +0.28 | 16 | 7.6 | −1.14 | 3.0% | +0.63 / −0.31 | [mc] |
| 213 | Top 30 RS by prior day (Focus gate), 2024–26 hourly bars | same, bought **at the close** | none | none | close < 50SMA (once it has been above) | any | 1,603 | +0.36 | 16 | 8.0 | −1.15 | 3.0% | +0.78 / −0.34 | [mc] |
| 214 | Top 30 RS by prior day (Focus gate), 2018–26 | U&R 21EMA | 21 rising, **#1 RS in its industry** (rest: −0.17 on 1,591) | ≤ 1 ATR | app rules (no two-close) | any | 1,640 | +0.91 | 12 | 15.9 | −1.04 | 3.3% | +0.64 / +1.10 | [wl] |
| 215 | Off the Top 30 RS but on it within 25 closes, 2018–26 | first close back above the 9 or 21EMA after 1–10 closes under | **#1 RS in its industry** (rest: +0.11 on 5,851) | none | app rules (no two-close) | any | 3,037 | +0.42 | 22 | 5.3 | −0.93 | 3.1% | +0.42 / +0.42 | [wl] |
| 216 | Top 30 RS by prior day (Focus gate), 2018–26 | U&R 21EMA | 21 rising, closest fifth by 60-day correlation with SPY (least-linked: −0.38 on 753) | ≤ 1 ATR | app rules (no two-close) | any | 753 | +1.40 | 11 | 22.0 | −1.08 | 3.6% | +0.19 / +2.28 | [wl] |
| 217 | Off the app's Top 30 (same-close RS, ties by $ volume) but on it within 25 evenings, 2018–26 | first close back above the 9 or 21EMA after 1–10 closes under | none (same-day baseline +0.08) | none | app rules (no two-close) | any | 9,998 | +0.25 | 21 | 4.6 | −0.91 | 2.3% | +0.43 / +0.11 | [rw] |
| 218 | Every liquid stock, within 20 sessions of an industry burst, 2017–26 | U&R 50SMA | none (same day's others −0.02; no filter passed) | none | close < 21EMA | any | 93,753 | +0.08 | 26 | 3.2 | −1.01 | 1.8% | +0.18 / +0.04 | [nl] |
| 219 | The app's Top 30 (same-close RS), 2018–26 | U&R 21EMA | 21 rising, **#1 RS in its industry and top 10 of the list** (top 10 but not #1: −0.38 on 334) | ≤ 1 ATR | app rules (no two-close) | any | 726 | +1.27 | 12 | 17.5 | −1.02 | 3.9% | +0.81 / +1.64 | [rv] |
| 220 | The app's Top 30 (same-close RS), 2018–26 | U&R prior low / 9EMA / 50SMA | 21 rising, same two (top 10 but not #1: 0.00 on 870) | ≤ 1 ATR | app rules (no two-close) | any | 1,872 | +1.25 | 12 | 18.4 | −1.03 | 5.0% | +1.33 / +1.19 | [rv] |
| 221 | The app's Top 30 (same-close RS), 2018–26 | Prior-day-high break | same two (top 10 but not #1: −0.09 on 1,996) | none | app rules (no two-close) | any | 4,367 | +0.52 | 17 | 7.4 | −0.93 | 3.4% | +0.45 / +0.58 | [rv] |
| 222 | The app's Top 30 (same-close RS), 2018–26 | Prior-day-high break | trades $1B+ a day (the rest: +0.05 on 21,757) | none | app rules (no two-close) | any | 2,202 | +0.69 | 19 | 7.5 | −0.94 | 5.0% | +1.34 / +0.42 | [rv] |
| 223 | The app's Top 30 (same-close RS), 2018–26 | 20-day-high break | trades $1B+ a day (the rest: +0.06 on 7,548) | none | app rules (no two-close) | any | 705 | +0.71 | 23 | 6.3 | −0.98 | 5.5% | +2.06 / +0.41 | [bv] |
| 224 | Ranked 31–50, or in the top 50 within 25 evenings (not the Top 30), 2018–26 | Prior-day-high break | trades $1B+ a day (the rest: −0.03 on 72,229) | none | app rules (no two-close) | any | 4,859 | +0.00 | 25 | 2.6 | −0.85 | 1.7% | +0.27 / −0.13 | [bv] |
| 225 | The app's Top 30 (same-close RS), 2018–26 | Prior-day-high break | closest fifth by 60-day correlation with SPY (the rest: −0.02 on 19,163) | none | app rules (no two-close) | any | 4,796 | +0.61 | 19 | 7.2 | −0.94 | 4.4% | +0.53 / +0.67 | [bv] |
| 226 | Ranked 31–50, or in the top 50 within 25 evenings (not the Top 30), 2018–26 | Prior-day-high break | closest fifth by 60-day correlation with SPY (the rest: −0.06 on 61,669) | none | app rules (no two-close) | any | 15,419 | +0.11 | 26 | 2.9 | −0.87 | 1.9% | +0.05 / +0.16 | [bv] |
| 227 | The app's Top 30 (same-close RS), 2018–26 | Prior-day-high break that **closed back at or under the entry**, held to the stop (sold at that close: −0.34) | none | none | app rules (no two-close) | any | 8,981 | −0.14 | 13 | 5.3 | −0.97 | 1.9% | −0.05 / −0.21 | [bv] |
| 228 | The app's Top 30 (same-close RS), 2018–26 | Prior-day-high break | correlation with SPY 0.5+ over 60 sessions (the rest: −0.05 on 18,141) | none | app rules (no two-close) | any | 5,818 | +0.58 | 19 | 7.2 | −0.94 | 4.2% | +0.55 / +0.62 | [sl] |
| 229 | The app's Top 30 (same-close RS), 2018–26 | U&R prior low / 9EMA / 21EMA / 50SMA | 21 rising, correlation with SPY 0.5+ over 60 sessions (the rest: +0.15 on 10,734) | ≤ 1 ATR | app rules (no two-close) | any | 3,074 | +0.80 | 11 | 16.9 | −1.10 | 4.3% | +0.49 / +1.06 | [sl] |
| 230 | Ranked 51–100 by RS (same-close), 2018–26 | Prior-day-high break | correlation with SPY 0.5+ over 60 sessions (the rest: −0.09 on 26,608) | none | app rules (no two-close) | any | 15,126 | +0.10 | 17 | 5.2 | −0.97 | 2.3% | +0.19 / +0.01 | [sl] |
| 231 | Ranked 51–100 by RS (same-close), 2018–26 | U&R prior low / 9EMA / 21EMA / 50SMA | 21 rising, correlation with SPY 0.5+ over 60 sessions (the rest: −0.02 on 15,419) | ≤ 1 ATR | app rules (no two-close) | any | 7,742 | +0.32 | 12 | 10.8 | −1.10 | 3.6% | +0.54 / +0.09 | [sl] |
| 232 | Ranked 1–100 by RS (same-close), 2018–26 | Prior-day-high break | correlation with SPY **under 0.2** over 60 sessions (the rest: +0.08 on 68,427) | none | app rules (no two-close) | any | 13,757 | −0.29 | 12 | 4.4 | −0.93 | 1.2% | −0.19 / −0.36 | [sl] |
| 233 | Ranked 1–100 by RS (same-close), 2018–26 | U&R prior low / 9EMA / 21EMA / 50SMA | 21 rising, correlation with SPY **under 0.2** over 60 sessions (the rest: +0.26 on 37,899) | ≤ 1 ATR | app rules (no two-close) | any | 8,269 | −0.19 | 8 | 9.0 | −1.03 | 2.3% | −0.10 / −0.25 | [sl] |
| 234 | The app's Top 30 (same-close RS), 2018–26 | Prior-day-high break | 40%+ of the Top 30 follow SPY the evening before (other evenings: +0.01) | none | app rules (no two-close) | any | 4,895 | +0.47 | 20 | 6.3 | −0.94 | 3.8% | gap +0.67 / +0.20 | [ll] |
| 235 | Ranked 31–100 by RS (same-close), 2018–26 | Prior-day-high break | 40%+ of the Top 30 follow SPY the evening before (other evenings: −0.11) | none | app rules (no two-close) | any | 11,250 | +0.39 | 19 | 6.0 | −0.95 | 3.3% | gap +0.39 / +0.60 | [ll] |
| 236 | The app's Top 30 (same-close RS), 2018–26 | U&R prior low / 9EMA / 21EMA / 50SMA | 21 rising, 40%+ of the Top 30 follow SPY the evening before (other evenings: +0.24) | ≤ 1 ATR | app rules (no two-close) | any | 2,661 | +0.55 | 10 | 14.3 | −1.06 | 4.1% | gap +0.33 / +0.26 | [ll] |
| 237 | Ranked 31–100 by RS (same-close), 2018–26 | U&R prior low / 9EMA / 21EMA / 50SMA | 21 rising, 40%+ of the Top 30 follow SPY the evening before (other evenings: +0.02) | ≤ 1 ATR | app rules (no two-close) | any | 5,926 | +0.60 | 13 | 11.6 | −1.06 | 4.5% | gap +0.46 / +0.68 | [ll] |
| 238 | Liquid RS ≥ 90 leader, 15% under its high since an RS ≥ 90 52-week closing high (within 126 sessions), 2018–26 | first U&R of the prior-day low within 40 sessions, "p" fill (every under-and-over day) | none | none | close < 50SMA | any | 4,986 | +0.56 | 35 | 3.54 | −1.02 | 2.0% | +0.68 / +0.49 | [lg] |
| 239 | same as 238, 4 of 4 green flags (close > 10% over 200SMA, 6-month return ≥ 30%, break volume < 2x, peers' median RS ≥ 75) | same | in the flags | none | close < 50SMA | any | 748 | +0.96 | 31 | | | 3.2% | +0.90 / +0.98 | [lg] |
| 240 | same as 238, 3+ green flags | same | in the flags | stop ≤ 0.5 ATR | close < 50SMA | any | 1,346 | +1.63 (hourly-walked 2024–26: +1.68 vs +1.98 daily; width read at the fill: +1.36, n 462) | | | | 4.2% | +2.39 / +1.31 | [lg] |
| 241 | Top 30 RS, 2018–26 | U&R prior-day low, "p" fill (hourly-checked 2024–26: +0.97R) | none | stop ≤ 0.5 ATR | close < 50SMA | any | 15,336 | +1.32 (daily; hourly 2024–26 +1.17 on the best-case bar reading, unsettled) | | | | | +1.30 / +1.33 | [lg5] |
| 242 | Ex-leader (leader run, then 35%+ fall, RS < 50), 2018–26 | close of the first 200SMA reclaim | none | none | close < 50SMA | any | 1,612 | +0.45 | 17–21 | | | | +0.46 / +0.45 | [lg4] |
| 243 | Weekly early-emergence flag (top 10% of a walk-forward 2x-leader model; liquid, RS 40–89), 2018–26 | prior-day-high break within 20 sessions, fill max(open, prior high) | none | none | close < 50SMA | any | 19,419 | +0.51 (control +0.29) | 21 | 6.53 | −1.07 | 3.5% | +0.73 / +0.43 | [lg2] |
| 244 | The app's Top 30 (same-close RS), 2018–26 | U&R prior low / 9EMA / 21EMA / 50SMA | 21 rising, #1 by RS in its industry, top 10 on the list, 60-session correlation with SPY ≥ 0.5 (whole list +0.34) | ≤ 1 ATR | app rules (no two-close) | any | 442 | +3.10 | | | | | +1.31 / +4.79 | [se] |
| 245 | The app's Top 30 (same-close RS), 2018–26 | Prior-day-high break | as row 244 (whole list +0.14) | none | app rules (no two-close) | any | 804 | +1.19 | | | | | +0.30 / +2.00 | [se] |
| 246 | The app's Top 30 (same-close RS), 2018–26 | U&R 21EMA | 21 rising, #1 by RS in its industry, last close under the 9EMA (from above it: +0.25) | ≤ 1 ATR | app rules (no two-close) | any | 1,013 | +1.35 | | | | | +0.89 / +1.66 | [se] |
| 261 | same as 238, any session of the 15% pullback (break to 126 sessions, no new high yet) whose close scores +3 on the leader-health score (+1 close ≥ 10% over the 200SMA, +1 industry peers' median RS ≥ 75, +1 close over the 50SMA, −1 under the 200SMA, −1 RS < 80; all sessions +0.57) | U&R of the prior-day low the next session only, "p" fill | in the score | none | close < 50SMA | any (QQQ under its 200SMA: +0.03, n 1,690) | 7,940 | +1.09 (−2: +0.35, n 51,746) | 15 | 13.17 | −1.12 | 4.7% | +1.26 / +1.02 | [lhs] |
| 262 | same as 238, leader-health score +3 at the break close | first U&R of the prior-day low within 40 sessions, "p" fill | in the score | none | close < 50SMA | any | 523 | +1.29 (4 of 4 green +0.96) | 23 | 9.01 | −1.03 | 4.8% | +0.88 / +1.44 | [lhs] |
| 247 | same as 238 (every 15% leader break, 2018–26) | same as 238 (E5, "p" fill) | none | stop ≤ 0.7 ATR at the fill day's low (wider: −0.35 on 1,403; daily bar, width known only at the close: on 72% of fills the day opened at / above the prior low, so the low came after the fill; on the Lab list, stop known at entry, ≤ 0.5 ATR +0.33 vs +0.62 — review 2026-12-24) | close < 50SMA | any | 3,583 | +0.91 (ex top 3 +0.78) | 39 | | | 2.6% | +1.12 / +0.80 | [ln2] |
| 248 | same as 238 | same | none | stop ≤ 0.3 ATR (wider: +0.04 on 3,603; same full-day width as 247) | close < 50SMA | any | 1,383 | +1.91 (ex top 3 +1.57) | 43 | | | 4.0% | +2.46 / +1.62 | [ln2] |
| 249 | same as 238 | same | EPS up 25%+ YoY and a beat at the last report (rest: +0.50 on 2,196) | none | close < 50SMA | any | 2,377 | +0.69 | 36 | 3.71 | −0.98 | 2.2% | +0.66 / +0.70 | [ln3] |
| 250 | same as 238 | same | EPS ≤ 0 at the last report (rest: +0.50 on 3,595) | none | close < 50SMA | any | 978 | +0.96 | 25 | 7.03 | −1.02 | 3.1% | +1.50 / +0.63 | [ln3] |
| 251 | Weekly emergence sample (option 2: liquid, RS 40–89, no RS 90 in 63 sessions), 2018–26 | prior-day-high break within 20 sessions, fill max(open, prior high) | last report's first-session volume in the top fifth of that date (bottom fifth: +0.26 on 45,295) | none | close < 50SMA | any | 46,641 | +0.39 | | | | | strata gap +0.22 / +0.04 | [ln3] |
| 252 | same as 251 | same as 251 | EPS up 25%+ YoY and accelerating (rest: +0.30 on 179,149) | none | close < 50SMA | any | 51,807 | +0.37 | | | | | strata gap +0.07 / +0.04 | [ln3] |
| 253 | Liquid RS ≥ 90 stock-weeks (every 5th session), 2018–26 | same as 251 | last report's first-session volume in the top fifth (bottom fifth: +0.42 on 9,329) | none | close < 50SMA | any | 9,997 | +0.55 | | | | | strata gap −0.02 / +0.22 | [ln3] |
| 254 | Liquid RS ≥ 80 stock-days (every 5th session), 2020–26 test years | first U&R of the prior-day low within 20 sessions, bought at that day's close | top fifth per date of the hand-feature LightGBM's 60-day return-rank score (bottom fifth: +0.02 on 15,906) | none | close < 50SMA | any | 16,223 | +0.27 | 24 | 4.30 | −1.00 | 2.3% | +0.18 / +0.30 (2020–21 / 2022–26) | [ln4] |
| 255 | same as 254 | same as 254 | top fifth by the chart-picture CNN (image-120; bottom fifth: +0.11 on 16,136) | none | close < 50SMA | any | 16,445 | +0.19 | 20 | 5.12 | −1.04 | 2.3% | −0.03 / +0.27 | [ln4] |
| 256 | same as 254, every 10th session | same as 254 | top fifth by tsfresh's score minus what hand features explain (bottom fifth: +0.04) | none | close < 50SMA | any | 9,348 | +0.31 (ex max trade +0.20 spread) | 22 | | | | spread +0.04 / +0.35 | [ln5] |
| 257 | same as 238, account sim (owner: ≤ 0.5% risk), $100k 2018-01 → 2026-12 | same as 238 | 3+ green flags; ranked by flag count then RS; 25% position cap, no margin | none | close < 50SMA | any | 1,243 taken | account: 38.8% CAGR, −39% max DD, Sharpe 1.05 (all breaks 27.4% / −34%; QQQ 17.6%, price only); shares sized on the full-day stop: on a width known at the fill 10.7–14.1% (all breaks 1.0–8.0%) | | | | | years 8/9 ahead of all breaks | [ln1] |
| 258 | same as 238, account sim | same as 238 | all breaks; risk 0.5% if stop ≤ 0.7 ATR, else 0.1% | none | close < 50SMA | any | | account: 51.1% CAGR, −33% DD, MAR 1.53 (flat 0.5%: 27.4%, 0.81); width known at the fill: 28.3%, MAR 0.83 (matched flat +0.00) | | | | | MAR 3.04 / 1.21 (flat 1.07 / 0.66) | [ln2] |
| 259 | The Lab's Top 30 RS U&R rows (`data/research/lab_trades.json`, rk1 ≤ 30), account sim | Lab entries (close, stop at the day's low ≤ 1 ATR) | risk 0.5% when 65%+ of liquid RS ≥ 90 names are above their 50SMA, else 0.2% | ≤ 1 ATR | close < 50SMA or 120 sessions | any | | account: 32.3% CAGR, −51% DD, MAR 0.64 (flat 0.5%: 19.9%, 0.36); without its own 3 best trades MAR 0.54 vs flat 0.27 | | | | | MAR 0.52 / 1.05 (flat 0.43 / 0.53) | [ln2] |
| 260 | same as 259 | same as 259 | risk 0.5% at 5–6 of 6 Lab checks, else 0.1% | ≤ 1 ATR | same as 259 | any | | account: 30.4% CAGR, −57% DD, MAR 0.54; without its own 3 best trades MAR 0.44 vs flat 0.27 | | | | | MAR 0.73 / 0.90 | [ln2] |
| 263 | Radar names, liquid, RS 40–89, not RS 90 in 63 sessions, 5–6 of six early-emergence points (walk-forward 2020–26) | next prior-day-high break within 20 sessions, filled at max(open, prior high) | in the points | none | close < 50SMA | any (QQQ < 200SMA +0.20) | 7,352 | +0.99 (rest +0.29; matched +0.58) | 18 | 10.51 | −1.09 | 5.2% | +1.41 / +0.60 | [le] |
| 264 | same as 263 | the signal-day close | in the points | none | close < 50SMA | any | 7,437 | +0.65 (rest −0.05) | 16 | 10.09 | −1.15 | 4.1% | +0.96 / +0.38 | [le] |
| 265 | Ex-leader (RS 90+ at a 252-day closing high within 126 sessions before the peak) that fell 35%+ with RS < 50 since, first close back over the 200SMA since the low, 2018–26 | next prior-day-high break within 20 sessions | none | prior-day-low stop | close < 50SMA | any | 1,071 | +0.32 (never-leaders +0.04; noise p 0.11) | 24 | 4.39 | −0.99 | 2.6% | +0.75 / +0.13 | [le] |
| 266 | same ex-leader, RS crossing up through 80, first since the low | the signal-day close | none | none | close < 50SMA | any | 587 | +1.24 (never-leaders +0.14; 2025 +8.54; without 2025 −0.16) | 20 | 9.85 | −0.98 | 3.1% | +0.43 / +1.60 | [le] |
| 267 | Liquid RS ≥ 90 members of industries in the 9th decile by 200-day slope rank (weekly dates 2018–26) | next prior-day-high break within 20 sessions | none | none | close < 50SMA | any | 7,166 | +1.03 (decile 10 +0.34) | 19 | 9.76 | | | +0.90 / +1.09 | [le] |
| 268 | Top 3 by RS of an industry that just entered the top 10% by 200-day slope after 63 ranked sessions out (rule fixed 2026-12-25; before: 744 trades, −0.14) | next prior-day-high break within 20 sessions | none | none | close < 50SMA | any | 687 | −0.12 (its other members +0.29; other groups' top 3 +0.35) | 16 | | | 2.5% | −0.15 / −0.10 | [le] |
| 269 | Leader's 15% break, sessions 21–120, no close over the old peak yet, half or more of the drop won back and RS ≥ 70 at the prior close, 2018–26, one trade a name at a time | next session's break of the prior day's high | none | 1 ATR stop | close < 50SMA | any | 6,346 | +0.35 (Top 30 same entry +0.16) | 22 | 5.15 | −0.97 | 2.8% | +0.56 / +0.23 | [ep] |
| 270 | same, RS ≥ 70 but under half won back | same | none | 1 ATR stop | close < 50SMA | any | 9,864 | +0.21 | 30 | 2.92 | −0.94 | 1.8% | +0.37 / +0.14 | [ep] |
| 271 | Ex-leader's first close over the 200SMA (row 265) with its RS line having won back ≥ 40% of its own drop | next prior-day-high break within 20 sessions | none | prior-day-low stop | close < 50SMA | any | 335 | +1.27 (same-day stops counted) | 26 | 7.80 | −1.03 | 5.4% | +1.48 / +1.14 | [ep] |
| 272 | same, under 40% | same | none | prior-day-low stop | close < 50SMA | any | 736 | −0.21 | 21 | 2.49 | −0.94 | 1.2% | +0.09 / −0.32 | [ep] |
| 273 | same take-off top 3 (row 268; 269–272 are PR #726's) | the take-off day's close | none | prior-day-low stop | close < 50SMA | any | 531 | +0.81 (the rest −0.27); without the best 3 −0.44 (AXTI +444R) | | | | | +0.55 / +0.96 | [edge board](edge-board-2026-12.md) |
| 274 | same | the take-off day's close | none | 1 ATR stop | close < 50SMA | any | 687 | −0.11 (the rest −0.12) | | | | | −0.16 / −0.09 | [edge board](edge-board-2026-12.md) |
| 275 | same | the next open | none | stop at the take-off day's low | close < 50SMA | any | 591 | −0.04 (the rest −0.49); without the best 3 −0.74 | | | | | −0.51 / +0.22 | [edge board](edge-board-2026-12.md) |
| 276 | Names worth $1B+ and trading $20M+ a day on the date, with SEC sales data, every 5th session 2011–26: **clean growth** (sales up 25%+ on the year two quarters running, share count up under 10%), industry 200-day trend rank 0.7–0.9 | next prior-day-high break within 20 sessions, filled at max(open, prior high) | none | none (stop 0.1 ATR under the entry day's low; prior-day-low stop +0.32) | close < 50SMA | any | 8,897 | +0.71 (same industries, not clean growth: +0.35; without 3 tickers +0.39 vs +0.31) | 26 | 5.69 | −1.02 | 2.9% | 2011–17 +0.20 / 2018–21 +0.36 / 2022–26 +1.09 | [fe] |
| 277 | same as 276, any industry | same | none | same (prior-day-low stop +0.09) | close < 50SMA | any | 51,327 | +0.40 (every name with sales data +0.34) | 27 | 4.17 | −1.00 | 2.4% | +0.55 / +0.40 / +0.35 | [fe] |
| 278 | same as 276, industry rank over 0.9 | same | none | same (prior-day-low stop −0.10) | close < 50SMA | any | 5,287 | +0.12 | 25 | 3.55 | −1.01 | 2.0% | +0.31 / +0.29 / −0.01 | [fe] |
| 279 | same as 276, RS 90+ | same | none | same (prior-day-low stop +0.92) | close < 50SMA | any | 2,282 | +1.38 (RS 90+, same industries, not clean growth +0.53; without 3 tickers +0.51 vs +0.34); on today's names 10% of random swaps beat it | 20 | 11.02 | −1.08 | 5.0% | +0.58 / +0.17 / +2.31 | [fe] |
| 280 | Early-leaders list (row 263), industry 200-day trend rank 0.7–0.9, 2020–26, today's names | same | in the points | prior-day-low stop (0.1 ATR stop +1.36) | close < 50SMA | any | 1,587 | +1.33 (rest of the list +0.47) | | | | | | [fe] |
| 281 | Early leaders (row 263's list) on $1B+ names as they were, 2003–26 | next prior-day-high break within 20 sessions | none | none (stop 0.1 ATR under the entry day's low) | close < 50SMA | any | 10,313 | +0.66 (rest +0.41; 2018–26 +0.80 vs +0.34) | 16 | 9.96 | −1.16 | 3.9% | −0.01 / +0.80 (2003–17 / 2018–26) | [eh] |
| 282 | same | same | none | prior-day-low stop | close < 50SMA | any | 10,313 | +0.26 (rest +0.07; 2018–26 +0.33 vs +0.01) | 20 | 5.67 | −1.12 | 2.6% | −0.10 / +0.33 | [eh] |
| 283 | RS 90+ in an industry ranked 0.7–0.9 by 200-day trend, sales up 25%+ on the year two quarters running, basic share count up under 10%, each report from its filing day, $1B+ on the date, 2011–26 | next prior-day-high break within 20 sessions | none | none (stop 0.1 ATR under the entry day's low; prior-day-low stop +0.98) | close < 50SMA | any | 2,450 | +1.45 (other RS 90+ names there +0.57; same evening +0.64, 5–95% −0.10 to +1.52; without 3 stocks +0.62 vs +0.35) | 21 | 10.81 | | 5.4% | +0.57 / +0.25 / +2.34 | [fe] |
| 284 | same as 283 but still quiet (RS 40–89, no RS 90 in 63 sessions, 0–3 early points), any industry | same | none | same (prior-day-low stop +0.04) | close < 50SMA | any | 11,807 | +0.35 (other quiet names +0.33) | 23 | 4.87 | | 2.7% | +0.84 / +0.23 / +0.18 | [fe] |
| 285 | RS 90+, the same sales growth, basic **share count up 10%+** in the year, any industry | same | none | same (prior-day-low stop −0.14) | close < 50SMA | any | 2,844 | **+0.17** (other RS 90+ names +0.50; same evening −0.29, 5–95% −0.57 to 0.00) | 20 | 5.22 | | 2.8% | +0.04 / +0.53 / +0.01 | [fe] |
| 283 | RS Top 30 on $1B+ names as they were, 2003–26 | prior-day undercut, bought at the close | none | 0.1 ATR under the day's low | close < 50SMA | any | 36,751 | +0.13 | 20 | 4.76 | −1.01 | 2.6% | +0.20 / +0.02 | [va] |
| 284 | VARS % 126 Top 30 (volatility-charged 6-month move), same names and years | same | none | same | close < 50SMA | any | 36,685 | +0.21 | 19 | 5.41 | −1.03 | 3.1% | +0.23 / +0.16 | [va] |
| 285 | RS Top 30, same | next session's prior-day-high break | none | prior-day-low stop | close < 50SMA | any | 92,078 | +0.04 | 20 | 4.19 | −0.98 | 2.2% | +0.08 / −0.02 | [va] |
| 286 | VARS % 126 Top 30, same | same | none | same | close < 50SMA | any | 93,892 | +0.08 | 19 | 4.50 | −0.99 | 2.5% | +0.09 / +0.06 | [va] |
| 287 | RS 90+ with 47% or fewer VARS days, same | same | none | same | close < 50SMA | any | 54,323 | −0.22 (other RS 90+ +0.02) | 18 | 3.58 | −1.08 | 1.7% | −0.00 / −0.32 | [va] |
| 288 | stocks RS 60+, $5+, $20M+ a day, that closed 2 days over a 50-day that had held them down 3+ times (others: 0-2 times) | over the prior day's high within 5 sessions, stop that day's low | none | none | close < 50SMA | any | 3,052 | +0.34 (others +0.07) | 21 | 5.3 | −1.0 | 3.1% | +0.43 / +0.29 | [cc] |
| 289 | same, RS 90+ | same | none | none | same | any | 437 | +0.65 (others +0.05) | 22 | 6.5 | −1.0 | 4.6% | +0.97 / +0.48 | [cc] |
| 290 | same as 288 | same | none | none | engine (live) | any | 3,052 | +0.31 (others +0.05) | 19 | 5.5 | −0.9 | 3.1% | +0.37 / +0.28 | [cc] |
| 291 | same as 288 | close of the break, stop = low since the first close above | none | none | close < 50SMA | any | 3,159 | +0.40 (others +0.15) | 24 | 4.6 | −0.9 | 2.7% | +0.46 / +0.36 | [cc] |
| 292 | same as 288 | dip under the prior day's low and back within 5 sessions, stop under the entry day's low | none | none | close < 50SMA | any | 2,914 | +1.19 (others +0.73) | 16 | 13.1 | −1.1 | 5.8% | +1.19 / +1.18 | [cc] |
| 293 | RS 75+, two weekly closes back over the 30-week average (`back_over_30w`) | over the prior day's high within 5 sessions, stop that day's low | none | none | close < 50SMA | any | 1,978 | +0.52 (any Friday above it −0.05) | 22 | 6.0 | −1.0 | 4.0% | +0.83 / +0.36 | [cw] |
| 294 | same as 293, RS 90+ | same | none | none | close < 50SMA | any | 480 | +1.06 (+0.01) | 24 | 7.7 | −1.0 | 5.8% | +1.33 / +0.92 | [cw] |
| 295 | Top 30 RS | prior-day-high break that opened over the high, bought at the open | none | prior-day-low stop | close < 50SMA | any | 6,456 | +0.25 | 21 | 4.9 | −1.01 | 2.9% | +0.36 / +0.17 | [gt] |
| 296 | same | broke it during the day, bought at the high (a day that touched both counts as stopped; the other order +0.33) | none | same | same | any | 14,366 | +0.14 | 17 | 5.9 | −1.03 | 2.7% | +0.23 / +0.07 | [gt] |
| 302 | Top 30 RS, companies as they were ($1B+), ≤ 2 ATR over the 50-day, 2018–26 | opened over the prior day's high, bought at the open | none | prior-day-low stop | close < 50SMA | any | 2,735 | +0.22 (2–4 ATR over: +0.05 on 4,126) | 21 | 4.6 | −0.97 | 2.6% | +0.32 / +0.14 | [ll2] |
| 303 | same, 2008–17 | same | none | same | same | any | 3,602 | +0.26 (2–4 ATR over: −0.01 on 4,583) | 24 | 4.0 | −0.95 | 2.4% | +0.06 / +0.54 | [ll2] |
| 304 | Top 30 RS, companies as they were ($1B+), ≤ 4 ATR over the 50-day, 2018–26; the evening before QQQ 4–15% below its high, ≤ 2 ATR over the 50-day, its ETF ≤ 7% over its own | opened over the prior day's high, bought at the open | 3 of 3 checks | prior-day-low stop | close < 50SMA | QQQ 4–15% below its high | 989 | +0.67 (none of the three: −0.16 on 916) | 24 | 6.0 | −0.97 | 4.0% | whole period; ex-2020 +0.43 | [gf] |
| 305 | same, 2008–17 | same | same | same | same | same | 1,452 | +0.44 (none: −0.43 on 672) | 28 | 4.0 | −0.92 | 3.0% | whole period | [gf] |
| 306 | same, 2002–07 (unread until the rules were set) | same | same | same | same | same | 854 | +0.50 (none: −0.27 on 293) | 27 | 4.4 | −0.94 | 2.8% | whole period | [gf] |
| 307 | Top 30 RS, companies as they were ($1B+), ≤ 4 ATR over the 50-day, 2018–26; QQQ closed over a 50-day that is lower than 10 sessions ago | opened over the prior day's high, bought at the open | none | prior-day-low stop | close < 50SMA | the turn | 649 | +1.02 (other evenings +0.02 on 6,212) | 22 | 8.2 | −1.03 | 5.9% | ex-2020 +0.72 | [gtw] |
| 308 | same, 2008–17 / 2002–07 | same | none | same | same | same | 893 / 381 | +0.36 / +0.83 (others +0.08 / +0.09) | 24 / 27 | 4.7 / 5.9 | −1.00 / −1.02 | 3.4 / 3.9% | whole periods | [gtw] |
| 309 | same list, 2018–26; ATR ≤ 4% of price, 2 or 3 of the three checks | same | calm | same | same | QQQ 4–15% below its high | 407 | +0.99 (ATR over 4%: +0.52 on 1,639, ex-2020 +0.12) | 21 | 8.3 | −0.99 | 2.9% | ex-2020 +1.02 | [gtw] |
| 310 | same, 2008–17 / 2002–07 | same | calm | same | same | same | 1,489 / 1,129 | +0.71 / +0.58 (over 4%: +0.13 / +0.12) | 28 / 27 | 5.1 / 4.7 | −0.97 / −0.99 | 4.3 / 3.0% | whole periods | [gtw] |
| 311 | same list, all three periods; QQQ in a full downtrend (price < 21 < 50 < 200, all falling) | same | none | same | same | full downtrend | 1,361 | −0.23 / −0.65 / −0.28 (full uptrend +0.01 / −0.14 / −0.08) | | | | | 2018–26 / 2008–17 / 2002–07 | [gtw] |
| 312 | the nine lists on Live edges (Top 30 boxes, early leaders, pullbacks, ex-leaders, 50-day and 30-week breaks, reclaims), companies as they were | each list's own | none | list's own | list's own | QQQ 4–15% below its high | 11,711 / 6,448 / 3,632 | +0.64 / +0.21 / +0.60 (other evenings +0.25 / +0.04 / +0.04) | 23 / 24 / 26 | 6.2 / 3.8 / 4.7 | | | 2018–26 / 2008–17 / 2002–07 | [te] |
| 313 | same | same | none | same | same | same, QQQ under its 200-day | 2,768 / 3,009 / 1,545 | +0.38 / +0.32 / +0.51 (under it, outside the zone −0.17 / −0.40 / −0.28) | 24 / 26 / 25 | 4.9 / 3.9 / 4.7 | | | same | [te] |
| 314 | RS Top 30: boxes undercut and break, off-list reclaims | same | ATR ≤ 4% of price | same | same | any | 2,014 / 5,664 / 3,756 | +0.35 / +0.24 / +0.45 (over 4%: +0.07 / −0.04 / +0.03) | | | | | same | [te] |
| 315 | Rested legs on the top 20 by RS (90%+ in 40 sessions, 3+ sessions' rest, no one-day spike), volume ≤ 0.8×, companies as they were | U&R of a prior-session line, bought at that close | same as 111 | 1 ATR | close < 50SMA | QQQ > 200-day | 194 / 21 / 7 | +1.06 / +0.75 / −1.00 (same entry, no rested leg +0.13 / +0.17 / +0.76) | 12 | 17.6 | −1.0 | 6.2% | 2018–26 / 2008–17 / 2002–07 | [rt] |
| 316 | same, volume > 0.8× | same | same | 1 ATR | same | same | 277 / 54 / 7 | −0.27 / 0.00 / +1.94 | | | | 2.2% | same | [rt] |
| 317 | RS ranks 51–100, companies as they were | U&R of a prior-session line, bought at that close | none | 1 ATR | same | QQQ 4–15% below its high | 3,880 / 4,187 / 2,961 | +0.26 / +0.42 / +0.61 (other evenings −0.01 / −0.02 / +0.01) | | | | | same | [rt] |
| 318 | Top 3 by RS of an industry that took off (200-day slope into the top 10% after 63 sessions out) | next break of a prior high within 20 sessions, stop 0.1 ATR under that day's low | none | none | same | any | 768 / 603 / 183 | +0.18 / +0.33 / +0.35 (equal RS elsewhere, same evening +0.19 / +0.47 / +0.12) | | | | | same | [rt] |
| 295 | same as 293, and a 50-day that had held it down 3+ times broke in the 10 sessions before | same | none | none | close < 50SMA | any | 261 | +1.40 (without +0.39) | 27 | 7.9 | −1.0 | 7.7% | +1.53 / +1.33 | [cw] |
| 296 | same as 288 | same | none | none | close < 50SMA | under 35% of stocks above their 200-day | 722 | +0.72 (other 50-day breaks +0.31) | 27 | 5.5 | −1.0 | 4.2% | +1.45 / +0.27 | [cw] |
| 297 | same as 288 | same | none | none | close < 50SMA | 65%+ of stocks above their 200-day | 499 | +0.26 (−0.08) | 18 | 5.8 | −1.0 | 3.0% | −0.07 / +0.58 | [cw] |
| 288 | RS 90+ $5B+ on the day, top third by VARS days | next session's prior-day-high break | none | prior-day-low stop | close < 50SMA | any | 58,909 | +0.12 (bottom third −0.12; 2024–26 +0.71 vs −0.41) | 19 | 4.93 | −1.01 | 2.3% | +0.03 / +0.15 | [vb] |
| 289 | same | undercut and rally of the prior low, bought at the close | none | 0.1 ATR under the day's low | close < 50SMA | any | 22,183 | +0.26 (bottom third −0.02; 2024–26 +0.92 vs −0.42) | 19 | 6.01 | −1.06 | 3.0% | +0.18 / +0.30 | [vb] |
| 290 | RS 90+ $10B+ on the day, top third by VARS days | next session's prior-day-high break | none | prior-day-low stop | close < 50SMA | any | 36,728 | +0.10 (bottom third −0.16; 2024–26 +0.58 vs −0.55) | 19 | 4.82 | −1.01 | 2.4% | +0.05 / +0.13 | [vb] |
| 291 | Calm (volatility fifths 1–2) clean sales growers | undercut and rally of the prior low, bought at the close | none | 0.1 ATR under the day's low | close < 50SMA | any | 8,043 | +0.12 (other calm +0.01) | 27 | 3.09 | −0.97 | 2.0% | +0.45 / +0.05 | [cg] |
| 292 | same | next session's prior-day-high break | none | prior-day-low stop | close < 50SMA | any | 19,617 | +0.02 (other calm −0.08) | 25 | 2.97 | −0.94 | 1.6% | +0.29 / −0.03 | [cg] |
| 293 | Any stock $20M+/day | 21EMA crosses over the 50MA, bought at the close (any day +0.08) | none | that day's low | close < 50SMA once above it, 120 sessions | any | 25,172 | +0.21 | 14 | 9.47 | −1.24 | not run | last year +0.23 (any day −0.09) | [qt] |
| 298 | any of seven Live edges, newly on after being close in the 10 evenings before, $1B+ names as they were | each edge's own entry | none | each edge's own stop | each edge's own | Nasdaq 4–15% below its high | 5,263 | +0.58 (otherwise +0.13; 2008–17 +0.32 vs −0.11, 2002–07 +0.44 vs −0.08) | 24 | 5.66 | −0.99 | 3.8% | not run | [cn] |
| 299 | close to the best Top 30 boxes, not on them yet | over the prior day's high within 5 sessions | none | prior-day-low stop | close < 50SMA once above it | any | 1,963 | +0.09 (same trade on an evening it was on +0.28) | 19 | not run | not run | not run | not run | [cn] |
| 294 | same | MACD crosses over its signal line, bought at the close; eight more triggers in the source | none | that day's low | same | any | 86,145 | +0.08 | 19 | 5.38 | −1.14 | not run | last year −0.06 | [qt] |
| 319 | Top 30 RS (saved trades) | over the prior day's high | none | the saved trade's stop (`stop_atr`) | app exits (`eng_no2c`) | SEC earnings report due within 15 days of the prior close, filed after the entry day | 2,715 | +0.09 | 16.3 | 5.65 | −0.99 | 2.3% | −0.03 / +0.17 | [er] |
| 320 | same | same | none | same | same | no report due | 13,938 | +0.16 | 16.1 | 5.75 | −0.91 | 2.6% | +0.18 / +0.15 | [er] |
| 321 | same | U&R of the prior low | none | same | same | report due within 15 days | 1,056 | +0.06 | 8.2 | 12.94 | −1.10 | 2.8% | −0.45 / +0.41 | [er] |
| 322 | same | same | none | same | same | no report due | 5,874 | +0.32 | 9.8 | 12.52 | −1.01 | 3.4% | +0.30 / +0.34 | [er] |
| 323 | same | U&R of the prior low | none | same | same | Nasdaq 100 within 1 ATR of a fresh pullback low (1–15 sessions after it) | 643 | −0.43 | 8.9 | 6.30 | −1.09 | 1.2% | −0.41 / −0.45 | [bc] |
| 324 | same | all three saved entries | none | same | same | Nasdaq 100 4+ ATR off a pullback low (1–15 sessions after it) | 1,187 | +0.63 | 13.1 | 11.17 | −0.96 | 4.5% | −0.03 / +0.95 | [bc] |
| 325 | Four US indexes (S&P, Nasdaq 100, Russell 2000, Dow) | buy the close, first day 1–15 sessions after a 5%+ pullback low that it is under 1 ATR off the low | none | 0.1 ATR under the low day's low | stop, or out after 20 sessions | any | 741 | +0.64 | 30 | 4.4 | −1.0 | not run (3R+ 17.8%) | 1985–2008 +0.60 / 2009–22 +0.72 | [bc] |
| 326 | same | same, 2–3 ATR off the low | none | same | same | any | 411 | +0.22 | 58 | 1.0 | −0.85 | not run (3R+ 1%) | 1985–2008 +0.22 / 2009–22 +0.21 | [bc] |

Sources: [a] `knowledge/rs-entry-conditions-2026-12.md` § 3 (`knowledge/picks-sources/tune.py`,
`tune_results.csv`). [b] same doc § Round 2 (`knowledge/picks-sources/exits.py` + `cuts*.py`,
`grid_*.csv`, `cuts.json`). [c] `knowledge/rs-winners-losers-features-2026-12.md` (`feat.py`, `feat_an.py`, `feat2.py`, `feat2_out.txt`). [d] `knowledge/rs-lab-round3-2026-12.md` (`lab.py`, `web_an.py`, `web2.py`, `throttle.py`, `pullback.py`, `mono.py`, `combo.py` and their `*_out.txt`). [e] `knowledge/rs-lab-round4-2026-12.md` (`r4_build.py`, `r4lib.py`, `r4_*.py` and their `*_out.txt`). [f] `knowledge/rs-lab-round5-3r-2026-12.md` (`r5_*.py` and their `*_out.txt`). [g] `knowledge/stockbee-momentum-rank-2026-12.md` (`scripts/analyze_momentum_rank.py`, `analyze_momentum_rank_cuts.py`, `analyze_momentum_rank_stack.py`; outputs in `knowledge/stockbee/`); one trade per (stock, day), same-session ranks unless the row says otherwise. [h] same study § 5 (`scripts/analyze_momentum_rank_triage.py`, outputs `knowledge/stockbee/triage_*.txt`); every feature read at the prior close. [i] `knowledge/rested-leg-features-2026-12.md` (`scripts/analyze_rested_leg_features.py`, outputs `knowledge/rested_leg/`). [j] `knowledge/rested-leg-robustness-2026-12.md` (`scripts/analyze_rested_leg_robust.py`, `scripts/robustness_cuts.py`, output `knowledge/rested_leg/robust_out.txt`); row 123's halves are 2021 / 2022–26. [k] `knowledge/stockbee-v2-harness-2026-12.md` (`scripts/analyze_stockbee_v2.py`, `scripts/eval_harness.py`, output `knowledge/stockbee_v2/v2_out.txt`); rows 127–131 reuse row 126's trades and exits. [l] `knowledge/rested-leg-price-vs-r-2026-12.md` (`scripts/analyze_rested_leg_price_vs_r.py`, output `knowledge/rested_leg/price_vs_r_out.txt`); rows 132–135 are row 111's entries with other stops, same exit and slippage. [m] `knowledge/rested-leg-entries-2026-12.md` (`scripts/analyze_rested_leg_entries.py`, output `knowledge/rested_leg/entries_out.txt`); every trigger its own trade, intraday fills count as stopped that day when the low reaches the stop; rows 136–142 without their top stock: +0.64 (AXTI), +0.96 (AXTI), +0.66 (AXTI), +0.41 (NIO), +0.77 (RIOT), +1.11 (AXTI), +0.07R (LITE); row 145 without NIO +1.23R, 92% of its R from 2020 and 2025 (other years +0.26R on 261), the U&R entry on the same names +4.41R (335); "never dipped" (row 142) = no row-111 trade. [n] `knowledge/market-breadth-study-2026-12.md` (`scripts/analyze_market_breadth.py`, `scripts/analyze_market_breadth_gates.py`, outputs `knowledge/market_breadth/`); rows 148–153 trade S&P 500 / Nasdaq-100 members on the entry date (point-in-time lists, delisted names Yahoo lacks are missing), halves 2005–15 / 2016–26; rows 154–155 halves 2016–21 / 2022–26; market read at the prior close; NDX % above 50-day rebuilt from point-in-time members. [o] same study § 4b (`scripts/analyze_late_overheat.py`, outputs `knowledge/market_breadth/late_overheat.md`, `late_overheat.json`); rows 156–163 halves 2017–21 / 2022–26, 21 EMA exit and the index lists in the output; no market-cap history, so $15M/day stands in for the app's $2B floor; today's radar names (survivorship). Rows 158 and 161 are one cell of a sweep of the twin's settings (QQQ RSI 55–80 × calm 0–250 sessions × drop 6–12% × radar Top 10/20/30/50, both setups and exits): same study § 4c (`scripts/analyze_overheat_twin_sweep.py`, TWIN-SWEEP, every cell in `knowledge/market_breadth/twin_sweep.csv`); breakouts get worse step by step as RSI rises on every list. Rows 64–73 count one open position per stock; rows 74+ count re-entries as their own trades (owner manages them independently); rows 1–63 count every trigger, which double-counts (round 4 § 1). "—" = not pulled for that row yet; the CSVs have it. [dv1] `knowledge/divergence-study-2026-12.md` (`scripts/analyze_divergence.py`, `knowledge/divergence/report_out.txt` § L).
[dv2] `knowledge/divergence-followup-2026-12.md` (rows 181–184; `scripts/analyze_divergence_followup.py`; halves 2018–21 / 2022–26 in 181–182).
[dv3] same doc, Rounds 2–3 (rows 185–186 `scripts/analyze_divergence_streaks.py bar`; 187–188 `usebuild`, then `sell` / `dip`).
[p] `knowledge/market-breadth-study-2026-12.md` § 4d (`scripts/analyze_billboard_signs.py`; noise band, neighbours and years in `knowledge/market_breadth/billboard_signs.md`).
[lg] `knowledge/leader-greens-2026-12.md` option 1 (`scripts/leader_greens/build_opt1.py`, `addon_opt1_fills.py`, `opt1_green_flags.py`). [lg2] / [lg4] / [lg5] same doc, options 2 / 4 / 5 (`knowledge/leader_greens/optN_REPORT.md`, `scripts/leader_greens/optN/`).
[lhs] same doc, § The leader-health score (rows 261–262; `scripts/leader_greens/score/build_states.py`, `analyze_score.py`; numbers `knowledge/leader_greens/lh_score_card_table.json`). The score was picked on the same 2018–26 sample (not out of sample); the live record `data/themes/leader_health_signals.csv` is its fresh test.
[ln1]–[ln5] `knowledge/leader-next-2026-12.md` §§ 1–5 (`scripts/leader_greens/next/{portfolio,sizing,fund,chart,tsfresh}/`; rows 251–253 use the honest E3 recheck `fund/followup_honest_fill.py`, "strata gap" = rule minus the rest within RS × ATR% strata by half 2017–21 / 2022–26; rows 254–256 halves are 2020–21 / 2022–26). Rows 257–260 are account sims: the R/trade column holds the account result, not R. Review 2026-12-24 (`scripts/leader_greens/next/sizing/review_checks.py`): rows 247, 248, 257 and 258 use the fill day's full low for the stop width and the share count, known only at its close; rows 251 and 253 rerun after the after-hours report-date fix in `build_fund.py`.
[ep] `knowledge/entry-proofs-2026-12.md` (rows 269–272; `scripts/entry_proofs/`). Stops known before the order; a day that touches both the entry and the stop counts as stopped; rows 269–270 sell under the 50SMA only once the stock has closed over it since the entry.
[le] `knowledge/leader-edges-2026-12.md` (rows 263–268; `scripts/leader_greens/edges/`, tables `knowledge/leader_greens/edges/`). Honest entries only; 0.02 ATR slippage a side; stop 0.1 ATR under the entry day's low unless named.
[eh] `knowledge/early-leaders-hold-2026-12.md` (rows 281–282; `scripts/early_leaders_hold/entries_wide.py`). Account results of the basket are in the doc, not here.
[va] `knowledge/vars-rs-2026-12.md` (rows 283–287; `scripts/vars_rs/ledger_rows.py`). Halves are 2003–17 / 2018–26. A day that touches the entry and the stop counts as stopped; every night's trigger is a trade; max hold 250 sessions.

[cc] `knowledge/character-change-study-2026-12.md` (rows 288–292; `scripts/analyze_char_change.py entries`, `broke`). Halves are 2018–21 / 2022–26. Rows 288–290: a day touching entry and stop counts as stopped (not counting them, row 288 is +0.46 vs +0.20). Row 292's stop is known only at the entry day's close.
[pb] `knowledge/picks-buckets-2026-12.md` (`scripts/analyze_picks_buckets.py`); [fs] `scripts/analyze_fallen_strict.py`. Halves 2018–21 / 2022–26.
[cw] `knowledge/weekly-character-study-2026-12.md` (rows 293–297; `scripts/analyze_char_week.py back`, `early`). Halves are 2018–21 / 2022–26; a day touching entry and stop counts as stopped.
[vb] `knowledge/vars-bigcap-account-2026-12.md` (rows 288–290; `scripts/vars_rs/bigcap_entries.py`). Halves are 2003–14 / 2015–26. Every night a name is on the list is a trade; accounts are in the doc.
[cg] `knowledge/calm-growers-2026-12.md` (rows 291–292; `scripts/leader_greens/fundamentals/calm_growers.py`). 2011–26; halves are 2011–17 / 2018–26. Sales read 105 days after the quarter's end.
[er] `entry-risk-2027-01.md` (rows 319–322; `scripts/rules_audit/top30_rereads.py` section A, `knowledge/rules_audit/top30_rereads.json`). The saved Top 30 trades, 2018–26, today's companies; report dates from SEC 8-K item 2.02 filings.
[bc] `bottom-confirm-2027-01.md` (rows 323–326; 323–324 `scripts/rules_audit/top30_rereads.py` section B, 325–326 `scripts/bottom_confirm/trades.py` → `knowledge/bottom_confirm/trades.json`, 0.02 ATR slippage a side, each low once). Index rows: halves are the study's eras, 1985–2022 before the locked years.
[cn] `knowledge/close-names-2026-12.md` (rows 298–299; `scripts/analyze_close_names.py`, `knowledge/close_names/results.json`). 2018–26 unless the row says otherwise.
[qt] `planning/quick-tests.md` (rows 293–294; `scripts/quick_tests.py`). Dec 2021–Dec 2026, every signal its own trade, today's stocks only.
[gt] `gap-through-2026-12.md` (rows 295–296; `scripts/analyze_gap_through.py`). 2018–26, the saved Top 30 trades split by where the stock opened.
[ll2] `live-labels-2026-12.md` (rows 302–303; `scripts/analyze_live_labels.py`). Halves: 2018–21 / 2022–26 and 2008–12 / 2013–17.
[gf] `gap-filters-2026-12.md` (rows 304–306; `scripts/analyze_gap_filters.py`, all numbers in `gap_filters/results.json`).
[gtw] `gap-trend-width-2026-12.md` (rows 307–311; `scripts/analyze_gap_trend_width.py`, all numbers in `gap_trend_width/results.json`).

[te] `turn-edges-2026-12.md` (rows 312–314; `scripts/analyze_turn_edges.py`, all numbers in `turn_edges/results.json`).
[rt] `rest-takeoff-2026-12.md` (rows 315–318; `scripts/analyze_rest_takeoff.py`, all numbers in `rest_takeoff/results.json`). Rows 111, 122–126 and 130–131 are the same setup on today's companies with overlapping trades.
[fe] `knowledge/leader-fundamentals-2026-12.md` (rows 276–280; `scripts/leader_greens/fundamentals/`, tables `knowledge/leader_greens/fundamentals/`). 276–279 `dated.py`, 280 `early_list.py`. Sales known 105 days after the calendar quarter; 0.02 ATR slippage a side. Rows 269–275 are in open PRs.

## Definitions

**Lists** (membership at the prior close):
- *C/SMA_n rank* (Stockbee's momentum ranking, rows 97–107): close ÷ its n-day simple average (bar
  included), ranked among the same pre-filtered names as Top N RS (close > SMA50, $ volume floor,
  near the 52-week high). "Top 20 RS AND top 20 by C/SMA40" = both ranks ≤ 20 at the prior close,
  then the gate. "Ranked after the gate" = ranked among names that already pass the gate, so the
  list has exactly N names a day.
- *Gated universe*: radar-universe stock, close above its 50SMA and ≤ `EXT_MAX_ATR` ATR above it,
  ≥ $ volume floor, within the near-high band of its 52-week high (`analyze_picks_sources.build_sets`).
- *Top N RS*: the N highest radar RS ratings (`theme_radar` RS, 1–99) from the session BEFORE the
  prior close (the live pipeline reads a radar one session old), pre-filtered on close > 50SMA, $
  volume, near-high; then the gate. = the live `top_rs` Picks bucket (N = 20).
- *RSNH*: RS line (close ÷ SPY) at its 252-session high, and gated. *RSNHBP*: RS line at a high
  while the close is not at its 52-week closing high. Both are **lists**, not entries: the entry
  is still a U&R or a prior-day-high break.

**Gap entries / gap context (rows 88–95, DRENDEL-GAPS, rewritten to the owner's spec DRENDEL-SPEC
2026-12-18):** gap = Low > prior Close (up; zone prior Close..Low). Only daily closes change a gap: a
close inside the zone shrinks its top to that close, a close below the prior close ends it, an
intraday undercut that closes back above keeps it; dropped after 500 sessions. Read at the prior
close. Classes: `test` = low into the zone, close at/above its top; `ur`/`ur_above` = low under the
base, close back inside / above the zone; `near` = low within 0.25 ATR, not into it. The first version
(rows as of PR #598) used intraday fills; that model is `--model wick` (row 88 there: 532, +1.21R).
Definitions, noise band: `knowledge/gap-zones-study-2026-12.md` § 2, § 5.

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
- *Washout* (rows 149, 154; BREADTH-STUDY): the Nasdaq-100 share of members closing above their own
  50-day simple average, rebuilt from point-in-time members (`scripts/market_breadth.py`), closed under
  20% within the last 20 sessions (0 = under it at the prior close). 20 is the owner's number.
- *Late overheat* (rows 152, 153, 155, 157, 160, 162): that share ≥ 80% at the prior close and no close under
  20% in the last 120 sessions (our cut, found while tuning).
- *Price twin* (rows 158, 161, 163; from a review of the breadth study): QQQ RSI(14), Wilder, > 70 at the prior
  close and no QQQ close 8%+ under its 252-session closing high in the last 120 sessions.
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

**Round 3 (2026-12-17, `lab.py`):**
- *Webster states* (`webster()`, per index): up → out on a close under both the 21EMA and the
  50SMA; rally day 1 = an up close or a "pink" day (down close in the upper half of the range),
  rally low = the cycle low, an intraday low under it resets to out; FTD = day 4+, close up ≥ 1.0%
  on higher volume than the prior day; line in the sand = the FTD day's low; trouble = a close under
  that line; a later qualifying day is a new FTD (and, by default, moves the line); a new
  252-session closing high → up. Variants: `w_novol` (no volume check), `w_125` (1.25%), `w_dd`
  (8% drawdown starts the cycle), `w_true` (line = min(low, prior close)), `w_noupd` (line stays at
  the first FTD's low).
- *Webby stage* (`webby()`, vs the 21EMA or 50SMA): bullish 1 = close above the line, 2 = low
  above it and an up close, 3 = three such days in a row; bearish the mirror image.
- *First touch*: no low at or under the line between the stock's highest close above it in the
  last 20 sessions (measured in ATR) and the entry day.
- *Checklist* (score 0–6): RS ≥ 98; 20-day average $ volume ≥ $175M; ADR ≥ 3%; stop ≥ 1% of
  price; prior close ≥ 0.45 ATR above the 21EMA or a first 21EMA pullback; ≤ 2 list names in the
  stock's industry and < 17 of the last 20 sessions on the list. Cutoffs read off the same 10 years.
- *Throttle* (`throttle.py`): size at entry from trades closed before the entry day, e.g. "last
  100 closed trades average < 0R → half size".

## Replicate

```bash
# 10 years of daily bars for the radar universe (~2,300 symbols, ~25 min, cached)
python3 knowledge/picks-sources/fetch10y.py     # or scripts/analyze_picks_sources.py --fetch
python3 knowledge/picks-sources/exits.py        # triggers x exits -> exits_trades.pkl (~2 min, 4 cores)
python3 knowledge/picks-sources/cuts.py         # grids -> grid_*.csv, cuts.json
python3 knowledge/picks-sources/tune.py         # market x stock-condition grid -> tune.csv (round 1)
python3 knowledge/picks-sources/lab.py          # round 3: Webster/Webby states + first-pullback facts -> lab_*.pkl
python3 knowledge/picks-sources/web_an.py; python3 knowledge/picks-sources/web2.py   # market gates + overlay exits
python3 knowledge/picks-sources/mono.py; python3 knowledge/picks-sources/combo.py    # monotonicity, checklist
python3 knowledge/picks-sources/throttle.py; python3 knowledge/picks-sources/pullback.py
python3 knowledge/picks-sources/r4_build.py      # round 4: top-100 RS trade table -> r4_trades.pkl
for f in topn feat tb wf wf2 seg surv; do python3 knowledge/picks-sources/r4_$f.py; done
python3 knowledge/picks-sources/r5_mgmt.py   # round 5: exit re-simulation -> r5_mgmt.pkl; then r5_exit/r5_gate/r5_hill2/r5_wf
```
Rows 170–180: `python3 scripts/analyze_divergence.py build --bars-cache <CACHE> --out /tmp/div` then `report` (178–180: `exits`)
(see `knowledge/divergence-study-2026-12.md` § Rerun; check figure row 170: n 961, −0.07R).
Rows 214–216 ([wl], halves = 2018–21 / 2022–26): `scripts/analyze_market_link.py`, `scripts/analyze_feature_split.py`. Study: `knowledge/winners-losers-2026-12.md`.
Rows 207–210 ([rw], halves = 2018–21 / 2022–26): `scripts/analyze_reclaim_watch.py`. Rows 211–213 ([mc], halves = 2024–25 / 2026): `scripts/analyze_ma_cross.py`. Study: `knowledge/reclaim-study-2026-12.md`.
Row 217 ([rw], `--app-list`): same study, § On the radar's own list. Row 218 ([nl]): `scripts/recheck_rule_search.py`, `knowledge/noise-line-recheck-2026-12.md`. Rows 219–222 ([rv], halves = 2018–21 / 2022–26): `scripts/analyze_rank_volume.py`, `knowledge/rank-volume-study-2026-12.md`. Rows 223–227 ([bv], same halves): `scripts/analyze_big_volume.py`, `knowledge/big-volume-breakout-2026-12.md`. Rows 228–233 ([sl], same halves): `scripts/analyze_spy_linked.py`, `knowledge/spy-linked-study-2026-12.md`. Rows 234–237 ([ll]): `scripts/analyze_leaders_linked.py`, `knowledge/leaders-linked-study-2026-12.md`; their Halves cell is the on-minus-off gap before 2022 / since.


Rows 244–246 ([se], halves = 2018–21 / 2022–26): `scripts/analyze_stacked_edges.py`, `knowledge/stacked-edges-study-2026-12.md`.
Rows 247–260 ([ln1]–[ln5]): `scripts/leader_greens/next/<study>/`, run order and check figures in `knowledge/leader-next-2026-12.md` § Rerun (data root `LG_ROOT`).
Rows 189–204 ([ee], halves = 2018–21 / 2022–26): `python3 scripts/analyze_entries_exits.py fetch / build / report` (205–206, 2018–21 / 2022–26 too: `scripts/analyze_uar21_pullback.py`)
(see `knowledge/entries-exits-study-2026-12.md` § Rerun; check figure: Top 30 U&R prior low, close < 50SMA, 2022–26 = +0.21R; 2018–21 = +0.10R, while row 156 starts in 2017 and has +0.23R for its first half: gap not traced).
Rows 88–95: `python3 scripts/analyze_gap_zones.py build --cache <CACHE> --out <DIR>` then `report`
(`--model close`; check figure row 88: n 751, +1.13R).
Paths at the top of each script point at a scratch folder; change `OUT`/`CACHE`. The scripts are
research copies; the reusable pieces live in `scripts/analyze_picks_sources.py`,
`scripts/analyze_radar_stages.py` (`setup_triggers`) and `scripts/analyze_r_expectancy.py`
(`_manage_engine`, `ENGINE_*`).

## Backlog

`SETUP-LEDGER-BACKFILL` (SPRINT): go through `knowledge/` and earlier PRs and add their setups
here. Many earlier studies used methods the owner has since rejected (pp buy-and-hold, capped
stops, 1-day horizons, a shuffled-noise line or the worse half as the ranking). Rerun those with
this table's method before adding them, or add them marked "old method".
