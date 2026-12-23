"""
Playwright tests for the Lookup additions of 2026-12-14:
  - "This stock" setup card (LOOKUP-SETUP): any ticker's MAs / ATR / 52W high from the
    ticker-lookup worker's GET /bars, with a Retry line when bars don't load
  - "Inside <industry>" card (LOOKUP-INSIDE): participation + member chips that look
    the tapped ticker up
  - labelled group card rows with Guide ⓘ buttons (LOOKUP-LABELS)

Reuses the stubbing harness of tests/test_pwa_lookup_signal.py.
"""

import datetime as dt
import json
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready, wait_html
from tests.static_server import start_static_server
from tests.test_pwa_lookup_signal import STRONG, WEAK, _group_csvs, _lookup_response

ROOT = Path(__file__).resolve().parent.parent


def _bars(n=260, start=50.0, step=0.5):
    closes = [start + i * step for i in range(n)]
    d = [f"20{25 + i // 336:02d}-{1 + (i // 28) % 12:02d}-{1 + i % 28:02d}" for i in range(n)]
    return {"d": d, "o": closes, "h": [c + 1 for c in closes], "l": [c - 1 for c in closes],
            "c": closes, "v": [1000] * n}


BREADTH = {"dates": ["2026-06-30", "2026-07-01"], "baskets": {
    "Semiconductors": {"n": 4, "b21": [50.0, 75.0], "b10": [40.0, 60.0]},
    "Coal": {"n": 8, "b21": [10.0, 12.5], "b10": [10.0, 12.5]},
}}
MEMBERS = {"industries": {"Semiconductors": ["NVDA", "AAPL", "AVGO", "MU"]}}
BASKET_ETFS = {"schema": 2, "sessions": 60, "baskets": {"industry": {
    "Semiconductors": {"spy_r": 0.8, "etfs": [["SOXX", 0.97, 1.1]]}}, "theme": {}}, "etfs": {}}


def _run(fn, lookup_body, bars_ok=True):
    server = start_static_server(ROOT / "docs")
    ind_snap, ind_delta = _group_csvs([("Semiconductors", 1, STRONG), ("Coal", 2, WEAK)], "industries")
    sec_snap, sec_delta = _group_csvs([("Technology", 1, STRONG), ("Energy", 2, WEAK)], "sectors")
    calls = []

    def bars_route(route):
        sym = route.request.url.split("t=")[-1]
        calls.append(sym)
        body = {"symbol": sym, "bars": _bars()} if bars_ok else {"error": "upstream_unavailable"}
        route.fulfill(body=json.dumps(body), content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"})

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
            page.route("**/picks_latest.csv",
                       lambda r: r.fulfill(body="date,list_category,ticker,Ticker\n2026-07-01,leaders,MU,MU\n",
                                           content_type="text/plain"))
            page.route("**/breadth_recent.json", lambda r: r.fulfill(body=json.dumps(BREADTH), content_type="application/json"))
            page.route("**/industry_members.json", lambda r: r.fulfill(body=json.dumps(MEMBERS), content_type="application/json"))
            page.route("**/basket_etfs.json", lambda r: r.fulfill(body=json.dumps(BASKET_ETFS), content_type="application/json"))
            page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/lookup*",
                       lambda r: r.fulfill(body=lookup_body(r.request.url), content_type="application/json"))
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


