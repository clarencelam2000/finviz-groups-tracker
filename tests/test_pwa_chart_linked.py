"""CHART-DAILY-WEEKLY (2026-12-24): the small weekly / daily chart above the full-screen one, linked both ways, by touch."""
import datetime as dt
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_day import _five_reply
from tests.test_pwa_chart_zoom import _CSS, _ev, _expose
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search

CORS = {"Access-Control-Allow-Origin": "*"}


def _open(page, weeks_ok=True):
    _expose(page)
    _search(page, "AVGO", "vs 50MA")
    page.set_viewport_size({"width": 390, "height": 844})
    page.add_style_tag(content=_CSS + ".top-0{top:0}.bottom-0{bottom:0}.fixed{position:fixed}.overflow-y-auto{overflow-y:auto}")
    days = _ev(page, "_priceCharts['pc-setup'].d")
    fri = sorted({dt.date.fromisoformat(d) + dt.timedelta(days=4 - dt.date.fromisoformat(d).weekday()) for d in days})
    start = fri[0] - dt.timedelta(weeks=100)
    d = [(start + dt.timedelta(weeks=i)).isoformat() for i in range(100 + len(fri))]
    d[-1] = days[-1]                                           # the running week is dated by its last session
    c = [100 + i for i in range(len(d))]
    body = {"symbol": "X", "tf": "w", "bars": {"d": d, "o": c, "h": [x + 1 for x in c], "l": [x - 1 for x in c], "c": c, "v": [1000] * len(c)}}
    page.route("**/bars?*tf=w", lambda r: r.fulfill(body=json.dumps(body) if weeks_ok else "{}", content_type="application/json", headers=CORS))
    page.evaluate("__priceChartRange('pc-setup','3M')")
    page.evaluate("__pcFull('pc-setup')")
    page.wait_for_timeout(200)
    cdp = page.context.new_cdp_session(page)
    cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})

    def slide(sel, f0, f1, end="touchEnd", dy=0):
        page.locator(sel).scroll_into_view_if_needed()
        b = page.locator(sel).bounding_box()
        pt = lambda f, y=0: [{"x": b["x"] + (b["width"] - 33.6) * f, "y": b["y"] + 40 + y}]  # noqa: E731
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": pt(f0)})
        for i in range(1, 6):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": pt(f0 + (f1 - f0) * i / 5, dy * i / 5)})
        if end:
            cdp.send("Input.dispatchTouchEvent", {"type": end, "touchPoints": []})
        page.wait_for_timeout(250)
        return cdp
    return slide


def _on(page):
    page.locator(".pc-ctx-btn").dispatch_event("click")
    page.wait_for_selector(".pc-ctx-plot", state="attached")
    page.wait_for_timeout(200)


_WEEK = "(() => { const x = _pcCtx, m = pcModel('pc-full'), i = pcHeldDay('pc-full', m); return [m.d[i], x.m.d[x.at[i]]]; })()"


def _same_week(page):
    a, b = _ev(page, _WEEK)
    mon = lambda s: (lambda d: d - dt.timedelta(days=d.weekday()))(dt.date.fromisoformat(s))  # noqa: E731
    return mon(a) == mon(b)


PLOT, CTX = "#pc-full .pc-plot", ".pc-ctx-plot"


@pytest.mark.functional
def test_off_until_asked_then_each_chart_marks_the_other():
    def check(page, _):
        slide = _open(page)
        assert page.locator(".pc-ctx-btn").inner_text() == "+ Weekly" and page.locator(CTX).count() == 0
        _on(page)
        assert page.locator(".pc-ctx-btn").inner_text() == "✕ Weekly"
        slide(PLOT, .8, .3)
        read = page.locator(".pc-ctx-read").inner_text()
        assert _same_week(page) and "Week to" in read and "NaN" not in read
        band = page.locator(".pc-ctx-band").bounding_box()
        assert 0 < band["width"] < page.locator(PLOT).bounding_box()["width"] * .12        # five of 63 days
        n = _ev(page, "pcModel('pc-full').n")
        at = _ev(page, "(_pcCtx.at[20] + .5) / _pcCtx.m.n")                                  # a week in view, picked above
        slide(CTX, at + .03, at)
        assert _ev(page, "_pcCtx.at[pcHeldDay('pc-full', pcModel('pc-full'))] === _pcCtx.at[20]") and _same_week(page)
        assert _ev(page, "pcModel('pc-full').n") == n and not _ev(page, "pcModel('pc-full').zoom")
        page.locator(".pc-ctx-btn").dispatch_event("click")
        page.wait_for_timeout(200)
        assert page.locator(CTX).count() == 0 and page.locator(".pc-ctx-band").count() == 0
    _run(check, _lookup_any)


