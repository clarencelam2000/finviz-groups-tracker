## 2026-12-31 — Alerts: one page, on by default, and a push when the market read switches

**Status:** PR #789, ready, waits for the owner's merge. #783 merged first (owner yes); its worker deploy succeeded, so the 9:20 / 9:35 gap pushes and the evening signal push are live.

- Owner couldn't tell how to turn on a Leaders scan's alert: an 11 px crossed-out bell at 40% opacity next to ✕. It worked, but read as disabled. Now "🔔 On / Off", 44 px.
- Checked against live D1 and run logs: exits (last push Dec 28), pre-close, watchlist levels (12 stocks on Dec 31) work. Scans: the server held none until the gap bell was tapped on Dec 31, so that push has never been due. Trim and earnings: no held stock has met either yet.
- Real faults fixed: two exits in one run shared one tag, so the second replaced the first; a dropped sign-up still showed "on"; the first evening after a bell went on never pushed.
- MARKET-PUSH: the Nasdaq's second close in or out of the 4–15% zone. One close would have fired 41 times in 2026, two 23; about 12 a year since 2018.
- Header bell makes the date line wrap a little narrower; checked at 390 px.
- Known: a device where alerts were turned off before this release is signed up again once (old and dropped sign-ups look alike). A zone switch whose post fails isn't retried the next evening.
- **Next:** ALERTS-LIVE, GAP-PUSH-LIVE, ZONE-WIDE.
