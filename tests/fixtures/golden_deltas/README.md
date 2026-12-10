# Golden fixture for compute_deltas (REPO-GUARDS-5)

- `sector_snapshots.csv`: the last 60 sessions (2026-09-14 .. 2026-12-09) of `data/sectors/snapshots.csv`, so every 50-session column is populated.
- `benchmark_snapshots.csv`: SPY rows for the same dates (first 10 benchmark columns, all RS reads).
- `expected_sector_deltas.csv`: the **production** rows of `data/sectors/deltas.csv` for 2026-12-07..09, copied verbatim. The current code reproduced them exactly when frozen.

`tests/test_compute_deltas_golden.py` recomputes those 3 dates and diffs every column.
If it fails after a **deliberate** formula or schema change, regenerate the expected file with
`GOLDEN_REGEN=1 python3 -m pytest tests/test_compute_deltas_golden.py`, review the diff in
the PR, and say in the PR why the numbers moved. Never regenerate to silence an unexplained diff.
