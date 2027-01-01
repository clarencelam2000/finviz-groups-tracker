# finviz-ticker-lookup (Cloudflare Worker)

Shared backend for the ticker lookup feature (TICKER-1 / Phase 2 of
`planning/PLAN_ticker_lookup.md`). Given a ticker, it returns the company's Finviz
sector/industry classification plus profile metadata, so both the PWA and the
Streamlit dashboard can join it to the performance CSVs.

```
GET /bars?t=AAPL   → { symbol, bars: { d, o, h, l, c, v }, splits, fetched_at }   (1y daily, Yahoo)
GET /bars?t=AAPL&tf=5 → { symbol, tf: '5', day, session, prev, npre, bars }   (latest session, 5-minute bars)
GET /bars?t=AAPL&tf=15 → { symbol, tf: '15', day, session, prev, bars }   (last five sessions, 15-minute bars)
GET /bars?t=AAPL&from=2024-01-02&to=2025-03-14 → same shape plus from, to   (daily bars of a past window)
GET /bars?t=AAPL&tf=w → same shape plus tf: 'w'   (5y of weekly bars)
GET /lookup?t=AAPL → { symbol, company_name, finviz_sector, finviz_industry,
                       industry_confidence, market_cap_b, exchange, image, ... }
GET /health        → { status, timestamp, kv_ok }
GET /stats         → { date, fmp_calls_today }
DELETE /cache?t=TICKER → { deleted }
OPTIONS *          → 204 + CORS headers
```

All errors return **HTTP 200** with `{ "error": "..." }` so front-ends branch on the
body, not the status code. Error codes: `ticker_not_found`, `rate_limited`,
`fmp_unavailable`, `fmp_timeout`, `internal_error`, `missing_symbol`.

---

## ⚠️ FMP endpoint note (important)

The plan originally specified `GET /api/v3/profile/{symbol}`. **That legacy endpoint
returns 401 for newer free keys** — FMP migrated to a `/stable/` API. This Worker calls
**`stable/profile?symbol={SYM}&apikey={KEY}`** with the post-migration field names
(`marketCap` raw int → `/1e9`, `exchange`, new `image` host, `isAdr`/`isFund`). Full
detail in `knowledge/fmp-api-findings.md`.

---

## Files

| Path | Purpose |
|------|---------|
| `src/index.js` | Worker handler: routing, KV cache, FMP fetch, response shaping |
| `src/taxonomy.js` | Runtime FMP→Finviz lookup (`lookupTaxonomy`, `lookupSector`, `lookupEtf`) |
| `src/taxonomy_map.json` | Generated industry/sector map. **Do not hand-edit.** |
| `src/etf_overrides.json` | Generated ETF override map. **Do not hand-edit.** |
| `scripts/build_taxonomy.js` | Regenerates both JSONs from the CSVs in one pass |
| `test/*.test.js` | Vitest unit tests (no network, no real KV) |
| `wrangler.toml` | Worker + KV binding config |

The sources of truth are both in the repo root:
- **`data/taxonomy_map.csv`** — FMP→Finviz industry/sector map (built in TICKER-0).
- **`data/etf_overrides.csv`** — curated ETF→Finviz-group map (ETF-1). Columns:
  `ticker, finviz_industry, finviz_sector, etf_name, kind, note`.
  Three `kind` values: `thematic` (exact industry+sector), `sector` (sector only, blank
  industry), `diversified` (both blank — broad market, not a single rotation group).

After editing either CSV, run `npm run build:taxonomy`.

### Build-time validation

`build_taxonomy.js` validates every non-blank `finviz_industry` / `finviz_sector`
in `etf_overrides.csv` against the canonical names from the live snapshot CSVs.
The build exits non-zero with a clear message on any unknown name:

```
ETF override validation FAILED — unknown Finviz group names:
  Row 2 (BOGUS): unknown finviz_industry "Copper Miners" — not found in data/industries/snapshots.csv
```

This prevents silent typos like "Aerospace and Defense" vs "Aerospace & Defense".

---

## Deployed instance

**Live:** `https://finviz-ticker-lookup.salmonbaby8.workers.dev` (deployed 2026-06-14).
This is the `WORKER_URL` that TICKER-2 (PWA) and TICKER-3 (Streamlit) wire into their
front-ends.

```bash
curl "https://finviz-ticker-lookup.salmonbaby8.workers.dev/health"        # {"status":"ok",...}
curl "https://finviz-ticker-lookup.salmonbaby8.workers.dev/lookup?t=AAPL" # Technology / Consumer Electronics
```

## One-time setup

