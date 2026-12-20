"""
Playwright tests for POS-UNDO: the "Logged TICKER · Undo" toast after logging a trade.
Same route-stubbing/sign-in pattern as tests/test_pwa_manual_entry.py (reused helpers).

Covered:
  1. Manual form log -> toast visible -> Undo -> POST /positions/<id>/void hit -> "Undone".
  2. A 409 from /void shows the server's reason and the toast does not claim success.
  3. No toast when the create response carries no trade_id.
"""
import json

import pytest
from playwright.sync_api import sync_playwright

from tests import test_pwa_manual_entry as me
from tests.pw_waits import wait_until


@pytest.fixture(scope="module")
def server():
    srv = me._launch_server()
    me.PORT = srv.port
    yield srv
    srv.terminate()
    srv.wait()


def _setup(page, create_body, void_status=200, void_body=None):
    voids = []
    me._base_routes(page)
    me._mock_ticker_lookup(page)
    me._mock_worker(page)
    # Registered last = wins: our own /positions handler.
    def handle(route, request):
        if request.method == "POST" and request.url.endswith("/void"):
            voids.append(request.url)
            route.fulfill(status=void_status,
                          body=json.dumps(void_body or {"position": {"state": "voided"}}),
                          content_type="application/json")
        elif request.method == "POST":
            route.fulfill(status=201, body=json.dumps(create_body), content_type="application/json")
        else:
            route.fulfill(status=200, body=json.dumps({"positions": []}), content_type="application/json")
    # A URL predicate, not a glob: pinned Playwright 1.44's "**/positions**" doesn't match
    # ".../positions/<id>/void" (CI only; newer local Playwright does).
    page.route(lambda url: "/positions" in url and "workers.dev" in url, lambda r: handle(r, r.request))
    return voids


def _log_trade(page):
    me._boot(page, signed_in=True)
    me._open_form(page)
    me._fill_price_stop_risk(page, ticker="AAPL", entry="100", stop="95", risk="100")
    page.click("text=I took it →")
    page.wait_for_selector("text=Confirm — log it")
    page.click("text=Confirm — log it")


def test_undo_voids_and_clears_toast(server):
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        voids = _setup(page, {"position": {"trade_id": "t-123", "ticker": "AAPL"}})
        _log_trade(page)
        page.wait_for_selector("#pos-undo-toast")
        assert "Logged AAPL" in page.inner_text("#pos-undo-toast")
        logs = []
        page.on("console", lambda m: logs.append(m.text))
        page.on("pageerror", lambda e: logs.append("ERR " + str(e)))
        page.click("#pos-undo-btn")
        wait_until(page, lambda: len(voids) == 1)
        assert voids, (page.evaluate("(document.getElementById('pos-undo-toast')||{}).outerHTML"), logs)
        assert voids[0].endswith("/positions/t-123/void")
        page.wait_for_function("document.getElementById('pos-undo-toast') && document.getElementById('pos-undo-toast').textContent.includes('Undone')")
        assert page.query_selector("#pos-undo-btn") is None
        b.close()


def test_void_conflict_shows_server_reason(server):
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        _setup(page, {"position": {"trade_id": "t-9"}}, void_status=409,
               void_body={"error": "cannot void: the daily engine has already processed this position"})
        _log_trade(page)
        page.wait_for_selector("#pos-undo-btn")
        page.click("#pos-undo-btn")
        page.wait_for_function("document.getElementById('pos-undo-toast').textContent.includes('already processed')")
        assert "Undone" not in page.inner_text("#pos-undo-toast")
        b.close()


def test_no_toast_without_trade_id(server):
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        _setup(page, {"position": {"id": "p1"}})
        _log_trade(page)
        page.wait_for_timeout(500)
        assert page.query_selector("#pos-undo-toast") is None
        b.close()


def test_double_tap_undo_sends_one_void(server):
    # A second tap while the first void is in flight used to send a second void, whose 409
    # replaced "Undone" with an error although the undo had worked.
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        voids = _setup(page, {"position": {"trade_id": "t-123", "ticker": "AAPL"}})
        _log_trade(page)
        page.wait_for_selector("#pos-undo-btn")
        page.evaluate("posUndoLog('t-123'); posUndoLog('t-123')")
        page.wait_for_function("document.getElementById('pos-undo-toast') && document.getElementById('pos-undo-toast').textContent.includes('Undone')")
        page.wait_for_timeout(300)
        assert len(voids) == 1
        b.close()


def test_undo_after_watch_graduation_adds_the_watch_back(server):
    # "I took it →" on a watch card deletes the watch entry on log; Undo adds it back.
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        _setup(page, {"position": {"trade_id": "t-7", "ticker": "AAPL"}})
        posts, deletes = [], []
        entry = {"id": 42, "ticker": "AAPL", "level_type": "above", "level_value": 101.5, "status": "active"}

        def handle_watch(route):
            req = route.request
            if req.method == "POST":
                posts.append(json.loads(req.post_data or "{}"))
                route.fulfill(status=201, body=json.dumps({"entry": entry}), content_type="application/json")
            elif req.method == "DELETE":
                deletes.append(req.url)
                route.fulfill(status=200, body="{}", content_type="application/json")
            else:
                route.fulfill(status=200, body=json.dumps({"watchlist": [entry]}), content_type="application/json")
        # URL predicate: pinned Playwright 1.44's glob misses ".../watchlist/42" (see _setup).
        page.route(lambda url: "/watchlist" in url and "workers.dev" in url, handle_watch)
        me._boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        page.wait_for_timeout(800)
        page.evaluate("watchGraduate(42, 'AAPL')")
        page.wait_for_selector("#manual-entry")
        me._wait_positions_settled(page)
        page.fill("#manual-entry", "100")
        page.fill("#manual-stopprice", "95")
        page.fill("#manual-risk", "100")
        page.click("text=I took it →")
        page.wait_for_selector("text=Confirm — log it")
        page.click("text=Confirm — log it")
        page.wait_for_selector("#pos-undo-btn")
        assert len(deletes) == 1
        page.click("#pos-undo-btn")
        wait_until(page, lambda: len(posts) == 1)
        assert posts[0] == {"ticker": "AAPL", "level_type": "above", "level_value": 101.5}
        b.close()
