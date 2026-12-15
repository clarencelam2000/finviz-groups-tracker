## 2026-12-15 — Radar order: weak groups no longer on top (RADAR-ORDER)

**Status:** PR open (owner tier: `docs/`). Safe to close once it merges; then RADAR-ORDER-LIVE.

**Owner ask:** why are Semiconductors (very weak) near the top of the Themes tab, same for Insurance - Life
"in the other tab"; improve the rankings/displays there; autonomous.

**Cause:** Radar sorted by today's raw count (⚡/◆/★). On 12/14 no industry had a burst day, so the top was 1–2
names of noise and big baskets won: Semis #2 on ⚡ with 2 movers (1M −12.6%, 32/38 Lagging), Life Insurance #2
on Oliver Kell ◆ with 2 "up day" volume surges from crashed names (LNC, BHF; 14/14 Lagging). "Other tab" read
as the Kell pill (assumption).

**Landed (one PR, display only, no pipeline/CSV change):**
- `radarOrder()` + `basketReturn()`: rows show the basket's 1M return; on ⚡ ◆ ★ Leading %, groups with 1M under
  the median AND > 50% Lagging (owner's "fails both RS and trend" rule) sort after the rest under a divider;
  ties → 8+ stock groups, then better 1M; Leading % and new 1M sort put < 8-stock groups last.
  Constants `RADAR_RET_SESSIONS` 21, `RADAR_WEAK_LAG_SHARE` 0.5, `RADAR_SORT_MIN_NAMES` 8 (README, docs/CLAUDE.md, CLAUDE.md).
- Removed the stale duplicate `theme_radar.py` row in root CLAUDE.md (the newer row kept).
- Release 2026.12.15.1, sw v154. Tests: `tests/test_pwa_radar_order.py` (7 Node); `test_pwa_theme_radar.py` sort list updated.
- Checked on a locally built schema-4 radar (2,306/2,306 priced, not committed): Ranks and Leaders already
  order Semis correctly (Ranks #35 of 40 themes). Cybersecurity #1 (+27% 1M, 6 stocks) is a real 12/03 move.
- Python Playwright runs here with `PLAYWRIGHT_BROWSERS_PATH` = a dir of symlinks to `/opt/pw-browsers` plus
  `chromium_headless_shell-1259 → …-1243` (the pinned version wants 1259).

**Open:** RADAR-SURGE-TREND (◆ counts downtrend bounces; needs study rerun + owner yes).
`knowledge/investigations/radar-weak-groups-on-top-2026-12-15.md`.

**Next:** RADAR-ORDER-LIVE, LEADERS-LIVE, RADAR-SURGE-TREND (owner call).
