## 2026-12-23 — Charts: replay your own trades (TRADE-REPLAY)

- Status: #669 merged and live; TRADE-FILLS PR open. The owner vetted this idea and said to merge it through the process ("I've vetted your ideas here so you can merge going through the processes").
- #668 (double-tap) merged and checked live.
- Landed here: a chart on closed Positions cards (B / T / S, stop steps), ↺ Replay trade on every Positions card. PWA only; the worker already sends stop moves, trims and the exit.
- Limits: daily bars go back about a year; a trade whose prices don't fit the bars (split) isn't drawn.
- Next: "what if" on a replayed trade (move the stop, skip a trim), then CHART-SHARE (saved images; Cloudflare storage needs the owner's OK).
- Review: 8 findings, all fixed. Worth knowing: the worker's `partial_exit` is the engine's trim rule, not a sale the owner confirmed, and it stores no fill date for an exit (`pcStoryOnBars` infers the day from the prices). Follow-up: TRADE-FILLS.
- TRADE-FILLS (owner yes 2026-12-23; #670): `owner_sales` ledger events, no migration, engine untouched. Next: TRADE-STOPS (real broker stop), ENGINE-RULES study, then TRADE-WHATIF on the real sales.
- TRADE-FILLS review: 14 findings, 12 fixed. Left: market holidays aren't rejected as sale dates (the chart moves them to a session); a sale date sent while the app is live but the worker isn't yet deployed is lost (minutes, once).
- #671 merged, worker deployed, live app checked (no real sale was written). TRADE-STOPS PR open: `owner_stop` events, PWA ✎ My stop. Known limit: a stop is recorded as of now, not backdated. Next: TRADE-WHATIF, ENGINE-RULES study.
- TRADE-STOPS review: 11 findings, fixed all but two small ones: a redraw while typing drops the keyboard (same in My sales), and reopening a trade keeps its recorded stop (reopen usually undoes a mistaken close).
- #672 merged, worker deployed, live app checked (no real stop was written). TRADE-WHATIF PR open (PWA only, nothing saved). Next: ENGINE-RULES study (#670), CHART-SHARE.
- TRADE-WHATIF review: 11 findings, 10 fixed. Left: on a very short screen (568 px) the panel covers part of the chart until you scroll or close it.
