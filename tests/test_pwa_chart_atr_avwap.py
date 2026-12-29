"""CHART-ATR-READ, CHART-OR-ATR, MEASURE-AVWAP (2026-12-28): ranges in ATRs, and AVWAPs from a measured stretch's ends."""
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_chart_weekly as weekly
from tests.test_pwa_chart_day import _reply, _serve
from tests.test_pwa_chart_zoom import _ev, _open, _tools
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run


@pytest.mark.functional
def test_pure_parts():
    def check(page, _):
        _open(page)
        js = lambda s: _ev(page, s)  # noqa: E731
        o = "{h: 110, l: 106, atr: 10, done: true, from: 2}"
        assert js(f"pcOrWhere(113, {o})") == "0.30 ATR above" and js(f"pcOrWhere(105, {o})") == "0.10 ATR below"
        assert js(f"pcOrWhere(107, {o})") == "0.30 ATR to top, 0.10 ATR to bottom of"
        b = json.dumps({"d": ["a", "b", "c", "e"], "h": [9, 12, 12, 30], "l": [9, 8, 7, 1]})
        assert js(f"avwapEnds({b}, 'a', 'c')") == {"high": "b", "low": "c"}       # the first of two equal highs
        assert js(f"avwapEnds({b}, 'A', 'c')") is None                            # the stretch starts before the bars
        assert js("avwapOnBars({b: 5, d: 6}, ['a', 'b', 'c', 'e'])") == [None, 5, 5, 6]
        # the ATR before the candle, not the one it is part of
        m = "{h: [12, 20], l: [10, 10], atrIn: [null, 4]}"
        assert js(f"pcRangeAtrHtml({m}, 0)") == "" and "2.5 ATR range" in js(f"pcRangeAtrHtml({m}, 1)")
    _run(check, _lookup_any)


@pytest.mark.functional
def test_measure_draws_both_vwaps_and_keeps_one():
    def check(page, _):
        weekly._serve(page, {"ok": True}, [])
        _open(page)
        loc, tap, _legend = _tools(page)
        assert "ATR range" in loc(".pc-read").inner_text() and loc(".pc-mav-row").count() == 0
        a, b = _ev(page, "(m => [m.d[40], m.d[60]])(pcModel('pc-setup'))")
        _ev(page, "(() => { _pcSel[pcToolKey('pc-setup')] = '%s'; })()" % a)
        tap(".pc-tool-measure")
        assert loc(".pc-mav-line").count() == 0 and "slide for VWAPs" in loc(".pc-mav-row").inner_text()
        height = loc(".pc-mav-row").bounding_box()["height"]
        for _i in range(20):
            tap(".pc-nudge >> nth=1")
        assert loc(".pc-mav-line").count() == 2 and loc(".pc-mav-row").bounding_box()["height"] == height   # nothing moved
        days = loc(".pc-mav-keep").evaluate_all("x => x.map(e => e.dataset.d)")
        assert days == [b, a]                                                    # a straight rise: high last, low first
        row = loc(".pc-mav-row").bounding_box()
        assert row["x"] + row["width"] <= 390 and loc(".pc-mav-row").evaluate("e => e.scrollWidth <= e.clientWidth") and "min-h-[32px]" in loc(".pc-mav-keep >> nth=1").get_attribute("class")

        tap(".pc-mav-keep >> nth=1")                                             # + keeps the low's line
        assert json.loads(page.evaluate("localStorage.getItem('fvt_avwap_v1')")) == {"AVGO": [a]}
        assert loc(".pc-av").count() == 1 and loc(".pc-mav-line").count() == 1
        assert loc(".pc-mav-keep >> nth=1").get_attribute("aria-pressed") == "true"
        tap(".pc-mav-tog")                                                       # ⚓ hides the pair, not the kept line
        assert loc(".pc-mav-line").count() == 0 and loc(".pc-mav-keep").count() == 0 and loc(".pc-av").count() == 1
        assert "line-through" in loc(".pc-mav-tog").get_attribute("class")
        tap(".pc-mav-tog")
        tap(".pc-tool-measure")
        assert loc(".pc-mav-row").count() == 0 and loc(".pc-mav-line").count() == 0 and loc(".pc-av").count() == 1

        tap(".pc-week")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='Weekly price chart']", state="attached")
        assert "weekly ATR range" in loc(".pc-read").inner_text()
        # a week before the daily bars start: no line from a wrong day; inside their first week: fine
        ends = """(d => { const m = { wk: true, d: ['2024-12-27', d, '2026-02-06'] }; return [0, 1].map(k => pcMavLines('pc-setup', m, k, 2).map(l => l.d)); })"""
        first = _ev(page, "_priceCharts['pc-setup'].d[0]")
        old, inside = _ev(page, ends + "('%s')" % first)
        assert old == [] and inside[1] == first
        # the shared picture has no buttons to name the dashed lines, so it has no dashed lines
        tap(".pc-week")
        _ev(page, "(() => { const k = pcToolKey('pc-setup'), d = pcModel('pc-setup').d; _pcPin[k] = d[40]; _pcSel[k] = d[60]; rerenderPriceCharts(); })()")
        assert loc(".pc-mav-line").count() >= 1
        assert _ev(page, "(() => { const c = pcImageCard('pc-setup'), n = c.querySelectorAll('.pc-mav-line, .pc-mav-row').length; c.remove(); return n; })()") == 0
    _run(check, _lookup_any)


@pytest.mark.functional
def test_opening_range_label_stays_on_the_screen_early_in_the_day():
    def check(page, _):
        _open(page)
        for npre, n, side in ((30, 42, "right"), (4, 80, "left")):
            m = f"{{n: {n}, c: Array({n}).fill(108), or: {{h: 110, l: 106, atr: 10, done: true, from: {npre}}}}}"
            html = _ev(page, f"pcOrTagHtml({m}, p => 50, 160)")
            assert f'style="{side}:' in html and "0.20 to top, 0.20 to bottom" in html
    _run(check, _lookup_any)


@pytest.mark.functional
def test_opening_range_label_on_1d():
    # the 5-minute day right after the fixture's last daily bar (Wed 2025-10-08), so the daily ATR is known
    day = json.loads(json.dumps(_reply(prev=_bars()["c"][-1])).replace("2026-12-22", "2025-10-09"))

    def check(page, _):
        _serve(page, {"AVGO": day}, [])
        _open(page)
        loc, tap, _legend = _tools(page)
        tap(".pc-day")
        page.wait_for_selector("#pc-setup .pc-or-tag", state="attached")
        w, now, atr = _ev(page, "(m => [m.or.h - m.or.l, m.c.at(-1) - m.or.h, m.or.atr])(pcModel('pc-setup'))")
        where = f"{now / atr:.2f} above" if now > 0 else "to top"
        assert f"OR {w / atr:.2f} ATR" in loc(".pc-or-tag").inner_text() and where in loc(".pc-or-tag").inner_text()
        assert "the opening range" in loc(".pc-read").inner_text() and "daily ATR range" in loc(".pc-read").inner_text()
        for _i in range(9):
            tap(".pc-nudge >> nth=0")
        assert loc(".pc-or-read").count() == 0                                   # inside the first 30 minutes: not known yet
    _run(check, _lookup_any)
