"""TFM-DATED (knowledge/timesfm-dated-2026-12.md): the study's scripts compile and the result tables it cites are committed."""
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLES = ["baselines.csv", "incremental.csv", "topk.csv", "walkforward.csv", "wf_importance.csv", "survivor_split.csv",
          "day3_progress.csv", "midtrade_plain.csv", "midtrade_resid.csv", "v25_vs_v3.csv", "doses.csv.gz", "slices.csv.gz",
          "vix_close_2001_2026.csv", "run_progress.txt"]


def test_scripts_compile():
    files = sorted((ROOT / "scripts" / "timesfm_dated").glob("*.py"))
    assert len(files) >= 9
    for f in files:
        py_compile.compile(str(f), doraise=True)


def test_result_tables_are_committed():
    d = ROOT / "knowledge" / "timesfm_dated"
    missing = [t for t in TABLES if not (d / t).exists()]
    assert not missing, missing
    assert "## Where each finding goes" in (ROOT / "knowledge" / "timesfm-dated-2026-12.md").read_text()
