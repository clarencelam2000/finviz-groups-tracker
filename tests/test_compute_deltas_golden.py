"""REPO-GUARDS-5: golden test. compute_deltas must reproduce frozen production deltas.

Unit tests pin individual formulas; this catches anything that changes the end-to-end output
(an off-by-one session lookback, a renamed column, a changed RS join, a float format change).
See tests/fixtures/golden_deltas/README.md for what the fixture is and how to regenerate it.
"""
import os
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import compute_deltas as cd  # noqa: E402

FIX = Path(__file__).parent / "fixtures" / "golden_deltas"
EXPECTED = FIX / "expected_sector_deltas.csv"
DATES = ["2026-12-07", "2026-12-08", "2026-12-09"]


def _compute(tmp_path):
    out = tmp_path / "deltas.csv"
    bench = cd.load_benchmark(FIX / "benchmark_snapshots.csv")
    for d in DATES:
        cd.compute_for_group("sector", d, snap_path=FIX / "sector_snapshots.csv", delta_path=out, bench_df=bench)
    return out


def test_compute_deltas_matches_golden(tmp_path):
    out = _compute(tmp_path)
    if os.environ.get("GOLDEN_REGEN") == "1":
        EXPECTED.write_text(out.read_text())
        pytest.skip("regenerated golden file; review the diff before committing")
    got = pd.read_csv(out)
    want = pd.read_csv(EXPECTED)
    assert list(got.columns) == list(want.columns), "deltas.csv schema changed"
    got = got.sort_values(["date", "name"]).reset_index(drop=True)
    want = want.sort_values(["date", "name"]).reset_index(drop=True)
    assert got[["date", "name"]].equals(want[["date", "name"]])
    pd.testing.assert_frame_equal(got, want, check_exact=False, rtol=0, atol=1e-6, check_dtype=False)


def test_golden_covers_every_column():
    """Guard the fixture itself: every delta column must have a value somewhere, so the
    golden diff exercises 50-session lookbacks, momentum and RS, not just ranks."""
    want = pd.read_csv(EXPECTED)
    empty = [c for c in want.columns if want[c].isna().all()]
    assert empty == []
