"""GAP-TODAY, the app's own functions run in Node: tonight's gap-trade names on Today, the two folds, the stock's own checks, and when the card stays away."""
import copy
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKS = {"schema": 1, "date": "2026-12-29", "qqq": {"date": "2026-12-29", "below": 11.2, "worst": 19.9, "zone": True, "out": True, "on_sessions": 8, "last_on": None}, "names": {
    "FAR": {"n": 3, "k": [1, 1, 1], "ext": 1.0, "etf": "XBI", "r": 0.6, "x": 1.0},
    "NEAR": {"n": 3, "k": [1, 1, 1], "ext": 0.9, "etf": "IBB", "r": 0.7, "x": -0.5},
    "TWO": {"n": 2, "k": [1, 0, 1], "ext": 3.1, "etf": "IGV", "r": 0.6, "x": 2.0},
    "ONE": {"n": 1, "k": [1, 0, 0], "ext": 3.0, "etf": "SMH", "r": 0.6, "x": 12.0},
    "HIGH": {"n": 2, "k": [1, 0, 1], "ext": 5.0, "etf": "SMH", "r": 0.6, "x": 2.0},
    "GONE": {"n": 3, "k": [1, 1, 1], "ext": 1.0, "etf": "SMH", "r": 0.6, "x": 2.0}}}
ITEM = {"p": "rest", "l": "mid", "c": 100.0, "atr": 4.0, "ext": 1.0, "lo": 95.0}
STACK = {"date": "2026-12-29", "names": {"FAR": {**ITEM, "hi": 105.0}, "NEAR": {**ITEM, "hi": 101.0}, "TWO": {**ITEM, "hi": 102.0}, "ONE": {**ITEM, "hi": 102.0}, "HIGH": {**ITEM, "hi": 102.0}}}


JS = r"""
const s = require('fs').readFileSync(process.argv[1], 'utf8'), cut = (a, b) => s.slice(s.indexOf(a), s.indexOf(b, s.indexOf(a)));
const state = {}, loadGapChecks = () => {}, guideInfoBtn = () => '', stackRadar = () => state.rd;
const src = ['    const GAP_CHECKS_TESTED = {|    let _gapChecksLoading', '    function gapCheckRows(|    // The strip', '    function stackItem(|    // Pure', '    // ── GAP-TODAY|    function renderTodayGap', '    function gapStockHtml(|    // The one chip'].map(x => cut(...x.split('|'))).join('\n');
const nyseNextSession = () => '2026-12-30', _obPct = v => Math.abs(v).toFixed(1) + '%', _zoneNow = q => _obPct(q.below) + ' below its high', escapeHtml = String, _rcR = v => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(2) + 'R', _mNum = v => v.toFixed(2), _rlDay = d => d, _ebWeekday = d => 'Wed ' + d;
const [fn, args] = JSON.parse(process.argv[2]);
const strip = h => h.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
const run = { html: (g, r, o) => { const h = gapTodayHtml(gapTonight(g, r), false, o); return [strip(h), [...h.matchAll(/gap-name[^>]*data-sym="(\w+)"/g)].map(m => m[1])]; },
  deck: (g, r) => gapDeck(gapTonight(g, r)), stock: (g, r, t) => { state.gapChecks = g; state.rd = r; return strip(gapStockHtml(t)); } };
eval(src.replace(/^    const /gm, '    var ') + '; console.log(JSON.stringify(run[fn](...args)))');
"""


def _js(fn, *args):
    r = subprocess.run(["node", "-e", JS, str(ROOT / "docs/index.html"), json.dumps([fn, args])], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


def test_names_order_and_prices():
    text, syms = _js("html", CHECKS, STACK)
    assert syms == ["NEAR", "FAR"]                    # closest to its trigger first; the 2 of 3 are folded; one without radar prices is left out
    assert "2026-12-30" in text and "opens over 101.00" in text and "stop 95.00" in text and "+0.67R" in text and "+0.56R" in text and "TWO" in text
    assert "ONE" not in text and "HIGH" not in text and "GONE" not in text and "NaN" not in text and "undefined" not in text
    assert _js("html", CHECKS, STACK, True)[1] == ["NEAR", "FAR", "TWO"]


def test_card_stays_away():
    out = copy.deepcopy(CHECKS)
    out["qqq"]["zone"] = False
    for gc, rd in [(out, STACK), (CHECKS, {**STACK, "date": "2026-12-28"}), (None, STACK), (CHECKS, None), ({**CHECKS, "names": {}}, STACK)]:
        assert _js("html", gc, rd)[0] == ""


def test_only_twos_are_open_from_the_start():
    only = {**CHECKS, "names": {"TWO": CHECKS["names"]["TWO"]}}
    text, syms = _js("html", only, STACK)
    assert syms == ["TWO"] and "3 of 3 checks" not in text


def test_the_flip_deck_carries_both_levels():
    d = _js("deck", CHECKS, STACK)
    assert [x["ticker"] for x in d] == ["NEAR", "FAR", "TWO"] and [lv["p"] for lv in d[0]["levels"]] == [101, 95]


def test_a_stock_shows_its_own_checks():
    text = _js("stock", CHECKS, STACK, "two")
    assert "If it opens over 102.00" in text and "2 of 3 checks" in text and "+0.56R" in text and "Tested stop 95.00" in text and text.count("✓") == 2 and text.count("✗") == 1
    assert _js("stock", CHECKS, STACK, "HIGH") == _js("stock", CHECKS, STACK, "GONE") == _js("stock", CHECKS, {**STACK, "date": "2026-12-28"}, "TWO") == ""
