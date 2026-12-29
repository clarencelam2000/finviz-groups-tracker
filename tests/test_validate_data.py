"""Tests for scripts/validate_data.py — the committed-data contract checks (CI-GATES)."""
import pandas as pd

from scripts import validate_data as vd


def df(rows, cols):
    return pd.DataFrame(rows, columns=cols, dtype=str)


class TestHeader:
    def test_match(self):
        assert vd.check_header("x", ["a", "b"], ["a", "b"]) == []

    def test_missing_and_extra(self):
        err = vd.check_header("x", ["a", "c"], ["a", "b"])
        assert len(err) == 1 and "missing ['b']" in err[0] and "unexpected ['c']" in err[0]

    def test_reordered(self):
        err = vd.check_header("x", ["b", "a"], ["a", "b"])
        assert "different order" in err[0]


class TestUnique:
    def test_duplicate_key_flagged(self):
        d = df([["2026-12-01", "Tech"], ["2026-12-01", "Tech"]], ["date", "name"])
        assert vd.check_unique("s", d, ["date", "name"])

    def test_empty_ok(self):
        assert vd.check_unique("s", df([], ["date", "name"]), ["date", "name"]) == []


class TestDates:
    def test_weekend_and_holiday_and_garbage(self):
        err = vd.check_dates("s", ["2026-12-05", "2026-11-26", "nope", "2026-12-04"],
                             frozenset({"2026-11-26"}))
        assert any("weekend date 2026-12-05" in e for e in err)
        assert any("holiday date 2026-11-26" in e for e in err)
        assert any("unparseable" in e for e in err)
        assert not any("2026-12-04" in e for e in err)


class TestRowsPerDate:
    def test_exact(self):
        d = df([["2026-12-01"]] * 11 + [["2026-12-02"]] * 10, ["date"])
        err = vd.check_rows_per_date("sectors", d, exact=11)
        assert len(err) == 1 and "2026-12-02" in err[0]

    def test_minimum(self):
        d = df([["2026-12-01"]] * 3, ["date"])
        assert vd.check_rows_per_date("ind", d, minimum=140)
        assert vd.check_rows_per_date("ind", d, minimum=3) == []


class TestDeltaCoverage:
    def test_missing_delta_date_flagged(self):
        err = vd.check_delta_coverage("g", ["2026-12-01", "2026-12-02"], ["2026-12-01"], known_gaps=set())
        assert any("no delta rows" in e for e in err)

    def test_known_gap_allowed(self):
        assert vd.check_delta_coverage("g", ["2026-12-01", "2026-12-02"], ["2026-12-01"],
                                       known_gaps={"2026-12-02"}) == []

    def test_orphan_delta_flagged(self):
        assert vd.check_delta_coverage("g", ["2026-12-01"], ["2026-12-01", "2026-12-02"], known_gaps=set())


class TestRanges:
    def test_unit_range(self):
        assert vd.check_unit_range("m", pd.Series(["0", "0.5", "1", ""])) == []
        assert vd.check_unit_range("m", pd.Series(["1.2"]))

    def test_numeric(self):
        d = df([["1.5"], [""], ["abc"]], ["perf_week"])
        err = vd.check_numeric("s", d, ["perf_week"])
        assert len(err) == 1 and "abc" in err[0]


class TestLatestSlice:
    cols = ["date", "list_category", "ticker"]

    def test_matches(self):
        hist = df([["2026-12-03", "a", "X"], ["2026-12-04", "a", "Y"]], self.cols)
        latest = df([["2026-12-04", "a", "Y"]], self.cols)
        assert vd.check_latest_slice(latest, hist) == []

    def test_stale_latest(self):
        hist = df([["2026-12-03", "a", "X"], ["2026-12-04", "a", "Y"]], self.cols)
        latest = df([["2026-12-03", "a", "X"]], self.cols)
        assert vd.check_latest_slice(latest, hist)

    def test_row_mismatch(self):
        hist = df([["2026-12-04", "a", "Y"], ["2026-12-04", "a", "Z"]], self.cols)
        latest = df([["2026-12-04", "a", "Y"]], self.cols)
        assert "missing" in vd.check_latest_slice(latest, hist)[0]


class TestAppendOnly:
    key = ["date", "name"]

    def base(self):
        return df([["2026-12-01", "A"], ["2026-12-01", "B"], ["2026-12-02", "A"]], self.key)

    def test_append_ok(self):
        head = pd.concat([self.base(), df([["2026-12-03", "A"]], self.key)])
        assert vd.check_append_only("s", self.base(), head, self.key) == []

    def test_newest_date_rewrite_ok(self):
        # last-write-wins: the newest base date may be rewritten with different rows
        head = df([["2026-12-01", "A"], ["2026-12-01", "B"], ["2026-12-02", "C"]], self.key)
        assert vd.check_append_only("s", self.base(), head, self.key) == []

    def test_lost_date(self):
        head = df([["2026-12-02", "A"]], self.key)
        assert "dates removed" in vd.check_append_only("s", self.base(), head, self.key)[0]

    def test_lost_older_row(self):
        head = df([["2026-12-01", "A"], ["2026-12-02", "A"]], self.key)
        assert "rows removed" in vd.check_append_only("s", self.base(), head, self.key)[0]


