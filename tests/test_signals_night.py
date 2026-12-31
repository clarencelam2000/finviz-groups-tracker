"""SIGNAL-NEAR-ALERT: what is new on a tested edge tonight."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import signals_night as sn  # noqa: E402
import validate_data as vd  # noqa: E402


def night(date, on=None, near=None, past=None, built=("early",)):
    return {"date": date, "built": list(built), "edges": {"early": "Early leader", "gap": "Gap trade"}, "on": {"early": dict.fromkeys(on or [], "over $1")}, "past": {"early": past or []}, "near": {"early": near or {}}, "qqq": None}


def test_sessions_skip_weekends_and_holidays():
    assert sn.sessions_between("2026-12-24", "2026-12-28") == 1
    assert sn.sessions_between("2026-12-30", "2027-01-04") == 2
    assert sn.sessions_between("2026-12-30", "2026-12-30") == 0


def test_first_evening_is_a_baseline_then_only_new_names():
    a = sn.fold(None, night("2026-12-28", ["A"], {"B": 72, "C": 0}))
    assert a["new"] == {}
    b = sn.fold(a, night("2026-12-29", ["A", "B", "C", "D"]))
    assert b["new"] == {"early": {"B": 72, "C": 0, "D": None}}
    assert [x["close"] for x in sn.payload(b)["items"]] == [72, 0, None]


def test_a_rerun_the_same_evening_gives_the_same_answer_and_an_older_file_is_refused():
    a = sn.fold(None, night("2026-12-28", ["A"], {"B": 72}))
    b = sn.fold(a, night("2026-12-29", ["A", "B"]))
    assert sn.fold(b, night("2026-12-29", ["A", "B"])) == b
    with pytest.raises(ValueError):
        sn.fold(b, night("2026-12-28", ["A"]))


def test_a_name_that_flickers_or_is_past_its_entry_is_not_new_again_until_later():
    f = sn.fold(None, night("2026-12-14", ["A"], past=["P"]))
    for d in ("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"):
        f = sn.fold(f, night(d))
    assert sn.fold(f, night("2026-12-21", ["A", "P"]))["new"] == {}            # 5 sessions
    f = sn.fold(f, night("2026-12-21"))
    assert sn.fold(f, night("2026-12-22", ["A", "P"]))["new"] == {"early": {"A": None, "P": None}}


def test_an_edge_that_did_not_build_is_not_new_when_it_returns():
    f = sn.fold(None, night("2026-12-28", ["A"]))
    f = sn.fold(f, night("2026-12-29", built=()))
    f = sn.fold(f, night("2026-12-30", ["A", "B"]))
    assert f["new"] == {"early": {"B": None}}
    g = sn.fold(sn.fold(None, night("2026-12-14", ["A"])), night("2026-12-29", ["A"]))      # read too long ago to tell
    assert g["new"] == {}


def test_the_stored_file_holds_together(tmp_path):
    assert vd.check_signals_night(ROOT / "data/themes") == []
    f = json.loads((ROOT / sn.OUT).read_text())
    f["new"] = {"early": {"NOPE": None}}
    (tmp_path / "signals_night.json").write_text(json.dumps(f))
    assert vd.check_signals_night(tmp_path)


T = {"zone": {"on": 0.64, "off": 0.25}, "turn": {"on": 1.02, "off": 0.02}}


def _mkt(date, below, turn=False):
    return {**night(date), "qqq": {"below": below, "zone": 4 <= below <= 15}, "turn": turn, "tested": T}


def test_the_market_push_goes_out_on_the_second_close_across_the_zones_edge():
    days = ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"]
    f, said = None, {}
    for d, below in zip(days, [4.6, 3.8, 4.1, 3.8, 3.5, 3.2, 4.4, 4.9]):                 # out for one evening, back in, then out for good, then in
        f = sn.fold(f, _mkt(d, below))
        assert sn.fold(f, _mkt(d, below)) == f                                           # a rerun says the same
        if m := sn.payload(f)["market"]:
            said[d] = m
    assert list(said) == ["2026-12-18", "2026-12-23"]
    assert said["2026-12-18"] == {"title": "Nasdaq left the 4–15% zone: 3.5% below its high", "body": "Second close in a row. Since 2018 the tested edges made +0.25R a trade outside it, +0.64R in it."}
    d = sn.market_switch(sn.fold(sn.fold(sn.fold(None, _mkt("2026-12-28", 3)), _mkt("2026-12-29", 4.1)), _mkt("2026-12-30", 4.2, turn=True)))
    assert d["title"].startswith("Nasdaq is in the 4–15% zone: 4.2%") and "Also back over its falling 50-day" in d["body"]
    assert all(len(x["title"]) <= 90 and len(x["body"]) <= 400 for x in (d, *said.values()))   # worker-positions/src/marketPush.js


def test_the_turn_is_not_told_again_while_it_flickers_and_a_missed_evening_tells_nothing():
    f = sn.fold(sn.fold(None, _mkt("2026-12-21", 9)), _mkt("2026-12-22", 9, True))
    assert sn.market_switch(f)["title"] == "Nasdaq closed back over its falling 50-day"
    f = sn.fold(sn.fold(f, _mkt("2026-12-23", 9)), _mkt("2026-12-24", 9, True))
    assert sn.market_switch(f) is None
    assert sn.market_switch(sn.fold(sn.fold(None, _mkt("2026-12-22", 9)), _mkt("2026-12-28", 2))) is None
    assert sn.market_switch(sn.fold(sn.fold(None, night("2026-12-28")), night("2026-12-29"))) is None
