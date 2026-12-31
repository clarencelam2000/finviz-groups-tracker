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


def _run(tmp_path, scans, index=INDEX, radar=None, gap=None, growth=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    defs = tmp_path / "defs.json"
    defs.write_text(json.dumps({"scans": scans}))
    return subprocess.run(
        ["node", str(SCRIPT), "--radar", str(radar or _radar(tmp_path)), "--index", str(index),
         "--defs", str(defs), "--gap", str(gap or tmp_path / "none.json"), "--growth", str(growth or tmp_path / "none.json"), "--dry-run"],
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


def test_tested_lists_filter_and_a_missing_list_skips_the_scan(tmp_path):
    p = _radar(tmp_path)
    d = json.loads(p.read_text())
    d["emergence"] = {"items": {"AAA": {"p": 5}, "BRK-B": {"p": 4}}}            # 4 of 6 is the watch group, not the list
    d["rested"] = {"items": {"AAA": {"st": "running"}, "CCC": {"st": "forming"}}}          # still running = hasn't rested
    d["vars"] = {"few": 59, "items": {"AAA": [78, 1, 5], "DDD": [55, 9, 1]}}    # no `fallen` block: it didn't build
    p.write_text(json.dumps(d))
    out = _run(tmp_path, [{"user_id": "o", "id": i, "scr": {"ttMin": 0, "tested": on}, "scr_key": "k", "last_syms": ["AAA"]}
                          for i, on in (("early", ["early"]), ("few", ["few"]), ("both", ["early", "few"]), ("gone", ["back200", "early"]), ("own", ["ownmv"]), ("rest", ["rested"]))], radar=p)
    assert out.returncode == 0, out.stderr
    got = {r["id"]: r["syms"] for r in json.loads(out.stdout.strip().splitlines()[-1])["results"]}
    assert got == {"early": ["AAA"], "few": ["DDD"], "both": [], "rest": ["CCC"]}   # "gone" and "own" aren't sent: the server keeps last night's names


def test_the_two_stages_of_a_50_day_break_match_either_and_combine(tmp_path):
    p = _radar(tmp_path)
    d = json.loads(p.read_text())
    d["character"] = {"broke": {"AAA": {"held": 3}}, "turn": {"s50": {"up": {"CCC": 1}, "down": {}}, "e21": {"up": {"CCC": 2}, "down": {}}}, "w30": {"DDD": {"under": 4}}}
    d["vars"] = {"few": 59, "items": {"CCC": [55, 9, 1], "DDD": [50, 9, 1]}}
    p.write_text(json.dumps(d))
    out = _run(tmp_path, [{"user_id": "o", "id": i, "scr": {"ttMin": 0, "tested": on}, "scr_key": "k", "last_syms": ["AAA"]}
                          for i, on in (("1", ["broke50"]), ("either", ["broke50", "cc_s50_up"]), ("and", ["broke50", "cc_s50_up", "few"]), ("ema", ["broke50", "cc_e21_up"]), ("wk", ["w30"]))], radar=p)
    assert out.returncode == 0, out.stderr
    got = {r["id"]: r["syms"] for r in json.loads(out.stdout.strip().splitlines()[-1])["results"]}
    assert got == {"1": ["AAA"], "either": ["AAA", "CCC"], "and": ["CCC"], "ema": [], "wk": ["DDD"]}


def test_gap_trade_scans_use_tonights_list_and_wait_when_it_is_stale(tmp_path):
    """GAP-SURFACES: the same names as Today's gap card; no file, or another evening's, keeps last night's names."""
    p = _radar(tmp_path)
    d = json.loads(p.read_text())
    it = {"p": "rest", "l": "mid", "c": 100.0, "hi": 102.0, "lo": 97.0, "ext": 1.0}
    d["stack"] = {"date": "2026-12-16", "names": {"AAA": {**it, "atr": 2.0}, "BRK-B": {**it, "atr": 6.0}, "CCC": {**it, "atr": 2.0}}}
    p.write_text(json.dumps(d))
    k = {"ext": 1.0, "etf": "XBI", "r": 0.6, "x": 1.0}
    gc = {"schema": 1, "date": "2026-12-16", "qqq": {"date": "2026-12-16", "below": 9.0, "worst": 12.0, "zone": True, "out": True, "on_sessions": 3, "last_on": None},
          "names": {"AAA": {**k, "n": 2, "k": [1, 1, 0]}, "BRK-B": {**k, "n": 3, "k": [1, 1, 1]}, "CCC": {**k, "n": 1, "k": [1, 0, 0]}}}
    scans = [{"user_id": "o", "id": i, "scr": {"ttMin": 0, "tested": [i]}, "scr_key": "k", "last_syms": ["AAA"]} for i in ("gapcalm", "gapbig")]
    g = tmp_path / "gap.json"

    def got(doc):
        g.write_text(json.dumps(doc))
        r = _run(tmp_path, scans, radar=p, gap=g)
        assert r.returncode == 0, r.stderr
        return {x["id"]: x["syms"] for x in _body(r)["results"]}
    assert got(gc) == {"gapcalm": ["AAA"], "gapbig": ["BRK-B"]}
    assert got({**gc, "qqq": {**gc["qqq"], "zone": False}}) == {"gapcalm": [], "gapbig": []}
    old = _run(tmp_path, scans, radar=p, gap=(g.write_text(json.dumps({**gc, "date": "2026-12-15"})), g)[1])
    missing = _run(tmp_path, scans, radar=p)
    assert "gapcalm" not in old.stdout.splitlines()[-1] and "gapcalm" not in missing.stdout.splitlines()[-1]


def test_sales_grower_scans_use_tonights_list_and_wait_when_it_is_stale(tmp_path):
    """EVERY-SIGNAL: same names as the Sales growers card; no file, or another evening's, keeps last night's names."""
    p, g = _radar(tmp_path), tmp_path / "growth.json"
    gl = {"schema": 9, "date": "2026-12-16", "items": [{"t": "AAA", "k": "lead"}, {"t": "BRK.B", "k": "quiet"}], "issuers": {"CCC": {"sh": 20}}}
    keys = ("growlead", "growquiet", "newshares")
    scans = [{"user_id": "o", "id": i, "scr": {"ttMin": 0, "tested": [i]}, "scr_key": "k", "last_syms": ["AAA"]} for i in keys]
    g.write_text(json.dumps(gl))
    got = {x["id"]: x["syms"] for x in _body(_run(tmp_path, scans, radar=p, growth=g))["results"]}
    assert got == {"growlead": ["AAA"], "growquiet": ["BRK-B"], "newshares": ["CCC"]}
    g.write_text(json.dumps({**gl, "date": "2026-12-15"}))
    for r in (_run(tmp_path, scans, radar=p, growth=g), _run(tmp_path, scans, radar=p)):
        assert not any(k in r.stdout.splitlines()[-1] for k in keys)


def test_a_cap_or_vars_column_blank_for_every_stock_skips_its_scans(tmp_path):
    p = _radar(tmp_path)
    d = json.loads(p.read_text())
    d["name_fields"] = FIELDS + ["mc", "vd"]
    d["names"] = {t: r + [20000 if t == "AAA" else None, None] for t, r in d["names"].items()}   # caps built, VARS days didn't
    p.write_text(json.dumps(d))
    r = _run(tmp_path, [{"user_id": "o", "id": k, "scr": {"ttMin": 0, "rr": {k: {"min": 10}}}, "scr_key": "k", "last_syms": []} for k in ("mc", "vd")], radar=p)
    assert {x["id"]: x["syms"] for x in _body(r)["results"]} == {"mc": ["AAA"]}


def test_a_scan_saved_before_the_tested_lists_keeps_its_key(tmp_path):
    src = "const s = require(process.argv[1]).loadScreenCode(process.argv[2]); console.log(s.leaderScrKey({ ttMin: 8 }) + s.leaderScrKey({ tested: ['few', 'nope'] }));"
    out = subprocess.run(["node", "-e", src, str(SCRIPT), str(INDEX)], capture_output=True, text=True, check=True).stdout
    assert out.count('"tested"') == 1 and '"tested":["few"]' in out   # a new key would restart every saved alert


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
