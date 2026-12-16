"""RMVP-SCAN (2026-12-16) in docs/index.html: Themes -> Leaders "Under RMVP pivot" screen.

theme_radar.py schema 6 adds today-only name fields rmvp (% the close sits under the nearest live
RMVP pivot), rmvpa (ATR), rmvpe (1 = pivot compressed on the 21EMA), rmvpf (1 = coil forming).
Node only (no browser): rmvpScanAvailable, rmvpText, leaderPass / leaderEligible / leaderSeriesKey
with the RMVP toggles, leaderGroups, and the Guide entry.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const fns = eval('const LEADERS_MIN_NAMES = 5; const LEADERS_MIN_SCHEMA = 4; const RS_LINE_MIN_SCHEMA = 5; const RMVP_SCAN_MIN_SCHEMA = 6; const state = {};'
  + grab('    function radarName(', '    // "How the theme unfolds"')
  + grab('    function leaderPass(', '    function loadLeadersPrefs(')
  + ';({rmvpScanAvailable, rmvpText, leaderPass, leaderEligible, leaderSeriesKey, leaderGroups})');
const [fn, args] = JSON.parse(process.argv[2]);
const out = fns[fn](...args);
console.log(JSON.stringify(out === undefined ? null : out));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


FIELDS = ["r3", "r10", "dv", "vr", "x21", "list", "burst", "bonde", "surge", "rs", "tt", "h52", "nh",
          "ttm", "tts", "rsl", "rmvp", "rmvpa", "rmvpe", "rmvpf"]


def _n(rs, rmvp=None, rmvpa=None, rmvpe=None, rmvpf=None):
    return [1.0, 2.0, 200.0, 1.0, 3.0, "L", 0, 0, 0, rs, 8, -3.0, 0, 255, 30, 0, rmvp, rmvpa, rmvpe, rmvpf]


NAMES = {
    "TIGHT": _n(95, 1.4, 0.31, 1, 1),     # 1.4% under, on the 21EMA, forming
    "MID": _n(90, 2.6, 0.8, 0, 0),
    "FAR": _n(85, 4.8, 1.9, 1, 0),
    "NONE": _n(80),                       # no live pivot within the scan range
}
DATA = {"schema": 6, "dates": ["2026-12-15"], "name_fields": FIELDS, "names": NAMES,
        "baskets": {"industry": {"Semis": {"members": list(NAMES), "tt": [4], "tt_n": [4]}}}}
OFF = {"ttMin": 0, "newMax": 0, "rsMin": 0, "offHigh": 0, "dvMin": 0, "nh": False, "burst": False,
       "bonde": False, "surge": False, "rsl": False, "rslp": False, "rmvp": False, "rmvpPct": 3, "rmvpe": False}


def _row(sym):
    return dict(zip(FIELDS, NAMES[sym]))


def test_scan_available_only_on_schema_6_with_the_field():
    assert _run("rmvpScanAvailable", DATA) is True
    assert _run("rmvpScanAvailable", {**DATA, "schema": 5}) is False
    assert _run("rmvpScanAvailable", {**DATA, "name_fields": FIELDS[:-4]}) is False
    assert _run("rmvpScanAvailable", None) is False


def test_rmvp_text_is_facts_only():
    assert _run("rmvpText", _row("TIGHT")) == "RMVP −1.4% · 0.3 ATR · on 21EMA · forming"
    assert _run("rmvpText", _row("MID")) == "RMVP −2.6% · 0.8 ATR"
    assert _run("rmvpText", _row("NONE")) == ""
    assert _run("rmvpText", None) == ""


def test_leader_pass_distance_and_21ema_sub_toggle():
    on = {**OFF, "rmvp": True}
    assert [s for s in NAMES if _run("leaderPass", _row(s), on)] == ["TIGHT", "MID"]            # default 3%
    assert [s for s in NAMES if _run("leaderPass", _row(s), {**on, "rmvpPct": 2})] == ["TIGHT"]
    assert [s for s in NAMES if _run("leaderPass", _row(s), {**on, "rmvpPct": 5})] == ["TIGHT", "MID", "FAR"]
    assert [s for s in NAMES if _run("leaderPass", _row(s), {**on, "rmvpPct": 5, "rmvpe": True})] == ["TIGHT", "FAR"]
    # the 21EMA sub-toggle does nothing without the RMVP toggle
    assert [s for s in NAMES if _run("leaderPass", _row(s), {**OFF, "rmvpe": True})] == list(NAMES)


def test_rmvp_screen_is_today_only_and_all_names_eligible():
    assert _run("leaderSeriesKey", {**OFF, "rmvp": True}) is None
    assert _run("leaderSeriesKey", {**OFF, "ttMin": 8, "rmvp": True}) is None   # would be 'tt' without it
    assert _run("leaderSeriesKey", {**OFF, "ttMin": 8}) == "tt"
    assert _run("leaderEligible", _row("NONE"), {**OFF, "rmvp": True}) is True


def test_leader_groups_counts_rmvp_names():
    rows = _run("leaderGroups", DATA, "industry", {**OFF, "rmvp": True, "rmvpPct": 5}, 5)
    semis = rows[0]
    assert [x["sym"] for x in semis["pass"]] == ["TIGHT", "MID", "FAR"]
    assert semis["eligible"] == 4 and semis["series"] is None and semis["delta"] is None


def test_guide_entry_lists_themes_tab():
    src = INDEX.read_text()
    i = src.index("{ id: 'rmvp',")
    assert "tabs: ['lookup', 'picks', 'themes']" in src[i:i + 120]
    assert "Under RMVP pivot" in src[i:i + 1400]
