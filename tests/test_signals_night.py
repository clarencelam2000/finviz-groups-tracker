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
