"""
Radar order (RADAR-ORDER, 2026-12-15): docs/index.html radarOrder() / basketReturn(), run in Node.

Owner report: Semiconductors (1M -12.6%, 32 of 38 stocks Lagging) sat 2nd on the ⚡ sort with two
bursting names, and Insurance - Life (1M -14.5%, 14 of 14 Lagging) 2nd on Oliver Kell's ◆ sort
with two volume surges. A group that fails both relative strength (1M under the median group's)
and absolute trend (most stocks Lagging) now sorts after every other group.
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
const [order, facts, ret] = eval(
    grab('const RADAR_MIN_NAMES', '    // Thresholds for the Rotation view')
  + grab('function radarFacts', '    // "How the theme unfolds" chart')
  + ';[radarOrder, radarFacts, basketReturn]');
const inp = JSON.parse(process.argv[2]);
const rows = Object.entries(inp.baskets).map(([name, b]) => ({ name, b, f: facts(b) }));
const out = order(rows, inp.sort).map(r => ({ name: r.name, weak: r.weak, small: r.small, ret: r.ret }));
console.log(JSON.stringify({ rows: out, ret: inp.retOf ? ret(inp.baskets[inp.retOf], inp.win) : null }));
"""

node_only = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _run(baskets, sort, **kw):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps({"baskets": baskets, "sort": sort, **kw})],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _b(burst=0, surge=0, lead=5, lag=2, n=10, ret1m=0.0, sessions=30):
    """A basket whose idx moved ret1m % over the last 21 sessions; today's counts as given."""
    idx = [100.0] * (sessions - 21) + [100.0 + ret1m * (i + 1) / 21 for i in range(21)]
    z = [0] * sessions
    return {"n": [n] * sessions, "lead_n": [n] * sessions, "burst": z[:-1] + [burst], "surge": z[:-1] + [surge],
            "bonde": z, "lead": [lead] * sessions, "lag": [lag] * sessions, "idx": idx}


@node_only
def test_weak_group_with_movers_sorts_after_healthy_groups():
    baskets = {
        "Semis": _b(burst=2, lead=4, lag=32, n=38, ret1m=-12.6),
        "Biotech": _b(burst=2, lead=27, lag=8, n=39, ret1m=7.3),
        "Airlines": _b(burst=1, lead=6, lag=5, n=13, ret1m=0.1),
        "Flat": _b(burst=0, lead=5, lag=3, n=12, ret1m=1.0),
        "Down but not lagging": _b(burst=0, lead=4, lag=4, n=12, ret1m=-8.0),
    }
    rows = _run(baskets, "burst")["rows"]
    names = [r["name"] for r in rows]
    assert names[0] == "Biotech" and names[1] == "Airlines"
    assert names[-1] == "Semis" and rows[-1]["weak"] is True
    # One fail alone (bottom-half 1M but not mostly Lagging) is not demoted.
    assert not next(r for r in rows if r["name"] == "Down but not lagging")["weak"]


@node_only
def test_kell_surges_in_a_lagging_group_sort_last():
    baskets = {
        "Life Insurance": _b(surge=2, lead=0, lag=14, n=14, ret1m=-14.5),
        "Biotech": _b(surge=2, lead=27, lag=8, n=39, ret1m=7.3),
        "Telecom": _b(surge=1, lead=20, lag=6, n=36, ret1m=2.3),
        "Quiet": _b(surge=0, lead=6, lag=3, n=12, ret1m=0.5),
    }
    names = [r["name"] for r in _run(baskets, "surge")["rows"]]
    assert names == ["Biotech", "Telecom", "Quiet", "Life Insurance"]


@node_only
def test_lagging_but_above_median_return_is_not_weak():
    # Strong 1M (top half) with most names Lagging = a fresh turn, keeps its place.
    baskets = {"Turning": _b(burst=3, lead=1, lag=9, n=10, ret1m=9.0),
               "A": _b(burst=1, ret1m=1.0), "B": _b(burst=0, ret1m=-1.0)}
    rows = _run(baskets, "burst")["rows"]
    assert rows[0]["name"] == "Turning" and rows[0]["weak"] is False


@node_only
def test_leading_share_puts_small_baskets_last():
    baskets = {"Tiny": _b(lead=4, lag=0, n=4, ret1m=2.0), "Big": _b(lead=20, lag=5, n=30, ret1m=1.0),
               "Mid": _b(lead=5, lag=3, n=10, ret1m=0.0)}
    rows = _run(baskets, "lead")["rows"]
    assert [r["name"] for r in rows] == ["Big", "Mid", "Tiny"] and rows[-1]["small"] is True


@node_only
def test_zero_count_ties_go_to_stronger_return_and_big_baskets_first():
    baskets = {"Small strong": _b(n=4, lead=2, lag=1, ret1m=9.0), "Big strong": _b(n=30, lead=15, lag=5, ret1m=5.0),
               "Big weaker": _b(n=30, lead=15, lag=5, ret1m=2.0)}
    names = [r["name"] for r in _run(baskets, "burst")["rows"]]
    assert names == ["Big strong", "Big weaker", "Small strong"]


@node_only
def test_one_month_sort_and_a_to_z_ignore_demotion():
    baskets = {"Semis": _b(lead=4, lag=32, n=38, ret1m=-12.6), "Up": _b(ret1m=3.0), "Down": _b(ret1m=-2.0)}
    assert [r["name"] for r in _run(baskets, "ret")["rows"]] == ["Up", "Down", "Semis"]
    assert [r["name"] for r in _run(baskets, "name")["rows"]] == ["Down", "Semis", "Up"]


@node_only
def test_basket_return_window_and_missing_history():
    b = _b(ret1m=10.0)
    assert abs(_run({"X": b}, "burst", retOf="X", win=21)["ret"] - 10.0) < 1e-9
    short = _b(sessions=10)
    out = _run({"X": short}, "burst", retOf="X", win=21)
    assert out["ret"] is None and out["rows"][0]["weak"] is False
