# Data freshness: what went stale unnoticed, and the check that catches it (2026-12-15)

**Question (SDLC audit item 4, owner yes 2026-12-15):** the data checks test shape, not age.
Does any store go stale without an alert, and what thresholds catch that without noise?

## What happened, from git history (Nov 1 - Dec 14 2026)

When each store first held each session (commit time of the file):

| Store | Usual landing (ET, same day) | Gaps |
|---|---|---|
| sector/industry snapshots, agent feed | ~15:52 (pre-close run stamps the day) | none |
| deltas, SPY row, picks, AI | picks ~17:15, AI ~17:05 | **Nov 4 – Nov 19: 12 sessions** (ETF quote-parser outage; snapshots kept landing, so the app looked alive) |
| 10:05 status read | ~10:10 | **Nov 11 – Nov 20: 7 sessions** |
| 15:30 status read | ~15:35 | Nov 11 – Nov 20, and **Dec 2** (picks backstop ran 19 h late; PR 451) |
| breadth / radar / basket ETFs | ~17:25 (ETFs ~20:50 on day 1) | radar seed Dec 11 landed Dec 14 (new store) |
| 30m bar archive (`bars` branch, weekly) | Sat 14:00 UTC cron; fired Sat 21:49 UTC (Dec 5) and **Sun 05:34 UTC** (Dec 13) | see below |

**The weekly scoreboard skipped a week in silence.** The routine "Weekly entry scoreboard" runs
Sundays 05:36 UTC. On Dec 13 it fired at 05:36:22; the archive commit for Dec 7–11 landed at
05:42:54. The routine saw bars through Dec 4, its step "bars_through unchanged → post nothing"
read that as a quiet week, and the cockpit scoreboard still shows bars through 2026-12-04
(last written Dec 6). The Dec 20 run rescans every archived day, so the missed week comes back
then; nothing is lost, it was just a week late and nobody was told.

## The check (`scripts/check_freshness.py`)

`expected` = newest trading day ≤ today, counting today only once the store's READY_BY time
(ET) has passed. Stale = ≥ 1 session behind `expected`. Bar archive: by week, due Monday 08:00 ET.

Replayed hourly over Nov 1 – Dec 14 against the landing times above:

| Allowed lag | Alerts | False alarms |
|---|---|---|
| 0 sessions (shipped) | 4: picks + deltas Nov 4 21:30 ET, 10:05 read Nov 11 12:00, 15:30 read Nov 11 and Dec 2 16:30 | 0 |
| 1 session | same 4, each one day later; misses nothing else but the Dec 2 15:30 gap | 0 |

Replaying the script itself on old checkouts (`--root <worktree> --now <time>`) gives the same
answers (picks/deltas/AI 2 sessions behind on Nov 5 22:00 ET; 15:30 read 1 behind on Dec 2 17:00).

`bars_scoreboard.py` now refuses (exit 3, nothing written) when the archive lacks the last
completed Mon–Fri week; on the Dec 13 05:40 UTC archive it prints "the bar archive ends
2026-12-04, so the week of 2026-12-07 isn't archived yet". The routine's own "if the script
fails, post one line" step then tells the owner, instead of staying silent.

## Limits

- Six weeks of history; the theme stores have about one week. READY_BY for them is a margin
  on very few landings.
- The check's own trigger (GitHub `schedule:`) drifts hours. That delays an alert, never
  creates one. A job that runs but writes nothing is caught at the next data job or schedule.
- A store that is stale on purpose (paused job) needs its `STORES` entry changed, or it alerts daily.
- Weekends-only fallback if `collect.py` can't be imported (no playwright): a holiday would read
  as a missed session. CI installs playwright.
