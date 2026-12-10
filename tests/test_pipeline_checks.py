"""REPO-GUARDS-4: fail-loud sanity checks before collect.py / compute_deltas.py write."""
import csv
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import collect  # noqa: E402
import compute_deltas as cd  # noqa: E402
import pipeline_checks as pc  # noqa: E402


def _recs(n, day="2026-12-09", perf="1.0"):
    return [{"date": day, "name": f"G{i}", "perf_day": perf} for i in range(n)]


class TestPureChecks:
    def test_trading_date(self):
        assert pc.check_trading_date("2026-12-09") == []
        assert pc.check_trading_date(date(2026, 12, 12))      # Saturday
        assert pc.check_trading_date("2026-12-25")            # NYSE holiday

    @pytest.mark.parametrize("gt,n,ok", [("sector", 11, True), ("sector", 9, False), ("sector", 13, False),
                                         ("industry", 144, True), ("industry", 129, False), ("industry", 161, False)])
    def test_row_count_band(self, gt, n, ok):
        assert (pc.check_row_count(n, gt) == []) is ok

    def test_good_records_pass(self):
        assert pc.check_snapshot_records(_recs(11), "sector", "2026-12-09") == []

    def test_bad_records_each_flagged(self):
        dup = _recs(11); dup[1]["name"] = "G0"
        assert any("duplicate" in p for p in pc.check_snapshot_records(dup, "sector", "2026-12-09"))
        blank = _recs(11); blank[0]["name"] = ""
        assert any("empty name" in p for p in pc.check_snapshot_records(blank, "sector", "2026-12-09"))
        assert any("perf_day" in p for p in pc.check_snapshot_records(_recs(11, perf=""), "sector", "2026-12-09"))

    def test_ranks(self):
        df = pd.DataFrame({"rank_day": [1.0, 2.0, 2.0], "rank_week": [1.0, float("nan"), 3.0]})
        assert pc.check_ranks(df, ["rank_day", "rank_week", "absent"]) == []
        assert pc.check_ranks(pd.DataFrame({"rank_day": [0.0, 1.0]}), ["rank_day"])
        assert pc.check_ranks(pd.DataFrame({"rank_day": [1.0, 3.0]}), ["rank_day"])
        assert pc.check_ranks(pd.DataFrame({"rank_day": [1.5, 2.0]}), ["rank_day"])

    def test_raise_if(self):
        pc.raise_if([], "x")
        with pytest.raises(RuntimeError, match="nothing written"):
            pc.raise_if(["bad"], "x")


class TestCollectKeepsEarlierCaptureOnBadScrape:
    def test_bad_scrape_raises_without_evicting(self, tmp_path, monkeypatch):
        monkeypatch.setattr(collect, "DATA_DIR", tmp_path)
        monkeypatch.setattr(collect, "trading_date", lambda now: "2026-12-09")
        csv_path = tmp_path / "sectors" / "snapshots.csv"
        csv_path.parent.mkdir()
        collect.ensure_csv(csv_path)
        collect.append_records(csv_path, [{"date": "2026-12-09", "name": f"S{i}", "perf_day": "1"}
                                          for i in range(11)], set())
        before = csv_path.read_text()
        monkeypatch.setattr(collect, "fetch_html", lambda url: "<html/>")
        monkeypatch.setattr(collect, "parse_table", lambda *a: _recs(4))  # half-rendered page
        with pytest.raises(RuntimeError, match="expected 10-12"):
            collect.collect("sector")
        assert csv_path.read_text() == before


class TestComputeDeltasRefusesBadDate:
    def test_weekend_date_raises_and_leaves_deltas_untouched(self, tmp_path):
        snap = tmp_path / "snapshots.csv"
        pd.DataFrame({"date": ["2026-12-12"] * 3, "name": ["A", "B", "C"],
                      "perf_day": [1.0, 2.0, 3.0], "perf_week": [1.0, 2.0, 3.0]}).to_csv(snap, index=False)
        delta = tmp_path / "deltas.csv"
        cd.ensure_deltas_csv(delta)
        with open(delta, "a", newline="") as f:
            csv.DictWriter(f, fieldnames=cd.DELTA_COLUMNS).writerow({"date": "2026-12-12", "name": "A"})
        before = delta.read_text()
        with pytest.raises(RuntimeError, match="weekend or NYSE holiday"):
            cd.compute_for_group("sector", snap_path=snap, delta_path=delta)
        assert delta.read_text() == before
