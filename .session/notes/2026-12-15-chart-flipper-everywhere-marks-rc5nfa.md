## 2026-12-15 — Chart flipper on every list + ★ marks shortlist (CHART-FLIP-MORE)

**Status:** PR open (docs/ change → owner tier). Safe to close once it merges; then CHART-FLIP-LIVE.

**Owner ask:** build on the Picks chart flipper (#559); other tabs too; work autonomously; surprise with something high-confidence.

**Landed (PWA only, no data/CSV/worker change):**
- Flipper is now a deck registry: `chartFlipRegister(deckId, items, label)` / `chartFlipDeckButton()`; `__openChartFlip(deckId, i)`.
  Items `{ticker, r?, score?, company?, group?, sub?, facts?, badge?, levels?}` (`r` = picks row fills the rest, as before).
- New decks: Morning (`morningFlipItem`: status pill, Focus, ATR from LoD, rel vol, cards' order incl. Rel-volume Global),
  watchlist (`watchFlipItem`: your above/below level drawn), Positions (`posFlipItem`: entry + stop lines, R, P&L, open risk),
  Themes → Leaders (Stocks: RS order; By group: each group's passing stocks), open Radar row (`radarFlipOrder`: Leading →
  Mediocre → Lagging, $ vol), Lookup "Largest stocks" of an industry and a theme lookup. Non-picks stocks show radar facts
  (`chartFlipRadarFacts`: RS, TT /8 + fresh Nd, off high, Leading/Lagging, $/day, ⚡◆★).
- Picks flips also show the industry's ⚡ wave and TT n/m (same display chips as the row).
- **Surprise: ★ Mark** (button or M) → a day shortlist in localStorage (`CHART_FLIP_MARKS_KEY`, ET date, empty next day).
  Counter / G / "Done ▦" at the end → grid of the list (jump; marked names on top: Flip marked, Finviz charts, Copy, Clear).
  Picks shows "▶ ★ N marked" = everything marked today from any list.
- Release folded into 2026.12.15.9 (Dec 15 already has 2 entries; merged the two ETFs → Rotation bullets to stay at 6), sw v162.
  README + docs/CLAUDE.md rows. Tests: `tests/test_pwa_card_chart.py` (+5 Node, Picks flip test marks/grids/flips marked,
  Positions flip draws entry/stop).

**Checked live data locally (iPhone 13 viewport):** Picks 93, Morning 58 (pre-close read), Leaders 264/278, Radar Biotech 39,
Lookup Semiconductors 40, theme 39 — no page errors; `pwa_smoke.js` all clear; full pytest 2046 passed (Streamlit tests
need streamlit, not installed here).

**Decided myself:** marks are per ET day, not per list (a shortlist, not a portfolio); no "+ Watch all marked" (writes to
the worker in a loop; one tap each is already there); deck ids per Radar row so two open rows don't share one.

**Next:** CHART-FLIP-LIVE, CHART-FLIP-NOTE (idea).
Sandbox: Python Playwright needs `/opt/pw-browsers/chromium-1259` → `chromium-1243` (and headless_shell) symlinks (not committed).
