# ADR-015 — Price-bar storage: fetch daily bars live, archive only intraday (30-minute, and 5-minute since 2026-12-06) bars

- **Status:** Accepted (owner green-light 2026-12-04: "Build both")
- **Sprint IDs:** BARS-P1 (21EMA reclaim), BARS-P2 (30-minute archive), BARS-P3 (scoreboard,
  not started)
- **Code:** `scripts/price_history.py` (`fetch_ema21`, `ema_last`), `scripts/collect_morning.py`
  (`attach_ema21_refs`), `scripts/archive_bars.py`, `.github/workflows/archive_bars.yml`

## Context

The owner wants an undercut-and-reclaim (U&R) of the **21-day EMA** beside the existing 50MA and
prior-low reclaims on the 10:05 and 15:30 status reads. Finviz does not publish a 21EMA (it gives
SMA20/50/200 distance, 52W high/low, ATR). The question was whether to build a full price-bar
store in the repo (a year of daily bars per ticker plus intraday bars) and how to lay it out.

Facts measured 2026-12-04:

- **Yahoo's chart API keeps daily bars for decades** (re-fetchable on demand), 1-hour bars ~730
  days, and **30-minute bars only ~60 days**. Only intraday bars are lost if nobody saves them.
- **21EMA convergence** (25 picks, truth = EMA over 2 years of bars): from the last 22 bars
  (today's 1-month pull) median error 1.0% of price, max 2.8%; 45 bars 0.11% / 0.20%; **63 bars
  (~3 months) 0.014% / 0.024%**; 126 bars ≈ 0. A year is unnecessary for a 21EMA.
- One Yahoo request returns any range at the same cost, so 6 months costs no more than 1 month.
- Gzip CSV ≈ 15 bytes per bar. Picks universe ≈ 242 tickers/day, ≈ 589 distinct over any 10
  sessions (≈ 900 over 15, ≈ 1,350 over 60) → a 30-minute archive at 15 sessions is ≈ 45 MB/year.
- Git history: append-only CSV delta-compresses well (picks.csv: 45 versions, 328 MB logical,
  12 MB packed). A compressed file **rewritten** on each append does not delta (each version costs
  its full size). **Write-once** files cost exactly their size.
- The repo is **public**: held/watch tickers (positions) must never be written to it.

## Decision

1. **No daily-bar store.** A stored copy of something Yahoo serves for decades is a cache, not an
   archive.
2. **21EMA computed live.** Each 10:05 and 15:30 run pulls ~6 months of daily closes per ticker
   (`EMA_CHART_URL`, `range=6mo&interval=1d`) and computes the 21EMA **as of yesterday's close**
   (bars dated today are excluded, so the line is fixed before the open and a reclaim is not
   partly circular). Fewer than `EMA_MIN_BARS` (63) closes → no 21EMA for that ticker that day.
   The level is appended **last** to each ticker's ordered reclaim references and uses the same
   rule as the 50MA (`compute_reclaim`): today's or the prior low below the line, price above it
   at read time. Appending last keeps every existing prior-low/50MA attribution unchanged. Watch
   tickers (scalar 50MA `ref`) are converted to the list form `[("sma50", ref), ("ema21", ema)]`;
   a ticker with no EMA is passed through untouched. No picks.csv schema change: the existing
   session-store columns `reclaim_ref` / `reclaim_ref_value` carry `ema21`.
3. **Archive 30-minute bars only**, weekly, to an **orphan branch `bars`** of this repo:
   `30m/YYYY/YYYY-Www.csv.gz`, one write-once gzip CSV per ISO week of the run date (a same-week
   re-run gets a `-2` suffix, never rewrites). Columns `ticker, ts_et, open, high, low, close,
   volume, fetched_at`; readers de-duplicate on `(ticker, ts_et)`, latest `fetched_at` wins.
   Universe: tickers in picks over the trailing **15** sessions plus SPY/QQQ/IWM (public data
   only), so every pick gets at least 2 full weeks of 30-minute bars after it was picked (owner
   call 2026-12-04, raised from 10). Each weekly run fetches `range=1mo` and appends only bars
   newer than the archive's per-ticker high-water mark, and only completed regular-session bars.
4. **First run backfills.** When the archive is empty, the run fetches everything Yahoo still
   keeps (`range=60d`; a ticker refused at 60d is retried at `59d`) for every ticker picked in
   the trailing **60** sessions (~1,350 tickers, ~16 MB once). Owner call 2026-12-04.

## Why an orphan branch

Main's checkouts (Actions and local) never download it; its pushes don't race the
`finviz-data-commit` jobs on the default branch; it uses the same `GITHUB_TOKEN`; it doesn't
trigger worker deploys or Pages. `tests.yml` ignores pushes to `bars`. The weekly GitHub
`schedule:` cron is acceptable despite its drift: a month per fetch against ~60 days of Yahoo
retention leaves ~6 weeks of slack, so a late or failed run is recovered by the next one.

## Amendment 2026-12-06 — 5-minute bars too (R-EXP-5M-ARCHIVE, owner OK)

- **Why:** the R-expectancy study (`knowledge/r-expectancy-2026-12.md`) needs 5-minute bars to
  score the undercut-and-rally cross and the 5-minute opening-range break as the owner trades
  them; 30-minute bars force a later, worse fill. Yahoo keeps 5m bars ~60 days, like 30m.
- **What:** same script and workflow, `archive_bars.py --interval 5m`, folder `5m/YYYY/YYYY-Www.csv.gz`
  on the same `bars` branch, same columns, universe (15 sessions), weekly range (1mo) and
  first-run backfill rule. Bar grid every 5 minutes, last bar 15:55 ET (`INTERVALS`).
- **Seed:** `5m/2026/YYYY-Www-seed.csv.gz` (13 files, one per ISO week of the bars, 77 MB, 5.69M
  bars, 1,260 tickers) were written once on 2026-12-06 from the study's local Yahoo cache. They
  reach back to 2026-09-11, about 4 weeks further than Yahoo still serves. Split by week because
  one file was 76 MB (GitHub warns at 50 MB).
- **Size:** ≈ 13.5 bytes per 5m bar → ≈ 4.5–6.5 MB a week at 900–1,260 tickers, ≈ 250 MB/year
  (about 6× the 30m archive). The "revisit past ~1 GB" line below (R2) is about 4 years out at
  this rate.
- **Readers must read their own folder.** `load_30m` read every `*.csv.gz` on the branch and
  would have mixed 5m bars into 30m sessions; it now takes `subdir` (fixed in the same change).
- **1-minute bars are not archived** (owner 2026-12-06: 5m is enough to trade from; 1m was a
  one-time check of the 5m fill-order assumption over the ~30 days Yahoo keeps).

## Alternatives rejected

- **One big append-only CSV** — hits GitHub's 100 MB push limit.
- **Per-ticker files** — ~1,000 files touched per commit.
- **Monthly Parquet** — rewritten daily so history bloats (~10× final size); new dependency.
- **Git LFS** — 1 GB/month bandwidth cap; raw URLs serve pointer files.
- **Cloudflare D1** — 100k writes/day on the free tier; nothing needs SQL over bars.
- **Cloudflare R2** — works and keeps the data private, but needs an R2-scoped secret (whether
  the existing Cloudflare token has R2 permission was not verified) and makes the data invisible
  in git. Revisit if the archive grows past ~1 GB.
- **A year of daily closes for the 21EMA** — measured above: 3 months converges, 6 months is the
  safe default.

## Consequences and risks

- **Yahoo is an unofficial endpoint.** If it blocks or changes, the 21EMA reference silently
  drops out (never fatal, same contract as `close_spark`) and the archive misses weeks while it
  is down (the workflow opens an alert issue on failure).
- **Basis:** Yahoo closes are split-adjusted; Finviz prices are raw. Only matters on a split day.
- **Redistribution:** publishing Yahoo bars in a public repo redistributes Yahoo data
  (`close_spark` already does this on a small scale). A private R2 bucket avoids it if that ever
  matters.
- **Cost:** ~250 extra Yahoo requests per 10:05/15:30 run (~1 min at the 0.2 s politeness delay);
  ~900 requests per weekly archive run (~5 min); ~1,350 on the first-run backfill (~10 min).

## Follow-ups

- **BARS-P3 scoreboard** (not started): grade entry types (ORB, prior-low reclaim, 21EMA U&R),
  whether 10:05 reads held into the close, and stop placement, from forward daily bars
  (re-fetched) plus this archive.
- **PICKS-SPLIT** (separate finding, needs owner approval as a ground-truth layout change):
  `data/picks/picks.csv` is ~37 MB growing ~0.40 MB/session — GitHub warns at 50 MB and rejects
  pushes over 100 MB around mid-2027.
