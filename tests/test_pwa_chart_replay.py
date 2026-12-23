"""CHART-REPLAY (2026-12-22): full screen hides every bar after a day and steps forward.

Node: pcCut (nothing later than the day is left), pcReplayTrade (the practice trade's fills and R).
Playwright: the flow in full screen, and that the card gets its own tools back."""
import json
import re
import shutil
import subprocess

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_chart_day as day, test_pwa_chart_weekly as weekly
from tests.test_pwa_card_chart import HTML
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [call, args] = JSON.parse(process.argv[2]);
let code = 'const _pcCutMemo = new WeakMap();\n' + src.match(/\n    (const PC_REPLAY_KEEP = [^\n]*;)/)[1] + src.match(/\n    (const _setupFmtD = [^\n]*;)/)[1] + '\n';
for (const f of ['pcTick', 'pcSigned', 'pcCut', 'pcReplayTrade', 'pcReplayTradeText']) {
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
    assert text == "Practice: bought 12/1 at 100.00 · 2 sessions · now +2.0R, best close +2.0R · stop 95.00"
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
    assert _trade(103, [(D[0], 100)], D[0])[1] == "Practice: waiting since 12/1 for the price to rise to your entry, 103.00. Next day keeps waiting."
    x, _ = _trade(103, [(D[0], 100)], D[1])
    assert x["state"] == "out" and x["same"] and x["r"] == -1    # low 99 the same day: the worse order is assumed
    x, _ = _trade(103, [(D[0], 98)], D[1])
    assert x["state"] == "open" and x["fill"] == {"d": D[1], "p": 103} and x["r"] == pytest.approx(0.4)
    gap = {**BARS, "o": [99, 104, 105, 93, 90], "l": [98, 104, 104, 90, 88]}
    assert _trade(103, [(D[0], 98)], D[1], gap)[0]["fill"]["p"] == 104          # a buy stop gapped over fills at the open
    dip = {**BARS, "l": [98, 97, 104, 90, 88]}
    x, _ = _trade(97.5, [(D[0], 96)], D[1], dip)                # under the first day's low: waits for a dip
    assert x["fill"] == {"d": D[1], "p": 97.5} and x["intra"] is False
    low = {**BARS, "o": [99, 97, 105, 93, 90], "l": [98, 96, 104, 90, 88]}
    assert _trade(97.5, [(D[0], 97.2)], D[1], low)[1] == "Practice: 12/2 opened under your stop, no trade"

    # a stop moved before the buy is the one R is measured against
    x, _ = _trade(108, [(D[0], 100), (D[1], 106)], D[3])
    assert x["fill"]["d"] == D[2] and x["state"] == "out" and x["r"] == -1
    assert _trade(4.57, [(D[0], 4)], D[0], {**BARS, "c": [4.567, 5, 5, 5, 5]})[0]["state"] == "open"    # the ruler rounds to cents


def _start(page):
    _search(page, "AVGO", "vs 50MA")
    page.locator("#pc-setup .pc-full-btn").dispatch_event("click")
    page.locator("#chart-full .pc-replay-btn").dispatch_event("click")


def test_a_practice_stop_can_trail_and_stepping_back_undoes_it():
    def check(page, _):
        full = lambda sel: page.locator("#chart-full " + sel)
        trade = lambda: full(".pc-replay-trade").inner_text()
        _start(page)
        full(".pc-tool-ruler").dispatch_event("click")
        e = float(full(".pc-rl-in").nth(0).input_value())
        put = lambda s: page.evaluate(f"__pcRulerSet('pc-full','s','{s}',true)")
        put(e - 2.5)
        page.evaluate("__pcReplayStep(1)")
        page.evaluate("__pcReplayStep(-1)")
        put(e + 1)                                              # still the day it was set: no stop over the entry
        assert "has to be under" in full(".pc-rl-sum").inner_text()
        page.evaluate("__pcReplayStep(1)")
        assert "1 session" in trade() and "no trade" not in trade()
        page.evaluate("__pcReplayStep(-1)")
        page.evaluate("__pcReplayStep(10)")                     # close +5, low +4
        full(".pc-tool-ruler").dispatch_event("click")          # off and on again keeps the running trade
        full(".pc-tool-ruler").dispatch_event("click")
        assert float(full(".pc-rl-in").nth(0).input_value()) == e
        put(e + 5)
        assert "+2.0R if hit there" in full(".pc-rl-sum").inner_text()
        page.evaluate("__pcReplayStep(1)")                      # low +4.5: under the raised stop
        assert "stopped" in trade() and "+2.0R" in trade()
        page.evaluate("__pcReplayStep(-6)")
        assert float(full(".pc-rl-in").nth(1).input_value()) == e - 2.5
        page.evaluate("__pcReplayStep(5)")
        assert "10 sessions · now +2.0R" in trade()
    _run(check, _lookup_any)


def test_1d_replay_on_weekly_then_close_keeps_the_daily_measurement():
    def check(page, _):
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        day._serve(page, {"AVGO": day._reply(prev=_bars()["c"][-1]), "SPY": day._reply("SPY")}, [])
        weekly._serve(page, {"ok": True}, [])
        card = lambda sel: page.locator("#pc-setup " + sel)
        full = lambda sel: page.locator("#chart-full " + sel)
        _search(page, "AVGO", "vs 50MA")
        for _i in range(6):
            card(".pc-nudge").nth(0).dispatch_event("click")
        card(".pc-tool-measure").dispatch_event("click")
        mine = card(".pc-tool-measure").inner_text()
        assert mine.startswith("✕ From")
        card(".pc-day").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='5-minute price chart']", state="attached")
        card(".pc-nudge").nth(0).dispatch_event("click")          # a minute picked on 1D
        card(".pc-full-btn").dispatch_event("click")
        full(".pc-replay-btn").dispatch_event("click")
        full(".pc-tool-measure").dispatch_event("click")
        full(".pc-week").dispatch_event("click")
        page.wait_for_function("document.querySelector('#chart-full .pc-replay-next').innerText.includes('week')")
        full(".pc-replay-btn").dispatch_event("click")
        page.evaluate("__pcFullClose()")
        assert errs == []
        card(".pc-week").dispatch_event("click")
        assert card(".pc-tool-measure").inner_text() == mine
    _run(check, _lookup_any)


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
        assert read().startswith(fmt(d[-41])) and "40 hidden" in full(".pc-replay-read").inner_text()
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
        assert "bought" not in full(".pc-replay-trade").inner_text()
        page.evaluate("__pcReplayStep(500)")
        assert read().startswith(fmt(d[-1])) and full(".pc-replay-next").is_disabled()
        full(".pc-replay-dice").dispatch_event("click")
        assert int(re.search(r"(\d+) hidden", full(".pc-replay-read").inner_text())[1]) >= 20
        page.keyboard.press("Escape")
        assert page.locator("#chart-full").count() == 0
        assert page.locator("#pc-setup .pc-read").inner_text().startswith(fmt(d[-1]))
        assert [i.input_value() for i in page.locator("#pc-setup .pc-rl-in").all()] == mine
    _run(check, _lookup_any)


