"""CHART-TODAY-5M (2026-12-22): the 1D pill, 5-minute candles of the latest session, on Lookup.
The worker's 5-minute bars themselves are tested in worker/test/bars.test.js."""
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_group_etf as node
from tests.test_pwa_chart_weekly import CORS, _loc
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search


def _reply(sym="AVGO", prev=100.0, step=0.1, n=14, npre=2, **kw):
    """npre bars from 09:20, then the regular session from 09:30."""
    t = [9 * 60 + 30 + 5 * (i - npre) for i in range(n)]
    c = [round(prev + 1 + step * i, 4) for i in range(n)]
    return {"symbol": sym, "tf": "5", "day": "2026-12-22", "session": "regular", "prev": prev, "npre": npre,
            "bars": {"d": [f"2026-12-22 {m // 60:02d}:{m % 60:02d}" for m in t], "o": c, "h": [x + 0.5 for x in c],
                     "l": [x - 0.5 for x in c], "c": c, "v": [0] * npre + [100] * (n - npre)}, **kw}


def _daily(last=100.0, n=30):
    c = [90.0] * (n - 1) + [last]
    d = [f"2026-11-{i + 1:02d}" for i in range(n - 1)] + ["2026-12-21"]
    return {"d": d, "o": c, "h": [x + 2 for x in c], "l": [x - 2 for x in c], "c": c, "v": [1] * n}


def _day(monkeypatch, j, daily):
    monkeypatch.setattr(node, "FUNCS", [*dict.fromkeys(node.FUNCS + ["dayChartBars"])])
    monkeypatch.setattr(node, "CONSTS", [*dict.fromkeys(node.CONSTS + ["PC_OR_MINUTES"])])
    return node._js("dayChartBars", j, daily)


def test_day_bars_add_vwap_opening_range_and_the_prior_day(monkeypatch):
    j = _reply()
    b = _day(monkeypatch, j, _daily())
    assert b["vwap"][:2] == [None, None] and b["vwap"][2] == pytest.approx(j["bars"]["c"][2])
    assert b["vwap"][-1] == pytest.approx(sum(j["bars"]["c"][2:]) / 12)
    assert (b["orH"], b["orL"], b["orDone"]) == (j["bars"]["h"][7], j["bars"]["l"][2], True)
    assert (b["prevH"], b["prevL"], b["pc"]) == (102, 98, 100) and b["atr"] > 0
    assert _day(monkeypatch, _reply(n=5), _daily())["orDone"] is False


def test_the_prior_day_ignores_todays_bar_and_an_out_of_date_one(monkeypatch):
    daily = _daily()
    for k, v in (("d", "2026-12-22"), ("o", 105), ("h", 109), ("l", 99), ("c", 105), ("v", 1)):
        daily[k].append(v)
    assert _day(monkeypatch, _reply(), daily)["prevH"] == 102
    b = _day(monkeypatch, _reply(), _daily(last=90.0))      # the daily bars miss a session
    assert b["prevH"] is None and b["atr"] is None and b["pc"] == 100


def _serve(page, state, asked):
    def route(r):
        sym = r.request.url.split("t=")[1].split("&")[0]
        asked.append(sym)
        body = state.get(sym) or {"error": "no_bars"}
        r.fulfill(body=json.dumps(body), content_type="application/json", headers=CORS)
    page.route("**/bars?*tf=5", route)


def test_1d_reads_the_day_measures_minutes_and_gives_daily_picks_back():
    prev = _bars()["c"][-1]

    def check(page, _):
        asked = []
        _serve(page, {"AVGO": _reply(prev=prev), "SPY": _reply("SPY", prev=500.0, step=0)}, asked)
        _search(page, "AVGO", "vs 50MA")
        assert asked == []
        for _i in range(4):
            _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        daily = _loc(page, ".pc-tool-measure").inner_text()
        assert "Measure from" in daily
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='5-minute price chart']", state="attached")
        page.wait_for_selector("#pc-setup .pc-rel-read", state="attached")
        assert sorted(asked) == ["AVGO", "SPY"]
        read, text = _loc(page, ".pc-read").inner_text(), _loc(page, "", "pc-setup").inner_text()
        last = prev + 1 + 0.1 * 13
        assert "12/22 10:25" in read and f"{(last / prev - 1) * 100:+.2f}% vs prior close" in read
        assert f"{(last / prev - 1.002) * 100:+.1f} pts" in read and "VWAP" in read
        assert "First 30 min" in text and "Pre-market" in text and "RMVP" not in text and "NaN" not in text
        assert _loc(page, ".pc-rs").count() == 0
        for _i in range(9):
            _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        _loc(page, ".pc-tool-measure").dispatch_event("click")
        for _i in range(7):
            _loc(page, ".pc-nudge").nth(1).dispatch_event("click")
        assert "9:40 → 10:15 35 min" in _loc(page, ".pc-measure").inner_text()
        page.evaluate("__priceChartRange('pc-setup','3M')")
        assert _loc(page, ".pc-svg").get_attribute("aria-label") == "Daily price chart"
        assert _loc(page, ".pc-tool-measure").inner_text() == daily
    _run(check, _lookup_any)


def test_1d_before_the_first_trade_says_so_and_keeps_daily():
    def check(page, _):
        _serve(page, {}, [])
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_function("(document.querySelector('.pc-week-note') || {}).textContent === 'No trades to draw yet today: showing daily'")
        assert _loc(page, ".pc-svg").get_attribute("aria-label") == "Daily price chart"
        _loc(page, ".pc-week").dispatch_event("click")       # W and 1D are one switch
        assert _loc(page, ".pc-day").first.get_attribute("aria-pressed") == "false"
    _run(check, _lookup_any)


def test_an_open_1d_chart_refreshes_itself_only_when_old():
    def check(page, _):
        asked, state = [], {"AVGO": _reply(), "SPY": _reply("SPY")}
        _serve(page, state, asked)
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='5-minute price chart']", state="attached")
        state["AVGO"] = _reply(n=15)
        page.evaluate("window.__realNow = Date.now; Date.now = () => __realNow() + 16 * 60 * 1000")
        page.evaluate("document.getElementById('pc-setup').scrollIntoView()")
        page.wait_for_function("document.querySelector('#pc-setup .pc-read').innerText.includes('10:30')", timeout=20000)
        assert asked.count("AVGO") == 2
    _run(check, _lookup_any)
