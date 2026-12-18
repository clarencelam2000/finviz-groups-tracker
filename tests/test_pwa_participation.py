"""
Participation view (THEME-BREADTH): thrust and broad-thrust detection in docs/index.html.

Runs the page's own partThrustIdx() / partEpisodes() / partLast() under Node, extracted verbatim
(same approach as test_pwa_pick_filters.py), so no browser is needed. Skipped without `node`.
"""

import json
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const [thr, eps, last, lastIdx, first, size, cov] = eval(
    grab('const PART_THRUST_LO', '    // Thresholds for the Rotation view')
  + grab('function partThrustIdx', '    async function loadParticipation')
  + ';[partThrustIdx, partEpisodes, partLast, partLastIdx, partThrustFirst, partSize, partCoverage]');
const inp = JSON.parse(process.argv[2]);
const out = {};
for (const [k, v] of Object.entries(inp.thrust || {})) out[k] = thr(v);
if (inp.data) out.episodes = inp.min === undefined ? eps(inp.data).episodes : eps(inp.data, inp.min).episodes;
if (inp.first) out.first = first(inp.first.data, inp.first.date, inp.first.min);
if (inp.size) out.size = inp.size.map(size);
if (inp.cov) out.cov = cov(inp.cov);
out.last = last([1, null, 3, null]);
out.lastNone = last([null]);
out.lastIdx = lastIdx([1, null, 3, null]);
out.lastIdxNone = lastIdx([null]);
console.log(JSON.stringify(out));
"""


def _run(inp):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(inp)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _dates(n, start=date(2026, 6, 1)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def test_thrust_low_then_high_fires_once_with_cooldown():
    series = [50] * 10 + [25] + [50] * 5 + [75] + [80] * 5 + [20] + [75]
    out = _run({"thrust": {"a": series}})
    # fires at index 16; the second low→high at index 23 is inside the 15-row cooldown
    assert out["a"] == [16]


def test_thrust_needs_recent_low():
    # Low was 12 rows earlier: outside the 10-row look-back → no thrust
    series = [25] + [50] * 11 + [75] + [50] * 3
    assert _run({"thrust": {"a": series}})["a"] == []


def test_thrust_skips_null_rows():
    # Nulls are skipped, not counted: positions are over the non-null rows.
    series = [50] * 10 + [25, None, None, 75]
    assert _run({"thrust": {"a": series}})["a"] == [13]


def test_part_last():
    out = _run({"thrust": {}})
    assert out["last"] == 3 and out["lastNone"] is None
    # A row whose newest value is older than the newest date must show its own as-of date.
    assert out["lastIdx"] == 2 and out["lastIdxNone"] == -1


def test_broad_episode_and_early_thrusters():
    n = 40
    dates = _dates(n)
    flat = [50] * n
    thrusting = [50] * 20 + [20] + [50] * 3 + [80] * 16  # thrust at index 24
    late = [50] * 30 + [20] + [80] * 9                    # thrust at index 31
    baskets = {
        "A": {"n": 20, "b10": flat, "b21": thrusting},
        "B": {"n": 20, "b10": flat, "b21": thrusting},
        "C": {"n": 20, "b10": flat, "b21": late},
        "D": {"n": 20, "b10": flat, "b21": flat},
        "E": {"n": 20, "b10": flat, "b21": flat},
        "F": {"n": 20, "b10": flat, "b21": flat},
        "G": {"n": 20, "b10": flat, "b21": flat},
        "H": {"n": 20, "b10": flat, "b21": flat},
        "Thin": {"n": 9, "b10": flat, "b21": thrusting},  # below the default Min stocks (15)
    }
    ep = _run({"data": {"dates": dates, "baskets": baskets}})["episodes"]
    # 2 of 8 eligible (25%) thrust on index 24 → one episode; C's later thrust is within the gap.
    assert len(ep) == 1
    assert ep[0]["idx"] == 24 and ep[0]["hit"] == 2 and ep[0]["eligible"] == 8
    assert ep[0]["early"] == ["A", "B"]


def test_no_episode_below_share():
    n = 40
    dates = _dates(n)
    flat = [50] * n
    thrusting = [50] * 20 + [20] + [50] * 3 + [80] * 16
    baskets = {"A": {"n": 20, "b10": flat, "b21": thrusting}}
    baskets.update({f"F{i}": {"n": 20, "b10": flat, "b21": flat} for i in range(9)})
    assert _run({"data": {"dates": dates, "baskets": baskets}})["episodes"] == []


def test_empty_data():
    assert _run({"data": {"dates": [], "baskets": {}}})["episodes"] == []


def test_eligibility_follows_passed_min():
    n = 40
    dates = _dates(n)
    flat = [50] * n
    thrusting = [50] * 20 + [20] + [50] * 3 + [80] * 16  # thrust at index 24
    baskets = {"T": {"n": 10, "b10": flat, "b21": thrusting}}
    baskets.update({f"L{i}": {"n": 20, "b10": flat, "b21": flat} for i in range(3)})
    d = {"dates": dates, "baskets": baskets}
    # min 8: T counts -> 1 of 4 (25%) = an episode. min 15 (and the default): T is excluded.
    ep = _run({"data": d, "min": 8})["episodes"]
    assert len(ep) == 1 and ep[0]["hit"] == 1 and ep[0]["eligible"] == 4 and ep[0]["early"] == ["T"]
    assert _run({"data": d, "min": 15})["episodes"] == []
    assert _run({"data": d})["episodes"] == []


def test_thrust_first_for_themes_uses_window_and_min():
    n = 40
    dates = _dates(n)
    flat = [50] * n
    early = [50] * 20 + [20] + [50] * 3 + [80] * 16     # thrust at index 24
    old = [20] + [80] * 39                               # thrust at index 10 (> 21 days before 31)
    after = [50] * 34 + [20] + [80] * 5                  # thrust at index 35 (after the date)
    data = {"dates": dates, "baskets": {
        "Early": {"n": 20, "b10": flat, "b21": early},
        "Old": {"n": 20, "b10": flat, "b21": old},
        "After": {"n": 20, "b10": flat, "b21": after},
        "Thin": {"n": 9, "b10": flat, "b21": early},
        "Flat": {"n": 20, "b10": flat, "b21": flat}}}
    out = _run({"first": {"data": data, "date": dates[31], "min": 15}})
    assert out["first"] == ["Early"]
    out8 = _run({"first": {"data": data, "date": dates[31], "min": 8}})
    assert out8["first"] == ["Early", "Thin"]
    assert _run({"first": {"data": {"dates": [], "baskets": {}}, "date": dates[0], "min": 8}})["first"] == []


def test_part_size_uses_steady_count_and_coverage_flags_thin_read():
    # BREADTH-NULL-LAST: 12/17 priced 29 of Aerospace's 40 names; the filter keeps 40.
    out = _run({"size": [{"n": 29, "nn": [40, 40, 40, 29]}, {"n": 12}, {"n": 5, "nn": [None, 5]}],
                "cov": {"dates": ["a", "b"], "baskets": {"X": {"nn": [40, 29]}, "Y": {"nn": [20, 18]}}}})
    assert out["size"] == [40, 12, 5]
    assert out["cov"] == {"last": 47, "prev": 60, "share": 47 / 60}


def test_broad_thrust_eligibility_survives_a_thin_last_session():
    dates = _dates(30)
    up = [20.0] * 20 + [80.0] * 10
    base = {"dates": dates, "baskets": {f"G{i}": {"n": 10, "nn": [40] * 29 + [10], "b21": up} for i in range(4)}}
    assert len(_run({"data": base, "min": 35})["episodes"]) == 1
