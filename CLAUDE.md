# CLAUDE.md

## Project purpose

Finviz Groups Tracker — daily scraper and analysis pipeline for Finviz sector and industry group performance data. Uses Playwright (headless Chromium) because Finviz blocks plain HTTP requests. Data is stored in append-only CSVs and processed into rank/delta artifacts.

The core idea: track *changes* in sector/industry rankings over time (5/10/20/50 trading-day lookbacks) to identify where capital is rotating. See `INITIAL_SPEC.md` for full design rationale.

---

## Quick start

```bash
# One-time setup
pip install -r requirements.txt
playwright install chromium

# Cloud sessions: the environment setup script (2026-12-11) pip-installs the test deps
# (google-genai, pytz, pyyaml, playwright, lxml, ...) unpinned, because the pinned
# lxml/pandas in requirements.txt don't build on the container's Python 3.13. If
# test_generate_ai.py fails with "No module named google.genai", the script didn't run:
#   pip install "google-genai>=2.8.0,<3.0.0" pytz pyyaml beautifulsoup4 lxml requests playwright
# CI (tests.yml) uses Python 3.12 + requirements-test.txt and is unaffected.

# Daily manual run
python scripts/collect.py          # ~2-4 min; appends to data/*/snapshots.csv
python scripts/compute_deltas.py   # ~5 sec; appends to data/*/deltas.csv

# Start dashboard locally
streamlit run dashboard/app.py

# Check data coverage
python scripts/backfill.py --status

# Export to SQLite + Parquet (local only, not committed)
python scripts/export_db.py
```

---

## Key scripts

