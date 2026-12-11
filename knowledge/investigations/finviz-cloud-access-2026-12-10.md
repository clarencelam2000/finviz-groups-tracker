# Finviz is reachable from Claude Code cloud sessions (observed 2026-12-10)

**Status:** observed on 2026-12-10 and again on 2026-12-11 (plain `curl -sL -A "Mozilla/5.0"`: `groups` 200 with `groups_table`, `screener/stocks` 200 with embedded filter JSON + rows, `stock?t=SPY` 200; old `.ashx` URLs 301 to the new paths, so use `-L`). Playwright `collect.py` was only run on 12-10. Cloudflare can change this any day; scheduled collection stays on GitHub Actions.

## What was seen

Previously (2026-06-16) Cloudflare returned HTTP 403 `cf-mitigated: challenge` to cloud IPs
(Google Cloud AS396982), so `collect.py` had to run in GitHub Actions. On 2026-12-10:

| Request | Result |
|---|---|
| `curl` `finviz.com/groups.ashx?g=industry&v=152&...` | 301 → `finviz.com/groups?...`, HTTP 200, full table, no challenge |
| `curl` `finviz.com/screener.ashx?v=111` | 301 → `finviz.com/screener/stocks?v=111`, HTTP 200 |
| `curl` `finviz.com/screener/stocks?v=111&f=theme_<x>&r=<n>` | HTTP 200, ~800 requests at 1/sec, no blocks |
| `curl` `finviz.com/quote.ashx?t=SPY` | 301 → `finviz.com/stock?t=SPY`, HTTP 200 |
| `scripts/collect.py` (Playwright, headless Chromium) | Ran end to end: 11 sectors, 144 industries, SPY/QQQ/IWM rows, no nulls |

Finviz has moved to new URL paths (`groups`, `screener/stocks`, `stock`); the old `.ashx` URLs
redirect. `collect.py` already uses `finviz.com/groups?...` and `finviz.com/stock?t=...`.

## How collect.py was run from cloud (without touching the repo's data)

```bash
pip install playwright pytz                     # session only; pip gives a newer playwright than the 1.44.0 pin
# Point the newer playwright at the pre-installed browser (revision mismatch): symlink dir
P=/tmp/pwb; mkdir -p $P; for d in /opt/pw-browsers/*; do ln -sfn $d $P/$(basename $d); done
ln -sfn /opt/pw-browsers/chromium_headless_shell-1243 $P/chromium_headless_shell-1255
ln -sfn /opt/pw-browsers/chromium-1243 $P/chromium-1255   # 1255 = what playwright 1.65.3 asked for
# Run in a throwaway copy so data/ in the repo is untouched
W=/tmp/collect_copy; mkdir -p $W; git archive HEAD scripts data | tar -x -C $W
cd $W && PLAYWRIGHT_BROWSERS_PATH=$P COLLECT_RETRY_DELAY=0 python3 scripts/collect.py
```

Revision numbers will differ in another container; read them from the error message.

## Side finding

The ETF quote pages now carry many labels `collect.py` doesn't map (Category, Sponsor, Expense,
AUM, Flows%, Return% 1Y/3Y/5Y/10Y, Total Holdings, Tags, Sector/Theme, ...). They are logged as
`[warn]` and not written, by design (§ benchmark columns in CLAUDE.md).

## What this changes (if it holds)

- Research and debugging that need live Finviz data can run in a cloud session.
- Scheduled collection should **stay on GitHub Actions** (the cron dispatcher, the git commit
  path and the backstops all live there). This finding is about access, not about moving jobs.
