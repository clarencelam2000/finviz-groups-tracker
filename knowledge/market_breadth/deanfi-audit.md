# DeanFinancials/deanfi-data `advance-decline/` audit (2026-12-21)

Sources: full-history partial clone `/tmp/deanfi_audit/full` (deanfi-data, 8,694 commits), collector repo
`/tmp/deanfi_audit/collectors` (deanfi-collectors, depth 50), current files `/tmp/deanfi_dl/repo/advance-decline`.
Scripts (read-only on downloads, run with `python3 -I`): `/tmp/deanfi_audit_scripts/{extract,intraday,revisions,rev2,cov,qa,heads}.py`.
Outputs: `intraday_snapshots.csv` (4,845 rows), `historical_last_rows.csv` (last row of each *_historical file per version), `snapshots.pkl` (all 22,916 parsed blob versions, 560 MB, reusable).

## 1. Git history

- First commit touching `advance-decline/`: `ebd03d2` 2025-11-17 18:21 -07:00 ("Initial commit"); first data commit `5f39b07` 2025-11-18 14:23 UTC. Last: 2026-12-18 22:07 UTC.
- 4,849 commits touch the folder (daily_breadth / ad_line / ma / highs_lows each changed in 4,846; volume_metrics added 2026-02-09, 3,537).
- Message types: "update market data (15-min)" 2,351 (2025-11-25 → now), "(10-min)" 2,328 (to 2026-08-26), "update market breadth" 100 (Nov 18–24 2025), "update closing market data" 66 (since 2026-09-01), 1 manual fix (`aebe9d5`, 2026-09-22, "recover September 21 … inputs", rewrote all 5 files).
- Cadence (in-session snapshots, 9:30–16:00 ET, data.date = ET run date): 267 trading days covered, 3,342 snapshots; median spacing 15 min (p75 32, p90 64, max 183). Per day: Dec 2025 ≈19, **Feb–Aug 2026 only ≈6/day (median 6, GitHub cron drops)**, **Sep 2026 → now median 26/day** (76 days, 1,684/1,689 snapshots with ≥495 stocks priced). Plus post-close reads on 259 days and pre-open runs (8:00–9:30 ET, show the prior session).

### Intraday archive: YES
`daily_breadth.json` history = a timestamped intraday archive (one row per distinct `metadata.generated_at`) → `intraday_snapshots.csv`
(columns: generated_at, gen_et, date, advances, declines, unchanged, total_stocks, adv_pct, pct_above_20/50/200, near_high, near_low, up_vol_pct, total_volume, n_excluded, universe_n). Range 2025-11-17 → 2026-12-18, 271 distinct data dates.
- Holidays: runs continue and repeat the prior session's data (Thanksgiving, Christmas, MLK, Presidents, Good Friday, Memorial, Juneteenth, Jul 3, Labor Day) – filter on `date == gen_et_date`.
- Last 3–4pm snapshot vs post-close read (since Sep 2026, n=70): |Δ%>50MA| median 0.40pp, p90 1.34pp; |Δadv%| median 1.1pp.
- **Caveat:** until Aug 2026 the snapshot disagreed with the historical file's last row in the *same commit* (ma50 mismatch in ~100% of commits Jan–Aug, >1pp in most; e.g. Apr 2026 150/150 >1pp). Since Sep 2026: 17 mismatches in 2,381 commits. So treat pre-Sep-2026 intraday values as a different (inconsistent) computation.

## 2. Collector definitions (deanfi-collectors, read only)

