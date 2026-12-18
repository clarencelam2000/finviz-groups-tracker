-- TOP-RS-EXIT-SWITCH (owner approved 2026-12-18): engine state for the EXIT_SWITCH_R rule
-- ("exit on a close under the 20SMA until the trade has reached +5R, then under the 50SMA").
--
-- `peak_r` = the highest intraday-HIGH R multiple the engine has seen for the position,
-- (bar.high - entry_price) / (entry_price - initial_stop), updated by advance() on every bar that
-- passes the stop-hit check. NULL until the first advance. It is engine-owned: sweep.js
-- persistAdvance() writes it; owner transitions never do. Only read when ENGINE_CONFIG
-- EXIT_SWITCH_R (default null = off) is numeric, via a per-position meta.config override.
ALTER TABLE positions ADD COLUMN peak_r REAL;

-- Applied OUT-OF-BAND like every prior migration — `wrangler deploy` does NOT run migrations:
--   wrangler d1 execute finviz-positions --remote --file migrations/0008_peak_r.sql
