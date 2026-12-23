"""CHART-WATCH-MARK (2026-12-22): a watchlist name's chart marks the day it was added."""
import json

from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_weekly import _loc
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search
from tests.test_pwa_watchlist import FAKE_TOKEN, _mock_worker


def test_star_since_line_and_switch():
    day = _bars()["d"][-10]

    def check(page, _):
        _mock_worker(page, watchlist_rows=[{"id": 1, "ticker": "AVGO", "status": "active",
                                            "created_at": day + "T15:00:00Z", "meta": json.dumps({"added_date": day})}])
        page.evaluate(f"localStorage.setItem('fv_pos_token','{FAKE_TOKEN}')")
        page.reload()
        page.wait_for_selector("#ticker-input", state="attached")
        page.locator("[data-tab='lookup']").click()
        _search(page, "AVGO", "vs 50MA")
        _loc(page, ".pc-watch-mark").wait_for(state="attached")
        assert "since" in _loc(page, ".pc-watch-since").inner_text() and "%" in _loc(page, ".pc-watch-since").inner_text()
        # Replay starts 40 sessions back, before it was on the list: no star.
        page.evaluate("__pcFull('pc-setup');__pcReplay()")
        assert _loc(page, ".pc-read", "pc-full").count() == 1 and _loc(page, ".pc-watch-mark", "pc-full").count() == 0
        page.evaluate("__pcFullClose()")
        for _i in range(9):
            _loc(page, ".pc-nudge").nth(0).dispatch_event("click")
        assert "added to watchlist" in _loc(page, ".pc-read").inner_text()
        _loc(page, ".pc-lines").dispatch_event("click")
        _loc(page, ".pc-ov-watch").dispatch_event("click")
        assert _loc(page, ".pc-watch-mark").count() == 0 and _loc(page, ".pc-watch-since").count() == 0
        _search(page, "NVDA", "vs 50MA")                                            # not watched: nothing to switch
        assert _loc(page, ".pc-ov-watch").count() == 0 and _loc(page, ".pc-watch-mark").count() == 0
    _run(check, _lookup_any)
