## 2026-12-17 — EXT-HOURS review fixes, Yahoo guardrails, live prices on Lookup + Positions

**Status:** pushed onto PR #570 (owner asked for fixes on 570 directly). Owner merge tier (`docs/` + `worker/`). After merge: `curl "https://finviz-ticker-lookup.salmonbaby8.workers.dev/ext?t=SPY,QQQ"` and check the worker log line `/ext` shows `cache_hits` on a second call.

**Review findings (deep review 2026-12-16, all checked on live Yahoo):**
- EXT-OVERNIGHT: from 00:00 ET Yahoo reports the next day's `currentTradingPeriod` while the bars are still the last session's → every read was blank 00:00–04:00 (and very likely weekends). Fixed: periods shifted back by whole days to the last bar's day.
- EXT-CLOSE-PRINT: Yahoo emits a 16:00 bar at the closing price → "AH +0.0%" on names with no after-hours trades. Skipped when it equals the close.
- EXT-PREV (found 2026-12-17 08:47 ET): before the open `chartPreviousClose` is the close two sessions back (NVDA 119.22 vs yesterday 123.28) → premarket % was a 2-day move (+8.3% shown, real +4.8%). Uses `regularMarketPrice` when it predates the open.
- EXT-NO-BARS: no trades yet = no `timestamp` key → was "—" error; now an empty read ("no trades").
- EXT-TICK: "refreshed every few minutes" was not true (no timer). Now a 60 s visible-only tick re-runs the open tab's read (each ticker still ≥ 3 min apart).

**Guardrails (EXT-GUARD):** worker caches each SYMBOL 180 s (not the batch), so Yahoo sees a symbol at most once per 3 min per Cloudflare location whatever tabs/reloads/chunks; 429 → 5 min cooldown marker, no Yahoo calls; ≤6 fetches in flight; transient errors never cached + `no-store`; log line with cache_hits/yahoo_calls.

**New (EXT-LIVE / EXT-LOOKUP / EXT-POS):** worker returns a `reg` part (regular-session latest print vs prior close). Lookup "This stock" and each live Positions card show one line: Pre / Live / AH price, %, time; positions add R (vs entry / initial stop) and ATRs over the current stop (Finviz ATR from `last_raw`). Patched in place, never re-renders a card. Picks/Morning stay extended-hours only (Picks would be ~95 symbols live).

**Decided myself:** Morning no longer opens on Ext hours automatically in premarket (made ~40 Morning tests depend on the clock; the pill shows a green dot then, EXT-PILL-DOT); live prices only on Lookup + Positions (small symbol sets); "once every 3 minutes" read as per symbol, enforced server-side; release = one bullet folded into 2026.12.17 (newest entry, now version 2026.12.17.7; a 3rd same-day entry fails the guide test), sw v181.

**Tests:** worker vitest 90 passed; `tests/test_pwa_ext_hours.py` 8 (6 Node + 2 Playwright, new Lookup live test). Sandbox Playwright needs `PLAYWRIGHT_BROWSERS_PATH` with `-1259` → `-1243` symlinks.

**Reviewer subagent (2026-12-17) → fixed:** DST-week shift (rebuilt from regularMarketTime, EXT-DST), no fallback to yesterday in premarket, 403/999 start the cooldown, chunk 20 → 12 (Cache API calls may count toward the 50 subrequests: 62 → 38), response `no-store` (browser cache stacked staleness), client window picks the part (EXT-BOUNDARY). Not changed: a real first AH trade exactly at the close is dropped (rare).

**Next / open:** MORNING-LIVE (live prints on Morning cards between the 10:05 and 15:30 reads) — idea, owner call; early-close days (Dec 24) show nothing 13:00–16:00 (EXT-EARLY-CLOSE, SPRINT).