- **Universe** `shared/spx_universe.py:324-389` `fetch_spx_tickers()`: today's Wikipedia "List of S&P 500 companies" table (WIKI_URL L26), `.`→`-`; fallbacks Schwab CSV (rows whose Index contains "S&P 500", L175-240), GitHub datasets CSV (L27, L366-384), hardcoded list. **Current members applied to all history = survivorship bias.** `deduplicate_tickers` (L94-134) only merges identical bases, so GOOG/GOOGL, FOX/FOXA, NWS/NWSA are all counted (503 names). Metadata universe was 501/502 in Dec 2025–Feb 2026 snapshots.
- **Prices**: yfinance `period="2y"` (`config.yml:15`), `auto_adjust=True` (split+dividend adjusted OHLC; `fetch_daily_breadth.py:57-60`, `fetch_ma_percentage_historical.py:68`, `shared/cache_manager.py:449-478`). CI runs with `--cache-dir` (`.github/workflows/market-data-intraday.yml:104-109`, `market-data-close.yml:142-147`): incremental merges of last 5/10 days onto a cached frame, full re-download when >168 h or adjustments change (`cache_manager.py:244-300, 526-548`). So the frame length drifts (ad file 499–636 rows across versions).
- **Intraday**: yfinance's last row during the session is today's partial bar; every metric treats it as "close" (`fetch_daily_breadth.py:146-152`). Pre-open runs show the prior session.
- **Advances/declines** `fetch_daily_breadth.py:146-163`: latest Close − previous Close, both finite & >0; unchanged = exactly 0. Historical `fetch_ad_line_historical.py:91-115`: `pct_change(fill_method=None)`, counts >0 / <0 (no unchanged), first row dropped.
- **A/D line** `fetch_ad_line_historical.py:100-103`: `cumsum` of net advances **anchored at 0 at the start of whatever window the run downloaded** → the level for a fixed date shifts by thousands between versions (max range 11,044). Use `net_advances` and re-cumulate yourself. `cumulative_ad_line` in daily_breadth (`fetch_daily_breadth.py:92-125, 235-241`) never appeared in any of 4,848 versions (file lookup path doesn't exist in CI).
- **MA %** `fetch_ma_percentage_historical.py:94-127`: SMA (`rolling(period).mean()`, L107) of adjusted Close, lengths 20/50/200 (`config.yml:20-23`); above = latest close > SMA (strict); denominator = tickers with a non-null close that day (L116); a ticker with too little history has NaN SMA → counted as "not above" but stays in denominator. History starts at the frame's 200th row (L99), hence ~303 rows. Daily version same rule, `fetch_daily_breadth.py:192-213` (denominator `len(latest_close.dropna())`).
- **Near 52w high/low** `fetch_highs_lows_historical.py:100-131`, daily `fetch_daily_breadth.py:175-188`: close ÷ max(intraday **High**) over last 252 rows (incl. today) ≥ 0.99; close ÷ min(intraday **Low**) ≤ 1.01 (`config.yml:26-27`). History starts at row 200; first ~52 rows use a 201–251-row window, not a full year (L115). Not "new highs": a stock can be "near" for weeks.
- **Volume** `fetch_volume_metrics_historical.py:104-159`: sum of day volume of up / down / all valid names, `--sessions 60` in CI.
- **Rebuild**: every run recomputes all files from scratch from the cached frame with today's members; nothing appended. Statistics blocks recomputed too.

## 3. Revisions of past rows (all versions, "settled" = generated ≥16:30 ET on/after the date)

| field | dates | ever changed | |final − first close read| median / p90 / max | >2pp |
|---|---|---|---|---|
| % > 20MA | 574 | 573 | 0.49 / 1.30 / 50.6 | 4% |
| % > 50MA | 574 | 573 | 0.65 / 1.59 / 54.4 | 5% (live dates since 2026-04: 9%) |
| % > 200MA | 574 | 573 | 0.89 / 4.12 / 80.2 | 17% (since 2026-04: 32%) |
| near-high % | 573 | 427 | mean 0.21 / p90 0.44 / 5.96 | – |
| near-low % | 573 | 312 | mean 0.14 / p90 0.40 / 2.39 | – |
| advances | 772 | 771 | mean 5.6 / p90 8 / 404 | – |
| up-vol % | 277 | 221 | mean 1.37 / p90 2.45 / 58.1 | – |

Causes seen: membership changes (±1 name = 0.2pp), denominator 499–503 drifting with missing quotes, bad first reads fixed later, and **two diverging price caches**: 2026-09-09 → 2026-11-18 the intraday runs used a cache that only grew (rows 388→438) and gave e.g. %>50MA for 2026-06-01 = 50.30 (253/503), while close runs gave 52.99–53.49 (266–268/501-502); the published history flip-flopped twice a day for ~10 weeks. Fixed after 2026-11-18. Big single-date revisions (first read → now, %>50MA): 2026-07-28 17.5→71.9, 2026-06-18 100→56.8, 2025-12-15 25.8→62.0, 2026-08-13 38.8→68.9, 2026-09-24 4.8→26.3. Implication: the published history is not point-in-time; build our own archive from the close read each day.

## 4. Current-file quality (as of 2026-12-18)

- Dates vs SPY trading dates: no gaps, no duplicates, no weekend/holiday rows, sorted, in all 4 history files (ad 501 rows 2024-12-19→2026-12-18; ma 303 from 2025-10-07; hl 302 from 2025-10-08; vm 60 from 2026-09-25).
- ad: `net_advances == adv − dec` and `ad_line == cumsum(net)` exact. adv+dec 492–503 (unchanged + names not yet listed in early dates). No `unchanged` column in history.
- ma/hl: implied denominators 499–504 (hl has 504 on 15 days > 503 universe: rounding of pct or count from a different denominator — minor).
- daily_breadth equals the last row of each history file exactly (date, adv/dec, MA %, highs/lows, volume).
- Statistics blocks reproduce from the data (ad current/MA20/changes/min/max; ma min/max/avg/20d change; hl ratio = high/low counts in 256/256, 46 null when no lows).
- Plausibility: daily adv% vs SPY return corr 0.66 (2025 0.68, 2026 0.61; no ±1-day shift); 6 days with SPY move >1% against breadth (e.g. 2025-01-27). Largest 1-day moves: %>20MA −28pp on 2026-12-10 (SPY −2.9%, 29/474), +21.6 on 2026-04-08 (SPY +2.6%) – consistent with tape.
- Lows of record in window: %>20MA 13.0 (2026-03-20), %>50MA 20.0 (2026-03-27), 21.3 (2026-09-30); %>200MA min 42.0.
- volume: `excluded_tickers` only VYLR (5 days).

### Defects in the archive (intraday file)
- 1,008 snapshots priced <500 names, 358 <490, 26 <450, 9 <100 (e.g. 2026-06-19 runs on 1 stock → 100% above all MAs; 2026-09-21 20:11 0 stocks; 2026-12-01 09:30 48 stocks). Mostly Nov 2025–Mar 2026 (50–60% of snapshots <500); since Apr 2026 ~1%. Filter `total_stocks >= 495`.
- 2026-09-24 09:30: 439 names but %>50MA 5.24 (bad); 2026-11-19 21:25 post-close 32/400 on 433 names.
- 9.6% of snapshots have adv+dec+unchanged < total_stocks (missing prior close).

## 5. Other deanfi-data folders (heads only)

- **implied-volatility**: ATM IV snapshots for VIX options, SPY/QQQ/IWM/DIA, 11 SPDR sectors; 15-min, 4,865 commits since 2025-11-17 → git history is an intraday IV archive. Worth a later look (vol regime).
- **major-indexes**: US indices, sectors, growth/value, intl, bonds, commodities; snapshot + 252-day history with SMA/RSI/MACD/BB; 15-min. Duplicates what we get from Yahoo.
- **meanreversion**: SPY/QQQ/IWM price vs 20/50/200 SMA and MA spreads (z-scores), ~1 MB histories; 15-min since 2025-11-24. Minor (index-level extension).
- **etf-fund-flows**: ETFIQ daily creations/redemptions, 250 daily rows (2025-12-19→2026-12-17), weekly/monthly, per-fund barometer (SPY, QQQ, IWM, RSP…). Possible sentiment/flow input; later look.
- **economy-breadth** (+ consumer-credit, housing-affordability): FRED series (rates, 10y–2y spread, M2, CPI, labor). Macro, not breadth despite the name.
- **supportresistence**: daily floor/Fibonacci pivots + SMAs for 4 index ETFs since 2025-12-20. Low value.
- **options-whales / stock-whales**: Alpaca large options trades and dark-pool prints for S&P 500, 5-session window; daily/hourly since 2025-12-17. Sentiment, unverified quality.
- **analyst-trends, earnings-calendar, earnings-surprises, sp500growth, sp100growth**: Finnhub/SEC fundamentals per S&P stock; earnings calendar ±30 days could feed earnings dates.
- **daily-news, dailycombined**: news/catalyst ranking and a combined market snapshot of all the above. No timing value.
