"""CHART-WEEKLY / CHART-FULLSCREEN (2026-12-22): the W pill and the full-screen chart, on Lookup.
The worker's weekly bars themselves are tested in worker/test/bars.test.js."""
import datetime as dt
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_group_etf as node
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search

CORS = {"Access-Control-Allow-Origin": "*"}


def _weeks(n=200, tf="w"):
    """n Fridays, close 100, 101, ..."""
    c = [100 + i for i in range(n)]
    d = [(dt.date(2023, 1, 6) + dt.timedelta(weeks=i)).isoformat() for i in range(n)]
    return {"d": d, "o": c, "h": [x + 1 for x in c], "l": [x - 1 for x in c], "c": c, "v": [1000] * n, **({"tf": tf} if tf else {})}


def _loc(page, sel, chart="pc-setup"):
    return page.locator(f"#{chart} {sel}")


def _serve(page, mode, asked):
    def route(r):
        asked.append(r.request.url)
        body = {"symbol": "X", "bars": _weeks(tf=None)}
        if mode["ok"]:
            body["tf"] = "w"          # without it (an older worker) the bars are daily
        r.fulfill(body=json.dumps(body), content_type="application/json", headers=CORS)
    page.route("**/bars?*tf=w", route)


def test_weekly_model_uses_10_and_40_week_averages(monkeypatch):
    monkeypatch.setattr(node, "CONSTS", node.CONSTS + ["PC_WEEK_MAS", "PC_WEEK_EMA_MIN"])
    m = node._js("priceChartModel", _weeks(60), 52)
    assert m["wk"] is True and m["n"] == 52
    assert m["sma50"][-1] == pytest.approx(sum(range(150, 160)) / 10)
    assert m["sma200"][-1] == pytest.approx(sum(range(120, 160)) / 40)
    assert m["sma200"][30] is None and m["ema21"][32] is None and m["ema21"][33] is not None
    assert set(m["ext50"]) == {None}                       # the 7-ATR dot is a daily rule
    assert node._js("priceChartModel", _weeks(60, tf=None), 52)["sma200"][-1] is None


def test_w_swaps_to_weeks_reads_weeks_and_back():
    def check(page, _):
        asked = []
        _serve(page, {"ok": True}, asked)
        _search(page, "AVGO", "vs 50MA")
        assert asked == []                                  # nothing extra is loaded until W
        daily = _loc(page, ".pc-read").inner_text()
        _loc(page, ".pc-cc-btn[data-k=ema9]").dispatch_event("click")
        assert _loc(page, ".pc-ema9").count() == 1
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='Weekly price chart']", state="attached")
        page.wait_for_function("document.querySelector('#pc-setup .pc-rs')")
        assert sorted(u.split("t=")[1] for u in asked) == ["AVGO&tf=w", "SPY&tf=w"]
        text = _loc(page, "", "pc-setup").inner_text()
        assert "10-week MA" in text and "30-week MA" in text and "40-week MA" in text and "104 weeks" in text
        assert _loc(page, ".pc-w30").count() == 1 and _loc(page, ".pc-cc-btn").count() == 4
        assert _loc(page, ".pc-ema9").count() == 0                                    # picked on daily, not carried over
        page.evaluate("__chartOverlay('pc-setup','w30')")
        assert _loc(page, ".pc-w30").count() == 0
        _loc(page, ".pc-cc-btn[data-k=w30]").dispatch_event("click")
        assert _loc(page, ".pc-w30").count() == 1 and "week" in _loc(page, ".pc-cc-more").inner_text()     # drawn while it's picked
        _loc(page, ".pc-cc-btn[data-k=w30]").dispatch_event("click")
        assert "RMVP" not in text and "MA tags" not in text and "NaN" not in text
        assert "Week to 10/30/26" in _loc(page, ".pc-read").inner_text()
        _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        _loc(page, ".pc-tool-measure").dispatch_event("click")
        for _i in range(4):
            _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        assert "9/25/26 → 10/23/26" in _loc(page, ".pc-read").inner_text() and "4 weeks" in _loc(page, ".pc-read").inner_text()
        page.evaluate("__priceChartRange('pc-setup','5Y')")
        assert "200 weeks" in _loc(page, "", "pc-setup").inner_text()
        # Entry & stop keeps to daily lows and averages.
        _loc(page, ".pc-tool-ruler").dispatch_event("click")
        chips = _loc(page, ".pc-rl-panel").inner_text()
        assert "21EMA" in chips and "50MA" in chips
        _loc(page, ".pc-tool-ruler").dispatch_event("click")
        _loc(page, ".pc-week").dispatch_event("click")
        assert _loc(page, ".pc-svg").get_attribute("aria-label") == "Daily price chart"
        assert "sessions" in _loc(page, "", "pc-setup").inner_text() and "Week to" not in _loc(page, ".pc-read").inner_text()
        assert daily and page.evaluate("localStorage.getItem('fvt_price_chart_range_v1')") is None
    _run(check, _lookup_any)


def test_w_without_weekly_bars_says_so_keeps_daily_and_retries():
    def check(page, _):
        asked, mode = [], {"ok": False}
        _serve(page, mode, asked)
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_function("(document.querySelector('.pc-week-note') || {}).textContent === \"Weekly candles didn't load: showing daily\"")
        assert _loc(page, ".pc-svg").get_attribute("aria-label") == "Daily price chart"
        mode["ok"] = True
        _loc(page, ".pc-week").dispatch_event("click")
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='Weekly price chart']", state="attached")
    _run(check, _lookup_any)


