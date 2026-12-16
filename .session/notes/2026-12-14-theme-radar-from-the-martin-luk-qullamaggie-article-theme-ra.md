## 2026-12-14 — Theme radar from the Martin Luk / Qullamaggie article (THEME-RADAR)

**Status:** PR open (owner merges). Safe to close once it merges; then do THEME-RADAR-LIVE.

**Owner ask:** read 8 screenshots of an X article on how themes unfold (Martin Luk, Qullamaggie, Minervini, Bonde, Kell), experiment, implement what's worth it autonomously, write down what was deferred.

**Landed (one PR, no CSV schema change, new DERIVED JSON only):**
- `scripts/theme_radar.py` → `data/themes/radar_recent.json` (136 industries + 40 themes, 130 sessions, 139 KB gz): per group counts of bursts ($100M+/day, +4% in 3, above 21EMA), Leading/Lagging (50 & 150 EMA), +15% in 10, 2× volume up-day surges; basket index; per-name facts today. Step in `theme_breadth.yml` (`continue-on-error`, ~1.5 min Yahoo).
- PWA Strength → Radar view (`renderRadar`, `radarFacts`, `radarWaveText`), "New burst waves" strip, sort pills, expand = chart + members by list. Lookup Inside card gets "Radar today" + the stock's own list + "Radar ›". Guide `theme_radar`. Release 2026.12.14.5, sw v143.
- Study `scripts/analyze_theme_radar.py` (+ `--picks`) → `knowledge/theme-radar-study-2026-12.md`. Headlines: 5+ volume surges beat the average group +1.1 to +1.5pp at 10 sessions in all three samples; the article's fast scan alone does not; picks whose group started a burst wave ≤5 sessions ago +2.06pp at 10 sessions (43 dates, both regimes); a stock's own burst −0.63pp.
- Tests: `test_theme_radar.py` (13), `test_analyze_theme_radar.py` (3), `test_pwa_theme_radar.py` (7, Node + Playwright).
- Owner preview: https://claude.ai/artifact/WbwPM1cuRiw5C9c3iPNbJ4 (source `planning/mocks/theme-radar-2026-12-14/`).

**Checks:** 1,817 non-browser tests pass; radar/participation/lookup/guide browser tests pass; smoke clean on all tabs. `test_functional_playwright.py::test_lookback_selectbox_options` (Streamlit) fails in this sandbox on the base commit too, not from this PR.

**Open question for owner:** default Radar sort ◆ surge instead of ⚡ burst (recommended, mild).

**Next:** THEME-RADAR-LIVE (first Actions run), THEME-RADAR-PICKS (owner yes needed), THEME-RADAR-AI, THEME-RADAR-FEED, THEME-RADAR-PIT.

**Follow-up in the same PR (owner "Sure yes", 2026-12-14):** Themes tab after Today (Radar + Participation moved off Strength; Strength keeps Sustained / All Green), intro card with trader attribution, trader pills (picking one shows only that trader's columns and sort; burst-wave strip only where ⚡ shows), saved sort/trader/sub-view (`RADAR_PREFS_KEY`), a Today "New burst waves" line (`radarNewWaves()`, nothing when none). Default sort stays ⚡ (R test ranked fresh bursts above surges). Kind toggle now reads "Industries / Finviz themes" so "Themes" isn't used twice. Tour says 11 tabs; `smoke_live.py` TABS gained `themes`. Today now lazy-loads `radar_recent.json` (~630 KB) for the line.
