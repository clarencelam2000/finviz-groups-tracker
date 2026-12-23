"""CHART-AVWAP (2026-12-23): the average price paid since a picked day, set from Measure's row, kept per stock."""
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_chart_weekly as weekly
from tests.test_pwa_chart_zoom import _ev, _open, _tools
from tests.test_pwa_lookup_setup import _lookup_any, _run


@pytest.mark.functional
def test_the_average_is_weighted_by_volume_from_the_day_on():
    def check(page, _):
        _open(page)
        b = {"d": ["a", "b", "c", "e"], "h": [9, 12, 24, 30], "l": [9, 8, 18, 30], "c": [9, 10, 18, 30], "v": [500, 100, 300, 0]}
        assert _ev(page, f"avwapSeries({json.dumps(b)}, 'b')") == {"b": 10, "c": 17.5, "e": 17.5}   # no volume: unchanged
        assert _ev(page, f"avwapSeries({json.dumps(b)}, 'x')") is None
    _run(check, _lookup_any)


@pytest.mark.functional
def test_set_from_measure_stays_on_every_range_and_comes_off():
    def check(page, _):
        weekly._serve(page, {"ok": True}, [])
        _open(page)
        loc, tap, legend = _tools(page)
        assert loc(".pc-tool-av").count() == 0
        day = _ev(page, "pcModel('pc-setup').d[70]")
        _ev(page, "(() => { const k = pcToolKey('pc-setup'); _pcSel[k] = '%s'; })()" % day)
        tap(".pc-tool-measure")
        tap(".pc-tool-av")
        assert loc(".pc-av").count() == 1 and loc(".pc-tool-av").get_attribute("aria-pressed") == "true"
        assert json.loads(page.evaluate("localStorage.getItem('fvt_avwap_v1')")) == {"AVGO": [day]}
        x = _ev(page, "(m => [m.av[0].arr[69], m.av[0].arr[70], m.c[70], m.av[0].arr.at(-1), m.c[125]])(pcModel('pc-setup'))")
        assert x[0] is None and x[1] == pytest.approx(x[2]) and x[3] == pytest.approx((x[2] + x[4]) / 2)   # equal volume, a straight rise
        assert loc(".pc-av-read").count() == 0 or "VWAP" in loc(".pc-av-read").inner_text()
        tap(".pc-tool-measure")                                               # Measure off: the line stays
        assert loc(".pc-av").count() == 1 and "⚓" in legend() and "VWAP" in loc(".pc-av-read").inner_text()
        page.evaluate("__priceChartRange('pc-setup','1M')")                   # further than a near level: a price, not a squashed chart
        assert loc(".pc-av-x").count() == 1
        tap(".pc-week")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='Weekly price chart']", state="attached")
        assert loc(".pc-av-x").count() == 1 and loc(".pc-tool-av").count() == 0
        tap(".pc-week")

        page.evaluate("__pcFull('pc-setup');__pcReplay()")                    # hindsight: not in Replay
        assert page.locator("#pc-full .pc-av-x").count() == 0
        d2 = _ev(page, "pcReplayAll().d[pcReplayAll().d.indexOf(_pcReplay.d) - 10]")
        page.evaluate("d => __pcAvwap('pc-full', d)", d2)
        assert page.locator("#pc-full .pc-av-x").count() == 1
        page.evaluate("__pcReplayStep(-20)")
        assert page.locator("#pc-full .pc-av-x").count() == 0                 # stepped back to before it
        page.evaluate("__pcReplay();__pcFullClose()")
        assert json.loads(page.evaluate("localStorage.getItem('fvt_avwap_v1')")) == {"AVGO": [day]}

        page.evaluate("['2026-01-05','2026-02-05','2026-03-05'].forEach(d => __pcAvwap('pc-setup', d))")
        assert loc(".pc-av-x").count() == 3                                   # the oldest made room
        for _i in range(3):
            tap(".pc-av-x >> nth=0")
        assert loc(".pc-av-x").count() == 0 and page.evaluate("localStorage.getItem('fvt_avwap_v1')") == "{}"
    _run(check, _lookup_any)
