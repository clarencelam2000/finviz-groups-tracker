"""CHART-TODAY-5M (2026-12-22): the 1D pill, 5-minute candles of the latest session, on Lookup.
The worker's 5-minute bars themselves are tested in worker/test/bars.test.js."""
import datetime as dt
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_group_etf as node
from tests.test_pwa_chart_weekly import CORS, _loc
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search, _set_clock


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


NEXT_DAY = 1798027200000          # any time after the 12/21 close


def _day(monkeypatch, j, daily, at=NEXT_DAY):
    monkeypatch.setattr(node, "FUNCS", [*dict.fromkeys(node.FUNCS + ["dayChartBars", "priorDaySettled", "dailySettled", "etClock"])])
    monkeypatch.setattr(node, "CONSTS", [*dict.fromkeys(node.CONSTS + ["PC_OR_MINUTES", "DAILY_SETTLED_MINS", "NYSE_HOLIDAYS"])])
    return node._js("dayChartBars", j, daily, at)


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
        assert "First 30 min" in text and "Daily:" not in text and "NaN" not in text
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
        page.wait_for_function("(document.querySelector('.pc-week-note') || {}).textContent === 'Not enough 5-minute bars yet: showing daily'")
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


def test_the_prior_day_must_be_the_last_session_and_read_after_its_close(monkeypatch):
    close = dt.datetime(2026, 12, 21, 21, tzinfo=dt.timezone.utc)          # 16:00 ET
    at = lambda **k: int((close + dt.timedelta(**k)).timestamp() * 1000)
    assert _day(monkeypatch, _reply(), _daily(), at(hours=-3))["prevH"] is None      # a bar still trading
    assert _day(monkeypatch, _reply(), _daily(), at(hours=1))["prevH"] == 102
    old = _daily()
    old["d"][-1] = "2026-12-18"                                            # same close, a session behind
    assert _day(monkeypatch, _reply(), old, at(hours=12))["prevH"] is None


def test_todays_bar_for_the_ruler_comes_from_the_regular_session(monkeypatch):
    monkeypatch.setattr(node, "FUNCS", [*dict.fromkeys(node.FUNCS + ["dailyWithToday"])])
    j = _reply()
    b = {**j["bars"], "day": j["day"], "npre": 2}
    out = node._js("dailyWithToday", _daily(), b)
    assert out["d"][-2:] == ["2026-12-21", "2026-12-22"] and out["l"][-1] == b["l"][2] and out["c"][-1] == b["c"][-1]
    assert node._js("dailyWithToday", out, b) == out                       # today's daily bar is replaced
    assert node._js("dailyWithToday", _daily(), {**b, "npre": 14}) == _daily()


def test_changing_range_in_full_screen_keeps_the_cards_measurement():
    def check(page, _):
        _serve(page, {"AVGO": _reply(), "SPY": _reply("SPY")}, [])
        _search(page, "AVGO", "vs 50MA")
        for _i in range(6):
            _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        _loc(page, ".pc-tool-measure").dispatch_event("click")
        for _i in range(3):
            _loc(page, ".pc-nudge").nth(1).dispatch_event("click")
        want = _loc(page, ".pc-measure").inner_text()
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='5-minute price chart']", state="attached")
        _loc(page, ".pc-full-btn").dispatch_event("click")
        page.evaluate("__priceChartRange('pc-full','6M')")
        assert _loc(page, ".pc-measure", "pc-full").inner_text() == want
        page.evaluate("__pcFullClose()")
        assert _loc(page, ".pc-measure").inner_text() == want
        # Entry & stop opened on 1D ends the daily measurement too: one tool at a time.
        _loc(page, ".pc-day").dispatch_event("click")
        _loc(page, ".pc-tool-ruler").dispatch_event("click")
        assert _loc(page, ".pc-rl-in[data-k='e']").input_value() == "102.30"          # the last 5-minute close
        page.evaluate("__priceChartRange('pc-setup','6M')")
        assert _loc(page, ".pc-measure").count() == 0
    _run(check, _lookup_any)


def test_tapping_1d_again_retries_a_failed_load():
    def check(page, _):
        asked, state = [], {"AVGO": {"error": "rate_limited"}}
        _serve(page, state, asked)
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_function("((document.querySelector('.pc-week-note') || {}).textContent || '').includes(\"didn't load\")")
        state["AVGO"] = _reply()
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='5-minute price chart']", state="attached")
    _run(check, _lookup_any)


# ── CHART-1D-DAILY: daily levels on the 1D chart ─────────────────────────────────────────────
HTF = ["dayHtf", "dailySettled", "etClock", "gapEventsByBar", "dailyWithToday", "gapZones", "maTagEvents", "rmvpLevels"]


