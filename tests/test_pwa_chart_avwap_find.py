"""AVWAP-FINDER (2026-12-28): the anchored VWAPs a chart offers, and drawing, picking and keeping them."""
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_zoom import _ev, _open, _tools
from tests.test_pwa_lookup_setup import _lookup_any, _run


def _path(closes):
    """Daily bars 1 point either side of the closes, dates in order."""
    return {"d": [f"20{24 + i // 336:02d}-{1 + (i // 28) % 12:02d}-{1 + i % 28:02d}" for i in range(len(closes))], "o": closes,
            "h": [c + 1 for c in closes], "l": [c - 1 for c in closes], "c": closes, "v": [1000] * len(closes)}


# up to 160 at bar 60, down to 100 at bar 90, sideways waves under the high, never over it
_WAVE = [100 + i for i in range(61)] + [160 - 2 * i for i in range(1, 31)] + [100 + 10 * abs((i % 20) - 10) / 5 for i in range(1, 121)]


@pytest.mark.functional
def test_visits_hold_break_and_forgive():
    def check(page, _):
        _open(page)

        def visits(closes, wick=0.0):
            b = {"c": closes, "h": [c + wick for c in closes], "l": [c - wick for c in closes]}
            return _ev(page, f"avwapVisits({json.dumps(b)}, Array({len(closes)}).fill(1), Array({len(closes)}).fill(100), 0)")
        assert visits([103, 100.1, 102]) == [{"i": 1, "side": 1, "held": True}]                        # tagged, closed 1 ATR off again
        assert visits([97, 99.9, 98]) == [{"i": 1, "side": -1, "held": True}]                          # the same from below
        assert visits([103, 99.8, 99.7, 101.5]) == [{"i": 1, "side": 1, "held": True}]                 # two closes past it are forgiven
        assert visits([103, 99.8, 99.7, 99.6, 101.5])[0] == {"i": 1, "side": 1, "held": False}         # three are not
        assert visits([103, 98.5]) == [{"i": 1, "side": 1, "held": False}]                             # one far past it is not
        assert visits([103, 101, 103]) == [] and visits([103, 101, 103], wick=0.8) == [{"i": 1, "side": 1, "held": True}]   # near enough by its low
        assert visits([103, 100.1]) == []                                                             # still being decided
    _run(check, _lookup_any)


@pytest.mark.functional
def test_base_high_standing_first_else_the_last_one_cleared():
    def check(page, _):
        _open(page)
        b = _path(_WAVE)
        x = _ev(page, f"avwapFind({json.dumps(b)}).map(r => [r.slot, r.kind, r.d, r.end, r.now])")
        assert x[0][:4] == ["high", "high", b["d"][60], None]
        assert x[1][:2] == ["low", "low"] and b["l"][b["d"].index(x[1][2])] == min(b["l"][61:])
        assert len(x) <= 4 and all(r[4] > 0 for r in x)
        up = _path(_WAVE + [120 + 3 * i for i in range(1, 20)])                                        # now it closes over 161
        y = _ev(page, f"avwapFind({json.dumps(up)})[0]")
        assert y["d"] == up["d"][60] and up["c"][up["d"].index(y["end"])] > 161 and y["stood"] >= 40
        # a later, higher high closed over the same day is the base high
        tie = _path([100 + i for i in range(51)] + [140] * 9 + [148] + [130] * 60 + [170] * 8)
        tie["h"][60] = 160
        z = _ev(page, f"(b => { '{' } const x = avwapBaseHigh(b, avwapSwings(b)); return [x.i, x.end]; { '}' })({json.dumps(tie)})")
        assert z == [60, 121]
        assert _ev(page, f"avwapFind({json.dumps(_path(_WAVE[:50]))})") == []                          # too little history
    _run(check, _lookup_any)


