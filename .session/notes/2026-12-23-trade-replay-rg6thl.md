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
- #673 merged and live. The owner's phone showed no What if button: an installed app is resumed, not reopened, so it kept the old version; the precache could also store the browser's 10-minute-old page. Fixed in REPLAY-ORDERS.
- **ENGINE-RULES (#670): no backtest until the owner agrees the rules** (owner, 2026-12-23: "I don't want you running the backtest before something that I am aligned with"). Probed `advance()`: the 20SMA trail is a resting stop, so a touch of last night's 20SMA sells intraday and the two-close rule rarely gets to act; a close under the 20SMA puts the stop above the price, so it sells at the next open; +1R by the high moves the stop to entry; the 50MA switch lowers the stop once.
- #674 merged and live. Its post-merge Tests run failed once on `test_confirm_exit_edited_fill_sent_as_exit_price`; the likely cause is a background file load redrawing Positions mid-typing (not reproduced in 10 parallel runs). Fixed in REPLAY-WICK with `posRedrawWhenFree`.
- REPLAY-WICK: the owner set SPY 724.34 / 716.58 on 6/26, inside that day's candle, and practice ignored it. Now bought that day. Engine rules: owner's answers are on SPRINT ENGINE-RULES; nothing in `ENGINE_CONFIG` changed yet.
