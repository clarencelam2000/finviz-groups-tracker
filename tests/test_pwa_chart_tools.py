"""CHART-MEASURE / CHART-STOP-RULER / FLIP-THUMB-BAR (2026-12-22).

The touch rule these tests hold: a finger sliding on the price chart always reads day by day,
whatever tool is open; ruler lines move only by their handles in the price gutter.
Node: pcMeasure, pcRulerCalc, pcRulerScale, pcRulerStops, pcRulerHandles (pure).
Playwright: real touch events on Lookup's chart at phone size. The ruler → trade ticket hand-off is
in test_pwa_trade_ticket.py."""
import json
import shutil
import subprocess

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_card_chart import HTML
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const c of ['PC_PLOT_PX', 'PC_RULER_ROOM', 'PC_RULER_HANDLE_PX']) code += src.match(new RegExp('\\n    (const ' + c + ' = [^\\n]*;)'))[1] + '\n';
for (const f of ['pcMeasure', 'pcRulerCalc', 'pcRulerScale', 'pcRulerStops', 'pcRulerY', 'pcGutterLabels', 'pcRulerHandles']) {
  const i = src.indexOf('\n    function ' + f + '(');
  const one = src.slice(i + 1, src.indexOf('\n', i + 1));
  code += one.trimEnd().endsWith('}') ? one + '\n' : src.slice(i, src.indexOf('\n    }\n', i) + 7);
}
console.log(JSON.stringify(eval(code + ';' + call)(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_measure_reads_earlier_to_later_whichever_way_the_finger_goes():
    # stock +20%, RS line (stock / SPY) +10% → SPY moved 1.2 / 1.1 − 1
    m = {"c": [100, 110, 120], "atr": [5, 5, 6], "rs": [1.0, 1.05, 1.1]}
    x = _js("pcMeasure", m, 0, 2)
    assert x == _js("pcMeasure", m, 2, 0)
    assert (x["a"], x["b"], x["n"]) == (0, 2, 2)
    assert x["pct"] == pytest.approx(20) and x["usd"] == 20 and x["atr"] == 4
    assert x["bench"] == pytest.approx((1.2 / 1.1 - 1) * 100)
    assert x["rel"] == pytest.approx(x["pct"] - x["bench"])


def test_measure_same_day_and_missing_reads():
    assert _js("pcMeasure", {"c": [100, 110]}, 1, 1) is None
    x = _js("pcMeasure", {"c": [100, 110], "atr": [None, 3], "rs": [None, 1]}, 0, 1)
    assert x["atr"] is None and x["bench"] is None and x["rel"] is None


def test_ruler_arithmetic_and_stop_above_entry():
    q = _js("pcRulerCalc", 100, 95, 2.5)
    assert q == {"ok": True, "risk": 5, "pct": 5, "atr": 2, "r": [105, 110, 115]}
    assert _js("pcRulerCalc", 100, 95, None)["atr"] is None
    for e, s in ((100, 100), (100, 101), (0, 5), (100, 0)):
        assert _js("pcRulerCalc", e, s, 2) == {"ok": False}


def test_ruler_scale_keeps_room_past_a_line_at_the_edge_only():
    assert _js("pcRulerScale", 90, 110, {"e": 101, "s": 98}) == {"lo": 90, "hi": 110}
    sc = _js("pcRulerScale", 90, 110, {"e": 101, "s": 85})
    assert sc["lo"] == pytest.approx(85 - 25 * 0.08) and sc["hi"] == 110


def test_ruler_stop_choices_sit_under_the_entry_nearest_first():
    m = {"n": 2, "d": ["2026-12-18", "2026-12-21"], "l": [95, 98], "ema21": [0, 99], "sma50": [0, 105]}
    assert _js("pcRulerStops", m, 100) == [{"label": "21EMA", "p": 99}, {"label": "12/21 low", "p": 98},
                                           {"label": "12/18 low", "p": 95}]


def test_ruler_handles_never_overlap():
    h = _js("pcRulerHandles", {"e": 100, "s": 99.9}, 50, 150)
    assert h["s"] - h["e"] >= 32 / 200 * 100 - 1e-6


@pytest.mark.functional
def test_sliding_always_reads_days_and_only_handles_move_the_ruler():
    def check(page, _calls):
        _search(page, "AVGO", "vs 50MA")
        page.set_viewport_size({"width": 390, "height": 844})
        page.add_style_tag(content=".absolute{position:absolute}.relative{position:relative}.hidden{display:none!important}"
                                   ".w-full{width:100%}.block{display:block}.inset-0{inset:0}")
        page.evaluate("document.getElementById('pc-setup').scrollIntoView({block: 'center'})")
        cdp = page.context.new_cdp_session(page)
        cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})

        def touch(kind, x=0, y=0):
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind == "touchEnd" else [{"x": x, "y": y}]})

        def slide(x0, y0, x1, y1):
            touch("touchStart", x0, y0)
            for i in range(1, 7):
                touch("touchMove", x0 + (x1 - x0) * i / 6, y0 + (y1 - y0) * i / 6)
            touch("touchEnd")

        def loc(sel):
            return page.locator("#pc-setup " + sel)

        def stop():
            return float(loc(".pc-rl-in[data-k='s']").input_value())

        def tap(sel):       # a click event: a synthetic tap right after a slide is eaten by Chromium
            loc(sel).dispatch_event("click")

        def slide_days(fx0, fx1, dy=2):
            b = loc(".pc-plot").bounding_box()
            slide(b["x"] + b["width"] * fx0, b["y"] + 80, b["x"] + b["width"] * fx1, b["y"] + 80 + dy)

        measure, read = loc(".pc-tool-measure"), loc(".pc-read")
        last = read.inner_text()
        # Measure with no day read yet: the next day touched becomes the start.
        tap(".pc-tool-measure")
        assert "Pick the start day" in measure.inner_text()
        slide_days(0.2, 0.25)
        assert "✕ From" in measure.inner_text()
        tap(".pc-tool-measure")
        assert measure.inner_text().strip() == "⇤ Measure"

        slide_days(0.7, 0.3)
        assert read.inner_text() != last and "Measure from" in measure.inner_text()
        tap(".pc-tool-measure")
        assert "✕ From" in measure.inner_text()
        slide_days(0.3, 0.6)
        assert "→" in read.inner_text() and "sessions" in read.inner_text() and "ATR" in read.inner_text()

        tap(".pc-tool-ruler")                               # one tool at a time
        assert loc(".pc-pin").count() == 0
        s0, h = stop(), loc(".pc-rl-h[data-k='s']").bounding_box()
        slide(h["x"] + 12, h["y"] + 16, h["x"] + 12, h["y"] + 46)
        s1 = stop()
        assert s1 < s0
        before = read.inner_text()
        slide_days(0.7, 0.2, dy=30)
        assert stop() == s1 and read.inner_text() != before  # the slide read a day, moved no line
        # Typing a price and then dragging moves by the finger's distance, no jump to the edge.
        box = loc(".pc-rl-in[data-k='s']")
        typed = round(s1 - 3, 2)
        box.click()
        box.press("Control+a")
        page.keyboard.type(str(typed))
        page.evaluate("__chartOverlay('pc-setup', 'ema9')")   # a redraw arrives while typing
        assert page.evaluate("document.activeElement.classList.contains('pc-rl-in')") and stop() == typed
        h = loc(".pc-rl-h[data-k='s']").bounding_box()
        slide(h["x"] + 12, h["y"] + 16, h["x"] + 12, h["y"] + 20)
        page.wait_for_timeout(500)
        assert 0 < typed - stop() < 8
        assert "Release" not in page.locator("#pull-label").inner_text()
        # The first tap after typing reaches its button.
        box.click()
        page.keyboard.type("1")
        chip = loc(".pc-rl-chip").first
        want = float(chip.get_attribute("data-p"))
        chip.click()
        assert stop() == want
        page.wait_for_timeout(500)
        loc(".pc-rl-in[data-k='s']").fill("999")
        assert "under the entry" in loc(".pc-rl-sum").inner_text()
        assert loc(".pc-rl-use").count() == 0               # no ticket outside Morning
        tap(".pc-tool-ruler")
        assert loc(".pc-rl-h").count() == 0
    _run(check, _lookup_any)