You do **not** need the interactive `wrangler login` browser popup. Wrangler reads a
scoped **`CLOUDFLARE_API_TOKEN`** (plus `CLOUDFLARE_ACCOUNT_ID`) from the environment and
runs fully headless — this is how the live instance above was deployed, from a Claude Code
web session. Full writeup, including the least-privilege token scopes, is in
`knowledge/cloudflare-headless-deploy.md`.

Two ways to authenticate:

```bash
cd worker
npm install                              # dev deps (vitest, wrangler)

# Option A — headless (CI or Claude Code web): set these in the environment first
#   CLOUDFLARE_API_TOKEN  — "Edit Cloudflare Workers" template (Workers Scripts:Edit,
#                           Workers KV Storage:Edit, Account Settings:Read)
#   CLOUDFLARE_ACCOUNT_ID — from the CF dashboard sidebar
# Option B — local interactive: `npx wrangler login` (opens a browser)

# 1. Create the KV namespace; copy the printed id (already done for the live instance)
npx wrangler kv namespace create LOOKUP_CACHE
#   → put the id into wrangler.toml, replacing REPLACE_WITH_KV_NAMESPACE_ID

# 2. Store your FMP key as a Worker secret (NOT in any file)
echo "$FMP_API_KEY" | npx wrangler secret put FMP_API_KEY   # headless; or omit the pipe to be prompted
```

## Build, test, deploy

```bash
npm test                 # 50 unit tests, all offline
npm run build:taxonomy   # regenerate src/taxonomy_map.json + src/etf_overrides.json from CSVs
npm run deploy           # builds taxonomy + overrides, then `wrangler deploy`
```

After deploy, Wrangler prints your Worker URL
(`https://finviz-ticker-lookup.<your-subdomain>.workers.dev`). Verify:

```bash
curl "https://finviz-ticker-lookup.<your-subdomain>.workers.dev/health"
curl "https://finviz-ticker-lookup.<your-subdomain>.workers.dev/lookup?t=AAPL"
curl "https://finviz-ticker-lookup.<your-subdomain>.workers.dev/lookup?t=FAKEXYZ"
```

Expected: `AAPL` → `Technology` / `Consumer Electronics` (confidence 1.0); a second
`AAPL` call within 30 days returns the cached value (same `cached_at`); `FAKEXYZ` →
`{"error":"ticker_not_found"}`.

Record the Worker URL — TICKER-2 (PWA) and TICKER-3 (Streamlit) need it as their
`WORKER_URL` constant.

---

## Local development

```bash
echo "FMP_API_KEY=your-key" > .dev.vars   # gitignored; used by `wrangler dev`
npx wrangler dev
```

## Response schema (success)

```json
{
  "symbol": "AAPL",
  "company_name": "Apple Inc.",
  "description": "...",
  "image": "https://images.financialmodelingprep.com/symbol/AAPL.png",
  "exchange": "NASDAQ",
  "country": "US",
  "market_cap_b": 3200.5,
  "ceo": "Tim Cook",
  "website": "https://www.apple.com",
  "fmp_sector": "Technology",
  "fmp_industry": "Consumer Electronics",
  "finviz_sector": "Technology",
  "finviz_industry": "Consumer Electronics",
  "industry_confidence": 1.0,
  "classification_source": "fmp_taxonomy",
  "etf_kind": null,
  "is_etf": false,
  "is_adr": false,
  "is_fund": false,
  "cached_at": "2026-06-14T00:00:00.000Z",
  "error": null
}
```

`finviz_industry` is `""` (empty string, not null) when the industry isn't in the map;
in that case `finviz_sector` still resolves via the sector fallback so the sector card
renders.

### ETF classification fields

`classification_source` is either `"fmp_taxonomy"` (standard path) or `"etf_override"`
(curated override from `data/etf_overrides.csv` applied because `isEtf: true`).

`etf_kind` is one of:
- `null` — not an ETF override (standard taxonomy path or unlisted ETF)
- `"thematic"` — tracks a single Finviz industry theme (e.g. COPX→Copper, SMH→Semiconductors)
- `"sector"` — spans all industries in one sector (e.g. XLE→Energy, XLK→Technology);
  `finviz_industry` is blank, `finviz_sector` is set
- `"diversified"` — broad market ETF (e.g. SPY, QQQ); both `finviz_industry` and
  `finviz_sector` are blank; front-end shows an informational card instead

Raw `fmp_sector` and `fmp_industry` are always present regardless of override, so
callers can compare what FMP returned vs. what the override resolved to.

### Post-deploy cache bust (after first deploy with ETF override)

KV entries cached before this deploy have no `classification_source`/`etf_kind`.
Stale-cached ETF entries will show no badge until their 30-day TTL expires.
To immediately correct the seed set, bust each ETF manually:

```bash
for t in COPX ITA SMH SOXX XBI IBB GDX GDXJ URA TAN JETS XOP OIH KRE KBE XLE XLF XLI XLK XLV XLP XLY XLU XLB XLRE XLC SPY QQQ VTI DIA IWM; do
  curl -X DELETE "https://finviz-ticker-lookup.salmonbaby8.workers.dev/cache?t=$t"
done
```

---

## `GET /bars?t=TICKER` — daily bars for the Lookup setup card (LOOKUP-SETUP, 2026-12-14)

Proxies Yahoo's public chart endpoint (`range=1y&interval=1d`, no key) because Yahoo sends no
CORS header. Returns `{ symbol, bars: { d:[YYYY-MM-DD], o, h, l, c, v }, fetched_at }`, oldest
first, exchange-local dates, null-close bars dropped (`barsFromChart`) — except the last bar: after the
close Yahoo leaves today's daily close null, so `lastBarClose` fills it from `meta.regularMarketPrice` when
that is the same exchange date and inside the bar's high/low (BARS-LAST-CLOSE). Cached in the edge
Cache API for `BARS_CACHE_SECONDS` (900); not KV, whose free plan allows 1,000 writes a day.
Errors come back as HTTP 200 JSON like `/lookup`: `bad_symbol`, `ticker_not_found`,
`rate_limited`, `upstream_unavailable`, `upstream_timeout`, `no_bars`. Share classes map to
Yahoo's dash form (`BRK.B` → `BRK-B`). All math is client-side (`computeStockSetup` in
`docs/index.html`).

**Splits (SPLIT-ADJ, 2026-12-15):** the request adds `&events=split`; `splitAdjustChart` applies
any split Yahoo lists but left unadjusted (EMBJ 4:1 read $78.73 → $18.90) before `barsFromChart`,
and `splits: [{ d, ratio }]` lists what was applied (the PWA shows a grey note). Constants
`SPLIT_MATCH_MARGIN` (0.5) / `SPLIT_MIN_FACTOR` (1.2) equal `scripts/yahoo_splits.py`'s
(test-enforced). Jumps with no listed split are handled client-side (`barsAfterBreak`).

**Blank day (BARS-HOLE, 2026-12-23):** Yahoo's daily feed can blank a finished session (2026-12-22 for nearly
every US symbol). `dailyHoles` finds one from the last `HOLE_MAX_AGE_DAYS` (7) and `fillDailyHoles` rebuilds it from
15-minute bars, with the official close from the 1-day request's `chartPreviousClose` when available. The reply lists
the days in `filled`; volume is approximate. Two extra Yahoo requests, only when a day is blank; if they fail the day
is dropped as before (logged). Covers daily, weekly and past-window replies.

**Weekly (CHART-WEEKLY, 2026-12-22):** `&tf=w` pulls `WEEK_RANGE` (5y) of daily bars, fixes splits the
same way, cuts bad-data jumps on the daily bars (`barsAfterBreak`, reported as `brk`),
then `weeklyBars()` groups them Mon–Fri. Each bar is dated by its last session, so the week still
running is the last bar. The reply says `tf: 'w'`; it has its own cache entry.

**5-minute (CHART-TODAY-5M, 2026-12-22):** `&tf=5` returns the latest session (`dayBars`): `bars.d` = `YYYY-MM-DD HH:MM`
exchange time, the first `npre` bars pre-market, `prev` = prior close, after-hours left out, the last bar ending on the
official close. Before a name's first trade the answer is `no_bars`. Cached `DAY_CACHE_SECONDS` (60).

**Five days (CHART-5D, 2026-12-22):** `&tf=15` returns the last five sessions in 15-minute bars, regular hours only
(`fiveDayBars`): `day` = the newest session, `prev` = the close before the first one. Yahoo's `tradingPeriods` give each
session's hours, so a half day ends at 13:00. Splits are fixed with `splitAdjustChart`. Same 60 s cache and 429 back-off.

**A month of hours (CHART-HOURLY, 2026-12-28):** `&tf=60` returns the last `HOUR_DAYS` (21) sessions in 1-hour bars, same reply and
same function (`fiveDayBars(payload, now, HOUR_DAYS, 3600)`): bars start at 9:30, 10:30 … and the last one is half an hour.

**Past window (LAB-LIVE, 2026-12-23):** `&from=YYYY-MM-DD&to=YYYY-MM-DD` returns the daily bars of that window, both days
included (`barsWindow`; at most `WINDOW_MAX_DAYS` 800 calendar days), for the Lab tab's past-trade charts. The reply repeats
`from` / `to` so the PWA can tell it from an older worker. A window that ended more than 5 days ago is cached
`WINDOW_CACHE_SECONDS` (7 days). A bad window, or one combined with `tf`, answers `bad_window` without asking Yahoo.