def test_committed_data_passes():
    """The real data/ tree in this commit satisfies the contract (keeps CI honest both ways)."""
    errors, _ = vd.run()
    assert errors == []


class TestTaxonomy:
    """TAXONOMY-DRIFT (#265): newest-date group names must be in the taxonomy map."""

    def _df(self):
        return pd.DataFrame({"date": ["2026-12-10", "2026-12-10", "2026-12-11", "2026-12-11"],
                             "name": ["Old Name", "Gold", "Gold", "Silver"]})

    def test_all_known_ok(self):
        assert vd.check_taxonomy("x", self._df(), {"Gold", "Silver"}) == []

    def test_unknown_on_newest_date_flagged(self):
        errs = vd.check_taxonomy("x", self._df(), {"Gold"})
        assert len(errs) == 1 and "Silver" in errs[0] and "seed_taxonomy" in errs[0]

    def test_older_dates_and_missing_map_ignored(self):
        assert vd.check_taxonomy("x", self._df(), {"Gold", "Silver"}) == []   # "Old Name" is older
        assert vd.check_taxonomy("x", self._df(), set()) == []                # no map file


# THEME-RADAR-FEED: radar arrays must line up with `dates` (the PWA indexes by position).
def test_radar_shape_ok_and_members_ignored():
    obj = {"dates": ["2026-12-10", "2026-12-11"],
           "baskets": {"industry": {"A": {"burst": [1, 2], "idx": [100, 101], "members": ["X", "Y", "Z"]}}}}
    assert vd.check_radar_shape("r", obj) == []


def test_radar_shape_flags_short_series_and_bad_dates():
    obj = {"dates": ["2026-12-10", "2026-12-11"], "baskets": {"theme": {"B": {"surge": [1]}}}}
    errs = vd.check_radar_shape("r", obj)
    assert errs and "theme/B.surge has 1 values for 2 dates" in errs[0]
    assert vd.check_radar_shape("r", {"dates": []}) == ["r: no dates"]
    assert vd.check_radar_shape("r", {"dates": ["2026-12-11", "2026-12-10"]}) == ["r: dates not ascending"]


def test_radar_shape_bad_baskets_fail_cleanly():
    assert "baskets is not" in vd.check_radar_shape("r", {"dates": ["a"], "baskets": []})[0]
    assert "is not an object" in vd.check_radar_shape("r", {"dates": ["a"], "baskets": {"industry": {"A": [1]}}})[0]


def test_radar_shape_checks_waves_market_series():
    ok = {"dates": ["2026-12-10", "2026-12-11"], "baskets": {"industry": {"A": {"burst": [1, 2], "tt_now": [3, 9]}}},
          "market": {"tt": [5, 6], "tt_n": [40, 41], "nh": [1, 0]}}
    assert vd.check_radar_shape("w", ok) == []
    bad = {**ok, "market": {"tt": [5]}}
    assert "market.tt has 1 values for 2 dates" in vd.check_radar_shape("w", bad)[0]


def test_radar_shape_flags_names_rows_of_the_wrong_length():
    base = {"dates": ["2026-12-11"], "name_fields": ["c", "atr", "e21"]}
    assert vd.check_radar_shape("r", {**base, "names": {"AA": [1, 2, 3], "BB": [4, 5, None]}}) == []
    errs = vd.check_radar_shape("r", {**base, "names": {"AA": [1, 2, 3], "BB": [4, 5], "CC": "x"}})
    assert errs == ["r: 2 names rows don't have 3 values (e.g. BB)"]


def test_check_lab_shape():
    ok = {"sections": [{"title": "A", "table": {"cols": ["a", "b"], "rows": [["1", "2"]]}}, {"title": "B"}]}
    assert vd.check_lab_shape("lab.json", ok) == []
    assert vd.check_lab_shape("lab.json", {}) != []
    assert vd.check_lab_shape("lab.json", {"sections": [{"paras": ["x"]}]}) != []
    wide = {"sections": [{"title": "A", "table": {"cols": ["a"], "rows": [["1", "2"]]}}]}
    assert vd.check_lab_shape("lab.json", wide) != []
    assert vd.check_lab_shape("lab.json", {"sections": [{"title": "A", "table": {"cols": ["a"]}}]}) != []


