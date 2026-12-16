## 2026-12-15 — SDLC audit item 4: stale-data checks (FRESHNESS)

**Status:** PR open (owner tier: workflow + CI script). Safe to close once it merges; then watch the first
scheduled run and the first "Stale data" issue, if any.

**Landed:** `scripts/check_freshness.py` (15 stores + the `bars` archive by week; READY_BY times in ET), run from
`validate_data.yml` after every data job (now incl. Industry Breadth) and two weekday schedules. Stale → one
"Stale data YYYY-MM-DD" issue, no repeat comments, run stays green. `bars_scoreboard.py` refuses an archive missing
the last completed week (exit 3; `--allow-stale`). Evidence + replay: `knowledge/investigations/data-freshness-2026-12-15.md`.

**Found:** the Dec 13 scoreboard routine ran 6 min before the late archive landed and skipped the week silently
(cockpit still shows bars through Dec 4). SPRINT SCOREBOARD-ROUTINE-TIME: move the routine later (channel's job).

**Next:** audit item 5 (notes-file experiment).
