## 2026-12-16 — Picks + Morning upgrades (PICKS-PLUS) + evening chart candle fix (BARS-LAST-CLOSE)

**Status:** PR open (owner tier: `docs/` + `worker/`). Safe to close once it merges; then check the live Picks → Focus and Morning on a phone.

**Owner ask:** improve Picks and Morning (and package useful bits from other tabs there); autonomous; surprise with something high-confidence.

**What I saw on the live app first:** Focus listed the same stock twice when its group sat in two buckets (EMBJ, ARXS, HEI-A, GE on 12/15, same score both times). Evening charts ended a day early: Yahoo sends the day's daily bar with a null close after the close (SPY 12/15 at 22:15 ET), the worker dropped it.

**Landed (one PR, no CSV change):**
- FOCUS-DEDUP: `focusDedupe()` — one Focus row per ticker, subtitle "Group · Rotation · Emerging". Scoring per (ticker, bucket) row unchanged, so `display_methodology.json` / `replay_picks.py` parity untouched. Planning doc note added.
- PICK-LEVELS: Focus "Next-session levels" `<details>` sheet: trigger (pick-day High), stop (Low) = what `collect_morning.py` checks, risk ATR / %, close→trigger ATR, earnings days; top 10 + Show all; Copy levels (plain text). Guide `pick_levels` (+ moaty-metrics).
- MORNING-TRIG-GAP: "Vs trigger" row (ATR and %) on Triggered / Setting up / Failed breakout cards.
- MARKET-STRIP: compact Market card on Picks (All + Focus) and Morning: tape state + streak, SPY/QQQ day % and >/<20/50MA, all-industries % above 21EMA, trend-template count + new highs, ▲▼ vs 5 sessions. Morning swaps SPY/QQQ for worker `/bars` (live during the session). Side-file loads patch only the strip (a full re-render wiped an open "+ Watch" form — caught by `test_pwa_quick_watch`).
- BARS-LAST-CLOSE (worker): `lastBarClose()` fills the last bar's null close from `meta.regularMarketPrice` when it's the same exchange date and inside the bar's high/low. Python side checked: `close_spark` matched Price on 162/162 tickers, no fix needed there.
- Release 2026.12.16 (new entry; 12/15 already had 2), sw v165. README + docs/CLAUDE.md row (`PICK_LEVELS_SHOWN`).
- Tests: `tests/test_pwa_picks_plus.py` (5 Node + 1 Playwright), worker vitest +3. Full suite 2,105 passed (deselected the known sandbox-only Streamlit test). Local smoke all clear.

**Decided myself:** strip is a plain card with a small "Tape ›" link (not a whole-card button); levels sheet closed by default; no share counts in the sheet (facts only, the trade ticket already sizes).

**Next:** MORNING-LIVE (idea, ask first). Sandbox: Python Playwright needs `/opt/pw-browsers/*-1259` → `-1243` symlinks (not committed).
