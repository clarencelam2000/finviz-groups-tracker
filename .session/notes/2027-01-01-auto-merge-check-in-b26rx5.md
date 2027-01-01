## 2027-01-01 — Auto-merge dropped; deploy alert, merge command, no live data in browser tests

**Status:** safe to close once the second PR merges.

- #792 (merged): OPS.md still told the owner to require checks and up-to-date branches, the rule that blocked the data jobs on 2026-12-12. Now matches the live settings. 12 of 232 tier-labelled merges could have merged themselves; the owner dropped auto-merge.
- Second PR: a failed worker deploy opens an issue and closes it on the next good deploy; `scripts/dev/merge_green.py`; browser tests get 404 instead of live repo data for files they don't stub.
- Left alone: tests that read the checkout's data (`route_data_locally`, `test_signals.py`). Freezing single files there would drift against the live CSV dates.
- Cloud only: `test_pwa_gap_bell.py::test_a_tap_saves...` fails on the pre-installed Chrome with or without these changes (notification prompt never answered, my reading); passes in CI.

- Took the `test_pwa_list_marks.py` fix from #791 word for word (default was red from #790).

**Next:** nothing. #791 is another session's, still open.
