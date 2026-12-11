"""
"1mo run" rank chip maths (ATRP-RUN20-UI, 2026-12-11): runRankPct() / runRankTopN() in
docs/index.html, extracted verbatim and run under Node (no browser). Skipped without `node`.
The rendered chip + Guide deep link are covered in tests/test_pwa_burst.py (Playwright).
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
const i = s.indexOf('function runRankPct'), j = s.indexOf('// Cached per loaded dataset', i);
const [pct, topN] = eval(s.slice(i, j) + ';[runRankPct, runRankTopN]');
const rows = JSON.parse(process.argv[2]);
const m = pct(rows);
console.log(JSON.stringify({ pct: Object.fromEntries(m), top: Object.fromEntries([...m].map(([k, v]) => [k, topN(v)])) }));
"""


def _run(rows):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(rows)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _row(t, pm, **kw):
    return {"ticker": t, "Perf Month": pm, **kw}


def test_top_n_across_a_ten_name_pool():
    out = _run([_row(f"T{i}", f"{i}.0%") for i in range(1, 11)])
    assert out["top"]["T10"] == 10      # ran more than 90% of the pool
    assert out["top"]["T6"] == 50
    assert out["top"]["T1"] == 100      # nothing below it


def test_top_n_is_at_least_one_in_a_big_pool():
    out = _run([_row(f"T{i}", f"{i}.0%") for i in range(1, 201)])
    assert out["top"]["T200"] == 1      # pct 0.995 -> ceil(0.5) = 1, never 0


def test_ties_share_a_rank_and_duplicates_and_blanks_are_ignored():
    rows = [_row("A", "5%"), _row("B", "5%"), _row("C", "9%"), _row("D", "1%"),
            _row("C", "9%", list_category="emerging"),   # same ticker, other list: counted once
            _row("E", ""), _row("F", "-")]               # no Perf Month: no entry
    out = _run(rows)
    assert out["pct"]["A"] == out["pct"]["B"] == 0.25    # only D (1 of 4 names) is strictly lower
    assert out["pct"]["C"] == 0.75
    assert "E" not in out["pct"] and "F" not in out["pct"]


def test_empty_pool():
    assert _run([]) == {"pct": {}, "top": {}}
