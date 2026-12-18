"""DRENDEL-GAPS: gap zones (scripts/drendel_gaps.py) and its JS twin gapZones() in docs/index.html.

Parity runs on the real Yahoo bars of tests/fixtures/rmvp/bars.json (ARM, CRWD, ALAB, AAPL, 260
sessions as of 2026-12-15), cut at several points. Plus the study's pure trade helpers.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_gap_zones as agz  # noqa: E402
import drendel_gaps as dg  # noqa: E402

HTML = ROOT / "docs" / "index.html"
BARS = json.loads((ROOT / "tests" / "fixtures" / "rmvp" / "bars.json").read_text())

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [cases, lb] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const grab = f => { const i = src.indexOf('\n    function ' + f + '('); return src.slice(i, src.indexOf('\n    }\n', i) + 7); };
const consts = ['GAP_LOOKBACK_SESSIONS', 'GAP_MAX_SHOWN', 'GAP_MIN_ATR'].map(k => src.match(new RegExp('\n    const ' + k + ' = [^\n]*'))[0]).join('');
const api = eval(consts + grab('_wilderAtrSeries') + grab('_barsHLC') + grab('gapZones') + grab('activeGaps') + ';({ gapZones, activeGaps })');
console.log(JSON.stringify(cases.map(b => { const g = api.gapZones(b, lb); return { g, act: api.activeGaps(g, b.c[b.c.length - 1]).map(x => x.i) }; })));
"""


def _js(cases, lookback):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML)], input=json.dumps([cases, lookback]),
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _cut(b, n):
    return {k: v[:n] for k, v in b.items()}


@pytest.mark.parametrize("lookback", [dg.GAP_LOOKBACK_SESSIONS, 20])
def test_python_and_js_agree_on_real_bars(lookback):
    cases = [_cut(BARS[t], n) for t in sorted(BARS) for n in (260, 200, 150)]
    js = _js(cases, lookback)
    total = touched = 0
    for b, out in zip(cases, js):
        py = dg.gap_zones(b["h"], b["l"], b["c"], lookback=lookback)
        assert len(py) == len(out["g"])
        for p, j in zip(py, out["g"]):
            assert p["i"] == j["i"] and p["dir"] == j["dir"] and p["role"] == j["role"]
            assert p["touches"] == j["touches"] and p["filled"] == j["filled"]
            assert p["shrinks"] == j["shrinks"] and p["days_to_close"] == j["daysToClose"]
            assert p["active"] == j["active"] and p["expired"] == j["expired"]
            assert p["bottom"] == pytest.approx(j["bottom"]) and p["top"] == pytest.approx(j["top"])
            if p["size_atr"] is not None:
                assert p["size_atr"] == pytest.approx(j["sizeAtr"], rel=1e-9)
            total += 1; touched += bool(p["touches"])
        assert [g["i"] for g in dg.active_gaps(py, b["c"][-1])] == out["act"]
    assert total > 100 and touched > 20  # the fixture exercises touches, fills and expiry


def _bars():
    # bar:   0     1     2     3     4     5     6
    h = [10.0, 10.5, 12.0, 12.2, 11.6, 11.0, 13.0]
    l = [9.0, 9.6, 11.0, 11.5, 11.2, 10.2, 12.5]
    c = [9.8, 10.0, 11.8, 11.9, 11.4, 10.9, 12.9]
    return h, l, c


def test_close_model_wick_into_zone_is_a_test_not_a_shrink():
    h, l, c = _bars()
    g = dg.gap_zones(h, l, c, atr=[1.0] * 7)
    up = g[0]
    assert (up["i"], up["dir"], up["bottom0"], up["top0"]) == (2, "up", 10.0, 11.0)
    # bar 5: low 10.2 into the zone, close 10.9 inside it -> shrink top to the CLOSE (10.9), not the low
    assert up["touches"] == [5] and up["shrinks"] == [5] and up["top"] == 10.9 and up["bottom"] == 10.0
    assert up["state"] == dg.STATE_SUP and up["role"] == "support" and up["active"]


