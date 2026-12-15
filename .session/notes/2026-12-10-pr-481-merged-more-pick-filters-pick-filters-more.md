## 2026-12-10 — PR #481 merged; more pick filters (PICK-FILTERS-MORE)

**Status:** PR open for owner merge; safe to close.
**Landed:** reviewed and merged PR #481 (PICK-FILTERS; CI green, clean merge, release surface in sync). Then added three filter fields the owner picked: hide earnings within N days (no known/past date passes), max ATRs above 20MA / 50MA (Picks: active Last/HoD basis; Morning: re-derived on the live-merged row), Focus ≥ N. Owner corrected me: Focus score exists in both Picks views and in Morning. Picks now scores Focus once on the pre-filter pool (`preFilterScored`); Focus view, All-view badges and the filter read that, so filtering no longer re-scores names (Focus view used to re-score the filtered pool after #481). Release 2026.12.10, sw v123.
**Checks:** `tests/test_pwa_pick_filters.py` 9/9 (3 new). Playwright focus_scoring/picks_hod/morning/quick_watch: 38/39, the one failure is pre-existing TEST-MORNING-VOLSETUP. Real data: Picks 149 → 56 (Focus ≥ 60), 92 (20MA ≤ 1.5), 90 (50MA ≤ 3); earnings ≤ 5 days, checked with the clock set to 2026-10-31: 149 → 92; Morning 93 → 28 combined. No page errors.
**Next:** none queued. Price filter offered, not picked.