@pytest.mark.functional
def test_open_pick_keep_and_replay_sees_no_later_prices():
    def check(page, _):
        _open(page)
        loc, tap, _legend = _tools(page)
        b = _path(_WAVE + _WAVE[91:140])
        _ev(page, "(() => { _deepCache.AVGO = { status: 'none', p: Promise.resolve() }; _priceCharts['pc-setup'] = %s; rerenderPriceCharts(); })()" % json.dumps(b))
        assert loc(".pc-avf").count() == 0
        tap(".pc-avf-btn")
        assert loc(".pc-avf-row").count() >= 2 and "Base high" in loc(".pc-avf-row >> nth=0").inner_text()
        assert loc(".pc-avf-line").count() == loc(".pc-avf-row").count() and loc(".pc-avf-pick >> nth=0").get_attribute("aria-pressed") == "true"
        tap(".pc-avf-pick >> nth=1")
        assert loc(".pc-avf-pick >> nth=1").get_attribute("aria-pressed") == "true"
        day = loc(".pc-avf-keep >> nth=0").get_attribute("data-d")
        tap(".pc-avf-keep >> nth=0")
        assert json.loads(page.evaluate("localStorage.getItem('fvt_avwap_v1')")) == {"AVGO": [day]}
        assert loc(".pc-av").count() == 1 and loc(".pc-avf-keep >> nth=0").get_attribute("aria-pressed") == "true"
        assert loc(".pc-avf-line").count() == loc(".pc-avf-row").count() - 1                           # kept: drawn once, as yours
        colour = _ev(page, "pcModel('pc-setup').av[0].cls")
        assert colour in loc(".pc-avf-row >> nth=0").inner_html()                                      # the row takes the kept line's colour
        # the picture: the picked line with its row, no buttons, no unnamed lines
        assert _ev(page, "(() => { const c = pcImageCard('pc-setup'), n = s => c.querySelectorAll(s).length, r = [n('.pc-avf-keep, .pc-avf-btn, .pc-avf-note'), n('.pc-avf-line'), n('.pc-avf-pick')]; c.remove(); return r; })()") == [0, 1, 1]
        page.evaluate("['2024-05-06', '2024-05-07'].forEach(d => __pcAvwap('pc-setup', d))")
        assert "3 kept: + replaces ⚓" in loc(".pc-avf-note").inner_text()
        page.evaluate("__pcFull('pc-setup')")                                                          # full screen keeps it open, and hands it back
        assert page.locator("#pc-full .pc-avf-row").count() >= 2
        page.locator("#pc-full .pc-avf-btn").dispatch_event("click")
        page.evaluate("__pcFullClose()")
        assert loc(".pc-avf").count() == 0
        tap(".pc-avf-btn")
        tap(".pc-avf-btn")
        assert loc(".pc-avf").count() == 0 and loc(".pc-avf-line").count() == 0 and loc(".pc-av").count() >= 1

        # Replay: only the bars up to its day, even though the later ones are loaded
        cut = {k: v[:130] for k, v in b.items()}
        js = """(b => { const c = 'pc-setup', o = { symbol: 'AVGO', replay: { d: b.d.at(-1) } }; _priceCharts[c] = b; _pcAvf[pcToolKey(c)] = { sel: null };
            const f = pcAvfSet(priceChartModel(b, 63), c, o); return [f.items.map(x => x.days.map(v => v.d).concat(x.d))][0]; })"""
        days = _ev(page, js + f"({json.dumps(cut)})")
        assert days and max(d for x in days for d in x) <= cut["d"][-1]
    _run(check, _lookup_any)


@pytest.mark.functional
def test_older_prices_loading_failing_and_an_old_kept_line():
    def check(page, _):
        _open(page)
        loc, tap, _legend = _tools(page)
        b = _path(_WAVE + _WAVE[91:140])
        old, now = {k: v[:140] for k, v in b.items()}, {k: v[120:] for k, v in b.items()}
        # a load someone else started: the panel must not stay on "loading"
        _ev(page, """(() => { _priceCharts['pc-setup'] = %s; const e = _deepCache.AVGO = { status: 'loading' };
            e.p = new Promise(r => { window.__land = () => { Object.assign(e, { status: 'ok', bars: %s, at: Date.now() }); r(); }; }); rerenderPriceCharts(); })()""" % (json.dumps(now), json.dumps(old)))
        tap(".pc-avf-btn")
        assert "Loading older prices" in loc(".pc-avf").inner_text()
        page.evaluate("__land()")
        page.wait_for_function("document.querySelectorAll('#pc-setup .pc-avf-row').length > 1")
        assert loc(".pc-avf-keep >> nth=0").get_attribute("data-d") == b["d"][60]                      # the base high is in the older part
        tap(".pc-avf-keep >> nth=0")
        assert loc(".pc-av").count() == 1 and "before these bars" not in loc(".pc-legend").inner_text()
        # a failed load says so instead of passing one year off as everything
        long = _path(_WAVE + _WAVE[91:] + _WAVE[91:140])
        _ev(page, "(() => { _priceCharts['pc-setup'] = %s; _deepCache.AVGO = { status: 'none', p: Promise.resolve() }; rerenderPriceCharts(); })()" % json.dumps(long))
        assert len(long["d"]) >= 240 and "didn't load" in loc(".pc-avf-note").inner_text()
        assert _ev(page, "[pcAvfOff([null, 5, 6], 1, 4), pcAvfOff([5, 6], 7, 9), pcAvfOff([5, 6], 6, 9)]") == ["↑ above this view", "↓ below this view", ""]
        # a bar still trading has no close yet: a visit it would settle isn't counted until the day is over
        live = {**long, "d": long["d"][:-1] + ["2026-12-29"]}
        for still in (True, False):
            _ev(page, f"(barsLastIsOpen = () => {json.dumps(still)}, 0)")
            n = _ev(page, """(b => { _pcAvf[pcToolKey('pc-setup')] = { sel: null }; _priceCharts['pc-setup'] = b;
                pcAvfSet(priceChartModel(b, 63), 'pc-setup', { symbol: 'AVGO', replay: { d: 'x' } }); return _pcAvfMemo.get(b).b.d.length; })(%s)""" % json.dumps(live))
            assert n == len(live["d"]) - still
    _run(check, _lookup_any)
