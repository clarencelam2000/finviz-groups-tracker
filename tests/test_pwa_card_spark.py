"""
Rank path on Movers / Momentum cards (CARD-RANK-SPARK, 2026-12-14): rankPathPoints() in
docs/index.html, extracted verbatim and run in Node.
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
const fns = eval('const RANK_CHART_TOP_FRACTION = 0.25;'
  + grab('    function rankPathPoints(', '    function cardRankSpark(') + ';({rankPathPoints})');
const [vals, n, points] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(fns.rankPathPoints(vals, n, points, 56, 20)));
"""


def _pts(vals, n, points):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([vals, n, points])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_fixed_scale_rank_one_on_top():
    m = _pts([144, 1], 144, 21)
    assert m["N"] == 144
    (x0, y0), (x1, y1) = m["pts"]
    assert (x0, x1) == (2, 54)            # padded 2px each side
    assert y0 == 18 and y1 == 2           # rank 144 at the bottom, rank 1 at the top
    assert (m["first"], m["last"]) == (144, 1)
    assert m["yTopCut"] == pytest.approx(2 + (36.5 - 1) / 143 * 16, abs=0.05)


def test_takes_last_points_and_keeps_slots_for_gaps():
    m = _pts([9, 9, 5, None, 3], 10, 3)    # last 3 = [5, None, 3]
    assert [p[0] for p in m["pts"]] == [2, 54]
    assert (m["first"], m["last"]) == (5, 3)


def test_needs_two_values():
    assert _pts([], 10, 5) is None
    assert _pts([None, 4], 10, 5) is None
