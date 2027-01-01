# Finviz Groups Tracker

Daily tracker for Finviz sector and industry group performance. Scrapes the Finviz Groups page using Playwright (headless Chromium), stores raw performance snapshots in append-only CSVs, computes rank and delta artifacts for trend analysis, and generates nightly AI market briefings via Gemini.

## What it does

- Fetches sector and industry performance data from Finviz daily (weekdays at 22:00 UTC via GitHub Actions)
- Stores raw snapshots in `data/sectors/snapshots.csv` and `data/industries/snapshots.csv`
- Computes rankings, rank changes over configurable trading-day lookback windows (default: 5/10/20/50 sessions), and a suite of momentum scores
- Generates a nightly AI analysis (market briefing, rotation phase signal, sector watchlist) via Gemini and commits it to `data/ai/YYYY-MM-DD.json`
- Logs every workflow run with field-level detail to `data/ai_run_log.jsonl` and `data/fetch_log.csv`
- Exports to SQLite and Parquet via `scripts/export_db.py`
- Provides a Streamlit dashboard for local browsing and visualization

## What makes this different

Finviz shows you today's numbers. This project tracks how those numbers *change*
and how *consistent* the strength is — a daily derived layer that's the real
moat. Every metric is documented in
[`knowledge/moaty-metrics.md`](knowledge/moaty-metrics.md).

- **Momentum score** — broad strength across 6 timeframes (week → YTD) at once (0–100%).
- **Momentum confirmed** — `momentum_score × rank_agreement`: broad strength gated by cross-timeframe consistency. High only when the trend is corroborated across 1/3/6-month.
- **Momentum weighted** — two weighted variants: `momentum_weighted_mid` (heavier on 1mo/3mo trend) and `momentum_weighted_fast` (heavier on week) for different rotation detection speeds.
- **Momentum acceleration** — `momentum_accel`: change in `momentum_score` over the past 10 sessions. Positive = broad momentum is building.
- **Regime signal** — `regime_short_long`: short-horizon percentile minus long-horizon percentile (~[-1,1]). Positive = emerging leader (strong recently, weaker long-term); negative = fading.
- **Rank trend slope** — `rank_trend_slope`: least-squares slope of `rank_ytd` over the trailing 10 sessions. Positive = rank is improving.
- **Rank trajectory** — `rank_*_delta_Nd`: how many spots a group moved up/down over 5/10/20/50 trading sessions. Spots rotation before the headline numbers do.
- **Rank agreement** — how tightly the 1-, 3-, and 6-month rankings cluster:
  high means a confirmed trend, not a one-week pop.
- **Sustained Strength** — top-N across 1, 3, AND 6 months simultaneously.
- **Rank Floor** — the worst a group's ranking has dropped to across 1/3/6
  months: a conservative conviction read.
- **All Green / breadth** — positive across the major timeframes at a glance.

The PWA Lookup tab surfaces these for any ticker's sector/industry — answering
"is this stock's group a tailwind or a headwind?" See
[`planning/lookup-tab-improvements.md`](planning/lookup-tab-improvements.md).

## How to run locally

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Collect a snapshot

```bash
python scripts/collect.py
```

This fetches current sector and industry data from Finviz and appends it to the snapshot CSVs. The script is idempotent — running it multiple times on the same day overwrites rather than duplicates (last-write-wins).

### 3. Compute deltas

```bash
python scripts/compute_deltas.py
```

Reads the snapshot CSVs and appends rank/delta rows to the deltas CSVs.

### 4. Generate AI analysis (optional)

AI analysis can run on either **Vertex AI** (preferred for scale) or **Gemini AI Studio** (free tier). See **CLAUDE.md** § "AI generation auth (Vertex AI)" for detailed setup instructions including local development and CI authentication.

**Vertex AI (via Workload Identity Federation — GCP + GitHub):**
Requires GCP project setup and three repo secrets. See CLAUDE.md for full instructions.

**Gemini AI Studio (free tier fallback):**
```bash
GEMINI_API_KEY=your_key python scripts/generate_ai.py
```

Calls Gemini to produce a daily briefing, rotation phase signal, and sector watchlist. Output is written to `data/ai/YYYY-MM-DD.json`. Exits silently (graceful skip) if no API key is set.

**Smart skip:** By default, `generate_ai.py` checks whether today's date appears in the delta CSVs before making any API calls. If `compute_deltas.py` hasn't run yet for today (e.g. a mid-day re-run), it exits 0 without consuming API quota.

**Force regeneration:** Use `--force-ai` to bypass the skip check:

```bash
python scripts/generate_ai.py --force-ai
```

Or set the `FORCE_AI=1` environment variable. The GitHub Actions manual trigger (`workflow_dispatch`) also exposes a **Force AI regeneration** checkbox.

### 5. Launch the dashboard

```bash
streamlit run dashboard/app.py
```

### 6. Export to SQLite / Parquet (optional)

```bash
python scripts/export_db.py
```

Outputs are written to `./exports/` (not committed to Git).

## Data structure

```
data/
  sectors/
    snapshots.csv      # raw daily snapshots, one row per (date, sector)
    deltas.csv         # computed ranks and deltas, one row per (date, sector)
  industries/
    snapshots.csv      # same structure, for industries
    deltas.csv
  benchmark/
    snapshots.csv      # benchmark ETFs (SPY/QQQ/IWM): one row per (date, ticker); 7 parsed perf_* + full quote-page field set (price, SMAs, 52W range, RSI, beta, volume, …)
  ai/
    YYYY-MM-DD.json    # nightly AI analysis output (one file per trading day)
  fetch_log.csv        # workflow run history: outcome, row counts, AI status
  ai_run_log.jsonl     # structured per-run AI generation log (append-only)
```

### Snapshot columns

`date, collected_at, group_type, name, stocks, market_cap, pe, fwd_pe, perf_day, perf_week, perf_month, perf_quarter, perf_half, perf_year, perf_ytd, avg_volume, rel_volume, change`

### Benchmark snapshot columns

`data/benchmark/snapshots.csv` holds one row per `(date, ticker)` for each ETF in `BENCH_TICKERS` (SPY, QQQ, IWM; SPY-only before 2026-09-28): the 10 base columns (`date, collected_at, ticker, perf_day, perf_week, perf_month, perf_quarter, perf_half, perf_year, perf_ytd`) followed by the full quote-page field set — `price, prev_close, high, low, sma20, sma50, sma200, dist_52w_high, dist_52w_low, range_52w, rsi_14, beta, atr, volatility, volume, avg_volume, rel_volume, market_cap, pe, fwd_pe, target_price, recom, short_ratio, short_float, inst_own, inst_trans, shs_outstand, shs_float, dividend, dividend_ttm, dividend_est, payout, income, sales, optionable, shortable, index, employees`. See `CLAUDE.md` § `benchmark/snapshots.csv columns` for semantics. Rows before 2026-09-20 leave the new columns blank (unrecoverable — Finviz has no historical quote endpoint).

### Delta columns

Schema is generated by `scripts/delta_config.py` (`delta_columns()`) — the single source of truth. All consumers (`compute_deltas.py`, `export_db.py`, `dashboard/app.py`) import from there.

`date, name, rank_day, rank_week, rank_month, rank_quarter, rank_half, rank_year, rank_ytd`, then for each window W in `5/10/20/50` trading sessions: `rank_week_delta_Wd, rank_month_delta_Wd, rank_ytd_delta_Wd, perf_week_delta_Wd, perf_month_delta_Wd, perf_ytd_delta_Wd`, then the momentum columns: `momentum_score, momentum_confirmed, momentum_weighted_mid, momentum_weighted_fast, momentum_accel, regime_short_long, rank_trend_slope, rank_agreement`.

> **Note (YTD-RESET, 2026-12-12):** Finviz's YTD restarts on the first session of January. `rank_ytd_delta_Wd` / `perf_ytd_delta_Wd` are left blank when the W-session lookback date is in an earlier calendar year, and `rank_trend_slope` uses only this year's sessions (blank until 2 exist). Week/month deltas are unaffected. Without this, the first January session's YTD rank changes would be ~12x their usual size (median 49 places vs 4 on 2026-12-11 data), i.e. noise. `compute_deltas.YTD_DELTA_METRICS`.

> **Note on `export_db.py`:** `load_csv` does not validate that the live CSV contains all expected columns — columns absent from a pre-migration CSV are silently missing until `compute_deltas.py` has been re-run for those dates.

### fetch_log.csv columns

`timestamp, run_date, trigger, run_id, outcome, sectors_rows, industries_rows, step_failed, ai_outcome, ai_fields_missing`

- `ai_outcome`: `complete` / `partial` / `skipped` / `no_key` / `no_data` / `failed`
- `ai_fields_missing`: comma-separated list of fields that errored or had no snapshot data

### AI output JSON structure

```json
{
  "date": "2026-06-11",
  "generated_at": "2026-06-11T22:05:00Z",
  "model": "gemini-2.5-flash",
  "sectors": {
    "briefing": "...",
    "rotation_phase": { "label": "Defensive", "reasoning": "..." },
    "watchlist": [ { "name": "...", "thesis": "..." } ]
  },
  "industries": {
    "briefing": "..."
  }
}
```

## Cloudflare Worker API

The ticker lookup feature uses a Cloudflare Worker (`worker/`) as a shared backend. It's live at:

```
https://finviz-ticker-lookup.salmonbaby8.workers.dev
```

### Endpoints

- **`GET /health`** — Health check. Returns `{"status": "ok"}`.
- **`GET /lookup?t=TICKER`** — Look up a single ticker symbol. Returns the company's Finviz sector and industry classification with confidence score and company details. Uses KV cache (30-day TTL). Example: `/lookup?t=AAPL` → `{finviz_sector: "Technology", finviz_industry: "Consumer Electronics", confidence: 0.95, ...}`.
- **`GET /stats`** — Daily FMP API call counter. Returns `{date: "YYYY-MM-DD", fmp_calls_today: <count>}`. Useful for monitoring free-tier quota usage.
- **`DELETE /cache?t=TICKER`** — Manual cache bust for a single ticker. Deletes the cached profile from KV. Use when taxonomy updates are deployed.

The Worker is called by both the PWA (Lookup tab in `docs/index.html`) and the Streamlit dashboard (Tab 8, "Ticker Lookup").

---

## Mobile app (iPhone)

A lightweight Progressive Web App lives at `docs/` and is served via GitHub Pages at:

```
https://clarencelam2000.github.io/finviz-groups-tracker/
```

No server required — it fetches the latest CSVs directly from GitHub on every load.

**To install on iPhone:**
1. Open the URL in **Safari** (not Chrome)
2. Tap Share → **Add to Home Screen**
3. Launches full-screen, no browser chrome

### Tab guide

**Today** — All sectors or industries as color-coded cards, sorted by Week % by default. Use the sort dropdown to switch between Week / YTD / Month / Qtr / 6-Month / 1-Year / Day. Each card shows the group's 6-Month rank badge (rank 1 = strongest 6-month performer), its name, and two secondary metrics. A small arrow (↑/↓) shows the 5-session YTD rank delta, and a slope glyph (↑↑/↑/~/↓/↓↓) beside it shows the 10-session least-squares trend of the YTD rank — more reliable than a single-window diff. Tap any card to expand it: shows Quarter / 6-Month / 1-Year %, P/E, stock count, and market cap. Once 20 sessions of history exist (~July 10), a "vs 20d ago" row also appears showing how much the weekly and YTD % have changed. Below the cards, a Pipeline section shows the last 5 workflow run outcomes including AI generation status (◆ green = complete, amber = partial, grey = skipped).

**Movers** — The biggest rank climbers and fallers over 5 / 10 / 20 / 50 trading sessions. A "data accumulating" placeholder is shown until enough history exists (5-session deltas arrive after the 6th trading day). Each row shows how many ranking spots the group gained or lost. Green left border = gainer, red = loser.

**Momentum** — Two sub-views selectable via a toggle at the top:
- **Momentum view** (default) — Composite breadth leaderboard sorted by `momentum_score`. Shows which groups are consistently strong across 6 timeframes (week → YTD) at once. Includes a mini progress bar and an acceleration badge (▲▲ building / ▼▼ fading) once 10 sessions of history exist (~June 23). Works from day one.
- **Rotation view** — Groups ranked by `regime_short_long`: how much recent short-term strength (week + month) is outpacing or lagging long-term strength (3-month + 6-month + year). Split into three sections: 🌱 Emerging (rotating in), → Established (balanced), 📉 Fading (rotating out). Each card shows the 0-centered regime bar, short vs. long % context, and momentum score. Works from day one.

**Strength** — Two sub-views: Sustained Strength (top-N across all three medium-term timeframes: month / quarter / half-year simultaneously, sorted by `momentum_confirmed` = `momentum_score × rank_agreement`, rewarding groups that are both strong and consistent) and All Green (all perf timeframes positive, shown as an emoji dot matrix). Each Sustained card shows "Confirmed X% · Agree X%" so you can see the raw conviction level at a glance.

**AI** — Nightly AI analysis from Gemini: rotation phase classification (Early / Mid / Late Cycle / Defensive), top-3 sector watchlist with thesis, and a 3-paragraph market briefing for both sectors and industries. Requires `GEMINI_API_KEY` in GitHub Actions secrets to generate. The dashboard reads pre-committed JSON — no LLM calls at runtime.

**Refresh button (top-right)** — Clears the in-memory cache and re-fetches all CSV data from GitHub. Use this after the daily Actions run (~22:00 UTC / 6pm ET) to see the latest data. The app does not auto-refresh.

---

## Ranking and scoring methodology

### How ranks are computed

Every day, each group (sector or industry) is ranked from **1 (best)** to **N (worst)** independently for each of 7 performance metrics: `perf_day`, `perf_week`, `perf_month`, `perf_quarter`, `perf_half`, `perf_year`, `perf_ytd`. Rank 1 = highest % gain that day. Groups with missing data are placed at the bottom. Ties share the lowest rank among them (min method). Ranks are computed fresh from the raw CSV data — never scraped from Finviz.

### How rank deltas work

Lookback windows are defined in `scripts/delta_config.py` (`LOOKBACK_WINDOWS`, default `[5, 10, 20, 50]`) and measured in **trading sessions**, not calendar days. `find_trading_date_back()` counts back by position in the sorted list of actual trading days — so weekends and holidays are skipped automatically, not approximated.

```
rank_delta = rank_on_prior_trading_date - rank_today
```

A **positive delta means improvement** — e.g., was rank 18 five sessions ago, now rank 12 → delta = +6. Negative = fell in the ranking. Delta columns remain NaN until enough sessions of history exist (e.g., 50-session deltas need 50+ trading days).

**Perf deltas** use the opposite arithmetic: `perf_delta = today_perf - prior_perf`. Positive means the raw % improved over the window. The sign directions differ because rank 1 = best (lower = better) while higher % = better performance.

### Momentum score (0.0 – 1.0)

The momentum score is a composite breadth metric that answers: *how strong is this group across all timeframes simultaneously?*

For each of the 7 performance metrics, the group's rank is converted to a percentile:

```
percentile = (n - rank) / (n - 1)
```

where `n` = number of groups with non-null data. This gives 1.0 for rank 1 (best) and 0.0 for rank n (worst). The momentum score is the average of all 7 percentiles.

A score of **0.87** means the group is in roughly the 87th percentile on average across all timeframes. A score of **0.24** means it's near the bottom across the board. All-NaN columns (e.g. `perf_day` when only one day of data exists) are excluded from the average.

### rank_agreement (0.0 – 1.0)

Measures how consistently the medium-term timeframes (month, quarter, half-year) agree on a group's standing. Computed as `1 - (std of percentile ranks / max_possible_std)`. A score of 1.0 means all three timeframes rank the group identically; 0.0 means maximum disagreement. Requires all three columns to be non-null.

---

## Feature inventory: what the app computes

Full list, one row per value with where it lives and when it is known:
**[`knowledge/app-feature-inventory.md`](knowledge/app-feature-inventory.md)** (generated from source 2026-12-06; regenerate when columns change).

| Family | What you get | Known at |
|---|---|---|
| Group rotation | Ranks per timeframe, rank change over 5/10/20/50 sessions, momentum score / confirmed / accel / regime, RS vs SPY per timeframe, RS breadth, RS slope, RS new high, RS cross | Pick-day close |
| Selector buckets | Why a group made the list (leaders, emerging, rotation, RS new high, all-green, acceleration, sustained strength, freshness fill) plus the `grp_*` group facts on every pick | Pick-day close |
| Stock trend facts | SMA20/50/200 distance, ATR extension, tight range, ATRP streak, Power of 3 / Pre-Power of 3, Coiled / Overhead chips, 21EMA reclaim | Pick-day close (some at render) |
| Focus score | Group + tightness + quietness, with extension / liquidity / earnings / overhead / burst haircuts; top 100 = the Morning list | Pick-day close |
| Ariel match | Opt-in gates (liquidity, trend, volatility) | Pick-day close |
| Morning / pre-close reads | Status vs trigger and stop, ATRs from the low of day, reclaim reference, opening range | 10:05 / 15:30 ET |
| Finviz fundamentals | ~85 columns per pick: ownership, float, short interest, earnings date, growth, valuation, analyst target | Pick-day close |
| Positions engine | First stop, stop to entry at +3R, ATR-level trims, MA exits on a close (private) | During the trade |
| AI note and agent feed | Daily Gemini read of the deltas; versioned public signal summary | After the EOD run |
| Research-only | R-study features (close location, 20-day return, extension, gap, streak, days to earnings, MA bunching, in-trade day-1 facts) | Varies; not in the app |

## Configurable parameters

All pipeline parameters live in `scripts/delta_config.py`. Edit that file to change behavior — every consumer (`compute_deltas.py`, `export_db.py`, `dashboard/app.py`) derives its schema from there.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `LOOKBACK_WINDOWS` | `[5, 10, 20, 50]` | Trading-session lookback windows for rank/perf deltas. Edit to add/remove windows — column names update automatically everywhere. |
| `LOOKBACK_BASIS` | `"trading"` | Label only: records that `LOOKBACK_WINDOWS` counts trading sessions, not calendar days. No code reads it, so changing it changes nothing; the session counting lives in `find_trading_date_back()`. |
| `RANK_DELTA_METRICS` | `["rank_week", "rank_month", "rank_ytd"]` | Which rank metrics get a per-window delta column. |
| `PERF_DELTA_METRICS` | `["perf_week", "perf_month", "perf_ytd"]` | Which perf metrics get a per-window delta column. |
| `ACCEL_WINDOW` | `10` | Sessions lookback for `momentum_accel` (change in `momentum_score`). Best kept equal to a value already in `LOOKBACK_WINDOWS` (currently `LOOKBACK_WINDOWS[1]`) to avoid an extra `compute_ranks` pass. |
| `SLOPE_WINDOW` | `10` | Sessions window for `rank_trend_slope` least-squares fit. |
| `WEIGHTS_MID` / `WEIGHTS_FAST` | see file | Per-metric weights for `momentum_weighted_mid` / `_fast`. |
| `REGIME_SHORT` / `REGIME_LONG` | wk+month / 3mo+6mo+year | Buckets for the `regime_short_long` signal. Day was excluded (too volatile); `perf_ytd` excluded from long (double-counts `perf_year`). |
| `RS_SLOPE_COL` | `"rs_month"` | Canonical RS spread used for the `rs_slope` least-squares fit. `rs_month` chosen as the most informative mid-frequency RS signal. |
| `RS_AGREEMENT_COLS` | `["rs_month", "rs_quarter", "rs_half"]` | RS spread columns used to compute `rs_agreement`. Mirrors `rank_agreement` inputs for consistency. |
| `RS_REGIME_SHORT` / `RS_REGIME_LONG` | wk+month / qtr+half+year | Buckets for `rs_regime_short_long` (RS analog of `regime_short_long`). |
| `BENCH_TICKERS` | `["SPY","QQQ","IWM"]` | ETFs whose Finviz quote page `collect.py` scrapes into `data/benchmark/snapshots.csv` (one row per date per ticker, ~5–10s each). Add a ticker to start collecting it; history starts from that run. |
| `RS_BENCHMARK_TICKER` | `"SPY"` | The benchmark row RS (`rs_*`) and picks alpha are measured against. Must be in `BENCH_TICKERS`. Changing it changes the meaning of every `rs_*` value going forward (history is not recomputed). |
| `RS_BEAT_TIMEFRAMES` | `["day","week","month","quarter","half","year","ytd"]` | Timeframe suffixes that get a `beats_benchmark_X` boolean column. Changing this adds or removes columns from the delta schema; auto-migrated by `ensure_deltas_csv()`. |
| `EXPECTED_ROWS` (`scripts/pipeline_checks.py`) | sector 10–12, industry 130–160 | REPO-GUARDS-4: rows per date `collect.py` and `compute_deltas.py` accept before writing; outside the band the run fails and nothing is written. Real data is 11 / 143–144. Widen it only for a real Finviz taxonomy change. |

### Industry breadth (`scripts/theme_breadth.py`, THEME-BREADTH)

