"""CHART-MEASURE / CHART-STOP-RULER / FLIP-THUMB-BAR (2026-12-22).

The touch rule these tests hold: a finger sliding on the price chart always reads day by day,
whatever tool is open; ruler lines move only by their handles in the price gutter.
Node: pcMeasure, pcRulerCalc, pcRulerScale, pcRulerStops, pcRulerHandles (pure).
Playwright: real touch events on Lookup's chart at phone size. The ruler → trade ticket hand-off is
in test_pwa_trade_ticket.py."""
import datetime as dt
import json
import shutil
import subprocess

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_card_chart import HTML
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search, _set_clock

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const c of ['PC_PLOT_PX', 'PC_GAP_NIGHTS', 'PC_GAP_MIN_NIGHTS', 'PC_RULER_ROOM', 'PC_RULER_HANDLE_PX', 'PC_SWING_BARS', 'RS_PAIR_NEXT', 'PC_DIV_RSI_MIN', 'PC_FIB_LEVELS', 'PC_SEEN_MIN', 'PC_STORY_FIT_X', '_setupFmtD', 'PC_EARN_WHEN', 'EARNINGS_MONTH_ABBR']) code += src.match(new RegExp('\\n    (const ' + c + ' = [^\\n]*;)'))[1] + '\n';
for (const f of ['weekMonday', 'rsDivergence', 'rsPairs', 'groupPairs', 'pcFib', 'pcFibLeg', 'pcFibHtml', 'pcWatchAt', 'posEtDate', 'posStoryExit', 'pcStoryFits', 'pcStoryCut', 'pcSince', 'pcSeenNext', 'pcEarnings', 'pcEarnAt', 'pcEarnText', 'pcSigned', 'parseEarningsInfo', 'pcSwing', 'pcSwingHtml', 'posStory', 'pcStoryAt', 'pcStopSteps', 'pcMeasure', 'pcRulerCalc', 'pcNightGaps', 'pcGapLineHtml', 'pcGapLineFor', 'pcRulerScale', 'pcRulerStops', 'pcRulerY', 'pcGutterLabels', 'pcRulerHandles']) {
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
    m = {"c": [100, 110, 120], "l": [99, 109, 119], "h": [101, 111, 121], "atr": [5, 5, 6], "rs": [1.0, 1.05, 1.1]}
    x = _js("pcMeasure", m, 0, 2)
    assert x == _js("pcMeasure", m, 2, 0)
    assert (x["a"], x["b"], x["n"]) == (0, 2, 2)
    assert x["pct"] == pytest.approx(20) and x["usd"] == 20 and x["atr"] == 4
    assert x["bench"] == pytest.approx((1.2 / 1.1 - 1) * 100)
    assert x["rel"] == pytest.approx(x["pct"] - x["bench"])


def test_measure_same_day_and_missing_reads():
    assert _js("pcMeasure", {"c": [100, 110], "l": [99, 109], "h": [101, 111]}, 1, 1) is None
    x = _js("pcMeasure", {"c": [100, 110], "l": [99, 109], "h": [101, 111], "atr": [None, 3], "rs": [None, 1]}, 0, 1)
    assert x["atr"] is None and x["bench"] is None and x["rel"] is None


def _swings(c, rsi, macd):
    """Closes decide a swing; the wicks point the other way on purpose (bigger on every other day)."""
    w = [0.1 + 3 * (i % 2) for i in range(len(c))]
    return {"c": c, "l": [x - y for x, y in zip(c, w)], "h": [x + y for x, y in zip(c, w)], "rsi": rsi, "macd": macd, "atr": [1] * len(c)}


LOWS = [12, 11, 10, 11, 12, 13, 12, 10.5, 9, 10, 11]      # swing lows at 2 and 8


def test_measure_names_a_bullish_divergence_low_to_low():
    rsi = [40, 35, 25, 40, 50, 55, 50, 40, 33, 40, 45]
    macd = [0, -1, -2, -1, 0, 0, 0, -1, -1.5, -1, 0]
    x = _js("pcMeasure", _swings(LOWS, rsi, macd), 8, 2)
    assert x["rsi"] == [25, 33] and x["macd"] == [-2, -1.5]
    assert x["swing"] == {"kind": "low", "p": [10, 9], "div": "bullish", "by": ["RSI", "MACD"], "wait": 0}
    # RSI also lower, MACD unknown: the swings are still read, with no divergence.
    y = _js("pcMeasure", _swings(LOWS, [30 if i == 2 else 20 for i in range(11)], [None] * 11), 2, 8)
    assert y["macd"] is None and y["swing"]["div"] is None
    # Less than PC_DIV_RSI_MIN apart is rounding, not a divergence.
    z = _js("pcMeasure", _swings(LOWS, [30.0 if i == 2 else 30.5 for i in range(11)], [None] * 11), 2, 8)
    assert z["swing"]["div"] is None


def test_measure_names_a_bearish_divergence_high_to_high_only():
    highs = [30 - x for x in LOWS]                         # swing highs at 2 and 8, the second higher
    m = _swings(highs, [75 if i == 2 else 60 for i in range(11)], [2 if i == 2 else 3 for i in range(11)])
    assert _js("pcMeasure", m, 2, 8)["swing"] == {"kind": "high", "p": [20, 21], "div": "bearish", "by": ["RSI"], "wait": 0}
    assert _js("pcMeasure", m, 2, 5)["swing"] is None      # high to low: no comparison


def test_fib_levels_run_wick_to_wick_and_say_how_much_was_given_back():
    m = {"c": [102, 110, 118, 112, 109, 115], "l": [100, 108, 115, 111, 107, 113], "h": [104, 112, 120, 116, 111, 119]}
    f = _js("pcMeasure", m, 2, 0)["fib"]
    assert (f["up"], f["from"], f["to"], f["ext"]) == (True, 100, 120, None)
    assert [round(x["p"], 2) for x in f["levels"]] == [115.28, 112.36, 110, 107.64, 104.28]
    assert f["deep"] == {"p": 107, "k": 4, "f": pytest.approx(0.65)}
    # Picked a day early, or across a dip: the real low-to-high move inside is used.
    dip = {"c": [110, 101, 118, 112], "l": [108, 99, 115, 110], "h": [112, 104, 120, 116]}
    f = _js("pcFib", dip, 0, 2)
    assert (f["from"], f["to"], f["kf"], f["kt"]) == (99, 120, 1, 2)
    # A new high ends the leg: what came after it doesn't count.
    g = _js("pcFib", {**m, "h": [104, 112, 120, 121, 111, 119]}, 0, 2)
    assert g["ext"] == 3 and g["deep"] is None
    # A fall reads the other way round: high to low, and the bounce wins it back.
    d = {"c": [118, 102, 110], "l": [116, 100, 107], "h": [120, 105, 112]}
    f = _js("pcFib", d, 0, 1)
    assert (f["up"], f["from"], f["to"]) == (False, 120, 100) and f["levels"][3]["p"] == pytest.approx(112.36)
    assert f["deep"]["f"] == pytest.approx(0.6)
    assert _js("pcFib", {"c": [5, 5], "l": [4, 4], "h": [6, 6]}, 0, 1) is None


def test_fib_after_the_leg_names_days_and_never_passes_100_percent():
    say = lambda m, a, b: _js("((m, a, b) => pcFibHtml(pcFib(m, a, b), k => 'd' + k).replace(/<[^>]+>/g, '').trim())", m, a, b)
    m = {"c": [102, 118, 110, 99, 90], "l": [100, 115, 107, 98, 80], "h": [104, 120, 114, 105, 95]}
    assert say(m, 0, 1) == "· Fib 100.00 → 120.00, then gave back all of it by d3"
    assert say({k: v[:3] for k, v in m.items()}, 0, 1) == "· Fib 100.00 → 120.00, then gave back 65% (107.00 on d2)"
    assert say({"c": [102, 118, 121], "l": [100, 115, 117], "h": [104, 120, 122]}, 0, 1) == "· Fib 100.00 → 120.00, then new high d2"
    # A pullback that closes just under the start, still over its low: the rally is kept.
    assert say({"c": [102, 118, 101], "l": [100, 115, 100.5], "h": [104, 120, 114]}, 0, 2).startswith("· Fib 100.00 → 120.00, then gave back 98%")
    # The mirror: the spike came on the first day, and price closed a little higher.
    assert say({"c": [101, 80, 102], "l": [98, 78, 99], "h": [120, 90, 103]}, 0, 2).startswith("· Fib 120.00 → 78.00, then won back 60%")


def test_measure_gives_the_rs_line_change():
    m = {"c": [100, 110, 120], "l": [99, 109, 119], "h": [101, 111, 121], "rs": [2.0, 2.1, 2.2]}
    assert _js("pcMeasure", m, 0, 2)["rs"] == pytest.approx(10)
    assert _js("pcMeasure", {**m, "rs": [None, 2.1, 2.2]}, 0, 2)["rs"] is None


def test_watch_mark_sits_on_the_day_added_or_the_session_before():
    d = ["2026-12-17", "2026-12-18", "2026-12-21"]
    at = lambda day, days=d, **k: _js("pcWatchAt", {"d": days, "n": len(days), **k}, day)
    assert [at("2026-12-18"), at("2026-12-20"), at("2026-12-22"), at("2026-12-01"), at("")] == [1, 1, 2, -1, -1]
    assert at("2026-12-16", ["2026-12-11", "2026-12-18"], wk=True) == 1
    assert at("2026-12-19", ["2026-12-11", "2026-12-18", "2026-12-22"], wk=True) == 1      # a Saturday add stays in its week


def test_earnings_mark_the_session_that_traded_on_the_report():
    daily = {"d": ["2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21"], "c": [100, 110, 121, 133.1]}
    say = lambda day, s, now=("2026-12-21", 1000): _js("((b, e, n) => { const x = pcEarnings(b, e, { date: n[0], mins: n[1] }); return x && [x.react, pcEarnText(x, true)]; })", daily, {"day": day, "session": s}, now)
    assert say("2026-12-17", "a") == ["2026-12-18", "E 12/17 after the close: +10.0% next session, +10.0% since"]
    assert say("2026-12-17", "b") == ["2026-12-17", "E 12/17 before the open: +10.0% that session, +21.0% since"]
    assert say("2026-12-19", None) == ["2026-12-21", "E 12/19: +10.0% that session so far"]
    assert say("2026-12-21", "a") == [None, "E 12/21 after the close: no session since"]
    assert say("2026-12-21", "a", ("2026-12-21", 900)) == [None, "E next: 12/21 after the close"]          # due tonight
    assert say("2026-12-22", "b", ("2026-12-22", 500)) == [None, "E next: 12/22 before the open"]
    assert say("2026-12-22", "b", ("2026-12-22", 600)) == [None, "E 12/22 before the open: no session since"]
    assert say("2026-12-20", "a", ("2026-12-21", 500))[0] == "2026-12-21"
    assert say("2027-01-07", "b") == [None, "E next: 1/7 before the open"]
    assert say("2026-11-01", "a") is None                                                 # older than the bars
    e = {"react": "2026-12-17"}
    assert _js("pcEarnAt", {"d": daily["d"]}, e) == 1
    assert _js("pcEarnAt", {"d": ["2026-12-11", "2026-12-18"], "wk": True}, e) == 1
    assert _js("pcEarnAt", {"d": ["2026-12-17 09:25", "2026-12-17 09:30"], "npre": 1}, e) == 1
    assert _js("pcEarnAt", {"d": ["2026-12-21"]}, e) == -1


def test_a_december_report_read_in_january_is_last_years():
    f = "((v, y, mo, d) => { const x = parseEarningsInfo(v, new Date(y, mo, d)); return [x.date.getFullYear(), x.daysUntil]; })"
    assert _js(f, "Dec 17/a", 2027, 0, 5) == [2026, -19]
    assert _js(f, "Jan 07/b", 2026, 11, 22) == [2027, 16]
    assert _js(f, "Nov 03/a", 2026, 11, 22) == [2026, -49]


def test_swing_counts_the_sessions_left_of_the_view():
    full = [95, 94, 100, 103, 104, 103, 102, 99, 101, 102, 103]    # 100 is not a swing low: 94 came before
    rsi = [20, 19, 30, 40, 40, 40, 40, 35, 40, 40, 40]
    cut = _swings(full[2:], rsi[2:], [None] * 9)
    assert _js("pcMeasure", cut, 0, 5)["swing"]["div"] == "bullish"
    cut["preC"] = full[:2]
    assert _js("pcMeasure", cut, 0, 5)["swing"] is None


def test_a_new_swing_says_how_many_sessions_are_missing():
    for extra, wait in ((0, 2), (1, 1), (2, 0)):
        lows = LOWS[:9 + extra]
        m = _swings(lows, [30] * 8 + [40] * (1 + extra), [None] * len(lows))
        w = _js("pcMeasure", m, 2, 8)["swing"]
        assert (w["div"], w["wait"]) == ("bullish", wait)
        assert ("not confirmed" in _js("pcSwingHtml", w)) == (wait > 0)


def test_a_difference_too_small_to_show_names_no_divergence():
    macd = [-0.501 if i == 2 else -0.499 for i in range(11)]
    assert _js("pcMeasure", _swings(LOWS, [None] * 11, macd), 2, 8)["swing"]["div"] is None
    near = [9.996 if i == 8 else x for i, x in enumerate(LOWS)]
    assert _js("pcMeasure", _swings(near, [30] * 8 + [40] * 3, [None] * 11), 2, 8)["swing"]["div"] is None


def test_trade_story_stop_holds_from_the_next_session():
    p = {"entry_price": 100, "initial_stop": 95, "entry_date": "2026-08-11",
         "story": {"stops": [["2026-08-12", 97], ["2026-08-13", 101]], "trims": [["2026-08-13", 120, 7]]}}
    st = _js("posStory", p)
    assert st["r"] == 5 and st["trims"] == [["2026-08-13", 120, 7]]
    m = {"d": ["2026-08-10", "2026-08-11", "2026-08-12", "2026-08-13", "2026-08-14"]}
    assert _js("pcStopSteps", m, st) == [None, 95, 95, 97, 101]
    assert [_js("pcStoryAt", m, d) for d in ("2026-08-07", "2026-08-12", "2026-08-20")] == [-1, 2, None]


def test_trade_story_without_worker_history_draws_no_stop_line():
    st = _js("posStory", {"entry_price": 100, "initial_stop": 95, "entry_date": "2026-08-11"})
    assert st["stops"] == [] and st["trims"] == [] and st["r"] == 5
    assert _js("posStory", {"entry_price": None, "entry_date": "2026-08-11"}) is None
    assert _js("posStory", {"entry_price": 100, "initial_stop": 101, "entry_date": "2026-08-11"})["r"] is None


def test_ruler_arithmetic_and_stop_above_entry():
    q = _js("pcRulerCalc", 100, 95, 2.5)
    assert q == {"ok": True, "risk": 5, "pct": 5, "atr": 2, "r": [105, 110, 115]}
    assert _js("pcRulerCalc", 100, 95, None)["atr"] is None
    for e, s in ((100, 100), (100, 101), (0, 5), (100, 0)):
        assert _js("pcRulerCalc", e, s, 2) == {"ok": False}


def _nights(n=300, **opens):
    """Closes of 100; the open is 100 too, except on the given sessions (index from the end)."""
    o = [100.0] * n
    for k, v in opens.items():
        o[-int(k[1:])] = v
    return {"d": [f"2026-{1 + i // 28 % 12:02d}-{1 + i % 28:02d}" for i in range(n)], "o": o, "c": [100.0] * n}


def test_overnight_gaps_against_the_stop():
    b = _nights(_5=90.0, _20=96.0, _40=99.0, _60=104.0, _290=50.0)
    g = _js("pcNightGaps", b)
    assert g["n"] == 252 and [round(x[0], 6) for x in g["down"]] == [-10, -4, -1]      # the 50% one is over a year back
    assert g["down"][0][1] == b["d"][-5]
    line = lambda e, s, now=None: _js("pcGapLineHtml", {"e": e, "s": s}, _js("pcRulerCalc", e, s, None), g, now)      # noqa: E731
    text = line(100, 97.5)
    assert "from your entry" in text and ">2</b> of the last 252 moves" in text and "-10.0%" in text and "$90.00" in text and "-4.0R" in text
    assert ">1</b>" in line(100, 96)                                     # opening exactly on the stop isn't under it
    assert ">none</b>" in line(100, 80)
    held = line(100, 98, 130)                                            # a winner: the move starts at today's price
    assert "from $130.00 now" in held and ">none</b>" in held and "$117.00" in held and "+8.5R" in held
    assert line(100, 98, 97) == "" and line(100, 101) == ""


def test_overnight_line_starts_at_the_price_of_an_open_trade_only():
    call = ("((o, b, ru) => { globalThis._priceChartOpts = { X: o }; globalThis._priceCharts = { X: b };"
            " return pcGapLineFor('X', ru, pcRulerCalc(ru.e, ru.s, null)); })")
    b, ru = _nights(_5=90.0), {"e": 80, "s": 78}
    mine = [{"label": "Entry", "p": 80}, {"label": "Stop", "p": 78}]
    assert "from $100.00 now" in _js(call, {"levels": mine}, b, ru)
    assert "from your entry" in _js(call, {"levels": mine}, b, {"e": 81, "s": 78})      # the entry was moved: a plan again
    assert "from your entry" in _js(call, {}, b, ru)
    assert _js(call, {"lab": {}}, b, ru) == ""


def test_overnight_gaps_need_some_history_and_real_opens():
    assert _js("pcNightGaps", _nights(40)) is None and _js("pcNightGaps", {}) is None
    b = _nights(100, _5=90.0)
    b["o"][-9] = None
    assert _js("pcNightGaps", b)["n"] == 98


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
        bars = _bars()
        bars["o"] = [c * 0.97 if i == 200 else c for i, c in enumerate(bars["c"])]      # one night down, for Entry & stop
        bars["l"][200] = bars["o"][200] - 1
        page.route("**/bars?t=AVGO*", lambda r: r.fulfill(body=json.dumps({"symbol": "AVGO", "bars": bars}), content_type="application/json",
                                                          headers={"Access-Control-Allow-Origin": "*"}))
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
            b = None
            for _i in range(20):        # None when SPY's bars land and redraw the chart just then
                b = b or loc(".pc-plot").bounding_box()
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

        # RSI / MACD both days, a line on the price chart, and one-day steps for the end day.
        assert "RSI" in read.inner_text() and "MACD" in read.inner_text()
        assert loc(".pc-sw-p").evaluate("e => e.style.display") == ""
        assert "RS line" in read.inner_text() and loc(".pc-sw-s").evaluate("e => e.style.display") == ""
        assert loc(".pc-rs-now").count() == 0
        # Fib is on from the start, only while measuring, and its button turns it off.
        assert loc(".pc-fib-line").count() == 5 and "Fib" in read.inner_text()
        loc(".pc-tool-fib").dispatch_event("click")
        page.wait_for_function("!document.querySelector('.pc-fib-line')")
        assert "Fib" not in read.inner_text() and "✕ From" in measure.inner_text()
        loc(".pc-tool-fib").dispatch_event("click")
        page.wait_for_function("document.querySelectorAll('.pc-fib-line').length === 5")
        start, was, top = measure.inner_text(), read.inner_text(), loc(".pc-plot").bounding_box()["y"]
        loc(".pc-nudge").nth(1).dispatch_event("click")
        assert measure.inner_text() == start and read.inner_text() != was
        loc(".pc-nudge").nth(0).dispatch_event("click")
        assert read.inner_text() == was and loc(".pc-plot").bounding_box()["y"] == top

        tap(".pc-tool-ruler")                               # one tool at a time
        assert loc(".pc-pin").count() == 0
        s0, h = stop(), loc(".pc-rl-h[data-k='s']").bounding_box()
        gap = loc(".pc-rl-gap").inner_text()
        assert "Overnight from your entry" in gap and "NaN" not in gap
        slide(h["x"] + 12, h["y"] + 16, h["x"] + 12, h["y"] + 46)
        s1 = stop()
        assert s1 < s0 and loc(".pc-rl-gap").inner_text() != gap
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


def test_a_measurement_survives_redraws_and_a_leaving_mouse():
    """Opening the RSI panel, changing range or moving the mouse to the buttons keeps both days."""
    def check(page, _):
        _search(page, "AVGO", "vs 50MA")
        loc = lambda s: page.locator("#pc-setup " + s)
        tap = lambda k: loc(".pc-nudge").nth(k).dispatch_event("click")
        settle = lambda: page.wait_for_timeout(60)
        days = lambda: loc(".pc-measure span").first.inner_text()
        # Armed: step to the start day, a second tap pins it.
        loc(".pc-tool-measure").dispatch_event("click")
        for _i in range(12):
            tap(0)
        assert "Start at" in loc(".pc-tool-measure").inner_text()
        loc(".pc-tool-measure").dispatch_event("click")
        for _i in range(5):
            tap(1)
        settle()
        want = days()
        page.evaluate("__chartOverlay('pc-setup','rsi')")
        settle()
        assert days() == want
        assert loc(".pc-sw-r").evaluate("e => e.style.display") == ""
        page.evaluate("__priceChartRange('pc-setup','1Y')")
        settle()
        assert days() == want
        loc(".pc-plot").dispatch_event("pointerout", {"pointerType": "mouse", "bubbles": True})
        assert days() == want
        tap(1)
        tap(0)
        assert days() == want
    _run(check, _lookup_any)


def test_a_midweek_day_lands_in_its_week():
    m = {"wk": True, "n": 2, "d": ["2026-12-11", "2026-12-17"]}
    assert [_js("pcStoryAt", m, d) for d in ("2026-12-04", "2026-12-07", "2026-12-14", "2026-12-18", "2026-12-21")] == [-1, 0, 1, 1, None]


def test_the_earnings_mark_shows_without_opening_picks_and_switches_off():
    d = _bars()["d"][-6]                                   # a report before the open, 5 sessions before the last bar
    day = dt.date.fromisoformat(d)

    def check(page, _):
        loc = lambda sel: page.locator("#pc-setup " + sel)
        _set_clock(page, dt.datetime.combine(day + dt.timedelta(days=9), dt.time(18)))
        page.route("**/picks_latest.csv", lambda r: r.fulfill(
            body=f"date,list_category,ticker,Ticker,Earnings\n2026-07-01,leaders,AVGO,AVGO,{day:%b %d}/b\n", content_type="text/plain"))
        page.reload(wait_until="domcontentloaded")
        page.locator("[data-tab='lookup']").click()
        _search(page, "AVGO", "vs 50MA")
        page.wait_for_selector("#pc-setup .pc-earn-mark", state="attached")
        assert f"E {day.month}/{day.day} before the open: +0.3% that session, +1.4% since" in loc(".pc-earn-leg, .pc-key").all_inner_texts()
        for _i in range(5):
            loc(".pc-nudge").nth(0).dispatch_event("click")
        assert "E first session after earnings" in loc(".pc-read").inner_text()
        page.evaluate("__chartOverlay('pc-setup','open')")            # the switch is short, so it can't push the page wide
        assert "E Earnings" in loc(".pc-legend").inner_text()
        page.evaluate("__chartOverlay('pc-setup','earn')")
        assert loc(".pc-earn-mark").count() == 0 and "earnings" not in loc(".pc-read").inner_text()
    _run(check, _lookup_any)


def test_a_benchmark_lower_low_with_a_higher_low_in_the_stock():
    spy = [100, 99, 96, 98, 99, 97, 95, 97, 98, 99]
    stock = [50, 48, 47, 46, 50, 49, 48, 49, 52, 53]
    find = lambda c, b, done=10, frm=0: _js("rsDivergence", c, [x / y for x, y in zip(c, b)], done, frm)
    w = find(stock, spy)
    assert (w["a"], w["b"], w["sa"], w["sb"]) == (2, 6, 3, 6)             # the stock bottomed a day after SPY
    assert (w["bench"], w["stock"]) == (-1.0, 4.3)
    assert find(stock, spy, 8) is None                                    # the 2nd session after the low hasn't finished
    assert find(stock, spy, 10, 3) is None                                # the first low is left of the view
    assert find([50, 48, 47, 46, 50, 47, 45, 49, 52, 53], spy) is None    # the stock made a lower low too
    assert find(stock, [100, 99, 95, 98, 99, 97, 96, 97, 98, 99]) is None # SPY's low was higher

    # the stock's second low can come days before SPY's (MU, December 2026)
    spy2 = [100, 99, 96, 98, 99, 98, 97, 96.5, 95, 97, 98]
    s2 = [50, 48, 45, 47, 49, 47, 50, 51, 52, 53, 54]
    w = find(s2, spy2, 11)
    assert (w["sa"], w["sb"], w["stock"]) == (2, 5, 4.4)
    assert find([50, 48, 45, 47, 49, 44, 50, 51, 52, 53, 54], spy2, 11) is None   # that low undercut the first (WDC)
    assert find([*s2[:8], 48, 47.5, 46], spy2, 11) is None                        # still falling: no low yet (CRWD)
    assert find([*s2[:10], 44], spy2, 11) is None                                 # undercut since (AAPL)
    assert find([50, 48, 45, 46, 47, 48, 49, 50, 51, 52, 53], spy2, 11) is None   # a straight run up has no second low (LLY)


def test_the_benchmark_low_is_measured_from_the_low_it_broke():
    """Owner report 2026-12-23: closes from 2026-11-17 to 12-18 (12-22 not needed)."""
    d = "11-17 11-18 11-19 11-20 11-23 11-24 11-25 11-27 11-30 12-01 12-02 12-03 12-04 12-07 12-08 12-09 12-10 12-11 12-14 12-15 12-16 12-17 12-18".split()
    spy = [732.44, 730.2, 715.87, 689.81, 722.29, 718.78, 716.7, 728.32, 732.92, 739.05, 738.86, 739.18, 728.08, 721.14, 724.36, 724.75, 703.5, 705.29, 697.43, 688.57, 696.15, 719.14, 727.39]
    ihi = [56.94, 56.89, 56.03, 55.38, 56.51, 57.48, 57.82, 57.91, 57.23, 56.52, 56.95, 55.91, 56.76, 57.07, 57, 56.21, 54.71, 55.57, 55.73, 55.31, 55.76, 55.69, 56.05]
    txg = [56.3, 57.07, 57.38, 51.8, 57.65, 57.27, 55.68, 56.53, 58.21, 56.72, 62.12, 59.69, 60.79, 59.67, 62.47, 63.43, 58.49, 59.96, 60.35, 61.01, 71.67, 70.14, 71.33]
    ew = [105.43, 105.23, 103.88, 101.85, 105.06, 106.12, 106.36, 106, 104.94, 104.11, 104.91, 104.96, 107.67, 107.88, 107.05, 106.31, 105.06, 105.83, 105.5, 104.61, 106.69, 106.3, 105.9]

    def find(c, b, frm=0):
        w = _js("rsDivergence", c, [x / y for x, y in zip(c, b)], len(c), frm)
        return w and ([d[w[k]] for k in ("a", "b", "sa", "sb")], w["bench"], w["stock"])
    # Missed before: SPY's small 12-07 low was the only one compared with 12-15.
    assert find(txg, spy) == (["11-20", "12-15", "11-20", "12-10"], -0.2, 12.9)
    # Drawn from 12-01 on EW against 12-03 on IHI before: EW had no low on 12-03.
    assert find(ew, ihi) == (["11-20", "12-10", "11-20", "12-10"], -1.2, 3.2)
    assert find(txg, spy, 5) is None                        # the low it broke is left of the view
    # A stock that has closed under its own November low since is not holding a higher one.
    assert find([*txg[:16], 51.5, *txg[17:]], spy) is None
    # Before a deeper benchmark low the comparison stops: 12-15 is a higher low than 11-20 here.
    assert find(txg, [*spy[:3], 650, *spy[4:]])[0][:2] == ["11-25", "12-15"]


def test_a_benchmark_higher_high_with_a_lower_high_in_the_stock():
    """The same rules upside down (owner ask 2026-12-23): mirrored closes give the same days."""
    find = lambda c, b, side, done=None, frm=0: _js("rsDivergence", c, [x / y for x, y in zip(c, b)], done or len(c), frm, side)
    spy, stock = [100, 101, 104, 102, 101, 103, 105, 103, 102, 101], [50, 52, 53, 54, 50, 51, 52, 51, 48, 47]
    w = find(stock, spy, "high")
    assert (w["a"], w["b"], w["sa"], w["sb"], w["bench"], w["stock"]) == (2, 6, 3, 6, 1.0, -3.7)
    assert find(stock, spy, "low") is None
    assert find(stock, spy, "high", 8) is None                                      # the 2nd session after hasn't finished
    assert find(stock, spy, "high", 10, 3) is None                                  # the first high is left of the view
    assert find([50, 52, 53, 54, 50, 51, 55, 51, 48, 47], spy, "high") is None      # the stock made a higher high too
    assert find([*stock[:9], 54], spy, "high") is None                              # back at its first high since
    assert find(stock, [100, 101, 106, 102, 101, 103, 105, 103, 102, 101], "high") is None   # SPY's high was lower
    # A small high in between doesn't hide the one SPY broke.
    spy2 = [100, 101, 104, 101, 99, 100, 102, 100, 99, 103, 105, 103, 102]
    w = find([50, 52, 60, 54, 50, 51, 52, 51, 50, 55, 57, 53, 52], spy2, "high")
    assert (w["a"], w["b"], w["sa"], w["sb"], w["stock"]) == (2, 10, 2, 10, -5.0)


def _pairs(c, b, side="low", done=None, frm=0):
    return _js("rsPairs", c, [x / y for x, y in zip(c, b)], done or len(c), frm, side)


SPY10, HELD = [100, 99, 96, 98, 99, 97, 95, 97, 98, 99], [50, 48, 47, 46, 50, 49, 48, 49, 52, 53]


def test_a_pair_shows_as_forming_until_its_low_is_confirmed():
    """RS-PAIR-EARLY: SPY closes under its 96 on day 6; the low is confirmed two closes later."""
    r = _pairs(HELD, SPY10, done=7)
    f = r["forming"]
    assert (f["a"], f["b"], f["sa"], f["sb"], f["wait"]) == (2, 6, 3, 6, 2) and r["live"] is None
    assert (f["bench"], f["stock"]) == (-1.0, 4.3)
    assert _pairs(HELD, SPY10, done=8)["forming"]["wait"] == 1
    done = _pairs(HELD, SPY10, done=9)
    assert done["forming"] is None and done["live"]["b"] == 6 and done["event"]["forming"] is False
    assert _pairs(HELD, SPY10, done=6)["event"] is None                             # SPY hasn't broken its low yet
    low = _pairs([*HELD[:6], 46, *HELD[7:]], SPY10, done=7)                          # the stock is back at its own low
    assert low["forming"] is None and low["event"]["forming"] is True
    # Highs are the same upside down.
    up, down = [200 - x for x in SPY10], [100 - x for x in HELD]
    g = _pairs(down, up, "high", 7)["forming"]
    assert (g["a"], g["b"], g["sa"], g["sb"], g["wait"]) == (2, 6, 3, 6, 2)


def test_older_pairs_say_what_followed_from_the_day_they_were_known():
    """RS-PAIR-HISTORY: the count starts at the confirming close, and no later bar changes an earlier read."""
    spy = [*SPY10, 98, 96, 94, 96, 97]                                               # a second break on day 12
    stock = [*HELD, 52, 50, 49, 47, 45]                                              # day 14 closes under the first low (46)
    r = _pairs(stock, spy)
    old = r["old"][-1]
    assert (old["b"], old["k"], old["end"]) == (6, 8, 14)
    assert old["next"] == {"n": 6, "stock": round((45 / 52 - 1) * 100, 1), "bench": round((97 / 98 - 1) * 100, 1)}
    early = _pairs(stock, spy, done=14)                                              # before SPY's new low is confirmed
    assert early["live"]["b"] == 6 and early["old"] == []
    assert _pairs(stock, spy, frm=3)["old"] == []                                    # its first low is left of the view
    # No benchmark close on the confirming day: no % is made up.
    b, c = [100, 99, 96, 98, 99, 97, 95, 97, 98, 99, 100, 101, 102], [50, 48, 47, 46, 50, 49, 48.5, 47.5, 49, 52, 53, 45, 55]
    rs = [p / q for p, q in zip(c, b)]
    assert _js("rsPairs", c, rs, 13)["old"][0]["next"]["bench"] == 3.0
    rs[9] = None
    assert _js("rsPairs", c, rs, 13)["old"][0]["next"] is None
    # The newest pair moves to the list once a close ends it.
    r = _pairs([*HELD, 45], [*SPY10, 100])
    assert r["live"] is None and [(w["b"], w["end"]) for w in r["old"]] == [(6, 10)]


def test_groups_answer_spys_newest_break_on_shared_dates():
    """RS-PAIR-GROUPS: joined by date, and only the pair for SPY's newest break counts."""
    d = [f"2026-11-{i:02d}" for i in range(2, 12)]
    q = _js("groupPairs", ["2026-10-30", *d], [51, *HELD], d, SPY10)
    p = q["low"]["pair"]
    assert (p["a"], p["b"], p["sa"], p["sb"], p["forming"]) == (d[2], d[6], d[3], d[6], False)
    assert q["low"]["event"]["b"] == d[6] and q["high"]["pair"] is None
    same = _js("groupPairs", d, SPY10, d, SPY10)["low"]                               # SPY itself
    assert same["event"]["b"] == d[6] and same["pair"] is None
    wait = _js("groupPairs", d[:7], HELD[:7], d, SPY10)["low"]
    assert wait["event"]["forming"] is True and wait["pair"]["wait"] == 2
    # An older pair isn't shown once SPY has broken lower again and the group with it.
    d2 = [f"2026-11-{i:02d}" for i in range(2, 17)]
    q = _js("groupPairs", d2, [*HELD, 52, 48, 45, 47, 48], d2, [*SPY10, 98, 96, 94, 96, 97])["low"]
    assert q["event"]["b"] == d2[12] and q["pair"] is None
    assert _js("groupPairs", [], [], d, SPY10)["low"] == {"event": None, "pair": None}


def test_pairs_on_the_chart_levels_stop_chip_and_history():
    b = _bars()
    n, base = len(b["d"]), {"SPY": 100.0, "AVGO": 200.0}
    # Last 25 sessions: an older SPY break the stock held (then lost), then the newest one it still holds.
    spy = [104, 102, 99, 101, 103, 101, 98, 100, 102, 104, 106, 104, 101, 99, 96, 98, 100, 102, 100, 97, 95, 97, 99, 101, 102]
    avg = [206, 202, 196, 200, 204, 203, 199, 202, 206, 204, 202, 200, 197, 193, 188, 192, 198, 204, 200, 196, 193, 197, 202, 206, 208]
    data = {}
    for s, tail in (("SPY", spy), ("AVGO", avg)):
        c = [base[s] + 10 + 0.01 * i for i in range(n - 25)] + tail
        data[s] = {"symbol": s, "bars": {**b, "o": c, "c": c, "h": [x + 0.5 for x in c], "l": [x - 0.5 for x in c]}}

    def check(page, _):
        page.unroute("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*")
        page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*", lambda r: r.fulfill(
            body=json.dumps(data["SPY" if "SPY" in r.request.url else "AVGO"]), content_type="application/json",
            headers={"Access-Control-Allow-Origin": "*"}))
        _search(page, "AVGO", "vs 50MA")
        page.wait_for_selector("#pc-setup .pc-rs", state="attached")
        loc = lambda sel: page.locator("#pc-setup " + sel)
        assert loc(".pc-ll").count() == loc(".pc-pairs").count() == loc(".pc-pair-tag").count() == 0      # Tall RS is off
        loc(".pc-ov-rsTall").dispatch_event("click")
        assert loc(".pc-ll[data-kind='live']").count() == 2                                              # price and RS panel
        assert loc(".pc-pair-tag[data-side='low']").inner_text() == "First low 188.00"
        assert loc(".pc-pair").count() >= 1 and loc(".pc-pair-read").count() == 0
        pill = loc(".pc-pair[aria-label^='Higher low']").first
        pill.dispatch_event("click")
        text = loc(".pc-pair-read").inner_text()
        assert "SPY lower closing low" in text and "in 10 sessions" in text and "Closed at or under the first low on" in text
        assert loc(".pc-ll[data-on='1']").count() == 2 and loc(".pc-pair-tag[data-side='low']").count() == 2
        loc(".pc-pair[aria-pressed='true']").dispatch_event("click")
        assert loc(".pc-pair-read").count() == 0
        page.evaluate("__pcRulerToggle('pc-setup')")
        chips = loc(".pc-rl-chip").all_inner_texts()
        assert any(x.startswith("First low") and x.endswith("188.00") for x in chips)
        assert loc(".pc-rl-in[data-k='s']").input_value() != "188.00"                                     # offered, never picked
    _run(check, _lookup_any)


