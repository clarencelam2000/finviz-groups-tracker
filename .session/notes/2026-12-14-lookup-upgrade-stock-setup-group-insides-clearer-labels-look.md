## 2026-12-14 — Lookup upgrade: stock setup, group insides, clearer labels (LOOKUP-SETUP / LOOKUP-INSIDE / LOOKUP-LABELS)

**Status:** PR open (owner merges). Safe to close once it merges; then do LOOKUP-SETUP-LIVE.

**Owner ask:** make Lookup better, maybe package sections from other tabs, clearer terms; work autonomously.

**Found on the live app (iPhone 13):** a ticker lookup showed only exchange + market cap for the stock itself (stock facts appeared only when it was in today's picks), then two long group cards; the Signal card says "lean on the stock's own setup" with none shown. Unlabelled/unclear rows: "Rank (wk) ▲ +12 this wk ▼36 over 50d", "Rank floor", "Raw Perf" dots, an unlabelled vs-S&P dot row, "YTD · univ". The Guide's `rank_floor` one-liner was wrong ("the lowest it has dropped to"; it is today's worst of month/quarter/half rank).

**Landed (one PR, no CSV change):**
- Worker `GET /bars?t=X` (ticker-lookup): Yahoo 1y daily OHLCV proxy (Yahoo sends no CORS header), edge Cache API 15 min (`BARS_CACHE_SECONDS`; not KV, free-plan write cap), JSON errors. `worker/test/bars.test.js`.
- PWA "This stock" card (`computeStockSetup`, pure): price/day %, 120-session sparkline with 21EMA/50MA, vs 21EMA/50MA/200MA in % and ATR (50MA ATR in the owner's ATR bands), Wilder ATR(14) + ATR %, 52W high, volume ÷ 50-day avg, 1mo/3mo return vs SPY, Stage 2, shared position chips. Checked against Finviz's SPY row for 12/11: identical to 0.01 on 20/50/200MA %, 52W high, perf month/quarter.
- "Inside <group>" card: `groupParticipation` (breadth_recent.json, member-weighted for sectors, thrust date), all-industries %, industry members (`industry_members.json`) as chips (largest first, • = today's picks, tap → Lookup, Finviz charts link); sector lists each industry's %.
- Labels + `guideInfoBtn` ⓘ on each group-card row; Signal evidence says "week rank ▲N in 5d". Guide `participation` now tagged lookup.
- Release folded into 12-14 (cap 2/date): the vs Mkt entry became `2026.12.14.4` with 3 Lookup bullets; sw `finviz-v142`.
- Tests: `test_pwa_lookup_inside.py` (8 Node), `test_pwa_lookup_setup.py` (3 Playwright), label strings updated in `test_pwa_ai_group_chips.py`, guide-link check now also reads `guideInfoBtn('id')`. Full suite 1,850 pass (Streamlit lookback test can't start here, same on base). Local smoke: all clear.
- Could not reproduce the owner's screenshot of Strength → Participation stuck on "Loading…" → SPRINT PART-STUCK.

Preview for the owner: https://claude.ai/artifact/P4yyc6MNzVx91AQSVELCt1 (source `planning/mocks/lookup-upgrade-2026-12-14/`).

**Next:** LOOKUP-SETUP-LIVE right after merge (curl `/bars?t=SPY` on the live worker; if Yahoo refuses Cloudflare, the card shows a Retry line). `node scripts/dev/pwa_smoke.js` on live (release 2026.12.14.4). LOOKUP-THEMES is an owner taste call.