Daily % of each Finviz industry's largest stocks above their 10-day SMA and 21-day EMA →
`data/themes/breadth.csv` (`date, basket_type, basket, pct_above_10sma, pct_above_21ema, n`,
upsert on `(date, basket_type, basket)`) + derived `breadth_recent.json` for the PWA. Members
in `industry_members.json`; theme baskets (`basket_type` `theme`) in `theme_members.json` → `breadth_recent_theme.json`. One run refreshes at most one member file from Finviz. Workflow `theme_breadth.yml` (after Daily Picks succeeds + manual).
Backfilled history uses today's members for past dates (survivorship) — not point-in-time.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `MEMBER_MIN_CAP_M` / `MEMBER_TOP_N` | `1000` / `40` | Basket rule: members worth ≥ $1B ($ millions), at most the 40 largest. Owner-approved 2026-12-10. |
| `MEMBERS_MAX_AGE_DAYS` | `7` | Refetch members from the Finviz screener when the file is older than this. |
| `FINVIZ_DELAY_S` / `FINVIZ_429_BACKOFF_S` / `FINVIZ_MAX_FAILED_INDUSTRIES` | `1.5` / `(30, 90)` / `10` | Screener politeness pause, waits after an HTTP 429, and how many failed industries count as "blocked" (old member file kept, `::warning::`). |
| `SPARK_BATCH` / `SPARK_RANGE_DAILY` / `SPARK_RANGE_BACKFILL` | `20` / `6mo` / `2y` | Yahoo batch close fetch: symbols per request and history pulled per run. |
| `SETTLED_ET` | `16:15` | A bar dated today is used only after this ET time (before it, Yahoo's last bar is intraday). |
| `SMA_WINDOW` / `EMA_SPAN` | `10` / `21` | The two averages. EMA is `ewm(span=21, adjust=False)`. |
| `EMA_WARMUP_BARS` | `63` | Sessions after the first close before a row is written (EMA seed weight ≈ 0.25%). |
| `MIN_NAMES` | `8` | Fewest names with a valid 21 EMA for an industry/session row to be written. |
| `WRITE_SESSIONS` | `5` | A daily run rewrites this many recent sessions (fills a missed day). |
| `THEME_MAX_SHARED` / `THEME_HOME_N` / `THEME_SUBTHEMES_JSON` | `3` / `2` / `data/themes/theme_subthemes.json` | Themes (THEME-BREADTH-THEMES; THEME-HOME 2026-12-18): a stock in at most `THEME_MAX_SHARED` Finviz themes counts in all of them; a stock in more counts only in its `THEME_HOME_N` home themes, the ones most of its Finviz sub-themes (lists in `THEME_SUBTHEMES_JSON`, refreshed a slice per daily run since THEME-HOME-REFRESH) map to, ties → the smaller theme. A stock with no sub-theme vote falls back to the old rule (left out). Raw lists are kept in `theme_members.json`; the rule is applied at compute time (`theme_baskets()`), so changing it needs only a `--backfill`. |
| `SUBTHEME_REQUESTS_PER_RUN` / `SUBTHEME_MAX_AGE_DAYS` / `SUBTHEME_MAX_PAGES` | `90` / `7` / `3` | THEME-HOME-REFRESH (2026-12-20, `scripts/theme_breadth.py` `refresh_subthemes()`): each daily run that fetched no member file refreshes the Finviz sub-theme lists that are missing or older than `SUBTHEME_MAX_AGE_DAYS`, oldest first, using at most `SUBTHEME_REQUESTS_PER_RUN` screener pages (~268 one-page lists, so a full pass takes 3 runs; Finviz answered HTTP 429 near ~300 requests a day). `theme_subthemes.json` keeps each list's date in `dates`. A list loads at most `SUBTHEME_MAX_PAGES` pages. A blocked run, or more than `FINVIZ_MAX_FAILED_INDUSTRIES` failures, keeps the old file. |
| `BREADTH_KEEP_N_SHARE` | `0.9` | Theme breadth daily run (BREADTH-NULL-LAST, 2026-12-18): a rewritten row whose `n` is below this share of the stored row's `n` keeps the stored row (`keep_fuller_rows`, `::warning::`). Stops a thin Yahoo read (null last spark closes) from overwriting a full day. `--backfill` skips it, and so does a basket type whose member file was refreshed in the same run (a real shrink). Null last closes are first filled from `fulldayPrice`. |
| `THEME_MAX_PAGES` | `10` | Themes: most screener pages (20 rows each) read per theme. Stops early on a short page or a page with no new tickers. |
| `RECENT_SESSIONS` | `130` | Sessions kept in `breadth_recent.json`. |

### Theme radar (`scripts/theme_radar.py`, THEME-RADAR)

Daily counts per Finviz industry and theme (same members as breadth) for the theme scans top
swing traders describe. Writes the DERIVED `data/themes/radar_recent.json` and the small `radar_waves.json` (burst counts only, for the Today line; RADAR-TODAY-SIZE) (rebuilt each run,
step in `theme_breadth.yml`). Study on our data: `knowledge/theme-radar-study-2026-12.md`
(`scripts/analyze_theme_radar.py`, research only).

| Parameter | Default | Controls |
|-----------|---------|----------|
| `BURST_PCT` / `BURST_SESSIONS` / `BURST_EMA_SPAN` | `4.0` / `3` / `21` | Burst ("fast scan"): close ≥ 4% above the close 3 sessions back and above its 21 EMA. |
| `LIQUID_DOLLAR_VOL_M` / `DOLLAR_VOL_WINDOW` | `100` / `20` | Burst liquidity floor: average close × volume ≥ $100M/day over 20 sessions. |
| `LEAD_FAST_SPAN` / `LEAD_SLOW_SPAN` | `50` / `150` | Leading (above both EMAs) / Lagging (below both) / Mediocre (rest), Martin Luk's lists. |
| `BONDE_PCT` / `BONDE_SESSIONS` | `15.0` / `10` | Names up ≥ 15% over 10 sessions (Pradeep Bonde's scan). |
| `VOL_SURGE_X` / `VOL_AVG_WINDOW` | `2.0` / `50` | Volume surge: volume ≥ 2× the prior 50-session average on an up close (Oliver Kell's clue). |
| `RADAR_SESSIONS` | `130` | Sessions of counts written for the PWA. |
| `ETF_GROUPS` / `ETF_TRACKS_N` | ~250 tickers in 6 kinds / `3` | `scripts/basket_etfs.py`: the hand-kept candidates by kind (market, sector, industry, commodity, country; `ETF_UNIVERSE`/`ETF_KIND` derive from it; the ETF board's filter pills use the kinds), and the baskets kept per ETF (`tracks`, best r first; Lookup on an ETF). Widened 2026-12-15 (BASKET-ETF-UNIVERSE) after measuring better fits (e.g. REM for mortgage REITs, r .98). Ties at 2 decimals go to the more-traded ETF. |
| `ETF_BOARD_SESSIONS` / `BOARD_EMA_SPAN` / `BOARD_EMA_MIN_BARS` / `BOARD_SMA_SPANS` / `BOARD_HIGH_SESSIONS` | `84` / `21` / `63` / `(50, 200)` / `252` | ETF board (ETF-BOARD) → `data/themes/etf_board.json`: closes kept per ETF (63-session return + 20-session rank change + 1), the EMA and SMAs behind the above/below flags (flag null with fewer closes), and the 52-week closing-high window. |
| `BOARD_RS_MIN_BARS` | `200` | ETF board RS line (RS-LINE-ETF, `basket_etfs.rs_facts()`, board schema 2): ETF close ÷ SPY close; `rsl` = % below the line's `BOARD_HIGH_SESSIONS` high (0 = at a high), `rse` = line above its EMA(`BOARD_EMA_SPAN`). Both null with fewer line values, so "1-year high" means most of a year. PWA: `RS` label, ● RS high (blue = before price, `etfRsState()`), Sort → RS high. |
| `ETF_UNIVERSE` / `ETF_CORR_SESSIONS` / `ETF_MIN_OVERLAP` / `ETF_TOP_N` / `ETF_MIN_DOLLAR_VOL_M` / `ETF_RANGE` / `MARKET_ETF` | from `ETF_GROUPS` / `60` / `50` / `3` / `5.0` / `1y` / `SPY` | `scripts/basket_etfs.py` (BASKET-ETF): candidate ETFs (hand-kept; unknown or thin ones drop out), sessions of daily moves correlated with each radar basket's `idx`, overlap needed, ETFs kept per basket, liquidity floor ($M/day), Yahoo range, and the market ETF whose r is stored per basket. Output `data/themes/basket_etfs.json` (derived). |
| `TT_SMA_FAST` / `TT_SMA_MID` / `TT_SMA_SLOW` / `TT_SMA200_RISING` / `TT_YEAR` | `50` / `150` / `200` / `21` / `252` | Minervini trend template (LEADERS, radar schema 4): the three SMAs, how many sessions back the 200-day must be lower ("rising for a month"; he prefers 4–5 months), and the 52-week high/low window (closing prices). |
| `TT_ABOVE_LOW_PCT` / `TT_NEAR_HIGH_PCT` / `TT_MIN_RS` | `30.0` / `25.0` / `70` | Trend template: close ≥ 30% above the 52-week low, within 25% of the 52-week high, RS rating ≥ 70. All 8 criteria → `tt` = 8 and the stock counts in its basket's `tt` series. |
| `RS_WINDOWS` / `RS_WEIGHTS` | `(63,126,189,252)` / `(2,1,1,1)` | RS rating: weighted 12-month return (latest quarter double), ranked 1–99 against every stock the radar prices that day (~2,300 $1B+ names, not the whole market). |
| `RS_BENCH_SYMBOL` | `"SPY"` | RS line (RS-LINE-RADAR, radar schema 5, `rs_line_flags()`): each stock's close ÷ this symbol's close, fetched once per run apart from the members (never ranked or listed). Name field `rsl` = % below the line's `TT_YEAR`-session high (0 = at a high); counts `rsl`, `rslp` (at a high while the close isn't at its 52-week closing high: "before price"); `radar_waves.json` `rsl_names` {high, lead}. If it fails to load, the RS line fields are null for that run. |
| `LEVEL_ATR_PERIOD` / `LEVEL_ADR_SESSIONS` / `LEVEL_EMA_FAST` / `LEVEL_SMA_MID` / `LEVEL_SMA_SHORT` / `LEVEL_SMA_LONG` / `LEVEL_EMA_MIN_BARS` / `LEVEL_NR_SESSIONS` / `LEVEL_SIG_DIGITS` | `14` / `20` / `9` / `50` / `10` / `200` / `63` / `7` / `5` | Per-name levels (SCREEN-LEVELS, radar schema 6, `level_facts()`): name fields `c` (close), `atr` (Wilder ATR(14) in $, same formula as `price_history.atr_wilder`), `adr` (ADR% = mean of high/low − 1 over 20 sessions, ×100), `e9` / `e21` (9- and 21-day EMA of closes; 21 = `BURST_EMA_SPAN`), `s50` / `s10` / `s200` (50-, 10- and 200-day SMA), `dh` (sessions since the highest close of the last 252), `ins` (inside day), `nr7` (narrowest high−low of the last 7 sessions), `stk` (1 when 10 SMA > 21 EMA > 50 SMA > 200 SMA). EMAs stay null under 63 closes (seed not settled). The PWA's free-form extension filters (Picks, Morning, Leaders) measure the price against these in ATR or %. $ values keep 5 significant digits. Null while a name has too few bars. |
| `MOM_SMA_SESSIONS` / `MOM_RANK_MIN_DOLLAR_VOL_M` / `MOM_RANK_NEAR_HIGH_PCT` / `MOM_WAVES_MAX_RANK` | `40` / `15.0` / `20.0` / `50` | `scripts/theme_radar.py` MOM40 (STOCKBEE-MOMRANK, radar schema 7): name field `m40` = close ÷ its 40-day SMA, `m40r` = its rank among names with $15M+/day, within 20% of the 52-week closing high and above the 50-day SMA (the Top RS pre-filter; keep equal to `TOP_RS_MIN_DOLLAR_VOL_M` / `TOP_RS_NEAR_HIGH_PCT`); `radar_waves.json` `m40_ranks` keeps ranks 1..50. Study: `knowledge/stockbee-momentum-rank-2026-12.md`. |
| `RL_LEG_MIN` / `RL_REST_MIN` / `RL_SPIKE_MAX` / `RL_QUIET_MAX` / `RL_RS_RANK_MAX` / `RL_EXT_MAX_ATR` / `RL_STOP_MAX_ATR` | `1.9` / `3` / `0.6` / `0.8` / `20` / `4.0` / `1.0` | `scripts/theme_radar.py` RESTED-LEG (radar schema 8, `rested`): the rested-leg label (40-session high ÷ low, sessions since the 10-session high, biggest day ÷ the 40-session log move), quiet = 5 ÷ prior 15-session volume, the Top RS set and gate, the tested stop cap. Values are the study's (ledger rows 111/122/126, `knowledge/rested-leg-robustness-2026-12.md`); changing them changes what was tested. Triggered rows → `data/themes/rested_signals.csv` (`RL_SIGNALS_CSV`). |
| `RL_GONE_SESSIONS` | `5` | `scripts/theme_radar.py` RESTED-GONE: sessions a name that left the rested-leg list stays in `rested.gone`, with the reads that fail at the latest close (Lookup / Today say why). |
| `LH_RS_MIN` / `LH_LIQ_DV_M` / `LH_LIQ_PRICE` / `LH_HIGH_SESSIONS` / `LH_WITHIN` / `LH_DEPTH` | `90` / `20` / `5` / `252` / `126` / `0.15` | `scripts/leader_health.py` LEADER-HEALTH (radar schema 9, `leader_health`, run by `theme_radar.py`): a break = a liquid name at an RS 90+ 252-session closing high that, within 126 sessions, closes 15% under its highest close since. The study's definitions (`knowledge/leader-greens-2026-12.md` option 1; parity with all 4,989 study breaks: `scripts/leader_greens/parity_live.py`); changing one changes what was tested. |
| `LH_G1_S200_PCT` / `LH_G2_RET_PCT` / `LH_G3_VOL_X` / `LH_G4_PEER_RS` / `LH_PEER_MIN` | `10` / `30` / `2.0` / `75` / `3` | `scripts/leader_health.py`: the four green flags at the break close (close over the 200SMA, 126-session return, break-day volume ÷ 50-day average, industry peers' median RS); red = 4 − green; heavy = volume ≥ 2×. The quant-2 tops study's thresholds. |
| `LH_RETEST_CLOSES` / `LH_RETEST_PCT` / `LH_UNDER50_RUN` | `5` / `1.0` / `10` | `scripts/leader_health.py`: the tops study's later signs, read from the break day on: failed 50-day retest (5+ closes under, then a high within 1% of the 50SMA and a close under it), 10 closes in a row under it. |
| `LH_ENTRY_SESSIONS` / `LH_STOP_ATR` / `LH_TRACK_SESSIONS` / `LH_GONE_SESSIONS` / `LH_LIVE_FROM` / `LH_CATCHUP` | `40` / `0.1` / `126` / `5` / `2026-12-21` / `3` | `scripts/leader_health.py`: the tested entry (first U&R of the prior-day low within 40 sessions, filled at it, stop 0.1 ATR under that day's low, exit a close under the 50SMA); listed until a close over the old peak or 126 sessions, then in `gone` 5 sessions; breaks from `LH_LIVE_FROM` (the first session after the backtest's last bar, 2026-12-18) and their entries → `data/themes/leader_health_signals.csv` (`LH_SIGNALS_CSV`, append-only; header and one row per kind, break date, ticker checked by `validate_data.py`), scored nightly into `leader_health.live` (rates beside the backtest only over breaks with the full 120 / 250 sessions behind them: `n_full` / `hit_full`, `f_full` / `final_full`). A break or tested fill is logged only within `LH_CATCHUP` sessions of the night's last session (a missed night is caught up; a break that only appears later because the bars changed is not); the first run, with no log file yet, catches up every break since `LH_LIVE_FROM` once. |
| `LH_SCORE_S200_FAR_PCT` / `LH_SCORE_PEER_RS` / `LH_SCORE_RS_WEAK` / `LH_SCORE_POINTS` / `LH_SCORE_MIN`, `LH_SCORE_MAX` | `10.0` / `75` / `80` / `(1, 1, 1, -1, -1)` / `-2`, `3` | `scripts/leader_health.py` the leader-health score (LH, ours): +1 close ≥ 10% over the 200SMA, +1 industry peers' median RS ≥ 75, +1 close over the 50SMA, −1 close under the 200SMA, −1 RS under 80; read at the break (`sb`), tonight (`sc`) and the close before the tested fill (`se`); logged as `lh_break` / `lh_entry`. The score study's thresholds (`scripts/leader_greens/score/`, `knowledge/leader_greens/lh_score_card_table.json`; parity on all 384,052 study rows: `scripts/leader_greens/parity_score.py`): change one and rerun the study and `LEADER_HEALTH_SCORE`. |
| `EM_CUT_RS` / `EM_CUT_VOL63` / `EM_CUT_OFF_LOW` / `EM_CUT_RSL_DD` / `EM_CUT_RS_RISE` / `EM_CUT_PEERS90` / `EM_FLAG_POINTS` / `EM_WATCH_POINTS` / `EM_LIQ_DV` / `EM_RS_LO`, `EM_RS_HI` / `EM_FRESH` / `EM_MODEL_JSON` | `70` / `2.4889` / `60.9194` / `-19.7211` / `36` / `3` / `5` / `4` / `$20M` / `40`, `89` / `63` / `knowledge/leader_greens/edges/emergence_model.json` | `scripts/leader_edges.py` LEADER-EDGES early emergence (radar schema 10, `emergence`): one point each for RS ≥ 70, 63-session stdev of daily log returns ≥ 2.49%, ≥ 60.9% over the 252-session closing low, RS line ≤ −19.7% under its 252-session high, RS minus its 63-session low ≥ 36, 3+ industry peers at RS 90; universe liquid, RS 40–89, not RS 90 in 63 sessions; 5+ = the list, 4 = the watch tier. The study's cuts (fit on 2018–25 by `scripts/leader_greens/edges/edge1_emergence.py`; a test checks they equal the json); change one and rerun the study. |
| `LIVE_FROM` / `CATCHUP` / `SLIP_ATR` / `STOP_ATR` / `MAX_HOLD`, `APP_HOLD` / `SMALL_N` / `BAND` / `WINDOWS` / `LOST_AFTER` / `MAP_BOXES` / `LHG_MIN` / `EM_POINTS` / `EXT_MAX_ATR` / `GAP_NEAR_ATR` (2: the gap edge's near / far tag; keep equal to the app's `GAP_TESTED.atr`) / `TRADES_KEPT` | `2026-12-24` / `3` / `0.02` / `0.1` / `250`, `120` / `30` / `(10, 90)` / 14 lengths, 1–500 / `10` / #1 & RS top 10 with SPY or in between, #1 & RS 11–30 with SPY / `3` / `5` / `4.0` / `150` | `scripts/edge_board.py` EDGE-BOARD (Today → Live edges): first live signal date; sessions a dated signal can be logged late (or back to the last board); slippage and stop buffer; longest hold per study; trades before the live record is judged; the "usually" percentiles; the record lengths the replay measures; sessions without a bar before a stock is settled; the RS Top 30 boxes listed; green flags and points needed; ATR over the 50-day cap; live trades kept in the board file. Per-edge entry, stop and exit: `EDGES`. Why: `knowledge/edge-board-2026-12.md`. |
| `ZONE_LOW` / `ZONE_HIGH` / `NEAR_ATR` / `EXT_MAX` / `ETF_MAX` / `CORR_SESSIONS` / `WORST_SESSIONS` / `ETFS` | `4` / `15` / `2` / `4` / `7` / `60` / `60` / 30 ETFs | `scripts/gap_checks.py` (GAP-CHECKS): the gap trade's three evening-before checks: QQQ % below its 52-week closing high, ATRs over the 50-day (and the furthest tested), % its closest ETF is over its own 50-day, sessions of moves used to find that ETF, sessions looked back for "climbing out". They are the study's cut-offs: change them only with a rerun of `scripts/analyze_gap_filters.py` (`ZONE`, `NEAR`, `ETF_MAX`; same doc) and `GAP_CHECKS_TESTED` in the app; a test holds them together |
| `FRESH_SESSIONS` / `LOAD_TIMEOUT_MS` | `5` / `60000` | `scripts/signals_night.py` (SIGNAL-NEAR-ALERT): a stock on the same edge within this many sessions isn't "new" again (lower = more pushes from stocks that flicker over a limit); how long the app may take to load in the headless browser. |
| `SIGNAL_NAMES_MAX` / `SIGNAL_BODY_MAX` / `SIGNAL_MAX_ITEMS` / `SIGNAL_STALE_MIN` | `4` / `1500` / `1000` / `570` | `worker-positions/src/signalPush.js`: stocks spelled out in the evening push; most bytes of its text; most rows accepted in one post; minutes past midnight ET from which last evening's list is ignored. |
| `MARKET_ID` / `MARKET_TITLE_MAX` / `MARKET_BODY_MAX` | `market` / `90` / `400` | `worker-positions/src/marketPush.js`: the marker id of market-wide pushes and the longest text accepted. Two closes in a row (`zone_switched()` in `scripts/signals_night.py`) is the rule for a zone switch: about 12 a year. |
| `ALERTS_OFF_KEY` / `ALERTS_SEEN_KEY` | `fvt_alerts_off_v1` / `fvt_alerts_seen_v1` | `docs/index.html`, stored on the device: alerts turned off here by hand; the last day this device renewed its sign-up. |
| `CALM_ATR_PCT` / `TREND_BACK` | `4` / `{21: 5, 50: 10, 200: 20}` | `scripts/gap_checks.py` (GAP-WIDTH / GAP-TREND): ATR as % of price at or under which a stock is "calm"; sessions each Nasdaq average's direction is read over. Both are the tested values (`knowledge/gap-trend-width-2026-12.md`); the app's copy is `GAP_TREND_TESTED`, and tests keep them equal. Change only with the study |
| `GAP_TODAY_MIN` (`docs/index.html`) | `2` | Fewest of the three gap checks a stock must meet to be on Today's gap trade card. |
| `MIN_GROWTH` / `MAX_NEW_SHARES` / `LEAD_RS` / `MAX_POINTS` / `STRONG` / `STALE_DAYS` / `YEAR` | `25` / `10` / `90` / `3` / `(0.7, 0.9)` / `200` / `252` | `scripts/growth_list.py` GROWTH-LIST (Today → Sales growers; ours): sales growth % needed in both of the last two quarters; share count growth % (basic shares) it must stay under, and from which it is flagged for new shares; RS from which a grower is leading; most early-emergence points of a quiet one (4+ is on the Early leaders card); the industry 200-day trend ranks that count as strong: only an RS 90+ grower there gets a price; days before a report is too old; sessions a logged name is followed |
| `REQUESTS_A_SECOND` / `WORKERS` / `GIVE_UP_AFTER` / `MAX_FAILED_SHARE` / `QUARTER_ENDS_BACK` / `MIN_YEAR_AGO_SALES` / `SHARE_FALL_BREAK` / `STOP_AFTER_S` | `5` / `4` / `5` / `0.1` / `4` / `1e6` / `-40` / `360` | `scripts/sec_growth.py` (SEC filings → `growth_facts.json`): request rate (SEC allows 10); parallel requests; tries each; failed share above which the old file stays; quarter ends checked each night; least year-ago sales; a bigger yearly fall in shares is a data break; seconds after which it saves what it has and leaves the rest for the next night. `SEC_CONTACT_EMAIL` (environment, `--refresh-companies` only): set your own contact email |
| `FL_DEPTH` / `FL_LOOK` / `FL_LEAD_PRE` / `FL_RS_LEADER` / `FL_RS_LOST` / `FL_RS_TRIG` / `FL_RECENT` / `FL_ARMED_MAX` | `0.35` / `252` / `126` / `90` / `50` / `80` / `10` / `40` | `scripts/leader_edges.py` ex-leader comebacks (`fallen`): an ex-leader (a liquid RS 90+ session at a 252-session closing high within 126 sessions before the peak) that fell 35%+ and had RS under 50 since, on its first close back over the 200SMA or RS cross up through 80 since the low; triggers from the last 10 sessions are listed, and the 40 armed names nearest their 200-day. The study's rule (`fallen_leader_rules.py`; parity `scripts/leader_greens/edges/parity_edges.py`). `FL_RECENT` / `FL_ARMED_MAX` are display windows (ours). |
| `GS_SLOPE_N` / `GS_SMA` / `GS_MIN_MEMBERS` / `GS_TOP`, `GS_STRONG`, `GS_WEAK` / `GS_OUT` / `GS_TOP3_MIN` / `GS_TAKEOFF_RECENT` | `21` / `200` / `5` / `0.9`, `0.7`, `0.2` / `63` / `4` / `10` | `scripts/leader_edges.py` group 200-day slope rank (`group_slope`, radar_recent.json only): the slope of each group's basket index 200-day SMA over 21 sessions, ranked within its kind; a take-off = rank ≥ 0.9 after 63 sessions under it (industries), its top 3 liquid members by RS. The study's rule (`group_slope_rules.py`, `edge3_groups.py`). |
| `RC_OWN_CORR` / `RC_OWN_SESSIONS` / `RC_OWN_SKIP` | `0.2` / `60` / drug industries | `scripts/theme_radar.py` OWN-MOVES-MARK: Top RS list stocks whose daily moves correlate less than this with SPY's over this many sessions get the Picks "Moves on its own" chip, except in the skipped industries (they did the opposite) and over `RL_EXT_MAX_ATR`. The chip quotes a backtest of exactly these: change one, rerun `knowledge/spy-linked-study-2026-12.md` and update `OWN_MOVES_HISTORY`. |
| `RC_LIST_N` / `RC_LIST_SESSIONS` / `RC_MAX_UNDER` / `RC_MIN_INDUSTRY` / `RC_FIRST_TOP` | `30` / `25` / `10` / `5` / `10` | `scripts/theme_radar.py` RECLAIM-CARD: the Top RS list a stock must have been on (= `TOP_RS_SLOTS`), within how many evenings, the most closes under the 9/21EMA before the close back above, and the scored members an industry needs to have a #1, and how high on the list a #1 must also be for `first_top` (Picks "RS top 10"; RANK-VOLUME). The Today card quotes a backtest of exactly these: change one, rerun `knowledge/reclaim-study-2026-12.md` and update `RECLAIM_HISTORY`. |
| `BROKE_RS` / `BROKE_SESSIONS` / `TURN_SESSIONS` / `MIN_PX` / `MIN_DV_M` | `60` / `5` / `10` / `5` / `20` | Character change, nightly (`scripts/char_read.py`): RS rating and sessions for the broke-a-resisting-50-day list, sessions a "now support / resistance" stays listed, price and $M-a-day gates. `CROSS`, `TAG`, `AWAY`, `AWAY_EMA` (0.3, the 21EMA turn lists), `MIN_HELD`, `FAIL`, `FAIL_SHOW` there equal the PWA's `PC_CC_*` (a test checks). Changing the first two means rerunning the study and `edge_board_replay.py --only cc`. |
| `WEEK_MA` / `WEEK_RS` / `WEEK_RS_TOP` / `WEEK_MIN` / `WEEK_FAIL` / `WEEK_SESSIONS` / `WEEK_BOTH` | `30` / `75` / `90` / `60` / `8` / `5` / `10` | Back over the 30-week, nightly (`scripts/char_read.py` `back_over_30w`): the average in weeks, RS rating to be listed and for the best group, weekly bars needed, weeks within which a cross back is a failed break, sessions listed, and sessions before it in which a resisting 50-day break counts as "both". Changing one means rerunning `analyze_char_week.py back` and `edge_board_replay.py --only w30`. |
| `VD_SESSIONS` / `VD_ATR` / `VD_MIN_RS` / `VD_MIN_DV` / `VD_MIN_PRICE` / `VD_FEW` / `VD_MIN_NAMES` | `126` / `14` / `90` / `20e6` / `5` / `59` / `20` | `scripts/vars_days.py` VARS-DAYS: sessions counted, ATR length, the RS / 50-session $ volume / price a stock needs to be ranked, the count at or under which the app marks RS from a few big days (47%), fewest names to publish a ranking. All are the study's settings (`knowledge/vars-rs-2026-12.md`): change one and the app's tested numbers no longer describe it. |
| `CAP_MAX_AGE_DAYS` / `MARKET_CAPS_JSON` | `120` / `data/themes/market_caps.json` | SCREEN-MCAP (radar schema 12): Finviz market caps, read off the screener pages `scripts/theme_breadth.py` already loads (each stock about weekly, no extra requests) and moved to tonight's close by `scripts/theme_radar.py market_caps_now()` → name field `mc` ($M). A cap older than this many days is left out. Name field `vd` = VARS days for every stock (`vars_days.day_counts`). |
| `RC_WITH_CORR` / `RC_SIGN_SHARE` / `RC_SIGN_SESSIONS` / `RC_RISING_SESSIONS` | `0.5` / `0.4` / `130` / `5` | `scripts/theme_radar.py` STACKED-EDGES (`stack`): correlation with SPY from which a Top RS stock counts as moving with it; share of the list that turns the "leaders with the market" sign on; sessions of that share kept; how far back the 21EMA must be lower to count as rising. The app's R figures are a backtest of exactly these: change one, rerun `scripts/analyze_stacked_edges.py` and paste its `STACK_GRID` line. |
| `RECLAIM_WATCH_SHOWN` | `6` | `docs/index.html`: still-under names on the Today card before "Show all". Display only. |
| `MIN_BASKET_NAMES` | `3` | A basket is written only with this many priced names (a burst day needs 3). |
| `RANGE` / `FETCH_WORKERS` / `FETCH_RETRIES` / `MIN_SYMBOL_SHARE` | `2y` / `4` / `3` / `0.9` | Yahoo chart history per symbol (2y settles the 150 EMA), parallel requests, tries per symbol (a 404 is not retried), and the share that must load or both old radar files are kept and the step exits 1 (raised from 0.5: a thinner universe quietly lowers every count). |
| `MIN_REQUEST_GAP_S` / `REQUEST_JITTER_S` | `0.12` / `0.05` | RADAR-YAHOO: least seconds between any two request starts across all workers, plus random jitter. Caps the run at ~8 requests/s (~2,300 symbols in ≤ ~5 min). Lower only if Yahoo stays quiet. |
| `RATE_LIMIT_COOLDOWN_S` / `RATE_LIMIT_MAX_WAIT_S` / `RATE_LIMIT_ABORT` | `30` / `120` / `5` | On HTTP 429/403 every worker pauses (Yahoo's Retry-After if sent, capped at 120 s, else 30 s); after 5 such answers the run stops asking Yahoo, so it keeps yesterday's files rather than pushing on. |

Tail / R-multiple study (`scripts/analyze_radar_tails.py`, THEME-RADAR-TAILS, research only;
results in the study doc). Change a value and re-run; nothing in the app reads these.

| Parameter | Default | Controls |
|-----------|---------|----------|
| `MAX_HOLD` / `EXIT_EMA_SPAN` | `60` / `21` | A trade exits on the first close below the 21 EMA, or at the close after 60 sessions. |
| `STOP_ATR` / `ATR_PERIOD` | `1.0` / `14` | `atr` stop mode: stop = entry − 1 × ATR(14). `lod` mode (primary since 2026-12-14) = low of the entry session, unclamped. |
| `SLIPPAGE_ATR` | `0.02` | Cost per side in ATR (same as `analyze_r_expectancy.py`). |
| `TAIL_R` / `BIG_R` | `10` / `5` | Tail lines reported (share of trades at 10R+ / 5R+, and how many dates the 10R+ trades came from). |
| `TINY_STOP_ATR` | `0.25` | Stops tighter than this are counted (`tiny_pct`), not dropped. |
| `NEW_WAVE_SESSIONS` | `5` | "New wave" = a fresh burst day in the group within the last 5 sessions. |
| `RUN_MIN_GAIN` / `EARLY_SHARE` | `0.25` / `0.25` | Tail capture: a big run = basket beats the average basket by 25%+; "caught early" = scan fired from 20 sessions before the trough until a quarter of the run was done. |

Picks sources study (`scripts/analyze_picks_sources.py`, PICKS-SOURCES, research only; which stock
sets reach Picks, managed trades in R over 10 years; `--bars-cache` with a 10-year Yahoo cache, `--picks`
adds the real 2026 history; results in `knowledge/picks-sources-study-2026-12.md`):

| Constant | Default | What it controls |
|---|---|---|
| `WARMUP` | `280` | Sessions before the first scored entry (the template needs 253 + 21). |
| `MIN_DOLLAR_VOL_M` / `NEAR_HIGH_PCT` / `EXT_MAX_ATR` | `15` / `20` / `4` | The gate every set gets at the prior close: $M/day, % off the 52-week closing high, 0 < (close − SMA50)/ATR ≤ this. |
| `ROTATION_N` / `LEADERS_N` / `ALL_GREEN_N` | `14` / `7` / `4` | The selector-v6 proxy built from median-member basket returns (Finviz group data starts mid-2026). |
| `MIN_GROUP_NAMES` | `5` | Industries with fewer priced members are left out of the proxy. |
| `LEADER_RS` / `LEADER_CAP` | `80` / `20` | Leaders = trend template 8/8 and RS ≥ this; "top" sets take this many per day by RS. |
| `WEAK_TT_MAX` / `LOW_RS` | `5` / `50` | Trim-candidate sets: picks meeting at most this many template criteria / with RS under this. |

Three-stage study (`scripts/analyze_radar_stages.py`, THEME-RADAR-STAGES, research only; flags as
"where to look", then which stock and which setup; `--bars-cache` with a 10-year Yahoo cache):

| Constant | Default | What it controls |
|---|---|---|
| `WINDOW` | `20` | Sessions after a flag in which an entry counts as inside it (stage 1 and the flag tags). |
| `MAX_HOLD` | `120` | Longest hold in sessions. |
| `EXITS` | `ema10`, `ema21`, `sma50` | Each trade is scored on a close below each of these. |
| `SLIPPAGE_ATR` | `0.02` | Per side, in ATR; R is uncapped. |
| `MIN_DOLLAR_VOL_M` | `15` | Trade universe: 20-day average $ volume ($M/day); the article's low end for wide-stop names. |
| `FOLLOW_SESSIONS` | `20` | Follow-through: burst days in the group over the last N sessions (`gbursts20`). |
| `CUT_FEATURES` / `CUT_QUANTILES` | see the module / `0.2,0.4,0.6,0.8` | Feature cuts: each feature at the pool's quintiles, plus fixed bands (0–1 ATR above / up to 1 ATR under an MA, $15–50M, $50–200M, $1B+, #1 / top 3 in group, breadth on, SPY > 50 SMA, setup, follow-through). |
| `CUT_MIN_TRADES` / `CUT_MIN_DATES` / `CUT_MIN_YEAR_TRADES` | `2000` / `200` / `100` | Smallest rule that is ranked; a year counts in `years_beat` only with this many trades. |
| `NOISE_SHUFFLES` / `NOISE_PCTILE` / `CUT_TOP` | `10` / `95` / `30` | Noise line = 95th percentile of the best pair floor over 10 runs with R shuffled within each year; top 30 pairs kept. |
| `DV_TIERS` / `MA_BANDS` / `CONTRACT_BANDS` | `15,50,200,500,1000` / `-1,-0.5,0,0.5,1,2` / `0.6,0.8,1.0` | Stage-2 bins: $M/day, (close − MA)/ATR including under the MA, ATR(3)/ATR(14). |
| `R_LINES` / `BIG_R` / `OPP_R` | `1,2,3,5,10,20` / `5` / `3,5` | R curve lines; "share of gains from BIG_R+ trades"; stage-1 thresholds. |
| `SETUPS` / `FLAGS` | see the module | Setups: prior-day-high break, U&R of prior-day low / 10 EMA / 21 EMA / 50 SMA. Flags: fresh burst, burst day, 5+ surges, slow trigger, Bonde 3+. |

**`scripts/analyze_group_ev.py`** (GROUP-EV) and **`scripts/analyze_theme_baskets.py`** (THEME-HOME study), research only:

| Constant | Default | What it controls |
|---|---|---|
| `SLIP_RT_ATR` | `0.04` | Round-trip slippage in ATR already in the pickled R (2 × `SLIPPAGE_ATR`); used to turn R back into the move in ATR (`gain_atr = R × (stop_atr + SLIP_RT_ATR / 2)`). |
| `MIN_STOP_CHECK_ATR` | `0.1` | Stop width for the check run (`--min-stop-atr 0.1`). Below it slippage is 30%+ of risk. The main read keeps every stop (working agreement rule 7). |
| `STOP_BINS` | `0, 0.05, 0.1, 0.25, 0.5, 1, 99` | Stop-width bins (ATR) for summary §13. |
| `CORR_SESSIONS` / `CORR_HIGH` / `CORR_MIN_NAMES` | `504` / `0.9` / `5` | Theme-basket correlation read: sessions of daily returns, the "moves almost identically" line, smallest theme counted. |
| `RULES` | `raw, dedup, home3, home2, hybrid` | Theme basket rules compared (`rule_sets`). |

Probe-then-add position study (`scripts/analyze_radar_position.py`, THEME-RADAR-POSITION, research only):

| Constant | Default | What it controls |
|---|---|---|
| `PROBE_WINDOW` / `PROBE_SIZE` | `5` / `0.5` | The probe: first setup trigger within N sessions of the wave day, at this fraction of a full lot's risk. |
| `CUT_SESSION` / `FT_MIN` | `10` / `3` | At the close of session N, everything is sold unless the group has had FT_MIN burst days since the wave (wave day counted). |
| `ADD_WINDOW` / `ADD_SIZE` / `MAX_ADDS` | `30` / `1.0` / `2` | Adds: later triggers up to session N once follow-through is in, each its own stop. |
| `MAX_HOLD` / `EXITS` | `120` / `ema21`, `sma50` | Whole position sold on the first close below the trailing average or after N sessions. |
| `TRIGGER_PRIORITY` | U&R 21 EMA, 10 EMA, prior low, 50 SMA, PDH | Which setup wins when several fire the same day. |
| `VARIANTS` | single, probe_cut, probe_add, playbook, add_only | Pieces of the playbook switched on/off on the same waves; compare `r_per_unit`. |

Participation, follow-through and orderliness measures (`scripts/radar_measures.py` definitions, `scripts/analyze_radar_measures.py` study; THEME-RADAR-MEASURES, research only; definitions in `knowledge/theme-radar-study-2026-12.md` § Definitions):

| Constant | Default | What it controls |
|---|---|---|
| `CHOP_N` | `14` | Choppiness Index window. |
| `LINE_N` | `20` | Window of the least-squares trend line behind `line_slope` (speed, ATR/session) and `line_dev` (closes' scatter around it, ATR). |
| `BAR_N` | `20` | Window of the bar measures: `tr_cv`, `big_bar`, `gappiness`, `above10_share`, `ll_breaks`, `down_up_range`, `down_up_vol`. |
| `CROSS_N` | `40` | Window for counting 21 EMA crossings (`ema_cross40`). |
| `LL_LOOKBACK` | `5` | A support break = a low under the lowest low of the prior N sessions. |
| `PULLBACK_N` | `40` | Window for the deepest close below its running 20-session high (`pullback_atr`). |
| `ORDERLY_PARTS` / `ORDERLY_MIN_PARTS` | 9 measures / `7` | The composite `orderly` = mean of the parts' daily cross-sectional percentiles (equal weights, fixed before any result); a name needs this many parts that day. |
| `PART_CHG_N` | `10` | Participation change window (`p21_chg10`). |
| `RANK_CHG_NS` | `(5, 10)` | Rank-change windows (GROUP-DETAIL, 2026-12-18): `g_rank_chgN` = the group's rank by 20-session basket return N sessions ago minus now (positive = climbed). |
| `GROUP_RET_N` / `FLOW_N` | `20` / `20` | Basket return / RS window; up-volume share window. |
| `DVOL_SHORT` / `DVOL_LONG` | `10` / `50` | Group dollar-volume ratio windows. |
| `FT_THRESHOLDS` / `FT_FLAGS` | see the module | Follow-through gates (three thresholds each, to tell a plateau from a spike): burst days, basket return, basket vs SPY, participation change, participation level, up-volume share, stock up X ATR; flags: basket held its 21 EMA, stock made a new 20-day closing high. |
| `GROUP_MEASURES` / `ORDERLY_MEASURES` | see the study | Which measures the study tests. |
| `N_QUINT` / `P21_BANDS` | `5` / `30, 50, 70` | Quintiles for the cross-sectional reads; fixed participation bands for the level read. |
| `CUT_EXTREMES` / `OLD_KEY_FEATURES` | `0.2, 0.8` / x10s, x21, range5, rs20_gap, lin20, gbursts20 | The pair search uses only q20/q80 cuts of the new measures plus these earlier features (runtime). |

### Market breadth (`scripts/market_breadth_live.py`, `scripts/market_breadth.py`, MARKET-BREADTH)

Nasdaq-100 and S&P 500 breadth for the Today card, written each evening to the derived
`data/market/breadth.json` by `theme_breadth.yml` (today's members; study in
`knowledge/market-breadth-study-2026-12.md`). Member lists: `data/market/ndx_membership.csv`,
`data/market/sp500_membership.csv` (refreshed with `--refresh-members`; a failed refresh keeps them).

| Parameter | Default | What it controls |
|---|---|---|
| `MA_LENGTHS` | `(20, 50, 200)` | `market_breadth.py`: the simple averages in "% above"; a name with fewer closes counts as not above. |
| `HL_WINDOW` / `NEAR_HIGH_RATIO` / `NEAR_LOW_RATIO` | `252` / `0.99` / `1.01` | Near 52-week high/low (DeanFi's definitions: close vs the intraday high/low of the window). |
| `MCCLELLAN_FAST` / `MCCLELLAN_SLOW` / `ZWEIG_SPAN` | `19` / `39` / `10` | Standard McClellan oscillator and Zweig thrust EMAs (study only). |
| `BREADTH_SESSIONS` | `252` | Sessions written (history per member = `theme_radar.RANGE`, 2y). The first 200 sessions are a warm-up and are dropped (else they read 0% and look like a washout). |
| `WASHOUT_LEVEL` | `20` | % above the 50-day under which a session counts as a washout (the owner's number). Card: last one, sessions since, low. |
| `THRUST_FROM` / `THRUST_TO` / `THRUST_WITHIN` | `20` / `60` / `15` | Thrust: from under 20% to over 60% within 15 sessions (our definition). |
| `OVERHEAT_LEVEL` | `80` | % at/over which the card counts a run of sessions (study: late overheat). |
| `MIN_PRICED_SHARE` | `0.9` | Under this share of members priced the old file is kept and the step exits 1 (red, job continues). |
| `MARKET_SETTLED_ET` | `16:15` | A Yahoo bar dated today is dropped before this ET time. |
| `DEANFI_URL` | raw.githubusercontent.com DeanFi `daily_breadth.json` | Cross-check stored in the JSON (`deanfi`); the PWA reads the same file live. |

Research constants (`analyze_market_breadth.py`: `FWD_H`, `START`, `SLIPPAGE_ATR`, `STOP_LOOKBACK`,
`STOP_BUFFER_ATR`, `EXIT_EMA`, `MAX_HOLD`, `REARM_GAP`, `TOP_RS_N`, `STOCK_*`, `GATE_*`;
`analyze_market_breadth_gates.py`: `WASH_*`, `OVERHEAT_LEVELS`, `THRUST_*`, `QQQ_OFF_HIGH`,
`EPISODE_*`) are documented in each script's docstring.

### Agent feed (`scripts/build_signals.py`)

Publishes `data/api/manifest.json` + `data/api/latest_signals.json` — a small, versioned,
**public** JSON contract for external read-only agents so they never couple to the raw CSV
schemas. Regenerated at the end of `collect.yml` and `collect_picks.yml`. Nothing derived from
the private position book is ever written here.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `SCHEMA_VERSION` | `"2.3"` | major.minor contract version. 2.3 (2026-12-15): `themes` adds `basket_etfs` (ETF-BOARD; `etf_board` joins once its first file exists, SPRINT ETF-BOARD-FEED). 2.2 (2026-12-14): manifest gains `themes` (paths to the breadth and radar files, `THEMES_FILES`) and `themes_note` (THEME-RADAR-FEED). 2.1 (2026-12-11): manifest gains `notes`, plain-text caveats keyed like `history` (see `HISTORY_NOTES`). 2.0 (2026-12-06): manifest `history.picks_history` now names the monthly folder `data/picks/history/` and `history.picks_history_files` lists the month files (picks history split, #455); `latest_signals.json` shape unchanged. **Additive-only within a major**; bump the minor for additive fields, the major only for a breaking shape change. Consumers halt on a major bump. |
| `HISTORY_NOTES` | benchmark backfill note | Plain-text caveats published as manifest `notes`, keyed like `history` (e.g. which benchmark rows are Yahoo backfills with only `perf_*` filled). Facts only; edit when a history file gains a known gap or backfill. |
| `TOP_N` | `15` | Rows per top-N signal list (emerging leaders / movers / fading). Keeps the file KBs, not MBs. |
| `MOVERS_WINDOW` | `20` | Lookback (sessions) for the movers/fading `rank_ytd_delta_Nd` column. Must exist in `LOOKBACK_WINDOWS`. |
| `ATR_BANDS` | `{actionable_max: 4.0, trim_min: 8.0}` | ATR-extension band thresholds **published (not applied)** in the manifest so a consumer derives the band itself. Source of truth is the PWA `ATR_EXT_ACTIONABLE` / `ATR_EXT_TRIM` (`docs/CLAUDE.md`); keep in sync in the same PR. |
| `RS_NEW_HIGH_WINDOW` | `20` | Trading sessions looked back for `rs_new_high`. 20 ≈ 1 trading month — classic IBD RS-new-high window. Must be ≥ 2. |
| `RS_CROSS_WINDOW` | `5` | Trading sessions looked back for `rs_cross`. 5 ≈ 1 trading week — tight window to catch fresh rotations and filter noise. Must be ≥ 2. |

> **To change lookback windows:** edit `LOOKBACK_WINDOWS`, then re-run `compute_deltas.py --date <d>` for each existing date to populate the new columns. `ensure_deltas_csv()` auto-migrates the CSV header on the next run (old columns drop, new columns appear empty).

### Picks pipeline (`scripts/picks_config.py`)

Constants for the Stage-2 stock-picks selector and scraper (`scripts/collect_picks.py`).
Any change to a constant that feeds selection requires bumping `SELECTOR_VERSION` **and**
prepending an entry to `data/picks/selector_versions.json` (enforced by tests — see ADR-007).

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `PICKS_HISTORY_DIR` | `data/picks/history` | `scripts/picks_config.py`: folder holding the picks history, one CSV per month (`picks_YYYY-MM.csv`, pattern `picks_store.HISTORY_FILE_GLOB`). Split from the single `picks.csv` on 2026-12-06 to stay under GitHub's 50/100 MB file limits (#455). Read/write only through `scripts/picks_store.py`. Renaming the folder or pattern orphans existing files: move them in the same commit. |
| `SELECTOR_VERSION` | `"v8"` | Monotonic, immutable-once-published selector policy id stamped on every `picks.csv` row. Bump on any selection-logic/constant change. |
| `DAILY_GROUP_CAP` | `27` | Max **unique** groups scraped per day. A group qualifying in multiple buckets counts once toward this cap but is tagged once per bucket it naturally ranks in (attribution) — a lower-priority bucket backfills past its natural top-N with the next new candidate so dedup doesn't shrink its effective slot yield (v2). Raised 20 -> 27 (v3) to match the exact worst-case sum of all buckets' slots so a fully-packed day never truncates a bucket. Unchanged in v4: the rotation bucket's 10 slots were taken from leaders/accel/rs_new_high, so the sum is still 27 (10+6+1+4+1+1+4). |
| `ROTATION_SLOTS` | `14` | **v4 (2026-12-02), priority 1 — fills first; 10 → 13 in v5 (EMRG-17, emerging's slots folded in); 13 → 14 in v6 (rs_new_high's slot).** Top N groups by `regime_short_long` desc, no other floor. The only bucket that can pick a group turning up from a weak 6–12 month record. Chosen from `analyze_signals.py --compare` (99 dates): top-10 by regime +1.34pp vs the average group at 10 sessions, while every v3 bucket was negative. 0 disables it. |
| `LEADER_SS_SLOTS` | `6` | Leaders "core" slots ranked by sustained strength (lowest `rank_month+rank_quarter+rank_half`). 8 -> 11 (v3) -> 6 (v4, funds rotation). |
| `LEADER_MC_SLOTS` | `1` | Leaders "freshness" slots ranked by `momentum_confirmed` desc among groups not in the core. 2 -> 1 (v4). |
| `EMERGING_SLOTS` | `1` | Max emerging-bucket groups. 4 → 1 in v5 (EMRG-17): under v4 it only backfilled regime ranks ~11–14 behind an rs floor and lost to plain top-N by regime in both tapes. Kept at 1 so its tags keep flowing for evaluation. |
| `ACCEL_SLOTS` | `1` | Max accel-bucket groups. 3 -> 1 (v4, funds rotation). |
| `RS_NH_SLOTS` | `0` | Max rs_new_high-bucket groups. 3 -> 1 (v4) -> 0 (v6, 2026-12-06): negative vs the average group in all 4 `--compare` runs, never positive. 0 disables the bucket; the `rs_new_high` column is unchanged. |
| `ALL_GREEN_SLOTS` | `4` | Max all_green-bucket groups (v3, new). Lowest priority (6th as of v4) — fills last. |
| `ALL_GREEN_PERF_COLS` | `["perf_week","perf_month","perf_quarter","perf_half","perf_ytd"]` | Raw perf columns (from `snapshots.csv`, not `deltas.csv`) that must ALL be positive for a group to qualify for all_green. `select_groups()` requires the caller to have already merged these onto its input — `main()` does this from `snapshots.csv`; missing columns degrade to 0 all_green groups, not an error. |
| `TOP_RS_SLOTS` | `30` | **v9 (2026-12-17, TOP-RS-30): 30, was 20** (round 4: top 30 +0.46R vs top 20 +0.48R per position, `knowledge/rs-lab-round4-2026-12.md`). v7 (2026-12-16, PICKS-SOURCES): Stock-level `top_rs` bucket: the N highest radar RS ratings (`data/themes/radar_recent.json` `rs`), whatever their industry, scraped by ticker through the `wide` block. 10-year study: top 20 by the prior day's RS +0.25R per managed trade (50SMA exit) vs −0.04R for the gated universe (`knowledge/picks-sources-study-2026-12.md`). 0 disables it. |
| `PICK_LISTS` / `LEGACY_BUCKETS` | 9 lists / 6 buckets | `scripts/picks_config.py` (selector v10, PICKS-FROM-LISTS, owner yes 2026-12-29): the lists the nightly Picks are built from, in display order (Top 30 by RS first), and the old industry buckets, still collected but written to `picks_legacy_latest.csv`, which only Legacy → Old picks reads. Mirrored by `PICK_STOCK_LEVEL_BUCKETS` / `PICK_CAT_ORDER` in `docs/index.html` (tested). |
| `LIST_EARLY_POINTS` / `LIST_WON_HALF` / `LIST_WON_RS` / `LIST_WON_SESSIONS` / `LIST_HEALTH` | `5` / `0.5` / `70` / `(20, 119)` / `3` | Which radar names go on the Early leader, Won back half and Leader health +3 lists. Same rules as the switches in Themes → Leaders (`SCREEN_TESTED`); change both. |
| `LIST_PAGE_CAP` / `LIST_MIN_SHARE` | `15` / `0.8` | Finviz pages the list run may read (20 stocks each), and the share of the asked-for stocks that must come back, else nothing is written and last night's list stays. |
| `TOP_RS_MIN_DOLLAR_VOL_M` | `15.0` | top_rs pre-filter: radar `dv` (20-day average $ volume, $M/day) at least this. |
| `TOP_RS_NEAR_HIGH_PCT` | `20.0` | top_rs pre-filter: radar `h52` (% below the 52-week closing high) no deeper than this (the screener re-applies a20h on intraday highs). |
| `TOP_RS_SMA50_BIT` | `16` | top_rs pre-filter: close above SMA50, read from the radar `ttm` bitmask (criterion 5 → bit 4). |
| `STOCK_LEVEL_BUCKETS` | `("top_rs",)` | Buckets chosen per stock; `evaluate_picks.py` (group scoreboard) leaves them out. |
| `ANTIFLASH_PCTILE` | `0.40` | Anti-flash floor for accel/rs_new_high as a cross-sectional `momentum_score` percentile (top 40%). Invariant to formula rescaling. |
| `EMERGING_REGIME_FLOOR` | `0.15` | Emerging primary gate on `regime_short_long` (mirrors PWA `REGIME_THRESHOLD`). |
| `ACCEL_THRESHOLD` | `0.08` | Accel primary gate on `momentum_accel` (mirrors PWA `ACCEL_STRONG`). |
| `EMERGING_RS_FLOOR` / `ACCEL_RS_FLOOR` | `0.5` | `rs_score` floors on emerging / accel buckets (must be net-positive vs SPY). |
| `RS_NH_RS_FLOOR` | `0.6` | `rs_score` floor on rs_new_high (IBD "true leadership"). |
| `PAGE_SIZE` | `20` | Rows per Finviz screener page (`v=151`); used to walk `&r=`. |
| `PAGE_CAP` | `2` | Per-group hard page cap (40 names). Lowered from 15 after historical data showed only Biotechnology (a structurally oversized Finviz industry, ~100 names/day) ever exceeded 40 names. Screener sorts `-marketcap` desc, so the cap keeps the biggest/most-liquid names in an oversized group. |
| `GLOBAL_FETCH_CAP` | `50` | **Hard global daily page cap (VP-set).** Job scrapes in priority order (rotation first as of v4, then leaders) and stops at 50 pages. Revisit after live data. > **Known gap:** as of v3, `DAILY_GROUP_CAP` (27) x `PAGE_CAP` (2) = 54, which is 4 pages **over** this cap on a fully-packed day (owner decision 2026-08-24: raise `DAILY_GROUP_CAP` but not this one). On such a day the lowest-priority bucket reached (`all_green`) can be silently cut short by the page cap, not just its own slot cap. |
| `PAGE_DELAY_S` | `3` | Polite inter-fetch delay (s). `PICKS_PAGE_DELAY=0` to skip during debugging. |
| `TIGHT_RANGE_WINDOW` | `7` | Compression spine (B-2, `picks_config.py`): number of trailing **available** daily bars (incl. today) the `tight_range_7` fact is evaluated over — 1 when today's raw High−Low is the narrowest of them. picks.csv history is gappy per-ticker, so these are the last N sessions on file, not N guaranteed-consecutive days (the PWA labels it "last 7 bars", never "NR7"). A window, not a threshold — it selects which bars to compare, it doesn't gate a value. |
| `SPARK_WINDOW` | `10` | Max points in the `range_atr_spark` / `atr_spark` / `relvol_spark` sparklines (trailing available bars, oldest→newest). Shown values, no cutoff. |
| `SPARK_MIN_BARS` | `3` | Minimum available bars before a sparkline series is emitted at all; below this the column is blank (per-name graceful degradation). A too-short line reads as noise. |
| `CLOSE_SPARK_BARS` / `CLOSE_SPARK_MIN_BARS` | `6` / `4` | `scripts/price_history.py`: daily closes stored per ticker in picks.csv's `close_spark` column (Yahoo chart endpoint, `range=1y`, fetched at picks write time), and the minimum usable closes below which the cell is blank. The R2 burst rule needs 4. A series whose last bar isn't the picks date is stale and written blank. |
| `ATRP_ATR_PERIOD` / `ATRP_WARMUP_BARS` / `ATRP_AVG_WINDOW` | `14` / `42` / `50` | `scripts/price_history.py` (ATRP-REGIME): ATRP = Wilder ATR(14) ÷ close × 100 from the same 1-year Yahoo daily pull that feeds `close_spark` (`YAHOO_CHART_URL` is `range=1y` for this; still one request per ticker). The first 42 daily bars (~29 ATR values) are skipped as warmup; the streak is counted against the 50-session ATRP average (today included). Written each EOD picks run to the DERIVED `data/picks/atrp_latest.json` (overwritten, not a CSV column): `atrp`, `avg50`, `ratio`, `streak` (sessions running above the average; capped by history, ~159 max on a 1y pull) and `base_pre` (the 50-session average that ended the day before the streak began, i.e. the normal before this run). |
| `RMVP_JSON_NAME` | `rmvp_latest.json` | `scripts/price_history.py` (RMVP-PICKS, 2026-12-16): file under `data/picks/` holding each pick's live RMVP pivots (owner's locked spec, `scripts/rmvp.py`, constants `RMVP_*`), computed from the same 1y Yahoo pull as ATRP (`rmvp_read`), overwritten each EOD picks run. Per ticker: `p` level, `low` coil low, `pct`/`atr` distance from the close (+ = level above), `age`, `forming`, `ema21`, `stale`, `start`/`end`; `[]` = read, no live level; absent = no read. The PWA shows the nearest one as a Picks chip, card rows, a Focus levels column and a Morning row. Display only. |
| `OR_CHART_URL` | `range=1d&interval=30m` | `scripts/price_history.py` (OR-FLAG, issue #453): the 10:05 and 15:30 status reads pull today's 30-minute Yahoo bars and store the 09:30 bar's raw high/low as `or_high`/`or_low` in the session store. Missing candle (Yahoo miss, halted at the open, run before 10:00) → blank. Same politeness delay and circuit breaker as the 21EMA pull. |
| `EMA21_SPAN` / `EMA_MIN_BARS` / `EMA_CHART_URL` | `21` / `63` / `range=6mo&interval=1d` | `scripts/price_history.py` (ADR-015): the 21EMA reclaim reference on the 10:05 and 15:30 status reads, computed live from ~6 months of Yahoo daily closes as of yesterday's close. Below 63 closes the ticker gets no 21EMA reference that day (63 bars are within 0.02% of a 2-year EMA; a 1-month pull is ~1% off). Nothing is stored. |
| `ARCHIVE_INTERVAL` / `ARCHIVE_RANGE` / `ARCHIVE_UNIVERSE_SESSIONS` / `ARCHIVE_LOOKBACK_FILES` | `30m` / `1mo` / `15` / `8` | `scripts/archive_bars.py` (ADR-015): weekly 30-minute bar archive to the `bars` branch. Fetches a month per run (Yahoo keeps 30m bars ~60 days, so a missed week is recovered); archives tickers in picks over the last 15 sessions plus SPY/QQQ/IWM, so every pick gets at least 2 full weeks of bars after it was picked; reads the newest 8 weekly files to skip bars already saved. Raising the universe grows the archive (~45 MB/yr at 15). Both can be overridden per run (`--range`, `--universe-sessions`, 0 = every ticker ever in picks), also as inputs on a manual run of `archive_bars.yml`. |
| `INTERVALS` (`archive_bars.py`) | `30m`, `5m` | Bar sizes the weekly archive saves (`--interval`; the workflow runs both). Each entry sets bar minutes, the last session bar (15:30 / 15:55 ET) and the folder on `bars` (`30m/`, `5m/`). 5m added 2026-12-06 for the R study (~250 MB/yr vs ~45 for 30m); 5m was seeded back to 2026-09-11 from a local cache. 1m is not archived. |
| `ARCHIVE_BACKFILL_RANGE` / `ARCHIVE_BACKFILL_FALLBACK_RANGE` / `ARCHIVE_BACKFILL_UNIVERSE_SESSIONS` | `60d` / `59d` / `60` | `scripts/archive_bars.py`: the first run (empty archive) backfills everything Yahoo still keeps (60 days; a ticker refused at 60d is retried at 59d) for every ticker picked in the last 60 sessions (~1,350 tickers, ~16 MB once). Explicit `--range` / `--universe-sessions` override it. |
| `YAHOO_DELAY_S` / `YAHOO_TIMEOUT_S` / `YAHOO_MAX_CONSECUTIVE_FAILURES` | `0.2` / `10` / `5` | `scripts/price_history.py`: pause between ticker fetches (~40 s per ~200 tickers), per-request timeout, and the circuit breaker that stops fetching after this many failures in a row (Yahoo blocked/down). Never fatal: failures leave `close_spark` blank and the burst penalty off for those names. |
| `HEADER_MISSING_ABORT_FRAC` | `0.10` | Header-drift guard (`collect_picks.py`): if `Ticker` is missing from the scraped screener header, or more than this fraction of the config's 84 labels are missing, the run aborts **before** writing (parse untrustworthy). A smaller drift still writes the partial capture (affected columns blank) but exits 1 **after** the write so CI goes red and `screener_config.json` gets fixed before the next run. |
| `TICKER_DUP_RATE_MAX` | `0.25` | Ticker-corruption guard (`collect_picks.py`): aborts **before** writing if more than this fraction of scraped tickers have a duplicated leading character (e.g. `"HHSBC"`, `"CC"`) — the signature of the 2026-07-15 markup-corruption incident. Real baseline is ~1-4%. To change safely, re-measure the real baseline over a few weeks of clean runs first. |
| `TICKER_SHORT_RATE_MAX` | `0.30` | Single-char-ticker guard (`collect_picks.py`, issue #252): complements `TICKER_DUP_RATE_MAX` by aborting **before** writing if more than this fraction of scraped tickers are a single character — catches the 2026-07-16 corruption class (parser returning only the avatar's leading letter) that the pair-duplication check is blind to. Real baseline is ~1.3-1.4%. To change safely, re-measure the real baseline over a few weeks of clean runs first. |
| `PICKS_EARLIEST_ET` | `(16, 30)` | Session-settled guard (`collect_picks.py`, PICKS-SESSION-GUARD): an auto-dated run (no `--date`) never writes picks for the trading date it is running on before this ET time, whatever triggered it. Stops a late GitHub backstop or a manual midday dispatch from writing mid-session picks dated today, which would make the pre-close status run refuse. See `knowledge/investigations/preclose-missing-2026-12-02.md`. |
| `BACKSTOP_SETTLED_ET` | `(16, 30)` | `scripts/backstop_gate.py` (GH-CRON-DRIFT): `collect.yml`'s GitHub `schedule:` backstop only scrapes a trading day with no snapshot collected at/after this ET time, and never scrapes today before it. Cloudflare and manual runs are unaffected. Keep it ≤ 17:00, or the Cloudflare EOD snapshot looks unsettled and the backstop re-scrapes daily. |
| `READY_EOD` / `READY_PICKS` / `READY_THEMES` / `READY_MORNING` / `READY_PRECLOSE` | 20:00 / 21:00 / 22:00 / 11:30 / 16:30 ET | `scripts/check_freshness.py` (FRESHNESS): the ET time each store must hold today's session by (snapshots/deltas/SPY/feed; picks/ATRP/AI; breadth/radar/ETFs; 10:05 read; 15:30 read). Set from the latest landing Nov 1 – Dec 14 2026 plus a margin; replayed hourly over that period they flag only the 4 real gaps. Earlier = more false alarms on slow days; later = alerts come later. |
| `BARS_READY_BY` | Monday 08:00 ET | `scripts/check_freshness.py`: from then the `bars` archive must hold a session from the previous Mon–Fri week (the Saturday archive job has landed ~15 h late). `bars_scoreboard.py` separately refuses (exit 3, `--allow-stale` overrides) when the archive lacks the last completed week. |

> **Behavior note (not a constant) — empty-scrape guard:** if **no** selected group returns any
> rows (the signature of a Cloudflare block: HTTP 200 with an empty table), `collect_picks.py`
> aborts with `exit(1)` **before** writing, rather than letting the date's existing rows be evicted
> and silently wiping a same-day capture. The daily picks list is irreplaceable, so a blocked run
> is a loud no-op (CI red + debug-HTML artifact uploaded), not a destructive overwrite. Non-empty
> re-runs still follow last-write-wins per date.

### Session dimension (`scripts/session_config.py`)

Single source of truth for the "session" concept (WS2, ADR-011 Option C): `eod` is the
existing settled pipeline — the current files stay byte-identical, unchanged. `morning`
and `pre_close` are provisional sessions whose data will coexist in physically-separate,
session-keyed stores added later (not yet built).

| Session | Capture (ET) | Settled? | Notes |
|---------|--------------|----------|-------|
| `eod` | `17:00` | Yes | The existing settled pipeline; matches the `collect_eod` cron. |
| `morning` | `10:05` | No | Provisional (WS3, ADR-013); 10:05 ET leaves a full 30-min candle after the open so intraday High/Low are a real range. |
| `pre_close` | `15:30` | No | Provisional (WS3b, issue #268); last half-hour read, ~30 min before the close. **Not** the same as the existing settled `collect_preclose` backstop cron job, which stays at `15:50` and dispatches the unrelated #259 picks gate. |

`DEFAULT_SESSION` = `eod` — callers that don't yet think in terms of multiple sessions default here.

`WATCHLIST_TICK_SESSIONS` = `{morning}` — sessions whose writer decrements the personal
watchlist's TTL on a successful, non-dry-run write (WS5 §8b). `pre_close` is deliberately
excluded so a watch entry doesn't lose two "mornings remaining" for one calendar day; see
`scripts/collect_morning.py`'s `should_tick_watchlist()`.

### WS3 morning status (`scripts/collect_morning.py`)

First writer under the provisional-session store pattern (ADR-013). Pure status engine
lives in `scripts/pick_status.py`; see `scripts/CLAUDE.md` § WS3 morning status for the
full pipeline description.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `MORNING_FOCUS_TOP_N` | `100` | Issue #293 scrape-universe cap: the morning run scrapes only the Focus view's top-N tickers by `focus_score` (reconstructed via `replay_picks.replay(date, "focus")`), not the full picks list (75–375 names/day). Best-first, so a partial scrape keeps the strongest names. Raise/lower to trade coverage for request cost. |
| `MORNING_LIST_MAX` | `150` | `scripts/collect_morning.py`: the 10:05 / 3:30 reads take the Focus names first, then the rest of the Picks list, up to this many stocks (PICKS-FROM-LISTS). |
| `MORNING_FOCUS_SCORE_FLOOR` | `0.3` | Drop Focus candidates below this `focus_score` even when under the cap, so thin days self-trim instead of padding down to low-conviction setups. With N=100 the sample universe becomes min 22 / median 95 / max 100 names/day. |
| `MORNING_BATCH_SIZE` | `50` | Max tickers per `t=`-filtered screener URL fetch (URL-length safety). Each batch paginates internally with `&r=` like `probe_picks`. **Keep off a multiple of `PAGE_SIZE` (20):** a multiple-of-20 batch ends on a full page and forces a wasted empty-probe goto, so 50 (=20+20+10) is more request-efficient than 40 or 60 — batch 50 = 6 gotos for ~100 tickers vs batch 60 = 7. |
| `MORNING_BENCH_TICKERS` | `("SPY", "QQQ")` | RS-TODAY (`scripts/collect_morning.py`): index ETFs scraped in their own screener request on every morning / pre-close run (the screener drops ETFs from a `t=` list that also holds stocks) → DERIVED `data/picks/sessions/<session>_bench.json`, read by the Morning "vs SPY today" row, sort and pick filter. Keep equal to the PWA's `TAPE_INDEX_TICKERS`. Never fatal: no quotes → no file (an old one is removed). The same fix asks once more, on their own, for any requested tickers missing from a screener scrape (`fetch_ticker_quotes(..., retry_missing=True)`), so a watched or held ETF gets its quote. |
| `EDGE_MAX_TICKERS` | `120` | MORNING-TESTED (`scripts/collect_morning.py`): most extra Live edges stocks quoted on a morning / pre-close run (46 rows on 2026-12-28) → `data/picks/sessions/<session>_edges.json`. Names past it get no quote. |
| `MAX_STALE_SESSIONS` | `5` | Max trading sessions the reference picks may lag behind today before `collect_morning.py` refuses to write (exits 1 loud). The reference is `picks_latest.csv`, or, if that is already dated today, the latest earlier date in `picks.csv` (PICKS-SESSION-GUARD fallback). |
| `WIDE_SCRAPE_BLOCK` | `"held"` | `collect_morning.py` — which `screener_config.json` block the morning/pre_close scrape renders (A-1, 2026-09-01). The `held` block is the full 84-column `t=`-filtered config (== `wide` columns, empty base_filters), so morning cards get the wide volatility/setup columns at 100% coverage. Same `page.goto` count as the legacy 9-column `morning` block (goto count tracks ticker count, not column count) — no extra Cloudflare exposure. |
| `SETUP_COLUMNS` | `["RSI", "Volatility W", "Volatility M", "Rel Volume", "52W High"]` | `collect_morning.py` — wide scraped columns carried into the session store (beyond the 9 status fields), keyed by their verbatim Finviz label, as raw scraped strings, so the PWA renders the "Volatility & setup" section on Morning-family cards from the store directly. Superset-additive (two-way door); extend as later compression slices reach these cards. |
| `MORNING_STORE` | `data/picks/sessions/morning.csv` | Append-only provisional history, keyed `(date, ticker)`, last-write-wins (same convention as `picks.csv`). |
| `MORNING_LATEST` | `data/picks/sessions/morning_latest.csv` | Max-date slice of `MORNING_STORE` — the PWA fetch target (Phase C). |

### WS5 held-tickers feed (`scripts/collect_held.py`)

Settled-EOD quote feed for the *held* set (union of open/managing/closing positions,
`planning/trade-lifecycle-engine.md` §5/§5a). Shares `fetch_ticker_quotes`/`build_ticker_url`
with `collect_morning.py` (`block="held"`); see `scripts/CLAUDE.md` § WS5 held-tickers feed
for the full pipeline description. Unlike every other collector in this table, it writes to
**D1 over HTTP, not to a repo CSV** — there is no store path to configure here.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `POSITIONS_WORKER_URL` (env) | unset, required | Base URL of the `finviz-positions` Worker. Read from `GET {URL}/held-tickers` and posted to at `POST {URL}/ingest/quotes`. Set as a GitHub Actions secret; missing → `sys.exit(1)` loud. |
| `POSITIONS_INGEST_TOKEN` (env) | unset, required | Bearer token authenticating both calls above (`worker-positions/src/auth.js`). Set as a GitHub Actions secret; missing → `sys.exit(1)` loud. |

### Picks alpha scoreboard (`scripts/evaluate_picks.py`)

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `HORIZONS` | `[1, 3, 5, 10]` | Forward horizons in **trading sessions** for the group scoreboard (`data/picks/eval/group_scores.csv`). Adding one is safe (the file is fully rebuilt each run); removing one drops its rows on the next rebuild. |
| `MIN_POWERED_DATES` | `40` | Distinct settled pick dates below which `--report` prints a one-line "only N settled dates — don't size on this" caveat. Dates (not rows) are the count that matters — forward windows overlap. `--report` leads with exMED/exNONSEL and prints the SPY-vs-median-group gap per horizon; exSPY is last because it carries that cap-weighting gap (#403). |

> `group_scores.csv` is a **derived artifact, fully rebuilt on every run** (not append-only):
> partial-horizon rows (`n_sessions_avail < horizon`) self-correct as new sessions arrive.
> Filter to `n_sessions_avail == horizon` for the settled scoreboard. Rebuilt daily by
> `collect.yml` right after `compute_deltas.py`. `python scripts/evaluate_picks.py --report`
> prints the alpha roll-up (per-bucket stats + paired per-date selected-vs-non-selected test).

### R-multiple expectancy study (`scripts/analyze_r_expectancy.py`, issue #404)

Research only (manual run, nothing in CI, nothing the app reads). Scores every pick as a trade on
the next session with each of the owner's entry setups: prior-day-high break (`pdh`), undercut and
rally of four levels (`uar_*`), 30-minute opening-range-high break (`orh30`) and the 30-minute
pivot (`pivot30`), plus the 5-minute versions (`pdh5`, `orh5`, `uar5_*`: the owner's actual
cross / 5-minute-close triggers). Each fill is managed four ways: the stop or a daily close below
the 21EMA / 50SMA (pass 1), the owner's real engine (`advance.js` port, pass 2) and Ariel-style
rules (pass 3). Daily and 5-minute bars from Yahoo, 30-minute bars from the `bars` branch.
`scripts/search_r_criteria.py` then scores every filter and filter pair on the trades file.
Results: `knowledge/r-expectancy-2026-12.md`.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `ENTRY_WINDOW_SESSIONS` | `1` | Sessions after the pick date in which an entry may happen. Only 1 is implemented (the list rebuilds nightly). |
| `EXIT_RULES` | `ema21, sma50, engine, ariel` | Management rules scored side by side. `ema21`/`sma50`: the stop or the first daily close below that MA. `engine`: line-for-line port of `worker-positions/src/advance.js` (parity-checked against the JS on 382 random trades). `ariel`: see `ARIEL_*`. |
| `ENGINE_PRE_WIDEN_TRAIL` / `TOP_RS_ENGINE_PRESET` | `"none"` (`"20ma"` before 2026-12-23) / `{TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none"}` | `PRE_WIDEN_TRAIL` (advance.js `ENGINE_CONFIG`, mirrored in `analyze_r_expectancy.py`): `"20ma"` trails the 20SMA before the 50MA trail applies; `"none"` keeps the stop at max(stop, breakeven) until then. `TOP_RS_ENGINE_PRESET` (docs/index.html, mirrored in the study) is sent as `meta.config` for positions opened from a Top RS pick until 2026-12-23; the standard rules are the same since TWO-CLOSE-RULE, so new trades send nothing. |
| `ENGINE_EXIT_SWITCH_R` / `TOP_RS_SWITCH_PRESET` | `None` (off) / `{TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none", WIDEN_TRAIL_BASIS: false, BREAKEVEN_R: 999, TRIM_START_ATR: 999, SEVERE_BREAKDOWN_ATR: 999, EXIT_SWITCH_R: 5}` | TOP-RS-EXIT-SWITCH (owner 2026-12-18): `EXIT_SWITCH_R` k (advance.js `ENGINE_CONFIG`, mirrored in `analyze_r_expectancy.py`): close under the 20SMA exits until the position's peak intraday-high R (`positions.peak_r`, migration 0008) reaches k, then close under the 50SMA exits; replaces `HARD_EXIT_BASIS` for that position. `null` = off. `TOP_RS_SWITCH_PRESET` (docs/index.html) is the ticket's third choice (k = 5); mirrors the study (the study also capped holds at 120 sessions, the engine does not). |
| `POS_UNDO_MS` / `VOID_WINDOW_MINUTES` | `10000` / `15` | POS-UNDO (2026-12-19): the PWA's "Logged TICKER · Undo" toast lasts `POS_UNDO_MS` ms (`docs/index.html`, display only) after a trade is logged; Undo calls `POST /positions/:id/void` (`worker-positions/src/transitions.js`), which works only on an `open`, engine-untouched position within `VOID_WINDOW_MINUTES` of creation (voided, never deleted). |
| `UNCONFIRM_WINDOW_MINUTES` | `15` | POS-CLOSE-UNDO (2026-12-19): after the owner confirms an exit, the PWA shows "Closed TICKER · Undo" for `POS_UNDO_MS`; Undo calls `POST /positions/:id/unconfirm` (`worker-positions/src/transitions.js`), which puts a `closed` row whose `confirmation_status` is `confirmed` back to `closing` within this many minutes of `closed_at` (the nightly auto-confirm can't be undone this way). |
| `EXPOSURE_RANK_WIN` | `21` | Positions → Exposure (POS-EXPOSURE-2, `docs/index.html`): By industry / By theme rows show the group's rank over this many sessions (as Themes → Ranks' 1M) and the % of its stocks above the 21EMA from the participation files. Display only. |
| `ENGINE_BREAKEVEN_R` / `ENGINE_TRIM_START_ATR` / `ENGINE_TRIM_PCT` / `ENGINE_TWO_CLOSE_EXIT` / `ENGINE_SEVERE_BREAKDOWN_ATR` | `3.0` / `7` / `0.1` / `999` (off since 2026-12-23, `2` before) / `3.0` | Mirror `ENGINE_CONFIG` in `worker-positions/src/advance.js`; change both together. |
| `ENGINE_WIDEN_TRAIL_BASIS` / `ENGINE_RULES_V1` (env `ENGINE_RULES=v1`) | `False` / `{BREAKEVEN_R: 1.0, PRE_WIDEN_TRAIL: "20ma", WIDEN_TRAIL_BASIS: True, TWO_CLOSE_EXIT: 2}` | ENGINE-RULES (2026-12-23, #670): the live engine no longer trails its stop on a moving average. Studies published before that ran the V1 rules: set `ENGINE_RULES=v1` to rerun them to their published numbers. |
| `ARIEL_TRIM_AFTER` / `ARIEL_TRIM_FRAC` / `ARIEL_TRAIL_SMA` | `2` / `1/3` / `10` | Ariel-style pass: exit at the close of the first session after entry if below the fill; at the close `ARIEL_TRIM_AFTER` sessions after entry, sell `ARIEL_TRIM_FRAC` if in profit and raise the stop to breakeven; the rest exits on a close below the 10SMA. Rules are from secondhand sources. |
| `INTRADAY_CHART_URL` / `INTRADAY_MINUTES` | Yahoo `range=60d&interval=5m` / `5` | 5-minute bars for the `*5` setups, cached gzip under `exports/r_expectancy/bars5m/`. Yahoo serves only ~60 days, so these are perishable; `--fetch-5m` fetches missing symbols. |
| `MIN_TRADES` / `MIN_DATES` / `QUANTILES` (`search_r_criteria.py`) | `60` / `15` / `0.2..0.8` | Criteria search: smallest subset a rule may select (real, uncapped R; no trades removed), and the quintile cuts used as thresholds. Rules rank by their worse chronological half. |
| `BIG_WIN_R` / `N_BUCKETS` / `MIN_BUCKET` (`analyze_r_winners.py`) | `3.0` / `5` / `25` | Winners study: R counted as a big win, quantile buckets per feature, smallest bucket reported. A feature is "steady" when bucket order lines up with mean R in both chronological halves and beats shuffled outcomes. |
| `INDUSTRY_COLS` (`r_features.py`) | industry RS/momentum/rank-delta columns | Industry delta columns joined to each pick (via its group) for the R study. Add a `deltas.csv` column name to test it. |
| `ONE_MIN_CHART_URL` (`analyze_r_expectancy.py`) | Yahoo `interval=1m`, ≤7-day windows | 1-minute bars (~30 days back) used to check whether the 5m U&R fill order overstates results. |
| `SLIPPAGE_ATR` / `MIN_RISK_ATR` / `TINY_STOP_ATR` (`analyze_r_expectancy.py`) | `0.02` / `0.0` / `0.25` | R after execution cost: R = (move − 2×slip) / (stop distance + slip). A tight undercut-and-rally stop (median ~0.1 ATR) keeps its large R instead of being floored; slippage stops a cents-wide stop from producing ±1000R. U&R results are sensitive to it (0.05 ATR wipes out the U&R 21EMA edge), so replace it with real fill data when available. `MIN_RISK_ATR` is an optional risk floor (0.25 before 2026-12-06); `TINY_STOP_ATR` only sets the `tiny` flag. |
| `TAIL_R` (`search_r_criteria.py`) | `10.0` | A "tail" trade. `tail_n` / `tail_dates` count them per rule and the distinct dates they came from, so a rule's long tail can be judged repeatable or lucky. |
| `NOISE_SHUFFLES` / `NOISE_PCTILE` (`search_r_criteria.py`) | `20` / `95` | Noise line for the rule search: the 95th percentile, over 20 shuffled-outcome runs, of the best rule floor each run reaches. Runtime scales with the run count; `--noise-runs N` lowers it for a quick look. |
| `D1_R_EDGES` / `D1_CLV_EDGES` (`analyze_r_in_trade.py`) | R −0.5/0/1/3; range thirds | Buckets for the day-1 close (vs the fill, in R; and where it closed in its range) when testing what in-trade facts say about the rest of the trade. |
| `RSI_PERIOD` / `RSI_CUTS` | `3` / `30, 50, 70` | Wilder RSI(3) at the pick-day close and the cutoffs reported for `pdh` (fixed before the first run). |
| `TIGHT_BARS` / `TIGHT_RANGE_ATR` | `5` / `1.0` | The `tight` slice: 5-day mean range/ATR below 1.0, the app's Coiled tightness test. |
| `SWING_WING` / `SWING_LOOKBACK` | `2` / `20` | A swing low is lower than 2 bars on each side; the latest one below the pick-day close within 20 sessions. |
| `PIVOT_MIN_RED` | `2` | Red 30-minute bars needed before a green bar arms the pivot trigger. |
| `EMA_SPAN` / `SMA_WINDOW` / `ATR_PERIOD` | `21` / `50` / `14` | MA levels for undercut-and-rally and the exits; ATR(14) from Yahoo bars normalises risk (some Finviz ATR cells are broken). |
| `DAILY_CHART_URL` / `BARS_REF` | Yahoo `range=2y&interval=1d` / `origin/bars` | Bar sources. Daily JSON is cached under gitignored `exports/r_expectancy/`. |
| `FOCUS_TOP_N` / `FOCUS_SCORE_FLOOR` | imported from `collect_morning` | The "focus (morning list)" slice: the same top-100 / score ≥ 0.3 universe the Morning scrape uses. |

### Entry scoreboard from 30m bars (`scripts/bars_scoreboard.py`)

Weekly research job (BARS-SCOREBOARD): reruns the 30-minute bar entry study over every pick
day in the `bars` archive and writes one JSON document (per entry type: 10-session paper
result vs buying the same day's picks at 10:00, plus a fixed letter grade). Writes nothing in
the repo; a Claude routine puts the JSON on the owner's cockpit page. Method and the Dec 2026
findings: `knowledge/bars-entry-study-2026-12.md`. Changing any constant below changes every
grade, so bump `STUDY_VERSION` with it.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `HORIZON` | `10` | Sessions after the entry day for the paper exit and the ±1 ATR race. |
| `STOP_BUFFER_ATR` | `0.1` | Stop sits this many ATR under the entry day's low up to the entry. |
| `SPLIT_TOLERANCE` | `0.02` | If Finviz's price on the pick day and Yahoo's split-adjusted close differ by more than this fraction (a split since), the Finviz ATR is rescaled to Yahoo's prices. The prior-day low always comes from Yahoo. |
| `BAR_SCALE_TOLERANCE` | `0.10` | Archived 30m bars are write-once (split-adjusted as of their fetch) while Yahoo daily bars are re-fetched each run. If a day's last 30m close and Yahoo's daily close differ by more than this fraction (a split since the archive), the daily prices (prior low/close, 21EMA, 50SMA, 10-session forward path) are rescaled to the bars. Above a normal last-30-minute move, below the smallest common split (5:4). |
| `READ_PRICE_SLACK_ATR` | `0.5` | A 10:05/15:30 read price more than this many ATR outside its own 30-minute bar is skipped as inconsistent with the bars. |
| `UNDERCUT_MAX_ATR` / `UNDERCUT_BY_BAR` | `1.0` / `3` | Undercut-and-rally entries (prior-day low, key MA): deepest dip allowed, and the dip must start by the 11:00 bar. |
| `ORB_BY_BAR` / `EMA_TAP_BEFORE_BAR` / `VWAP_RECLAIM_BY_BAR` | `2` / `9` / `5` | Latest bar for the opening-range break fill (10:30 bar), 21EMA tap entry (before 14:00) and VWAP reclaim (11:30 bar). |
| `GRADE_MIN_DATES` / `GRADE_MIN_TRADES` | `10` / `50` | Below either, an entry is shown as `-` (too few to grade). |
| `GRADE_DAYS_STRONG` / `GRADE_DAYS_WEAK` / `GRADE_FLAT_EDGE` | `60` / `45` / `0.05` | Rubric cut-offs: % of days beating the basket for A/B, below which is D, and the ATR edge treated as flat (C). |
| `PHASE_MIN_SESSIONS` / `PHASE_LOOKBACK` / `PHASE_MIN_DATES` | `10` / `10` / `5` | A market phase is a run of ≥10 sessions where SPY's 10-session change keeps one sign; grade A needs the edge to hold in a rising and a falling phase with ≥5 entry days each. |
| `TOP_N_TICKERS` / `HISTORY_KEEP` | `5` / `26` | Tickers removed for `ex_top`; weekly history entries kept. |

### Merge checks (`scripts/validate_data.py`, `scripts/merge_tier.py`, `scripts/smoke_live.py`)

CI-GATES: the checks every PR and every data job runs, and the tier that decides which PRs need
the owner. Full runbook: `OPS.md`. Changing any of these files is itself owner tier.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `SECTORS_PER_DATE` / `INDUSTRIES_MIN_PER_DATE` | `11` / `140` | `validate_data.py`: rows expected per date in the sector and industry snapshot/delta files. Finviz has 11 sectors and ~145 industries; lower the industry floor only if Finviz restructures its taxonomy. |
| `KNOWN_DELTA_GAPS` | 12 dates, 2026-11-04 to 11-19 | `validate_data.py`: snapshot dates allowed to have no delta rows (the Nov 2026 hole, SPRINT BENCH-QUOTE-FIX-4). Remove a date once it is backfilled; never add one without a SPRINT item. |
| `PATH_RULES` | see file | `merge_tier.py`: ordered (pattern, tier, reason) list, first match wins; a path no rule covers is owner. |
| `SENSITIVE_JS_FUNCS` / `SCORING_SEEDS` | see file | `merge_tier.py`: `docs/index.html` functions whose edits are owner tier. Functions the scoring seeds call are added automatically each run. Threshold constants come from the table below (read from the base commit). |
| `PAGES_WAIT_SECONDS` / `PAGES_POLL_SECONDS` | `600` / `20` | `smoke_live.py`: how long the after-merge check waits for GitHub Pages to serve the merged `docs/index.html`, and how often it looks. |

### PWA display thresholds (`docs/index.html`)

These constants control when visual indicators appear or change state. All are near the top of the `<script>` block.

| Constant | Default | What it controls |
|----------|---------|-----------------|
| `TAPE_WINDOW` | `10` | Market tape matrix (Today tab): SPY sessions per read. Mirrors `analyze_signals.EFFICIENCY_WINDOW` — keep equal. |
| `TAPE_DIRECTIONAL_MIN` | `0.30` | Market tape: efficiency ratio at/above this = "moving one way" (Trending/Drifting); below = "going nowhere" (Choppy/Quiet). Sits between the labelled thrust (~0.51) and the rest (0.14–0.22). |
| `TAPE_WIDE_MIN` | `1.0` | Market tape: 10-session sum of SPY |daily moves| ÷ its historical median at/above this = wide swings; below = tight/narrow candles. |
| `TAPE_MAX_SPAN_DAYS` | `20` | Market tape: if the 10-session window spans more calendar days than this, benchmark rows are missing and no state is called (amber gap note instead). |
| `TAPE_HISTORY_SESSIONS` | `30` | Market tape history strip (TAPE-5): past sessions shown as coloured cells (one tape read each, computed with only data up to that day, `computeTapeSeries()`); tap one for its read. ▲/▼ on Trending/Drifting cells. Display-only. |
| `TAPE_INDEX_TICKERS` | `['SPY','QQQ']` | Market tape index rows (TAPE-5, `computeIndexRows()`): day/week %, price vs 20/50/200MA and % below the 52-week high from the newest `benchmark/snapshots.csv` row per ticker. Each must be in `BENCH_TICKERS`. IWM left out (owner: not their process). |
| `TAPE_PART_CHANGE_SESSIONS` | `5` | Market tape participation line (TAPE-5, `computeParticipationTotals()`): "N% above 21EMA N sessions ago". The all-industries % is the member-weighted mean of `breadth_recent.json` (industries share no stocks); weights are today's member counts. |
| `PART_THRUST_LO` / `PART_THRUST_HI` / `PART_THRUST_WINDOW` / `PART_THRUST_COOLDOWN` | `30` / `70` / `10` / `15` | Themes tab → Participation (moved from Strength 2026-12-14; THEME-BREADTH): a thrust = an industry's % above 21EMA reaching 70 after being ≤ 30 within the prior 10 of its sessions; no new thrust for 15 sessions after. Mirrors `knowledge/theme-breadth/tb_core.py`. Client-side, not stored. |
| `PART_BROAD_SHARE` / `PART_BROAD_DAYS` / `PART_BROAD_GAP_DAYS` | `25` / `5` / `30` | Participation: a broad thrust = ≥ 25% of eligible industries thrusting within 5 sessions; a new one needs > 30 calendar days since the last. |
| `PART_MIN_STOCKS_CHOICES` / `PART_MIN_STOCKS_DEFAULT` | `[8,15,25,35]` / `15` | Participation "Min stocks" pills (replaces `PART_EPISODE_MIN_NAMES`): hides industries with fewer stocks and sets which industries count toward broad thrusts; choice persists in localStorage (`fvt_part_min_stocks_v1`). |
| `RUN_RANK_SHOW_TOP_PCT` | `20` | Picks "1mo run top N%" chip (`docs/index.html`) appears only when the pick is in the top N% of today's picks by Perf Month. 100 = every row. |
| `EXT_CHUNK` / `EXT_REFRESH_MS` / `EXT_CHIP_MIN_PCT` | `12` / `180000` / `1.0` | Premarket / after-hours reads (EXT-HOURS, `docs/index.html` `loadExt()`/`extChipHtml()`): tickers per worker `/ext` call (must equal the worker's `EXT_MAX_SYMBOLS`), how long a ticker's read is kept before refetching, and the smallest move (%) that gets a chip on a Picks row (the levels sheet and Watchlist → Picks live show every value). Display only. |
| `EXT_SHUT_REFRESH_MS` | `1800000` | `docs/index.html`: the same refetch age while nothing trades (20:10 to 04:00 ET, weekends, holidays). A failed read is still retried after `EXT_REFRESH_MS`. |
| `LEVEL_*` | see `worker-positions/README.md` | Watchlist level alerts: which list, hours, most stocks, tolerances. |
| `GAP_PRE_MIN` / `GAP_OPEN_MIN` / `GAP_SCAN_KEYS` / `GAP_NAMES_MAX` | 9:20 / 9:35 ET / … / `6` | The gap trade's two pushes around the open (`worker-positions/src/gapPush.js`); see `worker-positions/README.md`. |
| `MIN_RS` / `MIN_DV_M` / `MIN_PRICE` / `READS` / `GAP_S` (`analyze_premarket_open.py`) | `90` / `20` / `5` / 8:00–9:25 / 1 s | Study only: which stocks, which pre-market minutes, pause between Yahoo calls. |
| `LIVE_MAX_NAMES` / `LIVE_JUST_MIN` / `LIVE_JUST_MAX` / `LIVE_ROWS` / `LIVE_LAG_MIN` / `LIVE_LEVEL_TOL_ATR` | `150` / `30` / `10` / `8` / `15` / `0.01` | Watchlist → Picks live (PICKS-LIVE, `docs/index.html`): most stocks followed at once (12 a call), the "last 30 minutes" strip's window and size, rows a section shows before "Show all", how many minutes older than the newest price a quote may be before the row shows its time, and how far past a level (in ATR) counts as crossed. |
| `PATH_STEP` / `OR_SECONDS` | `300` / `1800` | `worker/src/index.js` `/ext`: seconds between points of the day's path (`&path=1`) and the length of the opening range in `reg.or`. `PATH_STEP` must match the 300 in the PWA's `livePathSince()`. |
| `EXT_MAX_SYMBOLS` / `EXT_CACHE_SECONDS` / `EXT_TIMEOUT_MS` | `12` / `180` / `5000` | Ticker-lookup worker `GET /ext` (`worker/src/index.js`): max symbols per call (12 keeps a cold call at 38 subrequests, cache calls included, under the free plan's 50), per-SYMBOL cache life (Yahoo sees a symbol at most once per this many seconds per location), per-symbol Yahoo timeout. |
| `EXT_COOLDOWN_SECONDS` / `EXT_CONCURRENCY` | `300` / `6` | Worker `GET /ext` guardrails (EXT-GUARD): after a Yahoo 429 no call reaches Yahoo for this long; Yahoo fetches in flight per call. |
| `EXT_TICK_MS` | `60000` | PWA (EXT-TICK): while the app is visible, the open tab's ext read is re-checked this often (each ticker still refetched only after `EXT_REFRESH_MS`). |
| `PICK_LEVELS_SHOWN` | `10` | Picks → Focus "Next-session levels" sheet (PICKS-PLUS, `docs/index.html` `pickLevelsHtml()`): rows shown before "Show all". Display only. Trigger/stop are the pick day's High/Low, the same levels `collect_morning.py` checks. |
| `SINCE_LAST_KEY` / `SINCE_TOP_N` / `SINCE_CLIMBERS_N` / `SINCE_NAMES_SHOWN` | `fvt_since_last_v1` / `10` / `3` / `4` | Today "Since you last looked" card (SINCE-LAST, `docs/index.html` `renderSinceLast()`, pure `sinceLastAdvance()` / `sinceLastModel()`): the stored visit record `{seen, prev, hid}`; how many top industries by 1-month rank the In / Out lines compare; climbers listed; names per line before "+N". Display only. |
| `NAV_TABS` / `NAV_GROUP_KEYS` | 12 tab ids / `industries, sectors, themes` | Browser history (NAV-HISTORY, `docs/index.html` `navHashFor()` / `navParse()` / `navStep()`): hashes `#<tab>`, `#lookup/<TICKER>`, `#lookup/<kind>/<group>`; Back closes the top sheet first. `NAV_TABS` must list every tab (`tests/test_pwa_nav_history.py`). |
| `NAV_SCROLL_WAIT_MS` | `4000` | PWA Back / Forward: how long a screen that is still loading may take to grow tall enough for its saved scroll position before the app stops trying. Edit in `docs/index.html`. |
| `JUMP_HOLD_MS` / `JUMP_GAP_PX` | `15000` / `8` | PWA links that land on a spot (a Lab finding, a Radar group): how long the spot is held in place while data still loads above it (a touch ends it), and the space left under the header. Edit in `docs/index.html`. |
| `LEGACY_TABS` | `movers, momentum, strength, vsmarket` | PWA tabs grouped under the one Legacy button. To move one back out, remove it here and move its button from `#legacy-bar` to `#tab-bar`. |
| `NAV_BTN_PREF_KEY` / `NAV_LONG_PRESS_MS` | `fvt_nav_buttons` / 450 ms | On-screen Back/Forward pill (NAV-BUTTONS): shown only when installed (standalone) and there is a screen to go to; localStorage `fvt_nav_buttons` `'1'` forces it on, `'0'` off. Holding Back past `NAV_LONG_PRESS_MS` opens the history list. The app's own log is kept whole in sessionStorage `fvt_nav_log`. `tests/test_pwa_nav_buttons.py`. |
| `LOOKUP_MEMBERS_SHOWN` | `12` | Lookup "Inside <industry>" card (LOOKUP-INSIDE, 2026-12-14): member chips shown before "Show all N". Members = `data/themes/industry_members.json` (largest ≤40 $1B+ per industry, weekly), largest first; the looked-up ticker is always shown. Display only. |
| `SETUP_EMA_MIN_BARS` / `SETUP_RS_SESSIONS` / `SETUP_SPARK_SESSIONS` | `63` / 1mo = 21, 3mo = 63 / `120` | Lookup "This stock" card (LOOKUP-SETUP, `computeStockSetup()`): any ticker's setup from 1y of daily bars (worker `GET /bars`). Fewer than 63 closes → no 21EMA (mirrors `price_history.EMA_MIN_BARS`); return windows for the "vs SPY" line; sessions in the price sparkline. Wilder ATR(14) and SMA 20/50/200 as in `scripts/price_history.py`; matched Finviz's SPY row to 0.01pp on 2026-12-11. Display only. |
| `RANK_CHART_RANGES` / `RANK_CHART_DEFAULT` / `RANK_CHART_RANGE_KEY` / `RANK_CHART_TOP_FRACTION` / `RANK_CHART_PLOT_PX` | 1M/3M/6M = 21/63/126 sessions / `3M` / `fvt_rank_chart_range_v1` / `0.25` / `120` | Lookup week-rank chart (LOOKUP-CHART, 2026-12-14, `rankChartModel()`/`rankSparkline()` in `docs/index.html`): range pills (the user's pick is saved in localStorage and applies to every Lookup chart), the shaded top-quarter band (rank ≤ ceil(n × 0.25)), plot height in px. Fixed 1..n scale, month rank dashed, daily beat-S&P strip from `rs_month`/`rs_new_high`. Display only, no CSV column. |
| `SIDE_FETCH_TIMEOUT_MS` | `20000` | PWA time limit on the participation, members and radar JSON loads (`fetchSide()` in `docs/index.html`, PART-STUCK). A load that takes longer shows the view's "didn't load + Retry". Raise it if slow phones hit it on the ~630 KB radar file. |
| `LOOKUP_THEMES_OPEN` | `3` | Lookup "Finviz themes" block (LOOKUP-THEMES, `docs/index.html`): a stock in up to this many themes has them listed open; more go behind "In N Finviz themes" and the block names the 2 themes theme breadth counts it in (★, from the breadth file's `m` lists). Must equal `THEME_MAX_SHARED` in `scripts/theme_breadth.py` (guarded by `tests/test_pwa_lookup_themes.py`); change both together. |
| `RANK_CHART_PART_PX` | `36` | Height in px of the participation panel under the Lookup rank chart (RANK-CHART-PART, `rankChartParticipation()` in `docs/index.html`): % of the group's largest stocks above the 21EMA from `breadth_recent.json` (sectors member-weighted across their industries), fixed 0–100 scale, dashed lines at `PART_THRUST_LO`/`PART_THRUST_HI`, ▲ on thrust days (industries only, `partThrustIdx`). Movers/Momentum cards add the latest value as "NN% >21EMA" (CARD-PART, `cardPartText()`). Display only. |
| `CARD_SPARK_W` / `CARD_SPARK_H` / `CARD_SPARK_SESSIONS` | `56` / `20` / `21` | Rank line on Movers and Momentum cards (CARD-RANK-SPARK, `cardRankSpark()` in `docs/index.html`): size in px, and the sessions of month rank on Momentum cards. Movers cards use the chosen rank over the Movers window (e.g. 20d → 21 points). Fixed 1..n scale, top-quarter band from `RANK_CHART_TOP_FRACTION`. |
| `BARS_CACHE_SECONDS` / `BARS_RANGE` (worker/src/index.js) | `900` / `'1y'` | Ticker-lookup worker `GET /bars?t=X`: Yahoo daily bars proxied for the Lookup card, edge-cached (Cache API, not KV) for 15 minutes. 1y covers the 200MA and 52-week high. |
| `WEEK_RANGE` (worker/src/index.js) | `'5y'` | `GET /bars?t=X&tf=w` (CHART-WEEKLY): Yahoo daily bars over this range, built into weekly bars (Mon–Fri, dated by the week's last session) by `weeklyBars()` in the worker. Bad-data jumps are cut first, on the daily bars (`barsAfterBreak()`, `PRICE_BREAK_RATIO` / `BREAK_*` equal the app's, test-enforced). Live from Yahoo; nothing is stored. A longer range needs a longer pill in `PRICE_CHART_WEEK_RANGES`. |
| `DAY_CACHE_SECONDS` (worker/src/index.js) | `60` | `GET /bars?t=X&tf=5` (CHART-TODAY-5M) and `&tf=15` (CHART-5D): how long one intraday answer is reused, so also the most often Yahoo is asked per symbol and location. Live from Yahoo; nothing is stored. |
| `HALF_DAY_SECONDS` (worker/src/index.js) | 3.5 h | Length of an early-close session (09:30–13:00 ET). Keeps after-hours trades out of the regular session overnight after a half day, on `/ext` and 1D. |
| `PART_EARLY_LOOKBACK_DAYS` / `PART_EPISODE_SHOW_SESSIONS` / `PART_SPARK_SESSIONS` | `21` / `40` / `40` | Participation: "thrust first" = thrust within 21 calendar days up to the broad thrust; the broad-thrust line shows while ≤ 40 sessions old; row sparkline length. |
| `PART_THEME_MAX_SHARED` / `PART_THEME_HOME_N` | `3` / `2` | Participation Themes toggle: label-only mirrors of `THEME_MAX_SHARED` / `THEME_HOME_N` ("a stock in 4+ themes counts in its 2 main ones"). Keep equal (tested). |
| `PART_SIZE_SESSIONS` / `PART_COVERAGE_WARN` | `5` / `0.9` | Participation (BREADTH-NULL-LAST): a group's size for Min stocks and broad-thrust eligibility = the largest `nn` over its last 5 sessions (`partSize`), so one thin session can't hide groups; an amber note shows when the last session's stocks counted fall below 90% of the prior session's (`partCoverage`). Display-only. |
| `LEADERS_HEAT_SESSIONS` / `LEADERS_HEAT_FULL_PCT` | `40` / `50` | Themes → Leaders "Show: Heat map" (HEAT-MORE, 2026-12-18): sessions shown per group row, and the share of members passing that colours a cell full green (`leaderHeatValues`). Only for screens with a stored history. Display-only. |
| `BREADTH_URL` / `DEANFI_LIVE_URL` / `BREADTH_CHANGE_SESSIONS` / `BREADTH_RECENT_WASHOUT` / `BREADTH_CHART_SESSIONS` / `BREADTH_DEANFI_MIN_STOCKS` / `BREADTH_SERIES_COLOR` | `data/market/breadth.json` / DeanFi live file / `5` / `20` / `252` / `495` / sky, violet | PWA Today → Market breadth card (MARKET-BREADTH, `docs/index.html`): the evening file and DeanFi's live S&P 500 file (shown only for a session newer than the evening file, with ≥ 495 names counted); "N sessions ago" comparison; a washout this recent leads its row; chart length; chart colours. Washout/thrust/80%+ levels come from the JSON's `constants` (set in `scripts/market_breadth_live.py`). Display only. |
| `QQQ_OB_TESTED` / `BILLBOARD_TAGS` | study numbers / 8 tags | `docs/index.html` TWIN-DISPLAY: the backtest figures the Today billboard, its pop-up and the Picks banner show for "QQQ overbought after a long calm run" (radar Top 30 RS, 50 SMA exit, 2017–26: prior-day-high breaks −0.57R vs +0.09R; the RSI curve and Top N line). Update with the study. Tags name what a posted sign reads. Display only. |
| `RADAR_MIN_NAMES` / `RADAR_QUIET_SESSIONS` / `RADAR_NEW_WAVE_SESSIONS` | `3` / `20` / `5` | Themes → Radar (THEME-RADAR, `radarFacts()`): a burst day = 3+ bursting names in a group; burst days under 20 sessions apart are one wave; the "New burst waves" strip lists waves that started in the last 5 sessions. Client-side, not stored. Picks rows show "⚡ wave M/D" when the pick's industry is in a new wave (THEME-RADAR-PICKS, display-only). |
| `RADAR_TRADERS` / `RADAR_PREFS_KEY` / `THEMES_INTRO_KEY` / `TODAY_RADAR_MAX` | 5 traders / `fvt_radar_prefs_v1` / `fvt_themes_intro_v1` / `6` | Themes tab (`docs/index.html`): which trader each Radar read is attributed to (and which columns/sort a trader pick shows), localStorage keys for the saved sort/trader/sub-view and the intro card, and how many new-wave chips the Today line shows. Display-only. |
| `GD_RANGES` / `GD_RANGE_DEFAULT` / `GD_RANK_WIN` / `GD_BASKET_EMA` / `GD_NEAR_MA_ATR` / `GD_GUTTER_PX` | 1M/3M/6M = 21/63/130 sessions / `3m` / `21` / `21` / `0.5` / `28` | Themes group detail (GROUP-DETAIL, 2026-12-18; tap a Participation or Ranks row, `groupDetailModel()`): chart range pills, the rank window (1M return), basket EMA span for "basket vs its 21EMA", the ATR distance that counts a stock as near its 21EMA, and the chart's left label gutter. Display-only. |
| `PART_BACKS` / `PART_BACK_DEFAULT` / `PART_HEAT_SESSIONS` / `THEME_RANK_HEAT_SESSIONS` / `PART_PREFS_KEY` | `[5,10,20]` / `10` / `40` / `40` / `fvt_part_prefs_v1` | Participation change column choices ("Change vs Nd"), heat-map length on Participation and Ranks (`THEME_RANK_HEAT_SESSIONS` also sets the Themes → ETFs "Show: Heat map" length, HEAT-MORE), and the saved sort/change/view key. Display-only. |
| `THEME_RANK_WINDOWS` / `THEME_RANK_BACKS` / `THEME_RANK_SPARK_SESSIONS` / `THEME_RANK_MIN_NAMES` / `THEME_RANK_PREFS_KEY` | 1W/1M/3M = 5/21/63 sessions / `[5,10,20]` / `40` / `5` / `fvt_theme_rank_prefs_v1` | Themes → Ranks (THEME-RANKS, `docs/index.html` `basketRankSeries()`): return windows for the pills, "rank change vs N sessions ago" choices, rank-line length, the fewest priced stocks a basket needs today to be ranked, and the localStorage key for the saved kind/window/change/sort. Return = the radar basket index (`idx`, median daily move since schema 3). Display-only. `THEME_RANK_MIN_SCHEMA` (3): an older radar file (mean-based `idx`) shows "Ranks start with the next radar update" instead of ranks. |
| `BASKET_ETF_MIN_R` | `0.8` | Closest ETFs (BASKET-ETF, `docs/index.html` `basketEtfFit()`): an ETF is shown for a basket only when its r ≥ this and above SPY's r with that basket. Same rule for Lookup's "Groups this ETF tracks" (`etfTracks()`). Display-only. |
| `PRICE_CHART_RANGES` / `PRICE_CHART_DEFAULT` / `PRICE_CHART_RANGE_KEY` | 1M = 21, 3M = 63, 6M = 126, 1Y = 252 sessions / `6M` / `fvt_price_chart_range_v1` | Lookup price chart (PRICE-CHART, `docs/index.html` `priceChartModel()` / `priceChartHtml()`): daily candles from the worker's `GET /bars` (1 year) with 21EMA / 50MA / 200MA (computed on the full year, then cut), volume strip, tap/drag to read a session. Range pick saved in localStorage and shared by every chart. Display only. |
| `PC_CLOSE_SESSIONS` / `PC_CLOSE_MA_SLACK` | `21` / `0.25` | Price chart scale on close-up ranges (PC-CLOSE, `docs/index.html` `priceChartModel()`): at up to this many sessions a moving average widens the price scale only within this share of the candles' high-low range; one fully off the scale shows ↑/↓ and its price in the legend. `0` = candles only. Longer ranges always fit every average. Display only. |
| `PC_GAP_NIGHTS` / `PC_GAP_MIN_NIGHTS` (`docs/index.html`) | `252` / `60` | Entry & stop on a chart (POSITION-GAP-LINE): overnight moves looked back over, each laid on the trade against its stop; under the second number of them nothing is said. |
| `PC_RULER_ROOM` / `PC_RULER_HANDLE_PX` / `PC_SETTLE_MS` / `FLIP_UNDO_MS` / `FLIP_MARK_GUARD_MS` | `0.08` / `32` / `350` / `5000` / `350` | Chart tools (CHART-MEASURE / CHART-STOP-RULER / FLIP-THUMB-BAR, `docs/index.html`): price range kept free beyond the ruler's lines (share of the range; `0` = none), height of the Entry / Stop drag handles in px (also their least distance), and how long the flipper's "marked · Undo" shows in ms. `PC_SETTLE_MS`: wait after typing a price before the chart redraws. `FLIP_MARK_GUARD_MS`: a second Mark this soon counts as a double tap and is ignored. The ruler's entry and stop reach a logged trade only through "Use in trade ticket", and expire with that session's card. |
| `PC_PRACTICE_MIN_ATR` | `0.5` | Practice replay (REPLAY-ORDERS, `docs/index.html`): Buy at close skips a starting stop closer than this many ATR (1R would be a few cents); 0 = always the nearest level. |
| `PC_PRACTICE_PARTS` | `[15, 25, 33, 50]` | Practice replay (`docs/index.html`): the % of what is still held that Sell part offers. |
| `POS_STOP_FAR` | `0.3` | Positions → ✎ My stop (TRADE-STOPS, `docs/index.html`): a typed stop 30% or more under the last close, or at/above it, asks for a second tap on Save (likely typo). Range 0–1; display only. |
| `PC_SWING_BARS` / `PC_DIV_RSI_MIN` | `2` / `1` | Measure's swing check (MEASURE-DIV, `docs/index.html` `pcSwing()`): a day is a swing low / high when its close is the extreme of this many sessions' closes on each side; RSI points the two swings must differ by before a divergence is named. Display only. |
| `PRICE_CHART_WEEK_RANGES` / `PRICE_CHART_WEEK_DEFAULT` / `PC_WEEK_MAS` / `PC_WEEK_EMA_MIN` | 1Y = 52, 2Y = 104, 5Y = 262 weeks / `2Y` / `[10, 40, 30]` / `42` | Weekly candles (CHART-WEEKLY, `docs/index.html`): W's range pills, the first one, the short, long and middle simple averages in weeks (30-week = the `w30` switch), and the weeks of history before the 9 / 21-week EMAs draw. `PC_WEEK_STALE_MS` (15 min): when a stock's and its benchmark's newest weekly bars end on different days, the older is asked for again after this long. W applies to every chart until tapped again or the app is reopened. Display only. |
| `PC_DAY_REFRESH_MS` / `PC_DAY_IDLE_MS` / `PC_DAY_TICK_MS` / `PC_DAY_LEVEL_X` / `PC_OR_MINUTES` | 60 s / 15 min / 15 s / `0.25` / `30` | 1D, 5D and 1H charts (CHART-TODAY-5M, CHART-5D, CHART-HOURLY, `docs/index.html`): refresh while the market trades / otherwise, how often that is checked, how far off the day's range (× that range) a level line may be and still be drawn, and the opening range length in minutes (same as Morning). Keep the refresh at or above `DAY_CACHE_SECONDS`. Display only. |
| `BARS_RETRY_MS` / `DAILY_SETTLED_MINS` | 5 min / 16:30 ET | 1D chart (CHART-TODAY-5M): the prior day's high, low and ATR are used only from daily bars that end on the trading day before and were read after this time that day; older ones are asked for again, at most this often per symbol. Keep the settle time at least the worker's 15-minute bar cache after 16:00. |
| `CARD_CHART_SRC_KEY` | `fvt_card_chart_src_v1` (`quick` default, or `tv`) | Card charts (CARD-CHART, `docs/index.html` `cardChartHtml()`): which chart Lookup shows and "Show chart" opens on Picks, Morning, Watch and Positions cards: the Lookup candle + RS chart ("Quick chart") or the TradingView embed. One saved choice for every chart. Positions draw the trade's entry and current stop, Watch the owner's price level (`posChartLevels()` / `watchChartLevels()`). Display only. |
| `CHART_FLIP_PRELOAD` | `2` | Chart flipper (CHART-FLIP / CHART-FLIP-MORE, `docs/index.html` `chartFlipHtml()`): "▶ Flip N charts" shows one Quick chart at a time in the list's order on Picks (Focus: score; All: bucket → group → least extended), Morning (status buckets, then the chosen sort), the watchlist (your level drawn), Positions (entry + stop drawn), Themes → Leaders (Stocks: RS order; By group: groups' passing stocks), an open Radar row (Leading → Mediocre → Lagging, largest $ volume first) and Lookup's largest stocks of an industry / theme; this many of the next names' bars load ahead. More = smoother flipping, more worker calls. Display only. |
| `CHART_FLIP_MARKS_KEY` | `fvt_chart_flip_marks_v1` | Chart flipper ★ Mark (button or M key): localStorage `{date, tickers}`, ET date; a new ET day reads as empty. The counter (or G, or Done at the end) opens a grid of the list with the marked names: Flip marked, Finviz charts, Copy tickers, Clear marks. Display only, nothing leaves the browser. |
| `SPLIT_EVENTS_PARAM` / `SPLIT_MATCH_MARGIN` / `SPLIT_MIN_FACTOR` | `events=split` / `0.5` / `1.2` | Yahoo split clean-up (SPLIT-ADJ, `scripts/yahoo_splits.py`, mirrored in `worker/src/index.js` `splitAdjustChart`): every Yahoo chart URL asks for split events; a listed split is applied (prices before it ÷ factor, volume × factor) when the gap across it is clearly on the old basis (log-distance to 1/factor < 0.5 × distance to 1). Splits moving the price < 1.2× (stock dividends) are skipped. Measured 2026-12-15 over 2,584 tickers × 2y: 126 listed, 2 real ones left unadjusted (EMBJ 4:1, SPWR 1:35). Lower margin = stricter. Parity: `tests/test_yahoo_splits.py`, `worker/test/bars.test.js`. |
| `PRICE_BREAK_RATIO` / `BREAK_REAL_VOLUME_X` / `BREAK_VOLUME_LOOKBACK` / `BREAK_STALE_SHARE` | `2.5` / `3` / `20` / `0.5` | Bad-data cut (SPLIT-ADJ; `yahoo_splits.break_start()`, PWA `barsAfterBreak()`/`breakIsReal()`, keep equal, test-enforced): a one-session close move beyond 2.5× either way with no listed split is kept when that day's share AND dollar volume are ≥ 3× the median of the 20 sessions before (real news: BMNR, MRNA, NVTS); otherwise (≥ half those sessions had no volume = stale quote, or flat dollar volume = unlisted split) bars start at the jump, the app shows an amber note, and ATRP / `close_spark` / the 21EMA reclaim level read only the bars since (none when too few). Measured: real jumps 13×–7,654× share volume; bad data ≤ 2.3× share or ≤ 1.9× dollar. Before SPLIT-ADJ every 2.5× move cut the history (MRNA lost its 200MA). |
| `LAST_CLOSE_TOLERANCE` | `0.001` | `scripts/yahoo_splits.py` `last_bar_close()` (LAST-CLOSE-PY, 2026-12-16): after the close (and still the next morning) Yahoo can send the day's daily bar with a null close; `clean_chart()` fills it from `meta.regularMarketPrice` when the quote is on the same exchange date and inside the bar's high/low ± this fraction (rounding). Daily bars only. Same rule and tolerance as the worker's `lastBarClose()`. Before it, the radar dropped that session (ending a day behind) and a picks run made then got blank `close_spark`/ATRP. |
| `HOLE_MAX_AGE_DAYS` (scripts/yahoo_splits.py, worker/src/index.js; test-enforced equal) | `7` | BARS-HOLE (2026-12-23): how many calendar days back a finished session that Yahoo's daily feed blanks is rebuilt from its 15-minute bars. The 15-minute request covers 6 sessions, so raising it alone does nothing. Rebuilt volume is approximate. |
| `RS_LINE_MIN_SESSIONS` | `21` | RS line strip under the Lookup price chart (`rsLineSeries()`): close ÷ SPY close by date; a teal dot marks a session at or above every earlier RS value in the pull, once this many values exist. Display only. |
| `RS_LINE_MIN_SCHEMA` | `5` | Radar schema with the RS line fields (`docs/index.html`). Below it: no Leaders RS line toggles (a saved one is switched off), no Picks `RS line high` / `RS high before price` chip (`pickRsLine()`), no Today RS-line count, no Lookup line. Chart strip (`rsLineSeries().lead`, RS-LINE-LEAD): blue dot = an RS high while the close is below its own high in the pull; caption and tap read show `rsLineChange()` (% vs SPY since the first session in view). Display only. |
| `MOM40_MIN_SCHEMA` / `MOM40_CHIP_MAX_RANK` | `7` / `20` | Radar schema with `m40` / `m40r` (`docs/index.html`, MOM40). Below it: no M40 chip, column or filter (a saved filter is ignored on Leaders). Picks rows show "M40 #k" for k ≤ 20. Display only. |
| `RESTED_MIN_SCHEMA` / `RESTED_HISTORY` | `8` / study numbers | `docs/index.html` RESTED-LEG: radar schema with `rested`; the backtest figures the card shows (companies as they were, since 2018: quiet + QQQ above its 200-day 194 trades, +1.06R, 7 in 8 lost; heavy −0.27R; QQQ below its 200-day −0.61R) and `RESTED_BO`, its breakout. From `knowledge/rest_takeoff/results.json`, test-compared; never edit by hand. |
| `LH_MIN_SCHEMA` / `LEADER_HEALTH_HISTORY` / `LH_TOPS` / `LEADER_HEALTH_SCORE` / `LEADER_HEALTH_STOP_WIDTH` / `LH_TODAY_SHOWN` / `LH_NEW_SESSIONS` / `LH_LIVE_SMALL` | `9` / study numbers / tops study / score study numbers / stop-width numbers / `8` / `5` / `30` | `docs/index.html` LEADER-HEALTH: radar schema with `leader_health`; the backtest by green count the card shows (`knowledge/leader_greens/card_numbers.json`, e.g. 4 of 4 green: new high within 120 sessions 70%, final top 19%, tested entry +0.96R; none: 37%, 45%, +0.27R; 3+ green with a stop ≤ 0.5 ATR +1.63R daily, +1.36R hourly); the tops study's readings (`knowledge/leader-tops-2026-12.md`); the leader-health score's tested numbers (`scripts/leader_greens/lh_score_constant.py` on `knowledge/leader_greens/lh_score_card_table.json`, a test checks they're equal: e.g. sessions at +3 vs −2 in a pullback, new high within 120 sessions 76% vs 18%, final top 17% vs 64%, next-session tested entry +1.09R vs +0.35R); the tested entry's R by stop width (`scripts/leader_greens/stop_width_numbers.py` on `knowledge/leader_greens/stop_width.json`, a test checks they're equal: 0.1–0.25 ATR +2.40R, 0.25–0.5 +0.54R, 0.5–1 −0.14R, 1+ −0.49R on daily bars, with the hourly +1.36R and the review's caveats); Today's names per group, the new-break window, the live line's small-n mark. Update with the study. |
| `LE_MIN_SCHEMA` / `LEADER_EDGES` / `EM_INPUT_TEXT` / `EM_TODAY_SHOWN` / `FL_TODAY_SHOWN` | `10` / study numbers / the six inputs' text / `10` / `8` | `docs/index.html` LEADER-EDGES: radar schema with `emergence`, `fallen`, `group_slope`; the tested numbers the three cards and the Ranks pop-up quote (`knowledge/leader_greens/edges/card_numbers.json` from `scripts/leader_greens/edges/edge_card_numbers.py`, a test checks they're equal: e.g. early list 12.2% became 2× leaders vs 1.71%, next prior-day-high break +0.99R vs +0.29R; ex-leader 200-day +0.32R vs +0.04R, noise p 0.11; take-off top 3 −0.12R vs +0.29R (today's companies; the app now shows `EDGE_DATED.gs`, +0.18R vs +0.19R) over 229 take-offs since the 2026-12-25 rule fix); Today's names before Show all. Update with the study. |
| `LH_WON_HALF` / `LH_WON_RS` / `LH_WON_FROM` / `LH_WON_TO` / `LEADER_COMEBACK` / `LH_FIVE_MIN` / `FALLEN_RSL` / `TOP_RS_CHECKS_ACCOUNT` | `0.5` / `70` / `20` / `119` / study numbers | `docs/index.html` ENTRY-PROOFS (`knowledge/entry-proofs-2026-12.md`): the group of broken leaders listed first on Today (share of the drop won back, RS, sessions since the break) and the tested numbers beside it, the ex-leader RS-line sort (its cut is `FALLEN_RSL.cut`) and the checklist's account result. All from `knowledge/entry_proofs/card_numbers.json`: rerun `scripts/entry_proofs/` before changing a cut, then paste what `card_numbers.py` prints. |
| `MODEL_BOOK_URL` / `MODEL_BOOK_ROWS` / `MODEL_BOOK_BEFORE_DAYS` / `MODEL_BOOK_AFTER_DAYS` / `MODEL_BOOK_WINDOW_DAYS` | `data/research/model_book.json` / `30` / `120` / `90` / `790` | `docs/index.html` MODEL-BOOK-LAB: the Lab's model-book list (a `lab.json` section with `book: true`), rows before More, and a run's chart window: days before its start and after its peak, cut to fit the worker's 800-day window. File built by `scripts/leader_greens/export_model_book.py`. |
| `RS_LINE_EMA` | `21` | Span of the dashed EMA on the chart's RS line (`rsLineEma()`, `docs/index.html`, RS-LINE-MA); computed on the whole 1-year pull, then cut to the view. Caption says above/below it. Display only. |
| `PC_TAP_MS` / `PC_TAP_MOVE_PX` / `PC_TAP_APART_PX` | `300` / `8` / `10` | Double-tap a chart for 1M and back (CHART-DOUBLE-TAP, `docs/index.html`): longest a tap is held and longest wait between the two (ms); how far a tap may move and how far apart the two may be (px; keep under 13, one 1M bar on a small phone, or tapping neighbouring bars switches the range). |
| `PC_SEEN_MIN` / `PC_SEEN_MAX` / `PC_SEEN_KEY` | `2` / `400` / `fvt_chart_seen_v1` | "Last looked" shade on daily charts (CHART-SINCE, `docs/index.html`): sessions passed before it shows; symbols remembered; where it is kept on the device. |
| `SALES_MAX` | `30` | Most early sales one position can carry (TRADE-FILLS, `worker-positions/src/sales.js`). Only a payload bound. |
| `PC_STORY_FIT_X` | `1.15` | Your trade on a chart (TRADE-REPLAY, `docs/index.html`): how far the recorded buy may sit outside the buy day's range before the chart counts as split-adjusted (or the date as wrong) and the trade isn't drawn; keep under 1.25, a 5-for-4 split. |
| `PC_ZOOM_MIN` / `PC_ZOOM_PAD` | `5` / `0.05` | Chart zoom (CHART-ZOOM, `docs/index.html`): fewest bars a zoom may show; extra bars each side as a share of the picked days (at least 1). |
| `PC_CTX_N` / `PC_CTX_PX` | `{ w: 104, d: 63 }` / `104` | Linked chart above the full-screen one (CHART-DAILY-WEEKLY, `docs/index.html`): weeks shown over daily, sessions shown over 1D / 5D / 1H; its height in px. |
| `PC_IMG_SCALE` / `PC_IMG_PAD` | `3` / `12` | ⇩ Image on charts (CHART-SHARE, `docs/index.html`): picture pixels per screen pixel, and its margin. |
| `PC_VOL_AVG` / `PC_VOL_AVG_WEEKS` | `20` / `10` | Charts, volume against its average (CHART-VOL, `docs/index.html` `pcVolume`): sessions (weeks on W) before the bar that make the average. Display only. |
| `PC_NEXT_MAX` | `120` | Charts, "what this undercut did next" (PAST-SIGNALS, `docs/index.html`): sessions followed; keep equal to `MAX_HOLD` in `scripts/analyze_radar_stages.py`. |
| `PC_AVWAP_KEY` / `PC_AVWAP_MAX` / `PC_AVWAP_CLS` | `fvt_avwap_v1` / `3` / 3 colours | Anchored VWAP on charts (CHART-AVWAP, `docs/index.html`): device storage key, anchors kept per stock (a new one replaces the oldest), one line colour each. |
| `QT_SESSIONS` / `QT_SLIP` / `QT_HOLD` / `QT_RECLAIM` / `QT_NEW` / `QT_FEW` / `QT_PREFS_KEY` | `252` / `0.02` / `120` / `[4, 10]` / `3` / `10` / `fvt_quick_tests_v1` | ⚡ Quick tests on charts (`docs/index.html`): sessions in a year; ATR lost on each side; longest hold; closes under the 9EMA before a reclaim counts; sessions a trigger stays "new"; trades under which a row says "few"; saved stop and years. The first four also drive `scripts/quick_tests.py`: rerun it for `--years 1` and `5` after a change. |
| `MIN_DOLLAR_VOL` / `DVOL_SESSIONS` / `WARMUP` / `MIN_STOCKS` (`scripts/quick_tests.py`) | `20e6` / `20` / `220` / `1000` | Which stocks count in Quick tests' all-stocks numbers (average dollar volume and over how many sessions); sessions kept before the window for the 200MA; fewer stocks than the last keeps the old file. |
| `PC_AVF_BARS` / `PC_AVF_SWING` / `PC_AVF_BASE` / `PC_AVF_TAG` / `PC_AVF_AWAY` / `PC_AVF_FORGIVE` / `PC_AVF_REACH` / `PC_AVF_MIN_HELD` / `PC_AVF_MAX` / `PC_AVF_CLS` | `504` / `5` / `40` / `0.25` / `1` / `2` / `6` / `3` / `4` / 4 colours | ⚓ Find VWAPs (AVWAP-FINDER, `docs/index.html`): sessions of anchors tried, bars a swing must beat each side, sessions a base high must stand, how near a visit is, how far off a hold is (ATR), closes past the line forgiven, how near price a most-held line must be (ATR), its least holds, lines offered (at most the number of colours). Display only. |
| `PC_CC_CROSS` / `PC_CC_TAG` / `PC_CC_AWAY` / `PC_CC_MIN_HELD` / `PC_CC_FAIL` / `PC_CC_FAIL_SHOW` / `PC_CC_MAS` | `2` / `0.25` / `0.5` / `3` / `20` / `10` / 9EMA, 21EMA, 50MA | Character change on daily charts (CHARACTER-CHANGE, `docs/index.html`): closes in a row that make a cross, how near a visit is (ATR), how far off a hold is (ATR; `PC_CC_AWAY_EMA` `0.3` for the daily 9 and 21EMA), holds that make an average respected, sessions within which a cross back is a failed break, sessions a failed break stays named, averages read. Weekly charts (CC-WEEK): `PC_CC_WEEK_FAIL` 8 and `PC_CC_WEEK_FAIL_SHOW` 4 weeks, `PC_CC_WEEK_MAS` 10, 30, 40-week and 21-week EMA. Display only. |
| `PC_DEEP_DAYS` / `PC_DEEP_PARTS` / `PC_DEEP_OVERLAP` / `PC_REPLAY_KEEP` | `780` / `2` / `14` / `560` | Replay's older days (`PC_REPLAY_MIN_WEEKS` 10 = weeks W needs there; REPLAY-OLDER, `docs/index.html`): calendar days per request (worker limit 800), requests, days two requests share, sessions kept before the day shown (at least 500, or old gaps go missing). |
| `PC_REPLAY_BACK` / `PC_REPLAY_MIN` / `PC_REPLAY_ROOM` | `40` / `60` / `20` | Chart replay (CHART-REPLAY, `docs/index.html`): sessions hidden when no day was picked; earliest session it can start on; sessions the random day leaves, history allowing. |
| `RS_TALL_PX` | `120` | Height in px of the RS panel with ▤ Tall RS on (RS-TALL, `docs/index.html`), which adds the benchmark's own line. Swing lows and highs use `PC_SWING_BARS`. Display only. |
| `RS_PAIR_NEXT` | `10` | Sessions counted after an older SPY / stock pair was confirmed, in the read under the chart (RS-PAIR-HISTORY, `docs/index.html`). Any whole number ≥ 1; fewer are shown when that is all there is. Display only. |
| `RS_STRIP_PX` | `52` | Height in px of the RS strip under every price chart (RS-STRIP, `docs/index.html`). Display only. |
| `PC_FIB_LEVELS` / `PC_FIB_ORDER` / `PC_FIB_MIN_PX` / `PC_FIB_LABEL_PX` | `0.236, 0.382, 0.5, 0.618, 0.786` / `0.618` first / `30` / `9` | Measure's Fibonacci pullback levels (`docs/index.html` `pcFib()`): the levels, which labels win when two would overlap, the smallest drawn move (px) that gets lines, and the least gap between labels (px). A level added to one list must be in the other. Display only. |
| `PC_FIVE_CLOSE_TOL` | `0.1` | 5D chart (CHART-5D, `docs/index.html`): how far a session's last 15-minute trade may be from its daily close before the daily levels are left out (0.1 = 10%). Keep it under the smallest split the worker fixes (1.2×). |
| `HOUR_DAYS` (worker/src/index.js) / `PC_WEEK_LABEL_PCT` (`docs/index.html`) | `21` / `9` | 1H chart (CHART-HOURLY): sessions in `GET /bars?tf=60`; more make the candles too thin on a phone. Least share of the chart width (%) a week needs for its date. |
| `FIVE_DAYS` (worker/src/index.js) | `5` | Sessions in `GET /bars?tf=15`; one more is asked of Yahoo and dropped. The 5D button's name assumes 5. |
| `PC_EARN_RETRY_MS` | 30 s | Earnings mark on charts (CHART-EARNINGS, `docs/index.html`): how long before a failed load of the Picks list, where the date comes from, is asked for again. |
| `PC_DAY_PLOT_PX` | `290` | Price plot height on the 1D chart in px (`docs/index.html`); taller than `PC_PLOT_PX` because 1D has no panels under it. Display only. |
| `PC_READ_MIN_LINES` / `PC_GUTTER_REM` / `PC_PLOT_PX` / `PC_GUTTER_LABEL_PCT` | `3` / `2.6` / `200` / `12 ÷ PC_PLOT_PX` | Price charts (PC-READ-STEADY / PC-GUTTER, `docs/index.html`): lines the scrub read reserves before it measures the tallest day; width of the price gutter right of the bars; price plot height in px (PC-TALL); smallest gap between gutter labels (% of plot height). Display only. |
| `RS_CROSS_HOLD` | `3` | RS strip ▲/▼ marks: a cross of the RS line over its 21EMA shows only if the line stays on the new side this many sessions (newest cross always shows). Display only. |
| `RS_OWN_KEY` / `RS_OWN_KEEP` / `RS_OWN_RE` (`docs/index.html`) | `fvt_rs_own_v1` / `6` / 1–10 letters, digits, `.` or `-` | Any ticker as the RS line's benchmark (CHART-COMPARE, the + beside the pills): where your tickers are saved on the device, how many stay as quick picks, what counts as a ticker (same rule as the worker). |
| `RS_BENCH_KINDS` / `RS_BENCH_KEY` | `['spy','sector','group','own']` / `fvt_rs_bench_v1` | What the chart's RS line divides by (RS-LINE-BENCH, `rsBenchChoices()` / `rsBenchFor()`): SPY, the sector SPDR (`SECTOR_ETFS`), or the industry's closest ETF (`basketEtfFit`). The strip's benchmark button cycles the ones the symbol has; the kind is saved for every chart. Industry/sector come from the Lookup result, today's picks or the member lists. Radar RS facts stay vs SPY. |
| `PICK_FILTER_RSL` | `{high, lead}` | RS-FILTERS (pick filters, Picks + Morning): RS line vs SPY at a 52-week high (`high`, before-price included) / before price (`lead`), from the radar via `pickRsLine()`; OR within, hidden until the radar has schema 5. Same row: `minVsSpy` = the row's % minus SPY's, in points, over `vsSpyTf` (may be negative). Not tunable. |
| `TREND_EMA_FAST` / `TREND_EMA_SLOW` / `TREND_RISING_LOOKBACK` / `TREND_MIN_BARS` | `9` / `21` / `5` / `63` | `scripts/price_history.py` (TREND-PICKS, 2026-12-17): per-pick facts for the Top-RS entry read, from the same 1y Yahoo pull as ATRP/RMVP (`trend_read`). EMA spans (recursive, seeded with the first close); an EMA is "rising" when above its value 5 sessions earlier; fewer than 63 bars = no read. Written to DERIVED `data/picks/trend_latest.json` (`TREND_JSON_NAME`; per ticker `e9`, `e9_up`, `e21`, `e21_up`, `atr`, `low`, `close`, `prior_low`, `uar_pdl` = last low < prior low and last close > prior low, `stop_atr` = (close − low)/ATR). PWA shows them on Top-RS rows only. Display only. |
| `TREND_EMA_10` / `TREND_SMA_LEN` / `TREND_ADR_BARS` / `TREND_PEAK_BARS` / `TREND_FIRST_PEAK_ATR` | `10` / `50` / `20` / `20` / `2.0` | `scripts/price_history.py` (TOP-RS-SCORE, 2026-12-17): checklist facts in `trend_read` — `adr20_pct`, `ext21_atr`/`ext9_atr`, `stop_pct`, `uar_e9/e10/e21/s50`, `uar_any`, `peak21_atr20`, `first21` (a U&R of the EMA21 after a ≥ `TREND_FIRST_PEAK_ATR` ATR stretch above it in the prior `TREND_PEAK_BARS` bars, no low at/under the EMA21 since the peak). Thresholds are PWA constants (`TOP_RS_CHECK_*`). |
| `TOP_RS_STALE_WINDOW` | `20` | `scripts/collect_picks.py` (TOP-RS-SCORE): `top_rs_days20` in `trend_latest.json` = how many of the last 20 picks dates (today included) a ticker was on the Top RS list; the PWA's stale check reads it. |
| `DVOL_SESSIONS` / `DVOL_MIN_BARS` | `20` / `15` | `scripts/price_history.py` (TOP-RS-CHIP-FACTS, 2026-12-17): `dvol20_m` = mean close × volume over the last 20 sessions in $M (fewer than 15 volume bars = null), per ticker in `data/picks/trend_latest.json` next to `rs` (RS rating 1–99 from `radar_recent.json`, the prior session) and top-level `rs_date`. Shown as a neutral chip on every Picks row and Morning card. Display only. |
| `TOP_RS_CHECK_RS` / `TOP_RS_CHECK_DVOL_M` / `TOP_RS_CHECK_ADR` / `TOP_RS_CHECK_STOP_PCT` / `TOP_RS_CHECK_EXT21_ATR` / `TOP_RS_CHECK_CLUSTER_MAX` / `TOP_RS_CHECK_STALE_DAYS` | `98` / `175` / `3` / `1` / `0.45` / `2` / `17` | PWA Picks (TOP-RS-SCORE, 2026-12-17): the six checks behind the "✓ 5/6 checks" pill on Top RS rows and the Checklist in the expanded card: RS rating, 20-day $ volume ($M/day), ADR %, stop % of price (only on a U&R day), ATR above the 21EMA (or a first 21EMA pullback), crowded (more than N Top RS rows in an industry) / stale (on the list N of the last 20 dates). Edit in `docs/index.html`; facts only, no scoring effect. `TOP_RS_CHECKS_HISTORY` (CHECKS-RESULT, 2026-12-24) holds the tested result shown on the chip and Checklist (fixed figures, see docs/CLAUDE.md). |
| `TOP_RS_TB_RS` / `TOP_RS_TB_STOP_PCT` / `TOP_RS_TB_TTS_MAX` / `TOP_RS_TB_MKT_PTS` / `TOP_RS_TB_MKT_SESSIONS` | `99` / `3.4` / `47` / `0.5` / `10` | PWA Picks (TOP-RS-TIEBREAKS, round 4, `knowledge/rs-lab-round4-2026-12.md` § 4): the four tiebreak facts on Top RS rows ("+n/4" on the checklist pill, a Tiebreaks block when expanded): RS rating at least N; stop at least N % of price (U&R day only); trend template passing fewer than N sessions in a row (radar `tts`, written to `trend_latest.json` by `merge_rs_dvol`); market-wide template share up more than N points over M sessions (`radar_waves.json` `market`). Edit in `docs/index.html`; facts only. |
| `MARKET_SEGMENT_LABEL` / `MARKET_AMBER_SEGMENTS` | labels / `ftd_only`, `neither` | PWA market reminder line (MARKET-REMINDERS, 2026-12-17) on Picks, Morning, the "I took it" sheet and Today: wording of each `groups.segment` and which segments (plus both indices in Webster trouble) get the amber left border. Display only. |
| `LAB_URL` | `data/research/lab.json` | PWA Lab tab (LAB-TAB, 2026-12-17): backtest findings rendered from this file (schema in `docs/CLAUDE.md`), loaded on first open. Research only. |
| `LAB_CAPTION` | "Backtests on 10 years of daily bars. Research only: past results, not advice." | PWA Lab tab: fixed caption under the title on every load (not from lab.json). |
| `LAB_WRAP_CHARS` | 40 | PWA Lab tab: a table cell longer than this many characters wraps instead of widening the table. |
| `LAB_TRADES_URL` / `LAB_LIVE_URL` | `data/research/lab_trades.json` / `lab_live.json` | PWA Lab tab (LAB-LIVE, 2026-12-23): the trades behind the findings (10 years) and the newest ones + tonight's list, both from `scripts/lab_trades.py`; loaded when the Lab opens. |
| `READ_URL` / `KNOWLEDGE_URL` / `READ_TOPICS` / `READ_SEEN_KEY` | `data/research/reading.json` / `knowledge/` / 5 chips / `fvt_read_v1` | Lab → Reading (LAB-READING, 2026-12-30): the list, the folder the write-ups are read from, the filter chips (= `TOPICS` in the script), and what was opened on this device. |
| `WORDS_A_MIN` / `LEAD_MAX` / `TOPICS` / `TOPIC_OF` / `SKIP` | 220 / 210 / 4 topics / by file name / 3 docs | `scripts/build_reading.py`: reading speed behind "4 min", longest teaser, topics, which topic a study gets, dated docs left out. |
| `LAB_TABS` / `LAB_NEWEST` | 6 sub-tabs / `4` | Lab tab (LAB-TABS, 2026-12-29): sub-tabs a finding's `topic` in `lab.json` picks; newest findings linked from Tonight. |
| `LAB_ROWS` / `LAB_RECENT` / `LAB_NOW_MAX` / `LAB_THIN_N` | `5` / `10` / `8` / `30` | Lab tab: trades listed before "More"; sessions back that count as "entered lately"; names shown before "All"; a cutoff box with fewer trades than this is dim. Display only. |
| `LAB_CHART_BEFORE` / `LAB_CHART_AFTER` / `LAB_VIEW_BEFORE` | `430` / `45` / `45` | Lab trade charts: calendar days fetched before the entry / after the exit (with a 120-session trade, stay under the worker's `WINDOW_MAX_DAYS`), and sessions before the entry in the first view. |
| `LAB_CK` / `LAB_TB` / `LAB_SLIP_ATR` | see code / see code / `0.02` | Lab tab: the checklist, tiebreaks and slippage as studied; must equal `CK` / `TB` in `scripts/lab_trades.py` and `SLIPPAGE_ATR` (tested). |
| `LAB_SCORE_KEY` / `LAB_SEEN_MAX` | `fvt_lab_practice_v1` / `300` | Lab practice score on this device (localStorage) and how many setups it remembers so they don't repeat. |
| `LIST_N` / `LIST_N0` / `STOP_CAP_ATR` | `30` / `20` / `1.0` | `scripts/lab_trades.py`: which U&Rs become rows (Top N by the prior session's RS / by the same day's RS; stop at most this many ATR). Changing one needs a full `build`. |
| `LIVE_KEEP_SESSIONS` / `LIVE_FOLD_SESSIONS` / `LIVE_RANGE` / `MIN_SYMBOL_SHARE` | `130` / `170` / `2y` / `0.9` | `scripts/lab_trades.py` nightly run: sessions kept in `lab_live.json` (must exceed `MAX_HOLD` 120), the length at which closed rows move to `lab_trades.json`, Yahoo range, and the share of symbols below which the old file stays. |
| `WINDOW_MAX_DAYS` / `WINDOW_CACHE_SECONDS` / `WINDOW_SETTLED_DAYS` | `800` / 7 days / `5` | `worker/src/index.js` `/bars?t=X&from=…&to=…`: longest past window, how long a finished one is cached, and how old it must be to count as finished. |
| `MS_EMA_SPAN` / `MS_SMA_LEN` / `MS_RISING_LOOKBACK` | `21` / `50` / `5` | `scripts/market_state.py` (MARKET-STATE, 2026-12-17): SPY/QQQ uptrend = close > EMA21, EMA21 rising, EMA21 > SMA50, SMA50 rising (rising = above its value 5 sessions earlier). Written with the follow-through state to DERIVED `data/picks/market_state.json` (`MARKET_STATE_JSON_NAME`; workflow step in `collect_picks.yml`, `continue-on-error`). Today tab shows facts only. |
| `FTD_DD` / `FTD_MIN_DAY` / `FTD_UP_PCT` / `FTD_WINDOW` / `PEAK_WINDOW` / `PEAK_MIN` | `0.08` / `4` / `1.25` / `40` / `252` / `60` | `scripts/market_state.py` follow-through-day state machine: a correction starts at a close 8% under the 252-session closing high; follow-through = day ≥ 4 of the rally attempt (day 1 = the low close), close ≥ +1.25% on volume above the prior day's; "ftd" lasts 40 sessions (day 1 = the FTD day) and ends on a close under the rally low (back to correction); after the window it is "post" until a new closing high resets to none. `MARKET_STATE_SETTLED_ET` 16:15 ET: a bar dated today is dropped before then. |
| `MS_SMA50_LEN` / `WB_MIN_DAY` / `WB_UP_PCT` / `WB_PEAK_WINDOW` / `WB_PEAK_MIN` / `WB_PINK_CLOSE_POS` | `50` / `4` / `1.0` / `252` / `60` / `0.5` | `scripts/market_state.py` (MARKET-REMINDERS, 2026-12-17): the Webster state machine per index (`webster_states`; port of `knowledge/picks-sources/lab.py` `webster`, defaults pre="ma", pink, volume, line = the FTD day's low, each qualifying day 4+ moves the line): up / out / rally / ftd / trouble, `above_sma50` fact. Constants are the locked spec; retuning them changes the Lab study's definition. |
| `MS_SMA200_LEN` | `200` | `scripts/market_state.py` RESTED-LEG: per index `above_sma200` / `sma200` (null under 200 closes). The rested-leg card and Today card read QQQ's. |
| `MY_UP_REBOUND_DD` / `MY_UP_REBOUND_LOOKBACK` | `0.08` / `60` | `scripts/market_state.py` `groups` object: `my_up` = SPY and QQQ above their 50SMA, or either index closed ≥ `MY_UP_REBOUND_DD` under its 252-session closing high within the last `MY_UP_REBOUND_LOOKBACK` sessions and now closes above a rising EMA21; `up_or_ftd` = an uptrend or an `ftd` state; `segment` = both / ftd_only / up_only / my_up_only / neither. |
| `OB_RSI_N` / `OB_RSI_LEVEL` / `OB_CALM_SESSIONS` / `OB_DROP` / `OB_INDEX` | `14` / `70` / `120` / `0.08` / `QQQ` | `scripts/market_state.py` (TWIN-DISPLAY, 2026-12-21): top-level `qqq_overbought` in `market_state.json` = on when QQQ's Wilder RSI(14) is above 70 at the close and QQQ hasn't closed 8% under its 252-session closing high for more than 120 sessions (`rsi14`, `pct_below_high`, `sessions_since_drop`, `since_drop_capped` when no drop is in the 2-year pull, `on_sessions`). The tested setting of `knowledge/market-breadth-study-2026-12.md` § 4b–4c; retuning it changes what the app's card reports as tested. |
| `PB_WINDOW` | `20` | `scripts/market_state.py` (BILLBOARD-WATCHLIST, 2026-12-23): top-level `qqq_pullback` in `market_state.json` = on when QQQ's last close `OB_DROP` (8%) under its 252-session closing high is this many sessions back or fewer and QQQ closes above its 200-day average (`MS_SMA200_LEN`). The tested setting of the same study's § 4d; retuning it changes what the Billboard reports as tested. |
| `PICK_FILTER_RMVP_SIDE` / `PICK_FILTER_RMVP_SIDE_DEFAULT` | `{any, under, over}` / `any` | RMVP-FILTER (pick filters, Picks + Morning): `rmvpMaxAtr` N keeps a row only when a live RMVP pivot (`rmvp_latest.json`) is within N ATR of the row's Price (Morning: live) on the chosen side: `under` = pivot at/above the price, `over` = pivot below it, `any` = either (`rmvpFilterDist()`). `rmvpEma21` (checkbox) counts only pivots with the `ema21` flag (within 0.5 ATR of the 21EMA at the coil's end). No read / no live pivot = hidden. With the filter on, the row chip shows that side's nearest pivot. Not tunable. |
| `PICK_FILTER_VS_SPY_TF` / `PICK_FILTER_VS_SPY_TF_DEFAULT` | `{day, week, month}` / `month` | RS-TF (2026-12-16): window of the pick filter "vs SPY ≥ N pts". 1W/1M = Finviz Perf Week/Month minus SPY's at the same EOD date; 1D = the day's % (Morning: same scrape). Change the default in `docs/index.html`. |
| `RMVP` (PWA) / `RMVP_*` (`scripts/rmvp.py`) | gauge 5 bars, ADR 20, tight < 3.0, bar < 2×ADR, ≥ 3 bars, last 12 kept, gap-merge 2, event 3%, freeze +1.5×ADR / −1.0×ADR, merge 0.3% & 30 bars, 2 shown, stale 65, width K = 3/√5, 21EMA flag 0.5 ATR | RMVP pivots on every price chart (RMVP-CHART, `rmvpLevels()`): the owner's locked RMVP spec (2026-10-10). Changing any value takes the read off the owner's spec. JS ↔ Python parity in `tests/test_rmvp.py`; the Python port matched the owner's original `rmvp.py` on 438 cases. Research use: `analyze_r_expectancy.py` setups `rmvp*`. |
| `RSI_PERIOD` / `MACD_FAST` / `MACD_SLOW` / `MACD_SIGNAL` / `EXT50_DOT_ATR` / `IND_PANEL_PX` (PWA) | `14` / `12` / `26` / `9` / `7` / `44` | Price chart indicators (CHART-IND, 2026-12-21; `rsiSeries` / `macdSeries` / `ext50Series` in `docs/index.html`): Wilder RSI length; MACD fast/slow EMA spans and signal span; yellow dot over a bar whose close is ≥ N ATR (Wilder 14) above the 50SMA, the live bar included; height of each RSI / MACD panel in px. Panels and the 9EMA are opt-in legend toggles saved in `fvt_chart_overlays_v1`. Display only. |
| `GAP_LOOKBACK_SESSIONS` / `GAP_MAX_SHOWN` / `GAP_MIN_ATR` / `GAP_RULE` / `GAP_MODEL` (PWA + `scripts/drendel_gaps.py`) | `500` / `8` / `0` / `"close"` / `"close"` | Gap zones (DRENDEL-GAPS; DRENDEL-SPEC rewrite 2026-12-18, `gapZones()` / `gap_zones()`): up gap = Low > prior Close, down gap = High < prior Close; after that only daily CLOSES change a gap (close inside shrinks it to that close, close past the prior-close anchor closes it, a wick test leaves it); an open gap drops off after 500 sessions; the chart draws the 8 nearest; 0 = no size floor. `GAP_RULE` `"high"` = classic gap vs the prior high/low (research). `GAP_MODEL` `"wick"` = the first TradingView-text port (intraday fills), study only. |
| `GAP_NEAR_ATR` / `GAP_FAST_FILL` / `GAP_BASE_TESTS` (`scripts/drendel_gaps.py`) | `0.25` / `2` / `2` | Spec §7 defaults: fast fill = a gap closed within 2 sessions; base gap = a support gap with 2+ tests (reference only: no flag is computed; the app shows the test count).  `gap_context()` → `trend_latest.json` `gap_ctx` "near": the last low within this many ATR of an unfilled up-gap zone without a reclaim. The gap study's confluence band (`analyze_gap_zones.py` uses the same constant). |
| `GAP_CHIP_RES_ATR` (PWA) | `3` | Picks ▭ gap chip (`gapPickChipHtml`): shows "down gap N ATR above" only when the nearest unfilled down gap is within this many ATR (the study's overhead bucket); on its own only on a U&R day. Display only. |
| `TOP_N` / `RECENT_SESSIONS` / `MAIN_FROM` / `BASE_MAX` / `BREAK_GRACE` / `ON_BARS` / `ON_BAND_ATR` / `CLUSTER_ATR` / `RMVP_NEAR_ATR` / `FIB_MIN_ATR` / `FIB_BARS` / `SWING` / `DIV_LOOK` (`scripts/analyze_entries_exits.py`), `HIGH_BARS` / `MIN_SIDE` (`scripts/analyze_uar21_pullback.py`), `MIN_N` / `NOISE_RUNS` / `DAY_BINS` / `STOP_BINS` / `SLOPE_BINS` (`scripts/entries_exits_report.py`) | `30` / `25` / `2022` / `20` / `5` / `5` / `0.75` / `1.0` / `1.0` / `5.0` / `60` / `2` / `60`, `40` / `400` / see code / see code / see code | Entries × exits study (ENTRY-EXIT-WIDE, research only): list size, how long a stock stays on the "recent" list, first year of the main window, most closes under an average that still count as a base, sessions a base-high break stays valid, and marker definitions. Change and rerun build + report. |
| `RUNS` 20,000 / `BIG_R` 5 / `STOPPED_R` −0.8 / `BLIND_K` 5 / `BLIND_FROM` 2020 / `BLIND_TOP` ⅓ (`scripts/analyze_feature_split.py`); `RS_LIST_N` 30 / `MIN_GROUP` 5 (`scripts/feature_library.py`) | in file | Winners-vs-losers study: shuffles, what counts as a big winner or a stop-out, the blind test | Research only. Keep `RUNS` at 50× the number of features or more |
| `SLIPS` / `SLIP_OUT` / `SCALE_TOL` / `RANGES` (`scripts/analyze_ma_cross.py`), `RUNS` / `R_CAP` (`scripts/analyze_reclaim_watch.py`) | `0.02, 0.05, 0.10` / `0.02` / `0.02` / `730d`, `60d`; `4000` / `10` | Reclaim study (RECLAIM-WATCH, research only): slippage in ATR on the way in and out, how far a day's intraday close may sit from the daily one, how much intraday history to fetch; shuffles per line and the cap on winners in one check. Change and rerun. |
| `NOISE_SHUFFLES` / `SWITCH_R` / `CONTROL_SHARE` / `TOPN` / `MAX_HOLD` / `SLIPPAGE_ATR` (`scripts/analyze_gap_zones.py`) | `500` / `5` / `0.03` / `(20,30,50)` / `120` / `0.02` | Gap study (research only): noise band draws for section G, 21EMA→50SMA switch at +5R, control share, lists, max hold, slippage per side in ATR. Same values as the setup ledger. `knowledge/gap-zones-study-2026-12.md`. |
| `MA_TAG_BAND_ATR` / `MA_TAG_STOP_ATR` (PWA + `scripts/ma_tags.py`) | `0.25` / `0.1` | MA tag / daily U&R triangles on price charts (`maTagEvents()`): tag = Low at or under MA + 0.25 ATR (it may trade under the MA) and Close > MA; U&R = a tag after ≥ 1 close below; stop = lowest Low − 0.1 ATR. Touch tags faint, undercut tags and U&R solid. 21EMA and 50MA only. Owner's locked tag spec (2026-10-05) minus its lower bound (MA-TAG-UNDERCUT, 2026-12-15: the locked rule missed 57% of the owner's best-setup entry days; `ma_tag_events(rule="locked")` keeps the original for research). |
| `EC_EDGES` / `EC_SAME` / `EC_CLOSE_TOL` (`docs/index.html`) | six edges / `0.0005` / `0.02` | Which Live edges a stock's charts draw (not weekly, Replay or a stock you hold), and how close two prices must be to share one line. A chart whose close on the list's date is more than `EC_CLOSE_TOL` off the list's (a split since) draws none. A new edge in `edge_board.py` needs its id here and a baseline in `ebEdges()`. |
| `MA_TAG_RECENT` / `CHART_OVERLAYS_KEY` | `10` / `fvt_chart_overlays_v1` | Lookup "This stock" card "Last MA tag" row looks back this many sessions; legend toggles for the RMVP / MA tag overlays are saved under this key (default both on). Tags on a last bar still trading (today, before 16:00 ET, `barsLastIsOpen()`) are left out. |
| `SECTOR_ETFS` | 11 Select Sector SPDRs | Closest ETF card on a sector lookup (GROUP-ETF, `groupEtfChoices()`): Finviz sector → SPDR. Mirror of the Select Sector SPDR rows of `data/etf_overrides.csv` (`tests/test_pwa_group_etf.py` checks). Industries/themes use `basket_etfs.json` with the `BASKET_ETF_MIN_R` rule. |
| `ETF_BOARD_KINDS` / `ETF_BOARD_PREFS_KEY` | 7 pills / `fvt_etf_board_prefs_v1` | Themes → ETFs (ETF-BOARD, `etfBoardRows()`): filter pills (All, Closest to a group, and the `ETF_GROUPS` kinds); ranks are within the chosen set. Return windows, rank-change choices and line length reuse `THEME_RANK_WINDOWS` / `THEME_RANK_BACKS` / `THEME_RANK_SPARK_SESSIONS`. Saved choice key. Display-only. |
| `ETF_OVERLAY_SESSIONS` / `ROTATION` | `63` / `{ema 10, sma 40, mom 5, tail 5, step 5, max 12, sectors: 11 SPDRs}` | ETF charts (ETF-CHARTS): sessions in the group-vs-its-ETFs % change chart (Radar row, Lookup Inside, Lookup on an ETF; ≤ 83, `etf_board.json` holds 84 closes), and the Themes → ETFs Rotation view vs SPY: RS-Ratio = 100 × EMA(RS, ema) ÷ SMA(RS, sma), RS-Momentum = 100 × RS-Ratio ÷ RS-Ratio `mom` sessions back, `tail` points `step` sessions apart (needs sma + mom + (tail−1)·step ≤ 84 closes), `max` dots for a big set, `sectors` drawn for the Sectors pill. Display-only. `ETF_OVERLAY_WINDOWS` (ETF-CHARTS-2): the chart's 1M (21, default, same as the Closest ETFs chips) / 3M (63) pills; under Sort → Rank a set bigger than `max` draws the best `max`/2 and worst `max`/2 by return. |
| `TODAY_LEADERS_SPARK` | `40` | Today tab "Trend template" line (LEADERS-TAPE, `docs/index.html` `renderTodayLeadersLine()`): sessions in its count spark. The line and the Picks `TT n/m` chip read `radar_waves.json` `market` / `tt_now` (`scripts/theme_radar.py` `waves_payload`). Display-only. |
| `SCREEN_EXT_MAS` / `SCREEN_EXT_UNITS` / `SCREEN_EXT_UNIT_DEFAULT` / `SCREEN_LEVELS_MIN_SCHEMA` / `PICK_EXT_KEYS` / `LEADERS_EXT_KEYS` / `PICK_RADAR_MAS` / `SCREEN_EMA_SPANS` / `SCREEN_RANGES` / `PICK_RANGE_KEYS` / `LEADERS_RANGE_KEYS` / `SCREEN_LISTS` / `SCREEN_FLAGS` / `LEADER_SCANS_KEY` / `PICK_PRESETS_KEY` / `SCREEN_SCANS_MAX` / `SCREEN_SCAN_NAME_MAX` | 9/21 EMA, 10/20/50/200 SMA / `atr`, `pct` / `atr` / `6` / `e9,e21,s10,s20,s50,s200` / `e9,e21,s10,s50,s200` / `e9,e21,s10,s200` / `e9:9, e21:21` / rs, tt, tts, rsloff, r3, r10, vr, adr, dh / all but adr / rsloff, r3, r10, vr, adr, dh, m40r, vd, mc / Leading, Mediocre, Lagging / stk, ins, nr7 / `fvt_leader_scans_v1` / `fvt_pick_presets_v1` / `12` / `32` | Free-form screens (SCREEN-EXT, `docs/index.html` SCREEN core): which MAs take a min/max distance (ATRs or %) on Picks/Morning and Themes → Leaders, the radar schema that carries the levels (`c`/`atr`/`adr`/`e9`/`e21`/`s50`; older files switch those filters off), which Picks MAs come from the radar (EMAs rolled one session forward with the card's price when the radar is a session older), which radar ranges each screen offers, the list names, the last-bar facts (all must hold), the localStorage keys for Picks presets and Leaders saved scans, and their caps. Display-only; the owner types every value. `LEADERS_TOP_RANGES` (`mc`): the ranges Leaders shows beside RS and $ volume instead of under "MA distance, ranges". |
| `SIG_NEAR` (`docs/index.html`) | RS 5, 1 ATR, 5% of price, 2 places, correlation 0.1, trend rank 0.05, best boxes 2 ATR | How near a stock must be, on the one condition it misses, to show as "close" to an edge. Wider lists more names; what each distance was worth is `SIG_TURNED`, measured by `scripts/analyze_close_names.py` (its `BINS`, `WITHIN` 1–20 sessions, `FRESH` 10 evenings): rerun it before changing the table. `SIG_SHOWN` 8 and `SIG_MINE_SHOWN` 6 = names shown before "Show all". |
| `SCREEN_TESTED` / `SCREEN_TESTED_ROWS` | 5 rows | Themes → Leaders switches for the night's tested lists (`tested[]` in a screen, AND, through `screenTestedPass`). Row `b` (`SCREEN_TESTED_EITHER`, CC-TWO-STEP) = the two steps of a bullish 50-day change, "1 · Broke above" and "2 · Now support": both on = either; `CC_STEP2` = step 2's study numbers. Each `pick(block)` must use the same rule as that list's own card. Needs `radarName`'s `on`; `scan_alerts.js` runs the same code, so anything a `pick` calls must be lifted there too. `tested` is stored only when used, so older scans keep their key. |
| `DEFAULT_POSITIONS_API` / `REQUEST_TIMEOUT_MS` | `https://finviz-positions.salmonbaby8.workers.dev` / `30000` | Nightly scan-alert evaluator (`scripts/scan_alerts.js`, SCAN-ALERTS): the worker it reads alerting scans from (`GET /scans/defs`) and posts matches to (`POST /scans/results`), overridden by the `POSITIONS_API` env var (the workflow passes the `POSITIONS_WORKER_URL` secret); per-request timeout. Runs in `theme_breadth.yml` after a successful radar run. |
| `SCANS_MAX_PER_USER` / `SCAN_MAX_SYMS` / `SCAN_ALERT_MIN_COVERAGE` / `SCAN_PUSH_NAMES_MAX` | `12` / `3000` / `0.98` / `5` | Scan alerts on the worker (`worker-positions/src/scans.js`): most saved scans kept per user (same as the PWA's `SCREEN_SCANS_MAX`), most tickers accepted per scan result, the share of radar names that must have priced before a push goes out (below it the night is skipped and nothing is stored), and how many new names each scan lists in the combined push (the rest are counted). See `planning/scan-alerts.md`. |
| `LEADERS_TT_CHOICES` / `LEADERS_NEW_CHOICES` / `LEADERS_FRESH_SESSIONS` / `LEADERS_RS_CHOICES` / `LEADERS_OFFHIGH_CHOICES` / `LEADERS_DV_CHOICES` / `LEADERS_BACKS` / `LEADERS_MIN_NAMES` / `LEADERS_CHIPS_SHOWN` / `LEADERS_STOCKS_MAX` / `LEADERS_SPARK_SESSIONS` / `LEADERS_PREFS_KEY` / `LEADERS_MIN_SCHEMA` | `[0,6,7,8]` / `[0,5,10,20]` (sessions) / `5` (amber "Nd" on fresh passers) / `[0,70,80,90]` / `[0,5,15,25]` / `[0,20,100]` ($M) / `[5,10,20]` / `5` / `8` / `50` / `40` / `fvt_leaders_prefs_v1` / `4` | Themes → Leaders (LEADERS, `docs/index.html` `leaderPass()` / `leaderGroups()`): screen inputs (0 or blank = Any; since SCREEN-EXT 2026-12-17 RS / off high / $ vol / passing take any number and these lists are only suggestions, template stays pills; template = criteria met of 8, "Passing ≤ Nd" = template passed for at most N sessions in a row, from the radar name field `tts`; `TT_CRITERIA` labels the 8 checks in the "What's the trend template?" panel, bit order = `ttm`), change-vs choices (only for the template-alone or new-highs-alone screens, which the radar stores per session), groups below 5 screened members sort last by Share, chips per group row, Stocks rows before Show all, count-line length, saved prefs key, and the radar schema that carries `rs`/`tt`/`h52`/`nh` (older files show a wait line). Display-only. |
| `RADAR_LIST_MAX` / `RADAR_LIQUID_M` | `25` / `500` | Radar rows before "Show all"; member chips with $500M+/day average volume are drawn brighter. Display only. |
| `RADAR_RET_SESSIONS` / `RADAR_WEAK_LAG_SHARE` / `RADAR_SORT_MIN_NAMES` | `21` / `0.5` / `8` | Radar order (RADAR-ORDER, `docs/index.html` `radarOrder()`): each row shows its basket return over 21 sessions (1M); on the ⚡ ◆ ★ Leading % sorts a group whose 1M is under the median group's AND has more than half its stocks Lagging sorts after every other group (owner rule: prune only when a group fails relative strength and absolute trend; demoted, never hidden); Leading % and 1M sorts put groups with under 8 stocks read last, and every sort breaks ties toward 8+ stock groups, then the better 1M. Display-only. |
| `TAPE_LEADERS_N` | `5` | Market tape rotation chips: how many industries in each of the "Gaining strength vs own trend" (top by `regime_short_long`) and "Fading vs own trend" (bottom) rows. Display-only. NEW / Nd streak badges compare against the same N on prior sessions. |
| `REGIME_THRESHOLD` | `0.15` | Boundary between Emerging/Established/Fading buckets in Rotation view. Groups with `\|regime\| > 0.15` get a colored section header and card color; within ±0.15 = Established. |
| `ACCEL_STRONG` | `0.08` | `momentum_accel` threshold for the double-arrow badge (▲▲ building / ▼▼ fading). |
| `ACCEL_SLIGHT` | `0.02` | `momentum_accel` threshold for the single-arrow badge (▲ / ▼). Values within ±0.02 show no badge. |
| `SLOPE_STRONG` | `0.05` | `rank_trend_slope` threshold for the double-arrow glyph (↑↑ / ↓↓) on Today cards. |
| `SLOPE_SLIGHT` | `0.01` | `rank_trend_slope` threshold for the single-arrow glyph (↑ / ↓). Values within ±0.01 show `~`. |
| `RS_STRONG` | `2.0` | RS spread (pp vs S&P) threshold for the strong badge (deep green / deep red) in the vs Market tab and Today cards. |
| `RS_SLIGHT` | `0.5` | RS spread threshold for the mild badge (green / orange). Within ±0.5pp → neutral chip. |
| `RS_TF_DAYS` | `{week:5, month:21, quarter:63, half:126, year:252}` | vs Mkt RS strength / Leading-Lagging (RS-SPARSE): trading days per timeframe. Each `rs_X` spread is scaled to one month as `rs_X × sqrt(21 / days)` before averaging. Computed client-side from columns already in `deltas.csv`, no CSV column. |
| `RS_SHORT_TFS` / `RS_LONG_TFS` | `['week','month']` / `['quarter','half','year']` | Which scaled spreads make up the "recent" and "long-term" sides of the Leading / Emerging / Weakening / Lagging split. Each side is "ahead" when its mean is above 0 (above SPY). YTD is excluded (its length changes through the year). |
| `RS_STRENGTH_BAR_MAX` | `10` | Display only: month-scaled pp at which the vs Mkt diverging bar is full (~90th percentile of recent spreads, Oct–Nov 2026). |
| `ROTMAP_TRAILS` | `{5:1, 10:2, 20:4}` | Display only: vs Mkt Map trail lengths (sessions) → plot every Nth session, so longer trails stay ~6 points. Default `ROTMAP_DEFAULT_TRAIL` = 10. |
| `ROTMAP_AXIS_QUANTILE` / `ROTMAP_AXIS_PAD` / `ROTMAP_AXIS_MIN` | `0.95` / `1.15` / `2` | Display only: Map axis half-width = 95th pct of \|value\| × 1.15, at least 2pp; points beyond are pinned to the edge, hollow. |
| `ROTMAP_LABEL_MAX` / `ROTMAP_MOVED_SHOWN` | `16` / `10` | Display only: chars of a name beside its dot; "changed quadrant" rows before "Show all". |
| `TAB_SCROLL_MARGIN_PX` | `24` | Display only: space left beside the active tab when the phone tab bar scrolls it into view. |
| `GROUP_MAP_METRICS` | 9 pills | Strength → Map (GROUP-MAP): colour choices — return 1D/1W/1M/3M/6M/YTD (`perf_*`, snapshots), `rs_month`, `rank_week_delta_5d`, `rank_month_delta_20d` (deltas). Add a pill by adding a row `{id, label, col, src, unit, name}`. |
| `GROUP_MAP_COLOR_QUANTILE` / `GROUP_MAP_SCALE_MIN` | `0.9` / `{'%':1, pp:1, places:5}` | Display only: Map tiles reach full colour at the 90th percentile of \|value\| across industries (outliers clamp), never below the unit's floor (a flat day stays grey). |
| `GROUP_MAP_HEIGHT_RATIO` / `GROUP_MAP_HEADER_PX` / `GROUP_MAP_EXTREMES_N` | `1.7` / `15` / `5` | Display only: Map height ÷ width (taller = bigger tiles, more labels fit), sector name strip height, Highest / Lowest chips under the map. |
| `GROUP_MAP_PREFS_KEY` | `fvt_group_map_prefs_v1` | localStorage key for the Map's colour pill and Size (Equal / Market cap). |
| `QS_MAX` / `QS_SCREENS` | `{ticker:6, group:6, screen:4}` / 24 screens | Quick search (QUICK-SEARCH, header 🔍, `/`, Ctrl/⌘-K): rows per kind in the results, and the app screens it can open (label, extra `keys` words, tab + sub-view). Add a screen by adding a row; `tests/test_pwa_quick_search.py` checks every tab/selector exists. |
| `MOVERS_LIST_MAX` | `10` | Display only: max rows in each Movers list. Gainers hold only groups that moved up, losers only groups that moved down (MOVERS-SPLIT). |
| `BREADTH_GATE_TFS` | `{month, quarter, half, ytd}` | Lookup card "Raw Perf" dot row: which of the 6 displayed timeframes (`week, month, quarter, half, ytd, year`) count toward the "All green" verdict. Week and year render as dots but don't gate — see `knowledge/decisions/ADR-003-breadth-excludes-week.md`. |
| `SIGNAL_WEIGHTS` | see code | Lookup tab SIGNAL card (`groupSignal()`) per-factor weights: `momentumConfirmed 0.30`, `rsConfirmed 0.30`, `rankDeltaShort 0.15`, `regime 0.15`, `breadth 0.10`. A factor is skipped (weight renormalized away) when its source column is null, so missing data never fabricates a fake neutral score. |
| `ROTATION_CHIP_TOP` | `14` | Movers cards (NH-CHIP-1, 2026-12-10): show a teal "Rotation #N" chip when the group ranks N-th by `regime_short_long` among its peers today and N ≤ this. Mirrors `ROTATION_SLOTS` (14) so it marks the groups the Rotation picks bucket takes; keep the two equal. Hidden when there are ≤ this many peers (sectors). 0 hides the chip. Replaced the NH chip on Movers. |
| `SIGNAL_ROTATION_PCTILE` | `0.90` | Lookup SIGNAL card (EMRG-16): a group whose `regime_short_long` is in the top 10% of its peers today (≥ `SIGNAL_ROTATION_MIN_PEERS`=10 peers with a value) and `momentum_confirmed` < 0.6 has its momentumConfirmed factor read as max(`momentum_confirmed`, regime percentile), so a comeback group isn't marked down for its lagging 6–12 month record. Leaders unchanged (max). Set above 1 (e.g. 1.01) to disable — 1 still fires for the top group. |
| `SIGNAL_FAVORABLE` / `SIGNAL_CAUTION` | `0.65` / `0.35` | Lookup tab SIGNAL card verdict thresholds on the `groupSignal()` composite. `>=` favorable, `<=` caution, between = mixed, no data either side = no signal. |
| `BREADTH_TOP_HALF_FRACTION` | `0.5` | "Top half" cutoff shared by `computeSectorBreadth()` — powers both the Strength-tab sector breadth table and the Today-tab sector card breadth bar / drill-down (via the `computeSectorTopHalfCounts()` wrapper). A single threshold, two render targets. |
| `MIN_MARKET_CAP_B` | `5` | Picks tab C6 base display filter: hides rows whose Market Cap is ≤ 5B. Cuts noise from micro/nano-caps. |
| `ATR_EXT_ACTIONABLE` | `4.0` | ATR-extension emerald band cap (<4× = actionable / entry-zone). Also the Focus hard-DQ line (Phase 3b). |
| `ATR_EXT_TRIM` | `8.0` | ATR-extension red band start (≥8× = trim-10% candidate for held positions). Amber band is 4–8×. |
| `OR_TIGHT_ATR` / `OR_BREAK_TOL_ATR` | `0.6` / `0.02` | Morning/Watch card opening-range rows (OR-FLAG, issue #453). Width of the first 30-min candle in ATR; `<= 0.6` shows green "tight" (owner-set 2026-12-05). The day's high/low must clear the candle by more than 0.02 ATR to read as a break (Finviz vs Yahoo rounding). Client-side only (`docs/index.html`); also in `docs/CLAUDE.md` threshold table. |
| `ATR_FROM_LOD_CLEAN` / `ATR_FROM_LOD_CHASE` | `0.6` / `1.0` | Picks live, watch cards and ticket: the owner's colour bands on `atr_from_lod` = (price − session low) / ATR, shown on every card status (not gated to actionable cards, since 2026-09-02). `≤0.6` green, `>1.0` red, between amber. `ATR_FROM_LOD_CLEAN` is also the **R3 chase-demotion line** (lowered 0.8 → 0.6 by the owner 2026-12-02): under the Morning Focus sort, a name above it sorts below every clean name in its status bucket (`sortMorningEntries`). Also in `docs/CLAUDE.md` threshold table. |
| `BURST_UP_STREAK` / `BURST_PENALTY_START` / `BURST_PENALTY_END` / `BURST_PENALTY_MAX` | `3` / `2.0` / `4.0` / `0.5` | Focus score 3-up burst haircut (owner rule R2, 2026-12-02): when the last 3 closes each rose, `burst_atr = (close[t] − close[t−3]) / ATR` cuts the score 0% at 2 ATR → 50% at 4 ATR. Plain 3-up with a small move is never penalized. Reads `close_spark`. Mirrored in `scripts/replay_picks.py` and `display_methodology.json` v8 (anti-drift test) — change all three together. |
| `LAUNCH_NEAR_HIGH_PCT` | `8` | Launch-ready chip (Picks tab, Phase 1): `ohMag` (% below 52-week high) at or under this counts as "near the high" (little overhead supply). Also in `docs/CLAUDE.md` threshold table. |
| `POWER_OF_3_ATR_MULT` | `1.5` | Pre-Power of 3 MA-bunching chip (B-5, Volatility & setup section): width, in ATR multiples, of the band that price, the 20MA and the 50MA must all fit inside for the chip to fire. Owner-set band (a fact, not an invented cutoff); larger = looser. Computed client-side in `volSetupSectionHtml` from raw Price/ATR/SMA20/SMA50 — deliberately **not** a stored CSV column (a config-dependent pure single-row value belongs at render time; see `.claude/rules/data-pipeline.md` § Schema changes). Also in `docs/CLAUDE.md` threshold table. |
| `VOLATILITY_FLOOR_PCT` | `1.0` | Hard exclusion gate (2026-09-02): hides a row from Picks/Focus/Morning when Volatility W % OR ATR/Price % is below this floor — catches near-dead names (buyout-frozen, halted, perpetual preferreds) whose tight range would otherwise read as a false coiled setup. Missing data passes through (NaN ≠ low). Watchlist and a direct Lookup ticker search are exempt and get a "Low volatility" warning chip instead of being hidden. Computed client-side (`passesVolatilityFloor()`) from already-scraped Volatility W/ATR/Price — not a stored CSV column. Also in `docs/CLAUDE.md` threshold table. |
| `LAUNCH_CALM_EXT_MAX` | `3` | Launch-ready chip: `atr_ext_50` at or under this (and `> 0`), combined with near-high, classifies the pick as `Coiled` (once tight, see below); above this = `Near high, extended`. Also in `docs/CLAUDE.md` threshold table. |
| `LAUNCH_OVERHEAD_PCT` | `20` | Launch-ready chip: `ohMag` above this classifies the pick as `Overhead` (deep below high, heavy overhead supply). Also in `docs/CLAUDE.md` threshold table. |
| `LAUNCH_TIGHT_RANGE_ATR` / `LAUNCH_TIGHT_RANGE_BARS` / `LAUNCH_TIGHT_MIN_BARS` | `1.0` / `5` / `3` | Coiled tightness test (2026-12-06): mean of the last 5 positive `range_atr_spark` values must be `<` 1.0 (needs >= 3 valid bars). Names with less history fall back to `LAUNCH_TIGHT_VOL_RATIO`. Display-only. Picked from the 2026-12-04 pool, no outcome study. |
| `LAUNCH_TIGHT_VOL_RATIO` | `0.9` | Coiled tightness fallback: Finviz `Volatility W / Volatility M` `<` this when there is no range history. Plain W<M is true for ~90% of the pool, so a ratio is needed (pool median 0.77). Display-only. |
| `CHIP_AT_20MA_ATR` / `CHIP_NEAR_50MA_ATR` | `0.5` / `1.0` | Position chips (`computePositionChips()`): "At 20MA" = within this many ATR of the 20MA and above the 50MA; "Near 50MA" = within this many ATR of the 50MA and above the 200MA. "At high" has no constant (52W High distance >= 0). Neutral colour, display-only. |
| `ATR_EXT_PENALTY_START` | `2.5` | ATR-extension at which the Focus-score extension penalty begins ramping. Zero penalty below this; full `PENALTY_MAX` at `ATR_EXT_ACTIONABLE` (4×). |
| `PENALTY_MAX` | `0.5` | Maximum Focus-score extension discount fraction (50% haircut at 5×). `score = base × (1 − penalty_fraction)`, always ∈ [0, 1]. |
| `FOCUS_W_GROUP` | `0.2` | Focus score weight for the sustained group-strength component (`grp_sum_mid_rank` inverted min-max). Lowered from `0.4` on 2026-07-16. |
| `FOCUS_W_TIGHT` | `0.4` | Focus score weight for the nearest-MA stop tightness component (`min(risk_20ma_pct, risk_50ma_pct)` where both > 0, inverted min-max). |
| `FOCUS_W_QUIET` | `0.4` | Focus score weight for the quiet-bar component (`range_atr`, inverted min-max — lower range = quieter = better). Raised from `0.2` on 2026-07-16. |
| `FOCUS_MIN_POOL` | `5` | Minimum Focus candidates before switching from min-max to rank-based normalization (avoids degenerate single-point scaling). |
| `BUTTON_V` | `'311'` | Finviz screener view number used by the Lookup deep-link button (tight Stage-2 layout). Must stay in sync with `data/picks/screener_config.json` `button.v`. |
| `BUTTON_BASE_FILTERS` | `['cap_midover','ta_sma20_sa50','ta_sma50_pa']` | Base Finviz screener filters prepended before the `ind_<slug>` / `sec_<slug>` token. Must stay in sync with `data/picks/screener_config.json` `button.base_filters`. |
| `BUTTON_SORT` | `'sma50'` | Sort order for the Lookup deep-link screener (ascending distance from 50MA). Must stay in sync with `data/picks/screener_config.json` `button.sort`. |
| `BUTTON_FT` | `'4'` | `ft` (filter type) parameter for the Lookup deep-link screener. Must stay in sync with `data/picks/screener_config.json` `button.ft`. Anti-drift guard: `tests/test_picks_button_config.py`. |
| `EARNINGS_IMMINENT_DAYS` | `3` | Picks tab expanded card: earnings-date badge turns red when the next known earnings date is within this many days. |
| `EARNINGS_CAUTION_DAYS` | `10` | Picks tab expanded card: earnings-date badge turns amber when within this many days (and beyond `EARNINGS_IMMINENT_DAYS`). Only upcoming (non-past) dates are colored. |
| `FOCUS_MIN_DOLLAR_VOL` | `30_000_000` | Focus scoring hard gate: avg $ volume (Price × Avg Volume) must be at or above this for a stock to be a Focus candidate. |
| `LIQUIDITY_PENALTY_START` | `60_000_000` | Above this avg $ volume, zero Focus-score liquidity penalty; ramps to `LIQUIDITY_PENALTY_MAX` at the `FOCUS_MIN_DOLLAR_VOL` floor. |
| `LIQUIDITY_PENALTY_MAX` | `0.3` | Max multiplicative Focus-score haircut for thin (but above-floor) liquidity. |
| `EARNINGS_PENALTY_MAX` | `0.7` | Max multiplicative Focus-score haircut for imminent earnings; ramps in from `EARNINGS_CAUTION_DAYS` to `EARNINGS_IMMINENT_DAYS`, holds through day 0. |
| `POST_EARNINGS_PENALTY_FRAC` | `0.25` | One-day carry-over penalty (fraction of `EARNINGS_PENALTY_MAX`) for a stock that reported exactly 1 day ago. 2+ days past is fully decayed. |
| `ARIEL_GROUP_TOP_N_FULL` | `40` | Ariel match (Phase 4): group must rank in the top N industries by `rank_month + rank_quarter` (ascending sum) to fully qualify. |
| `ARIEL_GROUP_TOP_N_SOFT` | `50` | Ariel match: soft-qualify extension for ranks 41–50 (near-miss on the group gate). |
| `ARIEL_DOLLAR_VOL_MIN` | `100_000_000` | Ariel match: hard floor on avg $ volume (Price × Avg Volume); no soft band. |
| `ARIEL_ATR_PCT_FLOOR_SOFT` | `3.0` | Ariel match: below this ATR/Price % the daily-move gate is excluded entirely (too quiet). |
| `ARIEL_ATR_PCT_FULL_LOW` / `ARIEL_ATR_PCT_FULL_HIGH` | `4.0` / `7.0` | Ariel match: full-qualify band for ATR/Price % (daily move). |
| `ARIEL_ATR_PCT_CEIL_SOFT` | `9.0` | Ariel match: above this ATR/Price % the daily-move gate is excluded entirely (too volatile). |
| `ARIEL_GROWTH_MIN_FULL` | `25` | Ariel match: EPS YoY TTM AND Sales YoY TTM must each be at or above this % for the growth gate to fully qualify. |
| `ARIEL_GROWTH_MIN_SOFT` | `15` | Ariel match: soft-qualify floor for EPS YoY TTM AND Sales YoY TTM — either metric below this fails the growth gate outright. |
| `WATCHLIST_TTL_SESSIONS` | `20` | Personal watchlist (WS5 §8b): display-only mirror of the worker's `WATCHLIST_TTL_SESSIONS` — drives the watch card's "N mornings left" readout. The worker (`worker-positions`) owns the real `sessions_remaining` counter; see its README for the source-of-truth constant. |
| `WATCHLIST_EXPIRING_AT` | `1` | Personal watchlist: `sessions_remaining <=` this shows the amber "expiring" cue on a watch card's footer. |
| `WATCHLIST_GAUGE_PAD` | `0.08` | Personal watchlist: fraction of the price domain padded on each end of a watch card's levels gauge, so end markers aren't clipped. |
| `WATCH_TIERS` | Focus / Ready / Later | Watchlist lists (WATCH-TIERS, 2026-12-20; `docs/index.html`): id, label, hint, flipper key (1/2/3) and colours. Ids must match the worker's `WATCH_TIERS` (test `tests/test_pwa_watch_tiers.py`). |
| `WATCH_TIER_TTL` | `{focus: 20, ready: 20, later: 42}` | Mornings a watch entry stays per list. Display mirror of the worker's `WATCH_TIER_TTL`, which owns the real countdown; putting a name on a list restarts its count. |
| `WATCH_NOTE_MAX` | `140` | Max characters of a watch note. Mirror of the worker's `WATCH_NOTE_MAX` (the worker rejects longer). |
| `WATCH_PREFS_KEY` | `fvt_watch_prefs_v1` | localStorage: which watchlist sections are folded (`{closed:[tier ids]}`). |
| `WATCH_BARS_MAX` | `40` | Watchlist "since added": most watched tickers whose daily bars are loaded (plus SPY) per app session. |
| `POS_VISIBLE_STATES` | `{'open','managing','closing'}` | Positions tab: worker `state` values that always render as a live card. Since WS5-5 (#332) the live fetch also pulls `closed` rows bounded by `closed_within_sessions=POS_GRACE_SESSIONS`; the real client-side gate is `posIsLiveVisible(p)`, not a bare `POS_VISIBLE_STATES.has()` check. |
| `POS_STATE_BADGE` | see code | Positions tab: small uppercase badge shown on `managing` ("managing") and `closing` ("exit pending", amber) cards; `open` shows no badge (default/expected state). |
| `POS_GRACE_SESSIONS` | `2` | Positions tab (WS5-5, #332): trading sessions a `closed` position keeps showing in the live list (read-only "closed" badge) before it drops to the Closed section only. |
| `WEEK_CARD_TODAY_OPEN_MIN` / `WEEK_CARD_SEEN_KEY` | `570` (09:30 ET) / `fvt_week_card_seen_v1` | Positions "Your week" card (POS-WEEKLY-CARD, `docs/index.html`): Today shows it Sat, Sun and Mon before this many minutes after ET midnight; × stores that week's last trading date under the key, hiding it until the next week. Closes count on their ET date, Mon–Sun. |
| `POS_TOKEN_REFRESH_DAYS` | `1` | Positions tab (POS-HUB, 2026-12-18): once the stored sign-in token is older than this many days, the next Positions load swaps it via `POST /auth/refresh` (sliding sign-in; the worker's 30-day expiry then never bites a daily user). Raise it to refresh less often. |
| `POS_CLOSED_HISTORY_SESSIONS` | `60` | Positions tab (WS5-5): how many trading sessions back the lazy-loaded Closed section fetches once expanded (~3 trading months). |

> The worker-side `WATCHLIST_TTL_SESSIONS` (source of truth for `sessions_remaining`) and
> `WATCHLIST_PURGE_DAYS` (expired-entry retention) are documented in
> `worker-positions/README.md` § Configurable parameters, not duplicated here.

> The Guide's **legend** renders these thresholds live (read from JS scope), so the in-app explanation can never drift from the numbers above.

### Display methodology versioning (`data/picks/display_methodology.json`)

Same versioning pattern as `selector_versions.json` (`current` pointer + newest-first
`versions[]`, looked up by largest `effective_date ≤ date`), but for the *client-side*
constants above that determine which Picks stocks are shown and how Focus scores are
ranked — base filter, All-view sort, Focus DQ/scoring/weights, ATR display bands.
Whenever any of those PWA constants changes, prepend a new version entry **in the same
PR** — there's no "wait until it's stable" grace period; the file's whole job is to
never lag live reality. Anti-drift guard (`tests/test_picks_methodology.py`) only
checks `current` (the newest entry) against live `docs/index.html`; older entries are
frozen historical snapshots and are expected to diverge once superseded. Full design:
`planning/picks-methodology-tracking.md`. Replay/A-B tool: `scripts/replay_picks.py`.

`v1` (effective 2026-06-25) covered the original Phase 3b base filter/sort/Focus-score
formula. `v2` (current, effective 2026-07-01) added the Phase 3d Focus liquidity
gate/penalty (`FOCUS_MIN_DOLLAR_VOL`/`LIQUIDITY_PENALTY_START`/`LIQUIDITY_PENALTY_MAX`)
and earnings-proximity penalty (`EARNINGS_IMMINENT_DAYS`/`EARNINGS_CAUTION_DAYS`/
`EARNINGS_PENALTY_MAX`/`POST_EARNINGS_PENALTY_FRAC`).

> **Known gap:** the Phase 4 Ariel-match filter (`ARIEL_*` constants) is not modeled in
> `display_methodology.json` at all, by design — it's an optional additive display
> layer independent of the core All/Focus ranking. It's versioned separately in
> `data/picks/ariel_match_config.json`, which has **no anti-drift guard/test** —
> enforcement there is manual code review only.
>
> **Known limitation (permanent, not a bug):** the earnings penalty depends on "days
> until next earnings," which `docs/index.html` always computes relative to the
> viewer's wall-clock date at render time. `scripts/replay_picks.py` instead uses the
> replay `--date` as that reference, reproducing what a viewer would have seen live on
> that date — re-running the replay for the same past date on a later day will not
> reproduce a value the live PWA never actually showed (there's no live value to match,
> since the PWA doesn't retroactively recompute this for past dates either).

### Scrape schedule (`worker-cron/wrangler.toml`)

The daily scrape is scheduled by the Cloudflare Worker `finviz-cron-dispatcher` (`worker-cron/`),
which fires `workflow_dispatch` to launch `collect.yml`. A single GitHub cron in `collect.yml`
remains as a same-time redundancy backstop. See `planning/cloudflare-cron-scheduler.md`.

| Parameter | Default | What it controls / how to change |
|-----------|---------|----------------------------------|
| `[triggers] crons` (`worker-cron/wrangler.toml`) | `["49 13 * * 1-5", "51 14 * * 1-5", "48 19 * * 1-5"]` | The three weekday-only fire times (UTC; fixed-UTC, no DST). Edit here, then `wrangler deploy` from `worker-cron/`. The EOD entry (`48 19`) is mirrored by the backstop cron in `collect.yml` — change both together. |
| `DISPATCH_REF` (`worker-cron/wrangler.toml` `[vars]`) | `claude/elegant-babbage-hlxnfy` | The git ref `collect.yml` runs on. Change without touching Worker code; redeploy to apply. |
| `GITHUB_DISPATCH_TOKEN` (Worker secret) | — | GitHub fine-grained PAT (this repo, Actions: R/W). Set via `wrangler secret put`, never committed. |

### AI analysis (`scripts/generate_ai.py`)

Controls Tier-1 (provenance) and Tier-2 (debug capture) output, auth, and retention.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `CAPTURE_DIR` | `data/ai/debug/` | Directory for Tier-2 debug JSON files (full prompt + raw + parsed + usage + latency). Written (and committed) only when `AI_CAPTURE=1`. Rolling 30-day window in HEAD; older files pruned from HEAD but fully recoverable from git history. Always on in CI. |
| `PROVENANCE_DIR` | `data/ai/provenance/` | Directory for Tier-1 provenance JSON files (input data blocks only — no instruction text). Always written on every successful run. Committed permanently. |
| `CAPTURE_RETENTION_DAYS` | `30` | How many days of Tier-2 debug files to keep in HEAD (older files are deleted from the working tree on the next run, but remain in git history). |
| `EXCLUDED_CAPTURES` (`scripts/eval_ai.py`) | `{"2026-10-26"}` | Capture dates skipped by `eval_ai.py --all` (CI guard) only; explicit `--date`/path still checks them. Add a date only for a reviewed, owner-approved capture; entries can be pruned once the file ages out of `data/ai/debug/`. |
| `AI_CAPTURE` (env) | unset (off) | Set to `1` to enable Tier-2 debug capture. Always on in CI (`generate_ai.yml`). Off by default locally to avoid committing verbose debug blobs. |
| `GOOGLE_API_KEY` (env) | unset | Vertex AI express key (third auth path). Priority: express key > Vertex ADC > AI Studio. Enables Vertex without a full GCP project credential setup. |

**Auth priority for Vertex AI:** `GOOGLE_API_KEY` (express key) → `GOOGLE_CLOUD_PROJECT` + ADC → graceful-skip with a clear error message.

#### AI spend controls (`scripts/generate_ai.py` / `scripts/ai_cost.py`)

Added 2026-09-10 to protect the shared monthly Gemini credit once free-trial credits lapse.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `GEMINI_MODEL` | `gemini-3.8-flash` | The model. 3.8 is durably cheaper than 3.5 on output ($7.50 vs $9.00/1M standard; $3.75 intro through 2026-12-31). Same `thinking_level` API; we never used the `minimal` level 3.8 dropped. |
| `THINKING_LEVEL` | `"low"` | Reasoning effort (`"low"`/`"medium"`/`"high"`/`None`). **Biggest cost lever** — MEDIUM (the model default) was ~85% of the bill in billed thinking tokens. Applied to every call; a `TASK_SPEC`'s `generation_config` may override. Degrades to model default (warn, not outage) if an SDK rejects it. |
| `DEFAULT_MAX_OUTPUT_TOKENS` | `2048` | Anti-truncation ceiling on **visible** output, every call. Not a cost lever (thinking governs cost). Set generously on purpose — too low with thinking on can surface as an empty-response error. |
| `MAX_API_CALLS_PER_RUN` | `25` | Runaway/loop guard. Expected is 10 calls/run (9 tasks before the `brief` task, 2026-12-14), at most 11 when a failing brief is retried once; exceeding this raises `RunawayGuardError` and the run aborts **loud (exit 1)**. A rerun whose prompt for a field is unchanged reuses the old answer at no cost. |
| `AI_DISABLED` (env) | unset | **Kill switch.** Set to `1`/`true` to make every run exit 0 immediately with no API call — the documented "stop spending now" toggle; no secret/WIF teardown, CI stays green. |
| `SPEND_SOFT_BUDGET_USD` | `10.0` | Display-only reference for the PWA spend surface — the **shared** monthly Gemini credit (other projects draw on it too), so a ceiling to stay under, not a target. Nothing enforces it. |
| `PRICING` (ai_cost.py) | see file | Date-aware USD/1M-token table per model. Encodes the 2027-01-01 intro→standard cliff so month-to-date cost stays correct across it. Update here when Google changes published rates. |

**Kill switch / pause AI spend:** set repo/workflow env `AI_DISABLED=1` (no code change, no secret deletion). Re-enable by removing it. `generate_ai.py` also still exits 0 gracefully if credentials are simply absent.

**Actual-cost surface:** each run records real token usage + dollar cost (from the API's `usage_metadata`) into `data/ai_run_log.jsonl`, and rebuilds `data/ai/spend.json` (month-to-date actual cost). The PWA's AI tab renders this as a small "AI Spend" card at the bottom (AI-WALLET-PWA, 2026-09-11) — month-to-date cost vs. `SPEND_SOFT_BUDGET_USD`, run counts, and the last run's model/outcome; the card is account-wide, not tied to whichever date is being browsed, and silently omits itself if `spend.json` doesn't exist yet. The hard stops that protect the wallet are `THINKING_LEVEL`, `MAX_API_CALLS_PER_RUN`, `AI_DISABLED`, and a GCP-side billing budget + API quota cap (set in the Cloud console, out of repo).

#### AI daily brief (`scripts/ai_brief.py`, AI-BRIEF 2026-12-14)

The `brief` task writes five labelled bullets (Tape, Participation, Leadership, Picks, Watch) from the same data the app's Today, Strength, vs Mkt and Picks tabs show. Every answer is checked (figures, advice words, labels) and retried once with the problems listed; every figure in every AI field is checked against its prompt and the count is shown on the AI tab.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `TAPE_WINDOW` / `TAPE_DIRECTIONAL_MIN` / `TAPE_WIDE_MIN` / `TAPE_MAX_SPAN_DAYS` | `10` / `0.30` / `1.0` / `20` | Python port of the PWA's market-tape read. Must equal the PWA constants of the same name (test-enforced in `tests/test_ai_brief.py`, plus a parity test against `computeTapeSeries()` on real data). |
| `BRIEF_INDEX_TICKERS` | `("SPY","QQQ")` | Index rows in the TAPE block. Each must be in `BENCH_TICKERS`. |
| `BRIEF_PART_CHANGE_SESSIONS` | `5` | Participation "N sessions earlier" comparison (mirrors `TAPE_PART_CHANGE_SESSIONS`). |
| `BRIEF_ROTATION_N` | `14` | Rotation list length (top by `regime_short_long`) — the picks rotation bucket's size. |
| `BRIEF_LEADERS_N` | `6` | Sustained-leaders list length (best `rank_month + rank_quarter + rank_half`). |
| `BRIEF_FOCUS_TOP_N` / `BRIEF_FOCUS_SCAN_N` | `10` / `25` | Focus tickers listed / scanned for the Watch facts (earnings, extension). |
| `BRIEF_EARNINGS_DAYS` | `10` | Earnings within this many calendar days are listed under Watch. |
| `BRIEF_EXTENDED_ATR` | `3.0` | Focus names more than this many ATR above the 50MA are listed under Watch (a fact, not a flag). |
| `BRIEF_SECTIONS` | Tape, Participation, Leadership, Picks, Watch | Bullet labels, in order. The PWA's `AI_BRIEF_SECTIONS` maps each to the tab it links to; keep the two in step. |

**Dedupe:** a run whose input data is byte-identical to the already-committed output for that date skips regeneration (no API spend) — kills the EOD backstop's redundant 3rd run. `--force-ai` bypasses.

**Preview mode:** `python scripts/generate_ai.py --preview [--task TASK] [--group TYPE] [--json]` — builds prompts from CSVs, writes Tier-1 provenance, no API calls, no credentials required.

### PWA smoke check (`scripts/dev/pwa_smoke.js`, DEV-SMOKE)

Opens the app on a phone viewport (live by default, or a URL you pass such as a local `docs/` server), skips the first-visit intro, clicks every tab **and every sub-view inside it** (Themes → Participation/Ranks/Leaders/ETFs, Momentum → Rotation, Strength → All Green/Map, vs Mkt → Leading-Lagging/Map), then runs real Lookup searches (DEV-SMOKE-DEEP, 2026-12-16: 11 → 23 surfaces), and prints per surface: console errors, `NaN`/`undefined`/`Invalid Date` in the text, sideways overflow, plus every failed or 4xx request. It saves a screenshot per surface plus `OUT_DIR/index.html` (a contact sheet of all of them) and exits 1 on any problem. Tap targets under 24px and unlabeled buttons are printed as accessibility warnings; they never fail the run. Elements inside `data-tap-exempt="<reason>"` (the group-map treemap, whose tile sizes are the data) are left out of the tap count. The app was at 0 warnings on 2026-12-20 (TAP-24). Needs Node Playwright (pre-installed in cloud sessions).

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `DEFAULT_URL` | live GitHub Pages URL | Page opened when no URL argument is given |
| `DEVICE` | `iPhone 13` | Playwright device preset (viewport, touch, user agent) |
| `TAB_SETTLE_MS` | `1500` | Wait after each tab click before reading the page; raise it if slow tabs show as empty |
| `OUT_DIR` (env) | `/tmp/pwa_smoke` | Where the screenshots and `index.html` contact sheet go |
| `VIEW_SELECTOR` | `button[data-view], button[data-mview], button[data-tview]` | Sub-view switch buttons clicked inside each tab; a new switch using another attribute needs adding here |
| `LOOKUP_QUERIES` | `NVDA`, `Semiconductors`, `Energy` | Lookup searches run after the tabs (one stock, one industry, one sector); a search that renders nothing is a problem |
| `LOOKUP_SETTLE_MS` | `3000` | Wait after each Lookup search (the stock card fetches daily bars from the worker) |
| `TAP_MIN_PX` | `24` | Tap targets smaller than this are listed as warnings (WCAG 2.2 AA minimum); never fails |
| `NARROW` | `320×568` | Every tab, sub-view and Lookup search is reopened at this size and fails if text runs off the screen |
| `SMOKE_DEEP` (env) | `1` | `0` = top-level tabs only (the pre-2026-12-16 behaviour) |
| `SMOKE_REQUESTS_FAIL` (env) | `1` | `0` = failed/4xx requests are printed but don't fail the run (CI uses `0` so a missing data file or CDN blip doesn't block a code PR) |

Enforced by `.github/workflows/pwa_smoke.yml`: on every PR touching `docs/` (the PR's code on localhost, blocks the merge) and on the live app after every `docs/` push to the default branch plus each weekday evening after the EOD data commits (a failure emails like any failed workflow; SMOKE-TRIGGER: `workflow_run` on the GitHub-managed Pages workflow never fires). Screenshots are uploaded as a run artifact. The `pwa-check` skill (`.claude/skills/pwa-check/`) tells Claude Code when to run it and how to read it.

### Chrome DevTools in coding sessions (`.mcp.json`, `.claude/hooks/`)

Gives Claude Code cloud sessions a headless Chrome for debugging the PWA (console, network, performance traces, screenshots) through the official [chrome-devtools-mcp](https://github.com/ChromeDevTools/chrome-devtools-mcp) server. `.mcp.json` starts it through `.claude/hooks/chrome-devtools-mcp.sh`, which in a cloud session runs the server and Chrome as a plain user (`chromedev`), because Chrome won't start as root with its sandbox on. Chrome's sandbox stays on.

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `chrome-devtools-mcp@1.15.0` (in `.mcp.json`) | `1.15.0` | Pinned server version. When you bump it, bump `CHROME_VERSION` to the Chrome its bundled Puppeteer pins. |
| `--headless`, `--isolated` | on | No window; a throwaway profile per run, so it never sees a signed-in browser profile. |
| `--no-usage-statistics`, `--no-performance-crux` (+ `CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS`) | on | Turn off the two things that send data to Google by default: usage statistics and trace-URL lookups in the CrUX API. `CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS` also stops npm update checks. |
| `CHROME_VERSION` (`install-chrome-for-devtools.sh`) | `158.0.8127.91` | Chrome for Testing build the SessionStart hook installs in cloud sessions (`CLAUDE_CODE_REMOTE=true` only; `FORCE=1` to run it elsewhere). As root: `/opt/chrome-devtools-mcp/`; otherwise `~/.cache/chrome-devtools-mcp-browser/`. Symlinked as `current-chrome`. |
| `CHROME_USER` / `CHROME_USER_HOME` (both hook scripts) | `chromedev` / `/var/lib/chrome-devtools-mcp` | The plain user Chrome runs as in cloud sessions. Keep the two scripts in sync. The launcher copies the cloud proxy's CA into this user's Chrome certificate store on every start. |

> **DEVTOOLS-NET (resolved 2026-12-11):** `clarencelam2000.github.io` (the live app) and its script hosts (`cdn.tailwindcss.com`, `cdnjs.cloudflare.com`) were blocked from cloud sessions on 2026-12-08 but return HTTP 200 as of 2026-12-11, so a cloud session can open the live app. Serve `docs/` on localhost to test unmerged code.

### Releases / "What's New" (`docs/releases.json`)

The PWA's ℹ️ hub shows release notes from `docs/releases.json` and flags unseen updates with a dot.

| Item | Convention | Notes |
|------|-----------|-------|
| Version | `YYYY.MM.DD` (or `YYYY.MM.DD.N` for same-day releases) | Human-scannable, monotonic, no semver. `current` must equal the newest entry's `version`. |
| `tag` | `feature` / `fix` / `data` / `improvement` | Colors the entry badge. |
| `tab` (optional) | a PWA tab id (e.g. `momentum`) | Adds an "Open {tab} →" deep-link to the entry. |
| `why`, `shots`, `demo`, `go` (optional) | one-line pitch · pictures in `docs/whatsnew/` (loaded on tap, `before` = slider) · a `WN_DEMOS` id · an exact screen (`#themes/leaders`) | Rules and caps: `docs/CLAUDE.md` § Writing What's New. Pictures: `scripts/dev/whatsnew_shot.js`. |
| Bullet tags | `RELEASE_NOTE_TABS` + `RELEASE_NOTE_AREAS` (Charts, Guide, What's New, App, Fixes) in `docs/index.html` | Lead of a bullet (`"Picks, Morning: ..."`); links to the screen and feeds the topic filter. |
| `WN_STORY_MAX` / `WN_STORY_REPLAY` | `6` / `3` | Slides in Catch me up; slides when nothing is new. |
| `WN_SUB_MAX` | `14` | Longest view name kept inside a "Tab → View" tag. |
| `WN_DEMO_SYMBOL` / `WN_CHART_FALLBACK` | `SPY` / `NVDA` | Symbol of the live chart demo; what the Charts tag opens with no recent ticker. |
| Unseen tracking | `localStorage` keys `fvt_seen_release_v1`, `fvt_seen_notes_v1` | First visit seeds to `current` (no backlog nag); dot clears on opening the hub. The second holds bullet hashes, so only unseen bullets are marked ("+1 NEW") and moved ones aren't. |

> **Cutting a release = 3 steps, always together:** (1) prepend an entry to `releases.json`,
> (2) update `current`, (3) bump `CACHE` in `docs/sw.js`. See CLAUDE.md § Automation.
> The glossary copy in the `GUIDE` constant (`docs/index.html`) is kept verbatim-synced with the
> User one-liners in `knowledge/moaty-metrics.md`; `tests/test_guide_releases.py` enforces both.

### Start Here intro (`WELCOME` constant)

The "Start Here" hub section and first-run carousel draw from the `WELCOME` array in `docs/index.html` (near the `GUIDE` constant). Each entry is `{id, title, body, items?}`.

| Item | Notes |
|------|-------|
| Content source | `knowledge/product-intro-copy.md` — the canonical copy for all body/desc strings. Keep verbatim-synced with `WELCOME`. |
| First-run behavior | On first page load (no `fvt_intro_seen_v1` in `localStorage`), the 5-slide carousel auto-opens. Dismissing (Skip / Get started) sets the key. |
| Re-opening | Hub ⓘ → Start Here → "Replay intro" button; or call `showIntroOverlay()`. |
| `fvt_intro_seen_v1` | `localStorage` key that tracks carousel dismissal. Bump the suffix to `v2` only when content changes enough to re-show it to existing users (e.g. a new tab added). Minor copy edits do **not** warrant a bump. |
| Tab deep-links | Each item in the tabs-tour slide has a `tab` field — a `switchTab()` call. Add to `VALID_TAB_IDS` in `tests/test_pwa_intro.py` whenever a new tab is added. |
| Anti-drift tests | `tests/test_pwa_intro.py` — tab ID guard + body/desc verbatim-sync check (mirrors `test_guide_releases.py`). |

---

## GitHub Actions

The workflow in `.github/workflows/collect.yml` runs automatically on weekdays at 22:00 UTC (approximately 6 PM Eastern), collects a snapshot, computes deltas, generates AI analysis (if `GEMINI_API_KEY` secret is configured), and commits the updated data back to the repository.

You can also trigger it manually from the GitHub Actions tab using "workflow_dispatch".

### Workflow monitoring

Every run appends a row to `data/fetch_log.csv` with:
- `outcome`: `success` / `failure`
- `step_failed`: which step(s) failed (collect / verify / deltas)
- `ai_outcome`: AI generation result (`complete` / `partial` / `skipped` / `no_key`)
- `ai_fields_missing`: which AI fields failed or had no data

Every `generate_ai.py` execution also appends a structured JSON entry to `data/ai_run_log.jsonl` with per-field outcomes, per-field wall time, rate-limit hit count, and full error text. This is useful for diagnosing partial AI runs (e.g., 429 rate-limit mid-run).

### Partial AI completion and retry

If a run is interrupted (e.g., 429 rate-limit) after generating some but not all AI fields, the output JSON is written with the partial content. On the next run, `generate_ai.py` detects the incomplete file, logs which fields are missing, and regenerates only those — preserving what already succeeded. A file is considered complete only when all four expected fields are present and non-empty.

### Setting up AI generation

See **CLAUDE.md** § "AI generation auth (Vertex AI)" for comprehensive setup instructions for both backends.

**Quick start (Gemini AI Studio):**
1. Go to repo **Settings → Secrets and variables → Actions → New repository secret**
2. Name: `GEMINI_API_KEY`, Value: your Gemini API key (free tier works — 5 req/min)
3. The next scheduled cron will generate `data/ai/YYYY-MM-DD.json` automatically

**Production setup (Vertex AI with Workload Identity Federation):**
Requires GCP project creation, service account, WIF pool/provider, and three repo secrets. Full gcloud commands in CLAUDE.md.