def test_a_practice_sale_ends_the_trade_at_that_close():
    t = {"d": D[0], "e": 100, "stops": [{"d": D[0], "s": 95}], "sold": D[2]}
    x = _js("pcReplayTrade", BARS, t, D[4])
    assert (x["state"], x["sold"], x["r"], x["exit"]) == ("out", True, 2, {"d": D[2], "p": 110})
    assert "sold 12/3 at 110.00: +2.0R" in _js("pcReplayTradeText", t, x)
    assert _js("pcReplayTrade", BARS, t, D[1])["state"] == "open"                                # not known yet
    assert _js("pcReplayTrade", BARS, {**t, "sold": D[3]}, D[4])["r"] == -1.4                      # the stop came first
    x = _js("pcReplayTrade", BARS, {**t, "e": 97}, D[2])
    assert x["state"] == "wait" and x["up"] is False


def test_a_price_inside_the_days_candle_is_bought_that_day():
    # Owner, 2026-12-23: SPY 6/26, entry on the long lower wick, stop at its low.
    b = {"d": D[:3], "o": [728.95, 736.53, 741.29], "h": [736.53, 741.56, 748.02], "l": [716.58, 732.09, 740.89], "c": [728.99, 741.00, 746.77]}
    x, text = _trade(724.34, [(D[0], 716.58)], D[2], b)
    assert (x["state"], x["fill"]) == ("open", {"d": D[0], "p": 724.34}) and round(x["r"], 2) == 2.89
    assert "bought 12/1 at 724.34 during the day" in text
    assert "also touched that day; counts from the next session" in _trade(724.34, [(D[0], 716.58)], D[0], b)[1]
    # The exact high or low is an order for a break or a retest; the stop works from the next session.
    assert _trade(736.53, [(D[0], 716.58)], D[0], b)[0]["state"] == "wait"
    assert _trade(735, [(D[0], 733)], D[1], b)[0]["r"] == -1


def test_selling_part_banks_it_and_the_rest_runs():
    t = {"d": D[0], "e": 100, "stops": [{"d": D[0], "s": 95}], "parts": [{"d": D[1], "q": 0.2}]}
    x = _js("pcReplayTrade", BARS, t, D[2])
    assert round(x["r"], 6) == round(0.2 * 1 + 0.8 * 2, 6) and x["left"] == 0.8                    # +1R on 20%, +2R on 80%
    assert "20% sold early" in _js("pcReplayTradeText", t, x) and "(whole trade)" in _js("pcReplayTradeText", t, x)
    x = _js("pcReplayTrade", BARS, t, D[4])
    assert x["state"] == "out" and round(x["r"], 6) == round(0.2 * 1 + 0.8 * -1.4, 6)
    t["parts"] = [{"d": D[4], "q": 0.5}]                                                          # after the stop: never happened
    assert _js("pcReplayTrade", BARS, t, D[4])["left"] == 1


def test_the_exact_high_waits_with_yahoos_raw_prices():
    b = {"d": D[:2], "o": [728.950012, 736.530029], "h": [736.530029296875, 741.559998], "l": [716.5800170898438, 732.090027], "c": [728.989990234375, 741]}
    assert _trade(736.53, [(D[0], 716.58)], D[0], b)[0]["state"] == "wait"
    assert _trade(716.58, [(D[0], 710)], D[0], b)[0]["state"] == "wait"
    assert "also touched that day" in _trade(724.34, [(D[0], 716.58)], D[0], b)[1]
    # SPY 7/9: a break order a few cents over a strong close never traded that day.
    b = {"d": D[:1], "o": [747.35], "h": [751.969971], "l": [745.59], "c": [751.710022]}
    assert _trade(751.99, [(D[0], 745)], D[0], b)[0]["state"] == "wait"