def _long_daily(n=230):
    """Daily bars to 12/21 with a slow climb, a gap up at bar 200 (never closed) and a last close of 100."""
    c = [round(60 + 0.1 * i + (15 if i >= 200 else 0) + (i % 3) * 0.2, 4) for i in range(n)]
    c = [round(x * 100 / c[-1], 4) for x in c]
    day, d = dt.date(2026, 12, 21), []
    while len(d) < n:
        if day.weekday() < 5:
            d.append(day.isoformat())
        day -= dt.timedelta(days=1)
    return {"d": d[::-1], "o": c, "h": [x + 0.8 for x in c], "l": [x - 0.8 for x in c], "c": c, "v": [1] * n}


def _htf(monkeypatch, reply, daily, at=NEXT_DAY):
    monkeypatch.setattr(node, "FUNCS", [*dict.fromkeys(node.FUNCS + HTF)])
    monkeypatch.setattr(node, "CONSTS", [*dict.fromkeys(node.CONSTS + CONSTS_HTF)])
    b = {**reply["bars"], "day": reply["day"], "npre": reply["npre"], "session": reply["session"]}
    return b, node._js("dayHtf", b, daily, at)


CONSTS_HTF = ["DAILY_SETTLED_MINS", "RMVP", "MA_TAG_BAND_ATR", "MA_TAG_STOP_ATR", "GAP_LOOKBACK_SESSIONS", "GAP_MIN_ATR"]


def test_daily_averages_on_1d_equal_the_daily_charts(monkeypatch):
    daily = _long_daily()
    b, x = _htf(monkeypatch, _reply(), daily)
    full = node._js("dailyWithToday", daily, b)
    was, now = node._js("priceChartModel", daily, 63), node._js("priceChartModel", full, 63)
    for k in ("ema9", "ema21", "sma50", "sma200"):
        assert x[k][:2] == [pytest.approx(was[k][-1])] * 2, k          # before the open: yesterday's
        assert x[k][-1] == pytest.approx(now[k][-1]), k                # now: what the daily chart shows
        assert len(x[k]) == len(b["c"])
    # Today's daily bar already being there changes nothing.
    assert _htf(monkeypatch, _reply(), full)[1] == x


def test_before_the_open_nothing_of_today_is_drawn(monkeypatch):
    _b, x = _htf(monkeypatch, _reply(npre=14, session="pre"), _long_daily())
    assert x["today"] is None and x["tags"] == [] and len(set(x["ema21"])) == 1
    assert [g["dir"] for g in x["gaps"] if g["active"]] == ["up"]


def test_todays_tag_uses_the_daily_rule_and_sits_on_the_low(monkeypatch):
    daily = _long_daily()
    ema = node._js("priceChartModel", daily, 63)["ema21"][-1]
    r = _reply()
    r["bars"]["l"][6] = ema - 0.3                                     # undercut, price now back over it
    b, x = _htf(monkeypatch, r, daily)
    tags = [t for t in x["tags"] if t["ma"] == "ema21"]
    assert tags and tags[0]["under"] and tags[0]["soFar"] and x["lowAt"] == 6
    r["session"] = "post"
    assert _htf(monkeypatch, r, daily)[1]["tags"][0]["soFar"] is False


def test_an_average_missing_on_daily_is_missing_on_1d(monkeypatch):
    _b, x = _htf(monkeypatch, _reply(), _long_daily(120))
    assert set(x["sma200"]) == {None} and x["sma50"][-1] > 0


def test_1d_draws_the_daily_levels_and_its_switches_work():
    daily = _bars()
    last = daily["c"][-1]

    def check(page, _):
        r = _reply(prev=last)
        prior = dt.date.fromisoformat(daily["d"][-1])
        nxt = prior + dt.timedelta(days=1)
        while nxt.weekday() > 4:
            nxt += dt.timedelta(days=1)
        r["day"] = nxt.isoformat()
        r["bars"]["d"] = [f"{r['day']} {x[11:]}" for x in r["bars"]["d"]]
        _serve(page, {"AVGO": r, "SPY": r}, [])
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='5-minute price chart']", state="attached")
        text = _loc(page, "", "pc-setup").inner_text()
        for want in ("Daily:", "21EMA", "50MA"):
            assert want in text, text
        assert _loc(page, ".pc-ov-gaps").count() == 0                 # switches are folded away
        # No RSI / MACD on 1D, whatever the daily chart has on; the candles get the room.
        page.evaluate("__chartOverlay('pc-setup','rsi')")
        assert _loc(page, ".pc-rsi").count() == 0 and _loc(page, ".pc-ov-rsi").count() == 0
        assert _loc(page, ".pc-svg").bounding_box()["height"] == 290
        page.evaluate("__chartOverlay('pc-setup','open')")
        assert _loc(page, ".pc-ov-gaps").count() == 1 and _loc(page, ".pc-ov-pivots").count() == 1
        assert "NaN" not in text and "undefined" not in text
        if _loc(page, ".pc-gap").count():
            assert _loc(page, ".pc-gap-leg").count() >= 1
        _loc(page, ".pc-ov-gaps").dispatch_event("click")
        assert _loc(page, ".pc-gap").count() == 0
        assert _loc(page, ".pc-ov-gaps").get_attribute("aria-pressed") == "false"
    _run(check, _lookup_any)


