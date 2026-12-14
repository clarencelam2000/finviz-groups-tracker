"""
Participation on the Lookup rank chart and the Movers/Momentum cards (RANK-CHART-PART /
CARD-PART, 2026-12-14) in docs/index.html.

Node only: rankChartParticipation() and cardPart()/cardPartText() extracted verbatim, with the
groupParticipation() helpers they call. The chart panel itself is covered in the browser by
test_pwa_rank_chart.py.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const inp = JSON.parse(process.argv[2]);
const state = inp.state;
const fns = eval(
    grab('const PART_THRUST_LO', '    //  - Broad thrust')
  + 'const TAPE_PART_CHANGE_SESSIONS = 5;'
  + grab('function partThrustIdx', 'const _partDay')
  + grab('function partLastIdx', '\n    }\n') + '\n}\n'
  + grab('    function groupParticipation(', '    // groupMembersInfo(')
  + grab('    function rankChartParticipation(', '    function rankChartRangeKey(')
  + grab('    function cardPart(', '    // Load participation once')
  + ';({rankChartParticipation, cardPart, cardPartText})');
const out = {};
for (const [k, [fn, ...args]] of Object.entries(inp.calls)) out[k] = fns[fn](...args);
console.log(JSON.stringify(out));
"""


def _run(calls, state=None):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX),
                          json.dumps({"calls": calls, "state": state or {}})],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _breadth():
    dates = [f"2026-11-{d:02d}" for d in range(2, 26)]  # 24 labels
    a21 = [25.0] * 12 + [75.0] * 12                     # ≤30 then ≥70 → thrust at index 12
    b21 = [50.0] * 23 + [None]
    return {"dates": dates, "baskets": {
        "A": {"n": 20, "b21": a21, "b10": [40.0] * 24},
        "B": {"n": 10, "b21": b21, "b10": [60.0] * 23 + [None]},
    }}


def test_single_industry_series_and_thrust_day():
    p = _run({"p": ["rankChartParticipation", _breadth(), ["A"]]})["p"]
    assert len(p) == 24
    assert p["2026-11-02"] == {"p21": 25, "th": False}
    assert p["2026-11-14"] == {"p21": 75, "th": True}
    assert [d for d, v in p.items() if v["th"]] == ["2026-11-14"]


def test_sector_is_member_weighted_without_thrust_markers():
    p = _run({"p": ["rankChartParticipation", _breadth(), ["A", "B"]]})["p"]
    assert p["2026-11-02"]["p21"] == round((25 * 20 + 50 * 10) / 30, 1)
    assert p["2026-11-25"]["p21"] == 75               # only A has the newest value
    assert not any(v["th"] for v in p.values())       # thrust is per industry only


def test_empty_when_no_data_or_no_basket():
    out = _run({"none": ["rankChartParticipation", None, ["A"]],
                "miss": ["rankChartParticipation", _breadth(), ["Nope"]]})
    assert out == {"none": {}, "miss": {}}


def test_card_text_for_industry_and_sector():
    state = {"participationData": _breadth(), "taxonomy": {"Tech": ["A", "B"]}}
    out = _run({"ind": ["cardPartText", "A", "industries"],
                "sec": ["cardPartText", "Tech", "sectors"],
                "miss": ["cardPartText", "Nope", "industries"],
                "val": ["cardPart", "B", "industries"]}, state)
    assert out["ind"] == "75% >21EMA"
    assert out["sec"] == "75% >21EMA"
    assert out["miss"] is None
    assert out["val"] == {"v": 50, "asOf": "2026-11-24"}   # B's newest value is a session old


def test_card_text_names_the_date_when_stale():
    out = _run({"t": ["cardPartText", "B", "industries"]}, {"participationData": _breadth()})
    assert out["t"] == "50% >21EMA (11/24)"


def test_sector_with_one_industry_gets_no_thrust_when_asked():
    p = _run({"p": ["rankChartParticipation", _breadth(), ["A"], False]})["p"]
    assert not any(v["th"] for v in p.values())


def test_card_text_none_before_load_or_after_failed_load():
    for data in (None, False):
        out = _run({"t": ["cardPartText", "A", "industries"]}, {"participationData": data})
        assert out["t"] is None
