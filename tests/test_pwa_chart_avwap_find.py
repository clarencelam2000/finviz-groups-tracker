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
        assert _ev(page, "(() => { const c = pcImageCard('pc-setup'), n = c.querySelectorAll('.pc-avf-keep, .pc-avf-btn').length; c.remove(); return n; })()") == 0
        tap(".pc-avf-btn")
        assert loc(".pc-avf").count() == 0 and loc(".pc-avf-line").count() == 0 and loc(".pc-av").count() == 1

        # Replay: only the bars up to its day, even though the later ones are loaded
        cut = {k: v[:130] for k, v in b.items()}
        js = """(b => { const c = 'pc-setup', o = { symbol: 'AVGO', replay: { d: b.d.at(-1) } }; _priceCharts[c] = b; _pcAvf[pcToolKey(c)] = { sel: null };
            const f = pcAvfSet(priceChartModel(b, 63), c, o); return [f.price, f.items.map(x => x.days.map(v => v.d).concat(x.d))]; })"""
        price, days = _ev(page, js + f"({json.dumps(cut)})")
        assert price == cut["c"][-1] and days and max(d for x in days for d in x) <= cut["d"][-1]
    _run(check, _lookup_any)
