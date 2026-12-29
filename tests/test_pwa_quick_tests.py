"""QUICK-TESTS (2026-12-29): the ⚡ panel on a daily chart: open, pick a trigger, change stop and years, and where it is absent."""
import json
import math
from datetime import date, timedelta

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_zoom import _ev, _open, _tools
from tests.test_pwa_lookup_setup import _lookup_any, _run

_FILE = {"schema": 1, "years": {y: {"from": "2025-01-02", "to": "2025-12-30", "stocks": 1800, "day": {"any": [100, 14, -9, 0, 5], "c50": [50, 10, 5, 0, 9]},
                                    "pdl": {"any": [100, 14, 7, 0, 5], "c50": [50, 10, -5, 0, 9]}} for y in ("1", "5")}}



def _bars(n=260):
    # a rising wave: crosses its averages every ~40 sessions
    c = [100 + i * 0.1 + 12 * math.sin(i / 7) for i in range(n)]
    d = [(date(2026, 12, 23) - timedelta(days=n - 1 - i)).isoformat() for i in range(n)]
    return {"d": d, "o": c, "h": [v + 1 for v in c], "l": [v - 1 for v in c], "c": c, "v": [1e6] * n}


@pytest.mark.functional
def test_open_pick_and_switch():
    def check(page, _):
        _open(page)
        loc, tap, _legend = _tools(page)
        _ev(page, "(() => { ['AVGO', 'SPY'].forEach(t => { _deepCache[t] = { status: 'none', p: Promise.resolve() }; }); _priceCharts['pc-setup'] = %s; state.quickTests = %s; rerenderPriceCharts(); })()" % (json.dumps(_bars()), json.dumps(_FILE)))
        width = page.evaluate("document.documentElement.scrollWidth")
        assert loc(".pc-qt").count() == 0
        tap(".pc-qt-btn")
        text = loc(".pc-qt").inner_text()
        assert loc(".pc-qt-row").count() == 10 and "NaN" not in text and "undefined" not in text
        assert "all stocks -0.09R" in loc(".pc-qt-any").inner_text() and "all stocks +0.10R" in loc(".pc-qt-row[data-k=c50]").inner_text()
        k = _ev(page, "(() => { const q = pcQtSet(pcModel('pc-setup'), 'pc-setup', _priceChartOpts['pc-setup']); return Object.keys(q.trades).filter(k => k !== 'any').sort((a, b) => q.trades[b].length - q.trades[a].length)[0]; })()")
        n = _ev(page, f"pcQtSet(pcModel('pc-setup'), 'pc-setup', _priceChartOpts['pc-setup']).trades['{k}'].filter(Boolean).length")
        assert n > 0
        tap(f".pc-qt-row[data-k={k}]")
        assert loc(f".pc-qt-row[data-k={k}]").get_attribute("aria-pressed") == "true" and 0 < loc(".pc-qt-dot").count() <= n
        tap(".pc-qt-set[data-v=pdl]")
        assert "all stocks +0.07R" in loc(".pc-qt-any").inner_text() and "prior day's low" in loc(".pc-qt-note").inner_text()
        assert json.loads(page.evaluate("localStorage.getItem('fvt_quick_tests_v1')")) == {"stop": "pdl", "yrs": 1}
        tap(".pc-qt-set[data-v='5']")
        assert loc(".pc-qt-set[data-v='5']").get_attribute("aria-pressed") == "true"
        assert page.evaluate("document.documentElement.scrollWidth") == width
        # one year of bars: the 200MA row says from when it counts, never a bare "no trades"
        assert "(since" in loc(".pc-qt-row[data-k=s50_200]").inner_text()
        # without the all-stocks file the stock's own rows still show
        _ev(page, "(() => { state.quickTests = null; rerenderPriceCharts(); })()")
        assert "not loaded" in loc(".pc-qt-any").inner_text() and loc(".pc-qt-row").count() == 10
        tap(".pc-qt-btn")
        assert loc(".pc-qt").count() == 0 and loc(".pc-qt-dot").count() == 0
    _run(check, _lookup_any)


@pytest.mark.functional
def test_absent_in_replay_and_an_unfinished_day_is_left_out():
    def check(page, _):
        _open(page)
        assert _ev(page, "pcQtSet(pcModel('pc-setup'), 'pc-setup', { symbol: 'AVGO', replay: { d: 'x' } })") is None
        assert _ev(page, "pcQtSet({ ...pcModel('pc-setup'), wk: true }, 'pc-setup', { symbol: 'AVGO' })") is None
        got = []
        for still in (True, False):
            _ev(page, f"(barsLastIsOpen = () => {json.dumps(still)}, 0)")
            got.append(_ev(page, "qtFor({ ..._barsCache.AVGO.bars }, null).c.length - _barsCache.AVGO.bars.c.length"))
        assert got == [-1, 0]
    _run(check, _lookup_any)
