"""ERR-RECOVER (2026-12-19): a failed data load showed the error card by wiping movers-content
(and with it gainers-list); the next Refresh then threw "Cannot set properties of null" in
setLoading and the app stayed broken until a reload."""
import pytest
from playwright.sync_api import sync_playwright

from tests.static_server import start_static_server
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.functional
def test_refresh_after_failed_load_does_not_throw():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            page = b.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404, body="no"))
            page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');")
            page.goto(server.url, wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
            page.click("#legacy-tab")
            page.click('.tab-btn[data-tab="movers"]')
            page.wait_for_timeout(1000)
            page.evaluate("window.__refresh && window.__refresh()")
            page.wait_for_timeout(1500)
            page.click('.tab-btn[data-tab="themes"]')
            page.wait_for_timeout(1000)
            assert page.locator("#gainers-list").count() == 1
            assert not [e for e in errors if "innerHTML" in e], errors
            b.close()
    finally:
        server.terminate()
