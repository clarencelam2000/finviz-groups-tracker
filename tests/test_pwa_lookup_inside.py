"""
Lookup "Inside this group" + "This stock" pure helpers (LOOKUP-INSIDE / LOOKUP-SETUP,
2026-12-14) in docs/index.html: groupParticipation(), groupMembersInfo(), computeStockSetup().

Runs the page's own functions under Node, extracted verbatim (same approach as
test_pwa_tape_history.py), so no browser is needed. Skipped without `node`.
"""

import json
import math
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
const fns = eval(
    grab('const PART_THRUST_LO', '    //  - Broad thrust')
  + 'const TAPE_PART_CHANGE_SESSIONS = 5;'
  + grab('function partThrustIdx', 'const _partDay')
  + grab('function partLastIdx', '\n    }\n') + '\n}\n'
  + grab('    const SETUP_EMA_MIN_BARS', '    // Finviz-shaped row from a setup')
  + grab('    function groupParticipation(', '    async function loadIndustryMembers')
  + ';({groupParticipation, groupMembersInfo, computeStockSetup})');
const inp = JSON.parse(process.argv[2]);
const out = {};
for (const [k, [fn, ...args]] of Object.entries(inp)) {
  if (fn === 'groupMembersInfo') args[2] = new Set(args[2]);
  out[k] = fns[fn](...args);
}
console.log(JSON.stringify(out));
"""


def _run(calls):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(calls)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


# ── groupParticipation ───────────────────────────────────────────────────────

def _breadth():
    dates = [f"2026-11-{d:02d}" for d in range(2, 26)]  # 24 sessions (weekends ignored: dates are labels)
    # A: low (≤30) for 12 sessions, then 75+ → thrust on index 12.
    a21 = [25.0] * 12 + [75.0] * 12
    b21 = [50.0] * 23 + [None]   # B has no read on the newest date
    return {"dates": dates, "baskets": {
        "A": {"n": 20, "b21": a21, "b10": [40.0] * 24},
        "B": {"n": 10, "b21": b21, "b10": [60.0] * 23 + [None]},
    }}


def test_single_industry_reads_latest_change_and_thrust():
    out = _run({"p": ["groupParticipation", _breadth(), ["A"]]})["p"]
    assert out["now21"] == 75 and out["now10"] == 40 and out["n"] == 20
    assert out["prev21"] == 75          # 5 sessions earlier is also after the jump
    assert out["lastThrust"] == "2026-11-14" and out["thrustAgo"] == 11
    assert out["stale"] is False
    assert len(out["series21"]) == 24


def test_several_industries_are_member_weighted_and_skip_missing_values():
    p = _run({"p": ["groupParticipation", _breadth(), ["A", "B"]]})["p"]
    # Newest date: only A has a value → 75. A session before: (25*20 + 50*10)/30 on early dates.
    assert p["now21"] == 75
    assert math.isclose(p["series21"][0], (25 * 20 + 50 * 10) / 30)
    assert p["lastThrust"] is None      # thrust is defined per industry only
    assert p["n"] == 30


def test_stale_and_unknown_names():
    out = _run({"b": ["groupParticipation", _breadth(), ["B"]],
                "none": ["groupParticipation", _breadth(), ["Nope"]],
                "empty": ["groupParticipation", {"dates": [], "baskets": {}}, ["A"]]})
    assert out["b"]["stale"] is True and out["b"]["asOf"] == "2026-11-24"
    assert out["none"] is None and out["empty"] is None


# ── groupMembersInfo ─────────────────────────────────────────────────────────

def test_members_mark_picks_and_symbol_position():
    out = _run({"m": ["groupMembersInfo", ["NVDA", "TSM", "AVGO", "MU"], "AVGO", ["MU", "XYZ"]],
                "absent": ["groupMembersInfo", ["NVDA"], "CRDO", []],
                "empty": ["groupMembersInfo", None, None, []]})
    m = out["m"]
    assert [x["ticker"] for x in m["list"]] == ["NVDA", "TSM", "AVGO", "MU"]
    assert m["symbolPos"] == 3 and m["picks"] == 1 and m["list"][3]["pick"] is True
    assert out["absent"]["symbolPos"] is None
    assert out["empty"]["total"] == 0


# ── computeStockSetup ────────────────────────────────────────────────────────

def _bars(closes, start_day=1, vol=1000):
    n = len(closes)
    d = [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(start_day - 1, start_day - 1 + n)]
    return {"d": d, "o": closes, "h": [c + 1 for c in closes], "l": [c - 1 for c in closes],
            "c": closes, "v": [vol] * (n - 1) + [vol * 2]}


def test_short_history_returns_null_and_mas_need_their_length():
    out = _run({"short": ["computeStockSetup", _bars([10.0] * 21)],
                "mid": ["computeStockSetup", _bars([10.0 + i * 0.1 for i in range(60)])]})
    assert out["short"] is None
    mid = out["mid"]
    assert mid["vsMa"]["sma200"] is None and mid["vsMa"]["ema21"] is None   # < 63 bars
    assert mid["vsMa"]["sma50"] is not None and mid["stage2"] is None


def test_flat_series_math():
    # Constant close 100, high/low ±1 → TR = 2 every bar → Wilder ATR = 2.
    out = _run({"s": ["computeStockSetup", _bars([100.0] * 260)]})["s"]
    assert math.isclose(out["atr"], 2.0)
    assert math.isclose(out["atrPct"], 2.0)
    for k in ("ema21", "sma20", "sma50", "sma200"):
        assert math.isclose(out["vsMa"][k]["pct"], 0, abs_tol=1e-9)
    assert math.isclose(out["offHigh"], (100 / 101 - 1) * 100)
    assert math.isclose(out["relVol"], 2.0)                  # last bar has double volume
    assert out["stage2"] is False                             # close == MAs is not above
    assert out["dayPct"] == 0
    assert len(out["spark"]["c"]) == 120


def test_uptrend_stage2_ext50_and_returns_vs_spy():
    closes = [50.0 + i * 0.5 for i in range(260)]
    spy = _bars([400.0 + i * 0.4 for i in range(260)])
    s = _run({"s": ["computeStockSetup", _bars(closes), spy]})["s"]
    assert s["stage2"] is True
    sma50 = sum(closes[-50:]) / 50
    assert math.isclose(s["vsMa"]["sma50"]["level"], sma50)
    assert math.isclose(s["ext50"], (closes[-1] - sma50) / s["atr"])
    one_mo = s["returns"][0]
    exp = (closes[-1] / closes[-22] - 1) * 100
    exp_spy = (spy["c"][-1] / spy["c"][-22] - 1) * 100
    assert one_mo["label"] == "1mo"
    assert math.isclose(one_mo["ret"], exp) and math.isclose(one_mo["vs"], exp - exp_spy)


def test_returns_without_spy_or_matching_dates():
    closes = [50.0 + i for i in range(80)]
    other = _bars([1.0] * 80, start_day=200)   # no shared dates
    out = _run({"none": ["computeStockSetup", _bars(closes)],
                "miss": ["computeStockSetup", _bars(closes), other]})
    assert out["none"]["returns"][0]["vs"] is None
    assert out["miss"]["returns"][0]["spy"] is None
    assert out["none"]["returns"][1]["ret"] is not None      # 63 sessions back exists in 80 bars