def _live(levels):
    return [round(x["price"], 6) for x in levels if x["live"]]


def test_after_the_close_everything_equals_the_daily_chart(monkeypatch):
    daily = _long_daily()
    r = _reply(session="post")
    b, _x = _htf(monkeypatch, r, daily)
    settled = node._js("dailyWithToday", daily, b)
    settled["l"][-1] -= 0.2                                           # Yahoo's daily low differs from the 5-minute one
    x = _htf(monkeypatch, r, settled)[1]
    want = node._js("gapZones", settled)
    assert [(g["i"], g["bottom"], g["top"]) for g in x["gaps"]] == [(g["i"], g["bottom"], g["top"]) for g in want]
    assert _live(x["rmvp"]) == _live(node._js("rmvpLevels", settled)) and x["rmvpPrior"] is False
    # Read before the close, that daily bar is unfinished: the 5-minute bars are used.
    early = int(dt.datetime(2026, 12, 22, 18, tzinfo=dt.timezone.utc).timestamp() * 1000)
    assert _htf(monkeypatch, r, settled, early)[1]["gaps"][-1]["bottom0"] == want[-1]["bottom0"]
    assert _htf(monkeypatch, r, settled, early)[1]["gaps"][-1]["top0"] == pytest.approx(min(b["l"][2:]))
    # While it trades, RMVP is as of the last close and says so.
    live = _htf(monkeypatch, _reply(), settled)[1]
    assert _live(live["rmvp"]) == _live(node._js("rmvpLevels", daily)) and live["rmvpPrior"] is True


def test_a_new_listings_average_starts_the_same_day_as_on_daily(monkeypatch):
    daily = _long_daily(62)
    b, x = _htf(monkeypatch, _reply(), daily)
    now = node._js("priceChartModel", node._js("dailyWithToday", daily, b), 63)["ema21"][-1]
    assert x["ema21"][:2] == [None, None] and x["ema21"][-1] == pytest.approx(now)


def test_1d_reads_last_nights_report_before_the_daily_bars_have_today():
    def check(page, _):
        prev = _bars()["c"][-1]
        _set_clock(page, dt.datetime(2026, 12, 22, 18))
        page.route("**/picks_latest.csv", lambda r: r.fulfill(body="date,list_category,ticker,Ticker,Earnings\n2026-12-21,leaders,AVGO,AVGO,Dec 21/a\n", content_type="text/plain"))
        page.reload(wait_until="domcontentloaded")
        page.locator("[data-tab='lookup']").click()
        _serve(page, {"AVGO": _reply(prev=prev), "SPY": _reply("SPY")}, [])
        _search(page, "AVGO", "vs 50MA")
        page.wait_for_function("document.querySelector('#pc-setup .pc-legend').innerText.includes('12/21 after the close: no session since')")
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-earn-mark", state="attached")
        assert f"E 12/21 after the close: {(1 + 0.1 * 13 + 1e-9) / prev * 100:+.1f}% next session" in _loc(page, ".pc-legend").inner_text()
    _run(check, _lookup_any)


# ── 5D (CHART-5D) ─────────────────────────────────────────────────────────────
def _five_reply(daily, sym="AVGO", days=5, per=6, session="regular"):
    """The last days - 1 daily sessions plus 12/22 in 15-minute bars. A settled session's last bar
    sits 0.2% off its daily close, as Yahoo's last trade does."""
    b = {k: [] for k in "dohlcv"}
    k0 = len(daily["d"]) - (days - 1)
    for n in range(days):
        day = daily["d"][k0 + n] if n < days - 1 else "2026-12-22"
        base = daily["c"][k0 + n] if n < days - 1 else daily["c"][-1] * 1.03
        for i in range(per):
            c = round(base * (1 + 0.002 * (per - i)), 4)
            for key, v in zip("dohlcv", (f"{day} {9 + (30 + 15 * i) // 60:02d}:{(30 + 15 * i) % 60:02d}", c, c + 0.1, c - 0.1, c, 100)):
                b[key].append(v)
    return {"symbol": sym, "tf": "15", "day": "2026-12-22", "session": session, "prev": daily["c"][k0 - 1], "bars": b}


