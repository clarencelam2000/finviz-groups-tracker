## 2026-12-15 — ETF charts: rotation map vs SPY + group-vs-its-ETFs chart (ETF-CHARTS)

**Status:** PR open (owner tier: `docs/` feature). Safe to close once it merges; then ETF-CHARTS-LIVE.

**Owner ask:** improve/extend the ETF work (BASKET-ETF, ETF-BOARD): charting, deeper ties between the industries/themes
you look at and the ETFs that map to them; autonomous, "surprise me".

**Landed (one PR, PWA only, no data or CSV change, no new fetches):**
- Group vs its ETFs chart (`overlayLines`, `etfBasketOverlay`, `overlayChartHtml`): % change over `ETF_OVERLAY_SESSIONS`
  (63) of the basket (median stock, radar `idx`), its Closest ETFs and SPY (dashed), with each line's change in the legend.
  In `basketEtfHtml` (Radar row detail, Lookup Inside) and `etfTracksHtml` (Lookup on an ETF: ETF vs its best group).
  Live check 12/14: Semis −16.6% vs SOXX −22.2%, SMH −23.5%, SPY −7.9%.
- Themes → ETFs → Show: **Rotation** (`rotationPoints`, `rotationQuad`, `rotationHtml`, pref `view`): open
  relative-rotation chart vs SPY (RS-Ratio = 100·EMA10(RS)/SMA40(RS), RS-Momentum = 100·ratio/ratio 5 back, 5 weekly tail
  points; `ROTATION`). Sectors pill = 11 SPDRs; other pills = first 12 rows in the list's sort (Climbers → 12 fastest risers).
  Quadrant list under it with "was X 20 sessions ago". Not the licensed JdK formula (said in the Guide).
- Guide `etf_rotation` + moaty-metrics sections; README + docs/CLAUDE.md constant rows; release folded into the newest
  Dec 15 entry as 2026.12.15.3 (merged two Radar bullets to stay at 6), sw v156.

**Checks:** `tests/test_pwa_etf_charts.py` (7 Node tests, incl. the ratio formula by hand); Node Playwright on a local
server with a locally built `etf_board.json`/`basket_etfs.json` (not committed): rotation 11 dots, Radar Semis chart,
Lookup SMH chart, no page errors. Data files were built locally only (a committed data file would overwrite tonight's run).

**Decisions made without the owner:** quadrant names are the standard RRG ones (Leading/Weakening/Lagging/Improving),
which reuse the words of the radar's Leading/Lagging lists (50/150 EMA); captions say "vs SPY" to keep them apart.

**Next:** ETF-CHARTS-LIVE, ETF-ROTATION-GROUPS (idea), ETF-BOARD-FEED.
