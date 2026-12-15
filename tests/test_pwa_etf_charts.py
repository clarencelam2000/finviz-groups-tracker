"""ETF-CHARTS: the PWA's pure ETF chart helpers (Node, no browser).

overlayLines() / etfBasketOverlay() — a group's basket index vs its ETFs vs SPY as % change;
rotationPoints() / rotationQuad() — the Themes → ETFs Rotation view (relative rotation vs SPY);
overlayGaps(), rotationPick(), rotationDomain(), rotationLabels() — ETF-CHARTS-2 follow-ups.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "docs" / "index.html"

FUNCS = ["overlayLines", "etfBasketOverlay", "overlayGaps", "rotationQuad", "rotationPoints",
         "rotationPick", "rotationDomain", "rotationLabels", "rotationTailSvg", "escapeHtml"]
CONSTS = ["ETF_OVERLAY_SESSIONS", "ETF_OVERLAY_WINDOWS", "ROTATION"]

# Constants may span lines (ROTATION): take everything up to the first ";\n".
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
const fn = eval(code + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([FUNCS, CONSTS, call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _dates(n, start=1):
    return [f"2026-{10 + (i + start - 1) // 28:02d}-{(i + start - 1) % 28 + 1:02d}" for i in range(n)]


def test_overlay_rebases_to_first_common_priced_date():
    d = _dates(5)
    out = _js("overlayLines", d, [{"key": "basket", "label": "G", "vals": [None, 100, 110, 121, 133.1]},
                                  {"key": "SMH", "label": "SMH", "vals": [50, 50, 55, None, 60]}], 10)
    assert out["dates"] == d[1:]                                         # basket unpriced on day 0
    assert out["lines"][0]["pct"] == pytest.approx([0, 10, 21, 33.1])
    assert out["lines"][1]["pct"][:2] == pytest.approx([0, 10])
    assert out["lines"][1]["pct"][2] is None                             # gap stays a gap
    assert _js("overlayLines", d[:1], [{"key": "a", "label": "a", "vals": [1]}], 10) is None


def test_overlay_window_is_last_n_sessions():
    d = _dates(10)
    out = _js("overlayLines", d, [{"key": "a", "label": "a", "vals": list(range(1, 11))}], 3)
    assert out["dates"] == d[-4:] and out["lines"][0]["pct"][0] == 0


def test_etf_basket_overlay_aligns_radar_and_board_dates():
    d = _dates(6)
    radar = {"dates": d[:5], "baskets": {"industry": {"Semis": {"idx": [100, 101, 102, 103, 104]}}}}
    board = {"dates": d[1:], "market": "SPY", "etfs": {
        "SMH": {"c": [10, 11, 12, 13, 14]}, "SPY": {"c": [500, 500, 500, 500, 500]},
        "BAD": {"c": [1, 2]}}}                                              # misaligned → skipped
    out = _js("etfBasketOverlay", board, radar, "industry", "Semis", ["SMH", "BAD", "SPY"], 63)
    assert out["dates"] == d[1:5]                                         # dates both files hold
    assert [l["key"] for l in out["lines"]] == ["basket", "SMH", "SPY"]   # SPY once, last
    assert out["lines"][1]["pct"][-1] == pytest.approx(30.0)
    assert _js("etfBasketOverlay", board, radar, "industry", "Nope", ["SMH"], 63) is None
    assert _js("etfBasketOverlay", None, radar, "industry", "Semis", ["SMH"], 63) is None


def test_rotation_quadrants():
    assert _js("rotationQuad", 101, 101) == "leading"
    assert _js("rotationQuad", 101, 99) == "weakening"
    assert _js("rotationQuad", 99, 99) == "lagging"
    assert _js("rotationQuad", 99, 101) == "improving"


def _rot_board(n=84):
    spy = [100.0] * n
    up = [100 * 1.004 ** i for i in range(n)]                            # steady outperformer
    down = [100 * 0.996 ** i for i in range(n)]
    turn = [100 * 0.995 ** i for i in range(68)] + [100 * 0.995 ** 67 * 1.015 ** (i - 67) for i in range(68, n)]
    short = [None] * 30 + [100.0] * (n - 30)                             # too little unbroken history
    return {"dates": _dates(n), "market": "SPY",
            "etfs": {"SPY": {"c": spy}, "UP": {"c": up}, "DN": {"c": down}, "TURN": {"c": turn}, "NEW": {"c": short}}}


def test_rotation_points_place_trends_in_the_right_quadrants():
    pts = {p["t"]: p for p in _js("rotationPoints", _rot_board(), ["UP", "DN", "TURN", "NEW", "MISSING"])}
    assert set(pts) == {"UP", "DN", "TURN"}                              # NEW: < sma + mom + tail; MISSING: not on the board
    assert pts["UP"]["x"] > 100 and pts["DN"]["x"] < 100
    assert pts["UP"]["quad"] in ("leading", "weakening") and pts["DN"]["quad"] in ("lagging", "improving")
    assert pts["TURN"]["tail"][0]["x"] < 100 and pts["TURN"]["y"] > 100    # was behind SPY, now gaining
    assert pts["TURN"]["y"] > pts["UP"]["y"]                                # fresh turn > steady trend (≈100)
    assert len(pts["UP"]["tail"]) == 5
    assert pts["UP"]["tail"][-1] == {"x": pts["UP"]["x"], "y": pts["UP"]["y"]}


def test_rotation_ratio_matches_formula():
    b = _rot_board()
    p = _js("rotationPoints", b, ["UP"])[0]
    rs = [c / s for c, s in zip(b["etfs"]["UP"]["c"], b["etfs"]["SPY"]["c"])]
    a, e, ratio = 2 / 11, None, []
    for i, v in enumerate(rs):
        e = v if e is None else a * v + (1 - a) * e
        ratio.append(100 * e / (sum(rs[i - 39:i + 1]) / 40) if i >= 39 else None)
    assert p["x"] == pytest.approx(ratio[-1])
    assert p["y"] == pytest.approx(100 * ratio[-1] / ratio[-6])
    assert p["tail"][0]["x"] == pytest.approx(ratio[-21])


def test_rotation_needs_market_and_fits_the_board():
    b = _rot_board()
    del b["etfs"]["SPY"]
    assert _js("rotationPoints", b, ["UP"]) == []
    src = HTML.read_text()
    # sma + mom + (tail - 1) * step must fit the board's 84 closes, and the overlay window too.
    assert 40 + 5 + 4 * 5 <= 84 and "const ETF_OVERLAY_SESSIONS = 63;" in src


# ── ETF-CHARTS-2 ────────────────────────────────────────────────────────────


def test_overlay_gaps_are_etf_minus_group_in_points():
    ov = {"dates": ["a", "b", "c"], "lines": [
        {"key": "basket", "label": "Semis", "pct": [0, -5, -12.6]},
        {"key": "SOXX", "label": "SOXX", "pct": [0, -7, -16.5]},
        {"key": "XSD", "label": "XSD", "pct": [0, -4, None]},          # last session both are priced
        {"key": "SPY", "label": "SPY", "pct": [0, -3, -7.9]}]}
    g = _js("overlayGaps", ov)
    assert g["SOXX"] == pytest.approx(-3.9) and g["XSD"] == pytest.approx(1.0)   # -4 vs -5, not vs -12.6
    assert "SPY" not in g and "basket" not in g
    assert _js("overlayGaps", {"dates": [], "lines": [{"key": "SMH", "label": "SMH", "pct": [0, 1]}]}) == {}
    assert _js("overlayGaps", None) == {}


def test_overlay_windows_default_to_1m_and_fit_the_board():
    src = HTML.read_text()
    assert "{ key: '1m', label: '1M', n: 21 }" in src                   # = the chips' and Radar row's 1M
    assert "{ key: '3m', label: '3M', n: ETF_OVERLAY_SESSIONS }" in src
    assert "chartWin: '1m'" in src


def _rows(n):
    return [{"t": f"E{i}"} for i in range(n)]


def test_rotation_pick_spreads_rank_sort_and_keeps_other_orders():
    rows = [{"t": "SPY"}] + _rows(20)
    o = {"max": 12, "sectors": ["XLK", "XLE", "XLB"]}
    ends = _js("rotationPick", rows, "all", "rank", "SPY", o)
    assert ends["how"] == "ends" and ends["of"] == 20
    assert ends["tickers"] == [f"E{i}" for i in range(6)] + [f"E{i}" for i in range(14, 20)]
    first = _js("rotationPick", rows, "all", "up", "SPY", o)          # Climbers: the fastest risers
    assert first["how"] == "first" and first["tickers"] == [f"E{i}" for i in range(12)]
    small = _js("rotationPick", _rows(8), "commodity", "rank", "SPY", o)   # ≤ max: draw them all
    assert small["how"] == "first" and len(small["tickers"]) == 8
    sec = _js("rotationPick", [{"t": "XLE"}, {"t": "XLK"}, {"t": "SPY"}], "sector", "rank", "SPY", o)
    assert sec == {"tickers": ["XLK", "XLE"], "how": "sectors", "of": 2}   # fixed order, only those on the board


def test_rotation_domain_fits_the_dots_and_keeps_100():
    lo, hi = _js("rotationDomain", [101, 105, 103], 0)
    assert lo == pytest.approx(99.5) and hi == pytest.approx(105)    # 100 stays on the chart, not ±5 around it
    lo, hi = _js("rotationDomain", [100.1], 0.1)
    assert lo == pytest.approx(99.4) and hi == pytest.approx(100.6)  # at least 99.5–100.5, then padded
    lo, hi = _js("rotationDomain", [], 0)
    assert (lo, hi) == (99.5, 100.5)


def test_rotation_labels_do_not_overlap_and_stay_in_the_box():
    pts = [{"t": "XLY", "x": 200, "y": 150}, {"t": "XLU", "x": 203, "y": 153},
           {"t": "XLF", "x": 198, "y": 148}, {"t": "XLRE", "x": 315, "y": 5}]
    out = _js("rotationLabels", pts, 320, 300, [])
    boxes = []
    for p in pts:
        l = out[p["t"]]
        w = len(p["t"]) * 5.6
        x0 = l["x"] - w if l["anchor"] == "end" else l["x"]
        boxes.append((x0, x0 + w, l["y"] - 8, l["y"] + 1))
        assert 0 <= x0 and x0 + w <= 320 and l["y"] <= 298
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            assert not (a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]), (pts[i]["t"], pts[j]["t"])
    assert out["XLRE"]["anchor"] == "end"                              # right edge → label goes left


# ── ROT-SHARED: helpers both rotation maps use (Themes → ETFs and vs Mkt → Map) ──────────────


def test_rotation_labels_hide_what_does_not_fit_unless_must():
    # Three dots stacked so close that long names can't all fit beside them.
    pts = [{"t": n, "label": "Consumer Defens…", "x": 160, "y": 150 + i * 2, "must": n == "C", "pri": 2 if n == "C" else 0}
           for i, n in enumerate("ABCDEFGH")]
    out = _js("rotationLabels", pts, 320, 300, [], {"ch": 6.2, "fs": 10, "dotR": 5, "hide": True})
    assert "C" in out                                                  # the highlighted one always shows
    assert 0 < len(out) < len(pts)                                     # some left off rather than overlapping
    pushed = _js("rotationLabels", pts, 320, 300, [], {"ch": 6.2, "fs": 10, "dotR": 5})
    assert len(pushed) == len(pts)                                     # without hide: every label placed


def test_rotation_labels_avoid_boxes():
    out = _js("rotationLabels", [{"t": "XLK", "x": 20, "y": 10}], 320, 300, [{"x0": 0, "x1": 80, "y0": 0, "y1": 30}])
    l = out["XLK"]
    assert l["y"] - 9 >= 30 or l["x"] >= 80                            # not on the quadrant name


def test_rotation_tail_fades_oldest_to_newest():
    svg = _js("rotationTailSvg", [[0, 0], [10, 10], [20, 5], [30, 15]], "#10b981", {"start": "11/14"})
    import re
    ops = [float(x) for x in re.findall(r'class="rot-seg"[^>]*stroke-opacity="([\d.]+)"', svg)]
    assert len(ops) == 3 and ops == sorted(ops) and ops[-1] == pytest.approx(0.8)
    assert 'data-trail-n="4"' in svg and ">11/14</text>" in svg
    assert _js("rotationTailSvg", [[1, 1]], "#000", {}) == ""
