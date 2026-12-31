"""MA-REJECT: the bearish mirror of the MA tag. Came from under, reached the average, closed under it."""
import json, shutil, subprocess
from pathlib import Path
import pytest

INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"
_H = r"""
const s = require('fs').readFileSync(process.argv[1], 'utf8');
const i = s.indexOf('    function maRejectAt('); const j = s.indexOf('    function maRejectEvents(', i);
const api = eval('const MA_TAG_BAND_ATR = 0.25, MA_TAG_LABEL = { ema21: "21EMA", sma50: "50MA" };' + s.slice(i, j) + ';({ maRejectAt })');
console.log(JSON.stringify(JSON.parse(process.argv[2]).map(a => api.maRejectAt(...a))));
"""


def _run(cases):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    out = subprocess.run(["node", "-e", _H, str(INDEX), json.dumps(cases)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def test_rejection_rule():
    # (prevClose, prevMA, high, close, ma, atr)
    got = _run([
        [95, 100, 99, 97, 100, 4],    # from under, into the 0.25 ATR zone, closed under
        [95, 100, 101, 97, 100, 4],   # poked over, closed back under
        [95, 100, 98.9, 97, 100, 4],  # stopped short of the zone
        [95, 100, 103, 101, 100, 4],  # closed over: not a rejection
        [101, 100, 102, 97, 100, 4],  # came from above: that day is a break, not a rejection
    ])
    assert got == [True, True, False, False, False]


_T = r"""
const s = require('fs').readFileSync(process.argv[1], 'utf8');
const d = s.indexOf('    function maTagDepth('), e = s.indexOf('    function maTagText(', d);
const i = s.indexOf('    function maRejectText('), j = s.indexOf('    // barsLastIsOpen(', i);
const f = eval('const MA_TAG_LABEL = { ema21: "21EMA" };' + s.slice(d, e) + s.slice(i, j) + ';maRejectText');
console.log(JSON.stringify([0.26, -0.25, 0].map(over => f({ ma: 'ema21', over, under: 0.39 }))));
"""


def test_text_never_says_reached_when_the_high_stopped_short():
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    out = json.loads(subprocess.run(["node", "-e", _T, str(INDEX)], capture_output=True, text=True, check=True).stdout)
    assert [t.split(" · ")[1].split(",")[0] for t in out] == ["0.26 ATR over", "high 0.25 ATR short", "touched it"]