@pytest.mark.functional
def test_lifting_on_an_earlier_week_moves_the_daily_chart_there():
    def check(page, _):
        slide = _open(page)
        _on(page)
        j = "(_pcCtx.m.d.findIndex(d => weekMonday(d) === weekMonday(_pcCtx.all[60])) + .5) / _pcCtx.m.n"
        cdp = slide(CTX, .95, _ev(page, j), end=None)
        assert "lift to show it below" in page.locator(".pc-ctx-read").inner_text() and not _ev(page, "pcModel('pc-full').zoom")
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_timeout(300)
        assert _ev(page, "pcModel('pc-full').zoom && pcModel('pc-full').n") == 63 and _same_week(page)
        assert _ev(page, "weekMonday(pcModel('pc-full').d[pcHeldDay('pc-full', pcModel('pc-full'))]) === weekMonday(_pcCtx.all[60])")
        # A week from before the daily prices only reads.
        was = _ev(page, "pcModel('pc-full').d[0]")
        slide(CTX, .3, .05)
        assert "daily starts" in page.locator(".pc-ctx-read").inner_text() and _ev(page, "pcModel('pc-full').d[0]") == was
        page.evaluate("__pcZoomOut('pc-full')")
        page.wait_for_timeout(150)
        # With a measurement open the view stays, so its start day isn't lost.
        slide(PLOT, .3, .5)
        page.locator("#pc-full .pc-tool-measure").dispatch_event("click")
        page.wait_for_timeout(150)
        slide(CTX, .95, _ev(page, j))
        assert not _ev(page, "pcModel('pc-full').zoom") and "outside the days below" in page.locator(".pc-ctx-read").inner_text()
        assert _ev(page, "!!_pcPin[pcToolKey('pc-full')]")
        slide(CTX, .97, _ev(page, "(_pcCtx.at.at(-8) + .5) / _pcCtx.m.n"))
        assert "→" in page.locator("#pc-full .pc-read").inner_text()                          # sliding above measures below
    _run(check, _lookup_any)