| Script | What it does | Approx tokens |
|--------|-------------|----------------|
| `scripts/collect.py` | Playwright scraper; appends to snapshot CSVs; deduplicates on `(date, name)` | ~200–250 |
| `scripts/compute_deltas.py` | Computes ranks, trading-day deltas (5/10/20/50), and momentum variants; appends to delta CSVs. Accepts `--date YYYY-MM-DD` | ~300–400 |
| `scripts/pipeline_checks.py` | REPO-GUARDS-4 fail-loud checks run by `collect.py` (before evicting today's rows) and `compute_deltas.py` (before touching deltas.csv): date is a trading day, row count inside `EXPECTED_ROWS` (sector 10–12, industry 130–160), no duplicate/blank names, perf_day not all empty, ranks in 1..n. A failing check raises, so the step goes red and earlier rows stay. | ~60 |
| `scripts/generate_ai.py` | Gemini AI analysis from latest deltas; writes `data/ai/YYYY-MM-DD.json`. Model `gemini-3.8-flash` at `THINKING_LEVEL="low"`. Auth: Vertex express key (GOOGLE_API_KEY) > Vertex ADC > AI Studio (GEMINI_API_KEY). Supports `--preview` (no API), `--capture` (Tier-2 debug). **Spend controls (AI-WALLET):** `AI_DISABLED=1` kill switch, `MAX_API_CALLS_PER_RUN` runaway guard, input-diff dedupe of redundant runs, and per-run actual-cost logging → `data/ai/spend.json`. See `scripts/CLAUDE.md` § AI spend controls. | ~1300 |
| `scripts/ai_brief.py` | AI-BRIEF (2026-12-14): inputs for the `brief` task (tape port of the PWA's `computeTapeSeries`, participation, Rotation/sustained leaders, Focus clusters + Watch facts) and the answer checks (`figure_check` on every AI field, `brief_problems` with one retry). Per-field prompt signatures let reruns reuse unchanged answers. See `scripts/CLAUDE.md` § AI daily brief. | ~400 |
| `scripts/ai_cost.py` | Reusable cost meter: date-aware Gemini pricing (`price_for`, handles the 2027-01-01 intro-price cliff) + `cost_of_usage`. Shared by `generate_ai.py` now and the AI-NEXT workstream later. | ~60 |
| `scripts/export_db.py` | Exports CSVs → SQLite (`finviz_groups.db`) + Parquet in `./exports/` (not committed) | ~150 |
| `scripts/backfill.py` | Shows current date coverage; prints manual backfill instructions. Accepts `--status` | ~50 |
| `scripts/evaluate_picks.py` | Picks alpha scoreboard: rebuilds `data/picks/eval/group_scores.csv` (forward group returns vs SPY + cross-sectional median + non-selected control, per bucket, horizons 1/3/5/10 sessions). `--report` prints the alpha roll-up with a sample-size guard. Derived artifact — fully rebuilt each run, not append-only. Runs in `collect.yml` after `compute_deltas.py`. | ~150 |
| `scripts/archive_bars.py` | Weekly 30-minute **and 5-minute** bar archive (ADR-015; 5m since 2026-12-06, `--interval 5m`, `INTERVALS`) to the orphan branch **`bars`** (`30m/YYYY/YYYY-Www.csv.gz`, `5m/YYYY/YYYY-Www.csv.gz`, write-once gzip; readers dedupe on `(ticker, ts_et)` and must read only their own folder). 5m seeded back to 2026-09-11 from the R-study cache. Yahoo keeps 30m bars only ~60 days; daily bars are NOT stored (re-fetchable for decades). Constants `ARCHIVE_INTERVAL`/`ARCHIVE_RANGE`/`ARCHIVE_UNIVERSE_SESSIONS` (15)/`ARCHIVE_LOOKBACK_FILES`; the first run on an empty archive backfills `ARCHIVE_BACKFILL_RANGE` (60d, 59d fallback) for tickers picked in the last `ARCHIVE_BACKFILL_UNIVERSE_SESSIONS` (60). Workflow `archive_bars.yml` (Saturday + manual), own concurrency group; public picks tickers only. The 21EMA reclaim on the 10:05/15:30 reads is computed live in `price_history.fetch_ema21` (`EMA21_SPAN`=21, `EMA_MIN_BARS`=63, 6-month pull) — see `scripts/CLAUDE.md`. | ~150 |
| `scripts/yahoo_splits.py` | Yahoo split clean-up (SPLIT-ADJ, 2026-12-15) + null last close fill (LAST-CLOSE-PY, 2026-12-16: `last_bar_close()` fills a daily bar's null final close from `meta.regularMarketPrice`, `LAST_CLOSE_TOLERANCE`; else the radar ended a day behind) + blank finished day rebuilt from 15-minute bars (BARS-HOLE, 2026-12-23: `daily_holes` / `fill_daily_holes` / `repair_daily`, `HOLE_MAX_AGE_DAYS` 7; used by `price_history._default_fetch` and `theme_radar.fetch_one`, worker twin `dailyHoles`/`fillDailyHoles`; volume approximate): every Yahoo chart URL asks for `events=split`; `clean_chart()` applies splits Yahoo lists but left unadjusted (EMBJ 4:1, SPWR 1:35; `SPLIT_MATCH_MARGIN` 0.5, `SPLIT_MIN_FACTOR` 1.2) and cuts history only at a > `PRICE_BREAK_RATIO` (2.5×) jump with no listed split and no volume behind it (`BREAK_REAL_VOLUME_X` 3, `BREAK_VOLUME_LOOKBACK` 20, `BREAK_STALE_SHARE` 0.5), so real news gaps (MRNA, BMNR) keep their history. Used by `price_history`, `theme_radar`/`basket_etfs`; splits-only in `archive_bars`, `bars_scoreboard`, the R study. JS twin: worker `/bars` `splitAdjustChart` + PWA `barsAfterBreak`. Not `theme_breadth` (spark has no events). See `scripts/CLAUDE.md`. | ~150 |
| `scripts/build_signals.py` | Builds the **public agent feed** — `data/api/manifest.json` (freshness + self-describing file index + config constants) and `data/api/latest_signals.json` (versioned top-N signal summary). A stable read contract for external read-only agents so they don't couple to raw CSV schemas. Runs at the end of `collect.yml` and `collect_picks.yml`. **Public-only** — nothing from the private position book (worker-positions D1) is ever written here. `SCHEMA_VERSION` is major.minor, additive-only within a major (2.1: manifest `notes` from `HISTORY_NOTES`, per-file caveats such as the benchmark backfill; 2.2: `themes` paths from `THEMES_FILES` + `themes_note`). See README § Agent feed. | ~120 |
| `scripts/analyze_billboard_signs.py` / `scripts/check_buried_findings.py` | Billboard sign checks (BILLBOARD-SIGNS, 2026-12-23): breadth thrust (fails), QQQ pullback above its 200-day (passes, +0.56R breakouts / +0.63R U&R), and which clock the overbought sign counts from; study § 4d of `knowledge/market-breadth-study-2026-12.md`. The second runs the app bar's floors on findings published without them, from `data/research/lab_trades.json` (`knowledge/buried-findings-2026-12.md`). Research only. | ~250 |
| `scripts/analyze_group_ev.py` | Group strength as trades (GROUP-EV, 2026-12-18): reruns the THEME-RADAR-STAGES trade table (`--trades-in` pickle, 3.4M liquid setups, 10y) with group measures from `radar_measures.py` (g_ext21, p21, rank level/change), full EV per row (n, R, win %, avg win/loss, 10R+, halves, years, tapes, streaks), 21EMA vs 50SMA exits, combos, examples; `--min-stop-atr` robustness. Finding: top-10 groups by g_ext21 × up tape × U&R × 50SMA exit +0.17R (7/10 years, tail-shaped); rank climbers add nothing; weak tape inverts. Lab section `groups_ev`; `knowledge/theme-radar-study-2026-12.md` § GROUP-EV. | ~250 |
| `scripts/analyze_picks_sources.py` | Picks sources study (PICKS-SOURCES, 2026-12-16): which STOCK sets should reach Picks, on 10 years of Yahoo bars for the radar universe, managed trades in R (setups from `analyze_radar_stages`, 21EMA/50SMA exits). Sets: a selector-v6 proxy's groups, trend-template leaders in/out of them, top-N by RS rating, RS line highs, trim candidates (template ≤5/8, RS < 50), plus `--picks` (real 2026 history). Finding: top 20 by the prior day's RS +0.25R (50SMA exit) vs −0.04R universe, both tapes → selector v7 `top_rs` bucket, since **v10** the first of the nightly lists (`PICK_LISTS`, `select_lists` in `collect_picks.py`; `scripts/CLAUDE.md`). `knowledge/picks-sources-study-2026-12.md`. | ~250 |
| `scripts/analyze_atrp.py` | ATRP regime outcome study: do picks with elevated ATRP (ATR % of price vs its own 50-day average) do worse over 1/3/5/10 sessions, in % and in ATR units, by SPY regime? Live ATRP per ticker comes from `price_history.atrp_stats()` → DERIVED `data/picks/atrp_latest.json` each EOD picks run (constants `ATRP_ATR_PERIOD`/`ATRP_WARMUP_BARS`/`ATRP_AVG_WINDOW`; no PWA threshold: facts only). See `knowledge/atrp-regime-study-2026-12.md` and `knowledge/atrp-sensitivity-2026-12.md`. | ~150 |
| `scripts/lab_trades.py` | The trades behind the Lab findings (LAB-LIVE, 2026-12-23): one row per undercut and rally of a Top RS name (facts at the prior close, R with the 50SMA / 21EMA exit) → DERIVED `data/research/lab_trades.json` (10 years, closed) and `lab_live.json` (since `cut`, plus `now` = tonight's list). Modes `build` (10y bars, by hand), `live` (nightly, step in `theme_breadth.yml` on the radar's cached charts, `continue-on-error`), `check` (published vs rebuilt). Predicates live in `lab.json` `trades.where`; constants `LIST_N` 30, `LIST_N0` 20, `STOP_CAP_ATR` 1, `LIVE_KEEP_SESSIONS` 130, `LIVE_FOLD_SESSIONS` 170, `LIVE_RANGE` 2y, `MIN_SYMBOL_SHARE` 0.9. PWA side: `docs/CLAUDE.md` § `LAB_TRADES_URL`. | ~250 |
| `scripts/analyze_r_expectancy.py` | R-multiple expectancy per pick by entry setup (issue #404): prior-day-high break, undercut and rally (prior low / 21EMA / 50SMA / swing low), 30m opening-range-high break, 30m pivot (V6b); 5-minute versions (`pdh5`/`orh5`/`uar5_*`, Yahoo 5m cached in `exports/r_expectancy/bars5m/`, `INTRADAY_CHART_URL`, ~60 days only); management `EXIT_RULES` = stop or close below 21EMA / 50SMA, `engine` (port of `advance.js`, `ENGINE_*` mirror `ENGINE_CONFIG`), `ariel` (`ARIEL_*`). `scripts/search_r_criteria.py` scores every filter/filter pair, ranked by the worse chronological half (`MIN_TRADES`/`MIN_DATES`, tail counts at `TAIL_R` 10R; noise line = 95th pct of `NOISE_SHUFFLES` 20 shuffled runs). `scripts/analyze_r_in_trade.py` tests day-1/day-2 close facts against the rest of the trade (management, not entry). Yahoo daily bars cached in gitignored `exports/r_expectancy/`, 30m bars read from the `bars` branch. R is after `SLIPPAGE_ATR` (0.02 ATR per side; tight U&R stops keep their large R — owner 2026-12-06; replaced the 0.25-ATR `MIN_RISK_ATR` floor, now 0); `atr_ret` is the cross-setup number. App feature inventory: `knowledge/app-feature-inventory.md`. Research only; results in `knowledge/r-expectancy-2026-12.md`. | ~600 |
| `scripts/rmvp.py` / `scripts/ma_tags.py` | The owner's locked daily reads (built outside this repo Oct 2026, ported 2026-12-15, RMVP-CHART): RMVP pivots (tight-coil high = breakout level, coil low = stop reference; `RMVP_*` constants = the locked spec) and MA tag / daily U&R (21EMA, 50SMA; `MA_TAG_*`; the app rule lets the tag day trade under the MA, `rule="locked"` keeps the original). Arrays in. JS twins `rmvpLevels()` / `maTagEvents()` draw them on every PWA price chart; parity `tests/test_rmvp.py`. Picks/Morning (RMVP-PICKS, 2026-12-16): `price_history.rmvp_read` on the picks run's 1y pull → DERIVED `data/picks/rmvp_latest.json` (live levels; `RMVP_JSON_NAME`) → Picks chip / card rows / Focus levels column / Morning row. Also R-study setups `rmvp`/`rmvp_pdl`/`rmvp5*` in `analyze_r_expectancy.py` (`rmvp_trigger`, no look-ahead). Results: `knowledge/rmvp-study-2026-12.md`. 10-year tuning study: `scripts/rmvp_causal.py` (bar-by-bar RMVP, parity-tested in `tests/test_rmvp_causal.py`) + `scripts/analyze_rmvp_params.py` (~2,000 tickers, discovery/holdout halves) → `knowledge/rmvp-tune-study-2026-12.md`. | ~150 |
| `scripts/drendel_gaps.py` / `scripts/analyze_gap_zones.py` | Gap zones (DRENDEL-GAPS, 2026-12-18; **DRENDEL-SPEC rewrite** same day): the owner's spec from Nick Drendel's teaching. `gap_zones()` (up gap = Low > prior Close; only CLOSES shrink or close a gap; an intraday undercut of the prior-close anchor that closes back above keeps it; `GAP_LOOKBACK_SESSIONS` 500, `GAP_MAX_SHOWN` 8, `GAP_MIN_ATR` 0, `GAP_RULE`, `GAP_MODEL` close / wick = old TradingView-text port, study only) + JS twin `gapZones()` on every PWA chart; `gap_context()` → `trend_read` keys `gap_ctx` (ur/test/inside/lost/near) `gap_zone` `gap_tests` `gap_res_atr` `gap_n_up` `gap_n_dn` `gap_stack` in `trend_latest.json` → Picks ▭ chip. Study `analyze_gap_zones.py build --model close|wick / report` → `knowledge/gap-zones-study-2026-12.md`. | ~300 |
| `scripts/analyze_gap_through.py` | Opened over the prior day's high vs broke it during the day (GAP-THROUGH, 2026-12-29) on the saved Top 30 trades: gaps made +0.25R (+0.18 to +0.40R at every size), breaks during the day +0.14 to +0.33R (order inside the day unknown on 20%). Ended the "gapped through, don't chase" label; app `GAP_TESTED` on Watchlist → Picks live (PICKS-LIVE: last night's picks at live Yahoo prices via worker `/ext?path=1`, `LIVE_*` in `docs/CLAUDE.md` § Morning tab; the 10:05 / 15:30 files are the fallback). `knowledge/gap-through-2026-12.md`. | ~150 |
| `scripts/analyze_live_labels.py` | The gap trade on companies as they were, and the Picks live labels as trades (GAP-DATED / LIVE-LABELS, 2026-12-30): opens over the prior high within `NEAR` 2 ATR of the 50-day +0.22R (2018–26) and +0.26R (2008–17), further above +0.05R / −0.01R, all +0.12R (not the +0.25R of today's companies); no label beats another in both periods. Needs the dated panel (`$EL`) and `scripts/dated_universe/`. App: `GAP_TESTED`, `liveGapHtml()` on top of Picks live; `edge_board.GAP_NEAR_ATR` tags `gp`; `edge_board_replay.py --dated-gaps`. `knowledge/live-labels-2026-12.md`. | ~300 |
| `scripts/gap_checks.py` / `scripts/analyze_gap_filters.py` | Three evening-before checks on the gap trade (GAP-CHECKS, 2026-12-30): QQQ `ZONE_LOW`–`ZONE_HIGH` 4–15% below its high, stock ≤ `NEAR_ATR` 2 ATR over its 50-day, its closest ETF (60-session correlation, 30 `ETFS`) ≤ `ETF_MAX` 7% over its own; Top 30 up to `EXT_MAX` 4 ATR. 3 of 3 +0.67R, none −0.16R (2018–26); +0.50 / −0.27R in 2002–07, read after the rules were set. The Nasdaq check does most of it, so the app keeps results apart by zone (`gapCell`). Distance uses the radar's plain 14-day ATR (`ext_app`), not the library's Wilder `ext_s50`. Nightly step after Closest ETFs → DERIVED `data/themes/gap_checks.json`, append-only `gap_checks.csv` → Picks live strip and rows, Billboard `qqq_zone`. Study script: 240 reads (feature library + ETF, open, recent gaps), modes `etf` / `read` / `report --log`. `knowledge/gap-filters-2026-12.md`. | ~600 |
| `scripts/analyze_gap_trend_width.py` | The gap trade by the Nasdaq's averages and by how much the stock moves (GAP-TREND / GAP-WIDTH, 2026-12-30): 386 reads (8 averages, directions, pairs, all orders, price structure, index vs SPY; stop, bar and ATR bands inside the three checks). QQQ back over a still-falling 50-day +1.02 / +0.36 / +0.83R vs +0.02 / +0.08 / +0.09R; full uptrend pays nothing, full downtrend loses; ATR ≤ 4% of price ("calm") with 2 checks beat bigger movers with 3 in the zone in all three periods. Nightly: `gap_checks.trend_read` (`CALM_ATR_PCT` 4, `TREND_BACK`) → `trend` and per-name `a` in `gap_checks.json` → Today's card, Billboard `qqq_turn`. `knowledge/gap-trend-width-2026-12.md`. | ~350 |
| `scripts/analyze_turn_edges.py` | The gap trade's market reads on nine Live edges, companies as they were (TURN-EDGES, 2026-12-30): found by the replay's finders, traded by `edge_board.trade`. QQQ 4–15% below its high: +0.64 / +0.21 / +0.60R vs +0.25 / +0.04 / +0.04R, ahead 26 of 27, and under the 200-day it separates making from losing. Calm (ATR ≤ 4%) works on the three Top 30 lists only; the turn doesn't carry over. App: `EDGE_DATED` (a test compares it with `knowledge/turn_edges/results.json`). `knowledge/turn-edges-2026-12.md`. | ~250 |
| `scripts/analyze_rest_takeoff.py` | Rested legs and industry take-offs on companies as they were, and the Nasdaq zone on RS ranks 51–100 (EDGES-DATED-REST, 2026-12-31): quiet rests +1.06R since 2018 (194; the card had said +6.47R on today's companies with overlapping trades), heavy −0.27R; take-offs no better than equal RS elsewhere; the zone +0.26 / +0.42 / +0.61R vs about 0, ranks it had not been tried on. App: `RESTED_HISTORY`, `RESTED_BO`, `EDGE_DATED` `gs` / `wide` (test-compared). The live record's yardstick is now `edge_board_replay.py --dated`: use that mode, not the plain one. `knowledge/rest-takeoff-2026-12.md`. | ~300 |
| `scripts/analyze_entries_exits.py` / `scripts/entries_exits_report.py` | Entries × exits study (ENTRY-EXIT-WIDE, 2026-12-23): 44 entries the charts draw (same-day U&R, delayed reclaims by days under the average, base-high breaks, gaps, RMVP, RS line, divergences…) × 22 exits (old vs live engine rules one change at a time, averages, chart signals) on the Top 30 RS list, 2018–26, main window from `MAIN_FROM` 2022. `engine()` is a second port of `advance.js`, checked on the shared parity fixture: port rule changes there too. Constants in README. Finding: 1–10 day 9EMA reclaims work like same-day U&Rs, 85% fit that rule too but most have left the Top 30; the 2026-12-23 exits beat the old ones; the two-close rule cost the most and was dropped the same day (TWO-CLOSE-RULE). `knowledge/entries-exits-study-2026-12.md`, ledger rows 189–204. | ~450 |
| `scripts/analyze_ma_cross.py` / `scripts/analyze_reclaim_watch.py` | Reclaim study (RECLAIM-WATCH, 2026-12-23). First: buy an undercut on the cross back over the level, at 3:30pm or at the close, on hourly bars since 2024 (Yahoo keeps ~730 days): the 21EMA cross made less, 9EMA and prior low level on best-case fills; 37–38% of crosses fail by the bell. Second: stocks that left the Top 30 within 25 sessions and reclaim the 9/21EMA (+0.20R vs +0.04R same-day baseline), and the corrected shuffle test: `luck(fair=True)` ranks each cut against its own shuffles; never compare raw R gaps across cuts of different sizes. `knowledge/reclaim-study-2026-12.md`, ledger rows 207–213. | ~300 |
| `scripts/recheck_rule_search.py` | Fair luck test for rule searches (NOISE-LINE-FAIR, 2026-12-23): each rule against its own shuffles, results flipped in whole blocks, one way at a time (`flip`, `fair_search`: stock, stock and quarter, month, quarter), worst luck counts. Modes `stages` (10-year radar trades), `picks`, `shipped` (off-list reclaims, #1 in industry). Blocks must be as long as the trades: sliding results or flipping weeks passed far too much. `knowledge/noise-line-recheck-2026-12.md`, ledger row 218. `scripts/shortlist_rules.py`: the same rules on R alone (`GAP_MIN`, `YEARS_MIN`, `MIN_YEAR`), for ideas to test next, and `--check` on trades outside the search plus the app's Top 30 (mostly inside it; REVISIT-LIST). | ~200 |
| `scripts/feature_library.py` / `scripts/analyze_feature_split.py` / `scripts/analyze_market_link.py` | **The shared feature list** (FEATURE-LIBRARY, owner ask 2026-12-23): 198 features in 11 families, each one line with a plain definition; every trade study runs all of them on its trades (`read`, `report --log`) and adds at least three. Rules, results and untested ideas: `knowledge/feature-library.md`; rows in `knowledge/features/results.csv`. Share price must be split-undone (`unsplit`): Yahoo's adjusted price is hindsight. Shuffles ≥ 50× features. First run (WINNERS-LOSERS, `knowledge/winners-losers-2026-12.md`): the #1 RS stock of its industry beat the rest on the Top 30, also against the same day's other trades, but not among a day's off-list reclaims (+0.91 vs −0.17R on Top 30 21EMA U&R; ties broken by `theme_radar.rs_score`). | ~400 |
| `scripts/analyze_rank_volume.py` | Industry rank, RS rank, dollar volume, weekly facts on the app's Top 30 trades (RANK-VOLUME, 2026-12-24): #1 in industry is a step, not a ladder; with top 10 RS +1.27R vs −0.38R for top 10 but not #1; $1B+ a day helped Top 30 breakouts only (next row). App's current exits are `eng_no2c` in the trade tables, NOT `eng` (that one still has the dropped two-close rule). `knowledge/rank-volume-study-2026-12.md`. | ~250 |
| `scripts/analyze_big_volume.py` | $1B+ a day on breakouts, tested off the Top 30 (BIG-VOLUME-BREAKOUT, 2026-12-24): fails there (0.00 vs −0.03R). Stocks that move with SPY (`corr60`) led there (next row); holding a breakout that closed back under the entry beat selling that close. Days touching both entry and stop are counted as stopped: check the other order before comparing an intraday entry with a close entry. `knowledge/big-volume-breakout-2026-12.md`. | ~300 |
| `scripts/analyze_spy_linked.py` | Correlation with SPY of 0.5+ over 60 sessions as one level, on ranks 1–100 (SPY-LINKED, 2026-12-24): Top 30 breaks +0.58 vs −0.05R; ranks 51–100 undercuts +0.32 vs −0.02R, breaks +0.10 vs −0.09R but level with the same day's others. Under 0.2 (moves on its own) lost on all six cuts, breaks −0.29 vs +0.08R: earns a Picks mark; the linked end is Lab only. `knowledge/spy-linked-study-2026-12.md`. | ~250 |
| `scripts/analyze_leaders_linked.py` | Share of the Top 30 that follows SPY (60-session correlation 0.5+) as a market sign, on at 40% (LEADERS-LINKED, 2026-12-24): on beat off on 23 of 25 entries (Top 30) and 24 of 25 (ranks 31–100), and on every close with no setup, so it is a day read, not a breakout read. On the Billboard (reversed 2026-12-24: the first cut took out only its best 3 of 51 stretches; with best and worst 3 out +0.21R on breaks). About half the lift is SPY's. `knowledge/leaders-linked-study-2026-12.md`. | ~300 |
| `scripts/analyze_stacked_edges.py` | #1 in industry × top 10 by RS × moves with SPY on the app's Top 30 (STACKED-EDGES, 2026-12-24): all three +3.10R on undercuts (list +0.34R), +1.19R on breaks (+0.14R); AXTI is over half of the box, without it +1.43R vs +0.24R. `--saved knowledge/entries_exits/top30_trades.csv.gz` rebuilds tables A-G in seconds with no download. Nightly reader `theme_radar.stack()` (`RC_WITH_CORR` 0.5, `RC_SIGN_SHARE` 0.4, `RC_SIGN_SESSIONS` 130, `RC_RISING_SESSIONS` 5) → radar `stack` → Today map, ▦ chip. `knowledge/stacked-edges-study-2026-12.md`. | ~250 |
| `scripts/leader_health.py` | Leader in a 15% pullback (LEADER-HEALTH, owner yes 2026-12-24; radar schema 9, run inside `theme_radar.py` → top-level `leader_health`, copied to waves): top RS leaders (RS 90+ at a 252-session closing high, $20M+/day) that then closed 15% under their peak within 126 sessions; the four green flags at the break (`LH_G*`: 200SMA +10%, 6-month +30%, break volume < 2×, peers' median RS 75+; red = 4 − green, the quant-2 tops study's), heavy-volume break, failed 50-day retest, 10 closes under the 50SMA, and the tested entry (study E5: U&R of the prior-day low within 40 sessions, stop 0.1 ATR under that low, 50SMA exit). Listed until a new high or 126 sessions, `gone` 5. Live record: breaks from `LH_LIVE_FROM` and their entries appended to `data/themes/leader_health_signals.csv`, scored nightly (`score`, eval_harness EV notes, open trades apart) into `leader_health.live`. Definitions = `knowledge/leader-greens-2026-12.md` option 1; parity on all 4,989 study breaks `scripts/leader_greens/parity_live.py`; card numbers `scripts/leader_greens/card_numbers.py` → `knowledge/leader_greens/card_numbers.json`. **Health score** (`lh_score`, `LH_SCORE_*`, −2..+3; the score study, same doc § The leader-health score): `sb` at the break, `sc`/`si`/`sv` tonight, the tested entry's `se`; logged `lh_break`/`lh_entry`, live tally by level (`by_lh`, `trades_lh`); parity on all 384,052 study state rows `scripts/leader_greens/parity_score.py`; app numbers `scripts/leader_greens/lh_score_constant.py`. PWA: `docs/CLAUDE.md` § `LEADER_HEALTH_HISTORY`. | ~250 |
| `scripts/vars_days.py` | VARS days (VARS-DAYS, 2026-12-28; radar schema 11, run inside `theme_radar.py` → top-level `vars`, copied to waves): of the last `VD_SESSIONS` 126 sessions, on how many a stock's move in its own ATRs (`VD_ATR` 14) beat SPY's in SPY's ATRs, ranked among tonight's RS 90+ names (`VD_MIN_RS`, `VD_MIN_DV` $20M a day, `VD_MIN_PRICE` $5, at least `VD_MIN_NAMES` 20); `VD_FEW` 59 or fewer = RS from a few big days. Appended nightly to `data/themes/vars_days.csv` (append-only). `day_counts()` = the plain count for every stock (radar schema 12 name field `vd`; beside it `mc`, market cap in $M from `data/themes/market_caps.json`, `CAP_MAX_AGE_DAYS` 120). Lookup card, Leaders sort and mark. Which leader to hold, not an entry signal. `knowledge/vars-rs-2026-12.md`. | ~70 |
| `scripts/vars_switch.py` | Big-company VARS switch (VARS-SWITCH, 2026-12-29; radar schema 14, run inside `theme_radar.py` → top-level `vars_switch`, copied to waves): `mega` = cap-weighted minus equal-weighted 126-session return of $1B+ names ($20M+ a day, $5+, caps when the window began), `fast` = the 13 lists of $5B+ RS 90+ names formed 66–126 sessions ago, top third by VARS days minus bottom over 63 sessions; each against its 2003–26 weekly history (`data/themes/vars_switch_history.csv`, frozen); state on / fading / off (`VS_MEGA_LOW` 1/3, `VS_FAST_ON` 0); `big` = tonight's $5B+ thirds (`VS_FLOOR_M`). Appended nightly to `data/themes/vars_switch.csv`. Our rules. Study `knowledge/vars-switch-2026-12.md`. | ~120 |
| `scripts/narrow_live.py` | Narrow the net (NARROW-NET-ZONE, 2026-12-30; radar schema 15, run inside `theme_radar.py` → top-level `narrow`, copied to waves): tonight's Top 30 as the dated study read it ($1B+ universe, by unrounded RS score) with each name's 3-month move, industry names on the list, same-industry triggers today, RSI(21), place in its industry, industry share over the 50-day and its distance under the 252-session closing high on QQQ's 63-session low (QQQ bars fetched by `fetch_bench`; industries from the baskets, then `market_caps.json` `industry` for names past a basket's 40); and the market's 10-day net new highs with 130 sessions of history (`NN_ZONE` 0.32–10.45). Our rules. Parity with the study: `scripts/narrow_net/live_parity.py`. Study `knowledge/narrow-net-2026-12.md`. | ~170 |
| `scripts/char_read.py` / `scripts/analyze_char_change.py` | Character change (CC-SCREEN / CC-STUDY, 2026-12-29; radar schema 13, `block()` run inside `theme_radar.py` → top-level `character`, copied to waves): Python twin of the PWA's `charRead` (parity test; port rule changes both ways). `broke` = through a 50-day that had held the stock down `MIN_HELD` 3+ times, `BROKE_RS` 60+, `BROKE_SESSIONS` 5, `MIN_PX` $5, `MIN_DV_M` $20M; `turn` = 50-day / 21EMA now support or resistance, `TURN_SESSIONS` 10. Live edge `cc`: over the prior day's high, stop that day's low, 50-day exit, `strict` (a day touching entry and stop counts as stopped), +0.34R vs +0.07R for other 50-day breaks; the bearish change doesn't predict weakness. **Back over the 30-week** (CC-WEEK, 2026-12-29): `character.w30` from `back_over_30w()` (`WEEK_*`: RS 75+, two weekly closes back over the 30-week, listed 5 sessions), Live edge `w30`: RS 90+ +1.06R vs +0.01R any Friday above it; study script `scripts/analyze_char_week.py`, `knowledge/weekly-character-study-2026-12.md` (also: the 50-day break by share of stocks above their 200-day). `knowledge/character-change-study-2026-12.md`. | ~250 |
| `scripts/edge_board.py` | Live edges (EDGE-BOARD, 2026-12-25; `theme_breadth.yml`, right after the radar): every tested edge in `radar_recent.json` as one list for Today, logged the evening it fires (append-only `data/themes/edge_signals.csv`; results once over in `edge_trades.csv`) and scored beside past records of the same length → DERIVED `data/themes/edge_board.json`. `EDGES` = each edge's tested entry, stop, exit and study; `trade()` is the one engine, also run by `scripts/edge_board_replay.py` (→ `knowledge/edge_board/backtest.json`, rerun it with `--dated` when `EDGES` or the engine changes) and `scripts/edge_board_overlap.py`. A new live edge: add it to `EDGES` and `candidates()`, rerun the replay (`--dated`), add its `ebEdges()` entry in the PWA. Study: `knowledge/edge-board-2026-12.md`; tests `tests/test_edge_board.py` | ~480 |
| `scripts/analyze_close_names.py` | How often a stock the app calls "close" to an edge turns on (CLOSE-NAMES, 2026-12-31), seven edges on companies as they were, 2002–26: distance decides (72 in 100 within 5 sessions at 0.25 ATR under the average, 4 in 100 for an ex-leader 5–10% under its 200-day), the same in all three periods; getting nearer adds nothing. Signals that were close first pay like the others (+0.58 / +0.32 / +0.44R in the Nasdaq's 4–15% zone); buying before the signal mostly paid less. App: `SIG_TURNED` in `docs/index.html`. Constants `BINS`, `WITHIN`, `FRESH`. Needs `$EL` (`scripts/early_leaders_hold/`). `knowledge/close-names-2026-12.md`. | ~350 |
| `scripts/signals_night.py` | What turned on tonight (SIGNAL-NEAR-ALERT, owner yes 2026-12-31): opens the app itself in headless Chromium on the night's files and asks its `SIGNALS` list, so no rule is copied → DERIVED `data/themes/signals_night.json` (`new` = on tonight, not in the `FRESH_SESSIONS` 5 before; an edge's first evening is a baseline). The app marks those "New"; `--post` sends the public list to the positions worker, which matches it with the owner's positions and watches and pushes (`worker-positions/src/signalPush.js`, `POST /signals/night`). `--replay N` rebuilds from committed evenings. A new `SIGNALS` row with role `entry` is covered with no edit here. Also the market push (MARKET-PUSH, 2026-12-31): `market_switch()` / `zone_switched()` = the Nasdaq's second close in a row in or out of its 4–15% zone, or its close back over a falling 50-day → `marketPush.js`. Every push is listed on the app's Alerts page (header bell, ALERTS-PAGE). | ~200 |
| `scripts/build_reading.py` | The list behind Lab → Reading (LAB-READING, owner ask 2026-12-30): every dossier in `knowledge/dossiers/` (front matter: title, added, topic, lead, optional `lab`) and every dated study → DERIVED `data/research/reading.json`; the app fetches the markdown itself when opened. Run it after adding or retitling one; `tests/test_reading.py` fails when one is missing. `WORDS_A_MIN`, `LEAD_MAX`, `TOPICS`, `TOPIC_OF`, `SKIP`. | ~120 |
| `scripts/quick_tests.py` / `scripts/quick_tests.js` | Quick tests' all-stocks numbers (QUICK-TESTS, 2026-12-29): the app's own trigger and trade code, lifted from `docs/index.html`, on the radar's cached charts → DERIVED `data/themes/quick_tests.json`. Nightly step in `theme_breadth.yml` (`--years 1`, ~20 s); `--years 5` by hand on a 10-year cache (~1 min). `MIN_DOLLAR_VOL`, `DVOL_SESSIONS`, `WARMUP`, `MIN_STOCKS`. `scripts/count_triggers.py` = how often triggers fire. | ~100 |
| `scripts/analyze_picks_buckets.py` / `scripts/analyze_fallen_strict.py` | PICKS-FROM-LISTS (2026-12-29): one same trade on every nightly Picks bucket and the tested lists: since 2018 the industry buckets did as well as any stock on the same night (−0.02R), the tested lists +0.17 to +0.42R better than the same night's stocks; June–Dec 2026 all lost alike. Compare lists by night on every signal, never on one-trade-at-a-time samples. `REAL_BARS` 700. `knowledge/picks-buckets-2026-12.md`; the owner said yes 2026-12-29: selector v10, see `scripts/CLAUDE.md`. Second script: the ex-leader edge with entry-day stops counted (+0.25R, was +0.32R) → `knowledge/leader_greens/edges/fallen_strict.json`. | ~200 |
| `scripts/sec_growth.py` / `scripts/growth_list.py` | Sales growers (GROWTH-LIST, 2026-12-25; `theme_breadth.yml`, after Live edges; each on its own step that can fail alone). `sec_growth.py`: SEC's balance-sheet lists show who filed a newer quarter, only those companies are re-read → DERIVED `data/themes/growth_facts.json`; needs no contact email. New tickers: `SEC_CONTACT_EMAIL=<set your own contact email> python3 scripts/sec_growth.py --refresh-companies` updates `data/themes/sec_companies.json` (run by hand; the email never goes in the repo). `growth_list.py`: tonight's list → DERIVED `growth_list.json`, append-only logs `growth_names.csv` / `growth_signals.csv` and their results `growth_year.csv` / `growth_trades.csv`. Study `knowledge/leader-fundamentals-2026-12.md`. |
| `scripts/bars_scoreboard.py` | Weekly entry scoreboard (BARS-SCOREBOARD): reruns the 30m-bar entry study (prior-low and key-MA undercut & rally, ORB, 21EMA tap, VWAP reclaim, pullback reversal, 10:05/15:30 triggers) over every pick day in the `bars` archive; writes one JSON (edge vs the 10:00 basket, fixed A–D grade, history). Research only: no repo writes; a Claude routine puts the JSON on the owner's cockpit page. Constants (`HORIZON`, `STOP_BUFFER_ATR`, `SPLIT_TOLERANCE`, `BAR_SCALE_TOLERANCE`, `READ_PRICE_SLACK_ATR`, `GRADE_*`, `PHASE_*`, `STUDY_VERSION`) are in-file and in README. See `knowledge/bars-entry-study-2026-12.md`. | ~400 |
| `scripts/theme_breadth.py` | Industry participation (THEME-BREADTH, owner yes 2026-12-10): % of each Finviz industry's largest stocks (≥ `MEMBER_MIN_CAP_M` $1B, top `MEMBER_TOP_N` 40) closing above SMA(10) / EMA(21). Members from the Finviz screener weekly (`MEMBERS_MAX_AGE_DAYS` 7; plain HTTP, then Chromium, else keep old file), closes from Yahoo spark (`SPARK_BATCH` 20). Upserts `data/themes/breadth.csv`, writes DERIVED `breadth_recent.json` (`RECENT_SESSIONS` 130). Daily run rewrites last `WRITE_SESSIONS` (5). Rows start `EMA_WARMUP_BARS` (63) sessions after a name's first close; a member refresh with more than `FINVIZ_MAX_FAILED_INDUSTRIES` (10) failed industries counts as blocked (old file kept). `--backfill [--bars-cache DIR]`. Workflow `theme_breadth.yml` (after Daily Picks). Themes (THEME-BREADTH-THEMES): same read for Finviz's 40 themes (`f=theme_<value>`, up to `THEME_MAX_PAGES` 10 pages), stocks in more than `THEME_MAX_SHARED` (3) themes count only in their `THEME_HOME_N` (2) home themes by Finviz sub-theme votes (`theme_baskets`, `data/themes/theme_subthemes.json`; THEME-HOME 2026-12-18, before: dropped), at compute time; the sub-theme lists refresh a slice per run when no member file was fetched (`refresh_subthemes`, `SUBTHEME_REQUESTS_PER_RUN` 90, `SUBTHEME_MAX_AGE_DAYS` 7; THEME-HOME-REFRESH 2026-12-20); `--types industry,theme`; a run refreshes at most one member file. Breadth files carry per-session `nn` and theme member lists `m`; a null last Yahoo spark close is filled from `fulldayPrice` and a rewrite with n < `BREADTH_KEEP_N_SHARE` (0.9) × stored n keeps the stored row (BREADTH-NULL-LAST, 2026-12-18). Thrust/broad-thrust logic is client-side (`PART_*` in `docs/index.html`). Research: `knowledge/theme-breadth-overheat-2026-12.md`. | ~350 |
| `scripts/basket_etfs.py` | Closest ETFs (BASKET-ETF, 2026-12-15): for every radar basket (industry + Finviz theme), Pearson r / beta of ~200 liquid ETFs' daily moves (`ETF_GROUPS` by kind, ≥ `ETF_MIN_DOLLAR_VOL_M` $5M/day) vs the basket `idx` over `ETF_CORR_SESSIONS` (60), top `ETF_TOP_N` (3, ties → more-traded) + SPY's r, and per ETF its top `ETF_TRACKS_N` baskets (`tracks`) → DERIVED `data/themes/basket_etfs.json` (schema 2). Same run writes the ETF board `data/themes/etf_board.json` (ETF-BOARD: last `ETF_BOARD_SESSIONS` 84 closes, above 21EMA/50/200 flags, % off 52w closing high; PWA Themes → ETFs ranks them like Ranks, Lookup on an ETF lists the groups it tracks; board schema 2 adds each ETF's RS line vs SPY, `rsl`/`rse` via `rs_facts()`, `BOARD_RS_MIN_BARS` 200). Step in `theme_breadth.yml` after the radar (`continue-on-error`). PWA shows them on Themes → Ranks/Radar and Lookup Inside (`BASKET_ETF_MIN_R` 0.8 and > SPY's r). | ~120 |
| `scripts/market_breadth_live.py` / `scripts/market_breadth.py` | Market breadth (MARKET-BREADTH / BREADTH-STUDY, 2026-12-21; owner ask: DeanFi's advance-decline data, "QQQ constituents under their 50 moving average … under 20 … everything is washed out"): Nasdaq-100 and S&P 500 % above 20/50/200-day (`MA_LENGTHS`), up/down, near 52w high (`HL_WINDOW` 252, `NEAR_HIGH_RATIO` 0.99), new highs/lows, McClellan, up-volume % from today's members' Yahoo bars (`theme_radar.RANGE` 2y, 200-session warm-up dropped) → DERIVED `data/market/breadth.json` (`BREADTH_SESSIONS` 252; `washout` = last close under `WASHOUT_LEVEL` 20 + sessions since + low; `thrust` = under `THRUST_FROM` 20 → over `THRUST_TO` 60 within `THRUST_WITHIN` 15; `overheat` = run of sessions ≥ `OVERHEAT_LEVEL` 80; `deanfi` = DeanFi's latest S&P 500 reading). Members `data/market/ndx_membership.csv` (jmccarrell/n100tickers) and `sp500_membership.csv` (fja05680/sp500), point-in-time, refreshed by `--refresh-members`. Step in `theme_breadth.yml` (`continue-on-error`, `MIN_PRICED_SHARE` 0.9 keeps the old file). PWA Today → Market breadth card (`BREADTH_*` in `docs/index.html`) + a live S&P 500 line read client-side from DeanFi's `daily_breadth.json` (raw.githubusercontent.com). DeanFi's history files are rebuilt from today's list and revised each run: don't backtest on them. Study: `knowledge/market-breadth-study-2026-12.md` (late overheat, ≥ 80% with no washout in 120 sessions: U&R −0.44R on index-member Top 20 RS, mixed on the app's radar Top 30 list, +0.23R vs +0.23R but +0.09R without one trade; the price twin QQQ RSI > 70 with no 8% drawdown in 120 sessions is negative on every list, Top 30 U&R −0.19R vs +0.23R, prior-day-high −0.57R vs +0.09R, § 4b; washout marks the zone, not the low). Research scripts `scripts/breadth_bars.py`, `scripts/analyze_market_breadth.py`, `scripts/analyze_market_breadth_gates.py`, `scripts/analyze_late_overheat.py` (BREADTH-LATE-OVERHEAT-CHECK), `scripts/analyze_overheat_twin_sweep.py` (TWIN-SWEEP: the QQQ twin's RSI / calm / drop / Top N swept with a circular-shift noise line, study § 4c). | ~250 |
| `scripts/theme_radar.py` | Theme radar (THEME-RADAR, 2026-12-14): per Finviz industry/theme, daily counts of members that burst (`LIQUID_DOLLAR_VOL_M` $100M/day, +`BURST_PCT` 4% in `BURST_SESSIONS` 3, above 21 EMA), sit Leading/Lagging (50 & 150 EMA, Martin Luk), are up `BONDE_PCT` 15% in 10 (Bonde) or surge on 2× volume (`VOL_SURGE_X`, Kell). Yahoo chart OHLCV for ~2,300 members (`FETCH_WORKERS` 4, spaced `MIN_REQUEST_GAP_S`; 429/403 pauses all workers, `RATE_LIMIT_ABORT` 5 stops the run; RADAR-YAHOO). DERIVED `data/themes/radar_recent.json` (last `RADAR_SESSIONS` 130, + basket index + today's per-name facts + `coverage`) and `radar_waves.json` (burst counts + industry-summed template series `market` + per-industry `tt_now`, ~55 KB, read by the Today lines and Picks chips; `waves_payload`). `name_flags(..., template=False)` skips the template for the studies. A run ending on an earlier session than the stored file keeps the stored file (RADAR-NO-REWIND, `would_go_backwards`). Under `MIN_SYMBOL_SHARE` 90% loaded → old files kept, step exits 1 (shows red; job continues); the PWA says when the radar's last date is behind the newest group data (RADAR-STALE). Step in `theme_breadth.yml` (`continue-on-error`). Waves are client-side (`RADAR_*` in `docs/index.html`); the PWA shows it on the **Themes** tab (Radar + Participation, trader filter `RADAR_TRADERS`, saved prefs `RADAR_PREFS_KEY`, Today new-wave line `TODAY_RADAR_MAX`; rows show the basket's 1M return and the count sorts put groups that fail both relative strength and trend — 1M under the median group's and most stocks Lagging — last: RADAR-ORDER, `RADAR_RET_SESSIONS`/`RADAR_WEAK_LAG_SHARE`/`RADAR_SORT_MIN_NAMES`), as burst days on the Lookup rank chart (with a % above 21EMA panel, `RANK_CHART_PART_PX`; cards show "NN% >21EMA"), and as a display-only ⚡ wave chip on Picks rows (`pickWaveStart`, THEME-RADAR-PICKS). Lookup lists a stock's Finviz themes (`LOOKUP_THEMES_OPEN` = `THEME_MAX_SHARED`). **Leaders (LEADERS, 2026-12-15, radar schema 4):** per stock RS rating (`RS_WINDOWS`/`RS_WEIGHTS`, 1–99 vs the radar universe), Minervini trend template score 0–8 (`TT_*`; `ttm` = which checks pass, `tts` = sessions in a row passing), % below the 52-week closing high, new-high flag; per basket per session `tt` (passing), `tt_n` (with a year of prices), `nh`. **Themes → Leaders** screens stocks and groups them by industry/theme (`LEADERS_*`); Today shows the market-wide count (`TODAY_LEADERS_SPARK`, LEADERS-TAPE) and Picks rows a `TT n/m` chip (LEADERS-PICKS); `knowledge/leaders-bottom-up-2026-12.md`. **M40 rank (MOM40, 2026-12-19, schema 7):** name fields `m40` (close ÷ 40-day SMA, Stockbee's momentum ratio) and `m40r` (rank among the Top RS pre-filter; `MOM_*`), waves `m40_ranks`; Picks chip, Leaders column and range filter (`MOM40_*` in the PWA); study `knowledge/stockbee-momentum-rank-2026-12.md`. **Rested leg (RESTED-LEG, 2026-12-20, schema 8):** top-level `rested` (copied to waves): Top RS names after a 90%+ 40-session leg, paused 3+ sessions, no one-day spike, as running / forming / triggered with trigger lines and the 5 ÷ 15-session volume read (`RL_*`); triggered rows appended to `data/themes/rested_signals.csv` (live track record, never rewritten); PWA chip, card, Today card, chart overlay (`RESTED_*`); a departed name stays in `rested.gone` `RL_GONE_SESSIONS` (5) sessions with why (RESTED-GONE); study `knowledge/rested-leg-robustness-2026-12.md`. **Leader health (LEADER-HEALTH, 2026-12-24, schema 9):** top-level `leader_health` (copied to waves) from `scripts/leader_health.py` (its own row); bars keep the open. **Off-list reclaims (RECLAIM-CARD, 2026-12-23):** top-level `reclaims` (copied to waves): stocks off the Top RS list (`RC_LIST_N` 30, `RC_LIST_SESSIONS` 25) that closed back above the 21/9EMA after 1–`RC_MAX_UNDER` 10 closes under (`items`), those still under with the price (`watch`), and the list's industry #1s (`first`, `RC_MIN_INDUSTRY` 5; `first_top` = also top `RC_FIRST_TOP` 10 by RS), and those that move on their own (`own`: correlation with SPY under `RC_OWN_CORR` 0.2 over `RC_OWN_SESSIONS` 60, not `RC_OWN_SKIP` drug industries) → Today card + Picks chip; `knowledge/reclaim-study-2026-12.md`. **RS line (RS-LINE-RADAR, 2026-12-16, schema 5):** each stock's close ÷ SPY (`RS_BENCH_SYMBOL`, one extra fetch, `fetch_bench`, never fatal), `rs_line_flags()`: name field `rsl` (% below the line's 252-session high, 0 = at a high), counts `rsl`/`rslp` ("before price": line at a high, close not at its 52-week closing high), waves `rsl_names`; Leaders toggles, Picks chip, Today count, Lookup (`RS_LINE_MIN_SCHEMA` in the PWA). **Levels (SCREEN-LEVELS, 2026-12-17, schema 6):** `bars_from_chart` keeps high/low; `level_facts()` adds name fields `c`, `atr` (Wilder 14, `LEVEL_ATR_PERIOD`), `adr` (ADR% over `LEVEL_ADR_SESSIONS` 20), `e9`/`e21`/`s50` (`LEVEL_EMA_FAST` 9, `BURST_EMA_SPAN` 21, `LEVEL_SMA_MID` 50; EMAs null under `LEVEL_EMA_MIN_BARS` 63), `s10`/`s200` (`LEVEL_SMA_SHORT`/`LEVEL_SMA_LONG`), `dh` (sessions since the 52-week closing high), last-bar `ins`/`nr7` (`LEVEL_NR_SESSIONS` 7)/`stk` (10 > 21 > 50 > 200); $ values `LEVEL_SIG_DIGITS` 5 significant digits; for the PWA's free-form MA extension filters and saved scans (PWA SCREEN core: `SCREEN_*`, `PICK_EXT_KEYS`/`LEADERS_EXT_KEYS`, `PICK_RANGE_KEYS`/`LEADERS_RANGE_KEYS`, `LEADER_SCANS_KEY`, `PICK_PRESETS_KEY`; `docs/CLAUDE.md` § Pick filters). Basket index `idx` compounds the **median** member's daily move (schema 3, THEME-RANKS: the mean let one unadjusted reverse split swing a basket +67% in a day); **Themes → Ranks** ranks every theme/industry by it over 1W/1M/3M with rank change vs 5/10/20 sessions (`THEME_RANK_*`, `knowledge/theme-ranks-2026-12.md`). Tapping a Participation or Ranks row opens it in place (GROUP-DETAIL, 2026-12-18: return / rank / % above 21EMA chart, stocks above/below the 21EMA, heat-map view; `GD_*`, `PART_BACKS`, `docs/CLAUDE.md`); research measure `g_rank_chgN` (`RANK_CHG_NS`) in `scripts/radar_measures.py`. Study: `scripts/analyze_theme_radar.py` (pp) and `scripts/analyze_radar_tails.py` (THEME-RADAR-TAILS: every scanned name as a trade in R, low-of-entry-day or 1-ATR stop, 21EMA exit, 5R+/10R+ rates, group tail capture recall/lift, `--picks`; constants in README) and `scripts/analyze_radar_stages.py` (THEME-RADAR-STAGES: flags as where-to-look, stock features and setups over 10 years of daily bars, per-year results; two-feature cuts ranked by the worse half against a shuffled noise line; article traits: linearity `lin20`/`er20`, 5-day range, RS vs group, ADR, breadth, follow-through; `--trades-out/--trades-in` pickle for reruns) and `scripts/analyze_radar_position.py` (THEME-RADAR-POSITION: probe → cut → add as one position per stock per wave; compare `r_per_unit`) and `scripts/analyze_radar_measures.py` (THEME-RADAR-MEASURES: group participation ×10 definitions as where-to-look, orderly/choppiness measures per trade, follow-through gates in the position sim; definitions in `scripts/radar_measures.py` and the study doc § Definitions) → `knowledge/theme-radar-study-2026-12.md`. Judge entry scans on R with the tail, not pp. | ~250 |
| `scripts/dev/pwa_smoke.js` | PWA smoke check (DEV-SMOKE; DEEP 2026-12-16): phone viewport, clicks every tab and sub-view (`VIEW_SELECTOR`) and runs `LOOKUP_QUERIES`, reports console errors / NaN text / overflow / failed requests, screenshots; live URL by default or a local `docs/` server. Run before a `docs/` PR and after merge (`pwa-check` skill). CI `pwa_smoke.yml` runs it on `docs/` PRs, on `docs/` pushes to default (live, waits for the deploy) and weekday evenings (live, after EOD data). Constants `DEFAULT_URL`, `DEVICE`, `TAB_SETTLE_MS`, `OUT_DIR`, `SMOKE_REQUESTS_FAIL`, `VIEW_SELECTOR`, `LOOKUP_QUERIES`, `LOOKUP_SETTLE_MS`, `TAP_MIN_PX`, `SMOKE_DEEP`; writes an `index.html` contact sheet. | ~80 |
| `scripts/validate_data.py` | Data contract check (CI-GATES): headers, unique keys, no weekend/holiday dates, rows per date (`SECTORS_PER_DATE`, `INDUSTRIES_MIN_PER_DATE`), deltas for every snapshot date (`KNOWN_DELTA_GAPS`), newest-date group names in the taxonomy map (#265), ranges, `picks_latest` = newest history slice, JSON parses (api/, picks/, themes/; radar series line up with `dates`, `RADAR_SERIES_KEYS`); `--base <ref>` adds the append-only check. Runs in the PR `test` job and after every data job (`validate_data.yml`). See `OPS.md`. | ~200 |
| `scripts/check_freshness.py` | Stale-data check (FRESHNESS, 2026-12-15): newest session in every store the app reads (`STORES`: snapshots, deltas, SPY, agent feed, picks, ATRP, AI, 10:05/15:30 reads, breadth, radar, waves, basket ETFs) vs the newest it should hold by now (`READY_EOD` 20:00, `READY_PICKS` 21:00, `READY_THEMES` 22:00, `READY_MORNING` 11:30, `READY_PRECLOSE` 16:30 ET); the `bars` archive by week (`BARS_READY_BY` Monday 08:00 ET). `--now` replays a moment. Runs in `validate_data.yml` after data jobs + 2 weekday schedules; a stale store opens one "Stale data" issue a day, never fails the run. `AI_DISABLED` skips the AI store. `bars_scoreboard.py` uses `last_completed_week` to refuse (exit 3) an archive missing last week. See `knowledge/investigations/data-freshness-2026-12-15.md`. | ~150 |
| `scripts/collect_morning.py` (RS-TODAY; MORNING-TESTED: also quotes last night's Live edges stocks, `EDGE_MAX_TICKERS` 120, → `<session>_edges.json`, read by Watchlist → Tested entries when live quotes don't load) | Morning / pre-close status writer (see `scripts/CLAUDE.md` § WS3). Since 2026-12-16 it also scrapes `MORNING_BENCH_TICKERS` (SPY, QQQ) in their own request (the screener drops ETFs from a mixed stock/ETF `t=` list) → DERIVED `data/picks/sessions/<session>_bench.json`, so Morning cards show "vs SPY today" at the same moment; and `fetch_ticker_quotes` asks once more for missing tickers on their own (a watched/held ETF gets its quote). | ~50 |
| `scripts/scan_alerts.js` | Nightly scan alerts (SCAN-ALERTS, 2026-12-17): after the theme radar run, reads the owner's alerting saved Leaders scans from the `finviz-positions` worker (`GET /scans/defs`, ingest token), evaluates each on `radar_recent.json` with the PWA's own screen code (extracted verbatim from `docs/index.html`, same grabs as `tests/test_pwa_screen.py`; a missing marker exits 1), and posts `{radar_date, coverage, results:[{user_id, id, scr_key, syms, carry}]}` to `POST /scans/results` (`carry` = last night's names missing from today's file). The worker works out what's new, stores it with a compare-and-set and sends one combined push; worker constants `SCANS_MAX_PER_USER` 12, `SCAN_MAX_SYMS` 3000, `SCAN_ALERT_MIN_COVERAGE` 0.98, `SCAN_PUSH_NAMES_MAX` 5 (`worker-positions/src/scans.js`). Script constants `DEFAULT_POSITIONS_API`, `REQUEST_TIMEOUT_MS`. Step in `theme_breadth.yml` (`continue-on-error`). `--dry-run`, `--defs FILE`, `--gap FILE` (tonight's `gap_checks.json`, for the gap-trade lists; missing or stale = those scans wait), `--growth FILE` (tonight's `growth_list.json`, for the sales-grower switches, same rule). See `planning/scan-alerts.md`. | ~120 |
| `scripts/merge_tier.py` | Labels each PR auto / watched / owner (`PATH_RULES`, `SENSITIVE_JS_FUNCS` + their callees, threshold constants from `docs/CLAUDE.md`, test-weakening checks). CI runs the base branch's copy. See `OPS.md` § 1. | ~250 |
| `scripts/check_static.py` | `node --check` on the PWA's inline script and `docs/sw.js`, JSON parse of `releases.json`/`manifest.json` (`lint` job). | ~60 |
| `scripts/dev/merge_drivers.py` | Git merge drivers (MERGE-DRIVERS, 2026-12-16; `.gitattributes`): `docs/releases.json` entries, `docs/sw.js` CACHE (both bumped → max+1), markdown added lines/rows (table rows matched by first cell, merged word by word). `sync` = merge default + fix an identical CACHE/`current` bump + release checks. `install` runs from the SessionStart hook. OPS.md § 3b. | ~300 |
| `scripts/dev/whatsnew.py` / `scripts/dev/whatsnew_shot.js` | What's New helpers (WHATS-NEW-2, 2026-12-22): the tidy check (bullets moved / reworded / gone vs default, last week's entries; `RECENT_DAYS` 7) and the picture maker (phone viewport → `docs/whatsnew/*.webp`, `MAX_KB` 90). Rules: `docs/CLAUDE.md` § Writing What's New. | ~110 |
| `scripts/dev/merge_green.py` | Merges a PR only if every check passed (MERGE-GREEN-CHECK, 2027-01-01); dry run unless `--merge`, owner tier needs `--owner-yes`. Constants `REQUIRED` (= OPS.md § 2, tested), `WAIT_MINUTES` 20, `POLL_SECONDS` 30, `COMPARE_FILE_CAP` 300. OPS.md § 2. | ~150 |
| `scripts/smoke_live.py` | After a merge or worker deploy: Pages serves the merged `index.html` (`PAGES_WAIT_SECONDS`), the live app renders Picks with no page errors, all three workers' `/health`. `smoke_live.yml` opens an issue on failure. | ~120 |
| `scripts/seed_taxonomy.py` | Seeds `data/finviz_sector_industry_map.{json,csv}` by parsing fasiha/finviz-git-scraper's `map-sec_all.json` (plain HTTP — no Playwright, no Cloudflare). Run once; re-run only after Finviz restructures taxonomy. Validates against snapshot CSVs automatically. | ~80 |
| `dashboard/app.py` | Streamlit dashboard: Snapshot, Top Movers, Time Series, Momentum tabs | ~100 |

> Token estimates are rough input-only counts for the script files themselves. Actual session costs depend on how much data context you load. Use `/context` to monitor live usage.

---

## Data directory structure

```
data/
  api/
    manifest.json         # DERIVED (rebuilt each run): freshness + file index + config for the public agent feed
    latest_signals.json   # DERIVED (rebuilt each run): versioned top-N signal summary; external agent read contract
  sectors/
    snapshots.csv    # append-only; one row per (date, sector)   ~11 rows/day
    deltas.csv       # append-only; one row per (date, sector)   ~11 rows/day
  industries/
    snapshots.csv    # append-only; one row per (date, industry) ~150 rows/day
    deltas.csv       # append-only; one row per (date, industry) ~150 rows/day
  benchmark/
    snapshots.csv    # append-only; one row per (date, ticker) for BENCH_TICKERS (SPY/QQQ/IWM); raw perf_* (never spread-only) + full quote-page field set (issue #419)
  finviz_sector_industry_map.json  # static; sector→industry containment tree; re-seed if Finviz restructures
  finviz_sector_industry_map.csv   # flat (finviz_sector, finviz_industry) pairs; for pandas joins
  market/
    breadth.json              # DERIVED (MARKET-BREADTH): Nasdaq-100 + S&P 500 % above 20/50/200-day, washout/thrust/overheat facts; Today card
    ndx_membership.csv / sp500_membership.csv  # point-in-time index members (ticker, start_date, end_date blank = member)
  themes/
    breadth.csv               # upsert on (date, basket_type, basket): pct_above_10sma, pct_above_21ema, n (basket_type "industry" or "theme"; history backfilled with TODAY's members = survivorship)
    breadth_recent.json       # DERIVED: last 130 sessions, wide layout, read by the PWA Participation view
    industry_members.json     # weekly: per industry, up to 40 largest $1B+ tickers from the Finviz screener + fetch date
    theme_members.json        # weekly: per Finviz theme, ALL $1B+ members by market cap (raw, before the 4+-theme de-dup) + fetch date
    breadth_recent_theme.json # DERIVED: same layout as breadth_recent.json for theme baskets (after de-dup)
    radar_recent.json         # DERIVED (THEME-RADAR): per industry/theme counts of bursts, Leading/Lagging, 15%/10d, volume surges; last 130 sessions
    radar_waves.json          # DERIVED: burst counts only from the same run (Today tab's new-wave line)
    edge_signals.csv          # APPEND-ONLY (EDGE-BOARD): every tested edge's signal, the evening it fired
    edge_trades.csv           # APPEND-ONLY: a signal's result once it's over (closed, or no entry in its window)
    signals_night.json        # DERIVED (SIGNAL-NEAR-ALERT): what is on, close and new on each tested edge tonight; Today's New marks + the evening push
    edge_board.json           # DERIVED: tonight's list + live record beside the backtest (Today → Live edges)
    sec_companies.json        # {ticker: [SEC company number, 1 if a bank, broker or insurer]}; sec_growth.py --refresh-companies adds new tickers
    market_caps.json          # Finviz market cap per stock with its date, updated from the member refreshes (theme_breadth.save_caps); `industry` = each stock's Finviz industry from the same pages (NARROW-NET-ZONE)
    vars_days.csv             # APPEND-ONLY (VARS-DAYS): every RS 90+ name's VARS days and rank, each night
    gap_checks.json / gap_checks.csv  # DERIVED / APPEND-ONLY (GAP-CHECKS): the gap trade's three checks per Top 30 stock, tonight / every night
    growth_facts.json         # DERIVED: latest reported sales growth and share change per company (sec_growth.py)
    growth_list.json          # DERIVED: tonight's sales growers + live record (Today → Sales growers)
    growth_names.csv, growth_signals.csv  # append-only: names and trade signals the evening they first show; results in growth_year.csv, growth_trades.csv
    basket_etfs.json          # DERIVED (BASKET-ETF): top 3 closest-tracking ETFs per industry/theme basket (r, beta) + SPY's r; per ETF kind + tracks
    etf_board.json            # DERIVED (ETF-BOARD): ~200 liquid ETFs' last 84 closes + trend facts, read by Themes → ETFs
  research/
    lab.json                  # hand-written backtest findings read by the PWA Lab tab (LAB-TAB, `LAB_URL`); schema in docs/CLAUDE.md; checked by validate_data.check_lab_shape
    reading.json              # DERIVED (LAB-READING): the dossiers and studies listed on Lab → Reading; scripts/build_reading.py
    lab_trades.json           # DERIVED (LAB-LIVE): 10 years of trades behind the Lab findings, columnar, closed ones only
    lab_live.json             # DERIVED nightly: trades since `cut` + `now` (tonight's Top RS list with its facts)
  picks/
    history/picks_YYYY-MM.csv # append-only picks history, ONE FILE PER MONTH (PICKS-CSV-SIZE #455); read/write only via scripts/picks_store.py
    picks_latest.csv          # newest night of Picks: Top 30 by RS + tested lists (selector v10, `collect_picks.py --lists` in theme_breadth.yml) — what the PWA reads
    picks_legacy_latest.csv   # newest night of the old industry buckets (`LEGACY_BUCKETS`); only the PWA's Legacy → Old picks reads it (PICKS-FROM-LISTS)
    atrp_latest.json / rmvp_latest.json / trend_latest.json  # DERIVED each EOD picks run: ATRP facts / live RMVP pivots / trend+U&R facts (EMA9/21 rising, prior-low U&R, stop in ATR; TREND-PICKS, `TREND_*` in price_history.py) plus `rs` (RS rating, radar file) and `dvol20_m` (20-session $ volume, `DVOL_SESSIONS`; TOP-RS-CHIP-FACTS) per ticker (same Yahoo pull)
    market_state.json         # DERIVED each EOD picks run (`scripts/market_state.py`, MARKET-STATE; `MS_*`/`FTD_*` constants): SPY/QQQ uptrend facts + follow-through-day state; Today line; `qqq_overbought` (TWIN-DISPLAY; beside it `qqq_pullback`, BILLBOARD-WATCHLIST: 8% off within `PB_WINDOW` 20 sessions and above the 200-day; `qqq_overbought` = QQQ RSI(14) > `OB_RSI_LEVEL` 70 with no `OB_DROP` 8% drop for `OB_CALM_SESSIONS` 120 sessions, the study's tested reading) for the Today billboard and Picks banner
    display_methodology.json  # versioned display/scoring constants for Picks (All/Focus); see § Picks pipeline
    ariel_match_config.json   # documentation-only Ariel-match constants; no anti-drift guard (see § Picks pipeline)
    eval/group_scores.csv     # DERIVED (rebuilt daily, not append-only): picks alpha scoreboard; see scripts/evaluate_picks.py
```

### finviz_sector_industry_map files

Seeded by `scripts/seed_taxonomy.py` from [fasiha/finviz-git-scraper](https://github.com/fasiha/finviz-git-scraper/blob/main/map-sec_all.json) — a nightly-updated Finviz treemap archive. No Playwright or Cloudflare involved; plain HTTP from raw.githubusercontent.com.

- **Coverage:** 11 sectors, 145 industries (144 match our tracked industries; 1 extra `Infrastructure Operations` not yet in our data)
- **Accuracy:** 100% match against `data/industries/snapshots.csv` as of 2026-06-24
- **Freshness:** Re-run `seed_taxonomy.py` if Finviz restructures taxonomy (rare, ~once/year). The script cross-validates and reports any mismatches.
- **Usage:** Load with `json.loads(Path("data/finviz_sector_industry_map.json").read_text())["sectors"]` → dict of `{sector: [industry, ...]}`. Enables INS-7 sector breadth and Task 6b sidebar filter.

### snapshots.csv columns
`date, collected_at, group_type, name, stocks, market_cap, pe, fwd_pe, perf_day, perf_week, perf_month, perf_quarter, perf_half, perf_year, perf_ytd, avg_volume, rel_volume, change`

- `perf_*` values are raw percentages (e.g., `2.34` = +2.34%)
- `market_cap` is in billions (e.g., `1.23` = $1.23B)
- `avg_volume` is in raw units (e.g., `1230000`)
- Null values stored as empty string in CSV

### benchmark/snapshots.csv columns (issue #419)

`date, collected_at, ticker, perf_day, perf_week, perf_month, perf_quarter, perf_half, perf_year, perf_ytd`,
then the full ETF quote-page field set, appended after `perf_ytd`:
`price, prev_close, high, low, sma20, sma50, sma200, dist_52w_high, dist_52w_low, range_52w, rsi_14, beta, atr, volatility, volume, avg_volume, rel_volume, market_cap, pe, fwd_pe, target_price, recom, short_ratio, short_float, inst_own, inst_trans, shs_outstand, shs_float, dividend, dividend_ttm, dividend_est, payout, income, sales, optionable, shortable, index, employees`

- **One row per `(date, ticker)`** for each ETF in `BENCH_TICKERS = ["SPY","QQQ","IWM"]` (`scripts/delta_config.py`; add a ticker there to start collecting it). Uniqueness/eviction key is `(date, ticker)`. SPY-only before 2026-09-28. **Every reader must filter to `RS_BENCHMARK_TICKER = "SPY"`** (`compute_deltas.load_benchmark` and `evaluate_picks.compute_scores` do) — RS and picks alpha are always vs SPY. Only a SPY scrape failure exits `collect.py` non-zero; a QQQ/IWM failure is a `::warning::` so it can't block deltas/picks.
- Unknown quote-page labels are logged as `[warn] Unknown <T> quote labels` and **not** written — add them to `BENCH_FIELD_MAP` + `BENCH_CSV_COLUMNS` to keep them.
- The first 10 columns (through `perf_ytd`) are unchanged in name and order — `compute_deltas.py`'s RS computation reads them as before.
- `perf_*` are parsed floats; all other fields are raw Finviz text as shown on the quote page (e.g. `range_52w` = `"593.21 - 712.80"`, `volatility` = `"1.24% 1.87%"`, `dist_52w_high` = `"-4.12%"` = % below the 52-week high).
- Schema is append-only and backfill-safe: rows collected before 2026-09-20 leave the new columns blank (Finviz has no historical quote endpoint, so those days are unrecoverable).
- **Backfilled rows:** SPY 2026-11-04 → 11-19 and QQQ/IWM 2026-09-28 → 11-19 (missed during the ETF quote-parser outage; QQQ/IWM had never been collected before 11-20) were written by `scripts/backfill_bench_perf.py` from Yahoo daily closes: `perf_*` only, every quote-page field blank, `collected_at` = the backfill time (2026-12-11). The SPY 2026-11-30 row was rewritten the same way (`--replace`, BENCH-1130): the original was scraped at 04:07 ET on Dec 1, so it held a Dec 1 pre-market quote. Finviz perf windows it reproduces: day/week/month/quarter/half = 1/5/21/63/126 sessions, year = last close ≤ date − 365 days, ytd = vs the prior year's last close (matches collected rows to 0.02pp).
- Unknown quote-page labels are captured under a normalized name and logged as `[warn]` in the collect run, so a future Finviz label change is CI-visible instead of silently dropped.

### deltas.csv columns

> The schema is generated from `scripts/delta_config.py` (`delta_columns()`) — the single
> source of truth. `compute_deltas.py`, `export_db.py`, and `dashboard/app.py` all import it.
> Lookback windows are **trading sessions** `[5, 10, 20, 50]`, not calendar days.

`date, name, rank_day, rank_week, rank_month, rank_quarter, rank_half, rank_year, rank_ytd`,
then for each window `W` in `5/10/20/50`: `rank_week_delta_Wd, rank_month_delta_Wd, rank_ytd_delta_Wd, perf_week_delta_Wd, perf_month_delta_Wd, perf_ytd_delta_Wd`,
then the momentum columns: `momentum_score, momentum_confirmed, momentum_weighted_mid, momentum_weighted_fast, momentum_accel, regime_short_long, rank_trend_slope, rank_agreement`,
then the RS (relative-strength vs SPY) columns: `rs_day, rs_week, rs_month, rs_quarter, rs_half, rs_year, rs_ytd, rs_score, rs_agreement, rs_confirmed, rs_slope, rs_accel, rs_regime_short_long`,
then the RS discrete flags: `beats_benchmark_day, beats_benchmark_week, beats_benchmark_month, beats_benchmark_quarter, beats_benchmark_half, beats_benchmark_year, beats_benchmark_ytd, rs_new_high, rs_cross`.

- `rank_*` values: rank 1 = best performer. Derived from `perf_*` values, never scraped.
- `rank_*_delta_Wd`: positive = improved (rose in ranking). E.g., `+6` means 6 spots better than W trading sessions ago.
- **YTD reset (YTD-RESET, 2026-12-12):** `rank_ytd_delta_Wd`/`perf_ytd_delta_Wd` are blank when the lookback date is in an earlier calendar year (Finviz YTD restarts in January), and `rank_trend_slope` fits only this year's sessions. `compute_deltas.YTD_DELTA_METRICS`. The PWA Movers tab says "YTD restarted with the new year" instead of "accumulating" while YTD is blank but Month has data.
- `momentum_score`: 0–1 float; average percentile rank across 6 perf timeframes (week → YTD; day excluded as too noisy). Higher = stronger broad momentum.
- `momentum_confirmed`: `momentum_score × rank_agreement` (strength gated by cross-timeframe consistency).
- `momentum_weighted_mid` / `_fast`: percentile means weighted toward 1mo/3mo / week respectively (day excluded from both; `_fast` leans on week to catch fresh rotation).
- `momentum_accel`: change in `momentum_score` over `ACCEL_WINDOW` (10) sessions; positive = building.
- `regime_short_long`: short- minus long-horizon percentile (range ~[-1,1]); positive = emerging leader, negative = fading. Short bucket: `perf_week + perf_month`. Long bucket: `perf_quarter + perf_half + perf_year`. Configured in `scripts/delta_config.py` as `REGIME_SHORT` / `REGIME_LONG`.
- `rank_trend_slope`: negated least-squares slope of `rank_ytd` over the trailing window; positive = improving.
- `rs_day/week/month/…/ytd`: RS spread = `group_perf_X − SPY_perf_X`; positive = beating the market. NaN when `data/benchmark/snapshots.csv` has no row for that date.
- `rs_score`: 0–1; fraction of 6 timeframes (week → YTD; day excluded as too noisy) where the group's RS spread (group_perf_X − SPY_perf_X) is positive. Unlike `momentum_score` (cross-sectional peer rank), this is an absolute signal — a rising tide does not inflate it. `RS_SLOPE_COL = "rs_month"` is the canonical RS line for `rs_slope`. `RS_AGREEMENT_COLS = ["rs_month","rs_quarter","rs_half"]` drive `rs_agreement`.
- `rs_agreement`: 0–1; sign consistency of RS spreads across mo/qtr/half. Computed as |mean(sign)| where sign = +1 if rs > 0, −1 if rs < 0. 1.0 = all three same direction.
- `rs_confirmed`: `rs_score × rs_agreement` (breadth of outperformance gated by directional consistency).
- `rs_slope`: LS slope of `rs_month` over `SLOPE_WINDOW` sessions; positive = outperformance building. `RS_REGIME_SHORT/LONG` configure `rs_regime_short_long` buckets.
- `rs_accel`: change in `rs_score` over `ACCEL_WINDOW` sessions; positive = more timeframes flipping positive vs SPY.
- `rs_regime_short_long`: short-horizon RS breadth (fraction of rs_week/rs_month > 0) minus long-horizon breadth (rs_quarter/rs_half/rs_year). Range [−1, 1]; positive = emerging RS leader.
- `beats_benchmark_{day,week,month,quarter,half,year,ytd}`: 1 when `rs_X > 0`, 0 when `rs_X ≤ 0`, blank when SPY absent. `RS_BEAT_TIMEFRAMES` lists the suffixes.
- `rs_new_high`: 1 when `rs_month` equals or exceeds its trailing `RS_NEW_HIGH_WINDOW = 20` session maximum (IBD-style RS-new-high flag). NaN if < 2 sessions of overlapping data.
- `rs_cross`: 1 when `rs_month` crossed from ≤ 0 to > 0 within the last `RS_CROSS_WINDOW = 5` sessions (rotation trigger). 0 if today's RS is non-positive or group was already above 0 throughout window.
- Delta/momentum/RS columns are `NaN` until enough history exists (e.g., 50d deltas need 50+ sessions; accel/slope need 10).

### PWA display thresholds

The PWA (`docs/index.html`) has its own set of display/scoring constants (regime, momentum,
RS, Focus scoring, Ariel-match, etc.) — see **`docs/CLAUDE.md`** for the full table. Kept out
of this file since it only matters when touching `docs/`.

---

## Common workflows

### Run manual backfill (first week probing)
```bash
# Run at multiple times on the same day to find when Finviz updates
python scripts/collect.py   # run at 10am, 1pm, 4pm, 5pm ET and compare collected_at vs values
```

### View top movers today
```python
import pandas as pd
df = pd.read_csv('data/industries/deltas.csv')
latest = df[df['date'] == df['date'].max()]
print(latest.nlargest(10, 'rank_ytd_delta_5d')[['name', 'rank_ytd', 'rank_ytd_delta_5d', 'momentum_score']])
```

### Reload dashboard after data update
Dashboard auto-reloads when CSV files change. Just refresh the browser.

### Export for analysis in Excel/SQL
```bash
python scripts/export_db.py
# Creates: finviz_groups.db, exports/sectors_snapshots.parquet, etc.
```

---

## Playwright / Finviz notes

> Verified against live Finviz on 2026-06-16.

- **Playwright CDN works in Claude Code cloud** — Chromium downloads fine (~175MB). `playwright install chromium --with-deps` succeeds in the cloud container (verified 2026-06-16).
- **collect.py still cannot scrape Finviz from Claude Code cloud** — but the reason is Cloudflare bot detection, NOT a network block. Our outbound IP is on Google Cloud (AS396982, `136.113.40.206`); Cloudflare returns HTTP 403 with `cf-mitigated: challenge` and serves a Turnstile JS challenge that headless Chromium fails because `navigator.webdriver=true` is detectable. GitHub Actions runs on Microsoft Azure IPs which Cloudflare treats differently (lower bot-score baseline). Run `collect.py` locally or via GitHub Actions.
  > **Update 2026-12-10 (FINVIZ-CLOUD):** Finviz was reachable from a cloud session: plain `curl` got HTTP 200 + data from the `groups`, `screener/stocks` and `stock` pages, and `collect.py` itself (Playwright) ran end to end in a throwaway copy (11 sectors, 144 industries, benchmarks). Seen again on 2026-12-11 (plain HTTP; Playwright not re-run); how-to and details in `knowledge/investigations/finviz-cloud-access-2026-12-10.md`. The screener also has Theme (41) / Sub-theme (268) filters, `f=theme_<value>` / `f=subtheme_<value>` (`knowledge/theme-breadth/`). Scheduled collection stays on GitHub Actions regardless.
- **compute_deltas.py, export_db.py, dashboard, and tests all run fine in cloud** — no Finviz network dependency.
- Finviz blocks plain HTTP — Playwright (headless Chromium) is required.
- CSS selector: **`.groups_table`** (not `.table-groups` — verified live).
- `wait_until="domcontentloaded"` — analytics scripts block the `load` event; domcontentloaded works fine.
- `ignore_https_errors=True` — needed for TLS-intercepting proxy in cloud envs; harmless in GitHub Actions.
- `perf_day` is sourced from Finviz's `Change` column (they're identical; no separate Perf Day column).
- `rel_volume` is always NaN — not served for this custom group URL. Expected.
- Retry logic: 3 attempts, 30s / 60s / 120s backoff. Set `COLLECT_RETRY_DELAY=0` env var to skip waits during debugging.
- Finviz URL pattern: `https://finviz.com/groups?g={sector|industry}&v=152&o=name&c=0,1,2,3,4,5,15,16,17,18,19,20,22,24,25,26`

---

## Data access from cloud sessions (checked 2026-12-10)

What a Claude Code cloud session could and could not reach. Re-test before relying on a "blocked" row.
Details: `knowledge/investigations/finviz-cloud-access-2026-12-10.md`, `knowledge/theme-breadth/README.md`.

| Source | From cloud | Notes |
|--------|-----------|-------|
| Finviz `groups`, `screener/stocks`, `stock` pages (plain HTTP) | ✅ | `curl -A "Mozilla/5.0"`. Old `.ashx` URLs 301 here. **Rate limit:** HTTP 429 after ~300 quick requests in a day — pace ≥ 1.5 s and back off. |
| Finviz via `collect.py` (Playwright) | ✅ once | Ran end to end 2026-12-10 (pip playwright + symlinked browser dir). Scheduled runs stay on GitHub Actions. |
| Finviz screener filters | ✅ | Definitions are JSON embedded in the page (`{"key":"industry"\|"theme"\|"subtheme"\|"cap"...,"options":[...]}`): 41 themes, 268 sub-themes, 145 industries. Industry filter is `industry_<value>` (`ind_` 302s to it). Rows are embedded JSON `"rows":[{"text":{"ticker",...},"numbers":{"marketCap" ($M)...}}]`, 20 per page, `&r=1,21,...`, sort `o=-marketcap`. |
| Yahoo chart v8 (`query1.finance.yahoo.com/v8/finance/chart/{sym}`) | ✅ | Daily for decades; 30m/5m ~60 days. Last bar during market hours is intraday. |
| Yahoo spark batch (`/v8/finance/spark?symbols=A,B,...&range=6mo&interval=1d`) | ✅ | 20 symbols per call; timestamp + close only. A bad symbol comes back with no `close` key. |
| First Trust ETF holdings (`ftportfolios.com/Retail/Etf/EtfHoldings.aspx?Ticker=X`) | ✅ | |
| fasiha `map-sec_all.json` (raw.githubusercontent.com) | ✅ | Stale (77 delisted names in Dec 2026). |
| iShares / Global X / stockanalysis / Amplify holdings | ❌ | 403 / 429 / 403 / 403. |
| GitHub API for other repos | ❌ | Session is scoped to this repo. |
| `clarencelam2000.github.io`, `cdn.tailwindcss.com`, `cdnjs.cloudflare.com` | ✅ (2026-12-11) | Blocked on 2026-12-08, HTTP 200 on 2026-12-11. Headless Chromium (Node `require('playwright')`) loaded the live app fully: styled, live data, no console errors. Route-stubbing CDNs is no longer needed. |

Saved research data (reuse instead of refetching): `knowledge/theme-breadth/finviz_themes_2026-12-10.json`
(all theme/sub-theme member lists), `hand_themes_2026-12-10.json`, `industry_members_fasiha_stale.json`,
`data/themes/` (industry members + 2y breadth history). Daily bars are not stored (re-fetchable).

## ETF override layer, Picks pipeline, Playwright PWA/dashboard testing

Moved out of this always-loaded file since they only matter when touching that area:
- **ETF override layer** (`data/etf_overrides.csv`, worker build/runtime/cache-bust) → `worker/CLAUDE.md`
- **Picks pipeline** (`scripts/collect_picks.py`, selector buckets, `grp_*` columns, workflow guards) → `scripts/CLAUDE.md`
- **AI capture constants** (`scripts/generate_ai.py`) → `scripts/CLAUDE.md`
- **PWA functional testing with Playwright** (CSV route interception pattern) → `docs/CLAUDE.md`
- **Scraping dev workflow** (iterating on `collect.py` against non-Cloudflare URLs) and **installing Playwright on demand** (don't add to `requirements.txt`) → `scripts/CLAUDE.md`

All Playwright-in-cloud work should first read
`knowledge/investigations/playwright-cloud-session-testing.md` for cloud-specific gotchas
(Chromium revision mismatch, CDN/raw.githubusercontent.com route-stubbing, glob boundary bug).

---

## Automation

- **Primary scheduler: the Cloudflare Worker `finviz-cron-dispatcher` (`worker-cron/`).** As of
  WS1 (`knowledge/decisions/ADR-010-single-trigger-cron-dispatch.md`,
  `planning/cron-consolidation-state-machine.md`) it runs on a **single** Cron Trigger,
  `*/5 * * * *` (`worker-cron/wrangler.toml`), firing `scheduled()` every 5 minutes around the
  clock. Which job (if any) actually dispatches on a given tick is decided entirely in code —
  `worker-cron/src/routing.js` `JOB_SCHEDULE` + `jobsForTick(etNow, dispatchedToday)` — gated on
  Eastern wall-clock time computed via `Intl.DateTimeFormat('en-US', { timeZone:
  'America/New_York' })`, which tracks EST/EDT automatically. **This removed the twice-yearly
  manual DST edit** that the old 3-cron-trigger design required across `wrangler.toml`,
  `src/index.js`, and `collect.yml` in lockstep.
  - **Self-healing dispatch, not exact-minute matching.** A job is due whenever the tick falls
    inside its `[target, target + DISPATCH_WINDOW_MINUTES)` ET window (default 30 min) **and**
    has no successful dispatch recorded for today's ET date yet (per-job KV key
    `last_dispatch_<jobName>`, e.g. `last_dispatch_collect_eod`). A delayed or skipped
    Cloudflare tick no longer silently drops that day's job — the next 5-minute tick still picks
    it up inside the window. No-op ticks (no job's window open) do zero I/O, keeping the
    ~288 ticks/day this design produces free of observability noise.
  - **Current jobs** (`worker-cron/src/routing.js` `JOB_SCHEDULE`, Mon–Fri): `collect_morning`
    at 10:05 ET (WS3 morning status, ADR-013, ungated — dispatches `collect_morning.yml`, KV key
    `last_dispatch_collect_morning`; 10:05 leaves a full 30-min candle after the open so the
    intraday High/Low the state machine reads are a real range), `preclose_status`
    at 15:30 ET (WS3b pre-close "confirming into the close" status, issue #268, ungated — reruns
    the same status engine via `scripts/collect_morning.py --session pre_close`, dispatching the
    thin wrapper `collect_preclose_status.yml`, KV key `last_dispatch_preclose_status`; writes the
    provisional `data/picks/sessions/pre_close{,_latest}.csv` store; distinct from, and does not
    touch, the `collect_preclose` job below), `held_preclose`
    at 15:40 ET (WS5-8 pre-close held advisory scrape, ungated — reuses the same held-tickers
    union as `held` below via `scripts/collect_held.py --advisory`, but POSTs to the
    `finviz-positions` Worker's authenticated `POST /positions/preclose-advisory` endpoint
    instead of `/ingest/quotes`; that endpoint computes an advisory read and writes NOTHING to
    D1's `positions`/`ticker_quotes` tables, and `--advisory` skips the `/advance` sweep entirely
    — no state mutation, safe to run ahead of the close. Dispatches `collect_held_preclose.yml`,
    KV key `last_dispatch_held_preclose`; writes to D1 via HTTP, **not** git, same as `held`
    below. Every exit it finds pushes, close-decided ones included (PRECLOSE-CLOSE-EXITS); on `NYSE_EARLY_CLOSES` dates it runs at 12:35 ET. 15:40 ET threads between `preclose_status` (15:30) and `collect_preclose` (15:50) so
    it isn't a simultaneous second Finviz scrape, leaving ~20 min runway to place broker orders
    before the close), `collect_preclose`
    at 15:50 ET (pre-close snapshot, shifted from legacy `:48`), `collect_eod` at 17:00 ET (EOD
    post-close snapshot, shifted from legacy `:01`), `picks` — also targets 17:00 ET, the same as
    `collect_eod`, not a fixed margin after it. The EOD collect run captures the day's final
    closing data. `held` at 17:30 ET (WS5 phase 2 held-tickers quote feed, ungated — dispatches
    `collect_held.yml`, KV key `last_dispatch_held`; unlike every other job above,
    `collect_held.yml` writes to D1 via an authenticated HTTP POST to the `finviz-positions`
    Worker, **not** to git — no repo commit, no `finviz-data-commit` concurrency group. See
    `scripts/CLAUDE.md` § WS5 held-tickers feed and `planning/trade-lifecycle-engine.md` §5/§5a).
  - **Session dimension (WS2, ADR-011 Option C):** `scripts/session_config.py` is the single
    source of truth for the "session" concept referenced above. The `eod` session is exactly
    this existing settled pipeline — `collect_eod`'s output files stay byte-identical, no
    migration. `morning` (10:05 ET, ADR-013 WS3, now writing
    `data/picks/sessions/morning{,_latest}.csv` via `collect_morning.yml`) and `pre_close`
    (**15:30 ET**, WS3b/issue #268 — a distinct provisional confirmation read, NOT the same as
    the settled `collect_preclose` backstop cron above which stays at 15:50 ET; built out in
    `collect_morning.py --session pre_close` (writer), the `preclose_status` cron job +
    `collect_preclose_status.yml` (dispatch), and the Morning tab's session toggle (PWA)) are
    provisional sessions living in physically-separate, session-keyed stores that this settled
    pipeline never reads.
  - **Picks is dependency-gated, not fixed-time (issue #259, closing the last piece of ADR-010).**
    `worker-cron/src/picksGate.js` + `index.js`'s `runPicksGate` replace the old "EOD + 90min,
    hope collect.yml finished" margin with an actual state check: on every tick inside picks'
    `[17:00, 17:00 + PICKS_GATE_WINDOW_MINUTES)` ET window (120 min, i.e. 17:00–19:00 ET), the
    dispatcher reads its own `last_dispatch_collect_eod` KV record, then queries the GitHub
    Actions API (`GET .../collect.yml/runs`, reusing `GITHUB_DISPATCH_TOKEN`) for the run that
    corresponds to that EOD dispatch (matched by `created_at` at/after the dispatch timestamp,
    disambiguating from the earlier same-day pre-close run — a naive "most recent run" check can
    be satisfied by the wrong run). Picks dispatches the moment that run is confirmed
    `conclusion === 'success'`; if the window closes first, an explicit **miss** record is written
    to `last_gate_check_picks` KV (surfaced via `/last`) instead of the day silently going
    missing. This is the same self-heal/retry mechanism `jobsForTick` already provides for
    `collect_preclose`/`collect_eod` (not a second one-off) — the gate just adds the "was the
    underlying workflow actually successful" check on top, which a plain time-window check can't
    see. `collect.yml` running `collect.py → compute_deltas.py → evaluate_picks.py → git commit &&
    git push` all in one job (push last) means run-success is a sufficient "deltas landed" proxy —
    no separate commit-presence check is needed.
  - **`collect_picks.yml` also keeps its GitHub backstop:** an interim `schedule:` cron
    (`31 23 * * 1-5`, weekdays in GitHub's 0=Sunday convention) was added (issue #252,
    PICKS-FIX-C) after the old per-workflow Cloudflare picks trigger failed to deploy under the
    5-trigger account limit, leaving picks with no trigger and no data from 2026-07-17 onward. A
    healthchecks.io dead-man's-switch on `collect_picks.yml` still provides a before-bed alert if
    both flows fail silently. Per ADR-010, a single Cloudflare trigger is now a *stronger* single
    point of failure than the old 3 independent triggers were, so both GitHub `schedule:`
    backstops (`collect.yml` and `collect_picks.yml`) are kept, not removed, by this design.
  - **GitHub cron delay is now many hours (2026-12):** the picks backstop fired 12.5h, 19h and
    22.7h late on Dec 1–3. A fire that lands mid-session must not write today's picks, so
    `collect_picks.py` refuses before 16:30 ET and the backstop (`--backstop`) only fills a date
    the gated run missed. See `knowledge/investigations/preclose-missing-2026-12-02.md`.
  - **Why a separate scheduler:** GitHub's `schedule:` cron drifts hours and is dropped under
    load; `workflow_dispatch` is event-driven and prompt. See `planning/cloudflare-cron-scheduler.md`
    and `knowledge/decisions/` for the full rationale.
  - Config constants (tick interval, per-job ET target times, `DISPATCH_WINDOW_MINUTES`) are
    documented in-code in `worker-cron/src/routing.js` and in `worker-cron/README.md`
    § Configurable parameters, per this repo's 3-places rule.
- **Backstop gate (GH-CRON-DRIFT, 2026-12-04):** GitHub's delay on both `schedule:` backstops reached
  19–24h in Dec 2026. `collect.yml`'s backstop now runs `scripts/backstop_gate.py` first and skips
  everything unless that trading date lacks a settled snapshot (collected ≥ `BACKSTOP_SETTLED_ET`
  16:30 ET) and it isn't mid-session; it also resets to the branch tip first. The text below
  describes the original same-time design.
- **Backstop: one GitHub cron** (`48 19 * * 1-5`) remains in `collect.yml` as redundancy. It
  fires at the *same time* as the Cloudflare EOD trigger (not a delayed fallback — GitHub cron is
  too timing-unreliable for that). The expected double-run is harmless: last-write-wins per date.
- **No weekend or holiday dates.** Markets are closed on weekends and NYSE holidays, so such a
  scrape only re-captures the prior session's stale close. `trading_date()` in `collect.py` rolls
  any weekend, Monday-pre-open, or NYSE-holiday collection (cron drift or manual dispatch) back to
  the most recent **trading day**, so **no row is ever stamped with a weekend or holiday date**.
  The holiday list (`NYSE_HOLIDAYS` in `scripts/market_calendar.py`, re-exported by `collect.py`) is hardcoded through 2029 — extend it for
  future years; a year not in the table falls back to weekend-only handling.
- Workflow: `.github/workflows/collect.yml`
- Trigger: `workflow_dispatch` also available for manual runs.
- On failure: GitHub emails automatically. `collect.py` itself retries each fetch 3x with backoff (30s/60s/120s); there is **no workflow-level job retry** — a job that fails after script retries stays failed until the next scheduled trigger.
- **Positions sign-in is sliding (POS-HUB, 2026-12-18):** `worker-positions` `POST /auth/refresh` swaps a valid owner token for a fresh 30-day one; the PWA calls it once the token is `POS_TOKEN_REFRESH_DAYS` (1) old. See `docs/CLAUDE.md` § Positions tab.
- **Watchlist level alerts (LIVE-CROSS-PUSH, 2026-12-30):** `worker-positions` has its own cron (every 5 min in market hours; the account allows 5 triggers, 3 used) that pushes when a Focus stock crosses its prior high or wins back its prior low, or any watch crosses the owner's level. `worker-positions/src/levels.js`, constants `LEVEL_*`. Same cron, 9:20 and 9:35 ET: the gap trade's names over their prior high before the open, then those that opened over it (GAP-NEAR-PUSH; `src/gapPush.js`, `GAP_*`; `scripts/analyze_premarket_open.py`, constants in-file, `knowledge/gap-preopen-2026-12.md`).
- **Worker auto-deploy: `.github/workflows/deploy-workers.yml`** — triggers on push to the
  default branch when `worker/**`, `worker-cron/**`, or `worker-positions/**` change. Runs
  `build:taxonomy` (ticker-lookup only) + tests before deploying; three independent jobs (one per
  worker). Also triggerable manually via `workflow_dispatch`. **No manual `npm run deploy` needed
  after merging worker changes.**
  - **`worker-positions/` (WS5, D1-backed `finviz-positions`)** is the private trade-lifecycle
    store — authenticated "I took it" write path (phase 1). Auth is a worker-native HMAC **bearer
    token** (NOT Cloudflare Access — the PWA is a cross-origin GitHub-Pages page, so an Access
    cookie would be third-party; the swap seam is `worker-positions/src/auth.js` if the PWA ever
    moves to Cloudflare Pages). Secrets (`POSITIONS_SESSION_SECRET`, `POSITIONS_AUTH_PASSPHRASE`)
    and the D1 schema are provisioned out-of-band and are **not** touched by `wrangler deploy`. See
    `worker-positions/README.md` and `knowledge/decisions/ADR-012-trade-lifecycle-engine.md`.
  - If the `Build taxonomy` step fails in CI: it is a **data validation error**, not a code
    error. An entry in `data/etf_overrides.csv` references a Finviz group name that doesn't
    exist in the snapshot CSVs. Fix: correct the name in `etf_overrides.csv` and re-push.
  - `wrangler deploy` does **not** touch secrets (FMP_API_KEY, GITHUB_DISPATCH_TOKEN), KV
    data, or cron expressions unless `wrangler.toml` changes.
  - TODO(D1): update `branches:` in the workflow to `[main]` when the default branch is
    renamed; also update `DISPATCH_REF` in `worker-cron/wrangler.toml` at the same time.
- `collect.py` and `compute_deltas.py` are **last-write-wins** per `date`: a later run on the same
  trading day evicts and rewrites that date's snapshot *and* delta rows, so the EOD run's ranks win
  over an earlier intraday run's.
- Gaps in data: compute_deltas.py counts trading sessions by position (`find_trading_date_back`), so missing/holiday days don't break the 5/10/20/50-session deltas.

### Cutting a release ("What's New")

**Hard rule:** shipping a user-facing change requires updating `docs/releases.json` +
bumping `docs/sw.js`'s cache version **in the same PR** as the code change — never split
them. CI enforces it (`pr-guards` job; `no-release` label for non-user-facing edits). **Keep it short (HUB-READ, 2026-12-14):** one entry per topic; a new bullet joins the last week's entry on its topic (which moves to the top), else a new entry. You may move, merge and reword recent bullets if nothing is lost (`scripts/dev/whatsnew.py`; WHATS-NEW-2, 2026-12-22). Feature entries carry a one-line `why`; pictures (`scripts/dev/whatsnew_shot.js`, public data only) and live demos are welcome. Caps (title 60, 6 bullets × 140 chars, 4 entries a day, Guide detail 3 bullets × 420 chars) are tested; rules in `docs/CLAUDE.md` § Writing What's New and Guide copy. Full steps, the Guide-glossary sync, and the "Start Here" intro carousel: see
**`docs/CLAUDE.md`** (this only loads when touching `docs/`, where all three live).

---

## Session continuity (Claude Code web)

> These are instructions for future Claude instances, not the user. The user runs Claude Code on the web (code.claude.com), not the CLI.

### Merging, checks and ops: read OPS.md (CI-GATES, 2026-12-07)

`OPS.md` is the runbook for getting a change to production: the merge tiers (auto / watched /
owner, computed by `scripts/merge_tier.py` and labelled on every PR), the CI checks
(`test`, `lint`, `playwright-test`, worker tests, `merge-tier`), the **reviewer-subagent comment every
PR gets before it is called ready**, the after-merge live check (`smoke_live.yml`), the data
check after every data job (`validate_data.yml`), and what to do when one fails. Read it
before opening a PR. Auto-merge is off by the owner's decision (2027-01-01, OPS.md § 4). Merge only when he says to, with `scripts/dev/merge_green.py`.

### PR activity monitoring policy (token cost critical)

**DO NOT use `subscribe_pr_activity`, or `send_later` tools to monitor PRs or schedule check-ins UNLESS the owner explicitly requests it.** These tools waste tokens and money. Specifically:

- **Never** call `mcp__claude-code-remote__subscribe_pr_activity` to auto-monitor CI events or review comments
- **Never** call `mcp__claude-code-remote__send_later` to schedule hourly PR status re-checks
- **Never** call `mcp__claude-code-remote__fire_trigger` / `mcp__claude-code-remote__create_trigger` to set up recurring PR checks

Only use these if the owner explicitly asks you to watch a PR. If they do ask, acknowledge the request and set it up. 

### Don't ask the owner questions they don't need to answer (2026-12-05, owner directive)

Before asking the owner anything, ask yourself: **does their answer change the outcome in a way
only they can judge?** If not, don't ask. Decide yourself, do it well, avoid side effects, and
say what you decided in one line. The owner's words: *"as long as the work gets done and done
well with no side effects please just assess yourself and make the best decision"* and *"what's
the point of asking me? If there is no point then don't ask me."*

- Mechanics are yours to decide: which branch or PR shape, superseding vs stacking a PR,
  file locations, naming, test layout, how to split commits. Pick the option with no side
  effects (e.g. close a superseded PR so the old version can't be merged by accident) and move on.
- Ask only for: the owner's trading judgment, taste on what the app shows, a one-way door
  (ground-truth CSV schema change, production write, spending money), or a real fork where
  two readings build materially different things. The `restate-intent` skill's "stop and
  wait" applies to those cases only, not to mechanics.
- **"Your call" always comes with what's needed to make it (owner directive 2026-12-08).** If
  something is left to the owner, say in the same message: what each option does (with a
  concrete example of what they'd see or get), what it costs, what you recommend and why, and
  how strongly. "Your call" with no recommendation, or a recommendation with no reason, is not
  allowed. If you'd build it either way, it isn't their call: decide.

### The app shows facts, not advice or preliminary conclusions (2026-12-05, owner directive; bar added 2026-12-21)

The PWA and dashboard show **data the owner uses to decide**: values, ratios, streaks,
baselines, as-of dates. They do **not** tell the owner how to trade:
- **No sizing, stop or entry advice in UI copy.** No "size down", "use a wider stop", "fewer
  shares", "skip", "tight entries get chopped". The owner called this "overreach". This covers
  chips, tooltips, ticket notes, GUIDE entries and release notes.
- **Study results reach the app only through the bar (FACT-BAR, owner 2026-12-21).** A finding from our
  own outcome studies goes on a trading screen only if it passes the bar in
  `knowledge/alpha-study-working-agreement.md` rule 15; otherwise it stays in `knowledge/` and the Lab tab.
  The owner: the twin should show "more than a fact line" ("A fact line for this is not enough. Definitely
  not."), because "if it's just a fact line I don't know what to do with it", and future sessions should "pick it up earlier and know
  what to do without my input". So the study decides how the app shows it, at study time, and builds it.
  A card or marker states the tested result (and, where tested, the entry, stop and exit as what was tested);
  it never says skip, avoid or size down, and no colour or chip implies good or bad beyond that result. App
  changes stay owner-tier merges.
- **Tell the owner what you found (owner, 2026-12-23: "Claude is finding things but not telling me").** Every
  study doc ends with a `## Where each finding goes` table, one row per finding (CI checks new docs), and the
  session's last chat message has "Found along the way": up to three findings he hasn't heard, result beside its
  baseline. Lab, a PR body or a release note doesn't count as telling him. Working agreement rule 15.
- **No Thaddeus Young stats (owner, 2026-12-21).** A plain fact line is allowed only when its direction is
  obvious on its own ("High RS generally good, low RS generally not good"). Something cherry-picked, a mix of
  thresholds that looks random, or a number where it isn't clear what is good and what isn't "cannot be
  slapped onto the app as a fact line. … Either it makes it as more than fact line or it doesn't go on the app
  at all." Fact lines already in the app that may fail this test are listed under FACT-AUDIT on the sprint
  board; none is removed without the owner.
- Existing rule-based flags the owner explicitly set (e.g. Focus penalties, extension bands)
  are the owner's own rules and stay.
- **Worked examples:** the rested leg (owner, 2026-12-20: "I think you might be a bit afraid to cross the line
  of producing more than plain facts but here is where I think that can be relaxed a bit"; the card states the
  backtest's results in plain words, payoff shape, years, losing runs, never the average alone, and the tested
  entry, stop and exit) and the QQQ price twin (owner, 2026-12-21; `knowledge/market-breadth-study-2026-12.md`
  § 4c; shown as the first sign on Today's Billboard, the place for market-wide results that pass the bar: `docs/CLAUDE.md` § Billboard signs). Still no position size on either.

### Restate intent before acting on a long or multi-ask message (2026-09-29)

When the owner's message is long, rambling, dictated, or bundles several asks, invoke the
`restate-intent` skill (`.claude/skills/restate-intent/SKILL.md`) **before** acting: restate their
goal and the problem in plain language, separate what they said from what you're inferring, flag
low-confidence spots and questions, and stop for a correction when anything is low-confidence,
changes what gets built, or is hard to undo. Other triggers: vague ask + pasted material, ambiguous
"this/that", an ask that reverses a recorded decision, before a CSV schema change or delegating a
big task, resuming after a context reset. Skip for short clear asks and mid-flow follow-ups.

### Deliver mocks/visuals as Artifacts, not plain HTML files

When you produce an HTML mock, visual, or any page for the owner to *look at* (design mocks,
dashboards, comparisons), **publish it as an Artifact** (the `Artifact` tool) and hand over the
URL — do **not** send it as a raw `.html` file via `SendUserFile`. Artifacts render in-panel;
plain HTML files don't. (Owner directive, 2026-08-09.) Committing the mock's source into
`planning/mocks/` for history is still expected — the Artifact is *how the owner reviews it*, the
committed file is the durable record.

The same applies when no screen is involved: for a decision with 3+ options, or one
that turns on a flow, sequence or timeline (pipeline order, cron/job timing, what
changes downstream), publish an Artifact with a diagram or comparison table rather
than a wall of chat text. Lead the reply with the conclusion; the page is backup.
Skip it for simple answers.

### Chrome DevTools MCP in cloud sessions (2026-12-08)

`.mcp.json` registers the official `chrome-devtools-mcp` server (pinned `1.15.0`, headless,
isolated profile, usage statistics and CrUX lookups off) so a session can open a page in a real
Chrome and read console errors, network requests, performance traces and screenshots. It starts
through `.claude/hooks/chrome-devtools-mcp.sh`: as root (cloud) it runs the server and Chrome as
the plain user `chromedev` with **Chrome's sandbox on** (owner's choice, 2026-12-08: never add
`--no-sandbox`), after copying the proxy CA into that user's NSS store. A SessionStart hook
(`.claude/hooks/install-chrome-for-devtools.sh`, `CHROME_VERSION` = `158.0.8127.91`) installs
Chrome for Testing to `/opt/chrome-devtools-mcp/` and creates the user; the launcher reruns it if
needed (~8 s from nothing). The Google Chrome `.deb` host is blocked by the cloud proxy; Chrome
for Testing's host isn't. Keep `CHROME_VERSION` equal to the Chrome pinned by the server's
bundled Puppeteer when bumping the server. Tools need a `pageId` (call `list_pages` first);
screenshots must be saved under `/tmp`. **DEVTOOLS-NET (resolved 2026-12-11):** the live app's host
(`clarencelam2000.github.io`) and its script CDNs (`cdn.tailwindcss.com`, `cdnjs.cloudflare.com`)
were blocked on 2026-12-08 but return HTTP 200 as of 2026-12-11. Serving `docs/` on `127.0.0.1`
is still the way to test unmerged app code.

### Cloudflare can be queried directly — no MCP/OAuth needed

`CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` are already present as env vars in the session environment.
In case the `Cloudflare_Developer_Platform` MCP server transiently requires an interactive OAuth flow — **do not stop at "that server needs authorization."**

Applying a migration directly this way is a real production write — get explicit owner sign-off
first, same as any other schema change, even though the SQL itself might be idempotent
(`CREATE TABLE IF NOT EXISTS`). 

### Verification discipline — hard-won takeaways (2026-08-16, PR #322 ops-verification)

A single ops-verification task produced three separate wrong claims in one session, each caught
only because the owner pushed back and demanded the actual mechanism, not a plausible-sounding
one. Full retrospective in that session's chat; the durable rules:

- **"Verify" means live system state, not source code.** Reading code and reporting confidence
  ("the fallback handles a missing secret gracefully") answers a different question than "is the
  secret actually set and working." When asked to verify an ops/deploy/infra claim, check the
  actual system (Cloudflare API, GitHub Actions run logs, a live D1 query) — code review alone is
  not verification of runtime state, even when it's faster and feels like it should be enough.
- **A file:line citation is not proof you read the function body.** Naming `advance.js:184` while
  describing behavior you pattern-matched from general priors ("trailing stops are usually
  sequential") reads as verified when it isn't. If a function's body hasn't actually been read,
  say "I'd guess X because Y" — don't state a mechanism as fact with a citation attached. This
  produced the worst error in the 2026-08-16 session: a fully fabricated explanation of why
  `advance()` needs multi-day history, complete with real line numbers, when the file — once
  actually read — showed the opposite (a pure single-bar + persisted-position-state function,
  same shape as `worker-positions/CLAUDE.md` line 33 already documents correctly).
- **Don't re-narrate an inherited claim as independently derived.** Repeating a stale session-notes
  or PR-description claim in your own words, with your own supporting explanation, makes it look
  freshly verified. If a claim can't be independently confirmed, quote it and flag it as
  unverified — don't dress it up.
- **Check what's actually available before reporting a capability blocked.** An MCP server needing
  OAuth in a non-interactive session is not the only path to that system — check the environment
  for API tokens/credentials (without secrets leakage) before concluding the task can't be done. See the Cloudflare note
  immediately above; this was found in `env`, not documented anywhere, and cost a full round of
  back-and-forth to discover.

### Don't manufacture objections to the owner's idea (2026-08-19, WS5-8 timing)

The owner floated moving the position sweep to ~30 min before the close so they can act in-hours.
The response argued against it with a paragraph of confident-sounding but unfounded claims —
"provisional bars routinely reverse in the last 30 min" (asserted with **zero data**), "false exits
un-happen and corrupt the R record" (a stop that traded through its level is a real event; it
doesn't un-happen), "load-bearing" filler, and an ADR citation (ADR-011) used as authority when the
connection was loose. The owner — who is the domain expert (a swing trader) — was rightly annoyed.
The durable rules:

- **On the owner's own domain, they're the authority.** For trading-workflow judgments (when they
  need to act, what "close enough to the close" means), surface real *technical* tradeoffs and then
  defer — don't invent domain objections to their idea.
- **Never assert an empirical claim without the data.** "X routinely happens" needs a measurement.
  If you don't have it, say "I don't know — we'd need to measure," not a number-free assertion
  dressed as fact. (Same family as the file:line rule above, applied to statistics.)
- **Don't cite an internal doc/ADR as a rhetorical cudgel.** Citing ADR-011 to sound authoritative
  when the reader doesn't know what it says, and the link is tenuous, is the "don't dress a claim up
  as authoritative" anti-pattern in argument form. Explain the actual mechanism plainly or don't cite.
- **Lead with the real catch, not fluff.** The genuine WS5-8 subtlety was narrow and specific (the
  sweep's `last_advanced_date` idempotency guard means a mutating 15:30 run makes the 17:30 settled
  run a no-op → the 15:30 read must be advisory-only). That one sentence was worth more than the
  whole hand-wavy paragraph. Find the precise technical point; cut everything that's just texture.

### Verify scope claims before making them; derive labels, don't hardcode coincidences (2026-08-24, Lookup vs-S&P dot rows)

Fixing the PWA's `+9.8pp vs S&P` chip (unlabeled timeframe) produced two separate wrong moves in one
exchange, both caught only because the owner pushed back and said "check the code" / "why are we
hardcoding":

- **"This context doesn't apply there" is a scope claim — it needs the same verification as any other
  factual claim, not a guess dressed as analysis.** Proposed fixing the ambiguous chip only on the
  Lookup card, asserting the Today-tab card "where this context doesn't apply" was fine as-is —
  without having grepped that call site first. It applied identically there (same unlabeled
  `rs_month` chip, same function). This is the file:line-citation failure mode from the 2026-08-16
  entry above, wearing a different costume: a fact-shaped statement about *where an issue is scoped*,
  stated without checking, not derived from having checked. One grep would have caught it before it
  reached the owner. Before saying "X doesn't apply in case Y," go look at case Y.
- **A hardcoded value that happens to be correct for every caller today is a landmine, not a fix.**
  Proposed baking the literal string `"(1mo)"` into `rsChip()`'s output because both current call
  sites happen to pass `rs_month` — true today, silently wrong the instant a future caller passes
  `rs_week` or `rs_quarter`. The owner's correction was the actually-correct design: take the
  timeframe as a parameter and derive the label from it, so the output is correct *by construction*,
  not by coincidence of current callers. When a proposed fix's correctness depends on a fact about
  today's call sites rather than the code's own logic, that's the tell to add a parameter instead of
  an assumption — the "note it in a comment so the next person doesn't get bitten" instinct is a
  worse fix than just not building the landmine.
- **Root pattern, same as the 2026-08-16 and 2026-08-19 entries above:** all three sessions involved
  skipping a one-step check (read the other call site; ask whether a value is derived or asserted)
  in favor of something that merely sounded plausible. The fix is always the same one step — do the
  check before stating the conclusion — and it is cheap every single time it's skipped.

---

- **Starting a session**: This `CLAUDE.md` auto-loads at session start. Also read the newest five files in `.session/notes/` (`ls .session/notes | tail -5`; same-date files sort by name, not time) immediately, and grep `.session/notes/` for the area you're about to touch. Start the session by summarizing what's in the notes so the user knows you're oriented. Older history is in `.session/archive/session-notes-archive.md` — only read it if the user asks or context demands it.
- **Sync first — HARD RULE, not just at session start**: Run `git fetch origin && git log --oneline origin/claude/elegant-babbage-hlxnfy -5` **before any code investigation and before starting any new change** — not only at session start. Re-fetch **again before each new work phase within the same session**: a PR you opened earlier can be merged by the human *while you keep working*, which strands any commit you push to that already-merged branch (it sits on the feature branch with no path into default). If you are about to branch, edit, or push and you have not fetched since the last merge/hand-off, fetch first. Before pushing follow-up work, confirm the target PR is still open (`git branch -r --contains <your-last-commit>` should NOT show it already in default). When a PR is already merged, per `.claude/rules/branch-commit-discipline.md` § Amendment policy: restart the branch from latest default (keeping any unmerged commits via rebase/cherry-pick) and open a **new** PR — never push onto merged history.
- **Tracking is MANDATORY inside the PR — never ask, never defer**: Every PR that ships or defers work MUST carry its session's notes file in `.session/notes/` (added or updated), its `.session/SPRINT.md` task-state update, and a tracked item (GitHub issue or SPRINT task ID) for **every** deferred/follow-up idea mentioned anywhere in the PR or conversation. Do not ask the user whether to add session notes / SPRINT / tracking — it is required; just do it in the same PR (or an immediate follow-up PR that is merged before session end, per the session-notes-must-land-on-default rule). A follow-up idea that lives only in a PR description or chat is considered lost — open an issue or SPRINT task for it the moment it is raised, so nothing gets orphaned.
- **Ending a session**: Before the user closes, **add a new file** `.session/notes/YYYY-MM-DD-<topic>-<branch tail>.md` (ET date, a few lowercase hyphenated words, then the last 6 characters of your branch name, lowercased with anything but a-z/0-9 turned into `-`, so parallel sessions never collide). First line `## YYYY-MM-DD — <workstream description>` (date + what you worked on, not the branch name — branches are ephemeral). Include: status, what landed, any blockers, and next steps. Be specific — vague notes are useless next session. One file per session: a session that ships several PRs updates its own file in each. Edit only your own file, never another session's. Files stay in `.session/notes/` (no archiving). Don't add entries to `.session/session-notes.md`: it is a pointer, and `tests/test_repo_guards.py` fails on a dated `## YYYY-MM-DD` heading there or if it passes 30 lines.
- **Why one file per PR (NOTES-PER-PR, 2026-12-15)**: the old shared `session-notes.md` was the most-conflicted file between parallel sessions (14 of 15 conflicted default merges Dec 1–15). A recall test with cold sessions found the same answers from per-PR files as from the shared file (8 of 8 each), and 6 of 8 with no notes. See `knowledge/investigations/session-notes-per-pr-2026-12-15.md`.
- **Merge conflicts (MERGE-DRIVERS, 2026-12-16)**: to bring default into a branch (or when a PR shows conflicts) run `python3 scripts/dev/merge_drivers.py sync`, not a bare `git merge`. Merge drivers (installed by the SessionStart hook; `.gitattributes`) resolve releases.json, sw.js CACHE and added markdown rows; it also fixes two PRs bumping CACHE to the same number, which merges silently with no bump. Runbook: `OPS.md` § 3b.
- **Work log**: `.session/WORK_LOG.md` is retired — do not update it. Milestone context belongs in your session-notes file.
- **collect.py from cloud** (FINVIZ-CLOUD: Finviz reachable on 2026-12-10 and 12-11; the text below is the older finding and can come back any day): Playwright installs fine in cloud, but Cloudflare blocked headless Chromium on Google Cloud IPs (AS396982). `collect.py` must run **locally** or via **GitHub Actions** (Azure IPs pass Cloudflare). Everything else — `compute_deltas.py`, tests, dashboard, PWA functional tests — runs fine in cloud. See § ETF override layer/Picks pipeline/Playwright testing above for pointers to `docs/CLAUDE.md` and `scripts/CLAUDE.md`.
- **Subagents for analysis**: Use subagents (Agent tool) for exploratory pandas/data work to avoid bloating the main context window.
- **Context pressure**: Use `/compact` when nearing limits. Prioritize keeping INITIAL_SPEC.md decisions and script logic in context; data rows are expendable.
- **Save research before it's lost**: If a session involved substantial research (API evaluation, debugging a non-obvious root cause, evaluating architectural trade-offs), write a summary to `knowledge/` before ending. A future Claude — or a human reading the code — should not have to rediscover it. Research logs go in `knowledge/` as free-form `.md` files; architectural decisions (and the alternatives rejected) go in `knowledge/decisions/` as ADRs. See `knowledge/README.md` for templates.
---

## Repository structure

| Directory | Purpose |
|-----------|---------|
| `scripts/` | Data collection and processing scripts. See `scripts/CLAUDE.md` for Picks pipeline and AI-capture detail. |
| `dashboard/` | Streamlit dashboard |
| `worker/` | Cloudflare Worker (ticker lookup + cache ops; `GET /bars` = Yahoo daily bars for the Lookup "This stock" card, LOOKUP-SETUP) — see `worker/README.md` and `worker/CLAUDE.md` (ETF override layer, ADR-009). |
| `worker-positions/` | Cloudflare Worker + D1 `finviz-positions` — WS5 private trade-lifecycle store: positions spine + held-tickers quote feed + the pure `advance()` daily engine (`src/advance.js`, phase 3a). See `worker-positions/README.md` and `worker-positions/CLAUDE.md` (engine architecture + `ENGINE_CONFIG` constants). |
| `worker-cron/` | Cloudflare Worker — single-trigger cron dispatcher (ADR-010). See `worker-cron/README.md`. |
| `docs/` | PWA (GitHub Pages) — `index.html`, `sw.js`, `manifest.json`. See `docs/CLAUDE.md` for display-threshold constants, release process, and PWA-specific testing. |
| `data/` | Append-only CSVs (sectors, industries) |
| `planning/` | Implementation plans and feature designs |
| `knowledge/` | Research logs, ADRs, debugging post-mortems |
| `.session/` | Session notes, sprint board, work log (committed, not gitignored) |
| `.claude/rules/` | Project rules files (branch discipline, data pipeline) |
| `.github/workflows/` | CI/CD — daily collect + compute_deltas |

> `docs/` is named per GitHub Pages convention: "Deploy from branch → /docs" only supports `/` or `/docs` as source. Do not rename it without switching to GitHub Actions deployment first.

> **Subdirectory `CLAUDE.md` files load only when Claude touches files in that directory.**
> If a task turns out to be cross-cutting (e.g. a scripts change that also affects PWA display),
> proactively `Read` the other directory's `CLAUDE.md` too — it won't auto-load otherwise.

---

## Code quality and documentation standards

### Configurable items — document everywhere they can be changed

Any constant that controls pipeline behavior (lookback windows, thresholds, model names,
window sizes, weights, etc.) **must** appear in **all three** of these places:

1. **In-code comment** on the constant itself — explain what it controls, valid range/effect,
   and any coupling constraints. Example from `scripts/delta_config.py`:
   ```python
   # ACCEL_WINDOW ideally stays equal to a value already in LOOKBACK_WINDOWS to avoid
   # a redundant compute_ranks pass. Currently equals LOOKBACK_WINDOWS[1] = 10.
   ACCEL_WINDOW = 10
   ```

2. **`README.md` § Configurable parameters** — the public-facing table anyone reads first.
   Every parameter gets a row: name, default value, what it controls, how to change it safely.

3. **`CLAUDE.md`** (this file) — note the constant in the relevant section (e.g., deltas.csv
   columns, momentum score formula) so future Claude instances see it in their initial context.

**Rule:** If you add or rename a configurable constant, update all three before committing.
For `scripts/delta_config.py` the README row is enforced by `tests/test_repo_guards.py`.
If a constant is only used internally and has no meaningful user-facing effect, it still needs
an in-code comment but may skip the README table.

---

### Code comments — be liberal; tie TODOs to sprint tasks

The general Claude Code rule ("default to no comments") is **relaxed for this project** in
three specific situations:

**1. Configurable constants** — always comment (see above).

**2. Non-obvious behavior and known gotchas** — comment whenever a reader could waste time
   debugging something that was already investigated. Examples from this codebase:
   - `export_db.load_csv` silently ignores missing columns (documented in-code + README)
   - `ACCEL_WINDOW` coupling to `LOOKBACK_WINDOWS` (documented in delta_config.py)
   - Playwright Chromium install works in cloud but Finviz scraping is blocked by Cloudflare
     (documented in CLAUDE.md Playwright section)

   Format: one-line comment or a short NOTE/WARNING block. Keep it factual — what happens,
   not a re-statement of the code.

**3. TODOs — always reference a SPRINT.md task ID or a GitHub issue**

   Never write a bare `# TODO: fix this` (enforced by `tests/test_repo_guards.py` across
   scripts, dashboard, tests, docs and the worker sources). Always tie it to something trackable:
   ```python
   # TODO(LB-FF1): derive window buttons from CSV header; see SPRINT.md § LB-FF1
   # TODO(#123): handle the case where prior_date == target_date for same-day reruns
   ```
   If no SPRINT task exists yet, create one in `.session/SPRINT.md` first, then reference it.
   This ensures every known gap is visible in the sprint board and never silently buried.

**In documentation** (CLAUDE.md, README, data-pipeline.md): if a section describes behavior
that has a known limitation or a planned improvement, add a `> **Note:**` or `> **Known gap:**`
callout. See the export_db entry in README § Delta columns for an example.

You must include the necessary and sufficient info for anyone else on the team to pick it up later.

---


- Playwright must be installed with `playwright install chromium` (or `playwright install chromium --with-deps` in CI).
- The `exports/` directory and `*.db` / `*.parquet` files are gitignored.
- `.session/notes/`, `.session/session-notes.md` (pointer), `.session/WORK_LOG.md`, and `.session/SPRINT.md` are tracked in Git (not gitignored) — cloud containers are ephemeral. They live in `.session/` (not `.claude/`) so Claude can edit them without permission prompts.
- `.claude/rules/` IS committed — see `.claude/rules/README.md` for an index of all rules files and when to consult each.
- All Python scripts handle empty CSVs (headers-only) gracefully without crashing.

## Communication style — owner-facing answers

The owner reads these answers as the project's decision-maker, not as a fellow engineer.
**Every substantive answer follows `.claude/skills/exec-brief` (invoke the `exec-brief` skill):**
headline first, then the one decision you need with a recommendation and the cost of not
deciding, then detail in layers the reader can stop reading at any point. Three bullets, not
eight. One open question, not five.

Skip it only for short factual answers, code the owner will run, or a direct yes/no.

**Before handing over any study, selector or pipeline change, answer the checklist in
`knowledge/owner-question-patterns.md`** (the owner's recurring follow-ups: explain surprising
numbers, account for shortfalls, failure visibility, de-aggregate by year/month/tape, size curve,
sibling sources, the owner's own conditional hypothesis).

**Before any alpha/signal/backtest work, read `knowledge/alpha-study-working-agreement.md`.**
It records framings the owner has already rejected — "wait for more data", "isolate the
buckets", "this might just be momentum", publication vocabulary, and elevating a horizon
the owner does not trade. Re-proposing any of them wastes a round. The owner is a
momentum swing trader; the standard is whether an analysis changes where money goes.

**The owner on evaluation and success criteria (2026-12-24):** *"I don’t want our results to be affected / marked as
false negative because of our own criteria / lack of creativity / our own understanding or limitations. … our
evaluations and metrics and success criteria are very very important - our results are heavily dependent on how good
these are."* His full words: working agreement rule 16. Our metric kit (ours, not his words; his reply is in rule 16):
`knowledge/eval-metrics-harness.md` § 7.

**Every study records the standard metrics in `knowledge/eval-metrics-harness.md`** (owner, 2026-12-20),
with `scripts/eval_harness.py`: what its § 4 lists for the study type. Managed R with the EV notes is the main read; a
"no edge" verdict needs every family in its § 7 that applies to the study type flat (owner's yes, 2026-12-24); lists are tested through entries (working agreement rule 10).

**Be optimistic, not by the book, and pitch every finding (owner, 2026-12-24):** for every study, *"Talk about your
findings and also the concept behind each one and logically how each one might be producing more alpha - in more
detail. Pitch me and convince me and talk about the evals as well"*. Working agreement rule 19 (his words, our wording of how).

**The PR description and the final message are the pitch (owner, 2026-12-29).** *"Pitch me, convince me, tell me about any alpha found or value added into app, why and how it matters, how it lets me make better or earlier decisions or
how it's a cool change or delightful change or fixes something that was not as good before. Write more if it's a big or cool change! Be excited, optimistic! And Don’t bury the lede"* *"If there's findings that Sounds strong, we should
not let alpha be hidden. Champion it, track it, tell me how it matters, why it matters, how I can replicate these in my trading"*. A thin PR body is a defect: everything told in chat, found or fixed goes in it. A finding comes with its
recipe (where to look, entry, stop, exit, what 10 trades looked like, where the app shows it). Template: `.github/PULL_REQUEST_TEMPLATE.md`; how: working agreement rule 19.

**The value bar, the brief and table stakes (owner, 2027-01-02).** *"the work that you do should be high value, right? It should either be high value, have potential alpha, or be delightful, or be a cool surprise, or help me make better decisions, or make decisions earlier, or make decisions easier, or reduce my mental load, or some data that we can add into our processes"* *"Brief me as if I'm an executive … Tell me what needs me. Don't bury the lead. … Give options as well as your recommendations and why"* *"all our studies to be detailed enough and able to be replicated and assumptions and evals and criteria documented - table stakes … Please ensure to check those and follow all repo rules in future."* Our reading of it, in working agreement rule 24:
- Every plan and PR names which item of his value bar it serves.
- A status brief puts what needs him first, then done, doing, next and parked, then options with a recommendation.
- Every repo study rule is read before a study's plan is written.

**The surface check, and write-ups to read (owner, 2026-12-30).** *"keep going autonomously, maybe with high value changes, delightful additions, helping me make better or earlier decisions, cool surprises"* *"Do we surface everything? Champion and pitch to me the user in the app? Is it evident? Does it help my
decisions? Anything else that can delight me?"* Every study answers those in a `## Surface check` table before its PR is ready: evident on Today, names with trigger and stop, known as early as it can be, shown where the stock is, a live record, one delight. He also asked for *"a separate sub tab or section for docs and stuff or
dossiers and write ups … For some learning and reading for myself"*: **Lab → Reading**. New study or dossier (`knowledge/dossiers/`, plain-word stories): run `python3 scripts/build_reading.py`. Working agreement rule 22.

**From any stock to everything, from any edge to its stocks (owner, 2026-12-30).** *"we are able to go from HNGE or GKOS or PANW to all of its attributes, firing edges, edges that are close or forming"* *"I have to hold mental load to remember - "gap trade? Hmm ok to find it I need to go to... Picks? My list?""* Every new edge, nightly list or stock-level finding gets a row in
`SIGNALS` (`docs/index.html`) in the same PR, with on / close (what's missing, by how much) / not (why), and a scanner switch or the reason it has none. `tests/test_signals.py` guards it on real data; fix the row, not the test. Working agreement rule 23.

**A long tail is the payoff shape, not a caution (owner, 2026-12-23: "stop framing long tails as some big issue").** Keep the data (top-3 / top-5 rows in the tables); never headline it as a weakness or write "a few winners carry it". Working agreement rule 7.

**Don't be too "by the book" (owner, 2026-12-24), and hidden alpha is no alpha.** *"I'm concerned that we are trying to be too "by the book " statisticians."* *"any and all alpha should be surfaced in the app … hidden alpha (that
doesn’t prompt me to act or help me make better or earlier decisions or surface top options for me to enter) is no alpha. This is a requirement."* *"Do not be shy and also do not just slap chips on there."* Judge a finding on its
size, whether it climbs in steps, both eras, and trader sense; shuffles, trims and same-day gaps are footnotes, never a veto, and trims take out as many worst as best. Put it in the app in the study's own PR, with names and trigger
prices. Working agreement rule 17 has the mistakes made; **`knowledge/alpha-register.md`** lists every finding and its place in the app (a test guards it): add a row per study.

**Tuning is the job (owner, 2026-12-17):** finding the market conditions, entries, stops and
exits to trade a list in is wanted. Tune openly; read the 2017–21 / 2022–26 halves and the years as
a check, not a veto; never park a result as "candidate until you answer". Every tested setup goes
in **`knowledge/setup-ledger.md`** (one table, definitions, how to rerun). Lists (RS rank, RS-line
highs) are where to look; entries (U&R, prior-day-high break) are when to buy.

**Every study is rerunnable from the repo (REPLICATION, owner 2026-12-18; working agreement rule
13):** commit every script that made a published number (no scratchpad-only code), put a Rerun
block (exact commands, inputs and how to build them, one check figure) in the study doc and the
script docstring, list definitions, variants, checks, gaps, and for subagent work the model,
effort and a prompt summary plus what the main loop re-checked. **Small stops are kept** (rule 7):
main read unfloored, check run at stops ≥ 0.1 ATR, a stop-width table, examples with R and the
move in ATR; never a 0.25-ATR floor. Why RS finally
showed alpha: `knowledge/investigations/rs-alpha-retrospective-2026-12-17.md`.

That doc also carries the **playbook**: "does bucket X earn its place?" is one command —
`python3 scripts/analyze_signals.py --compare` scores every selection rule head-to-head on
identical dates. Always include a single-variable top-N baseline and always split by regime
before recommending anything.

## Respecting and Reducing Token Usage

- "For all (substantial) web research tasks or code exploration tasks or modular coding tasks use your judgement to decide an appropriate lower power model and run that in a subagent."
Why: cost/efficiency — research and implementation work rarely needs the top-tier model; judgment, review, and synthesis stay with the main loop.
How to apply: when a task in this project is primarily web research or exploring/writing/editing code, spawn an Agent with a model override (sonnet for substantive implementation, haiku for trivial/mechanical edits) and a self-contained prompt; review the result in the main loop before committing. Design, auditing, data synthesis, and anything judgment-heavy stays in the main model. 
