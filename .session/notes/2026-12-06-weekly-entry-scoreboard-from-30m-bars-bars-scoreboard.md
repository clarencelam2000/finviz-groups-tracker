## 2026-12-06 — Weekly entry scoreboard from 30m bars (BARS-SCOREBOARD)

**Status:** PR open for owner merge; safe to close. Research only: no repo data writes, no PWA change.

**Why:** owner picked a weekly scoreboard that reruns the 30-minute-bar entry study each week ("run autonomously, flag low-confidence calls", 2026-12-06).

**Landed (PR):** `scripts/bars_scoreboard.py` (one job: bars branch + picks history + Yahoo daily → one JSON with edge vs the 10:00 basket, fixed A–D grade, 26-run history), `tests/test_bars_scoreboard.py` (13 tests), README § Entry scoreboard, CLAUDE.md key-scripts row, `knowledge/bars-entry-study-2026-12.md` (method, rubric, departures from the draft spec, Dec 5 and Dec 6 findings), SPRINT rows BARS-SCOREBOARD and BARS-SCOREBOARD-FILLS.

**First run (bars through 2026-12-04, 29 scored days):** B for undercut & rally at the prior-day low (+0.11 ATR, 72% of days) and the new key-MA undercut & rally (+0.21, 76%). The 10:05 trigger is C under the shared stop rule (+0.56 without a stop). Written to the owner's cockpit page `scoreboard/latest` (version 2). Copy runnable from `/mnt/project-files/bars-study/scoreboard/`.

**Next:** the weekly routine is set by the channel (not this PR). It should run after `archive_bars.yml` (Saturday 14:00 UTC, drifts), so Sunday HKT, not Saturday 10 AM HKT. BARS-SCOREBOARD-FILLS (owner's own fills vs the study) stays in backlog.

**Review follow-up (same day):** Clarence's PR 471 review (4 important fill biases, 5 nits) all fixed in `STUDY_VERSION` 3, with 5 new tests; rerun gave the same grades (edges within 0.02 ATR) and replaced the Dec 6 history entry on the cockpit page (version 3). New constants `SPLIT_TOLERANCE`, `READ_PRICE_SLACK_ATR`. Weekly routine `Weekly entry scoreboard` set by the channel: Sundays 1:36 PM HKT.

**Second review pass (2026-12-07):** the v3 split fix still mixed scales when a split lands *after* the bars were archived (archived 30m bars are write-once; Yahoo daily is re-fetched every run). `STUDY_VERSION` 4 adds `bar_scale()` + `BAR_SCALE_TOLERANCE` (0.10): each day's last 30m close is compared with Yahoo's close and all daily prices (prior low/close, 21EMA, 50SMA, forward path) are rescaled to the bars. 2 new tests. The next weekly run writes a v4 history entry; no rerun was done in-session (Yahoo fetch needs the routine).
