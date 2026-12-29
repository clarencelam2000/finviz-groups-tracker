"""CHART-HOURLY (2026-12-28): the 1H pill, a month of 1-hour candles with the daily levels. The bars are tested in worker/test/bars.test.js."""
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_group_etf as node
from tests.test_pwa_chart_day import _five, _five_reply, _long_daily, _reply, _serve
from tests.test_pwa_chart_weekly import CORS, _loc
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search


def _hour_reply(daily, sym="AVGO", days=21):
    r = _five_reply(daily, sym, days=days, per=7)
    d = r["bars"]["d"]
    r["bars"]["d"] = [f"{x[:10]} {9 + i % 7:02d}:30" for i, x in enumerate(d)]
    return {**r, "tf": "60"}


def test_21_sessions_carry_the_daily_levels(monkeypatch):
    daily = _long_daily()
    b, x = _five(monkeypatch, _hour_reply(daily), daily)
    assert b["tf"] == "60" and len(b["days"]) == 21 and not b["stale"]
    m = node._js("priceChartModel", daily, 63)
    for n in range(20):                     # each settled session ends on its daily close and averages
        at, k = b["days"][n]["e"], n - 20
        assert b["c"][at] == daily["c"][k]
        assert x["ema21"][at] == pytest.approx(m["ema21"][k]) and x["sma50"][at] == pytest.approx(m["sma50"][k])
        assert b["atrs"][at] == pytest.approx(m["atr"][k - 1])     # the ATR before that session, not the newest one


def test_pill_draws_it_marks_weeks_and_double_tap_comes_back():
    daily = _long_daily()

    def check(page, _):
        page.route("**/bars?*tf=60", lambda r: r.fulfill(body=json.dumps(_hour_reply(daily, r.request.url.split("t=")[1].split("&")[0])), content_type="application/json", headers=CORS))
        _serve(page, {"AVGO": _reply(), "SPY": _reply("SPY")}, [])
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-hour").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='1-hour price chart']", state="attached")
        page.wait_for_selector("#pc-setup .pc-rel-read", state="attached")
        text = _loc(page, "", "pc-setup").inner_text()
        assert "21 sessions, 1-hour bars" in text and "NaN" not in text
        weeks = _loc(page, ".pc-day-sep").count()
        assert 2 <= weeks <= 5 and 1 <= _loc(page, ".pc-days span").count() <= weeks + 1       # weeks, not 21 day names
        pressed = {k: _loc(page, f".{k}").get_attribute("aria-pressed") for k in ("pc-day", "pc-day5", "pc-hour")}
        assert pressed == {"pc-day": "false", "pc-day5": "false", "pc-hour": "true"}
        page.evaluate("__priceChartRange('pc-setup','1M')")
        assert _loc(page, ".pc-svg").get_attribute("aria-label") == "Daily price chart"
        assert json.loads(page.evaluate("localStorage.getItem('fvt_price_chart_back_v1')"))["d"] == "1H"      # where a double tap on 1M goes back to
    _run(check, _lookup_any)


def test_an_older_worker_leaves_the_daily_chart_up_and_says_so():
    daily = _long_daily()

    def check(page, _):
        _serve(page, {"AVGO": _reply(), "SPY": _reply("SPY")}, [])
        page.route("**/bars?*tf=60", lambda r: r.fulfill(body=json.dumps({"symbol": "AVGO", "bars": daily}), content_type="application/json", headers=CORS))
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-hour").dispatch_event("click")
        page.wait_for_function("(document.querySelector('#pc-setup .pc-week-note') || {}).textContent === \"1-hour candles didn't load: showing daily\"")
        assert _loc(page, ".pc-svg").get_attribute("aria-label") == "Daily price chart"
    _run(check, _lookup_any)


@pytest.mark.parametrize("back,stale,start", [(15, False, 7), (4, True, 0)])
def test_a_missing_daily_bar_costs_only_the_sessions_up_to_it(monkeypatch, back, stale, start):
    """An old hole keeps the levels after it; one in the newest five sessions drops them all (as on 5D)."""
    daily = _long_daily()
    reply = _hour_reply(daily)
    holed = {k: v[:-back] + v[-back + 1:] for k, v in daily.items()}
    b, x = _five(monkeypatch, reply, holed)
    assert b["stale"] is stale
    if not stale:
        assert b["from"] == start
        s = b["days"][start]["s"]
        assert set(x["ema21"][:s]) == {None} and None not in x["ema21"][s:]
