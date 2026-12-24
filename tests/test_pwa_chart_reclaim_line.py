"""RECLAIM-LINE (2026-12-24): which charts draw the coming-back price (docs/index.html)."""
import json

from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_weekly import _loc, _serve
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search
from tests.test_pwa_watchlist import FAKE_TOKEN, _mock_worker


def _radar(page):
    b = _bars()
    rd = {"date": b["d"][-1], "items": {"AVGO": {"ma": "e9", "n": 2, "stop": b["c"][-1] - 1, "rs": 95, "left": 3}}, "watch": {}, "first": {}}
    body = json.dumps({"schema": 8, "dates": [b["d"][-1]], "baskets": {"industry": {}, "theme": {}}, "names": {}, "reclaims": rd})
    for f in ("radar_waves", "radar_recent"):
        page.route(f"**/{f}.json", lambda r: r.fulfill(body=body, content_type="application/json"))


def _open(page, sym):
    page.locator("[data-tab='lookup']").click()
    _search(page, sym, "vs 50MA")


def test_line_is_on_the_stocks_chart_but_not_on_weekly_or_in_a_replay():
    def check(page, _):
        _radar(page)
        _serve(page, {"ok": True}, [])
        page.reload()
        _open(page, "AVGO")
        _loc(page, ".pc-reclaim").wait_for(state="attached")
        assert "Tested stop" in _loc(page, ".pc-level").first.inner_text() and "2 closes under" in _loc(page, ".pc-reclaim").inner_text()
        page.evaluate("__pcFull('pc-setup')")
        assert _loc(page, ".pc-reclaim", "pc-full").count() == 1
        page.evaluate("__pcReplay()")
        assert _loc(page, ".pc-reclaim", "pc-full").count() == 0
        page.evaluate("__pcFullClose()")
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_function("document.querySelector('#pc-setup svg[aria-label^=Weekly]')")
        assert _loc(page, ".pc-reclaim").count() == 0
        _loc(page, ".pc-week").dispatch_event("click")
        _open(page, "NVDA")
        assert _loc(page, ".pc-reclaim").count() == 0
    _run(check, _lookup_any)


def test_no_line_on_a_stock_you_hold():
    def check(page, _):
        _radar(page)
        _mock_worker(page)
        page.route("**/positions**", lambda r: r.fulfill(content_type="application/json", body=json.dumps({"positions": [
            {"trade_id": "1", "ticker": "AVGO", "state": "open", "entry_price": 100, "initial_stop": 95, "initial_qty": 10, "entry_date": "2025-10-01"}]})))
        page.evaluate(f"localStorage.setItem('fv_pos_token','{FAKE_TOKEN}')")
        page.reload()
        page.locator("[data-tab='positions']").click()
        page.locator("text=AVGO").first.wait_for(state="attached")
        _open(page, "AVGO")
        page.wait_for_timeout(500)
        assert _loc(page, ".pc-read").count() == 1 and _loc(page, ".pc-reclaim").count() == 0
    _run(check, _lookup_any)
