# scripts/ — data collection and processing

> Loads only when working in `scripts/`. Root `CLAUDE.md` covers the core collect →
> compute_deltas pipeline every session needs; this file holds detail specific to the
> Picks pipeline, AI capture, and Playwright dev workflows that don't need to load every time.

## Picks pipeline (`scripts/collect_picks.py`)

Daily Stage-2 stock-picks scraper: selects leading industry groups from
`data/industries/deltas.csv`, then scrapes the individual stocks inside them from the Finviz
screener and logs them to an append-only event log. **Phase 2 of
`planning/stock-picks-from-leading-groups.md`.** Required reading before editing:
**ADR-007** (selector policy) + **ADR-008** (collection architecture) in `knowledge/decisions/`.

> Like `collect.py`, the scrape MUST run on GitHub Actions (Azure IPs) — Cloudflare blocks the
> headless screener scrape from Google Cloud IPs. `select_groups` and all row-building/pagination
> helpers are **pure and fully unit-tested in cloud** (no Finviz access).

**Key scripts/config:**
| File | Role |
|------|------|
| `scripts/collect_picks.py` | `select_groups()` (pure selector) + paginated scrape + append. Inherits `slugify_industry`/`_build_url`/`_parse_table` from `probe_picks.py`. |
| `scripts/picks_config.py` | Single source of truth: schema (`picks_columns()`, 119 cols = 6 lead + 84 Finviz + 19 `grp_*` + 5 metrics + 4 trailing + 1 price history) + all tunable constants. |
| `scripts/picks_metrics.py` | Pure helper module: parsers + `compute_metrics_row()` → 5 `METRICS_COLS` (`atr_ext_50`, `risk_20ma_pct`, `risk_50ma_pct`, `range_atr`, `stage2`) + `compute_trailing_setup()` → 4 `TRAILING_COLS` (`tight_range_7`, `range_atr_spark`, `atr_spark` from B-2; `relvol_spark` — volume dry-up trend — from B-3; compression spine). Fully unit-tested. (B-5 Pre-Power of 3 is deliberately NOT a metric here — it's a pure single-row, config-dependent flag computed client-side in the PWA; see `.claude/rules/data-pipeline.md` § Schema changes to ground-truth CSVs.) |
| `scripts/price_history.py` | `close_spark` (owner-approved schema addition 2026-12-02, for the R2 3-up burst rule): after all abort guards and before `write_picks`, `collect_picks.main()` fetches each ticker's last `CLOSE_SPARK_BARS` (6) daily closes from Yahoo's public chart endpoint (stdlib urllib, no key). Raw closes only — the burst thresholds live client-side. **Never fatal**: a failed/404/stale (last bar ≠ picks date) fetch writes `""` and the PWA applies no penalty; a circuit breaker stops after `YAHOO_MAX_CONSECUTIVE_FAILURES` (5) straight failures. Unlike `TRAILING_COLS`, it stays on each day's rows (observed data). Why not picks.csv history: only ~33% of a day's tickers have a row 3 sessions back. Why not Perf Week: 35% recall / 43% precision vs the real rule. Tested in `tests/test_price_history.py`. |
| `scripts/price_history.py` (opening range) | `fetch_opening_ranges` / `opening_range_from_chart` (OR-FLAG, issue #453, owner yes 2026-12-05): today's 30-minute bars (`OR_CHART_URL`), the 09:30 ET bar's raw high/low → `or_high`/`or_low` columns of the morning and pre-close stores. Bar timing reuses `archive_bars.bars_from_chart` (DST-safe, completed bars only). None when the bar is missing, unfinished, or flat. Width/tight/break are client-side (`OR_TIGHT_ATR`, `OR_BREAK_TOL_ATR` in `docs/index.html`). Why Yahoo: Finviz's 10:07 High/Low differs from the real candle by > 0.05 ATR on ~1 in 4 names (3,724 rows, 2026-12-04). |
| `scripts/price_history.py` (21EMA) | `fetch_ema21` / `ema_last` / `daily_closes_from_chart` (BARS-P1, ADR-015): ~6 months of daily closes per ticker (`EMA_CHART_URL`), bars strictly before the run date, recursive EMA (`EMA21_SPAN` = 21, alpha 2/22, seeded with the first close). `EMA_MIN_BARS` = 63: measured 2026-12-04, 63 bars land within 0.02% of a 2-year EMA while 22 bars (a 1-month pull) are off by ~1%. Fewer closes → `None` (no 21EMA reference that day). Same politeness delay and circuit breaker as `close_spark`. Used by `collect_morning.py` only; nothing is stored. |
| `scripts/archive_bars.py` | Weekly 30-minute bar archive (BARS-P2, ADR-015), and 5-minute since 2026-12-06 (`--interval 5m`, `INTERVALS`, folder `5m/`, seeded back to 2026-09-11; readers must filter to their own folder — `analyze_r_expectancy.load_30m(subdir=…)`) → orphan branch `bars`, `30m/YYYY/YYYY-Www.csv.gz`, write-once gzip (a same-week re-run writes `-2`). Run by `.github/workflows/archive_bars.yml` (Saturday 14:00 UTC + manual, own concurrency group `finviz-bars-commit`, never touches the default branch). Universe = tickers in picks.csv over the trailing `ARCHIVE_UNIVERSE_SESSIONS` (15) dates + `BENCH_TICKERS`; the first run (empty archive, no `--range`/`--universe-sessions` given) instead backfills `ARCHIVE_BACKFILL_RANGE` (`60d`, retried per ticker at `ARCHIVE_BACKFILL_FALLBACK_RANGE` `59d` on HTTP 400/422) for the trailing `ARCHIVE_BACKFILL_UNIVERSE_SESSIONS` (60) dates (`resolve_run`, `fetch_with_fallback`); never held/watch tickers (public repo). Fetches `ARCHIVE_RANGE` (`1mo`) of `ARCHIVE_INTERVAL` (`30m`) bars; keeps completed 09:30–15:30 ET bars only, times converted with the exchange zone (DST-safe, not gmtoffset); appends only bars newer than the per-ticker high-water mark from the newest `ARCHIVE_LOOKBACK_FILES` (8) files. Exits 1 only if no ticker fetched. Tested in `tests/test_archive_bars.py`. |
| `scripts/analyze_r_expectancy.py` | R-multiple expectancy study by entry setup (issue #404, research only; owner definitions 2026-12-06). Every entry is the session after the pick only. `pdh` = pick-day High break, stop pick-day Low, filters carried as columns (`red_prior`, `rsi3`, `tight`). `uar_<level>` = first 30m close back above the level after an undercut (stop = session low so far); `uar_<level>_close` = daily close back above, bought at the close. `orh30` = first 30m close above the 09:30 bar high, stop its low. `pivot30` = V6b: green 30m bar after ≥2 reds, trigger its high, stop its low, void on a 30m close below the red string. Exit: stop or daily close below 21EMA/50SMA. Gotchas found building it: (1) filling U&R at the level counts only reclaims that held (hindsight), so the daily version buys the close; (2) a 30m bar can't order a cross against a deeper low, so the 30m version buys the bar close; (3) U&R stops are often cents wide: R charges `SLIPPAGE_ATR` per side instead of flooring the risk (floor `MIN_RISK_ATR` 0.25 until 2026-12-06, now 0), so a tight-stop winner keeps a large but finite R; results are sensitive to the slippage value; (4) some Finviz ATR cells are broken, so ATR(14) comes from the Yahoo bars. Tested in `tests/test_analyze_r_expectancy.py`. Picks history read via `picks_store.load_history_df()`. **Passes 2–3 and 5m/1m (2026-12-06):** `EXIT_RULES` adds `engine` (port of `worker-positions/src/advance.js`; `ENGINE_*` must mirror `ENGINE_CONFIG` — guarded since 2026-12-10 by `tests/test_engine_parity.py` + `worker-positions/test/engine_parity.test.js` over the shared fixture `tests/fixtures/engine_parity.json`, generated from advance.js by `worker-positions/test/parity/gen_engine_parity.mjs`; after a deliberate engine change, regenerate it and port the change until pytest passes) and `ariel` (`ARIEL_*`). 5m setups `pdh5`/`orh5`/`uar5_<level>` (buy the cross; `order_risk` marks fills a 5m bar can't order; `_worst` scores those as stop-outs) from Yahoo 5m (`INTRADAY_CHART_URL`, ~60 days, cache `exports/r_expectancy/bars5m/`, `--fetch-5m` to refresh); 1m reruns of the same logic (`uar1_*`, `pdh1`, `ONE_MIN_CHART_URL`, ~30 days, cache `bars1m/`). Companion research scripts: `r_features.py` (joins app features — Focus replay, Morning 10:05 read only for fills ≥ 10:05, `INDUSTRY_COLS` deltas, Finviz columns, buckets, Ariel tier; asserts no row duplication), `search_r_criteria.py` (2-feature rules, `--app`; real uncapped R ranked by the worse half, `tail_n`/`tail_dates` for 10R+ trades, `noise_floor` = 95th percentile over `NOISE_SHUFFLES` (20) shuffled runs). Pick-day High/Low for `pdh`/`prior_low` come from the Yahoo bar, not the Finviz picks row (split-adjustment mismatch, fixed 2026-12-07)), `analyze_r_winners.py` (quintile steadiness, `BIG_WIN_R`/`N_BUCKETS`/`MIN_BUCKET`), `analyze_r_in_trade.py` (day-1/day-2 close vs the rest of the trade on the `engine` exit; alive-at-close comes from the managed `hold`/`reason`, never bar low vs stop, because a U&R stop IS the day's low). Tests: `tests/test_r_research.py`. |
| `data/picks/history/picks_YYYY-MM.csv` | Append-only log, **one file per month** since 2026-12-06 (PICKS-CSV-SIZE, #455 — the single `picks.csv` hit 37.7 MB, heading for GitHub's 50/100 MB limits). Read and write it **only through `scripts/picks_store.py`** (`load_history_df`, `read_history_rows`, `load_date_df`, `write_history`); its readers also accept a single CSV path for tests/legacy copies. `write_picks` still reads the whole history (trailing columns) but rewrites only the changed month(s); `ensure_picks_csv(history_dir)` brings any month with an older header up to the current schema. A stray legacy `picks.csv` is auto-split by `picks_store.migrate_legacy` at the start of `collect_picks.main()` (refuses if monthly files exist too). Older docs saying "picks.csv" mean this history. 119 cols per row. Lead (incl. `collected_at`, the per-run UTC scrape timestamp) + 84 Finviz + 19 `grp_*` + 5 metrics + 4 trailing + `close_spark`. **Offline attribution only — never fetched by the PWA.** |
| `data/picks/picks_latest.csv` | Newest night of the lists (Top 30 by RS + tested lists; v10) — **this is what the PWA fetches.** |
| `data/picks/picks_legacy_latest.csv` | Newest night of the old industry buckets. Legacy → Old picks only. |
| `data/picks/screener_config.json` | Modular URL config (`wide` net + `button`); 84-col `c=` list. Labels stay verbatim-synced to `tests/fixtures/probe_header_84col.txt`. |
| `data/picks/finviz_industry_slugs.csv` | 144 industry→slug rows. `validated` flips to `true` the first time a group scrapes >0 rows (G4). |
| `data/picks/selector_versions.json` | Append-only registry of every selector policy; newest-first. `current` must equal `SELECTOR_VERSION` and `versions[0].version` (test-enforced; published entries immutable). |
| `data/picks/display_methodology.json` | Append-only registry of the client-side (PWA) display/scoring constants active on any date — base filter, All-view sort, Focus DQ/scoring/weights, ATR display bands. Same versioning pattern as `selector_versions.json` (`current` + newest-first `versions[]`, lookup by largest `effective_date ≤ date`). Anti-drift guard: `tests/test_picks_methodology.py` (checks `versions[0].params` — the "current" entry only — against the live `docs/index.html` constants; older entries are frozen historical snapshots, not re-checked). **Bump whenever any of those constants changes, in the same PR** (see `planning/picks-methodology-tracking.md`) — no need to wait for a feature to be "locked" first; this file's job is to track live reality continuously. `v2` (current, effective 2026-07-01) added the Phase 3d Focus liquidity gate/penalty and earnings-proximity penalty on top of `v1`. The opt-in Phase 4 Ariel-match filter is intentionally **not** modeled in this file at all — it's versioned separately (see `ariel_match_config.json` below) since it's an optional additive layer, not part of the core All/Focus ranking. |
| `data/picks/ariel_match_config.json` | Documentation-only record of the Ariel Hernandez swing-trader match filter's `ARIEL_*` constants (group/liquidity/daily-move/growth gates). Same `current`/`versions[]` shape as the two files above, but **no anti-drift guard/test exists for it, by design** — it's an optional display layer with looser consistency requirements than the core methodology. Keep it updated as a courtesy when `ARIEL_*` constants change; nothing enforces it. |
| `scripts/evaluate_picks.py` | **PICKS-4 alpha scoreboard.** Rebuilds `data/picks/eval/group_scores.csv` from picks.csv + industry/benchmark snapshots (no scrape): forward group returns vs SPY, vs the cross-sectional industry median, and vs the mean of non-selected industries (the paired-test control), per bucket, at 1/3/5/10 forward trading sessions. Derived artifact — **fully rebuilt every run** (not append-only); unsettled rows (`n_sessions_avail < horizon`) self-correct. `--report` prints the roll-up + paired per-date test + `MIN_POWERED_DATES` (40) low-power caveat. Runs as a step in `collect.yml` after `compute_deltas.py` — deliberately NOT a third data-writer workflow. Spec: `planning/picks-alpha-evaluation.md`; baseline: `knowledge/investigations/picks-alpha-assessment-2026-07-14.md`. Tested in `tests/test_evaluate_picks.py`. |
| `scripts/replay_picks.py` | Deterministically reconstructs a historical Picks All/Focus view from `picks.csv` + `display_methodology.json`, for replay and A/B testing across methodology versions (`python scripts/replay_picks.py --date YYYY-MM-DD --view all\|focus [--methodology-version vN] [--pretty]`). Tested in `tests/test_replay_picks.py`. |

**`collected_at` (Phase 3e, 2026-07-03):** ISO 8601 UTC run timestamp, one value per run, stamped
identically on every row `main()` produces that day — mirrors `snapshots.csv`'s `collected_at` and
is **not** part of the picks uniqueness key (`date, list_category, ticker`); a same-day re-run just
carries the newer timestamp forward via `write_picks()`'s last-write-wins batch dedup. Rows scraped
before this column existed are backfilled once by `ensure_picks_csv()` with `date +
COLLECTED_AT_CRON_UTC` (`22:31:00` UTC, the `collect_picks.yml` cron fire time) — an approximation,
not a fabricated exact time, since the daily cron time is a known constant. The PWA's Picks tab
(`renderPicks()` in `docs/index.html`) surfaces this via the same `freshnessLabel()` helper already
used by Sectors/Industries, so a stale/blocked picks run shows the same red/amber/green badge.

**Selector (ADR-007, VP-locked; dedup policy amended v2 2026-07-02; widened v3 2026-08-24; rotation bucket v4 2026-12-02):**
six group buckets filled in priority order to ≤ `DAILY_GROUP_CAP` (27) unique groups (plus the stock-level `top_rs`, v7, item 7); a group
qualifying in multiple buckets is **scraped once but tagged per bucket** it naturally ranks in
(attribution preserved). Since v2, a group already selected by a higher-priority bucket no longer
eats one of a lower-priority bucket's N slots just by landing in that bucket's natural top-N —
rotation/emerging/accel/rs_new_high/all_green backfill past rank N with the next NEW candidate so each
bucket's N slots still yield N distinct groups when the qualifying pool is deep enough
(`add_bucket_with_backfill` in `collect_picks.py`). Leaders' own freshness-fill sub-bucket already
excluded the core by construction (unchanged). A 0-group bucket is normal (e.g. `momentum_accel`
is NaN until 11 sessions) — fill from the next priority, never error.
1. **rotation** ≤14 (`ROTATION_SLOTS`, v4, fills first; 10 → 13 in v5; 13 → 14 in v6) — top 14 by `regime_short_long` desc, **no
   floor**. Owner sign-off 2026-12-02 (SPRINT EMRG-14) after `analyze_signals.py --compare` over 99
   dates: top-10 regime +1.34pp vs the average group at 10 sessions (68% of days), every v3 bucket
   negative. Exists because every other bucket needs the 6–12 month record to agree, so a group
   turning up from the bottom (trigger case: Advertising Agencies, #1 by 1-month perf for 18
   sessions, never picked under v3) was structurally invisible. `analyze_signals.py` rule `rotation`.
2. **leaders** ≤7 — 6 by sustained strength (`rank_month+rank_quarter+rank_half` asc; 8 → 11 in v3
   → 6 in v4) + 1 freshness fill (`momentum_confirmed` desc; 2 → 1 in v4).
3. **emerging** ≤1 (4 → 1 in v5, EMRG-17) — `regime_short_long > 0.15` AND `rs_score > 0.5`. Sorts on the
   same column as rotation, so under v4 it only backfilled regime ranks ~11–14 and lost to plain
   top-N in both tapes; kept at 1 so its tags keep flowing for evaluation.
4. **accel** ≤1 (3 → 1 in v4) — `momentum_accel > 0.08` AND top-40% by `momentum_score` AND `rs_score > 0.5`.
5. **rs_new_high** 0 — disabled in v6 (2026-12-06, owner sign-off; 3 → 1 in v4 → 0): never positive in 4 `analyze_signals.py --compare` runs (−1.36, −1.39, −1.39, −1.25pp at 10 sessions). Gate kept in code: — `rs_new_high == 1` AND `rs_score ≥ 0.6` AND top-40% by `momentum_score`.
6. **all_green** ≤4 (v3, new; lowest priority — fills last) — `perf_week > 0` AND
   `perf_month > 0` AND `perf_quarter > 0` AND `perf_half > 0` AND `perf_ytd > 0` (raw group perf,
   not vs. SPY — a pure cross-timeframe consistency screen, no rs/strength floor of its own), sort
   `momentum_score` desc. **Needs snapshots.csv, not just deltas.csv**: `deltas.csv` carries no raw
   `perf_*` columns, only ranks/deltas, so `main()` merges `perf_week/month/quarter/half/ytd` from
   `snapshots.csv` onto the latest-date deltas slice before calling `select_groups()` — a caller
   that skips this merge gets 0 all_green groups (not an error, degrades like every other bucket's
   NaN handling). Being lowest priority is intentional: a group that also qualifies for a
   higher-conviction bucket is claimed there first, so all_green only ever picks up groups nothing
   else wanted.

**Two runs since v10 (PICKS-FROM-LISTS, owner yes 2026-12-29).** Everything above is the OLD selection: it still runs from `collect_picks.yml` and is
logged to the history, but its latest slice goes to `data/picks/picks_legacy_latest.csv`, read only by the app's Legacy → Old picks.
The Picks list itself is `collect_picks.py --lists`, a step in `theme_breadth.yml` right after the radar and Live edges:
- `select_lists(radar)` → `{list: [tickers]}` in `PICK_LISTS` order: `top_rs` (the radar's `stack` = Top 30 by RS, in rank order), `w30`, `back200`, `broke50`,
  `early`, `won`, `health3`, `rested`, `reclaim`. Same rules as the PWA's `SCREEN_TESTED` switches (`LIST_*` constants). A block from another date is left out.
- `build_list_rows` writes one row per (list, ticker): `group` = the stock's Finviz industry, `grp_*` = that industry's deltas row, `grp_rank_basis` `list`,
  `grp_category_rank` = place on the list. Scraped by ticker with the `held` block (same 84 columns, no base filters), so no $2B floor.
- Exits 1 and keeps last night's list when the radar isn't from the session, there is no Top 30, or under `LIST_MIN_SHARE` came back. It writes `picks_latest.csv` and the
  atrp / rmvp / trend files; the old run writes none of those. `write_picks(..., mine=)`: each run evicts only its own rows of a date.
- Downstream readers of the history skip old-bucket rows from v10 on (`picks_config.is_unhooked_row`): the 10:05 / 3:30 reads, Focus replay, AI brief. The reads
  take Focus names first, then the rest of the list, cap `MORNING_LIST_MAX` 150. `generate_ai.yml` now runs after Industry Breadth.
- Focus scoring is unchanged: its rotation groups are now the top 14 by `regime_short_long` (methodology v11), what the rotation tag meant.
- The healthchecks.io ping (`PICKS_HEALTHCHECK_URL`) now follows the list run in `theme_breadth.yml`; that job ends red when breadth or the list failed, after committing the rest.
- Lists are left out of `evaluate_picks.py` (`STOCK_LEVEL_BUCKETS`). History before v10: `top_rs` rows from 2026-12-16 were the bucket version (v7-v9, prior night's radar).

The anti-flash floor (accel/rs_new_high only) is a **cross-sectional `momentum_score` percentile**
(`ANTIFLASH_PCTILE = 0.40`), not an absolute cutoff — invariant to `PERF_RANK_METRICS` rescaling.
all_green has no anti-flash floor of its own — its 5-timeframe-positive gate already screens for
consistency directly.

> **Known gap (v3):** `DAILY_GROUP_CAP` (27) x `PAGE_CAP` (2) = 54, which is 4 pages over
> `GLOBAL_FETCH_CAP` (50) — a fully-packed day (every bucket fills to its cap) already exceeds the
> page budget, not merely matches it. Owner decision 2026-08-24: raise `DAILY_GROUP_CAP` to fit the
> new all_green bucket, but keep `GLOBAL_FETCH_CAP` at 50. On such a day the lowest-priority bucket
> reached can be silently cut
> short by the page cap even though its own slot cap wasn't hit.
> Still true under v4 (the cap stayed 27); the difference is that the tail at risk is now
> all_green and rs_new_high, since rotation scrapes first.

**`grp_*` columns (19):** each pick row snapshots the selecting group's `deltas.csv` metrics at
selection time (so Phase-4 attribution never re-derives them). Includes `grp_rank_basis`,
`grp_category_rank` (within-bucket rank among qualifying candidates, independent per category for
dedup groups), `grp_momentum_score_pctile` (the floor value actually used), and stored
rejected-alternatives (`grp_rs_confirmed`, `grp_momentum_weighted_mid`, `grp_rank_agreement`) for
head-to-head Phase-4 comparison. Renaming/removing one is one-way once data flows; **adding** one is
a two-way-door superset migration (`ensure_deltas_csv()` pattern).

**Workflow & guards:**
- `.github/workflows/collect_picks.yml` — primary trigger is the Cloudflare `finviz-cron-dispatcher`'s
  dependency-gated `picks` job (17:00–19:00 ET window, `workflow_dispatch`). It also has the interim
  GitHub `schedule:` backstop (`31 23 * * 1-5`, issue #252) — see root `CLAUDE.md`. The alert path
  is the healthchecks.io dead-man's-switch pinged on success (`PICKS_HEALTHCHECK_URL` secret;
  skipped silently if unset).
- **Session-settled guard (PICKS-SESSION-GUARD, 2026-12-04):** an auto-dated run never writes picks
  for the trading date it runs on before `PICKS_EARLIEST_ET` (16:30 ET), whatever triggered it —
  a mid-session write dates a partial list today and blocks that day's pre-close status (the
  2026-12-02 incident: the backstop fired ~19h late at 13:21 ET). `--date` overrides deliberately.
- **Backstop only fills gaps:** schedule events pass `--backstop`, which skips when that trading
  date's picks are already written; the workflow first resets a schedule run to the branch tip
  (schedule events check out the commit from when GitHub queued them). RCA:
  `knowledge/investigations/preclose-missing-2026-12-02.md`.
- **Shared concurrency guard (G1):** both `collect_picks.yml` AND `collect.yml` declare
  `concurrency: { group: finviz-data-commit, cancel-in-progress: false }` — a group only serializes
  workflows sharing the name, so **both files must have it.** Rebase-before-push.
- **Stale-read guard:** `collect_picks.py` asserts `deltas['date'].max() == trading_date()` before
  scraping — a too-early run is a safe no-op, never a wrong-day scrape.
- **Fetch caps:** per-group `PAGE_CAP = 2` (40 names; lowered from 15 on 2026-07-02 — historical
  data showed only Biotechnology, a structurally oversized industry at ~100 names/day, ever
  exceeded 40; the screener sorts `-marketcap` desc so the cap keeps the biggest/most-liquid names)
  and **hard global `GLOBAL_FETCH_CAP = 50` pages/day** (VP-set 2026-06-25). Scrapes in priority
  order (leaders first) and stops at 50. A wrong slug returns HTTP 200 with an empty table (NOT a
  404) — the scraper checks row count, not status.
- **Empty-scrape guard (D14):** if **no** selected group returns a single row (the signature of a
  Cloudflare block — every page is HTTP 200 with an empty table, no exception), `collect_picks.py`
  **aborts with `exit(1)` BEFORE writing** instead of letting `write_picks` evict the date and
  silently wipe an earlier same-day capture. The daily list is irreplaceable (no backfill), so a
  blocked run must be a loud no-op: CI goes red and `collect_picks.yml`'s `if:failure()` step
  uploads the debug HTML. Last-write-wins per date still applies to *non-empty* re-runs (the EOD
  run's picks win over an earlier intraday run's).
- **Ticker-corruption guard (2026-07-15 incident):** Finviz's screener Ticker `<td>` can carry
  extra decorative markup ahead of the real `<a>` ticker link (observed: a single-letter
  avatar/logo placeholder) — `probe_picks._parse_table()` reads the Ticker column from the
  cell's anchor text specifically (not `cell.get_text()` on the whole `<td>`) to avoid
  swallowing it, which was silently turning `HSBC` into `HHSBC`, `C` into `CC`, etc. across
  every scraped row. As defense-in-depth against a *different* future markup change with the
  same symptom, `collect_picks.py` also runs `ticker_dup_rate()` against `TICKER_DUP_RATE_MAX
  = 0.25` right before `write_picks()` and aborts (loud, no write) if too many tickers in a run
  show a duplicated leading character — real baseline is ~1-4% (AA, EE, MMM, ...), so 25% only
  trips on genuine corruption. Full RCA:
  `knowledge/investigations/picks-ticker-duplication-2026-07-15.md`. A follow-on 2026-07-16
  corruption (issue #252) exposed a blind spot: the real bug was `_parse_table()`'s Ticker
  branch reading `tag.find("a")` (first anchor), but Finviz's Ticker cell has a decorative
  avatar placeholder that is *itself* an `<a>` and comes first, so it silently returned the
  avatar's single-letter text (`"HSBC"` -> `"H"`) — and `ticker_dup_rate()` is blind to this
  class since a 1-char ticker has no duplicated pair. Fixed by `_extract_ticker()` (preferring
  the quote link's `t=` query param) plus a complementary guard, `single_char_ticker_rate()`
  against `TICKER_SHORT_RATE_MAX = 0.30`, run alongside `ticker_dup_rate()` right before
  `write_picks()`. Real baseline for single-char tickers is ~1.3-1.4%, so 30% only trips on
  genuine corruption.
- **Header-drift guard (PICKS-2-HDR, 2026-07-19):** `build_pick_rows` maps scraped cells by the
  config's 84 header labels — a Finviz label rename would write the affected columns **blank
  silently**. `missing_header_labels()` (union across all scraped group headers) +
  `header_check_action()` apply a tiered policy: `Ticker` missing or > `HEADER_MISSING_ABORT_FRAC`
  (0.10, ≈8 labels) missing → **abort before write** (parse untrustworthy); any smaller drift →
  **write the partial capture, then exit 1 after the write** — bounded column loss beats losing the
  whole irreplaceable day, but CI still goes red, the debug HTML uploads, and the healthcheck ping
  is skipped so the drift is fixed in `screener_config.json` before the next run.

## WS3 morning status (`collect_morning.py` / `pick_status.py`)

**ADR-013**, required reading before touching either file. First writer under the
provisional-session pattern (`scripts/session_config.py`, ADR-011 Option C) — tags each
prior-session pick with a morning status (Triggered / Setting-up / Gapped-through /
Failed-breakout / Invalidated / No-quote) at ~10:05 ET.

- **`scripts/pick_status.py`** — pure status engine, no I/O, no clock/file reads.
  `compute_pick_status(trigger, stop, price, open_, high, low, ref=None)` evaluates ADR-013
  Decision 3's precedence table top-down, first match wins (order matters — see the in-code doc
  comment for the invalidated-outranks-triggered / gapped-outranks-triggered rationale).
  Session-agnostic by contract: WS3b (#268, 15:30 ET) calls it verbatim against a different
  quote snapshot. `compute_atr_from_lod()` is the entry-quality metric, meaningful only for
  `ACTIONABLE_STATUSES` (`triggered`, `gapped_through`, `reclaim`) — display thresholds are a
  PWA concern, not this module's. **P2 (WS5 §8b watchlist build brief) added the `reclaim`
  state and `compute_reclaim(price, today_low, prior_low, ref)`** — the mirror of
  `failed_breakout` (dips below a level, then recovers, instead of poking above one and
  falling back). **Owner decision 2026-08-27: `reclaim` now ranks ABOVE `failed_breakout`
  (uniform for picks + watch) and picks opt in via an ordered `reclaim_refs` param
  (undercut-and-reclaim of EITHER the prior swing low OR a derived 50MA); `matched_reclaim_ref`
  reports which one fired.** Watch callers still pass the scalar `ref` (50MA); a caller passing
  neither `ref` nor `reclaim_refs` never emits `reclaim` — byte-identical to no-reclaim for it.
  `collect_morning.load_pick_levels` builds `reclaim_refs` (see `_pick_reclaim_refs`); the 50MA
  is derived from picks_latest's %-distance `SMA50` and is ~1 session stale (accepted). The two
  new store columns `reclaim_ref`/`reclaim_ref_value` carry the fired level for the PWA copy.
  **BARS-P1 (2026-12-04, ADR-015) adds a third level, `ema21`:** `collect_morning.main()` calls
  `price_history.fetch_ema21(tickers, today)` (one Yahoo `range=6mo&interval=1d` request per
  ticker, 21EMA as of YESTERDAY's close, `None` below `EMA_MIN_BARS` = 63 closes, never fatal)
  and `attach_ema21_refs` appends `("ema21", ema)` LAST to each pick's `reclaim_refs`, so prior
  low and 50MA keep precedence and their attribution is unchanged. Watch levels' scalar 50MA
  `ref` becomes `[("sma50", ref), ("ema21", ema)]`; a ticker with no EMA is passed through
  untouched. Same reclaim rule as the 50MA; no new store columns (`reclaim_ref = "ema21"`).
  **WS-POSITIONS-STATUS (2026-08-25) added `STATUS_AWAITING_FIRST_READ` + an optional
  `has_history` param, same pattern.** The missing-inputs gate (the `no_quote` branch) returns
  `STATUS_AWAITING_FIRST_READ` instead when `has_history is False` — a watch ticker that has
  never had a `ticker_quotes` bar, as opposed to `no_quote`'s "had a quote request today and it
  came back empty." Picks callers never pass `has_history`, so `has_history=None` (default)
  keeps `no_quote` behavior byte-identical for them. Root cause + full writeup:
  `planning/watchlist-status-honesty-and-seeding.md`.
- **`scripts/collect_morning.py`** — the writer. `fetch_ticker_quotes(page, tickers, config, block=...)`
  is the **shared component** WS3b and WS5's held-tickers feed reuse: batches tickers into
  `MORNING_BATCH_SIZE`-sized (50) chunks against a named block in `screener_config.json` and
  paginates each batch with `&r=` exactly like `probe_picks._scrape_group`.
  - **A-1 wide morning scrape (2026-09-01, `planning/compression-expansion-ideation.md` §7.3a).**
    The live morning/pre_close run now scrapes the **84-column `held` block** (`WIDE_SCRAPE_BLOCK`),
    not the legacy 9-column `morning` block, so Morning-family cards get the wide volatility/setup
    columns at 100% coverage (owner decision — cross-ref to `picks_latest` left ~⅓ of morning
    tickers blank). This does **not** increase Cloudflare exposure: `fetch_ticker_quotes`' `page.goto`
    count is driven by ticker count (batched ≤50, 20 rows/page), not column count — only the `c=`
    param and per-page payload size change. `build_status_rows` carries the `SETUP_COLUMNS`
    (`RSI`, `Volatility W`, `Volatility M`, `Rel Volume`, `52W High`, plus — B-5, issue #379 —
    `Price`, `SMA20`, `SMA50`, `ATR`) through verbatim from the scraped quote, keyed by Finviz label
    (render symmetry with `picks_latest`), superset-additive to `STORE_COLUMNS`. The B-5 four make
    the PWA's client-side Pre-Power of 3 chip + MA-distance/cluster-spread read **real-time** on
    Morning/Watch cards: Finviz's SMA20/SMA50 are %-distance-from-live-price (they move intraday like
    price), and the reconstructed MA $ level pairs today's price with today's %, so price/SMA/ATR must
    be fresh together — a stale price with a fresh % mis-locates the MA level. (The status engine also
    stores lowercase `price`/`atr`; the Finviz-labelled `Price`/`ATR` here are the keys the setup
    section reads.) The narrow `morning` block stays in `screener_config.json` as documentation of
    the minimal status set (no longer used by the live run). B-2's derived sparkline columns are NOT
    scraped — they still come to the morning card via a client-side cross-ref to `picks_latest`
    (multi-day; last night's values are current enough). `load_pick_levels` / `build_status_rows` are pure and
  fully unit-tested in cloud; `fetch_ticker_quotes` itself is only exercised via fixtures (Phase
  A) since Cloudflare blocks it from a cloud dev session — live wiring is Phase B.
  - **Scrape-universe narrowing (issue #293):** `main()` does NOT scrape all of
    `picks_latest.csv` (75–375 tickers/day — too large to scrape or act on). It reconstructs
    the Focus view server-side via `replay_picks.replay(picks_max_date, "focus")` and scrapes
    only `select_focus_universe()`'s output: the top `MORNING_FOCUS_TOP_N` (100) tickers by
    `focus_score`, keeping only those `>= MORNING_FOCUS_SCORE_FLOOR` (0.3). `replay(..., as_of=today)` counts days-to-earnings from the run date, as the app does (2026-12-11; the replay default counts from the picks date). JS/Python Focus parity is pinned by `tests/test_pwa_focus_parity.py` on the real 2026-12-10 pool. The floor lets thin
    days self-trim (sample: min 22 / median 95 / max 100 names/day) instead of padding down to
    low-conviction setups. The Focus set is a subset of `picks_latest`'s tickers by construction,
    so trigger/stop/atr still come from `picks_latest`; `pick_levels` is reordered best-first so a
    partial scrape keeps the strongest names. A `replay` failure is a **loud `exit(1)`** — never a
    silent fall-back to the full list. Both constants are 3-places documented (in-code + README §
    Configurable parameters + here). Note `MORNING_BATCH_SIZE` stays **50, deliberately off a
    multiple of `PAGE_SIZE`=20**: a multiple-of-20 batch (40/60) ends on a full page and forces a
    wasted empty-probe goto, so 50 is *more* request-efficient (batch 50 = 6 gotos/~100 tickers vs
    batch 60 = 7). `fetch_ticker_quotes` wraps `wait_for_selector` in try/except (mirroring
    `probe_picks`) so an out-of-range empty page can't crash the run and drop later batches.
  - **Live edges read (MORNING-TESTED, 2026-12-29):** the same run quotes every stock on last night's `data/themes/edge_board.json` that it hasn't already (`edge_tickers`: only when the
    list is from the session right before today; cap `EDGE_MAX_TICKERS` 120) → DERIVED `data/picks/sessions/<session>_edges.json` `{date, session, collected_at, board, quotes: {T: [price, open,
    high, low, change]}}`. Never fatal; a run with no read writes an empty one (`board` null). The PWA joins it to the list only when `board` equals the list's date.
  - **Index read + missing-ticker retry (RS-TODAY, 2026-12-16):** right after the card scrape, `main()` scrapes `MORNING_BENCH_TICKERS` (SPY, QQQ; = the PWA's `TAPE_INDEX_TICKERS`) in their OWN `fetch_ticker_quotes` call and `build_bench_payload()` (pure) writes `data/picks/sessions/<session>_bench.json` ({date, session, collected_at, tickers: {SPY: {change, price}}}, DERIVED, overwritten; `bench_store_path`). Why separate: checked 2026-12-16 from a cloud session, the screener returns only the stocks for `t=NVDA,SPY` and both ETFs for `t=SPY,QQQ`. Never fatal; no quotes → the old file is removed so yesterday's SPY never pairs with today's cards. The same finding means a watched or held ETF in a mixed batch got no quote, so `fetch_ticker_quotes(..., retry_missing=True)` (default; `missing_tickers()` pure) asks once more for any requested ticker missing from the rows, on its own — skipped when everything is missing (a block). Shared with `collect_held.py`.
  - **Store:** `data/picks/sessions/morning.csv` (append-only, keyed `(date, ticker)`,
    last-write-wins, `collected_at` not part of the key — same convention as `picks.csv`) +
    `data/picks/sessions/morning_latest.csv` (max-date slice, the PWA fetch target). Committed
    to the repo, not gitignored — see ADR-013 Decision 4 for why (public data, static-Pages PWA).
  - **Write-boundary guard:** `write_store()` calls `session_config.assert_provisional("morning")`
    before writing anything — the first real enforcement of the ADR-011 invariant.
  - **Non-trading-day guard differs from `collect.py`:** `main()` imports `NYSE_HOLIDAYS` /
    `_is_trading_day` from `collect.py` but deliberately does **not** import `trading_date()`'s
    rollback logic — a weekend/holiday morning run exits 0 without writing (no live session to
    snapshot), it never re-stamps the prior day's data under today.
  - **Stale-input guard:** the reference picks must be dated strictly before today's ET date
    and no more than `MAX_STALE_SESSIONS` (5) trading sessions old, else `sys.exit(1)` loud,
    no write. The reference is `picks_latest.csv`; if that is already dated today (a picks run
    wrote mid-session), `select_reference_picks()` falls back to the latest earlier date in
    `picks.csv` and logs a warning instead of refusing (PICKS-SESSION-GUARD).
  - **Failure alert:** `collect_morning.yml` and `collect_preclose_status.yml` open (or comment
    on) a GitHub issue titled "<session> run failed YYYY-MM-DD" when they fail
    (`issues: write`, no extra secret).
  - **`--dry-run`:** scrapes + parses + prints row counts, skips `write_store()`. This is Phase
    B's `collect_morning.yml` first-slice hook (`workflow_dispatch` dry run before cron enable).
  - **P2 watchlist union (WS5 §8b build brief §3/§4c/§4d/§5):** after the Focus universe is
    built and before the scrape, `main()` reads `POSITIONS_WORKER_URL`/`POSITIONS_INGEST_TOKEN`
    (same env vars as `collect_held.py`) — if BOTH are set, it calls
    `fetch_watchlist_tickers()` (GET `/watchlist-tickers` on the `finviz-positions` Worker),
    maps the response through `build_watch_levels()` into `pick_levels`-shaped dicts (`ref` =
    the ticker's `sma50` — the SYSTEM-read reclaim level, always the 50-day MA regardless of
    the watch entry's own `level_type`; the user's `reclaim_20ma`/`reclaim_50ma` overlay is a
    separate client-side P3 read), and unions them into the scrape universe via
    `union_watch_levels()` (pure; de-dupes on ticker, Focus pick's level dict wins on a
    collision). If either env var is unset, the watchlist union is skipped entirely with an
    informational print — the morning job never hard-requires watchlist config. The single
    existing scrape covers both picks and watch tickers; `build_status_rows` threads
    `ref=lvl.get("ref")` into `compute_pick_status`, so Focus levels (no `ref` key) never
    reclaim and watch levels do. `fetch_watchlist_tickers`/`post_watchlist_tick` are both
    IMPURE and NON-FATAL by design (unlike `collect_held.py`'s loud-exit fetch): any fetch/POST
    failure prints a stderr warning and returns `[]`/`None` rather than exiting, since a
    watchlist/worker hiccup must never drop the picks-only morning run. After a successful,
    non-empty `write_store()` (never on `--dry-run`), and only when `should_tick_watchlist(session)`
    says the active session is in `session_config.WATCHLIST_TICK_SESSIONS` (currently `morning`
    only — WS3b, issue #268), `main()` calls `post_watchlist_tick(worker_url, token, today_str)`
    to decrement each watch entry's TTL for the day — also non-fatal (idempotent, self-heals on a
    later run). This gate exists because `collect_morning.py` was generalized (WS3b) to also serve
    the `pre_close` session (see the module docstring); without it, a `pre_close` run would tick
    the same day's TTL a second time. The non-trading-day exit guards run before any of this, so a
    closed-market day never ticks. `_authed_request` is
    replicated verbatim from `collect_held.py` in this module rather than imported —
    `collect_held.py` imports FROM `collect_morning.py` (`CONFIG_PATH`, `_to_float`,
    `fetch_ticker_quotes`), so importing back would create a cycle.

## WS5 held-tickers feed (`collect_held.py`)

**WS5 phase 2** (`planning/trade-lifecycle-engine.md` §5/§5a/§10/§11, ADR-012; issues #312,
#297). Settled-EOD quote feed for the **held** set — the union of open/managing/closing
`positions` — as distinct from WS3's morning picks/watch feed above (different membership,
different store, see §5a "Two separate feeds"). Required reading before touching this file:
the planning doc sections cited above, plus ADR-012 §10 Phasing / §11 Decisions resolved
("Ticker-quote store = D1, append-only").

- **Reuses `collect_morning.py`'s scrape mechanism verbatim** — `fetch_ticker_quotes(page,
  tickers, config, block="held")` and `build_ticker_url(config, tickers, offset, block="held")`
  are the exact same shared functions WS3 calls with `block="morning"`; this script imports
  them rather than reimplementing scraping. `held` is a distinct block in
  `data/picks/screener_config.json` — the full 84-column scrape (empty `base_filters`,
  `t=`-filtered), not WS3's narrow 9-column block.
- **D1-write-not-git-commit, the defining difference from every other collector in this repo.**
  `collect_held.py` never touches the working tree — it POSTs to the `finviz-positions`
  Worker's authenticated `/ingest/quotes` endpoint (Bearer auth), which writes to D1's
  `ticker_quotes` table (append-only, one row per `(ticker, trade_date)` — see planning doc §5).
  There is no `write_store()` / `MORNING_STORE` analog here and nothing for `write_store()`'s
  `session_config.assert_provisional` guard to apply to. `collect_held.yml` correspondingly has
  no `git commit`/`git push` step and no `finviz-data-commit` concurrency group.
- **Two required env vars** (GitHub Actions secrets, set out of band — not touched by
  `wrangler deploy`): `POSITIONS_WORKER_URL` (base URL of the `finviz-positions` Worker) and
  `POSITIONS_INGEST_TOKEN` (Bearer token for both `GET /held-tickers` and
  `POST /ingest/quotes`). Either missing → `sys.exit(1)` loud (misconfiguration, never a silent
  no-op). 3-places documented: in-code module docstring + README § Configurable parameters +
  here.
- **Held-set source:** `GET {POSITIONS_WORKER_URL}/held-tickers` → `{"tickers": [...]}`, the
  live union of open/managing/closing positions from the Worker's own D1 `positions` table —
  never derived from `picks_latest.csv` or any repo file (§5a: "held feed never depends on the
  picks list"). An empty held set is a normal, expected `sys.exit(0)` ("nothing to fetch"), not
  an error — most days early in WS5's life will have zero open positions.
- **`build_quote_payload(quotes, trade_date, collected_at)`** is the pure, unit-tested core
  (`tests/test_collect_held.py`) — maps each scraped Finviz row to the ingest payload's typed
  fields (`prev_close`, `open`, `high`, `low`, `close`, `change_pct`, `atr`, `volume`, all via
  `collect_morning._to_float`) **plus a `raw` key carrying the entire original 84-column row
  dict verbatim** (#297 — no scraped column is ever dropped, even though only a handful feed
  typed fields today). `days_to_earnings` is left `None` in phase 2; phase 3 derives it from
  `raw["Earnings"]`.
- **Empty-scrape guard:** if the held set was non-empty but the scrape returns 0 rows (the
  Cloudflare-block signature — every page 200s with an empty table), the script refuses to POST
  and exits 1 loud, mirroring `collect_picks.py`'s empty-scrape guard in spirit (simpler here —
  there's no local file whose prior-run data could be silently evicted).
- **Non-trading-day guard** reuses `NYSE_HOLIDAYS`/`_is_trading_day` from `collect.py`, same
  as `collect_morning.py` — settled EOD feed, so a closed day exits 0 with no rollback (unlike
  `collect.py`'s `trading_date()`).
- **Scheduler:** the Cloudflare `finviz-cron-dispatcher`'s `held` job (`worker-cron/src/routing.js`
  `JOB_SCHEDULE`), 17:30 ET Mon–Fri, ungated (same shape as `collect_morning` — the held set
  comes from a live Worker query, nothing to dependency-gate on). Dispatches
  `.github/workflows/collect_held.yml`. See root `CLAUDE.md` § Automation.
- **`--dry-run`:** scrapes + maps + prints row counts, skips the POST.
- **`--advisory` (WS5-8):** runs the same scrape as a 15:40 ET pre-close advisory read instead
  of the 17:30 ET settled feed. Same held-set fetch, same scrape, same `build_quote_payload`,
  but `post_quotes()` targets `POST /positions/preclose-advisory` (via an optional `path=` arg,
  default `/ingest/quotes`) instead of `/ingest/quotes`, and `main()` skips `trigger_advance()`
  entirely — `--advisory` implies no `/advance` call, since the advisory endpoint computes its
  own read and there is nothing to sweep. The advisory endpoint writes NOTHING to D1's
  `positions`/`ticker_quotes` tables (the entire point — a provisional bar must never land in
  the same store the 17:30 settled sweep reads, or it would corrupt that sweep). Scheduler: the
  `held_preclose` job (`worker-cron/src/routing.js` `JOB_SCHEDULE`), 15:40 ET Mon–Fri, ungated,
  dispatching `.github/workflows/collect_held_preclose.yml`. See root `CLAUDE.md` § Automation.

## Evidence pack — builder / registry / validator (`scripts/evidence_pack.py`)

**AI-NEXT-P0a.** Tier A source of truth for the evidence-pack contract. Required reading before
touching it: `planning/ai-evidence-pack-schema.md` (the contract; §2 shape, §3 validation) and
`planning/ai-next-user-stories.md` § US-P0a (acceptance criteria). Pure functions — no I/O outside
`--emit-schema`, no network, no API client — so every rule is unit-testable
(`tests/test_evidence_pack.py`, 46 tests).

| Piece | Role |
|---|---|
| `FIELD_REGISTRY` | surface → field id → `{u: unit, l: label}`. **Emitting an unregistered id raises `UnregisteredFieldError`** — hard error by owner decision (schema §6.1), never a warning. |
| `UNITS` / `DIGIT_LEXICON` / `SURFACE_KINDS` | The shared vocabulary: unit ids, the digit-bearing app words rule 3 strips (`20MA`, `52W`, `10:05`…), and per-surface statement kinds + caps + the mandatory-`catch` flag. |
| `build_morning_card(row, prior_row, group_row, context)` | One pack per (session, ticker) row from `data/picks/sessions/{morning,pre_close}.csv`. |
| `build_morning_triage(session_rows, prior_rows, context)` | One pack per session; every cross-row number (status counts, changed count, median extensions) computed **here**, never by the model. |
| `canonical()` / `pack_hash()` | Sorted-key, 4-dp-rounded byte serialization of `fields`+`context`+`notes` (excludes `meta`, so the hash is stable across runs and usable as a Tier B cache key). |
| `prompt_parts(pack)` | `(stable_prefix, volatile_tail)` — `context` first so the ~21 KB shared bulk is a byte-identical prefix across a run's calls, which is what makes Vertex prompt caching bite (US-P2a AC4). |
| `validate(response, pack)` | The four §3.1 rules, per-surface caps (first-wins), unknown-kind drop, and the confidence downgrade. Returns kept statements + `rejections` (Tier-2 capture shape) + `card_dropped`. |
| `validate_with_retry(response, pack, retry)` | Retry **once** with the error list, never twice (§3.2). |
| `--emit-schema` / `--check-schema` | Writes / verifies `data/ai/pack_schema.json`. Committed-equals-generated is test-enforced, same anti-drift pattern as `delta_config.delta_columns()`. |

**Three traps the Morning store sets — all found the hard way on 2026-09-06, all corrected in
schema §2.4:**

1. **`SMA20` / `SMA50` / `52W High` are Finviz percent *strings*** (`"3.05%"`), not prices — they
   are the %-distance from the *live* price. So `row.sma20_dist` is the column, not a derivation.
   Only `sma50_ext_atr` / `sma20_ext_atr` are derived, via the PWA's reconstruction
   `ma$ = price / (1 + pct/100)` then `(price − ma$) / ATR`. **Parity-critical** — the counterpart
   is `deriveRiskMetrics()` in `docs/index.html` (~line 4603); if they diverge the AI prints
   "4.0 ATR" beside a chip reading "3.9".
2. **There are two ATRs per row and they disagree on 224 of 234 rows.** Lowercase `atr` is the
   status engine's quote-block scrape; capital `ATR` is the Finviz screener block. MA-extension
   uses **capital** `ATR` (chip parity); stop/trigger geometry (`stop_gap_atr`, `range_atr`) uses
   **lowercase** `atr` (the ATR the engine planned the stop with). Same for `price`/`Price`, which
   happen to agree exactly — do not assume the ATRs do.
3. **Coverage cliff.** `RSI`/`Volatility`/`Rel Volume`/`52W High` exist only from **2026-09-01**;
   `Price`/`SMA20`/`SMA50`/`ATR` only from **2026-09-03**. The builder *omits* these fields when
   the block is absent and adds a `notes` caveat. **Omitted ≠ null**: omitted means "never
   collected for this date", null means "collected and empty" — the model is prompted on the
   difference, so do not "helpfully" emit them as null.

Also note `group` is null on exactly the watchlist rows (they are not screened picks and carry no
industry group), so every `group.*` field is null there and §3.3 forces those statements to `low`
confidence. Expected, not a data bug.

## Structured-output spike (`scripts/spike_structured_output.py`)

**AI-NEXT-P0c.** Runs real `morning_card` packs against `gemini-3.5-flash` with `response_schema`
set, through the P0a validator with retry-once, and reports the drop rate that **selects the
renderer design** (schema §3.2: ≤5% batched slot filling · 5–15% per-row slot filling · >15%
renderer-owned templates). **There is no cancel branch** — all three outcomes ship a cited,
AI-selected read; the third just moves sentence wording from the model to the app.

- **Cannot run from a Claude Code cloud session** (no Vertex creds). Local or GitHub Actions.
  Auth ladder matches `generate_ai.py`: Vertex express > Vertex ADC > AI Studio.
- **`--dry-run` runs anywhere** — builds the corpus and prints a sample prompt, no API call. Use it
  before spending quota; it caught two real bugs in this script on the day it was written.
- **Cohort split (owner, 2026-09-06):** full history back to 2026-08-10, drop rate reported
  separately for `full` rows (2026-09-03+, the production-shaped pack — **the cohort the thresholds
  are read against**) and `thin` rows (setup block absent, which measures null/omission handling).
- Corpus scope mirrors production (US-P2a AC2): actionable status **or** status changed vs the
  prior read. Seeded, so a re-run measures the same sample.
- Writes per-call JSON + a paste-ready markdown table into
  `knowledge/investigations/ai-next-structured-output-spike.{json,md}`.
- **Known gap:** measures per-row only; batched (5/10 rows per call) is US-P0c AC3 and is tracked
  as `AI-NEXT-P0c-BATCH` in `.session/SPRINT.md`, deliberately deferred until the per-row numbers
  show whether batching is even needed.

## AI capture constants (`scripts/generate_ai.py`)

> Added in Phase 1 of the AI capture plan (ADR-006). Document changes to these in all three
> places per the configurable-constants rule in root `CLAUDE.md` § Code quality standards.

| Constant | Default | Controls |
|----------|---------|---------|
| `CAPTURE_DIR` | `data/ai/debug/` | Where Tier-2 debug captures are written (one file per date, committed, rolling window) |
| `PROVENANCE_DIR` | `data/ai/provenance/` | Where Tier-1 provenance files are written (one per date, committed permanently, user-facing) |
| `CAPTURE_RETENTION_DAYS` | `30` | Number of Tier-2 debug files kept in HEAD; older files are pruned from HEAD on each run but stay recoverable in git history. ~1 MB total at 30 days. |
| `AI_CAPTURE` env / `--capture` flag | off (on in CI) | Controls whether Tier-2 debug file is written. Set `AI_CAPTURE=1` or pass `--capture` to enable locally. Always enabled in `generate_ai.yml`. |
| `GOOGLE_API_KEY` | (set in env) | Vertex express key — sidesteps ADC and AI Studio 429s. Takes priority over Vertex ADC (`GOOGLE_CLOUD_PROJECT`) when `GOOGLE_GENAI_USE_VERTEXAI=true`. Sets `_backend="vertex_express"`. |
| `EXCLUDED_CAPTURES` (`eval_ai.py`) | `{"2026-10-26"}` | Dates skipped by `eval_ai.py --all` (the CI guard step). Explicit `--date`/path still checks. Owner-approved 2026-11-04: 10-26 `rotation_phase` named 'Industrials' absent from input_blocks. |

**Auth priority:** `GOOGLE_API_KEY` (Vertex express) > `GOOGLE_CLOUD_PROJECT` (Vertex ADC) > `GEMINI_API_KEY` (AI Studio).

**Preview mode (no creds needed):**
```bash
python scripts/generate_ai.py --preview [--task note] [--group sector] [--json]
```
Builds prompts from existing CSVs and writes Tier-1 provenance — no API call, no credentials required. Add `--date YYYY-MM-DD` to use a specific date (defaults to latest snapshot date).

## AI spend controls (`scripts/generate_ai.py` + `scripts/ai_cost.py`)

> Added 2026-09-10 (AI-WALLET) to protect the shared monthly Gemini credit once the
> $300 free-trial credits lapse. Document constant changes in all three places per the
> configurable-constants rule in root `CLAUDE.md`.

Measured baseline before this work (29 clean runs of Tier-2 captures): **~11 calls/run ×
3 runs/day**, ~7k prompt + ~2.6k visible-output + **~21k billed _thinking_ tokens/run**.
Thinking bills at the output rate, so it was ~85% of the bill — on `gemini-3.5-flash`
(~$9/1M output) that's **~$14–17/mo**, which alone exceeds the shared $10 credit.

| Constant | Default | Controls |
|----------|---------|---------|
| `GEMINI_MODEL` | `gemini-3.8-flash` | Switched 3.5→3.8 (durably cheaper output; much cheaper during the intro window through 2026-12-31). Same `thinking_level` API; we never set the `minimal` level 3.8 dropped. |
| `THINKING_LEVEL` | `"low"` | **The cost lever.** Reasoning effort (`low`/`medium`/`high`/`None`). MEDIUM = model default = the ~21k thinking tokens above. Applied to every call in `_build_call_config`; a `TASK_SPEC`'s `generation_config` may override `thinking_level`. Built defensively: an SDK that rejects the level degrades to the model default (warn, not outage). |
| `DEFAULT_MAX_OUTPUT_TOKENS` | `2048` | Anti-truncation ceiling on *visible* output, every call. NOT a cost lever (thinking is governed by `THINKING_LEVEL`). Generous on purpose — too low with thinking on can exhaust the budget before any visible text (empty-response error path). |
| `MAX_API_CALLS_PER_RUN` | `25` | Runaway/loop guard. Expected 10/run (11 with a brief retry); exceeding it raises `RunawayGuardError` → run aborts loud (exit 1), partial output saved. |
| `AI_DISABLED` (env) | unset | Kill switch — `1`/`true` exits 0 before any backend setup. The documented "stop spending now" toggle; checked after `--preview`, before the new-delta/dedupe gates. |
| `SPEND_SOFT_BUDGET_USD` | `10.0` | Display-only; the **shared** Gemini credit (other projects draw on it). A ceiling, not a target. Nothing enforces it. |
| `data/ai/spend.json` (`SPEND_SUMMARY_NAME`) | `spend.json` | Month-to-date actual cost, rebuilt each run from `ai_run_log.jsonl`'s per-run `cost_usd`. Written DATA_DIR-relative (honors the monkeypatch tests use for the run log). The PWA AI tab reads it. |

**`scripts/ai_cost.py`** is the reusable meter (shared with the AI-NEXT workstream — one
ledger, one accountant): `price_for(model, on_date)` (date-aware — encodes the 2027-01-01
intro→standard price cliff), `billed_tokens(usage)` (thinking counts as output),
`cost_of_usage(model, usage, on_date)`, `sum_usage(usages)`. Tested in `tests/test_ai_cost.py`.
Update `PRICING` when Google changes published rates (Vertex AI rates for the backend we use).

**Usage capture:** `_extract_usage()` surfaces `thoughts_tokens` + `cached_tokens` + the
full `usage_metadata.model_dump()` (real field names, nothing dropped — the field name was
confirmed by introspecting the installed `google-genai`, not from docs). `_write_run_artifacts`
records summed tokens + `cost_usd` per run.

**Dedupe:** `_compute_input_signature(date)` hashes every task's input blocks; `main()` stamps
it on the output and skips a re-trigger whose inputs match the committed, complete output for
that date (kills the EOD backstop's redundant 3rd run; also covers non-trading-day re-fires).
`--force-ai` bypasses. No separate trading-day guard — it would be unreachable (the run date is
the snapshot date, always a trading day).

## AI daily brief + answer checks (`scripts/ai_brief.py`, AI-BRIEF 2026-12-14)

The first `TASK_SPECS` entry, `brief` (industry only, stored as `industries.brief`), writes
five labelled bullets — **Tape, Participation, Leadership, Picks, Watch** — for a long-only
momentum swing trader. Before it the AI saw only group metrics; it now also gets what the
app's Today / Strength / vs Mkt / Picks tabs show:

- **Tape:** `tape_series()` is a port of the PWA's `computeTapeSeries()` (constants
  `TAPE_*` must equal the PWA's; `tests/test_ai_brief.py` runs both on the real benchmark
  file and compares), plus SPY/QQQ rows (`BRIEF_INDEX_TICKERS`).
- **Participation:** member-weighted % above 21EMA/10SMA from `breadth_recent.json`
  (port of `computeParticipationTotals()`), now vs `BRIEF_PART_CHANGE_SESSIONS` earlier.
- **Leadership:** Rotation top `BRIEF_ROTATION_N` by `regime_short_long` (= the picks
  rotation bucket) and sustained leaders top `BRIEF_LEADERS_N`, each with sector and
  pick count.
- **Picks:** Focus view via `replay_picks.replay(picks_date, "focus", as_of=run date)`
  (same call as `collect_morning`), clusters by group, top `BRIEF_FOCUS_TOP_N`; Watch facts
  (earnings ≤ `BRIEF_EARNINGS_DAYS`, > `BRIEF_EXTENDED_ATR` ATR above the 50MA) from the
  top `BRIEF_FOCUS_SCAN_N`. Earnings / 52W High come from the picks rows (replay returns
  only score columns). A NOTE line says when the picks date differs from the snapshot date.

**Checks (every field, every run):** `ai_brief.figure_check(answer, prompt)` →
`{figures, unmatched}` stored under `<group>.checks.<field>` and shown on the AI tab as a
chip. Figures match at printed precision, sign ignored; "S&P 500" is not a figure. The
brief's spec also has `check=ai_brief.brief_problems` (5 labelled bullets, figures in the
data, no advice words — `advice_phrases`): a failing answer is retried **once** with the
problems listed and the answer with fewer problems is kept.

**Per-field reuse:** each field stores `signatures.<field>` = sha256[:16] of its prompt.
A rerun for the same date reuses any field whose prompt is unchanged (no API call; the
Tier-2 capture is copied with `reused: true`). So the extra run that `generate_ai.yml` now
gets after **Daily Picks Scrape** (picks land after the EOD AI run) regenerates only
`brief`, about $0.001. Resumed (kept) fields now keep their provenance/capture — before,
a resumed run overwrote provenance with only the new fields.

Tests: `tests/test_ai_brief.py`, `tests/test_generate_ai.py` (reuse, retry, checks),
`tests/test_prompt_snapshots.py` (golden `brief_industry.txt`, reads the frozen
`tests/fixtures/ai/brief_data/` and stubs the Focus replay so it never drifts).

## Playwright scraping dev workflow

We can write, iterate, and debug `collect.py` scraping logic (selectors, parsing, retry
behavior) against non-Cloudflare URLs without needing a local machine or burning GitHub
Actions runs. Only the final Finviz target requires GitHub Actions due to Cloudflare. Before
running Playwright in a Claude Code cloud session, read
`knowledge/investigations/playwright-cloud-session-testing.md` for cloud-specific gotchas.

Do **not** add `playwright install chromium` to the default setup (`requirements.txt`). It's
175MB and only needed for testing/dev tasks. Install it in-session when the task calls for it:
```bash
pip install playwright
python3 -m playwright install chromium --with-deps
```
There is no need for a conditional or auto-detection — just run it when you need it.

## Yahoo split clean-up (SPLIT-ADJ, 2026-12-15; replaced PRICE-BREAK-PY)

`scripts/yahoo_splits.py` is the one cleaner for Yahoo chart payloads. Every chart URL adds
`events=split` (`with_split_events`). `clean_chart(payload, trim=True)` → `(payload, info)`:
(1) splits Yahoo lists but left unadjusted are applied (prices before ÷ factor, volume × factor;
`SPLIT_MATCH_MARGIN`, `SPLIT_MIN_FACTOR`), history kept; (2) with `trim`, the history starts at
the newest > `PRICE_BREAK_RATIO` jump that has no listed split and no real volume behind it
(`break_is_real`: share and dollar volume ≥ `BREAK_REAL_VOLUME_X` × prior `BREAK_VOLUME_LOOKBACK`
median, < `BREAK_STALE_SHARE` zero-volume days). Used by: `price_history` parsers (close_spark,
ATRP with a `[warn]` per fix, 21EMA), `theme_radar.bars_from_chart` (so `basket_etfs` too; logs
`[split]` lines), and with `trim=False` (splits only) `archive_bars`, `bars_scoreboard`,
`analyze_r_expectancy`. Not covered: `theme_breadth` (Yahoo spark has no split events or volume;
tracked as SPLIT-ADJ-BREADTH). Measured over 2,584 tickers × 2y:
`knowledge/investigations/yahoo-unadjusted-splits-2026-12-15.md`. JS twin: `worker/src/index.js`
`splitAdjustChart` (step 1) + `docs/index.html` `barsAfterBreak` (step 2). Tests:
`tests/test_yahoo_splits.py` (real trimmed payloads in `tests/fixtures/yahoo_splits/`).

## RMVP pivots per pick (RMVP-PICKS, 2026-12-16)

`fetch_price_reads(..., rmvp=dict)` fills `{ticker: rmvp_read(bars, date) or None}` from the same
payload as close_spark/ATRP (out-parameter, so the 2-tuple return is unchanged; its own try so an
RMVP error never blanks the other two). `rmvp_read` = `rmvp.rmvp_levels` (owner's locked spec)
filtered to live levels, rounded; None when the last bar isn't the picks date. `collect_picks.main()`
writes DERIVED `data/picks/rmvp_latest.json` (`write_rmvp_json`, `RMVP_JSON_NAME`; `[]` kept, None
dropped). Freshness store `rmvp`. Checked 2026-12-16: on 6 tickers the levels equal the Lookup
chart's (worker bars + JS `rmvpLevels`). Tests: `tests/test_rmvp_picks.py`.

**Null last close (LAST-CLOSE-PY):** Yahoo leaves the final daily bar's close null after the close
and still at 06:00 ET the next day. `yahoo_splits.clean_chart` step 0 (`last_bar_close`) fills it from
`meta.regularMarketPrice` (same exchange date, inside high/low ± `LAST_CLOSE_TOLERANCE`, daily only),
so every Python reader keeps that session. Before it the radar's thin-last-session drop
(`MIN_SESSION_PRICED_SHARE`) left `radar_recent.json` on 12/14 while groups were on 12/15.

## Trend / U&R facts per pick + market state (TREND-PICKS, MARKET-STATE, 2026-12-17)

Both are DERIVED JSON under `data/picks/` (no CSV column), facts only in the PWA.
- `fetch_price_reads(..., trend=dict)` fills `{ticker: trend_read(bars, date) or None}` (own try, same
  out-param pattern as `rmvp`). `trend_read`: `e9`/`e21` (EMA 9/21, `TREND_EMA_FAST/SLOW`, seeded with the
  first close), `e9_up`/`e21_up` (above the value `TREND_RISING_LOOKBACK` 5 sessions earlier), Wilder `atr`,
  `low`, `close`, `prior_low`, `uar_pdl` (last low < prior low and last close > prior low), `stop_atr` =
  (close − low)/ATR. None when stale or < `TREND_MIN_BARS` 63. `collect_picks.main()` writes
  `trend_latest.json` (`write_trend_json`, `TREND_JSON_NAME`). Freshness store `trend`. Tests `tests/test_trend_read.py`.
  **TOP-RS-CHIP-FACTS (2026-12-17):** the same file also carries per ticker `rs` (`radar_rs_by_ticker(load_radar())`, the radar's `rs` field, int or null) and `dvol20_m` (`dvol20_m(payload, date)`, filled through `fetch_price_reads(..., dvol=dict)`; mean close × volume of the last `DVOL_SESSIONS` 20 bars in $M, null under `DVOL_MIN_BARS` 15), merged by `merge_rs_dvol` (a ticker with no trend read but a known rs/dvol still gets an entry without the EMA keys), and top-level `rs_date` = the radar's last date. Tests `tests/test_rs_dvol_facts.py`.
- `scripts/market_state.py` (own step in `collect_picks.yml`, `continue-on-error`, only after the picks step
  succeeded) → `market_state.json`: per SPY/QQQ the uptrend booleans (close > EMA21, EMA21 rising, EMA21 >
  SMA50, SMA50 rising) and the follow-through-day state machine (`ftd_state`, `FTD_*`; definition in the module
  docstring and README). Freshness store `market_state`. Tests `tests/test_market_state.py`.

**TOP-RS-SCORE / MARKET-REMINDERS (2026-12-17):** `trend_read` also returns the Top RS six-point checklist's facts
(`adr20_pct`, `ext21_atr`, `ext9_atr`, `stop_pct`, `uar_e9/e10/e21/s50`, `uar_any`, `peak21_atr20`, `first21`; a
U&R of a line = last low < the prior bar's line value and last close > it; constants `TREND_EMA_10`, `TREND_SMA_LEN`,
`TREND_ADR_BARS`, `TREND_PEAK_BARS`, `TREND_FIRST_PEAK_ATR`), and `trend_latest.json` gains `top_rs_days20` per Top RS
ticker (`collect_picks.top_rs_days_in_window`, history read only via `picks_store`; `TOP_RS_STALE_WINDOW` 20).
TOP-RS-TIEBREAKS (round 4): every ticker also gets `tts` (radar trend-template streak, 0 = template computed but not passing all 8,
null = no template read; `price_history.template_streak_by_ticker`) for the PWA's tiebreak facts (`TOP_RS_TB_*`, docs/CLAUDE.md).
`market_state.json` gains per index `above_sma50`/`sma50` and `webster` {state up/out/rally/ftd/trouble, day, ftd_date,
line = the FTD day's low, rally_low} (`webster_states`, checked bar-for-bar against `knowledge/picks-sources/lab.py`
`webster` on live SPY/QQQ 2026-12-17: identical), and a top-level `groups` {my_up, up_or_ftd, segment, webster_trouble_both}
(`groups_read`; segments are the Lab study's tape splits). TWIN-DISPLAY (2026-12-22): top-level `qqq_overbought`
(`overbought_read`, `OB_*`), the study's tested reading behind the Today billboard and Picks banner; retuning `OB_*` breaks the
match with the results the app shows. New billboard sign: `docs/CLAUDE.md` § Billboard signs. All additive; an old file without them shows nothing new in the PWA.

## ATRP regime read (ATRP-REGIME, 2026-12-04)

`collect_picks.py` now calls `price_history.fetch_price_reads()` (one Yahoo `range=1y` daily
request per ticker) instead of `fetch_close_sparks()`; the same payload yields `close_spark`
and `atrp_stats()` (ATRP = Wilder ATR(14) ÷ close × 100; `avg50`, `ratio`, `streak`,
`base_pre`). The stats go to the DERIVED `data/picks/atrp_latest.json` (overwritten each run,
committed by `collect_picks.yml`'s `git add data/picks/`), never to a CSV column. Constants
`ATRP_ATR_PERIOD` (14), `ATRP_WARMUP_BARS` (42 leading bars, ~29 ATR values), `ATRP_AVG_WINDOW` (50). The PWA shows these as
plain facts with no threshold or flag (owner directive 2026-12-05). Outcome studies (research
only, never app copy): `scripts/analyze_atrp.py` → `knowledge/atrp-regime-study-2026-12.md`,
and the sensitivity follow-up `knowledge/atrp-sensitivity-2026-12.md`.
