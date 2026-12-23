## 2026-12-23 — Review and merge of LAB-LIVE (PR #676, synced as #679)

Status: safe to close once #679 is merged.

What landed (on top of #676)
- Synced with default (#677 had taken the same service-worker cache number, v240).
- Lab "Right now" market text said "indexes above the 50-day". On 2026-12-22 SPY and QQQ were both under it: the study's
  test also passes on a rebound (8% drop within 60 sessions, back above a rising 21EMA). The text now says so.
- `lab_trades.payload()` dropped names bought at the last close (no result yet), so they appeared a day late. Kept now.

Checked: `lab_trades.py live` rerun on a fresh 2y download (100% of symbols) matched all 685 shared rows exactly.
"Near a gap, no test" −0.16R vs −0.01R: the average rests on a few trades (without its best 3 of 849 it is −0.24R), so a
small change in the lists could move it that much. Likely, not proven.