def _five(monkeypatch, reply, daily, at=NEXT_DAY):
    monkeypatch.setattr(node, "FUNCS", [*dict.fromkeys(node.FUNCS + HTF + ["fiveDayChartBars", "fiveDayHtf", "priorDaySettled"])])
    monkeypatch.setattr(node, "CONSTS", [*dict.fromkeys(node.CONSTS + CONSTS_HTF + ["NYSE_HOLIDAYS", "PC_FIVE_CLOSE_TOL"])])
    b = node._js("fiveDayChartBars", reply, daily, at)
    return b, None if b["stale"] else node._js("fiveDayHtf", b, daily, at)


def test_5d_each_session_ends_where_the_daily_chart_did(monkeypatch):
    daily = _long_daily()
    b, x = _five(monkeypatch, _five_reply(daily), daily)
    assert [(z["s"], z["e"]) for z in b["days"]] == [(0, 5), (6, 11), (12, 17), (18, 23), (24, 29)]
    m = node._js("priceChartModel", daily, 63)
    for n in range(4):
        at, k = b["days"][n]["e"], n - 4
        assert b["c"][at] == daily["c"][k]                              # the settled close, not the last trade
        assert b["pcs"][at] == daily["c"][k - 1]
        for key in ("ema9", "ema21", "sma50", "sma200"):
            assert x[key][at] == pytest.approx(m[key][k]), (n, key)
    assert b["pcs"][-1] == daily["c"][-1] and len(x["ema21"]) == 30
    now = node._js("priceChartModel", node._js("dailyWithToday", daily, {**b, "npre": b["s0"]}), 63)
    assert x["sma50"][-1] == pytest.approx(now["sma50"][-1])


def test_5d_drops_the_daily_levels_when_the_two_sources_disagree(monkeypatch):
    daily = _long_daily()
    r = _five_reply(daily)
    assert _five(monkeypatch, r, {k: v[:-1] for k, v in daily.items()})[0]["stale"]        # a session missing
    thin = {**daily, "c": daily["c"][:-1] + [daily["c"][-1] * 0.966]}
    assert not _five(monkeypatch, r, thin)[0]["stale"]                                     # closed well off its last trade
    split = {**daily, "c": [x / 2 for x in daily["c"]]}
    b = _five(monkeypatch, r, split)[0]
    assert b["stale"] and b["atr"] is None and b["pcs"][0] == r["prev"]                    # % stays on one basis
    assert not _five(monkeypatch, _five_reply(daily, days=1), daily)[0]["stale"]           # a one-day-old listing


def test_5d_pill_reads_measures_across_days_and_goes_back():
    daily = _long_daily()

    def check(page, _):
        state = {}
        page.route("**/bars?*tf=15", lambda r: r.fulfill(body=json.dumps(state[r.request.url.split("t=")[1].split("&")[0]]), content_type="application/json", headers=CORS))
        _serve(page, {"AVGO": _reply(), "SPY": _reply("SPY")}, [])
        state.update(AVGO=_five_reply(daily), SPY=_five_reply(daily, "SPY"))
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-day5").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='15-minute price chart']", state="attached")
        page.wait_for_selector("#pc-setup .pc-rel-read", state="attached")
        text = _loc(page, "", "pc-setup").inner_text()
        assert "12/22 10:45" in _loc(page, ".pc-read").inner_text() and "5 sessions, 15-min bars" in text and "NaN" not in text
        assert _loc(page, ".pc-day-sep").count() == 4 and _loc(page, ".pc-days span").count() == 5
        assert (_loc(page, ".pc-day5").get_attribute("aria-pressed"), _loc(page, ".pc-day").get_attribute("aria-pressed")) == ("true", "false")
        for _i in range(12):
            _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        _loc(page, ".pc-tool-measure").dispatch_event("click")
        assert _loc(page, ".pc-tool-measure").inner_text() == "✕ From 12/18"
        for _i in range(7):
            _loc(page, ".pc-nudge").nth(1).dispatch_event("click")
        assert "12/18 10:45 → 12/22 9:30 2 sessions" in _loc(page, ".pc-measure").inner_text()
        _loc(page, ".pc-day").dispatch_event("click")            # 1D has its own picks, and 5D gets these back
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='5-minute price chart']", state="attached")
        assert "From" not in _loc(page, ".pc-tool-measure").inner_text()
        _loc(page, ".pc-day5").dispatch_event("click")
        assert "12/18 10:45 → 12/22 9:30" in _loc(page, ".pc-measure").inner_text()
        page.evaluate("__priceChartRange('pc-setup','3M')")
        assert _loc(page, ".pc-svg").get_attribute("aria-label") == "Daily price chart"
        assert "From" not in _loc(page, ".pc-tool-measure").inner_text()      # the 5D pick stays on 5D
    _run(check, _lookup_any)
