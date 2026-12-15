## 2026-12-11 — THEME-BREADTH-THEMES (Participation themes), rebased onto the SMA-gap fix

**Status:** PR #499 merged after rebase; safe to close.
- Rebased #499 onto #498 (10SMA gap fix). Dropped its own PART-TDZ hotfix commit: the same fix
  had already landed via #496 (release 2026.12.10.6, `tests/test_pwa_boot_order.py`).
- `theme_breadth.py`: `basket_type="theme"`, `fetch_theme_lists` (screener `f=theme_<value>`, full
  lists, no cap filter, <= `THEME_MAX_PAGES` 10 pages), `dedupe_themes` (drop names in >
  `THEME_MAX_SHARED` 3 themes, at compute time), `--types`. A run refreshes at most one member file.
- Data: `theme_members.json` seeded from `knowledge/theme-breadth/finviz_themes_2026-12-10.json`.
  Theme history in `breadth.csv` was re-backfilled (`--backfill --types theme`) with the fixed
  10SMA code, so both basket types share the same method. `breadth_recent_theme.json` added.
- PWA: Industries/Themes toggle on Strength -> Participation; broad-thrust date stays from
  industries, Themes lists `partThrustFirst(themes, date, minN)`. Fixed a tooltip that showed a
  literal `${PART_EARLY_LOOKBACK_DAYS}`. Release 2026.12.11.2, sw v131.
- **Next:** confirm the first scheduled `theme_breadth.yml` run writes theme rows (and refreshes
  theme members on the first day industries don't refresh).
