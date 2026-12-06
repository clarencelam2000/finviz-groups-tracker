# Price-bar archive (branch `bars`)

Written by `.github/workflows/archive_bars.yml` / `scripts/archive_bars.py` on the default
branch. See knowledge/decisions/ADR-015-price-bar-storage.md there.

- `30m/YYYY/YYYY-Www.csv.gz` — write-once weekly files of 30-minute regular-session bars.
- `5m/YYYY/YYYY-Www.csv.gz` — the same for 5-minute bars (since 2026-12-06). `5m/2026/*-seed.csv.gz`
  were written once from a local cache and cover 2026-09-11 → 2026-12-04, one file per ISO week of the bars.
- Columns: ticker, ts_et (bar start, America/New_York), open, high, low, close, volume, fetched_at.
- Read every file and de-duplicate on (ticker, ts_et), keeping the latest fetched_at.
- Prices are Yahoo split-adjusted as of fetched_at. Do not edit or rewrite files here.