def test_tall_rs_draws_the_benchmark_and_is_remembered():
    def check(page, _):
        _search(page, "AVGO", "vs 50MA")
        page.wait_for_selector("#pc-setup .pc-rs", state="attached")
        loc = lambda sel: page.locator("#pc-setup " + sel)
        px = lambda: int(loc(".pc-rs-cur").get_attribute("data-px"))
        assert px() == 52 and loc(".pc-rs-bn").count() == 0
        loc(".pc-ov-rsTall").dispatch_event("click")
        assert px() == 120 and loc(".pc-rs-bn").count() == 1 and "— SPY" in loc(".pc-legend").inner_text()
        page.reload(wait_until="domcontentloaded")
        page.locator("[data-tab='lookup']").click()
        _search(page, "AVGO", "vs 50MA")
        page.wait_for_selector("#pc-setup .pc-rs-bn", state="attached")
        loc(".pc-ov-rsTall").dispatch_event("click")
        assert px() == 52 and loc(".pc-rs-bn").count() == 0
    _run(check, _lookup_any)


def test_since_you_last_looked():
    d, c = ["2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"], [100, 110, 99, 121]
    at = lambda seen, was=None: _js("pcSince", d, c, {"d": seen, "w": was, "t": "2026-12-17"}, "2026-12-18")
    x = at("2026-12-16")
    assert (x["day"], x["k"], x["n"]) == ("2026-12-16", 2, 2) and x["pct"] == pytest.approx(10)
    assert at("2026-12-18", "2026-12-16") == x                       # looked again today: the shade stays
    assert at("2026-12-17") is None                                  # one session: that is just the day's %
    assert at("2026-12-18") is None and _js("pcSince", d, c, None, "x") is None and at("2026-12-01") is None


