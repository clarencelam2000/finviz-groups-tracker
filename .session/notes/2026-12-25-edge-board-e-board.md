## 2026-12-25 — Live edges in one list on Today, and their live record (EDGE-BOARD)

**Status:** PR open, owner tier (new data store, nightly step, new section).

**Landed**
- `scripts/edge_board.py` after the radar: tonight's rows, append-only `edge_signals.csv` / `edge_trades.csv`, scoreboard → `edge_board.json`. Seeded with Dec 24's real signals (42 signals, 43 rows, 39 stocks).
- `scripts/edge_board_replay.py`: the same trade function over ten years; every-signal numbers equal each study's (table in `knowledge/edge-board-2026-12.md`).
- Today → Live edges, above the market tape; checked at iPhone width on real data through a preview branch (`claude/edge-board-preview`, never to be merged; delete it with the PR).
- Two findings: industry take-off names lose on every tight-stop entry; stocks on two lists did better on leader pullbacks (first pass, sprint EDGE-OVERLAP).
- Fresh review before merge: listed names with an open trade were missing, the usual range ignored clustering, bought-out stocks never settled, copy claimed too much. All fixed in the PR.

**Checked by hand on Dec 25 (US holiday):** the cron has no holiday check, so the radar reruns on Dec 24 prices; new prices come with the Monday Dec 28 run. A manual radar run at 09:04 UTC filled the new leader cards; they render with real data.

**Next:** POSITIONS-HEALTH, then EDGE-OVERLAP.
