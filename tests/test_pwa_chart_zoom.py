"""CHART-ZOOM (2026-12-23): the days picked with Measure become the view. Buttons only: a slide keeps reading days."""
import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_chart_weekly as weekly
from tests.test_pwa_card_chart import HTML
from tests.test_pwa_chart_double_tap import _PRESS, AGAIN, TAP
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search, wait_app_ready

_CSS = (".absolute{position:absolute}.relative{position:relative}.hidden{display:none!important}.w-full{width:100%}"
        ".block{display:block}.inset-0{inset:0}.flex{display:flex}.flex-wrap{flex-wrap:wrap}.gap-2{gap:.5rem}.ml-auto{margin-left:auto}")


def _expose(page):
    """Reload the app with window.__ev, which evaluates inside its private scope."""
    src = HTML.read_text(encoding="utf-8")
    mark = "    window.__pcZoomOut = "
    assert src.count(mark) == 1
    page.route("**/index.html?t", lambda r: r.fulfill(body=src.replace(mark, "    window.__ev = s => eval(s);\n" + mark), content_type="text/html"))
    page.goto(page.url.split("#")[0].split("?")[0].rstrip("/") + "/index.html?t", wait_until="domcontentloaded")
    wait_app_ready(page)
    page.locator("[data-tab='lookup']").click()


def _ev(page, js):
    return page.evaluate("s => __ev(s)", js)


def _open(page):
    _expose(page)
    _search(page, "AVGO", "vs 50MA")
    page.set_viewport_size({"width": 390, "height": 844})
    page.add_style_tag(content=_CSS)
    page.evaluate("__priceChartRange('pc-setup','6M')")
    page.wait_for_timeout(300)
    page.evaluate("document.getElementById('pc-setup').scrollIntoView({block: 'center'})")


def _tools(page, cid="pc-setup"):
    loc = lambda sel: page.locator(f"#{cid} {sel}")  # noqa: E731
    return loc, (lambda sel: loc(sel).dispatch_event("click")), (lambda: loc(".pc-legend").inner_text())


@pytest.mark.functional
def test_window_and_shift_arithmetic():
    def check(page, _):
        js = lambda s: _ev(page, s)  # noqa: E731
        assert js("pcZoomPick(50, 20, 260)") == {"from": 18, "to": 53}       # 31 days + 2 each side, any order
        assert js("pcZoomPick(10, 13, 260)") is None                         # 4 bars
        assert js("pcZoomPick(0, 259, 260)") == {"from": 0, "to": 260}
        assert js("pcZoomShift({from: 18, to: 53}, 1, 260)") == {"from": 36, "to": 71}
        assert js("pcZoomShift({from: 18, to: 53}, -1, 260)") == {"from": 0, "to": 35}
        assert js("pcZoomShift({from: 240, to: 255}, 1, 260)") == {"from": 245, "to": 260}
        # The zoomed model is the full model cut: averages, RSI and % moves are the same numbers.
        assert js("""(() => { const b = _barsCache.SPY.bars, a = priceChartModel(b, 260), z = priceChartModel(b, 30, 200);
          return z.n === 30 && z.past && z.d[29] === a.d[199 - a.from] && ['ema21','sma50','rsi','pct','atr'].every(k => z[k][29] === a[k][199 - a.from]); })()""")
    _run(lambda page, c: (_open(page), check(page, c)), _lookup_any)


@pytest.mark.functional
def test_measure_then_zoom_by_touch_and_back_out():
    def check(page, _):
        _open(page)
        loc, tap, legend = _tools(page)
        cdp = page.context.new_cdp_session(page)
        cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})

        def slide(f0, f1):
            b = loc(".pc-plot").bounding_box()
            pt = lambda f: [{"x": b["x"] + b["width"] * f, "y": b["y"] + 60}]  # noqa: E731
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": pt(f0)})
            for i in range(1, 6):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": pt(f0 + (f1 - f0) * i / 5)})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.wait_for_timeout(120)

        assert loc(".pc-zoom").count() == 0
        slide(0.2, 0.3)
        tap(".pc-tool-measure")
        assert loc(".pc-zoom").is_disabled()                                  # only the start is picked
        slide(0.35, 0.5)
        assert "126 sessions" in legend() and loc(".pc-zoom").is_enabled() and loc(".pc-zoom").is_visible() and loc(".pc-tool-av").is_hidden()    # the slide measured, it didn't zoom
        read = loc(".pc-read").inner_text()
        tap(".pc-zoom")
        n = _ev(page, "pcModel('pc-setup').n")
        assert 20 < n < 40 and f"{n} sessions" in legend() and "double-tap: zoom out" in legend()
        assert loc(".pc-read").inner_text() == read                           # same measurement, same numbers
        assert loc(".pc-range.bg-sky-600").count() == 0

        slide(0.6, 0.4)
        assert loc(".pc-read").inner_text() != read and f"{n} sessions" in legend()   # sliding still reads days
        for sel in (".pc-zoom-mv >> nth=0", ".pc-zoom-out", ".pc-zoom"):
            assert loc(sel).bounding_box()["height"] >= 24

        first = lambda: _ev(page, "pcModel('pc-setup').d[0]")  # noqa: E731
        was = first()
        tap(".pc-zoom-mv >> nth=0")
        assert first() < was and _ev(page, "pcModel('pc-setup').n") == n
        for _i in range(20):
            if loc(".pc-zoom-mv >> nth=1").is_disabled():
                break
            tap(".pc-zoom-mv >> nth=1")
        assert _ev(page, "(m => m.d[m.n-1] === _pcDrawn['pc-setup'].bars.d.at(-1))(pcModel('pc-setup'))")

        page.evaluate(_PRESS, ["pc-setup", [TAP, AGAIN]])
        page.wait_for_timeout(200)
        assert "126 sessions" in legend() and loc(".pc-zoom-bar").count() == 0
        assert page.evaluate("localStorage.getItem('fvt_price_chart_range_v1')") in ("6M", None)
    _run(check, _lookup_any)


