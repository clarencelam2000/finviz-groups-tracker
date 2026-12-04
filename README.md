# Price-bar archive (branch `bars`)

Written by `.github/workflows/archive_bars.yml` / `scripts/archive_bars.py` on the default
branch. See knowledge/decisions/ADR-015-price-bar-storage.md there.

- `30m/YYYY/YYYY-Www.csv.gz` — write-once weekly files of 30-minute regular-session bars.
- Columns: ticker, ts_et (bar start, America/New_York), open, high, low, close, volume, fetched_at.
- Read every file and de-duplicate on (ticker, ts_et), keeping the latest fetched_at.
- Prices are Yahoo split-adjusted as of fetched_at. Do not edit or rewrite files here.
