"""ETF-CHARTS: the PWA's pure ETF chart helpers (Node, no browser).

overlayLines() / etfBasketOverlay() — a group's basket index vs its ETFs vs SPY as % change;
rotationPoints() / rotationQuad() — the Themes → ETFs Rotation view (relative rotation vs SPY).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "docs" / "index.html"

FUNCS = ["overlayLines", "etfBasketOverlay", "rotationQuad", "rotationPoints"]
CONSTS = ["ETF_OVERLAY_SESSIONS", "ROTATION"]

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
