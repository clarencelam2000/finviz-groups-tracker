## 2026-12-15 — Closest ETFs for every industry and Finviz theme (BASKET-ETF)

**Status:** PR open (owner tier: workflow + `docs/`). Safe to close once it merges; then BASKET-ETF-LIVE.

**Owner ask:** leverage the theme/industry → stock maps more, e.g. find ETFs per group; autonomous.

**Landed (one PR, no CSV change):**
- `scripts/basket_etfs.py`: for each radar basket, Pearson r + beta of ~150 hand-listed ETFs' daily moves vs the basket
  `idx` over 60 sessions (≥ 50 overlap, ≥ $5M/day), top 3 + SPY's r → DERIVED `data/themes/basket_etfs.json` (20 KB).
  New step in `theme_breadth.yml` after the radar (`continue-on-error`). Data-measured, not a hand map: picks
  SOXX/XSD for Semis (r .99), GDX Gold (1.0), XBI Biotech (.96), JETS Airlines (.98), BUG Cyber (.93), UFO Space (.91).
- PWA: `basketEtfFit()` (pure) shows ETFs with r ≥ `BASKET_ETF_MIN_R` 0.8 AND > SPY's r. Ranks rows "ETF X"; Radar
  detail + Lookup Inside <industry> chips (r, β, ETF 1M %; tap → Lookup). 133 of 176 baskets get one.
- Guide `basket_etfs` (+ moaty-metrics), README/CLAUDE.md constants, release 2026.12.15, sw v150.
- The committed `basket_etfs.json` was built from a local schema-3 radar run (median idx); the radar files themselves
  were NOT committed (Yahoo had no 12/14 close yet at 20:40 ET → that day read 0 bursts). Tonight's run rebuilds both.

**Checks:** `tests/test_basket_etfs.py` (3 Python + 1 Node) pass; guide/repo guards pass; Node Playwright on a
local server with live data: Ranks (35 ETF mentions), Radar block, Lookup block render, no page errors. Python
Playwright tests can't launch here (sandbox browser revision), same failure on the base commit.

**Next:** BASKET-ETF-LIVE, BASKET-ETF-PICKS, BASKET-ETF-UNIVERSE.