def test_spec_rules_one_bar_at_a_time():
    """Spec §3: intraday undercut of the anchor that closes back above keeps the gap; wick test
    closing above the zone does not shrink; a close below the anchor closes it."""
    base_h, base_l, base_c = [10.5, 12.0], [9.5, 11.0], [10.0, 11.8]    # up gap zone 10.0..11.0

    def run(h, l, c):
        return dg.gap_zones(base_h + h, base_l + l, base_c + c, atr=[1.0] * (2 + len(c)))[0]
    g = run([11.5], [10.6], [11.3])           # wick test, close above the zone
    assert g["touches"] == [2] and g["shrinks"] == [] and g["top"] == 11.0 and g["state"] == dg.STATE_SUP
    g = run([11.0], [9.6], [10.05])           # undercut 10.0 intraday, closes back at 10.05
    assert g["active"] and g["top"] == 10.05 and g["shrink_count"] == 1
    g = run([11.0], [9.6], [10.0])            # close == anchor: still alive (>= zone_low)
    assert g["active"]
    g = run([11.0], [9.6], [9.99])            # close below the anchor: closed
    assert g["filled"] == 2 and g["days_to_close"] == 1 and g["state"] == dg.STATE_CLOSED
    g = run([12.5], [11.2], [12.0])           # low stays above the zone: untouched
    assert g["state"] == dg.STATE_UP and g["test_count"] == 0
    w = dg.gap_zones(base_h + [11.0], base_l + [9.6], base_c + [10.5], atr=[1.0] * 3, model="wick")[0]
    assert w["filled"] == 2                   # the TradingView-text variant fills on the wick


def test_down_gap_mirror():
    h = [10.5, 9.0, 9.5, 9.8, 10.6]; l = [9.5, 8.0, 8.5, 8.9, 9.5]; c = [10.0, 8.5, 9.2, 9.7, 10.4]
    g = dg.gap_zones(h, l, c, atr=[1.0] * 5)[0]    # zone 9.0..10.0 (anchor 10.0)
    assert (g["bottom0"], g["top0"]) == (9.0, 10.0)
    assert g["touches"] == [2, 3] and g["shrinks"] == [2, 3] and g["filled"] == 4   # closes 9.2, 9.7 inside; 10.4 > 10.0
    assert g["days_to_close"] == 3


def test_down_gap_fills_on_close_above_anchor():
    h, l, c = _bars()
    downs = [x for x in dg.gap_zones(h, l, c, atr=[1.0] * 7) if x["dir"] == "down"]
    assert [(x["i"], x["filled"], x["active"]) for x in downs] == [(4, 6, False), (5, 6, False)]


def test_expiry_and_min_atr_and_high_rule():
    h, l, c = _bars()
    g = dg.gap_zones(h, l, c, atr=[1.0] * 7, lookback=2)
    assert g[0]["i"] == 2 and g[0]["expired"] and not g[0]["active"] and g[0]["touches"] == []
    assert [x["i"] for x in dg.gap_zones(h, l, c, atr=[1.0] * 7, min_atr=0.5)] == [2, 6]
    hi = dg.gap_zones(h, l, c, rule="high", atr=[1.0] * 7)
    assert (hi[0]["i"], hi[0]["bottom0"], hi[0]["top0"]) == (2, 10.5, 11.0)
    with pytest.raises(ValueError):
        dg.gap_zones(h, l, c, rule="x")
    with pytest.raises(ValueError):
        dg.gap_zones(h, l, c, model="x")


