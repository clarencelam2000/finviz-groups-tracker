# Scheduled scan alerts (SCAN-ALERTS)

Status: **built 2026-12-17** (worker `src/scans.js` + `/scans` routes, migration 0009 (renumbered from 0008, which PR 597 took for `peak_r`),
`scripts/scan_alerts.js` after the radar step in `theme_breadth.yml`, PWA bell per saved scan,
push opens `#themes/leaders`). The owner said yes to the saved-scans migration ("Add the table", 2026-12-17);
it is applied out of band with `wrangler d1 execute` (README of worker-positions). Until the table
exists the `/scans` routes answer 500 and the bell says it couldn't save. Originally: design
2026-12-17, revised after a design review the same day. Parent work: SCREEN-EXT / SCREEN-SCANS (saved Leaders
scans on the device, Today "Your scans" line).

## What the owner gets

After the nightly radar run, one push for all alerting scans that have new names:
"Tight to 21 EMA: 3 new (ANET, CRDO, VRT) · 14 match; Stack + NR7: 1 new (TSM)". Tap opens Leaders.
No new names → no push. Facts only (names and counts), no advice.

## Why it needs a server piece

Saved scans live in the phone's localStorage. A scheduled alert has to run when the app is closed,
so the server needs its own copy of each scan and of the "names it matched last time" set.
D1 (worker-positions, already owner-authenticated, already sends Web Push) is the right store.

## Pieces

1. **D1 migration `0009_saved_scans.sql`** (worker-positions, applied out of band like 0001–0007):
   ```sql
   CREATE TABLE IF NOT EXISTS saved_scans (
     user_id        TEXT NOT NULL,
     id             TEXT NOT NULL CHECK (length(id) BETWEEN 1 AND 40),
     name           TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 32),
     scr_json       TEXT NOT NULL CHECK (length(scr_json) <= 4096), -- normalizeLeaderScr() output
     scr_key        TEXT NOT NULL,        -- leaderScrKey(scr): a change resets the baseline
     alert          INTEGER NOT NULL DEFAULT 0 CHECK (alert IN (0, 1)),
     last_date      TEXT,                 -- radar date of the last evaluation
     last_syms      TEXT,                 -- JSON array matched on last_date
     last_push_date TEXT,                 -- radar date of the last push sent
     updated_at     TEXT NOT NULL,
     deleted_at     TEXT,                 -- tombstone, so a delete on one device wins over an old copy
     PRIMARY KEY (user_id, id)
   );
   ```
   Changes from the first draft: `alert` defaults to 0 (the owner turns each scan on), length
   checks, `scr_key`, `last_push_date`, tombstones.
2. **Routes** (owner bearer, same auth as `/push/subscribe`; CORS allows PUT/DELETE):
   `GET /scans`, `PUT /scans/:id`, `DELETE /scans/:id` (sets `deleted_at`). Per-id writes merged by
   `updated_at`, not a whole-list replace, so two devices can't wipe each other. As built, the PWA
   does NOT seed its "seen" set from `last_syms`: the chip's "N new" is since you last looked on
   that device, the push's is since the last night the server evaluated (two different questions).
3. **Evaluator runs in GitHub Actions, not the worker.** The radar file is ~1.3 MB; parsing it on
   the worker risks the free plan's CPU limit. A Node step in `theme_breadth.yml` runs the PWA's own
   SCREEN core + `leaderPass` (ideally moved into a shared `docs/screen-core.js` so there is one
   copy, no port, no parity test to drift):
   - `GET /scans/defs` (ingest token) → alerting scans.
   - Evaluate each on the fresh radar file.
   - `POST /scans/results` with `{radar_date, coverage, results: [{user_id, id, scr_key, syms}]}`.
4. **Worker on `/scans/results`:** validates `radar_date` (ISO, not older than `last_date`) and
   tickers (`^[A-Z0-9.\-]{1,10}$`, ≤ 3,000 per scan); diffs against `last_syms`; compare-and-set
   `UPDATE … WHERE last_date IS ? AND scr_key = ?` and pushes only when that update changed 1 row
   (two runs on the same date can't both push). First evaluation, or a changed `scr_key` → store
   the baseline, no push. Builds the push text itself (no client text reaches the notification).
   One combined push per user, tag `finviz-scans`, so a new one replaces the last.
5. **Coverage:** if the radar run priced < ~98% of names, skip the push (still store nothing);
   names missing from the file carry forward in `last_syms` so they don't show as "new" tomorrow.
6. **Trigger:** the evaluator step runs after the radar file is committed and pushed, gated on
   `steps.radar.outcome == 'success'`. No separate cron backstop: the date guard plus "nothing new
   → no push" makes a rerun harmless, and a manual `workflow_dispatch` reruns it.
7. **PWA:** a bell toggle per saved scan (off until the owner turns it on, needs sign-in and push
   allowed); edits sync per scan.

## Decisions taken (owner said timing is ours)

- Alert time = when the radar lands (usually ~19:30–21:00 ET), not a fixed clock time. It fires on
  the evening data, so the owner sees it before the next open (HK morning when in Hong Kong).
- "New" = in today's match set and not in the set from the last radar date the server evaluated.
- Only Leaders scans alert (radar universe, one source of truth). Picks presets don't.
- One push for all scans, not one per scan (12 scans could mean 12 buzzes).

## Open, needs the owner

- ~~Yes to apply the saved-scans migration (schema above) to production D1.~~ Yes given 2026-12-17; applied to production D1
  2026-12-19 16:14 UTC (same DDL as `migrations/0009_saved_scans.sql`), schema checked against the file.

## Update 2026-12-31 (ALERTS-PAGE)

The owner couldn't tell how to turn the bell on ("I see the bell crossed out"), and asked for alerts to be on by default. A saved scan's alert now starts on, a scan the
server never saw is sent with its alert on, one he turned off stays off, and the bell reads On / Off. `PUT /scans/:id` may carry `seen {date, syms}` as the baseline, so the first evening can already push.
