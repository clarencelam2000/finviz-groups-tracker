"""CHART-LINKED-FLIP (2026-12-24): Prev / Mark / Next in the full screen opened from the chart flipper."""
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_zoom import _ev, _expose
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run

CORS = {"Access-Control-Allow-Origin": "*"}
T = "document.querySelector('.pc-full-title').textContent + ' ' + document.querySelector('.pc-flip-n').textContent"


def _open(page, bad=()):
    """A four-name deck in the flipper, then full screen on the first."""
    bad, held = set(bad), []

    def bars(route):
        sym = route.request.url.split("t=")[-1].split("&")[0]
        if sym == "SLOW":
            held.append(route)
            return
        route.fulfill(body=json.dumps({"error": "upstream"} if sym in bad else {"symbol": sym, "bars": _bars()}), content_type="application/json", headers=CORS)
    _expose(page)
    page.route("**/bars?t=*", bars)
    page.set_viewport_size({"width": 390, "height": 844})
    _ev(page, "chartFlipRegister('t', ['AAA', 'BBB', 'SLOW', 'DDD'].map(t => ({ ticker: t, sub: '', facts: '' })), 'Test')")
    page.evaluate("__openChartFlip('t', 0)")
    page.locator("#chart-flip .pc-full-btn").wait_for(state="attached")
    page.evaluate("__pcFull('pc-flip')")
    page.locator("#chart-full .pc-plot").wait_for(state="attached")
    page.wait_for_timeout(150)
    return held, bad


def _tap(page, sel):
    page.locator(f"#chart-full {sel}").dispatch_event("click")
    page.wait_for_timeout(200)


NEXT = "[aria-label='Next chart']"


@pytest.mark.functional
def test_steps_in_place_and_a_measurement_stays_with_its_own_name():
    def check(page, _):
        _open(page)
        assert _ev(page, T) == "AAA 1/4"
        page.evaluate("__priceChartRange('pc-full','3M')")
        _ev(page, "_pcPin[pcToolKey('pc-full')] = pcModel('pc-full').d[5]")
        _ev(page, "renderChartFlip()")                              # a watchlist or radar load redraws the flipper below
        assert _ev(page, "!!_pcPin[pcToolKey('pc-full')]")
        _tap(page, NEXT)
        assert _ev(page, T) == "BBB 2/4" and _ev(page, "_priceChartOpts['pc-full'].symbol") == "BBB"
        assert _ev(page, "Object.keys(_pcPin).filter(k => k.startsWith('pc-full'))") == []
        assert _ev(page, "pcRangeNow('pc-full').key") == "3M"
        _tap(page, "[aria-label='Previous chart']")
        assert _ev(page, "!!_pcPin[pcToolKey('pc-full')]")          # AAA's own measurement is still there
        _tap(page, NEXT)
        assert not _ev(page, "_pcPin[pcToolKey('pc-full')]")
        _tap(page, ".flip-mark")                                    # marks and moves on, as in the flipper
        assert _ev(page, T) == "SLOW 3/4" and _ev(page, "chartFlipMarks()") == ["BBB"]
        _tap(page, ".flip-undo button")
        assert _ev(page, T) == "BBB 2/4" and _ev(page, "chartFlipMarks()") == []
        page.evaluate("__pcFullClose()")
        assert _ev(page, "!!_pcPin['pc-flip|AAA'] && !_pcPin['pc-flip|BBB']")
        assert "2 / 4" in page.locator("#chart-flip").inner_text()  # the flipper is where the full screen was
    _run(check, _lookup_any)


