"""CHART-REPLAY (2026-12-22): full screen hides every bar after a day and steps forward.

Node: pcCut (nothing later than the day is left), pcReplayTrade (the practice trade's fills and R).
Playwright: the flow in full screen, and that the card gets its own tools back."""
import json
import re
import shutil
import subprocess

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_card_chart import HTML
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [call, args] = JSON.parse(process.argv[2]);
let code = 'const _pcCutMemo = new WeakMap();\n' + src.match(/\n    (const _setupFmtD = [^\n]*;)/)[1] + '\n';
for (const f of ['pcSigned', 'pcCut', 'pcReplayTrade', 'pcReplayTradeText']) {
  const i = src.indexOf('\n    function ' + f + '('), one = src.slice(i + 1, src.indexOf('\n', i + 1));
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


def test_cut_leaves_nothing_after_the_day():
    b = {"d": ["2026-12-01", "2026-12-02", "2026-12-04"], "c": [1, 2, 3], "v": [4, 5, 6], "tf": "w"}
    assert _js("pcCut", b, "2026-12-03") == {"cut": True, "d": b["d"][:2], "c": [1, 2], "v": [4, 5], "tf": "w"}
    assert _js("pcCut", b, "2026-12-04") == b
    # the same object each time, or every redraw would recompute the levels
    assert _js("(b => pcCut(b, '2026-12-02') === pcCut(b, '2026-12-03'))", b) is True


D = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"]
#        close 100    up            up            stop gapped   after
BARS = {"d": D, "o": [99, 101, 105, 93, 90], "h": [101, 106, 112, 95, 92], "l": [98, 99, 104, 90, 88], "c": [100, 105, 110, 92, 91]}


def _trade(e, stops, day, bars=BARS):
    t = {"d": D[0], "e": e, "stops": [{"d": d, "s": s} for d, s in stops]}
    x = _js("pcReplayTrade", bars, t, day)
    return x, _js("pcReplayTradeText", t, x)


def test_practice_trade_bought_at_the_close():
    x, text = _trade(100, [(D[0], 95)], D[2])
    assert (x["state"], x["n"], x["r"], x["best"]) == ("open", 2, 2, 2)
    assert text == "Practice: bought 12/1 at 100.00 · 2 sessions · now +2.0R, best close +2.0R"
    x, text = _trade(100, [(D[0], 95)], D[4])
    assert x["exit"] == {"d": D[3], "p": 93}                    # opened under the stop: the open, not 95
    assert x["r"] == pytest.approx(-1.4) and x["best"] == 2
    assert text == "Practice: bought 12/1 at 100.00 · stopped 12/4 at 93.00: -1.4R, best close +2.0R"
    assert _trade(100, [(D[0], 95)], D[0])[0]["r"] == 0


def test_practice_stop_moved_up_counts_from_the_next_session():
    x, _ = _trade(100, [(D[0], 95), (D[2], 104.5)], D[2])
    assert x["state"] == "open"                                 # that day's low was under it, but it was set at the close
    x, _ = _trade(100, [(D[0], 95), (D[2], 104.5)], D[3])
    assert x["exit"]["p"] == 93 and x["r"] == pytest.approx(-1.4)   # R against the first stop


def test_practice_orders_above_and_under_the_close():
    assert _trade(103, [(D[0], 100)], D[0])[1] == "Practice: buy at 103.00, set 12/1: not reached yet"
    x, _ = _trade(103, [(D[0], 100)], D[1])
    assert x["state"] == "out" and x["same"] and x["r"] == -1    # low 99 the same day: the worse order is assumed
    x, _ = _trade(103, [(D[0], 98)], D[1])
    assert x["state"] == "open" and x["fill"] == {"d": D[1], "p": 103} and x["r"] == pytest.approx(0.4)
    gap = {**BARS, "o": [99, 104, 105, 93, 90], "l": [98, 104, 104, 90, 88]}
    assert _trade(103, [(D[0], 98)], D[1], gap)[0]["fill"]["p"] == 104          # a buy stop gapped over fills at the open
    x, _ = _trade(99.5, [(D[0], 98)], D[1])
    assert x["fill"]["p"] == 99.5
    low = {**BARS, "o": [99, 97, 105, 93, 90], "l": [98, 96, 104, 90, 88]}
    assert _trade(99.5, [(D[0], 98)], D[1], low)[1] == "Practice: 12/2 opened under your stop, no trade"


def test_replay_steps_and_gives_the_card_its_view_back():
    d = _bars()["d"]
    fmt = lambda x: f"{int(x[5:7])}/{int(x[8:])}"

    def check(page, _):
        full = lambda sel: page.locator("#chart-full " + sel)
        read = lambda: full(".pc-read").inner_text()
        _search(page, "AVGO", "vs 50MA")
        page.evaluate("__priceChartRange('pc-setup','3M')")
        page.locator("#pc-setup .pc-tool-ruler").dispatch_event("click")
        page.locator("#pc-setup .pc-full-btn").dispatch_event("click")
        mine = [i.input_value() for i in full(".pc-rl-in").all()]
        full(".pc-replay-btn").dispatch_event("click")
        assert read().startswith(fmt(d[-41])) and "40 sessions hidden" in full(".pc-replay-read").inner_text()
        assert full(".pc-rl-in").count() == 0 and full(".pc-day").count() == 0
        full(".pc-replay-next").dispatch_event("click")
        page.keyboard.press("ArrowRight")
        assert read().startswith(fmt(d[-39]))
        # every close rises 0.5: bought on this close, the stop 2.50 under it → +0.2R a session
        full(".pc-tool-ruler").dispatch_event("click")
        entry = float(full(".pc-rl-in").nth(0).input_value())
        page.evaluate(f"__pcRulerSet('pc-full','s','{entry - 2.5}',true)")
        page.evaluate("__pcReplayStep(5)")
        assert "5 sessions · now +1.0R" in full(".pc-replay-trade").inner_text()
        page.evaluate("__pcReplayStep(-5)")
        assert "now 0.0R" in full(".pc-replay-trade").inner_text()
        page.evaluate("__pcReplayStep(-1)")                      # before the trade: it is gone
        assert "Practice:" not in full(".pc-replay-trade").inner_text()
        page.evaluate("__pcReplayStep(500)")
        assert read().startswith(fmt(d[-1])) and full(".pc-replay-next").is_disabled()
        full(".pc-replay-dice").dispatch_event("click")
        assert int(re.search(r"(\d+) sessions hidden", full(".pc-replay-read").inner_text())[1]) >= 20
        page.keyboard.press("Escape")
        assert page.locator("#chart-full").count() == 0
        assert page.locator("#pc-setup .pc-read").inner_text().startswith(fmt(d[-1]))
        assert [i.input_value() for i in page.locator("#pc-setup .pc-rl-in").all()] == mine
    _run(check, _lookup_any)
