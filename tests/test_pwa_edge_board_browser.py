"""EDGE-BOARD (2026-12-25) in a browser: Today's Live edges section from a stubbed edge_board.json, a list opened to its rows,
and a tap that opens the stock in Lookup. Same page setup as tests/test_pwa_leader_health_browser.py."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server
from tests.test_pwa_edge_board import BOARD

ROOT = Path(__file__).resolve().parent.parent


def test_section_on_today_and_a_tap_opens_the_lookup_card():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            page = b.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
            papa = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
            page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papa, content_type="application/javascript"))
            for f in ("snapshots.csv", "deltas.csv"):
                page.route(f"**/{f}", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            body = json.dumps(BOARD)
            page.route("**/edge_board.json", lambda r: r.fulfill(body=body, content_type="application/json"))
            page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='today']")
            page.wait_for_selector("#today-edges .eb-group")
            assert page.locator("#today-edges .eb-group").count() == 7
            page.click("#today-edges .eb-more[data-edge='em']")
            page.wait_for_selector("#today-edges .eb-more[data-edge='em'][aria-expanded='true']")
            assert page.locator("#today-edges .eb-group[data-edge='em'] .eb-name").count() == 8
            page.click("#today-edges .eb-name[data-sym='EM7']")
            page.wait_for_selector("#tab-lookup:not(.hidden)")
            assert page.input_value("#ticker-input") == "EM7"
            assert errors == []
            b.close()
    finally:
        server.terminate()