def test_full_screen_carries_the_measurement_in_and_out_and_closes_first():
    def check(page, _):
        _search(page, "AVGO", "vs 50MA")
        page.set_viewport_size({"width": 390, "height": 844})
        # Tailwind is stubbed here: just enough layout for the height to mean something.
        page.add_style_tag(content=".fixed{position:fixed}.inset-0{inset:0}.absolute{position:absolute}.relative{position:relative}"
                                   ".hidden{display:none!important}.block{display:block}.overflow-y-auto{overflow-y:auto}")
        for _i in range(6):
            _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        _loc(page, ".pc-tool-measure").dispatch_event("click")
        for _i in range(3):
            _loc(page, ".pc-nudge").nth(1).dispatch_event("click")
        want = _loc(page, ".pc-read").inner_text()
        assert "3 sessions" in want
        _loc(page, ".pc-full-btn").dispatch_event("click")
        page.wait_for_function("getComputedStyle(document.getElementById('chart-full')).getPropertyValue('--pc-h') !== ''")
        assert _loc(page, ".pc-read", "pc-full").inner_text() == want
        assert _loc(page, ".pc-full-btn", "pc-full").count() == 0
        assert _loc(page, ".pc-svg", "pc-full").bounding_box()["height"] >= 200
        page.keyboard.press("ArrowRight")
        assert "4 sessions" in _loc(page, ".pc-read", "pc-full").inner_text()
        page.keyboard.press("Escape")
        assert page.locator("#chart-full").count() == 0
        assert page.evaluate("document.body.style.overflow") == ""
        page.wait_for_function("document.querySelector('#pc-setup .pc-read').innerText.includes('4 sessions')")
        # An ⓘ in full screen shows the Guide, not a sheet hidden under the chart.
        _loc(page, ".pc-full-btn").dispatch_event("click")
        page.evaluate("__chartOverlay('pc-full','open')")     # the ⓘs sit behind Lines
        _loc(page, ".guide-info", "pc-full").first.dispatch_event("click")
        assert page.evaluate("!document.getElementById('hub-overlay').classList.contains('hidden')")
        # LAYER-ORDER: the chart stays underneath, and Esc closes the Guide first.
        assert page.evaluate("+document.getElementById('hub-overlay').style.zIndex > +document.getElementById('chart-full').style.zIndex")
        page.keyboard.press("Escape")
        page.wait_for_selector("#hub-overlay", state="hidden")
        assert page.locator("#chart-full").count() == 1
    _run(check, _lookup_any)


def test_weekly_rs_matches_by_week_but_the_newest_bar_by_day():
    a = {"tf": "w", "d": ["2026-12-04", "2026-12-10", "2026-12-18"], "c": [10, 20, 30]}
    b = {"tf": "w", "d": ["2026-12-04", "2026-12-11", "2026-12-18"], "c": [10, 10, 10]}
    assert node._js("rsLineSeries", a, b)["rs"] == [1, 2, 3]
    b["d"][2] = "2026-12-17"                                # one day behind: not the same close
    assert node._js("rsLineSeries", a, b)["rs"] == [1, 2, None]


def test_a_daily_measurement_survives_a_trip_to_weekly():
    def check(page, _):
        _serve(page, {"ok": True}, [])
        _search(page, "AVGO", "vs 50MA")
        for _i in range(9):
            _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        _loc(page, ".pc-tool-measure").dispatch_event("click")
        for _i in range(3):
            _loc(page, ".pc-nudge").nth(1).dispatch_event("click")
        want = _loc(page, ".pc-measure").inner_text()
        assert "3 sessions" in want
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='Weekly price chart']", state="attached")
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_function("w => (document.querySelector('#pc-setup .pc-measure') || {}).innerText === w", arg=want)
    _run(check, _lookup_any)


def test_a_benchmark_without_weekly_bars_falls_back_to_spy():
    def check(page, _):
        _serve(page, {"ok": True}, [])
        page.route("**/bars?t=XLK&tf=w", lambda r: r.fulfill(body='{"error":"rate_limited"}', content_type="application/json", headers=CORS))
        _search(page, "AVGO", "vs 50MA")
        page.wait_for_selector("#pc-setup .pc-rs-bench-opt[data-kind='sector']", state="attached")
        page.evaluate("__rsBench('pc-setup', 'sector')")
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_function("(document.querySelector('#pc-setup .pc-rs-cap') || {textContent: ''}).textContent.includes(\"XLK didn't load\")")
        assert _loc(page, ".pc-rs-bench-opt").count() >= 2 and _loc(page, ".pc-svg").get_attribute("aria-label") == "Weekly price chart"
    _run(check, _lookup_any)


def test_weekly_bars_landing_mid_slide_wait_for_the_finger():
    def check(page, _):
        held = []
        page.route("**/bars?*tf=w", lambda r: held.append(r))
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_function("(document.querySelector('.pc-week-note') || {}).textContent === 'Weekly candles loading…'")
        touch = {"pointerType": "touch", "bubbles": True, "clientX": 100, "clientY": 100, "buttons": 1}
        _loc(page, ".pc-plot").dispatch_event("pointerdown", touch)
        with page.expect_response("**/bars?*tf=w"):
            for r in held:
                r.fulfill(body=json.dumps({"symbol": "X", "tf": "w", "bars": _weeks(tf=None)}), content_type="application/json", headers=CORS)
        page.wait_for_timeout(500)
        _loc(page, ".pc-plot").dispatch_event("pointermove", touch)
        assert _loc(page, ".pc-svg").get_attribute("aria-label") == "Daily price chart"
        assert "Week to" not in _loc(page, ".pc-read").inner_text()
        _loc(page, ".pc-plot").dispatch_event("pointerup", touch)
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='Weekly price chart']", state="attached")
    _run(check, _lookup_any)
