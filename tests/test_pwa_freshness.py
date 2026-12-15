"""
Data-freshness label (FRESH-HOLIDAY, 2026-12-12): freshnessLabel() in docs/index.html, run under
Node with a pinned clock (no browser). Skipped without `node`.

Before this fix the label only knew weekends, so the Monday after Christmas (data from Thu Dec 24)
or the Tuesday after a Monday holiday read as a red "Stale · 4d" although no session was missed.
Also guards that the PWA's NYSE_HOLIDAYS list matches scripts/market_calendar.py's (collect.py re-exports it).
"""
import ast
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
COLLECT = ROOT / "scripts" / "market_calendar.py"  # holiday table moved out of collect.py

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const i = s.indexOf('    const NYSE_HOLIDAYS = new Set(');
const j = s.indexOf('    function pf(v)', i);
const fl = eval(s.slice(i, j) + ';freshnessLabel');
const cases = JSON.parse(process.argv[2]);
console.log(JSON.stringify(cases.map(([dataDate, nowIso]) => {
  const [y, m, d, hh] = nowIso.split(/[-T:]/).map(Number);
  return fl(dataDate, null, new Date(y, m - 1, d, hh || 9));
})));
"""


def _labels(*cases):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(cases)],
                         capture_output=True, text=True, check=True)
    return [r["text"] for r in json.loads(res.stdout)]


def test_same_day_is_current():
    assert _labels(["2026-12-11", "2026-12-11T15"])[0].startswith("Data current")


def test_weekend_after_friday():
    sat, sun, mon = _labels(["2026-12-11", "2026-12-12"], ["2026-12-11", "2026-12-13"],
                            ["2026-12-11", "2026-12-14"])
    assert sat.startswith("Weekend") and sun.startswith("Weekend") and mon.startswith("Weekend")


def test_overnight_on_a_trading_day_stays_amber_yesterday():
    assert _labels(["2026-12-14", "2026-12-15"])[0].startswith("Yesterday's data")


def test_christmas_and_new_year_gaps_are_holiday_not_stale():
    out = _labels(
        ["2026-12-24", "2026-12-25"],   # Christmas (Fri)
        ["2026-12-24", "2026-12-28"],   # Monday after: was "Stale: Dec 24 · 4d"
        ["2026-12-31", "2027-01-04"],   # Monday after New Year's Day
        ["2027-01-15", "2027-01-19"],   # Tuesday after MLK Day
    )
    assert all(t.startswith("Holiday") for t in out), out


def test_a_missed_session_is_still_stale():
    out = _labels(
        ["2026-12-10", "2026-12-14"],   # Thu data on Monday: Friday missed
        ["2026-12-10", "2026-12-13"],   # Thu data on Sunday: was "Weekend" before, Friday missed
        ["2026-12-14", "2026-12-16"],   # Mon data on Wednesday
    )
    assert all(t.startswith("Stale") for t in out), out


def _py_holidays():
    tree = ast.parse(COLLECT.read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "NYSE_HOLIDAYS":
            return set(ast.literal_eval(node.value.args[0]))
    raise AssertionError("NYSE_HOLIDAYS not found in scripts/market_calendar.py")


def test_pwa_holiday_list_matches_collect_py():
    html = INDEX.read_text()
    block = html[html.index("const NYSE_HOLIDAYS = new Set(["):]
    block = block[:block.index("]);")]
    js = set(re.findall(r"'(\d{4}-\d{2}-\d{2})'", block))
    assert js == _py_holidays()
