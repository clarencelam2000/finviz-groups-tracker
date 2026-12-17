-- SCAN-ALERTS (planning/scan-alerts.md): the server's copy of each saved Leaders scan, so a
-- scheduled check can run while the app is closed and push the names that are new since the last
-- radar date. Owner yes 2026-12-17 ("Add the table").
--
-- One row per (user, scan). `scr_json` is normalizeLeaderScr() output from the PWA; `scr_key` is
-- leaderScrKey(scr) — a change resets the baseline so an edited scan never pushes its whole list
-- as "new". `alert` starts at 0: the owner turns each scan on. `last_date`/`last_syms` are the
-- radar date and match set of the last evaluation; `last_push_date` the radar date of the last
-- push. `deleted_at` is a tombstone, so a delete on one device wins over an older copy on another
-- (per-id writes merge by `updated_at`).
CREATE TABLE IF NOT EXISTS saved_scans (
  user_id        TEXT NOT NULL,
  id             TEXT NOT NULL CHECK (length(id) BETWEEN 1 AND 40),
  name           TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 32),
  scr_json       TEXT NOT NULL CHECK (length(scr_json) <= 4096),
  scr_key        TEXT NOT NULL,
  alert          INTEGER NOT NULL DEFAULT 0 CHECK (alert IN (0, 1)),
  last_date      TEXT,
  last_syms      TEXT,
  last_push_date TEXT,
  updated_at     TEXT NOT NULL,
  deleted_at     TEXT,
  PRIMARY KEY (user_id, id)
);

-- Applied OUT-OF-BAND like every prior migration — `wrangler deploy` does NOT run migrations:
--   wrangler d1 execute finviz-positions --remote --file migrations/0008_saved_scans.sql