@pytest.mark.functional
def test_two_taps_above_are_not_a_double_tap_and_a_cancel_moves_nothing():
    def check(page, _):
        slide = _open(page)
        _on(page)
        for _i in range(2):
            slide(CTX, .9, .9)
        assert _ev(page, "pcRangeNow('pc-full').key") == "3M"
        slide(CTX, .7, .7, end="touchCancel")
        still = lambda: not _ev(page, "pcModel('pc-full').zoom") and _ev(page, "_pcCtxPick") is None and _same_week(page) and "lift" not in page.locator(".pc-ctx-read").inner_text()  # noqa: E731
        assert still()                                                                         # and the text about lifting is gone
        slide(CTX, .9, .7, dy=250)                                                             # slid off the small chart, then lifted
        assert still()
        cdp = slide(CTX, .9, .7, end=None)
        cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 2})
        b, c = page.locator(PLOT).bounding_box(), page.locator(CTX).bounding_box()
        one = {"x": c["x"] + (c["width"] - 33.6) * .7, "y": c["y"] + 40, "id": 0}
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [one, {"x": b["x"] + 100, "y": b["y"] + 60, "id": 1}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_timeout(250)
        assert still()
    _run(check, _lookup_any)


@pytest.mark.functional
def test_replay_never_shows_a_later_week():
    def check(page, _):
        _open(page)
        _on(page)
        page.locator(".pc-replay-btn").dispatch_event("click")
        page.wait_for_timeout(300)
        for _i in range(6):                                                                    # through a whole week, mid-weeks included
            day, last, close, own = _ev(page, "[_pcReplay.d, _pcCtx.m.d.at(-1), _pcCtx.m.c.at(-1), pcModel('pc-full').c.at(-1)]")
            assert last <= day and _same_week(page)
            assert last != day or dt.date.fromisoformat(day).weekday() == 4 or close == own    # a running week ends on that day's close
            page.evaluate("__pcReplayStep(1)")
            page.wait_for_timeout(120)
    _run(check, _lookup_any)


@pytest.mark.functional
def test_hidden_on_w_and_says_when_weeks_fail():
    def check(page, _):
        _open(page, weeks_ok=False)
        page.locator(".pc-ctx-btn").dispatch_event("click")
        page.wait_for_timeout(300)
        assert "didn't load" in page.locator(".pc-ctx-wait").inner_text()
        page.evaluate("__pcWeekly()")
        page.wait_for_timeout(200)
        assert "hidden" in page.locator(".pc-ctx-btn").get_attribute("class") and page.locator(".pc-ctx").inner_html() == ""
    _run(check, _lookup_any)


@pytest.mark.functional
def test_week_and_day_lookup_is_exact():
    def check(page, _):
        _expose(page)
        js = lambda s: _ev(page, s)  # noqa: E731
        w = "['2026-12-04','2026-12-11','2026-12-16']"
        assert js(f"['2026-12-07','2026-12-11','2026-12-18','2026-12-21','2026-11-20'].map(d => pcCtxAt({w}, true, d))") == [1, 1, 2, -1, -1]
        assert js("['2026-12-15 09:35','2026-12-16 15:45','2026-12-17 09:30'].map(d => pcCtxAt(['2026-12-15','2026-12-16'], false, d))") == [0, 1, -1]
        got = js("""pcCtxWeeks({d:['2026-12-11'],o:[1],h:[2],l:[1],c:[2],v:[9]}, {d:['2026-12-11','2026-12-14','2026-12-15'],o:[1,3,4],h:[2,6,5],l:[1,3,2],c:[2,4,5],v:[1,10,20]})""")
        assert got == {"d": ["2026-12-11", "2026-12-15"], "o": [1, 3], "h": [2, 6], "l": [1, 2], "c": [2, 5], "v": [9, 30]}
    _run(check, _lookup_any)


@pytest.mark.functional
def test_5d_gets_the_daily_chart_and_slides_mark_the_day():
    def check(page, _):
        slide = _open(page)
        daily = _ev(page, "_priceCharts['pc-setup']")
        daily = {k: v[:-1] if isinstance(v, list) else v for k, v in daily.items()}
        page.route("**/bars?*tf=15", lambda r: r.fulfill(body=json.dumps(_five_reply(daily, r.request.url.split("t=")[1].split("&")[0])), content_type="application/json", headers=CORS))
        page.evaluate("__priceChartRange('pc-full','5D')")
        page.wait_for_selector("#pc-full .pc-svg[aria-label='15-minute price chart']", state="attached")
        page.wait_for_timeout(200)
        assert page.locator(".pc-ctx-btn").inner_text() == "+ Daily"
        _on(page)
        pair = "(m => { const d = m.d[pcHeldDay('pc-full', m)]; return [d.slice(0, 10), _pcCtx.m.d[_pcCtx.at[pcHeldDay('pc-full', m)]], d]; })(pcModel('pc-full'))"
        slide(PLOT, .7, .3)
        day, above, _t = _ev(page, pair)
        assert day == above and page.locator(".pc-ctx-read").inner_text().startswith("Day ")
        slide(CTX, .9, _ev(page, "(_pcCtx.at[0] + .5) / _pcCtx.m.n"))
        day, above, last = _ev(page, pair)
        assert day == above == _ev(page, "pcModel('pc-full').d[0].slice(0, 10)") and last.endswith("10:45")    # that day's last bar
        slide(CTX, .9, .5)
        assert "not in the five days below" in page.locator(".pc-ctx-read").inner_text() and _ev(page, pair)[2] == last
    _run(check, _lookup_any)


@pytest.mark.functional
def test_volume_is_against_the_bars_before():
    def check(page, _):
        _expose(page)
        got = _ev(page, "pcCtxReadHtml({wk: true, n: 12, d: Array(12).fill('2026-12-04'), c: Array(12).fill(5), pct: Array(12).fill(1), sma50: Array(12).fill(null), v: [...Array(10).fill(10), 30, 10]}, 10)")
        assert "vol 3.0×" in got
    _run(check, _lookup_any)


@pytest.mark.functional
def test_a_waiting_measure_starts_from_the_small_chart():
    def check(page, _):
        slide = _open(page)
        _on(page)
        page.locator("#pc-full .pc-tool-measure").dispatch_event("click")                      # nothing read yet: it waits for a day
        slide(CTX, .97, _ev(page, "(_pcCtx.at.at(-8) + .5) / _pcCtx.m.n"))
        assert _ev(page, "!!_pcPin[pcToolKey('pc-full')] && !_pcArm[pcToolKey('pc-full')]")
    _run(check, _lookup_any)
