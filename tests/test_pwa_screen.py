"""
Free-form screens (SCREEN-EXT / SCREEN-RANGES / SCREEN-SCANS, 2026-12-17) in docs/index.html.

Node only: the shared SCREEN core (MA distance in ATRs or %, radar ranges, lists, saved-scan
bookkeeping) and the Leaders pieces that use it (leaderPass, normalizeLeaderScr,
leaderEffectiveScreen, leaderAnyOn, leaderSeriesKey, leaderEligible), extracted verbatim and run on
radar-shaped rows. The Picks side is in test_pwa_pick_filters.py.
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
const fns = eval('const LEADERS_MIN_NAMES = 5; const RS_LINE_MIN_SCHEMA = 5;' + grab('    const TT_CRITERIA = ', '    const LEADERS_TT_CHOICES')
  + grab('    // ── SCREEN core', '    // ── end SCREEN core')
  + grab('    function leaderPass(', '    function loadLeadersPrefs(')
  + ';({leaderPass, normalizeLeaderScr, leaderEffectiveScreen, leaderAnyOn, leaderSeriesKey, leaderEligible,'
  + ' screenExtValue, radarExtValue, screenApplyInput, scanAdvance, scanFreshCount, normalizeScanList, normalizeScreenExt})');
const [fn, args] = JSON.parse(process.argv[2]);
const out = fn === 'normalizeScanList' ? fns.normalizeScanList(args[0], x => x) : fns[fn](...args);
console.log(JSON.stringify(out === undefined ? null : out));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


OFF = {"ttMin": 0, "newMax": 0, "rsMin": 0, "offHigh": 0, "dvMin": 0, "nh": False, "burst": False,
       "bonde": False, "surge": False, "rsl": False, "rslp": False, "ext": {}, "rr": {}, "lists": []}


def _f(**kw):
    """A radarName-shaped row: close 100, ATR 2, 9 EMA 99, 21 EMA 96, 50 SMA 90 unless given."""
    base = {"r3": 1.0, "r10": 5.0, "dv": 200.0, "vr": 1.2, "x21": 4.0, "list": "L", "burst": 0, "bonde": 0,
            "surge": 0, "rs": 90, "tt": 8, "h52": -3.0, "nh": 0, "ttm": 255, "tts": 20, "rsl": -1.0,
            "c": 100.0, "atr": 2.0, "adr": 3.5, "e9": 99.0, "e21": 96.0, "s50": 90.0}
    base.update(kw)
    return base


def test_ext_value_in_atrs_and_percent():
    assert _run("screenExtValue", 100, 96, 2, "atr") == 2.0
    assert abs(_run("screenExtValue", 100, 96, 2, "pct") - (100 / 96 - 1) * 100) < 1e-9
    assert _run("screenExtValue", 94, 96, 2, "atr") == -1.0           # below the MA is negative
    assert _run("screenExtValue", 100, None, 2, "atr") is None
    assert _run("screenExtValue", 100, 96, 0, "atr") is None          # no ATR, no ATR multiple
    assert _run("screenExtValue", 100, 96, None, "pct") is not None   # % needs no ATR
    assert _run("radarExtValue", _f(), "s50", "atr") == 5.0


def test_leader_pass_ext_ranges_and_lists():
    near21 = {**OFF, "ext": {"e21": {"min": None, "max": 2.5, "unit": "atr"}}}
    assert _run("leaderPass", _f(), near21) is True                    # 2.0 ATRs
    assert _run("leaderPass", _f(c=104.0), near21) is False            # 4.0 ATRs
    assert _run("leaderPass", _f(e21=None), near21) is False           # no level: fails
    above50pct = {**OFF, "ext": {"s50": {"min": 5, "max": 15, "unit": "pct"}}}
    assert _run("leaderPass", _f(), above50pct) is True                # +11.1%
    under9 = {**OFF, "ext": {"e9": {"min": None, "max": 0, "unit": "atr"}}}
    assert _run("leaderPass", _f(c=98.0), under9) is True              # under the 9 EMA
    assert _run("leaderPass", _f(), under9) is False
    adr = {**OFF, "rr": {"adr": {"min": 3, "max": None}}}
    assert _run("leaderPass", _f(), adr) is True
    assert _run("leaderPass", _f(adr=2.0), adr) is False
    lists = {**OFF, "lists": ["L", "M"]}
    assert _run("leaderPass", _f(list="M"), lists) is True
    assert _run("leaderPass", _f(list="G"), lists) is False


def test_normalize_keeps_free_form_numbers_and_old_saves():
    old = {"ttMin": 7, "rsMin": 80, "offHigh": 15, "dvMin": 50, "nh": True}     # a pre-SCREEN save
    out = _run("normalizeLeaderScr", old)
    assert out["ttMin"] == 7 and out["rsMin"] == 80 and out["nh"] is True
    assert out["ext"] == {} and out["rr"] == {} and out["lists"] == []
    out = _run("normalizeLeaderScr", {"rsMin": "83", "offHigh": 12.5, "dvMin": -4, "ttMin": 11,
                                      "lists": ["L", "X"], "ext": {"e21": {"max": "1.5"}, "s20": {"max": 2}}})
    assert out["rsMin"] == 83 and out["offHigh"] == 12.5 and out["dvMin"] == 0   # negatives → Any
    assert out["ttMin"] == 8                                                       # capped at 8
    assert out["lists"] == ["L"]
    assert out["ext"] == {"e21": {"min": None, "max": 1.5, "unit": "atr"}}         # no 20 SMA on Leaders
    assert _run("normalizeLeaderScr", None)["ttMin"] == 8                           # default
    assert _run("normalizeLeaderScr", {"ttMin": "junk"})["ttMin"] == 8               # junk keeps the default
    assert _run("normalizeLeaderScr", {"ttMin": 0})["ttMin"] == 0                    # 0 = template off, on purpose
    bad = _run("normalizeLeaderScr", {"lists": ["toString", "L"], "ext": {"e21": {"max": 1, "unit": "toString"}}})
    assert bad["lists"] == ["L"] and bad["ext"]["e21"]["unit"] == "atr"             # built-in keys rejected


def test_older_radar_file_switches_off_what_it_cannot_answer():
    scr = {**OFF, "ext": {"e21": {"min": None, "max": 2, "unit": "atr"}}, "rr": {"adr": {"min": 3, "max": None}, "r3": {"min": 1, "max": None}}}
    eff = _run("leaderEffectiveScreen", scr, {"schema": 5, "name_fields": [], "rules": {}})
    assert eff["ext"] == {} and list(eff["rr"]) == ["r3"]
    eff = _run("leaderEffectiveScreen", scr, {"schema": 6, "name_fields": [], "rules": {}})
    assert eff["ext"] == scr["ext"] and "adr" in eff["rr"]


def test_any_on_and_series_key():
    assert _run("leaderAnyOn", OFF) is False
    assert _run("leaderAnyOn", {**OFF, "lists": ["L"]}) is True
    assert _run("leaderAnyOn", {**OFF, "ext": {"e9": {"min": None, "max": 1, "unit": "atr"}}}) is True
    assert _run("leaderSeriesKey", {**OFF, "ttMin": 8}) == "tt"
    # an MA screen has no stored history, so no count line
    assert _run("leaderSeriesKey", {**OFF, "ttMin": 8, "ext": {"e21": {"min": None, "max": 2, "unit": "atr"}}}) is None
    # an MA screen needs a close
    assert _run("leaderEligible", _f(c=None), {**OFF, "ttMin": 8, "ext": {"e21": {"min": None, "max": 2, "unit": "atr"}}}) is False


def test_apply_input_sets_bounds_units_and_toggles_lists():
    o = _run("screenApplyInput", OFF, "ext", "e21", "max", "2")
    assert o["ext"]["e21"] == {"min": None, "max": 2, "unit": "atr"}
    o = _run("screenApplyInput", o, "ext", "e21", "unit", "pct")
    assert o["ext"]["e21"]["unit"] == "pct" and o["ext"]["e21"]["max"] is None   # new unit clears the numbers
    o = _run("screenApplyInput", o, "ext", "e21", "max", "3")
    assert _run("screenApplyInput", o, "ext", "e21", "unit", "pct")["ext"]["e21"]["max"] == 3   # same unit keeps them
    o = _run("screenApplyInput", o, "ext", "e21", "max", "")
    assert _run("normalizeScreenExt", o["ext"], ["e21"]) == {"e21": {"min": None, "max": None, "unit": "pct"}}
    o = _run("screenApplyInput", o, "lists", "L", None, None)
    assert o["lists"] == ["L"]
    assert _run("screenApplyInput", o, "lists", "L", None, None)["lists"] == []


def test_scan_new_names_stay_new_all_day():
    first = _run("scanAdvance", None, "2026-12-16", ["AAA", "BBB"])
    assert first["fresh"] == []                                   # the first look marks nothing new
    nxt = _run("scanAdvance", first["seen"], "2026-12-17", ["BBB", "CCC"])
    assert nxt["fresh"] == ["CCC"]
    again = _run("scanAdvance", nxt["seen"], "2026-12-17", ["BBB", "CCC"])
    assert again["fresh"] == ["CCC"]                              # same radar date: still new
    later = _run("scanAdvance", again["seen"], "2026-12-18", ["CCC", "DDD"])
    assert later["fresh"] == ["DDD"]
    assert _run("scanFreshCount", again["seen"], "2026-12-18", ["CCC", "DDD"]) == 1


def test_scan_list_is_cleaned_and_capped():
    raw = [{"name": " Tight 21 ", "id": "a"}, {"name": ""}, "junk", {"name": "x" * 50}] + [{"name": f"n{i}"} for i in range(20)]
    out = _run("normalizeScanList", raw)
    assert out[0]["name"] == "Tight 21" and out[0]["id"] == "a"
    assert len(out[1]["name"]) == 32
    assert len(out) == 12
