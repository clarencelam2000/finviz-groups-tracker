"""GROWTH-LIST (2026-12-25) in a browser: Today's Sales growers from a stubbed growth_list.json, Show all, and a tap to the stock's Lookup.
Same page setup as tests/test_pwa_edge_board_browser.py."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server
from tests.test_pwa_growth_list import LIST

ROOT = Path(__file__).resolve().parent.parent


def test_card_on_today_show_all_and_a_tap():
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
            page.route("**/growth_list.json", lambda r: r.fulfill(body=json.dumps(LIST), content_type="application/json"))
            page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='today']")
            page.wait_for_selector("#today-growth .gr-name")
            assert page.locator("#today-growth .gr-name").count() == 16
            page.click("#today-growth .gr-more")
            page.wait_for_selector("#today-growth .gr-more[aria-expanded='true']")
            assert page.locator("#today-growth .gr-name").count() == 21
            page.click("#today-growth .gr-name[data-sym='ST3']")
            page.wait_for_selector("#tab-lookup:not(.hidden)")
            assert page.input_value("#ticker-input") == "ST3"
            assert errors == []
            b.close()
    finally:
        server.terminate()
