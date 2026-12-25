"""POSITIONS-HEALTH (2026-12-25): the leader-health line on a Positions card (Node, no browser) and the radar's `sp`, the score at
the close before. Numbers are the study's file; shown only for a held leader in a 15% pullback."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
sys.path.insert(0, str(ROOT / "scripts"))

import leader_health as lh  # noqa: E402

STUDY = json.loads((ROOT / "knowledge" / "leader_greens" / "position_health.json").read_text())
_HARNESS = r"""
const fs = require('fs'), s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── LEADER-HEALTH (owner yes, 2026-12-24)'), b = s.indexOf('    // ── RECLAIM-CARD (owner yes, 2026-12-23)');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const state = {}, window = {};
function guideInfoBtn(id) { return '<i data-guide="' + id + '"></i>'; }
const api = eval(grabFn('escapeHtml') + grabFn('_rlPx') + grabFn('_rlDay') + s.slice(a, b) + ';({posHealthHtml, POSITION_HEALTH})');
const [fn, args] = JSON.parse(process.argv[2]), v = api[fn];
console.log(JSON.stringify(typeof v === 'function' ? v(...args) : v));
"""


def _js(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _line(**it):
    h = _js("posHealthHtml", {"sc": 2, "sp": 3, "dep": -12.4, "bd": "2026-12-01", **it}, "ABC")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)), h


def _pct(x):
    return f"{int(x * 100 + 0.5)}%"


def test_numbers_are_the_studys():
    assert _js("POSITION_HEALTH") == STUDY


def test_the_line_compares_leaders_at_the_same_distance():
    t, h = _line()
    i = STUDY["bands"].index([10, 15])
    c = STUDY["cells"][i]
    assert "Leader health +2 , was +3 the close before" in t and "Since its 15% drop on Dec 1, now 12% under its peak." in t
    assert f"leaders 10–15% under their peak at +2 made a new high within 120 sessions {_pct(c['2'])} of the time; at −2 {_pct(c['-2'])}, all scores {_pct(STUDY['all'][i])}." in t
    assert "Stocks that later sank are missing, so these shares read high." in t
    assert "Against SPY the scores differed little outside 2020 and 2025." in t
    assert not re.search(r"\b(sell|skip|avoid|hold off|size|reduce|exit now|wait)\b", t, re.I) and not re.search(r"-(emerald|green|rose|red)-\d", h) and "—" not in t


def test_no_change_an_old_file_a_thin_cell_and_no_pullback():
    assert "same as the close before" in _line(sp=2)[0]
    assert "close before" not in _line(sp=None)[0]
    assert "within 5% of their peak" in _line(dep=-0.4)[0] and "30%+ under" in _line(dep=-44)[0]
    assert "-2" not in STUDY["cells"][0] and "too few leaders within 5% of their peak at −2 to read; at all scores" in _line(sc=-2, dep=-1)[0]
    for it in (None, {"dep": -16}, {"sc": 2}):
        assert _js("posHealthHtml", it, "ABC") == ""
    src = INDEX.read_text()
    assert src.index("${posFactsHtml(p.ticker)}") < src.index("posHealthHtml(b.items[_lhKey(p.ticker)]")


def test_every_level_and_distance_renders():
    for s in range(-2, 4):
        for d in (0, 4.96, 7, 12, 17, 25, 60):
            t = _line(sc=s, dep=-d)[0]
            assert "undefined" not in t and "NaN" not in t and "Leader health" in t


def test_the_radar_item_carries_the_score_a_close_before():
    """item()["sp"] = the score item() gave the session before, on a made-up leader that broke 15%."""
    n = 420
    up = 20 * np.exp(np.linspace(0, 1.6, n - 30))
    c = np.r_[up, up[-1] * np.linspace(0.97, 0.70, 30)]
    idx = pd.bdate_range(end="2026-12-24", periods=n)
    f = lambda x: pd.DataFrame({"LEAD": x, **{f"P{k}": 30 + k + np.sin(np.arange(n) / 9 + k) for k in range(4)}}, index=idx)  # noqa: E731
    C = f(c)
    rs = pd.DataFrame(50.0, index=idx, columns=C.columns)
    rs["LEAD"] = np.r_[np.full(n - 12, 95.0), np.linspace(94, 60, 12)]
    F = lh.frames(C, C * 1.01, C * 0.99, pd.DataFrame(5e6, index=idx, columns=C.columns), C)
    R = rs.to_numpy(float)
    ev = lh.all_breaks(F, R)[0][-1]
    items = [lh.item(F, R, 0, ev, e, {}) for e in range(ev[0], n)]
    assert [x["sp"] for x in items[1:]] == [x["sc"] for x in items[:-1]] and len({x["sc"] for x in items}) > 1
