"""CHART-VOL (2026-12-24): volume against its average on the price chart (docs/index.html), run in node."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"
_HARNESS = r"""
const s = require('fs').readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── CHART-VOL (2026-12-24)'), b = s.indexOf('    // Zoomed into the past, the gaps, pivots', a);
const grab = f => { const i = s.indexOf('\n    function ' + f + '('); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const pcDay = (m, i) => m.d[i], guideInfoBtn = () => '';
const [fn, args] = JSON.parse(process.argv[2]);
const api = eval(s.slice(s.indexOf('    const NYSE_HOLIDAYS = '), s.indexOf('    // Local-calendar date ->')) + grab('barsLastIsOpen') + grab('weekMonday') + s.slice(a, b) + ';({pcBarOpen, nyseNextSession, pcVolume, pcVolX, pcVolReadHtml, pcVolLegendHtml})');
console.log(JSON.stringify(api[fn](...args)));
"""


def _js(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _view(v, pct, **k):
    n = len(pct)
    return {"from": len(v) - n, "n": n, "v": v[-n:], "pct": pct, "d": [f"d{i}" for i in range(n)], **k}


def test_multiple_uses_the_sessions_before_and_not_the_day_itself():
    v = [100] * 20 + [300, 110]
    r = _js("pcVolume", {"v": v}, _view(v, [1, -1]))
    assert r["avg"][0] == 100 and r["x"][0] == 3 and r["avg"][1] == 110 and r["x"][1] == 1


def test_most_volume_up_and_down_go_by_the_close():
    v = [100] * 20 + [500, 200, 900, 150]
    r = _js("pcVolume", {"v": v}, _view(v, [2, 3, 0, -1]))      # an unchanged close is neither
    assert (r["up"], r["down"]) == (0, 3)
    assert _js("pcVolume", {"v": v}, _view(v, [2, 3, 1, 1]))["down"] == -1


def test_new_listing_and_blank_days_have_no_average():
    v = [100] * 14 + [500]
    assert _js("pcVolume", {"v": v}, _view(v, [1]))["x"] == [None]
    gap = [100] * 10 + [0] * 5 + [100] * 5 + [500]                      # 15 of 20 is enough
    assert _js("pcVolume", {"v": gap}, _view(gap, [1]))["x"] == [5]
    dead = [100] * 20 + [0]
    assert _js("pcVolume", {"v": dead}, _view(dead, [1]))["x"] == [None]


def test_weekly_uses_ten_weeks_and_intraday_none():
    v = [100] * 10 + [200]
    r = _js("pcVolume", {"v": v}, _view(v, [1], wk=True))
    assert r["k"] == 10 and r["x"] == [2] and _js("pcVolume", {"v": v}, _view(v, [1], m5=True)) is None


def test_read_and_legend():
    v = [100] * 20 + [180, 1450]
    m = _view(v, [1, -1])
    m["vol"] = _js("pcVolume", {"v": v}, m)
    assert "1.8× avg</span>" in _js("pcVolReadHtml", m, 0)
    assert "14× avg so far" in _js("pcVolReadHtml", {**m, "volOpen": True}, 1)
    leg = _js("pcVolLegendHtml", m)
    assert "up d0 1.8×" in leg and "down d1 14×" in leg
    assert _js("pcVolReadHtml", {**m, "vol": None}, 0) == "" == _js("pcVolLegendHtml", {**m, "vol": None})


def test_so_far_follows_the_real_close():
    at = lambda t: int(__import__("datetime").datetime.fromisoformat(t).timestamp() * 1000)
    assert _js("pcBarOpen", "2026-12-23", False, at("2026-12-23T15:59:00-05:00")) is True
    assert _js("pcBarOpen", "2026-12-23", False, at("2026-12-23T16:01:00-05:00")) is False
    assert _js("pcBarOpen", "2026-12-24", False, at("2026-12-24T13:01:00-05:00")) is False       # 1 PM close
    assert _js("pcBarOpen", "2026-12-21", True, at("2026-12-23T20:00:00-05:00")) is True         # Thursday still to come
    assert _js("pcBarOpen", "2026-12-21", True, at("2026-12-24T13:01:00-05:00")) is False        # Friday is Christmas
    assert _js("pcBarOpen", "2026-12-14", True, at("2026-12-23T12:00:00-05:00")) is False
    assert _js("nyseNextSession", "2026-12-24") == "2026-12-28"


def test_early_closes_match_the_scheduler():
    get = lambda p: re.findall(r"\d{4}-\d\d-\d\d", re.search(r"NYSE_EARLY_CLOSES = new Set\(\[(.*?)\]", (INDEX.parent.parent / p).read_text(), re.S).group(1))
    assert get("docs/index.html") == get("worker-cron/src/routing.js")