def test_looks_on_one_day_are_one_visit():
    look = lambda e, last, today: _js("pcSeenNext", e, last, today)
    e = look({"d": "2026-12-10", "w": None, "t": "2026-12-10"}, "2026-12-18", "2026-12-21")          # before the open
    assert e == {"d": "2026-12-18", "w": "2026-12-10", "t": "2026-12-21"}
    e = look(e, "2026-12-21", "2026-12-21")                                                         # the new bar is in
    assert e["w"] == "2026-12-10"
    assert look(e, "2026-12-22", "2026-12-22")["w"] == "2026-12-21"
    # A weekend look at the same last bar doesn't use up Friday's shade.
    assert look({"d": "2026-12-18", "w": "2026-12-10", "t": "2026-12-18"}, "2026-12-18", "2026-12-19")["w"] == "2026-12-10"


def test_last_looked_shade_shows_after_a_few_sessions_and_is_remembered():
    d = _bars()["d"]

    def check(page, _):
        loc = lambda sel: page.locator("#pc-setup " + sel)
        seen = "JSON.parse(localStorage.getItem('fvt_chart_seen_v1') || '{}').AVGO"
        _search(page, "AVGO", "vs 50MA")
        page.evaluate("window.scrollTo(0, 0)")
        page.evaluate("document.getElementById('pc-setup').scrollIntoView()")      # scrolling to it is a look
        page.wait_for_function(f"{seen}")
        got = page.evaluate(seen)
        assert (got["d"], got["w"]) == (d[-1], None) and loc(".pc-since").count() == 0      # first look
        page.evaluate(f"localStorage.setItem('fvt_chart_seen_v1', JSON.stringify({{ AVGO: {{ d: '{d[-6]}', w: null, t: '2026-01-01' }} }}))")
        page.evaluate("__priceChartRange('pc-setup','3M')")
        assert loc(".pc-since").count() == 1 and "% since that close" in loc(".pc-since-leg").inner_text()
        page.wait_for_function(f"{seen}.d === '{d[-1]}'")
        page.evaluate("__priceChartRange('pc-setup','1M')")
        assert loc(".pc-since").count() == 1                          # the look just now doesn't clear it
        page.evaluate("__chartOverlay('pc-setup','since')")
        assert loc(".pc-since").count() == 0
    _run(check, _lookup_any)
