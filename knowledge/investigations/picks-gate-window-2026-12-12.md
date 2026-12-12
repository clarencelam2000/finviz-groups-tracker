# Picks gate window — is 120 minutes right? (issue #274, 2026-12-12)

**Answer: yes, keep `PICKS_GATE_WINDOW_MINUTES = 120`.** No code change.

## Method

`GET repos/.../actions/workflows/collect.yml/runs?event=workflow_dispatch` (all pages), kept runs
created 17:00–18:59 ET (the `collect_eod` dispatch window), and measured when each successful run
finished (`updated_at`) relative to 17:00 ET — the moment the picks gate opens.

Runs before 2026-08-07 were dropped: their `updated_at` is weeks after `created_at` (31 runs,
durations of 150k+ minutes), i.e. the record was touched later (re-run or log changes), so it is not
a finish time. They are excluded from every number below. Runs from 2026-08-07 on look sane (all ≤ 12 min long).

## Result (79 successful EOD runs, 2026-08-07 → 2026-12-11)

| | minutes after 17:00 ET |
|---|---|
| median finish | 2.0 |
| p95 finish | 5.3 |
| worst, dispatched in the 17:00–17:30 self-heal window | 11.7 (2026-10-22) |
| worst overall | 72.5 (dispatched 18:11 ET on 2026-08-07, outside the window, likely manual; the gate keys on `last_dispatch_collect_eod`, so it would not have counted) |

Run length alone: median 1.9 min, p95 2.8, max 11.7 (2026-10-22).

15 EOD runs failed in the period (e.g. 2026-11-04 → 11-12, the ETF quote-parser outage); those are
misses by design, not window-size problems — a wider window would not have rescued them.

## Reading

- Design bound: the window has to cover `collect_eod`'s own 30-minute self-heal window
  (`DISPATCH_WINDOW_MINUTES`) plus run time (max 11.7 min) — about 42 min. 120 leaves ~78 min
  over that; the typical day uses ~5 of 120 minutes.
- Shrinking it buys nothing (the gate does no I/O outside the window, and a success dispatches at
  once); widening it only delays the `miss` record. Leave as is.
- Re-check if `collect.yml` grows a slow step (e.g. a new evaluate script) — the p95 run length is
  the number to watch.
