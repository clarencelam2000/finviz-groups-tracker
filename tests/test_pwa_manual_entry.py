"""
Playwright functional tests for the WS5 §8a "log a position on any ticker" manual-entry
form (Positions tab) + the Lookup -> Positions redirect.

Rendered by manualEntryHtml()/manualFormHtml()/manualConfirmHtml() in docs/index.html,
reached either by the Positions tab's "+ Log a position manually" expander or by tapping
"Open a position on {SYM} ->" on a ticker's Lookup result. The finviz-positions worker is
never hit for real — every finviz-positions.* call is intercepted and fulfilled with a
canned response, same pattern as tests/test_pwa_positions.py.

Covered:
  1. Signed out: Positions tab shows no manual-entry expander.
  2. Signed in: expander is present, collapsed by default.
  3. Open form, fill ticker/entry/stop(price), Risk $ sizing -> confirm -> POST body has
     entry_price/initial_stop/qty/stop_basis:'manual'/meta.source:'manual'.
  4. Shares sizing mode derives qty directly (no risk input needed to compute qty).
  5. %-stop mode computes the stop price from entry * (1 - pct/100).
  6. Backdate + earnings-days optional fields appear in the payload (entry_date,
     days_to_earnings) when filled, and are omitted/null when left blank.
  7. Lookup tab's "Open a position on {SYM} ->" prefills the Positions-tab form and
     switches tabs.

Run with Playwright installed:
    python3 -m playwright install chromium
    python3 -m pytest tests/test_pwa_manual_entry.py -v
"""

import json
from pathlib import Path

import pytest
from tests.pw_waits import wait_app_ready, wait_html, wait_until
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
PORT = None  # set by the `server` fixture to a free port (tests/static_server.py)

FAKE_TOKEN = "fake-pos-token-abc123"


def _launch_server():
    return start_static_server(ROOT / "docs")


