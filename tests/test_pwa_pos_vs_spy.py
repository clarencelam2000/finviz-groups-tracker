"""RS-SINCE-ENTRY (2026-12-16): posVsSpy(), the Positions card's "vs SPY since entry" row.

Pure PWA function run in Node (no browser): the stock's return since entry, SPY's from its close
on the entry date to its close on the position's last bar date, and the RS line's change.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "docs" / "index.html"

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [call, args] = JSON.parse(process.argv[2]);
const i = src.indexOf('\n    function posVsSpy(');
const j = src.indexOf('\n    }\n', i);
const fn = eval(src.slice(i, j + 7) + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _js(*args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps(["posVsSpy", list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


SPY = {"d": ["2026-12-01", "2026-12-02", "2026-12-04", "2026-12-07"], "c": [600, 610, 590, 620]}
POS = {"entry_price": "50", "last_close": "55", "entry_date": "2026-12-02", "last_bar_date": "2026-12-07"}


def test_stock_spy_and_rs_since_entry():
    v = _js(POS, SPY)
    assert v["stock"] == pytest.approx(10.0)
    assert v["spy"] == pytest.approx((620 / 610 - 1) * 100)
    assert v["rs"] == pytest.approx((1.10 / (620 / 610) - 1) * 100)
    assert (v["from"], v["to"], v["s0"], v["s1"]) == ("2026-12-02", "2026-12-07", 610, 620)


def test_uses_the_last_spy_close_on_or_before_each_date():
    # entry on a day SPY has no bar (12/03) → 12/02's close; last bar 12/05 → 12/04's close
    v = _js({**POS, "entry_date": "2026-12-03", "last_bar_date": "2026-12-05"}, SPY)
    assert (v["s0"], v["s1"]) == (610, 590)
    # created_at (ISO) stands in for a missing entry_date
    v2 = _js({**POS, "entry_date": None, "created_at": "2026-12-02T15:10:00Z"}, SPY)
    assert v2["s0"] == 610
    # created_at is UTC: 02:00Z on 12/03 is 9 PM ET on 12/02, so the entry day is 12/02
    v3 = _js({**POS, "entry_date": None, "created_at": "2026-12-03T02:00:00Z"}, SPY)
    assert v3["from"] == "2026-12-02"


def test_missing_inputs_give_null():
    assert _js({**POS, "last_close": None}, SPY) is None
    assert _js({**POS, "last_bar_date": None}, SPY) is None
    assert _js({**POS, "entry_price": "0"}, SPY) is None
    assert _js(POS, None) is None
    assert _js({**POS, "entry_date": "2026-11-20"}, SPY) is None         # entry before SPY's bars
    assert _js({**POS, "last_bar_date": "2026-12-01"}, SPY) is None      # last bar before entry