@pytest.mark.functional
def test_a_slow_name_shows_no_other_name_s_chart():
    def check(page, _):
        held, _bad = _open(page)
        _tap(page, NEXT)
        _tap(page, NEXT)
        assert _ev(page, T) == "SLOW 3/4" and page.locator("#chart-full .pc-plot").count() == 0
        assert "Loading" in page.locator("#chart-full .pc-flip-wait").inner_text() and page.locator("#chart-full .pc-replay-btn").is_disabled()
        page.keyboard.press("ArrowLeft")                            # nothing to step through yet: no error
        _tap(page, NEXT)
        assert _ev(page, T) == "DDD 4/4" and page.locator("#chart-full .pc-plot").count() == 1
        for r in held:
            r.fulfill(body=json.dumps({"symbol": "SLOW", "bars": _bars()}), content_type="application/json", headers=CORS)
        page.wait_for_timeout(300)
        assert _ev(page, "_priceChartOpts['pc-full'].symbol") == "DDD"      # the late answer doesn't take over
        _tap(page, "[aria-label='Previous chart']")
        assert _ev(page, T) == "SLOW 3/4" and page.locator("#chart-full .pc-plot").count() == 1 and page.locator("#chart-full .pc-replay-btn").is_enabled()
    _run(check, _lookup_any)


@pytest.mark.functional
def test_a_failed_name_can_be_retried_and_the_last_one_ends_in_the_list():
    def check(page, _):
        _held, bad = _open(page, bad=["BBB"])
        _tap(page, NEXT)
        assert "didn't load" in page.locator("#chart-full .pc-flip-wait").inner_text()
        bad.clear()
        _tap(page, ".pc-flip-wait button")
        assert _ev(page, T) == "BBB 2/4" and page.locator("#chart-full .pc-plot").count() == 1
        _tap(page, ".pc-replay-btn")                                # Replay has its own bar in that place
        assert page.locator("#chart-full .flip-mark").count() == 0
        _tap(page, ".pc-replay-btn")
        assert page.locator("#chart-full .flip-mark").count() == 1
        _tap(page, NEXT)
        _tap(page, NEXT)
        _tap(page, "[aria-label='End of list']")
        assert page.locator("#chart-full").count() == 0 and page.locator("#chart-flip .flip-cell").count() == 4
    _run(check, _lookup_any)


@pytest.mark.functional
def test_full_screen_from_elsewhere_has_no_flip_buttons():
    def check(page, _):
        _open(page)
        page.evaluate("__pcFullClose(); __closeChartFlip()")
        _ev(page, "__lookupSym('AAA')")
        page.locator("#pc-setup .pc-plot").wait_for(state="attached")
        page.evaluate("__pcFull('pc-setup')")
        page.wait_for_timeout(200)
        assert page.locator("#chart-full").count() == 1 and page.locator("#chart-full .flip-bar").count() == 0 and page.locator("#chart-full .pc-flip-n").count() == 0
    _run(check, _lookup_any)


@pytest.mark.functional
def test_same_ticker_twice_takes_its_own_lines_and_an_emptied_list_closes():
    def check(page, _):
        _open(page)
        _ev(page, "chartFlipRegister('t', [100, 150].map(p => ({ ticker: 'AAA', sub: '', facts: '', levels: [{ p, label: 'Stop', cls: '' }] })), 'Test')")
        _ev(page, "renderChartFlip()")
        assert _ev(page, "_priceChartOpts['pc-full'].levels[0].p") == 100
        _tap(page, NEXT)
        assert _ev(page, "_priceChartOpts['pc-full'].levels[0].p") == 150
        _ev(page, "chartFlipRegister('t', [], 'Test')")
        _ev(page, "renderChartFlip()")
        assert page.locator("#chart-full").count() == 0
    _run(check, _lookup_any)


@pytest.mark.functional
def test_a_name_the_card_cannot_draw_is_not_asked_for_again_and_again():
    def check(page, _):
        _open(page)
        key = _ev(page, "CARD_CHART_SRC_KEY")
        page.evaluate("k => localStorage.setItem(k, 'tv')", key)          # another tab switched to TradingView
        _ev(page, "(() => { window.__n = 0; window.__obs = new MutationObserver(() => window.__n++); window.__obs.observe(document.getElementById('chart-flip'), { childList: true }); })()")
        _tap(page, NEXT)
        page.wait_for_timeout(400)
        assert page.evaluate("window.__n") <= 3
    _run(check, _lookup_any)