def _base_routes(page):
    """Stub CDNs + CSVs (same convention as test_pwa_positions.py's _base_routes). Route
    glob form per knowledge/investigations/playwright-cloud-session-testing.md
    ("**/filename.ext")."""
    # POS-FACTS: Positions lazy-loads radar_recent.json; answer at once so no late re-render
    # lands mid page.fill().
    page.route("**/radar_recent.json", lambda r: r.fulfill(status=404, body=""))
    page.route("**/theme_members.json", lambda r: r.fulfill(status=404, body=""))  # POS-SNAPSHOT prefetch
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    page.route("**/cdn.tailwindcss.com/**",
               lambda r: r.fulfill(body="/* tailwind stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**",
               lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    page.route("**/sessions/morning_latest.csv", lambda r: r.fulfill(status=404))
    # Stub the pre-close read too: freshestSessionView() shows whichever session file has the
    # newer collected_at, so an unstubbed live pre_close_latest.csv would replace the fixture.
    page.route("**/sessions/pre_close_latest.csv",
               lambda r: r.fulfill(body="date,session,collected_at,ticker,group,list_category,trigger,stop,atr,price,open,high,low,change,status,atr_from_lod\n", content_type="text/plain"))
    page.route("**/picks_latest.csv",
               lambda r: r.fulfill(body="date,list_category,Ticker\n", content_type="text/plain"))
    page.route("**/snapshots.csv",
               lambda r: r.fulfill(body="date,collected_at,group_type,name,stocks,market_cap,pe,fwd_pe,perf_day,perf_week,perf_month,perf_quarter,perf_half,perf_year,perf_ytd,avg_volume,rel_volume,change\n", content_type="text/plain"))
    page.route("**/deltas.csv",
               lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/fetch_log.csv", lambda r: r.fulfill(body="", content_type="text/plain"))
    page.route("**/releases.json",
               lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
    page.route("**/finviz_sector_industry_map.json",
               lambda r: r.fulfill(body='{"sectors":{}}', content_type="application/json"))


def _mock_worker(page, login_ok=True, positions_rows=None, capture=None):
    """Intercept every finviz-positions.* call. `capture` (if given) is a list that POST
    /positions bodies get appended to, so tests can assert on the exact payload sent."""
    if positions_rows is None:
        positions_rows = []

    def handle_login(route):
        if login_ok:
            route.fulfill(status=200, body=json.dumps({"token": FAKE_TOKEN}),
                          content_type="application/json")
        else:
            route.fulfill(status=401, body=json.dumps({"error": "invalid passphrase"}),
                          content_type="application/json")

    hits = page._fv_worker_hits = {"positions": 0, "preclose": 0, "watchlist": 0}

    def handle_positions(route, request):
        if request.method == "GET":
            hits["preclose" if "/positions/preclose" in request.url else "positions"] += 1
        if request.method == "POST":
            if capture is not None:
                capture.append(json.loads(request.post_data or "{}"))
            route.fulfill(status=201, body=json.dumps({"position": {"id": "p1"}}),
                          content_type="application/json")
        else:  # GET
            route.fulfill(status=200, body=json.dumps({"positions": positions_rows}),
                          content_type="application/json")

    # Path-based globs (not host-based) — see test_pwa_positions.py's comment for why.
    # loadAndRender() -> loadWatchlist() runs at boot when signed in; stub it so the test never
    # reaches the live finviz-positions worker (#509). Registered first: a later, more specific
    # route (a test's own /watchlist stub) wins.
    def handle_watchlist(route):
        hits["watchlist"] += 1
        route.fulfill(status=200, body=json.dumps({"watchlist": []}),
                      content_type="application/json")

    page.route("**/watchlist*", handle_watchlist)
    page.route("**/auth/login", handle_login)
    page.route("**/positions**", lambda r: handle_positions(r, r.request))


def _mock_ticker_lookup(page, body=None):
    """Stub the finviz-ticker-lookup worker's /lookup endpoint used by both the ticker
    resolve line (debounced, inside the manual form) and the Lookup tab itself."""
    if body is None:
        body = json.dumps({
            "symbol": "AAPL", "company_name": "Apple Inc.", "exchange": "NASDAQ",
            "market_cap_b": 3000, "finviz_industry": "Consumer Electronics",
            "finviz_sector": "Technology", "industry_confidence": 0.95,
            "image": None, "etf_kind": None,
        })
    page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/lookup*",
               lambda r: r.fulfill(body=body, content_type="application/json"))


def _boot(page, signed_in=False):
    page.add_init_script(
        "try { localStorage.clear(); localStorage.setItem('fvt_intro_seen_v3','true');"
        + (f" localStorage.setItem('fv_pos_token','{FAKE_TOKEN}');" if signed_in else "")
        + " } catch(e){}"
    )
    page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
    wait_app_ready(page)


@pytest.fixture(scope="module")
def server():
    global PORT
    proc = _launch_server()
    PORT = proc.port
    yield proc
    proc.terminate()
    proc.wait()


# The Positions tab re-renders when each background load lands (positions, pre-close read,
# watchlist). A re-render in the middle of a later click or fill can drop it, which made
# test_shares_sizing_derives_risk flake in CI once the fixed sleeps went (PR #524's run).
# So before driving the form: wait until the mocked worker has served the positions list,
# the pre-close read and the watchlist (counted in _mock_worker), then for the tab's HTML to
# stop changing (3 identical reads 100 ms apart). `state` is not reachable from the page.
def _wait_positions_settled(page, timeout=10000):
    hits = getattr(page, "_fv_worker_hits", None)
    waited = 0
    while hits and min(hits.values()) < 1 and waited < timeout:
        page.wait_for_timeout(25)
        waited += 25
    page.wait_for_function(
        "() => { const e = document.querySelector('#positions-content');"
        " return !!e && !e.innerHTML.includes('Loading positions'); }", timeout=timeout)
    last, same, waited = None, 0, 0
    while same < 3 and waited < timeout:
        html = page.inner_html("#positions-content")
        same = same + 1 if html == last else 0
        last = html
        page.wait_for_timeout(100)
        waited += 100


def _open_form(page):
    page.click("[data-tab='positions']")
    _wait_positions_settled(page)
    page.locator("button.pos-log-btn").first.dispatch_event("click")
    page.wait_for_selector("#manual-ticker")


def _fill_price_stop_risk(page, ticker="NVDA", entry="120", stop="110", risk="500"):
    page.fill("#manual-ticker", ticker)
    page.fill("#manual-entry", entry)
    page.fill("#manual-stopprice", stop)
    page.fill("#manual-risk", risk)


def test_signed_out_no_manual_form(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=False)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Track your positions")
        html = page.inner_html("#positions-content")
        assert "pos-log-btn" not in html
        browser.close()


def test_signed_in_expander_present_and_collapsed(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "＋ Log a trade")
        html = page.inner_html("#positions-content")
        assert "＋ Log a trade" in html  # POS-CLEAN-2: header is the one entry point
        assert "manual-ticker" not in html  # form itself not yet mounted
        browser.close()


def test_manual_entry_risk_sizing_posts_correct_payload(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)
        _open_form(page)

        _fill_price_stop_risk(page, ticker="nvda", entry="120", stop="110", risk="500")
        # riskShare = 10, qty = floor(500/10) = 50
        page.wait_for_function(
            "() => document.querySelector('#manual-position').innerText.includes('50 sh')")
        readout = page.inner_text("#manual-position")
        assert "50 sh" in readout

        page.click("text=I took it →")
        wait_html(page, "#positions-content", "Log NVDA")
        html = page.inner_html("#positions-content")
        assert "Log NVDA" in html
        assert "entry $120.00" in html
        assert "stop $110.00" in html
        assert "(Manual)" in html
        assert "50 sh" in html

        page.click("text=Confirm — log it")
        wait_until(page, lambda: len(capture) >= 1)
        wait_html(page, "#positions-content", "＋ Log a trade")
        # negative check: a duplicate POST would land shortly after the first
        page.wait_for_timeout(300)

        assert len(capture) == 1, "expected exactly one POST /positions"
        payload = capture[0]
        assert payload["ticker"] == "NVDA"
        assert payload["entry_price"] == pytest.approx(120.0)
        assert payload["initial_stop"] == pytest.approx(110.0)
        assert payload["qty"] == 50
        assert payload["stop_basis"] == "manual"
        assert payload["meta"]["source"] == "manual"
        # POS-SNAPSHOT: the log carries what the app knew at that moment. Test stubs serve no
        # radar/themes data, so those are listed as missing rather than guessed.
        snap = payload["meta"]["snapshot"]
        assert snap["v"] == 1 and snap["taken_at"]
        assert "radar" in snap["missing"]

        # Confirmed POST resets the form back to the collapsed expander.
        html = page.inner_html("#positions-content")
        assert "＋ Log a trade" in html  # POS-CLEAN-2: header is the one entry point
        browser.close()


def test_shares_sizing_derives_risk(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)
        _open_form(page)

        page.fill("#manual-ticker", "MSFT")
        page.fill("#manual-entry", "400")
        page.fill("#manual-stopprice", "380")
        page.locator("button[onclick=\"manualSetSizeMode('shares')\"]").dispatch_event("click")
        page.wait_for_selector("#manual-qty")
        page.fill("#manual-qty", "25")

        # riskShare=20, qty=25 -> total risk = 500
        page.click("text=I took it →")
        wait_html(page, "#positions-content", "risk $500")
        html = page.inner_html("#positions-content")
        assert "25 sh" in html
        assert "risk $500" in html

        page.click("text=Confirm — log it")
        wait_until(page, lambda: len(capture) >= 1)
        # negative check: a duplicate POST would land shortly after the first
        page.wait_for_timeout(300)
        assert len(capture) == 1
        payload = capture[0]
        assert payload["ticker"] == "MSFT"
        assert payload["qty"] == 25
        assert payload["initial_stop"] == pytest.approx(380.0)
        browser.close()


def test_pct_stop_mode_computes_stop_price(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)
        _open_form(page)

        page.fill("#manual-ticker", "AMD")
        page.fill("#manual-entry", "200")
        page.locator("button[onclick=\"manualSetStopMode('pct')\"]").dispatch_event("click")
        page.wait_for_selector("#manual-stoppct")
        page.fill("#manual-stoppct", "10")
        page.fill("#manual-risk", "200")

        # stop = 200 * (1 - 0.10) = 180; riskShare = 20; qty = floor(200/20) = 10
        page.click("text=I took it →")
        wait_html(page, "#positions-content", "stop $180.00")
        html = page.inner_html("#positions-content")
        assert "stop $180.00" in html
        assert "10 sh" in html

        page.click("text=Confirm — log it")
        wait_until(page, lambda: len(capture) >= 1)
        # negative check: a duplicate POST would land shortly after the first
        page.wait_for_timeout(300)
        assert len(capture) == 1
        payload = capture[0]
        assert payload["initial_stop"] == pytest.approx(180.0)
        assert payload["qty"] == 10
        browser.close()


def test_backdate_and_earnings_appear_in_payload(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)
        _open_form(page)

        _fill_price_stop_risk(page, ticker="TSLA", entry="250", stop="230", risk="400")
        page.fill("#manual-entrydate", "2026-08-10")
        # POS-CLEAN (2026-12-19): the earnings field is gone; the nightly sweep fills it.
        assert page.locator("#manual-earningsdays").count() == 0

        page.click("text=I took it →")
        wait_html(page, "#positions-content", "Log TSLA")
        page.click("text=Confirm — log it")
        wait_until(page, lambda: len(capture) >= 1)
        # negative check: a duplicate POST would land shortly after the first
        page.wait_for_timeout(300)

        assert len(capture) == 1
        payload = capture[0]
        assert payload["entry_date"] == "2026-08-10"
        assert payload["days_to_earnings"] is None  # TSLA not in picks fixture → sweep fills it
        browser.close()


def test_backdate_and_earnings_omitted_when_blank(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)
        _open_form(page)

        _fill_price_stop_risk(page, ticker="TSLA", entry="250", stop="230", risk="400")
        page.click("text=I took it →")
        wait_html(page, "#positions-content", "Log TSLA")
        page.click("text=Confirm — log it")
        wait_until(page, lambda: len(capture) >= 1)
        # negative check: a duplicate POST would land shortly after the first
        page.wait_for_timeout(300)

        assert len(capture) == 1
        payload = capture[0]
        assert "entry_date" not in payload
        assert payload["days_to_earnings"] is None
        browser.close()


def test_lookup_open_position_prefills_form(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)

        page.click("[data-tab='lookup']")
        page.fill("#ticker-input", "AAPL")
        page.locator("#ticker-submit").click()

        page.click("text=Open a position on AAPL →")
        page.wait_for_selector("#manual-ticker")

        # Redirected to the Positions tab with the form open and ticker prefilled.
        assert page.locator("[data-tab='positions']").get_attribute("class") is not None
        html = page.inner_html("#positions-content")
        assert "manual-ticker" in html
        ticker_val = page.input_value("#manual-ticker")
        assert ticker_val == "AAPL"
        browser.close()


def test_failed_watchlist_load_does_not_refetch_in_a_loop(server):
    """WATCHLIST-LOOP regression: a failed (non-401) watchlist load used to leave
    watchlistData null, so ensureWatchlistLoaded() re-fetched and re-rendered the Lookup card
    on every render, forever. The "Open a position" button was rebuilt mid-click (the CI
    failure of test_lookup_open_position_prefills_form). Now it stops after one failed try."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page)
        _mock_ticker_lookup(page)
        calls = []

        def handle_watchlist(route):
            calls.append(route.request.url)
            route.fulfill(status=500, body="{}", content_type="application/json")

        page.route("**/watchlist*", handle_watchlist)  # registered last, so it wins
        _boot(page, signed_in=True)
        page.click("[data-tab='lookup']")
        page.fill("#ticker-input", "AAPL")
        page.locator("#ticker-submit").click()
        wait_until(page, lambda: len(calls) >= 1)
        # negative check: give a refetch loop time to show up (kept at 1 s: this guards the
        # WATCHLIST-LOOP bug, and a loop with a short retry timer could slip past 300 ms)
        page.wait_for_timeout(1000)
        assert len(calls) >= 1, "Lookup never fetched /watchlist, so this test proves nothing"
        assert len(calls) <= 2, f"watchlist fetched {len(calls)} times after one failure"
        browser.close()


# POS-STOP-DEFAULTS (2026-12-19): one-tap stop levels under "Stop price" for the typed ticker.
_RADAR_NVDA = {"schema": 6, "dates": ["2026-08-18"], "baskets": {},
               "name_fields": ["e21", "s50"], "names": {"NVDA": [114.5, 104.25]}}


def test_stop_refs_fill_stop_and_tag_payload(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        page.route("**/radar_recent.json", lambda r: r.fulfill(
            body=json.dumps(_RADAR_NVDA), content_type="application/json"))
        capture = []
        _mock_worker(page, capture=capture)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)
        _open_form(page)
        page.fill("#manual-ticker", "NVDA")
        page.fill("#manual-entry", "120")
        page.wait_for_selector("button.manual-stop-ref:has-text('21EMA 114.50')")
        assert page.locator("button.manual-stop-ref:has-text('50SMA 104.25')").count() == 1
        page.locator("button.manual-stop-ref:has-text('21EMA')").dispatch_event("click")
        assert page.input_value("#manual-stopprice") == "114.5"
        page.fill("#manual-risk", "550")
        page.click("text=I took it →")
        wait_html(page, "#positions-content", "Log NVDA")
        page.click("text=Confirm — log it")
        wait_until(page, lambda: len(capture) >= 1)
        assert capture[0]["initial_stop"] == pytest.approx(114.5)
        assert capture[0]["meta"]["stop_ref"] == "e21"
        browser.close()


# POS-PASTE-FILL (2026-12-19): pasting a Fidelity Activity detail fills ticker, shares, price, date.
def test_paste_from_broker_fills_form(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _mock_ticker_lookup(page)
        _boot(page, signed_in=True)
        _open_form(page)
        page.locator("details.manual-paste summary").click()
        page.fill("#manual-paste", "Date Dec-18-2026\nSymbol LFST\nShares 104\nPrice $15.04")
        page.locator("#manual-paste").dispatch_event("change")
        page.wait_for_selector(".manual-paste-note:has-text('Filled: LFST')")
        assert page.input_value("#manual-ticker") == "LFST"
        assert page.input_value("#manual-entry") == "15.04"
        page.fill("#manual-stopprice", "14.56")
        page.click("text=I took it →")
        wait_html(page, "#positions-content", "Log LFST")
        page.click("text=Confirm — log it")
        wait_until(page, lambda: len(capture) >= 1)
        body = capture[0]
        assert body["ticker"] == "LFST" and body["qty"] == 104
        assert body["entry_price"] == pytest.approx(15.04)
        assert body["entry_date"] == "2026-12-18"
        browser.close()
