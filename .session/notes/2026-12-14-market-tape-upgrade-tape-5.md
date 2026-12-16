## 2026-12-14 — Market tape upgrade (TAPE-5)

**Status:** PR open (owner merges). Safe to close once it merges.

**Owner ask:** make the Today-tab market tape better, maybe pull in sections from other tabs; work autonomously.

**Found on the live app (iPhone 13 viewport):** the tape said "Trending" in green on 12/11 while SPY was −3.2% over the window, −5.8% under its 50MA and −4.1% under its 200MA. The efficiency ratio has no sign. Of the 6 Trending days in the last 30 sessions, 5 were SPY falling.

**Landed (one PR, client-side only, no CSV change):**
- **Direction:** Trending/Drifting read "Trending down ▼" / "Drifting up ▲" (`tapeLabel()`); a line under the header gives SPY's 10-session % and how long the state has held (`tapeStreak()`: "1 session in this state (before: Choppy 3)").
- **History strip:** `computeTapeSeries()` (refactor of `computeMarketTape()`, which is now its last element; same numbers): one read per session with a point-in-time median. Last `TAPE_HISTORY_SESSIONS` (30) as coloured cells (▲/▼ on directional ones), SPY path + all-industries % above 21EMA drawn under them. Tap a cell → readout (date, state, SPY %, dir, swings, % above 21EMA), "Today →" clears.
- **Index rows:** `TAPE_INDEX_TICKERS` SPY, QQQ (IWM left out: owner "not my process"): day, week, price vs 20/50/200MA, % below 52W high, from the newest `benchmark/snapshots.csv` row (`computeIndexRows()`; parses Finviz text like "781.62-9.77%").
- **Participation (from Strength):** `computeParticipationTotals()` = member-weighted mean of `breadth_recent.json` → 31% above 21EMA, 23% above 10SMA on 12/11 (59% five sessions earlier), broad-thrust line (12/1: 18 of 46), button to Strength → Participation. Lazy-loads the file and re-renders once.
- Guide `market_tape` detail rewritten (3 bullets), moaty-metrics, README + docs/CLAUDE.md rows for the 3 constants. Release folded into 12-14 (2 entries/date cap): `2026.12.14.2`, sw `finviz-v140`.
- Tests: `tests/test_pwa_tape_history.py` (Node, 5), new Playwright test in `test_pwa_tape_chips.py`; that file now stubs `breadth_recent.json` and waits for it (the lazy re-render would otherwise overwrite injected HTML). 1806 pass; Streamlit lookback test still can't start in the sandbox (same on base).
- ID note: TAPE-2 was already taken (cutoff tuning), so this is TAPE-5. TAPE-6 opened (card length, owner taste).

Preview for the owner: https://claude.ai/artifact/RLLHgkiHYgXPn573zXrtQK (source `planning/mocks/market-tape-2026-12-14/`).

**Next:** after merge, `node scripts/dev/pwa_smoke.js` on live (release 2026.12.14.2) and look at Today on the phone.
