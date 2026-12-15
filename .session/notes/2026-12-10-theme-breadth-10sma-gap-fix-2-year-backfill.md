## 2026-12-10 — THEME-BREADTH 10SMA gap fix + 2-year backfill

**Status:** PR open for the owner to merge (safe to close once merged).
**Landed:** #497 merged (Min stocks setting). `basket_breadth` now takes each name's SMA over its own closes, so a missing bar skips that one day instead of dropping the name from the 10SMA count for 10 sessions. Regression test `test_basket_breadth_gap_skips_one_day_only` (fails on the old code). Owner approved a rewrite of history: `--backfill` reran, and `breadth.csv` keeps the same rows and keys (41,188, 2025-03-14 → 2026-12-09, 0 duplicates).
**What moved:** 10SMA on 4,661 rows (860 by >= 5pp, max 17.5). The fresh Yahoo pull also changed 21EMA on 1,217 rows (165 by >= 5pp, max 12.5) and `n` on 1,041 (max 3). Those rows are spread evenly over all months and sit mostly in 8-name baskets, where one name is 12.5pp: the new spark data is missing different days than the original backfill's source. Broad-thrust dates at min 8/15/35 are identical before and after.
**Next:** THEME-BREADTH-REFRESH-BACKOFF (backlog, low priority).