def test_active_gaps_nearest_first():
    gaps = [{"i": 1, "active": True, "bottom": 5, "top": 6}, {"i": 2, "active": True, "bottom": 9, "top": 9.5},
            {"i": 3, "active": False, "bottom": 9.9, "top": 10.1}, {"i": 4, "active": True, "bottom": 10.5, "top": 12}]
    assert [g["i"] for g in dg.active_gaps(gaps, 10.0)] == [2, 4, 1]
    assert [g["i"] for g in dg.active_gaps(gaps, 10.0, max_shown=1)] == [2]


def test_empty_and_short_input():
    assert dg.gap_zones([], [], []) == []
    assert dg.gap_zones([1.0], [0.5], [0.8]) == []


def test_touch_events_hold_and_ur():
    h, l, c = _bars()
    up = dg.gap_zones(h, l, c, atr=[1.0] * 7)[0]
    c2 = list(c); c2[5] = 11.2  # touch bar closes back above the zone top (11.0)
    assert agz.touch_events(up, l, c2) == [(5, "hold", 11.0, 0)]
    assert agz.touch_events(up, l, c) == []   # closed inside the zone: no hold entry
    g = {"top0": 11.0, "bottom0": 10.0, "touches": [3], "filled": 4}
    l3 = [0, 0, 0, 10.5, 9.8]; c3 = [0, 0, 0, 10.8, 10.3]
    assert agz.touch_events(g, l3, c3) == [(4, "ur", 10.5, 1)]


def test_manage_exits_and_r():
    o = np.array([10, 10, 10.5, 11, 11.5, 11.0]); h = o + 0.5; l = o - 0.3; c = o + 0.2
    e21 = np.array([9, 9, 9, 9, 9, 11.5]); s50 = np.full(6, 8.0)
    px, hold = agz.manage(1, 10.2, 9.7, o, h, l, c, e21, s50, "e21")
    assert (px, hold) == (11.2, 4)          # first close under the 21EMA (bar 5)
    px, hold = agz.manage(1, 10.2, 9.7, o, h, l, c, e21, s50, "s50")
    assert hold == 4 and px == c[5]         # max hold reached at the last bar
    l2 = l.copy(); l2[2] = 9.0; o2 = o.copy(); o2[2] = 9.5
    assert agz.manage(1, 10.2, 9.7, o2, h, l2, c, e21, s50, "s50") == (9.5, 1)   # gap through the stop fills at the open
    assert agz.r_of(11.2, 10.2, 9.7, 0.0) == pytest.approx(2.0)
    assert np.isnan(agz.r_of(11.0, 10.0, 10.5, 0.0))


def test_ev_shape():
    e = agz.ev([1, -1, 12, -1], [2018, 2018, 2023, 2023])
    assert e["n"] == 4 and e["exp"] == pytest.approx(2.75) and e["ge10"] == 25.0
    assert agz.ev([], [])["n"] == 0


def test_gap_context_classes():
    import drendel_gaps as dg
    h = [101.0] * 10 + [108.0, 109.0, 109.0]
    l = [99.0] * 10 + [105.0, 106.0, 106.0]
    c = [100.0] * 10 + [107.0, 108.0, 108.0]     # up gap zone 100..105, untouched

    def ctx(lo, cl, hi=109.0, atr=2.0):
        return dg.gap_context(h + [hi], l + [lo], c + [cl], atr)
    assert ctx(103.0, 106.0)["ctx"] == "test"           # into the zone, close above it
    assert ctx(99.5, 101.0)["ctx"] == "ur"              # undercut the 100 anchor, closed back over
    assert ctx(99.5, 99.8)["ctx"] == "lost"             # closed under the anchor: gap closed
    assert ctx(103.0, 104.0)["ctx"] == "inside"         # closed inside: shrink
    assert ctx(105.3, 108.0)["ctx"] == "near"           # within 0.25 ATR (0.5) of the 105 top
    assert ctx(106.5, 108.0)["ctx"] is None
    r = ctx(103.0, 106.0)
    assert r["zone_bot"] == 100.0 and r["zone_top"] == 105.0 and r["tests"] == 0
    assert r["n_up"] == 1 and r["n_dn"] == 0 and r["stack"] == 1
    assert ctx(103.0, 106.0, atr=float("nan"))["res_atr"] is None
    r = dg.gap_context([1.0, 2.0], [1.0, 2.0], [1.0, 2.0], 1.0)
    assert r["ctx"] is None and r["res_atr"] is None and r["stack"] == 0