def test_check_lab_shape_added_and_batch():
    ok = {"sections": [{"title": "A", "added": "2026-12-18", "batch": "Groups"}]}
    assert vd.check_lab_shape("lab.json", ok) == []
    assert vd.check_lab_shape("lab.json", {"sections": [{"title": "A", "added": "Dec 18"}]}) != []
    assert vd.check_lab_shape("lab.json", {"sections": [{"title": "A", "batch": 3}]}) != []


def test_check_lab_shape_topic():
    sec = lambda **k: {"title": "A", "paras": ["x"], **k}  # noqa: E731
    assert vd.check_lab_shape("lab.json", {"sections": [sec(topic="entries"), sec(topic="book")]}) == []
    assert vd.check_lab_shape("lab.json", {"sections": [sec(topic="entry")]}) != []
    assert vd.check_lab_shape("lab.json", {"sections": [sec(topic="entries"), sec()]}) != []   # one tagged = all tagged


def test_check_lab_shape_model_book_key():
    assert vd.check_lab_shape("lab.json", {"sections": [{"title": "A", "id": "model-book", "book": True}]}) == []
    assert vd.check_lab_shape("lab.json", {"sections": [{"title": "A", "book": True}]}) != []          # needs an id
    assert vd.check_lab_shape("lab.json", {"sections": [{"title": "A", "id": "x", "book": "yes"}]}) != []


def test_leader_health_signals_are_append_only():
    assert vd.APPEND_ONLY["data/themes/leader_health_signals.csv"] == ["kind", "break_date", "ticker"]


def test_leader_health_signals_header_and_unique_key(tmp_path):
    import leader_health as lh
    p = tmp_path / "leader_health_signals.csv"
    row = ["break", "2026-12-21", "AAA", "2026-12-21"] + [""] * (len(lh.LH_SIGNAL_COLS) - 4)
    p.write_text(",".join(lh.LH_SIGNAL_COLS) + "\n" + ",".join(row) + "\n")
    assert vd.check_leader_health_signals(p) == []
    p.write_text(",".join(lh.LH_SIGNAL_COLS) + "\n")                               # header only (the first run)
    assert vd.check_leader_health_signals(p) == []
    p.write_text(",".join(lh.LH_SIGNAL_COLS) + "\n" + ",".join(row) + "\n" + ",".join(row) + "\n")
    assert any("share a" in e for e in vd.check_leader_health_signals(p))
    p.write_text(",".join(lh.LH_SIGNAL_COLS[:-1]) + "\n")
    assert any("header differs" in e for e in vd.check_leader_health_signals(p))


def test_check_lab_shape_schema2():
    good = {"schema": 2, "sections": [{
        "id": "x", "title": "A", "callout": "**Big** claim",
        "kpis": [{"label": "R", "value": "+1.2", "sub": "n=3"}],
        "chart": {"type": "bar", "labels": ["a", "b"], "values": [1, -2], "series2": [0.5, 3], "labels2": ["h1", "h2"]},
        "table": {"cols": ["a", "b"], "rows": [["1", "2"]], "tone_cols": [1], "bold_rows": [0], "caption": "c"},
        "examples": [{"ticker": "NVDA", "date": "2020", "r": "+9", "note": "n"}]}]}
    assert vd.check_lab_shape("lab.json", good) == []

    def bad(**kw):
        sec = {**good["sections"][0], **kw}
        return vd.check_lab_shape("lab.json", {"sections": [sec]})
    assert bad(callout=5)
    # issue #643: notes/paras as a bare string threw in the PWA (sec.notes.map is not a function)
    assert bad(notes="one long string")
    assert bad(paras="one long string")
    assert bad(notes=["ok", 3])
    assert not bad(notes=["a", "b"], paras=["c"])
    assert bad(kpis=[{"label": "x"}])
    assert bad(kpis=[{"label": "x", "value": 1}] * 5)
    assert bad(chart={"type": "pie", "labels": ["a"], "values": [1]})
    assert bad(chart={"type": "bar", "labels": ["a", "b"], "values": [1]})
    assert bad(chart={"type": "bar", "labels": ["a"], "values": ["x"]})
    assert bad(chart={"type": "bar", "labels": ["a"], "values": [1], "series2": [1, 2]})
    assert bad(chart={"type": "bar", "labels": ["a"], "values": [1], "labels2": ["only one"]})
    assert bad(table={"cols": ["a"], "rows": [["1"]], "tone_cols": [3]})
    assert bad(table={"cols": ["a"], "rows": [["1"]], "bold_rows": ["0"]})
    assert bad(examples=[{"note": "no ticker"}])


def test_committed_lab_json_passes():
    import json
    from pathlib import Path
    p = Path(__file__).resolve().parent.parent / "data" / "research" / "lab.json"
    assert vd.check_lab_shape("lab.json", json.loads(p.read_text())) == []
