## 2026-12-10 — PICK-FILTERS-NEXT: price, 52W high, sector, group, bucket filters + tape jump

Status: PR open, safe to close after merge.
- `passesPickFilters` gains priceMin/Max, maxOffHigh, sectors[], group, buckets[]; UI rows in `pickFiltersBarHtml` (sector chips need `state.taxonomy`, loaded on first open of the bar).
- TAPE-4 done: tape "N picks" badge + group card "View →" → `showPicksForGroup()` (sets group only). `picksFromGroupToday` now applies `passesPicksBaseFilter` so the badge number matches the list (was 3 vs 2 for Gambling).
- Tests: `tests/test_pwa_pick_filters.py` 12/12 (3 new). Real-data browser run, no page errors. `test_generate_ai.py` 11 failures here are pre-existing (missing AI lib in this container).
- Open for the owner: tape jump keeps other saved filters on; group filter persists until cleared. OVERHEAD-6 sort half still open.
- Review follow-up (same PR #484): `group` filter is now session-only (stripped in save/load), badge-count note qualified to "when your other filters are off". Test `test_group_filter_is_session_only`.
- Follow-up (same day): PICK-FILTERS-COUNTS — section headers show "X of Y names" / "(X of Y)" while any filter is on (`pickSectionCount`). Wording chosen: "1 of 2 names". Release 2026.12.10.3, sw v125.
