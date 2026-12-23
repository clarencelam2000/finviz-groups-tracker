"""REPLAY-OLDER (2026-12-23): Replay reaches back about 5 years; the older days load when it starts."""
import json
import re
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_zoom import _ev, _expose
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search

END = date(2026, 7, 1)
DAYS = [d for d in (END - timedelta(days=k) for k in range(5 * 365 + 60, -1, -1)) if d.weekday() < 5]


def _slice(a, b, k=1.0):
    ix = [i for i, d in enumerate(DAYS) if a <= d <= b]
    c = [round((50 + i * 0.1) * k, 4) for i in ix]
    return {"d": [DAYS[i].isoformat() for i in ix], "o": c, "h": [x + k for x in c], "l": [x - k for x in c], "c": c, "v": [1000] * len(ix)}


def _serve(page, asked, windows=True, k=1.0):
    def route(r):
        q = {a: b[0] for a, b in parse_qs(urlparse(r.request.url).query).items()}
        asked.append(q)
        body = {"symbol": q["t"], "bars": _slice(END - timedelta(days=365), END)}
        if "from" in q:
            if not windows:
                r.fulfill(body='{"error":"upstream_unavailable"}', content_type="application/json", headers={"Access-Control-Allow-Origin": "*"})
                return
            body = {"symbol": q["t"], "from": q["from"], "to": q["to"], "bars": _slice(date.fromisoformat(q["from"]), date.fromisoformat(q["to"]), k)}
        r.fulfill(body=json.dumps(body), content_type="application/json", headers={"Access-Control-Allow-Origin": "*"})
    page.route("**/bars?*", route)


def _start(page, asked, **kw):
    _expose(page)
    _serve(page, asked, **kw)
    _search(page, "AVGO", "vs 50MA")
    page.evaluate("__pcFull('pc-setup')")
    page.evaluate("__pcReplay()")


def _ready(page):
    page.wait_for_function("() => __ev('!_pcReplay.loading')")
    return _ev(page, "pcReplayAll().d.length")


@pytest.mark.functional
def test_older_days_join_and_a_date_goes_there():
    def check(page, _):
        asked = []
        _start(page, asked)
        assert _ready(page) > 1200
        wins = [q for q in asked if q.get("from") and q["t"] == "AVGO"]
        assert len(wins) == 2 and all((date.fromisoformat(q["to"]) - date.fromisoformat(q["from"])).days <= 800 for q in wins)
        d = _ev(page, "pcReplayAll().d")
        assert d == sorted(set(d)) and _ev(page, "pcReplayAll().c.every((c, i, a) => !i || Math.abs(c - a[i - 1] - 0.1) < 0.001)")
        read = page.locator("#chart-full .pc-replay-read")
        assert "▾" in read.inner_text()

        page.locator(".pc-replay-day").fill("2023-03-05")                      # a Sunday: the Friday before
        assert read.inner_text().startswith("3/3/23")
        m = _ev(page, "(m => ({ last: m.d.at(-1), s200: m.sma200.at(-1), n: m.n, rs: m.rs && m.rs.at(-1) }))(pcModel('pc-full'))")
        assert m["last"] == "2023-03-03" and m["s200"]
        page.wait_for_function("() => __ev(\"(m => !!(m.rs && m.rs.at(-1)))(pcModel('pc-full'))\")")   # SPY's older days too
        page.evaluate("__pcReplayStep(1)")
        assert read.inner_text().startswith("3/6/23")
        page.locator(".pc-replay-day").fill("2001-01-01")                      # before the bars: the earliest that can be replayed
        assert _ev(page, "_pcReplay.d === pcReplayAll().d[_pcReplay.min]")

        page.evaluate("Math.random = () => 0.1; __pcReplayRandom()")
        assert _ev(page, "_pcReplay.d") < "2023"
        page.evaluate("__pcReplay()")                                         # out: the chart has its own year again
        assert _ev(page, "_priceCharts['pc-full'].d.length") < 270 and "hidden" in page.locator(".pc-replay-day").get_attribute("class")
    _run(check, _lookup_any)


