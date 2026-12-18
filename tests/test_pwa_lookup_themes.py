"""
Lookup "Finviz themes" block (LOOKUP-THEMES, 2026-12-14) in docs/index.html.

Node: invertThemeMembers() + stockThemes() extracted verbatim. Guard: LOOKUP_THEMES_OPEN in the
PWA equals THEME_MAX_SHARED in scripts/theme_breadth.py (the block's "theme breadth leaves it
out" line is only true while they match).
"""

import json
import re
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
const m = s.match(/const LOOKUP_THEMES_OPEN = (\d+);/);
const fns = eval('const LOOKUP_THEMES_OPEN = ' + m[1] + ';'
  + grab('    function invertThemeMembers(', '    function lookupThemesHtml(')
  + ';({invertThemeMembers, stockThemes})');
const [themes, part, sym] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(fns.stockThemes(fns.invertThemeMembers(themes), part, sym)));
"""


def _run(themes, part, sym):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([themes, part, sym])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


THEMES = {
    "Big": ["AAA", "BBB", "CCC", "DDD"],
    "Small": ["AAA", "EEE"],
    "Mid": ["AAA", "BBB", "FFF"],
    "Other": ["BRK.B", "ZZZ"],
}
PART = {"dates": ["2026-12-10", "2026-12-11"],
        "baskets": {"Small": {"n": 2, "b21": [50.0, None]}, "Mid": {"n": 3, "b21": [10.0, 66.7]}}}


def test_smallest_theme_first_with_latest_read():
    rows = _run(THEMES, PART, "aaa")
    assert [r["theme"] for r in rows] == ["Small", "Mid", "Big"]
    assert rows[0]["pct21"] == 50.0          # last non-null value
    assert rows[1]["pct21"] == 66.7
    assert rows[2]["pct21"] is None          # no breadth read for "Big"
    assert all(r["counted"] for r in rows)   # 3 themes = still counted
    assert rows[0]["asOf"] == "2026-12-11"


def test_more_than_open_limit_not_counted():
    themes = {f"T{i}": ["NVDA"] for i in range(5)}
    rows = _run(themes, None, "NVDA")
    assert len(rows) == 5 and not any(r["counted"] for r in rows)


def test_dash_and_dot_tickers_match_and_unknown_is_empty():
    assert [r["theme"] for r in _run(THEMES, PART, "BRK-B")] == ["Other"]
    assert _run(THEMES, PART, "NOPE") == []


def test_open_limit_matches_theme_breadth_max_shared():
    html = INDEX.read_text(encoding="utf-8")
    pwa = int(re.search(r"const LOOKUP_THEMES_OPEN = (\d+);", html).group(1))
    py = (ROOT / "scripts" / "theme_breadth.py").read_text(encoding="utf-8")
    shared = int(re.search(r"^THEME_MAX_SHARED\s*=\s*(\d+)", py, re.M).group(1))
    assert pwa == shared
    part = int(re.search(r"const PART_THEME_MAX_SHARED = (\d+);", html).group(1))
    assert part == shared
    home = int(re.search(r"^THEME_HOME_N\s*=\s*(\d+)", py, re.M).group(1))
    assert int(re.search(r"const PART_THEME_HOME_N = (\d+);", html).group(1)) == home


def test_member_lists_decide_counted_themes():
    # THEME-HOME: a stock in 5 themes counts only where the breadth file's member list has it.
    themes = {f"T{i}": ["NVDA"] for i in range(5)}
    part = {"dates": ["2026-12-17"], "baskets": {"T0": {"n": 9, "b21": [50.0], "m": ["NVDA"]},
                                                  "T1": {"n": 9, "b21": [40.0], "m": ["AMD"]}}}
    rows = {r["theme"]: r["counted"] for r in _run(themes, part, "NVDA")}
    assert rows["T0"] is True and rows["T1"] is False
    assert rows["T2"] is False  # no breadth row → old rule (5 > 3 themes → not counted)