def test_gap_context_expired_zone_ignored():
    import drendel_gaps as dg
    h = [101.0] * 5 + [108.0] + [109.0] * 10
    l = [99.0] * 5 + [105.0] + [106.0] * 10
    c = [100.0] * 5 + [107.0] + [108.0] * 10
    g = dg.gap_context(h + [109.0], l + [103.0], c + [106.0], 2.0, lookback=5)
    assert g["ctx"] is None


_CHIP_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const grab = f => { const i = src.indexOf('\n    function ' + f + '('); return src.slice(i, src.indexOf('\n    }\n', i) + 7); };
const consts = ['GAP_CHIP_RES_ATR', 'GAP_CTX_TEXT'].map(k => src.match(new RegExp('\n    const ' + k + ' = [^\n]*'))[0]).join('');
const f = eval(consts + grab('gapPickParts') + ';gapPickParts');
console.log(JSON.stringify(cases.map(t => f(t))));
"""


def test_pwa_gap_pick_parts():
    """Picks ▭ chip text from trend_latest gap facts (gapPickParts in docs/index.html)."""
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    cases = [
        None,
        {"gap_ctx": None, "gap_zone": None, "gap_res_atr": None, "uar_any": True},
        {"gap_ctx": "test", "gap_zone": [100, 105], "gap_res_atr": None},
        {"gap_ctx": "ur", "gap_zone": [100, 105], "gap_res_atr": 1.25, "gap_tests": 2},
        {"gap_ctx": "near", "gap_zone": [100, 105], "gap_res_atr": 4.0},
        {"gap_ctx": None, "gap_zone": None, "gap_res_atr": 2.0, "uar_any": False},
        {"gap_ctx": None, "gap_zone": None, "gap_res_atr": 2.0, "uar_any": True},
    ]
    r = subprocess.run(["node", "-e", _CHIP_HARNESS, str(HTML)], input=json.dumps(cases),
                       capture_output=True, text=True, check=True)
    out = json.loads(r.stdout)
    assert out[0] == [] and out[1] == []
    assert out[2] == ["tested gap, closed above 100.00–105.00"]
    assert out[3] == ["undercut gap, closed back over 100.00–105.00 (2 earlier tests)", "down gap 1.3 ATR above"]
    assert out[4] == ["low at gap 100.00–105.00"]          # overhead beyond GAP_CHIP_RES_ATR
    assert out[5] == []                                     # overhead alone only on a U&R day
    assert out[6] == ["down gap 2.0 ATR above"]


def test_nan_bar_skipped_like_js():
    """A NaN bar inside the scan must not hide a later test (both twins skip it)."""
    import drendel_gaps as dg
    nan = float("nan")
    h = [11.0, 11.0, 13.0, nan, 12.8, 12.9]
    l = [10.0, 10.0, 12.5, nan, 12.2, 12.4]
    c = [11.5, 11.5, 12.8, nan, 12.6, 12.7]
    g = [x for x in dg.gap_zones(h, l, c) if x["i"] == 2][0]
    assert g["touches"] == [4, 5] and g["top"] == 12.5 and g["filled"] is None   # wick tests, closes above 12.5
    nul = lambda xs: [None if x != x else x for x in xs]  # JSON has no NaN; the worker sends null
    js = _js([{"h": nul(h), "l": nul(l), "c": nul(c)}], 126) if shutil.which("node") else None
    if js is not None:
        jg = [x for x in js[0]["g"] if x["i"] == 2][0]
        assert jg["touches"] == [4, 5] and abs(jg["top"] - 12.5) < 1e-9
