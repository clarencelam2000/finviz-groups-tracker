## 2026-12-15 — Themes → Leaders: bottom-up Minervini screen → groups (LEADERS)

**Status:** PR open (owner tier: `scripts/theme_radar.py` + `docs/`). Safe to close once it merges; then LEADERS-LIVE.

**Owner ask:** use the theme/industry → stock maps more; screeners; a bottom-up view (stocks meeting criteria → which
groups they're in, like Minervini); work autonomously, surprise with something high-confidence.

**Landed (one PR, no CSV change):**
- Radar schema 4: per stock RS rating (2·r63+r126+r189+r252, percentile vs the ~2,300 radar stocks), Minervini trend
  template 0–8 (`TT_*`), % below 52-week closing high, new-high flag; per basket per session `tt`, `tt_n`, `nh`.
  No new Yahoo calls (reuses the 2y bars), ~10 s extra compute, file 634 → ~800 KB (165 KB gzip).
- **Themes → Leaders:** screen pills (template, new high, ⚡, ★, ◆, RS ≥, off high ≤, $ vol ≥; AND), groups by passing
  count/share with ticker chips (RS, % off high), Δ + 40-session line + Rising sort for template-alone / new-highs-alone,
  Stocks mode (passers with industry + themes), market line (passing count + new highs per day). Prefs saved.
- Lookup "Radar today": the stock's RS, template N of 8, distance from the 52-week high.
- **RADAR-THIN-LAST fix:** Yahoo served 12-14 with null closes for 2,298 of 2,306 names at ~20:40 ET; the radar would have
  written a 12-14 session with every count ~0. Trailing sessions under 50% priced are now dropped.
- Study `scripts/analyze_leaders.py` → `knowledge/leaders-bottom-up-2026-12.md` (research only).
- Guide `leaders` (+ moaty-metrics), README/CLAUDE.md constants, release 2026.12.15, sw v150.
- Tests: `tests/test_pwa_leaders.py` (6 Node + 2 Playwright), `tests/test_theme_radar.py` (+7), `tests/test_analyze_leaders.py`.

**Follow-up (owner questions, same PR):**
- Radar name fields `ttm` (which of the 8 checks pass, bitmask) and `tts` (sessions in a row passing). Leaders: "What's the
  trend template?" panel with a count per check, "Trend template ≥ Any/6/7/8" and "Passing ≤ 5/10/20d" pills (replaces
  the on/off toggle; saved prefs from the first version fall back to 8 of 8), "/8" column + passing-streak in Stocks,
  amber "Nd" on chips for fresh passers. Lookup names the missed checks. sw v151, one bullet folded into 2026.12.15.
- History Dec 2022 → Dec 2026 of the market line vs SPY/QQQ/IWM (5y Yahoo fetch, today's members = survivorship):
  owner Artifact + `knowledge/leaders-bottom-up-2026-12.md` § Market line history. Tracks IWM (r 0.77) more than QQQ (0.49).

**Next:** LEADERS-LIVE (tonight's run: schema 4, Leaders fills, check for the thin-session warning), LEADERS-TAPE (owner yes),
LEADERS-PICKS, LEADERS-IPO.