def _zoom(page, a, b, cid="pc-setup"):
    _ev(page, """(() => { const id = '%s', m = pcModel(id), k = pcToolKey(id); _pcPin[k] = m.d[%d]; _pcSel[k] = m.d[%d]; pcRerender(id); __pcZoom(id); })()""" % (cid, a, b))


@pytest.mark.functional
def test_what_ends_a_zoom_and_what_keeps_it():
    def check(page, _):
        weekly._serve(page, {"ok": True}, [])
        _open(page)
        loc, tap, legend = _tools(page)
        zoomed = lambda: loc(".pc-zoom-bar").count() == 1  # noqa: E731
        _zoom(page, 20, 60)
        assert zoomed()
        tap(".pc-lines")                                                      # any redraw keeps it
        assert zoomed()
        tap(".pc-week")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='Weekly price chart']", state="attached")
        assert not zoomed()
        tap(".pc-week")                                                       # back to daily: still there
        assert zoomed()
        tap(".pc-tool-ruler")                                                 # entry and stop are today's prices
        assert not zoomed() and "126 sessions" in legend()
        tap(".pc-tool-ruler")
        _zoom(page, 20, 60)
        page.evaluate("__priceChartRange('pc-setup','6M')")                   # the range it came from
        assert not zoomed() and "126 sessions" in legend()

        _zoom(page, 20, 60)
        page.evaluate("__pcFull('pc-setup')")                                 # full screen and back
        assert page.locator("#pc-full .pc-zoom-bar").count() == 1
        page.evaluate("__pcReplay()")
        page.wait_for_timeout(100)
        assert page.locator("#pc-full .pc-zoom-bar").count() == 0             # replay starts on the full view
        page.evaluate("__pcReplay()")
        assert page.locator("#pc-full .pc-zoom-bar").count() == 1
        page.locator("#pc-full .pc-zoom-out").dispatch_event("click")
        page.evaluate("__pcFullClose()")
        assert not zoomed()

        tap(".pc-week")
        _zoom(page, 20, 60)                                                   # weekly zooms too
        assert zoomed() and "weeks" in legend()
        tap(".pc-zoom-out")
        assert "104 weeks" in legend()
    _run(check, _lookup_any)


@pytest.mark.functional
def test_a_zoom_into_the_past_shows_only_what_was_there():
    def check(page, _):
        _open(page)
        _ev(page, """(() => { const b = _barsCache.AVGO.bars, d = i => b.d[i];
          _priceChartOpts['pc-setup'] = { symbol: 'AVGO', levels: [{ p: 900, label: 'Far' }], story: { entry: b.c[170], d0: d(170), r: 3,
            stops: [[d(170), b.c[170] - 3]], trims: [], mine: null, exit: { d: d(250), p: b.c[250], c: d(250) } } }; pcRerender('pc-setup'); })()""")
        loc, _tap, _legend = _tools(page)
        assert loc(".pc-story-S").count() == 1
        _zoom(page, 25, 60)                                                   # 6M starts at bar 134: bars 159–194
        assert loc(".pc-story-B").count() == 1 and loc(".pc-story-S").count() == 0
        assert loc(".pc-story-stop").count() == 1
        assert "Far 900.00" in loc(".pc-far-lv").inner_text() and loc(".pc-level").count() == 0
        assert _ev(page, "(m => m.hi - m.lo < 40)(pcModel('pc-setup'))")
        assert "to " in loc(".pc-rs-asof").inner_text() and loc(".pc-last-tag").count() == 0   # nothing undated reads as today's
        # A gap closed after the view was still open in it.
        gaps = """(() => { const b = _barsCache.AVGO.bars, n = b.c.length, g = { d: b.d, v: b.v, o: [], h: [], l: [], c: [] };
          for (let i = 0; i < n; i++) { const c = i < 100 || i > 200 ? 50 + (i % 2) : 70 + (i % 2); g.c.push(c); g.o.push(c); g.h.push(c + 1); g.l.push(c - 1); }
          const at = to => { const m = priceChartModel(g, 60, to); return pcOverlaysAt(m, g).gaps.filter(x => x.i === 100 && x.filled === null).length; };
          return [at(160), at(n)]; })()"""
        assert _ev(page, gaps) == [1, 0]
        off = _ev(page, """[...document.querySelectorAll('#pc-setup .pc-plot svg *')].filter(e => { const x = +(e.getAttribute('x2') || e.getAttribute('x') || 0);
          return x > pcModel('pc-setup').n * 10 + 0.1; }).length""")
        assert off == 0
    _run(check, _lookup_any)
