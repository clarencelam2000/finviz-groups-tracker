"""MA-TAG-DEPTH-FMT / MA-TAG-PICKS (2026-12-16): maTagText() wording and the Picks/Morning
undercut chip helper pickMaTag() (Node, no browser)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "docs" / "index.html"

FUNCS = ["maDepthText", "maTagText", "pickMaTag", "pickMaTagChipHtml", "escapeHtml"]
CONSTS = ["MA_TAG_LABEL", "MA_TAG_COLOR"]

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [funcs, consts, call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const c of consts) {
  const i = src.indexOf('\n    const ' + c + ' = ');
  const j = src.indexOf(';\n', i);
  code += src.slice(i, j + 2);
}
for (const f of funcs) {
  const i = src.indexOf('\n    function ' + f + '(');
  const j = src.indexOf('\n    }\n', i);
  code += src.slice(i, j + 7);
}
code += 'const state = { atrpData: null, maTagData: ' + JSON.stringify(args[1] || null) + ', picksDate: ' + JSON.stringify(args[2] || null) + ' };';
const fn = eval(code + ';' + call);
console.log(JSON.stringify(fn(...args.slice(0, 1))));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([FUNCS, CONSTS, call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _t(**kw):
    return {"i": 1, "ma": "ema21", "kind": "tag", "under": True, "daysBelow": 0, "depthAtr": 0.31,
            "pierceLow": 9.0, "stop": None, **kw}


def test_depth_under_half_a_hundredth_reads_less_than():
    assert _js("maTagText", _t(depthAtr=0.002)) == "21EMA undercut · <0.01 ATR under, closed above"
    assert _js("maTagText", _t(depthAtr=0.004999)).startswith("21EMA undercut · <0.01 ATR")
    assert _js("maTagText", _t(depthAtr=0.005)).startswith("21EMA undercut · 0.01 ATR")
    assert _js("maTagText", _t(depthAtr=0.31)) == "21EMA undercut · 0.31 ATR under, closed above"
    ur = _t(kind="ur", ma="sma50", depthAtr=0.0, daysBelow=2, stop=95.5)
    assert _js("maTagText", ur) == "U&R 50MA · <0.01 ATR under, 2d below · stop 95.50"
    assert _js("maTagText", _t(ma="ema50", kind="ur", depthAtr=1.234, daysBelow=1, stop=5)) == \
        "U&R 50EMA · 1.23 ATR under, 1d below · stop 5.00"
    assert _js("maTagText", _t(under=False, depthAtr=None)) == "21EMA tag"


FILE = {"date": "2026-12-16", "sessions": 3, "tickers": {
    "AAA": [{"ago": 2, "ma": "ema21", "kind": "tag", "under": True, "days_below": 0, "depth_atr": 0.2, "stop": None},
            {"ago": 1, "ma": "sma50", "kind": "ur", "under": False, "days_below": 2, "depth_atr": 0.5, "stop": 9.5}],
    "BBB": [{"ago": 0, "ma": "ema21", "kind": "tag", "under": True, "days_below": 0, "depth_atr": 0.1, "stop": None},
            {"ago": 1, "ma": "ema50", "kind": "tag", "under": False, "days_below": 0, "depth_atr": None, "stop": None}],
    "CCC": [{"ago": 0, "ma": "ema21", "kind": "tag", "under": False, "days_below": 0, "depth_atr": None, "stop": None}],
    "DDD": [{"ago": 0, "ma": "ema21", "kind": "ur", "under": True, "days_below": 1, "depth_atr": 0.3, "stop": 1.5},
            {"ago": 0, "ma": "sma50", "kind": "ur", "under": True, "days_below": 3, "depth_atr": 0.6, "stop": 1.2}]}}


def test_pick_ma_tag_prefers_ur_then_most_recent_and_ignores_plain_touches():
    # a U&R beats a fresher undercut tag
    e = _js("(t => pickMaTag(t, state.maTagData, '2026-12-16'))", "AAA", FILE)
    assert (e["kind"], e["ma"], e["ago"]) == ("ur", "sma50", 1)
    # no U&R: the most recent undercut tag; the plain touch (ema50, ago 1) is not shown
    e = _js("(t => pickMaTag(t, state.maTagData, '2026-12-16'))", "BBB", FILE)
    assert (e["kind"], e["ma"], e["ago"]) == ("tag", "ema21", 0)
    # only a plain touch -> nothing
    assert _js("(t => pickMaTag(t, state.maTagData, '2026-12-16'))", "CCC", FILE) is None
    # two U&Rs the same day: the first listed (the file's order) wins
    e = _js("(t => pickMaTag(t, state.maTagData, '2026-12-16'))", "DDD", FILE)
    assert e["ma"] == "ema21"
    # unknown ticker, no data, other date -> nothing
    assert _js("(t => pickMaTag(t, state.maTagData, '2026-12-16'))", "ZZZ", FILE) is None
    assert _js("(t => pickMaTag(t, null, '2026-12-16'))", "AAA", FILE) is None
    assert _js("(t => pickMaTag(t, state.maTagData, '2026-12-15'))", "AAA", FILE) is None
    # case / dot handling of the ticker
    assert _js("(t => pickMaTag(t, state.maTagData, '2026-12-16'))", "aaa", FILE) is not None


def test_chip_html_text_and_title():
    h = _js("(t => pickMaTagChipHtml(t, state.maTagData, '2026-12-16'))", "AAA", FILE)
    assert 'class="pick-matag-chip' in h and "U&amp;R 50MA 1d ago" in h and "text-amber-300" in h
    assert "0.50 ATR under" in h and "2d below" in h and "stop 9.50" in h
    h = _js("(t => pickMaTagChipHtml(t, state.maTagData, '2026-12-16'))", "BBB", FILE)
    assert "21EMA undercut last close" in h and "text-sky-300" in h
    assert _js("(t => pickMaTagChipHtml(t, state.maTagData, '2026-12-16'))", "CCC", FILE) == ""
