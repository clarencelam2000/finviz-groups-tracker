"""
Playwright tests for GROUP-ETF / PRICE-CHART / LOOKUP-THEME (2026-12-15):
  - an industry lookup shows its Closest ETF card with that ETF's price chart, and the
    pills switch ETFs; the Inside card no longer repeats the Closest ETFs chips
  - a sector lookup shows its SPDR; a group with no close ETF says so
  - a Finviz theme is searchable and gets its own card
  - the price chart range pills re-draw the chart and the choice sticks

Reuses the stubbing harness of tests/test_pwa_lookup_setup.py.
"""

import json
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready, wait_html
from tests.static_server import start_static_server
from tests.test_pwa_lookup_signal import STRONG, WEAK, _group_csvs, _lookup_response
from tests.test_pwa_lookup_setup import _bars

ROOT = Path(__file__).resolve().parent.parent

BASKET_ETFS = {"schema": 2, "sessions": 60, "market": "SPY",
               "etfs": {"SOXX": {"r1m": 1.0}, "SMH": {"r1m": 2.0}},
               "baskets": {"industry": {
                   "Semiconductors": {"spy_r": 0.8, "etfs": [["SOXX", 0.99, 1.1], ["SMH", 0.98, 1.2]]},
                   "Coal": {"spy_r": 0.4, "etfs": [["XME", 0.6, 0.7]]}},
                   "theme": {"Space Tech": {"spy_r": 0.7, "etfs": [["UFO", 0.91, 0.6]]}}}}
THEMES = {"themes": {"Space Tech": ["RKLB", "ASTS", "LUNR"]}}


def _run(fn):
    server = start_static_server(ROOT / "docs")
    ind_snap, ind_delta = _group_csvs([("Semiconductors", 1, STRONG), ("Coal", 2, WEAK)], "industries")
    sec_snap, sec_delta = _group_csvs([("Technology", 1, STRONG), ("Energy", 2, WEAK)], "sectors")
    calls = []

    def bars_route(route):
        sym = route.request.url.split("t=")[-1]
        calls.append(sym)
        route.fulfill(body=json.dumps({"symbol": sym, "bars": _bars()}), content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"})

    def side(body):
        return lambda r: r.fulfill(body=json.dumps(body), content_type="application/json")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(ignore_https_errors=True)
            ctx.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');")
            page = ctx.new_page()
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/cdn.tailwindcss.com/**",
                       lambda r: r.fulfill(body="/* tailwind stub */", content_type="application/javascript"))
            papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
            page.route("**/cdnjs.cloudflare.com/**",
                       lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
            page.route("**/industries/snapshots.csv", lambda r: r.fulfill(body=ind_snap, content_type="text/plain"))
            page.route("**/industries/deltas.csv", lambda r: r.fulfill(body=ind_delta, content_type="text/plain"))
            page.route("**/sectors/snapshots.csv", lambda r: r.fulfill(body=sec_snap, content_type="text/plain"))
            page.route("**/sectors/deltas.csv", lambda r: r.fulfill(body=sec_delta, content_type="text/plain"))
            page.route("**/basket_etfs.json", side(BASKET_ETFS))
            page.route("**/theme_members.json", side(THEMES))
            page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/lookup*",
                       lambda r: r.fulfill(body=_lookup_response(r.request.url.split("t=")[-1], "Semiconductors", "Technology"),
                                           content_type="application/json"))
            page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*", bars_route)
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded", timeout=15000)
            wait_app_ready(page)
            page.locator("[data-tab='lookup']").click()
            fn(page, calls)
            ctx.close()
            browser.close()
    finally:
        server.terminate()
        server.wait()


def _search(page, q, marker):
    page.fill("#ticker-input", q)
    page.locator("#ticker-submit").click()
    wait_html(page, "#lookup-result", marker)


@pytest.mark.functional
class TestGroupEtfLookup:
    def test_industry_lookup_shows_closest_etf_with_its_chart(self):
        def check(page, calls):
            _search(page, "Semiconductors", "slide to read days")
            card = page.locator("#lookup-group-etf").inner_text()
            assert "SOXX" in card and "r .99" in card and "vs 50MA" in card
            assert "NaN" not in card and "undefined" not in card
            assert "SOXX" in calls and "SPY" in calls
            assert page.locator("#pc-group-etf .pc-rs").count() == 1          # RS line strip
            assert page.locator("#lookup-inside .basket-etfs").count() == 0    # no duplicate chips
            page.locator(".group-etf-pick[data-sym='SMH']").click()
            wait_html(page, "#lookup-group-etf", "SMH in Lookup")
            assert "SMH" in calls
        _run(check)

    def test_range_pills_redraw_and_stick(self):
        def check(page, calls):
            _search(page, "AVGO", "slide to read days")
            assert "126 sessions" in page.locator("#pc-setup").inner_text()
            page.locator("#pc-setup .pc-range[data-range='3M']").click()
            assert "63 sessions" in page.locator("#pc-setup").inner_text()
            _search(page, "Semiconductors", "SOXX in Lookup")
            assert "63 sessions" in page.locator("#pc-group-etf").inner_text()
        _run(check)

    def test_sector_spdr_and_no_close_etf(self):
        def check(page, calls):
            _search(page, "Technology", "Select Sector SPDR")
            assert "XLK" in page.locator("#lookup-group-etf").inner_text()
            _search(page, "Coal", "No ETF moves closely")
            assert "XME r .60" in page.locator("#lookup-group-etf").inner_text()
        _run(check)

    def test_theme_is_searchable(self):
        def check(page, calls):
            page.fill("#ticker-input", "space")                      # theme names load with the tab
            wait_html(page, "#lookup-suggestions", "Space Tech")
            _search(page, "space tech", "Finviz theme")
            text = page.locator("#lookup-result").inner_text()
            assert "Space Tech" in text and "3 stocks worth $1B+" in text
            wait_html(page, "#lookup-group-etf", "UFO")
            page.locator("#lookup-inside .lookup-member[data-sym='RKLB']").click()
            wait_html(page, "#lookup-result", "This stock")
        _run(check)
