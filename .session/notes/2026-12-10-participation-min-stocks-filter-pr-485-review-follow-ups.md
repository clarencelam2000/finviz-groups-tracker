## 2026-12-10 — Participation min-stocks filter + PR #485 review follow-ups

**Status:** PR open; safe to close once merged.
**Landed:** PR #485 (Participation view) merged with the stale-row fix. This PR adds the "Min stocks" pills (8/15/25/35, default 15, localStorage `fvt_part_min_stocks_v1`) on Strength -> Participation: one choice filters the industry list and sets `partEpisodes(data, minNames)` eligibility (replaces `PART_EPISODE_MIN_NAMES`). Card wording now "X of Y industries with M+ stocks" / "Thrust in the 21 days up to <date>". Release 2026.12.10.6, sw v128.
**Found:** 10SMA gap bug measured: 23% of basket-days differ, 3.6% differ by >= 5pp. Fix pending owner decision on whether to backfill history (THEME-BREADTH-SMA-GAP).
**Deferred (tracked in SPRINT):** THEME-BREADTH-SMA-GAP, THEME-BREADTH-REFRESH-BACKOFF (retry/backoff on Finviz member refresh).
