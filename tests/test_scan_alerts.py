"""
SCAN-ALERTS nightly evaluator (scripts/scan_alerts.js): evaluates saved Leaders scans with the
PWA's own screen code (extracted from docs/index.html) on a radar file and builds the
/scans/results body. Runs offline with --defs + --dry-run.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "scan_alerts.js"
INDEX = ROOT / "docs" / "index.html"

FIELDS = ["r3", "r10", "dv", "vr", "x21", "list", "burst", "bonde", "surge", "rs", "tt", "h52", "nh",
          "ttm", "tts", "rsl", "c", "atr", "adr", "e9", "e21", "s50", "s10", "s200", "dh", "ins", "nr7", "stk"]


def _row(**kw):
    base = {"r3": 1.0, "r10": 5.0, "dv": 200.0, "vr": 1.2, "x21": 4.0, "list": "L", "burst": 0, "bonde": 0,
            "surge": 0, "rs": 90, "tt": 8, "h52": -3.0, "nh": 0, "ttm": 255, "tts": 20, "rsl": -1.0,
            "c": 100.0, "atr": 2.0, "adr": 3.5, "e9": 99.0, "e21": 96.0, "s50": 90.0,
            "s10": 98.0, "s200": 80.0, "dh": 4, "ins": 0, "nr7": 1, "stk": 1}
    base.update(kw)
    return [base[k] for k in FIELDS]


def _radar(tmp_path):
    data = {
        "schema": 6,
        "dates": ["2026-12-15", "2026-12-16"],
        "coverage": {"symbols": 200, "priced": 197},
        "rules": {"rs_line_bench": "SPY"},
        "baskets": {},
        "name_fields": FIELDS,
        "names": {
            "AAA": _row(),                         # 2 ATR above the 21 EMA, RS 90
            "BRK-B": _row(c=97.0),                 # 0.5 ATR above
            "CCC": _row(rs=40),                    # fails RS
            "DDD": _row(c=110.0),                  # 7 ATR above
        },
    }
    p = tmp_path / "radar.json"
    p.write_text(json.dumps(data))
    return p


def _run(tmp_path, scans, index=INDEX, radar=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    defs = tmp_path / "defs.json"
    defs.write_text(json.dumps({"scans": scans}))
    return subprocess.run(
        ["node", str(SCRIPT), "--radar", str(radar or _radar(tmp_path)), "--index", str(index),
         "--defs", str(defs), "--dry-run"],
        capture_output=True, text=True, env={"PATH": "/usr/bin:/bin:/usr/local/bin:" + str(Path(shutil.which("node")).parent)},
    )


def _body(r):
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_matches_carry_date_and_coverage(tmp_path):
    scans = [{"user_id": "owner", "id": "s1", "scr_key": "key-1",
              "scr": {"ttMin": 0, "rsMin": 80, "ext": {"e21": {"min": -1, "max": 3, "unit": "atr"}}},
              "last_syms": ["AAA", "GONE", "CCC"]}]
    body = _body(_run(tmp_path, scans))
    assert body["radar_date"] == "2026-12-16"
    assert abs(body["coverage"] - 197 / 200) < 1e-12
    (res,) = body["results"]
    assert res["user_id"] == "owner" and res["id"] == "s1"
    assert res["scr_key"] == "key-1"                 # the server's key goes back unchanged
    assert sorted(res["syms"]) == ["AAA", "BRK-B"]   # radar keys kept in Yahoo form
    assert res["carry"] == ["GONE"]                  # only names missing from the file carry


def test_screen_with_nothing_on_matches_nothing(tmp_path):
    scans = [{"user_id": "owner", "id": "s2", "scr_key": "k", "scr": {"ttMin": 0}, "last_syms": None}]
    (res,) = _body(_run(tmp_path, scans))["results"]
    assert res["syms"] == [] and res["carry"] == []


def test_no_scans_exits_zero(tmp_path):
    r = _run(tmp_path, [])
    assert r.returncode == 0, r.stderr
    assert "no alerting scans" in r.stdout


def test_missing_marker_fails_loudly(tmp_path):
    bad = tmp_path / "index.html"
    bad.write_text(INDEX.read_text().replace("    // ── SCREEN core", "    // -- renamed core"))
    r = _run(tmp_path, [{"user_id": "owner", "id": "s1", "scr_key": "k", "scr": {}, "last_syms": []}], index=bad)
    assert r.returncode == 1
    assert "marker not found" in r.stderr


def test_token_required_without_defs(tmp_path):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", str(SCRIPT), "--radar", str(_radar(tmp_path)), "--dry-run"],
                       capture_output=True, text=True,
                       env={"PATH": str(Path(shutil.which("node")).parent)})
    assert r.returncode == 1
    assert "POSITIONS_INGEST_TOKEN" in r.stderr