> **Known gap:** whether Yahoo serves Cloudflare's egress IPs wasn't testable before deploy
> (no remote preview from a cloud session). Check after the deploy:
> `curl "https://finviz-ticker-lookup.salmonbaby8.workers.dev/bars?t=SPY" | head -c 300`.
> If it returns `rate_limited`/`upstream_unavailable`, the Lookup card shows "Price history
> didn't load" + Retry and nothing else breaks (SPRINT LOOKUP-SETUP-LIVE).

## `GET /ext?t=A,B,...` — premarket / live / after-hours reads (EXT-HOURS, 2026-12-16; EXT-GUARD, 2026-12-17)

Up to `EXT_MAX_SYMBOLS` (12) symbols per call (deduped, sorted; more → `too_many_symbols`), each
from Yahoo `range=1d&interval=5m&includePrePost=true` (`EXT_TIMEOUT_MS` 5 s each). Returns
`{ quotes: { SYM: { date, session: pre|regular|post|closed, prevClose, regClose, pre, reg, post } | { error } }, fetched_at }`;
`pre`/`reg`/`post` = `{ last, high, low, vol, time, chg }` (chg vs `prevClose` / `prevClose` / `regClose`, `vol` null since Yahoo
reports 0 on extended bars). `reg` also has `open` and `or: [high, low]` of the first 30 minutes (`OR_SECONDS`), and with `&path=1` (PICKS-LIVE)
`path: { start, h[], l[], c[] }`, the day in 5-minute steps (`PATH_STEP`; null = no trade in that step). `regClose` = `regularMarketPrice` once the session has settled, else the
last regular bar. `prevClose` = `regularMarketPrice` when that quote predates today's open (EXT-PREV:
Yahoo's `chartPreviousClose` is then two sessions back), else `chartPreviousClose`. Overnight (from
midnight ET Yahoo reports the next day's periods while the bars are the last session's) the periods
are moved back to the last bar's day (EXT-OVERNIGHT). The 16:00 closing print is not an after-hours
trade (EXT-CLOSE-PRINT). A symbol with no trades yet = empty read, not an error.

**Guardrails (EXT-GUARD):** each symbol's answer is cached on its own for `EXT_CACHE_SECONDS` (180), so
Yahoo sees at most one call per symbol per 3 minutes per Cloudflare location whatever the chunk mix,
tabs or reloads. A Yahoo 429 writes a cooldown marker: for `EXT_COOLDOWN_SECONDS` (300) no call reaches
Yahoo (`rate_limited`). At most `EXT_CONCURRENCY` (6) fetches in flight per call. Timeouts / 429 / 5xx are
never cached; 403 / 999 (Yahoo's block answers) also start the cooldown. Responses are `no-store` (the per-symbol
edge cache does the caching). Overnight shifts rebuild the day from `regularMarketTime` (EXT-DST). Each call logs `cache_hits` / `yahoo_calls`. Pure parser `extFromChart(payload, nowSec)`; tests `worker/test/ext.test.js`.

## Operational endpoints (TICKER-4 / Phase 5)

### `GET /stats` — FMP call counter

Returns today's FMP API call count and the current date. Used to monitor cache hit rates and detect when the cache is bypassed unexpectedly.

**Request:**
```bash
curl https://finviz-ticker-lookup.salmonbaby8.workers.dev/stats
```

**Response:**
```json
{
  "date": "2026-06-15",
  "fmp_calls_today": 42
}
```

**Counter details:**
- Incremented on every FMP cache-miss (not on cache hits).
- Stored in KV as `fmp_calls_YYYY-MM-DD` with a 7-day TTL (older keys auto-expire).
- Best-effort: counter failures never propagate to `/lookup` callers.

### `DELETE /cache?t=TICKER` — Manual cache bust

Manually delete a cached ticker entry to force a fresh FMP fetch on the next lookup.

**Request:**
```bash
curl -X DELETE "https://finviz-ticker-lookup.salmonbaby8.workers.dev/cache?t=AAPL"
```

**Response (success):**
```json
{
  "deleted": "AAPL"
}
```

**Response (missing ticker param):**
```json
{
  "error": "missing_symbol"
}
```

**Behavior:**
- Ticker is normalized to uppercase before deletion (e.g., `t=aapl` → deletes `AAPL`).
- Next `/lookup?t=AAPL` call will fetch fresh data from FMP and re-cache it.
- No auth needed for personal deployments; add auth middleware if exposed publicly.