@pytest.mark.functional
def test_the_dice_waits_for_the_older_days_and_a_failed_load_keeps_the_year():
    def check(page, _):
        _start(page, [], windows=False)
        page.evaluate("Math.random = () => 0; __pcReplayRandom()")
        n = _ready(page)
        page.wait_for_function("() => __ev('_pcReplay.d === pcReplayAll().d[_pcReplay.min]')")
        assert n < 270 and re.search(r"\d+ hidden", page.locator("#chart-full .pc-replay-read").inner_text())
    _run(check, _lookup_any)


@pytest.mark.functional
def test_a_split_one_side_missed_is_put_on_todays_prices():
    def check(page, _):
        _start(page, [], k=4.0)
        assert _ready(page) > 1200
        assert _ev(page, "pcReplayAll().c.every((c, i, a) => !i || Math.abs(c - a[i - 1] - 0.1) < 0.001)")
        assert _ev(page, "pcReplayAll().v[5]") == 4000
    _run(check, _lookup_any)


@pytest.mark.functional
def test_a_newer_choice_beats_the_one_waiting_and_a_short_benchmark_is_asked_once():
    def check(page, _):
        _start(page, [])
        _ready(page)
        _ev(page, "(() => { const rp = _pcReplay; rp.loading = true; rp.min = 0; _priceCharts['pc-full'] = pcReplayAll(); })()")
        page.evaluate("__pcReplayDate('2001-01-01')")
        assert "loading" in page.locator("#chart-full .pc-replay-read").inner_text()
        page.evaluate("__pcReplayStep(1)")
        assert _ev(page, "_pcReplay.want") is None and "hidden" in page.locator("#chart-full .pc-replay-read").inner_text()

        _ev(page, "(() => { const b = _barsCache.AVGO.bars, x = {}; ['d','o','h','l','c','v'].forEach(k => { x[k] = b[k].slice(-150); }); _barsCache.NEWX = { status: 'ok', bars: x }; })()")
        assert _ev(page, "(() => { const a = pcDeepBench('NEWX', _barsCache.NEWX.bars); return [_deepCache.NEWX.status, a.d.length]; })()") == ["none", 150]
        assert page.evaluate("new Promise(r => setTimeout(() => r(1), 50))") == 1                   # the page still answers

        # W on, a day before the weekly bars start: days are drawn, not an empty chart
        _ev(page, "(() => { const b = _barsCache.AVGO.bars; _weekCache.AVGO = { status: 'ok', at: Date.now(), bars: { tf: 'w', d: b.d.slice(-50), o: b.o.slice(-50), h: b.h.slice(-50), l: b.l.slice(-50), c: b.c.slice(-50), v: b.v.slice(-50) } }; _pcWeek.on = true; _pcReplay.loading = false; })()")
        page.evaluate("__pcReplayDate('2023-03-03')")
        assert page.locator("#pc-full .pc-svg").count() == 1 and _ev(page, "pcReplayWeeks()") is False
    _run(check, _lookup_any)


@pytest.mark.functional
def test_a_half_failed_load_is_asked_again_at_a_later_replay():
    def check(page, _):
        asked = []
        _start(page, asked)
        full = _ready(page)
        page.evaluate("__pcReplay()")
        _ev(page, "(() => { const e = _deepCache.AVGO, k = e.bars.d.length - 500; Object.keys(e.bars).forEach(x => { e.bars[x] = e.bars[x].slice(k); }); e.part = true; e.at = 0; _deepJoin.delete(_barsCache.AVGO.bars); pcDeepBars('AVGO', _barsCache.AVGO.bars); })()")
        n = len(asked)
        page.evaluate("__pcReplay()")
        assert _ready(page) == full and len(asked) >= n + 2
    _run(check, _lookup_any)
