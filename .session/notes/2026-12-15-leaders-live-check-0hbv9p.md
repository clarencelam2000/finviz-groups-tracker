## 2026-12-15 — LEADERS-LIVE: first live radar run with Leaders; sprint board catch-up

**Status:** safe to close once this PR (#549) merges. Nothing in the app needed a fix.

**What was checked (2026-12-15 run, checked 2026-12-16 ~01:20 UTC):**
- `theme_breadth.yml` run 49660538678 (started 22:12 UTC Dec 15): every step green. Theme radar:
  `prices: 2306 of 2306 symbols in 334s (0 not found, 0 rate limits)`, wrote `radar_recent.json`
  (817 KB). No `dropped … trailing session(s)` warning, so the RADAR-THIN-LAST guard did not fire:
  Yahoo's closes were in at 5:12 PM ET. Only noise: a pandas FutureWarning at `theme_radar.py:351`.
- `data/themes/radar_recent.json` on default: schema 4, `generated_at` 2026-12-15T22:21:23Z,
  coverage 2306/2306, last date 12/15.
- Live app (release 2026.12.15.11) in the remote browser at 500 px:
  - Themes → Leaders, by group: market line "231 pass the trend template (12% of 2,007)", ▼124 vs 5d,
    8 new highs; 72 industries listed, Biotechnology 17/39 first, Entertainment 16/25; chips show RS,
    % off high, NH, ⚡◆★ and the "Nd" new-passer tag. Stocks mode: 246 of 2,234 pass, sorted by RS.
  - Today: the LEADERS-TAPE line shows ("231 stocks pass (12%) · 8 new highs").
  - Lookup NVDA: Radar today line "RS 8 · trend template 1 of 8 (7 misses listed) · 50.2% below its
    52-week closing high"; the Semiconductors Inside card, ETFs and themes all render.
- The last live smoke check (`pwa_smoke.yml`, push run 21:54 UTC Dec 15) passed; it ran before that
  night's radar data.

**Found (not a Leaders bug): LOOKUP-NULL-CLOSE.** At 8:19 PM ET Yahoo's chart endpoint served NVDA's
12/15 daily bar with a null close (volume present; `meta.regularMarketPrice` 119.22). The worker's
`barsFromChart` drops null-close bars, so the Lookup "This stock" card read "daily bars to 12/14" at
$123.62. The label is honest; the price is one session old until Yahoo fills the bar. Logged on SPRINT
as a backlog row with a suggested fix (use `regularMarketPrice` for that last bar); a worker change, so
it waits on the owner.

**Note on the counts:** Leaders' "231" (market line, "Flip 231 charts") counts industry members only;
"246 of 2,234 pass" also counts stocks that are only in a Finviz theme. Both are right; they measure
different universes.

**Sprint board:** marked merged: THEME-RADAR / -INTRO / -TAB (#538), RADAR-YAHOO / -STALE /
-TODAY-SIZE (#540), RANK-CHART-PART (#544), LEADERS-TAPE / LEADERS-PICKS / RADAR-STUDY-FAST (#550);
LEADERS-LIVE done; LOOKUP-NULL-CLOSE added. NOTES-PER-PR, CTRL-BYTES and FRESHNESS belong to the
SDLC-audit session and were left for it.

**Next:** owner merges #549; owner's call on LOOKUP-NULL-CLOSE.
