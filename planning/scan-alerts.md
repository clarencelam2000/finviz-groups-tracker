# Scheduled scan alerts (SCAN-ALERTS) — design, not built

Status: design only (2026-12-17). Needs the owner's yes before the D1 migration (production write).
Parent work: SCREEN-EXT / SCREEN-SCANS (saved Leaders scans on the device, Today "Your scans" line).

## What the owner gets

After the nightly radar run, one push per saved scan that has new names:
"Tight to 21 EMA: 3 new (ANET, CRDO, VRT) · 14 match". Tap opens Leaders on that scan.
No new names → no push. Facts only (names and counts), no advice.

## Why it needs a server piece

Saved scans live in the phone's localStorage. A scheduled alert has to run when the app is closed,
so the worker needs its own copy of each scan and of the "names it matched last time" set.

## Pieces

1. **D1 migration `0008_saved_scans.sql`** (worker-positions, applied out of band like 0001–0007):
   ```sql
   CREATE TABLE IF NOT EXISTS saved_scans (
     id          TEXT NOT NULL,        -- the PWA scan id
     user_id     TEXT NOT NULL,
     name        TEXT NOT NULL,
     scr_json    TEXT NOT NULL,        -- normalizeLeaderScr() output
     alert       INTEGER NOT NULL DEFAULT 1,
     last_date   TEXT,                 -- radar date of the last evaluation
     last_syms   TEXT,                 -- JSON array matched on last_date
     updated_at  TEXT NOT NULL,
     PRIMARY KEY (user_id, id)
   );
   ```
2. **Routes** (owner bearer, same auth as `/push/subscribe`): `PUT /scans` (replace the user's list
   from the PWA when signed in), `GET /scans`.
3. **Evaluator** `worker-positions/src/scans.js`: a port of the PWA SCREEN core + `leaderPass`
   (pure; parity test against the PWA functions the way `advance.js` / RMVP have JS↔Python twins).
   Reads `radar_recent.json` from the Pages URL, evaluates each scan, diffs against `last_syms`,
   sends one push per scan with new names (`push.js`, existing VAPID secrets and subscriptions),
   stores the new `last_date` / `last_syms`. Idempotent on radar date: a second call on the same
   date sends nothing.
4. **Trigger:** `theme_breadth.yml` calls `POST /scans/run` (ingest token, the existing
   `POSITIONS_INGEST_TOKEN` secret) right after the radar step succeeds, so the alert lands as soon
   as the data does (usually ~19:30–21:00 ET). Backstop: a `worker-cron` job at 22:30 ET (inside
   `READY_THEMES` 22:00 + window) that calls the same route; the date guard makes the double call
   harmless.
5. **PWA:** a bell toggle per saved scan (on by default once signed in and push is allowed); the
   scan list syncs on change.

## Decisions taken (owner said timing is ours)

- Alert time = when the radar lands, not a fixed clock time; 22:30 ET backstop. It fires on the
  evening data, so the owner sees it before the next open (HK morning when in Hong Kong).
- "New" = in today's match set and not in the set from the last radar date the server evaluated.
  The device's "new" (last date you opened it) and the push's "new" can differ by design.
- Only Leaders scans alert (radar universe, one source of truth). Picks presets don't.

## Open, needs the owner

- Yes to apply migration 0008 to production D1.
