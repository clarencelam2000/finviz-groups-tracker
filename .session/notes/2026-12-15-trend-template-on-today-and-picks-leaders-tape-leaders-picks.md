## 2026-12-15 — Trend template on Today and Picks (LEADERS-TAPE, LEADERS-PICKS) + radar study speed-up

**Status:** PR open (owner tier: `scripts/theme_radar.py` + `docs/`). Owner said yes to LEADERS-TAPE and LEADERS-PICKS
after #548 merged. Safe to close once it merges.

**Landed (one PR, no CSV change):**
- `radar_waves.json` now also carries `market` {tt, tt_n, nh} (summed over industries; themes overlap so never summed)
  and each industry's last-session `tt_now` [passing, with a year of prices]. Only the last session per industry: full
  series for 145 industries would have tripled the file (~54 → ~170 KB). `validate_data` checks `market` lines up with `dates`.
- Today: "Trend template" line (`renderTodayLeadersLine`): count passing, % of members read, new highs, change vs 5/10/20d,
  40-session spark (`TODAY_LEADERS_SPARK`); tap → Themes → Leaders. Nothing until a schema-4 file.
- Picks: display-only `TT n/m` chip per row (`pickIndustryTemplate`), hidden under `LEADERS_MIN_NAMES` (5) members read.
- `name_flags(C, V, template=False)`; `analyze_theme_radar.py` uses it (it never read the template; #548 made it slower).
- Release bullet folded into 2026.12.15, sw v152. Tests: `tests/test_pwa_leaders_today_picks.py` (2 Node + 2 Playwright),
  +3 in `test_theme_radar.py`, +1 in `test_validate_data.py`.

**Next:** LEADERS-LIVE (first schema-4 radar run tonight: Leaders, the Today line and Picks chips fill in; check the
thin-session warning). LEADERS-IPO stays an idea.