def _set_clock(page, when):
    """The page's clock starts at `when` (UTC) from its next load. CI's Playwright 1.44 has no page.clock."""
    ms = int(when.replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    page.add_init_script(f"""(() => {{ const R = Date, off = {ms} - R.now();
      window.Date = class extends R {{ constructor(...a) {{ if (a.length) super(...a); else super(R.now() + off); }} static now() {{ return R.now() + off; }} }}; }})()""")


def _lookup_any(url):
    sym = url.split("t=")[-1]
    return _lookup_response(sym, "Semiconductors", "Technology")


def _search(page, q, marker):
    page.fill("#ticker-input", q)
    page.locator("#ticker-submit").click()
    wait_html(page, "#lookup-result", marker)


@pytest.mark.functional
class TestLookupSetupAndInside:
    def test_ticker_shows_setup_inside_and_member_tap_looks_up(self):
        def check(page, calls):
            _search(page, "AVGO", "vs 50MA")
            setup = page.locator("#lookup-setup").inner_text()
            assert "This stock".upper() in setup.upper()
            assert "vs 21EMA" in setup and "vs 200MA" in setup and "52-week high" in setup
            assert "Stage 2" in setup
            assert "NaN" not in setup and "undefined" not in setup
            assert "AVGO" in calls and "SPY" in calls
            wait_html(page, "#lookup-inside", "Largest stocks")
            inside = page.locator("#lookup-inside").inner_text()
            assert "75%" in inside and "of its 4 largest stocks above the 21EMA" in inside
            assert "AVGO is #3 by market cap" in inside
            assert "in today's picks (1)" in inside          # MU
            page.locator("#lookup-inside .lookup-member[data-sym='MU']").click()
            wait_html(page, "#lookup-result", "MU is #4 by market cap")
        _run(check, _lookup_any)

    def test_bars_failure_shows_retry_not_an_error_page(self):
        def check(page, calls):
            _search(page, "AVGO", "Chart didn")
            assert page.locator("#lookup-setup .cc-src").count() == 2          # TradingView stays one tap away
            assert page.locator("#lookup-setup button", has_text="Retry").count() == 1
            assert "SIGNAL:" in page.locator("#lookup-result").inner_text()
        _run(check, _lookup_any, bars_ok=False)

    def test_group_card_labels_open_the_guide(self):
        def check(page, calls):
            _search(page, "Semiconductors", "Inside Semiconductors")
            text = page.locator("#lookup-result").inner_text()
            for label in ("Week rank", "1/3/6mo ranks", "Beat S&P", "Return above 0", "Rank by timeframe"):
                assert label in text, label
            assert "Rank floor" not in text and "Raw Perf" not in text
            page.locator("#lookup-result .guide-info").first.click()
            wait_html(page, "body", "Where this group places among all groups")
        _run(check, _lookup_any)


@pytest.mark.functional
def test_rs_strip_switches_benchmark_spy_sector_group_and_remembers():
    def check(page, calls):
        _search(page, "AVGO", "vs 50MA")
        wait_html(page, "#pc-setup .pc-rs-cap", "21EMA")
        cap = lambda: page.locator("#pc-setup .pc-rs-cap").inner_text()
        assert cap().startswith("RS vs SPY") and "its 21EMA" in cap()
        # default SPY: the button still shows, since the sector / group ETF are known
        assert page.locator("#pc-setup .pc-rs-bench").count() == 1
        assert page.locator("#pc-setup .pc-rs-ema-line").count() == 1
        # RS-BENCH-PILLS: one pill per benchmark, each at least 28 px tall, tapped directly.
        pills = page.locator("#pc-setup .pc-rs-bench-opt")
        assert pills.count() == 3
        assert all(pills.nth(i).bounding_box()["height"] >= 28 for i in range(3))
        assert page.locator('#pc-setup .pc-rs-bench-opt[data-kind="spy"]').get_attribute("aria-pressed") == "true"
        page.locator('#pc-setup .pc-rs-bench-opt[data-kind="sector"]').click()
        # Wait for the loaded caption, not just the symbol: "XLK loading…" shows before its bars land.
        wait_html(page, "#pc-setup .pc-rs-cap", "(sector)")
        assert "XLK" in cap() and "XLK" in calls
        page.locator('#pc-setup .pc-rs-bench-opt[data-kind="group"]').click()
        wait_html(page, "#pc-setup .pc-rs-cap", "(group ETF)")
        assert "SOXX" in cap() and "SOXX" in calls
        assert page.evaluate("localStorage.getItem('fvt_rs_bench_v1')") == "group"
        page.locator('#pc-setup .pc-rs-bench-opt[data-kind="spy"]').click()
        wait_html(page, "#pc-setup .pc-rs-cap", 'data-kind="spy"')
        assert cap().startswith("RS vs SPY")
        assert "NaN" not in cap() and "undefined" not in cap()
    _run(check, _lookup_any)


def test_tradingview_frame_survives_lookup_redraws():
    def check(page, _):
        page.route("**/s.tradingview.com/**", lambda r: r.fulfill(body="<p>tv</p>", content_type="text/html"))
        page.evaluate("localStorage.setItem('fvt_card_chart_src_v1','tv')")
        _search(page, "AVGO", "vs 50MA")
        page.evaluate("""() => { const f = document.querySelector('#lookup-setup iframe'); f.mark = 1; window.__loads = 0; f.addEventListener('load', () => window.__loads++); }""")
        page.wait_for_function("window.__loads === 1 || document.querySelector('#lookup-setup iframe').contentWindow")
        page.wait_for_timeout(300)
        before, was = page.evaluate("window.__loads"), page.locator("#lookup-result").inner_text()
        page.evaluate("document.querySelector('#lookup-result .lookup-pin-btn').click()")   # redraws Lookup
        page.wait_for_timeout(300)
        assert page.evaluate("document.querySelector('#lookup-setup iframe').mark") == 1
        assert page.evaluate("window.__loads") == before and page.locator("#lookup-setup iframe").count() == 1
        now = page.locator("#lookup-result").inner_text()
        assert now != was and [now.count(x) for x in ("vs 50MA", "SIGNAL:")] == [was.count(x) for x in ("vs 50MA", "SIGNAL:")]
        _search(page, "NVDA", "vs 50MA")
        assert "NVDA" in page.locator("#lookup-setup iframe").get_attribute("src")
    _run(check, _lookup_any)


def test_failed_prices_on_tradingview_say_so_with_retry():
    def check(page, _):
        page.evaluate("localStorage.setItem('fvt_card_chart_src_v1','tv')")
        _search(page, "AVGO", "Price history didn")
        assert page.locator("#lookup-setup button", has_text="Retry").count() == 1
        assert page.locator("#lookup-setup iframe").count() == 1
    _run(check, _lookup_any, bars_ok=False)


def test_group_etf_retry_draws_the_chart():
    def check(page, _):
        _search(page, "Semiconductors", "Chart didn")
        page.route("**/bars*", lambda r: r.fulfill(body=json.dumps({"bars": _bars()}), content_type="application/json",
                                                   headers={"Access-Control-Allow-Origin": "*"}))
        page.locator("#lookup-group-etf button", has_text="Retry").click()
        page.wait_for_selector("#lookup-group-etf .pc-svg", state="attached", timeout=5000)
    _run(check, _lookup_any, bars_ok=False)


def test_a_failed_load_stays_failed_when_spy_lands_later():
    """SPY landing after the stock's own failure used to start a silent refetch and stick on Loading."""
    def check(page, calls):
        # The stock's failure is held 400 ms too, or it can land before "Loading" is ever seen (failed in CI, #674).
        page.evaluate("""() => { const f = window.fetch; window.fetch = (u, o) => /bars\\?t=/.test(String(u))
            ? new Promise(ok => setTimeout(ok, /t=SPY/.test(String(u)) ? 1600 : 400)).then(() => f(u, o)) : f(u, o); }""")
        _search(page, "Semiconductors", "Loading price history")
        page.wait_for_timeout(900)
        page.evaluate("document.querySelector('#lookup-result .lookup-pin-btn').click()")      # a redraw in between
        page.wait_for_timeout(1500)
        assert "Chart didn't load" in page.locator("#lookup-group-etf").inner_text()
        assert calls.count("SOXX") == 1
    _run(check, _lookup_any, bars_ok=False)
