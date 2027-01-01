"""
Playwright functional tests for the WS5 phase 1 Positions tab + "I took it" real-write flow
(spec: WS5-1-PWA implementation spec, backend #309 — finviz-positions worker, already live
and merged under worker-positions/, NOT touched by this test).

Rendered by renderPositions()/ws5CardHtml()/ws5TicketHtml-adjacent helpers in docs/index.html,
reached either by the Positions tab itself or by tapping "I took it" on an actionable Morning
card (docs/CLAUDE.md § Morning tab). The live worker is never hit — every finviz-positions.*
call is intercepted and fulfilled with a canned response.

Covered:
  1. Signed out: Positions tab shows the sign-in card; tapping "I took it" on Morning shows
     the sign-in note instead of writing (no POST /positions).
  2. Sign-in success renders the open-positions list (mocked GET, 1 row) with correct fields.
  3. Sign-in with the wrong passphrase (mocked 401) shows "Wrong passphrase".
  4. Signed in: "I took it" shows the inline confirm step with the correct entry/stop/qty/risk
     line, Confirm posts the expected payload (ticker upper, stop_basis mapped, qty math), and
     the card flips to "✓ Logged" on the mocked 201.
  5. Cancel reverts the confirm step back to the plain button.

Run with Playwright installed:
    python3 -m playwright install chromium
    python3 -m pytest tests/test_pwa_positions.py -v
"""

import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from tests.pw_waits import wait_app_ready, wait_html, wait_until
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
MORNING_FIXTURE = ROOT / "tests" / "fixtures" / "ws4_morning.csv"
PORT = None  # set by the `server` fixture to a free port (tests/static_server.py)

FAKE_TOKEN = "fake-pos-token-abc123"

# AXON: price=613.90, prior_low stop=597.10 -> riskShare=16.80, default $500 risk
# -> qty = floor(500/16.80) = 29, risk total = round(16.80*29) = 487.
EXPECTED_ENTRY = 613.90
EXPECTED_STOP = 597.10
EXPECTED_QTY = 29
EXPECTED_RISK = 487


def _launch_server():
    return start_static_server(ROOT / "docs")


def _base_routes(page):
    """Stub CDNs + CSVs the same way test_pwa_trade_ticket.py does (empty picks/snapshots —
    this suite never needs an EOD picks join; prior_low stop basis only needs the morning
    fixture itself). Route glob form per
    knowledge/investigations/playwright-cloud-session-testing.md ("**/filename.ext")."""
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    page.route("**/cdn.tailwindcss.com/**",
               lambda r: r.fulfill(body="/* tailwind stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**",
               lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    page.route("**/sessions/morning_latest.csv",
               lambda r: r.fulfill(body=MORNING_FIXTURE.read_text(encoding="utf-8"), content_type="text/plain"))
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
    # renderPositions() lazy-loads radar_waves.json (RS-line chip) and re-renders when it lands.
    # Unstubbed, that live fetch could land mid page.fill() in CI and swallow the typed value
    # (the new input isn't focused), so answer it at once: no radar data, no late re-render.
    page.route("**/radar_waves.json", lambda r: r.fulfill(status=404, body=""))
    page.route("**/radar_recent.json", lambda r: r.fulfill(status=404, body=""))  # POS-FACTS lazy load
    page.route("**/theme_members.json", lambda r: r.fulfill(status=404, body=""))  # POS-SNAPSHOT prefetch


def _mock_worker(page, login_ok=True, positions_rows=None, capture=None,
                  ack_capture=None, ack_status=200,
                  confirm_capture=None, confirm_status=200,
                  still_capture=None, still_status=200, get_capture=None):
    """Intercept every finviz-positions.* call. `capture` (if given) is a list that POST
    /positions bodies get appended to, so tests can assert on the exact payload sent.
    `ack_capture` (if given) is a list that POST /positions/:id/ack-stop trade_ids get
    appended to (WS5-7), so tests can assert the ✓ Updated button actually fired the call.
    `confirm_capture`/`still_capture` (WS5-4a) are lists that POST
    /positions/:id/confirm-exit / /positions/:id/still-holding calls get appended to —
    (trade_id, body) tuples for confirm, plain trade_ids for still-holding. `get_capture` (if
    given) gets one entry appended per GET /positions, so tests can assert a re-fetch happened."""
    if positions_rows is None:
        positions_rows = []

    def handle_login(route):
        if login_ok:
            route.fulfill(status=200, body=json.dumps({"token": FAKE_TOKEN}),
                          content_type="application/json")
        else:
            route.fulfill(status=401, body=json.dumps({"error": "invalid passphrase"}),
                          content_type="application/json")

    def handle_positions(route, request):
        if request.method == "POST":
            if capture is not None:
                capture.append(json.loads(request.post_data or "{}"))
            route.fulfill(status=201, body=json.dumps({"position": {"id": "p1"}}),
                          content_type="application/json")
        else:  # GET
            if get_capture is not None:
                # Append the full URL (not just True) so WS5-5 tests can assert on which
                # query fired (state=closed&closed_within_sessions=... vs the live fetch)
                # while count-only assertions (len(get_capture) > N) still work unchanged.
                get_capture.append(request.url)
            # WS5-5 (#332): honor `state=` and `closed_within_sessions=` so the live grace
            # fetch and the lazy Closed-section fetch can be exercised against the same
            # `positions_rows` pool — treat positions_rows as the full backend store (every
            # state) and filter per-request, same as the real worker-positions query would.
            qs = parse_qs(urlparse(request.url).query)
            requested_states = set((qs.get("state", [""])[0]).split(","))
            within_raw = qs.get("closed_within_sessions", [None])[0]
            within = int(within_raw) if within_raw not in (None, "") else None
            filtered = []
            for p in positions_rows:
                if p.get("state") not in requested_states:
                    continue
                if p.get("state") == "closed" and within is not None:
                    ssc = p.get("sessions_since_close")
                    if ssc is None or ssc > within:
                        continue
                filtered.append(p)
            route.fulfill(status=200, body=json.dumps({"positions": filtered}),
                          content_type="application/json")

    def handle_ack(route, request):
        trade_id = request.url.rstrip("/").split("/")[-2]  # .../positions/<id>/ack-stop
        if ack_capture is not None:
            ack_capture.append(trade_id)
        if ack_status == 200:
            route.fulfill(status=200, body=json.dumps({"ok": True, "stop_ack_value": None}),
                          content_type="application/json")
        else:
            route.fulfill(status=ack_status, body=json.dumps({"error": "boom"}),
                          content_type="application/json")

    def handle_confirm(route, request):
        trade_id = request.url.rstrip("/").split("/")[-2]  # .../positions/<id>/confirm-exit
        if confirm_capture is not None:
            confirm_capture.append((trade_id, json.loads(request.post_data or "{}")))
        if confirm_status == 200:
            route.fulfill(status=200, body=json.dumps({"position": {"trade_id": trade_id, "state": "closed"}}),
                          content_type="application/json")
        else:
            route.fulfill(status=confirm_status, body=json.dumps({"error": "boom"}),
                          content_type="application/json")

    def handle_still(route, request):
        trade_id = request.url.rstrip("/").split("/")[-2]  # .../positions/<id>/still-holding
        if still_capture is not None:
            still_capture.append(trade_id)
        if still_status == 200:
            route.fulfill(status=200, body=json.dumps({"position": {"trade_id": trade_id, "state": "managing"}}),
                          content_type="application/json")
        else:
            route.fulfill(status=still_status, body=json.dumps({"error": "boom"}),
                          content_type="application/json")

    # Path-based globs: only the finviz-positions worker uses these paths, and a "**/host.*/exact"
    # glob does not reliably match a multi-label workers.dev host (the trailing-`**` positions
    # pattern did, the exact /auth/login one did not). Path-only is unambiguous here.
    # loadAndRender() -> loadWatchlist() runs at boot when signed in; stub it so the test never
    # reaches the live finviz-positions worker (#509). Registered first: a later, more specific
    # route (a test's own /watchlist stub) wins.
    page.route("**/watchlist*", lambda r: r.fulfill(
        status=200, body=json.dumps({"watchlist": []}), content_type="application/json"))
    page.route("**/auth/login", handle_login)
    # WS5-7/WS5-4a: the more specific action stubs MUST be registered AFTER the broader
    # "**/positions**" glob — Playwright runs matching routes in the REVERSE of registration
    # order (last registered wins), and the positions glob would otherwise swallow these POSTs
    # into handle_positions (which only knows the plain POST /positions "create" shape).
    page.route("**/positions**", lambda r: handle_positions(r, r.request))
    page.route("**/positions/*/ack-stop", lambda r: handle_ack(r, r.request))
    page.route("**/positions/*/confirm-exit", lambda r: handle_confirm(r, r.request))
    page.route("**/positions/*/still-holding", lambda r: handle_still(r, r.request))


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


def test_signed_out_positions_tab_shows_signin(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page)
        _boot(page, signed_in=False)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Track your positions")
        html = page.inner_html("#positions-content")
        assert "Track your positions" in html
        assert "pos-passphrase" in html
        browser.close()


def test_signed_out_take_it_shows_signin_note_no_post(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _boot(page, signed_in=False)
        page.click("[data-tab='morning']")
        page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        page.wait_for_selector("#lv-AXON", state="attached")
        page.evaluate("__liveOpen('AXON')")
        wait_html(page, "#morning-list", "I took it →")

        page.click("text=I took it → >> nth=0")
        wait_html(page, "#morning-list", "Sign in on the Positions tab to log trades")
        html = page.inner_html("#morning-list")
        assert "Sign in on the Positions tab to log trades" in html
        assert capture == [], "must not POST /positions while signed out"
        browser.close()


def test_signin_success_renders_open_positions(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = {
            "ticker": "NVDA", "entry_price": 120.50, "initial_stop": 110.00,
            "current_stop": 110.00, "qty": 40, "remaining_qty": 40,
            "stop_basis": "prior_day_low", "entry_date": "2026-08-12",
            "meta": {"source": "picks"}, "state": "open",
        }
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=False)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Track your positions")

        page.fill("#pos-passphrase", "correct-horse")
        page.locator("button:has-text('Sign in')").dispatch_event("click")
        wait_html(page, "#positions-content", "NVDA")  # POS-CLEAN-2: header also shows while loading

        html = page.inner_html("#positions-content")
        assert "Open positions" in html
        assert "NVDA" in html
        assert "120.50" in html
        assert "110.00" in html
        assert "Prior low" in html
        assert "40" in html
        assert "No open positions" not in html
        browser.close()


def test_managing_and_closing_positions_still_render(server):
    # Regression: the tab used to call GET /positions?state=open, which excludes anything the
    # advance() engine has moved past its first bar (open -> managing) or flagged for exit
    # (-> closing) — a live position would silently vanish once the daily sweep advanced it.
    # See docs/CLAUDE.md § Positions tab for the 2026-08-17 fix.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        rows = [
            {"ticker": "NVDA", "entry_price": 120.50, "initial_stop": 110.00,
             "current_stop": 110.00, "qty": 40, "remaining_qty": 40,
             "stop_basis": "prior_day_low", "entry_date": "2026-08-12",
             "meta": {"source": "picks"}, "state": "managing"},
            {"ticker": "AXON", "entry_price": 613.90, "initial_stop": 597.10,
             "current_stop": 597.10, "qty": 29, "remaining_qty": 29,
             "stop_basis": "prior_day_low", "entry_date": "2026-08-10",
             "meta": {"source": "picks"}, "state": "closing"},
            {"ticker": "OLD", "entry_price": 50.00, "initial_stop": 45.00,
             "current_stop": 45.00, "qty": 10, "remaining_qty": 10,
             "stop_basis": "prior_day_low", "entry_date": "2026-08-01",
             "meta": {"source": "picks"}, "state": "closed"},
        ]
        _mock_worker(page, positions_rows=rows)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "AXON")

        html = page.inner_html("#positions-content")
        assert "NVDA" in html, "a 'managing' position must still render"
        assert "AXON" in html, "a 'closing' position must still render"
        assert "OLD" not in html, "a 'closed' position must not render"
        browser.close()


def test_signin_wrong_passphrase_shows_error(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, login_ok=False)
        _boot(page, signed_in=False)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Track your positions")

        page.fill("#pos-passphrase", "wrong-guess")
        page.locator("button:has-text('Sign in')").dispatch_event("click")
        page.locator("#pos-login-error").get_by_text("Wrong passphrase").wait_for()

        assert page.inner_text("#pos-login-error") == "Wrong passphrase"
        # Must stay on the sign-in card, not flip to the open-positions view.
        assert "Track your positions" in page.inner_html("#positions-content")
        browser.close()


def test_signed_in_take_it_confirm_flow_posts_correct_payload(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='morning']")
        page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        page.wait_for_selector("#lv-AXON", state="attached")
        page.evaluate("__liveOpen('AXON')")
        wait_html(page, "#morning-list", "I took it →")

        page.click("text=I took it → >> nth=0")
        wait_html(page, "#morning-list", "Confirm — log it")
        html = page.inner_html("#morning-list")
        assert f"entry ${EXPECTED_ENTRY:.2f}" in html
        assert f"stop ${EXPECTED_STOP:.2f}" in html
        assert "(Prior low)" in html
        assert f"{EXPECTED_QTY} sh" in html
        assert f"risk ${EXPECTED_RISK}" in html
        assert "Confirm — log it" in html

        page.click("text=Confirm — log it")
        wait_until(page, lambda: len(capture) >= 1)
        wait_html(page, "#morning-list", "✓ Logged")

        assert len(capture) == 1, "expected exactly one POST /positions"
        payload = capture[0]
        assert payload["ticker"] == "AXON"
        assert payload["entry_price"] == pytest.approx(EXPECTED_ENTRY)
        assert payload["initial_stop"] == pytest.approx(EXPECTED_STOP)
        assert payload["qty"] == EXPECTED_QTY
        assert payload["stop_basis"] == "prior_day_low"
        assert payload["meta"]["source"] == "picks"
        # POS-SNAPSHOT: the picks row (stubbed CSV) is saved with the trade.
        snap = payload["meta"]["snapshot"]
        assert snap["v"] == 1
        assert snap["taken_at"] and isinstance(snap["missing"], list)

        html = page.inner_html("#morning-list")
        assert "✓ Logged" in html
        assert "view in Positions" in html
        browser.close()


def test_cancel_reverts_to_button(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='morning']")
        page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        page.wait_for_selector("#lv-AXON", state="attached")
        page.evaluate("__liveOpen('AXON')")
        wait_html(page, "#morning-list", "I took it →")

        page.click("text=I took it → >> nth=0")
        wait_html(page, "#morning-list", "Confirm — log it")
        assert "Confirm — log it" in page.inner_html("#morning-list")

        page.click("text=Cancel")
        page.wait_for_function("() => !document.querySelector('#morning-list').innerHTML.includes('Confirm — log it')")
        # negative check: give a second POST time to show up
        page.wait_for_timeout(300)
        html = page.inner_html("#morning-list")
        assert "Confirm — log it" not in html
        assert "I took it →" in html
        assert capture == [], "Cancel must never POST"
        browser.close()


def test_chart_entry_and_stop_replace_an_open_confirm(server):
    # CHART-STOP-RULER: a confirm opened before "Use in trade ticket" holds the old numbers, so it
    # closes; the trade logged after carries the chart's entry and stop.
    from playwright.sync_api import sync_playwright
    from tests.test_pwa_lookup_setup import _bars
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*",
                   lambda r: r.fulfill(body=json.dumps({"symbol": "X", "bars": _bars()}), content_type="application/json",
                                       headers={"Access-Control-Allow-Origin": "*"}))
        capture = []
        _mock_worker(page, capture=capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='morning']")
        page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        page.wait_for_selector("#lv-AXON", state="attached")
        page.evaluate("__liveOpen('AXON')")
        wait_html(page, "#morning-list", "I took it →")
        page.evaluate("ws5TakeIt('AXON')")
        wait_html(page, "#morning-list", "Confirm — log it")
        chart = page.locator("#pc-morning-AXON")
        chart.wait_for(state="attached")
        chart.locator(".pc-tool-ruler").dispatch_event("click")
        page.evaluate("() => { __pcRulerSet('pc-morning-AXON', 'e', '180', true); __pcRulerSet('pc-morning-AXON', 's', '171.25', true); }")
        chart.locator(".pc-rl-use").dispatch_event("click")
        assert "Confirm — log it" not in page.inner_html("#morning-list")
        page.evaluate("ws5TakeIt('AXON')")
        wait_html(page, "#morning-list", "Confirm — log it")
        page.locator("text=Confirm — log it").first.dispatch_event("click")
        wait_until(page, lambda: len(capture) >= 1)
        assert capture[0]["entry_price"] == 180 and capture[0]["initial_stop"] == 171.25
        browser.close()


def test_confirm_double_submit_guard_posts_once(server):
    # Regression for the submitting-guard fix (PR #311 review): two confirms fired in the same
    # JS tick (a double-tap) must create only ONE position. The guard is synchronous — the first
    # call sets card.submitting before its await, so the second returns immediately.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, capture=capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='morning']")
        page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        page.wait_for_selector("#lv-AXON", state="attached")
        page.evaluate("__liveOpen('AXON')")
        wait_html(page, "#morning-list", "I took it →")

        page.click("text=I took it → >> nth=0")
        wait_html(page, "#morning-list", "Confirm — log it")
        assert "Confirm — log it" in page.inner_html("#morning-list")

        # Fire confirm twice synchronously — simulates a double-tap before the first resolves.
        page.evaluate("() => { window.ws5ConfirmTakeIt('AXON'); window.ws5ConfirmTakeIt('AXON'); }")
        wait_html(page, "#morning-list", "✓ Logged")
        # negative check: give a second POST time to show up
        page.wait_for_timeout(300)

        assert len(capture) == 1, f"double-submit guard failed: {len(capture)} POSTs"
        assert "✓ Logged" in page.inner_html("#morning-list")
        browser.close()


def test_positions_load_error_shows_retry(server):
    # Regression for the positionsError fix (PR #311 review): a non-401 GET failure must show
    # an explicit error + retry, NOT the "no open positions" empty state.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        page.route("**/auth/login", lambda r: r.fulfill(
            status=200, body=json.dumps({"token": FAKE_TOKEN}), content_type="application/json"))
        page.route("**/positions**", lambda r: r.fulfill(
            status=500, body=json.dumps({"error": "boom"}), content_type="application/json"))
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Couldn't load positions")

        html = page.inner_html("#positions-content")
        assert "Couldn't load positions" in html
        assert "Try again" in html
        assert "No open positions" not in html, "a fetch error must not read as an empty portfolio"
        browser.close()


# ── WS5-7 managing-card overhaul (planning/ws5-7-positions-managing-card.md, mock
# planning/mocks/ws5-7-positions-card.html) — posDerive/posHeroHtml/posStopMovedHtml/
# posDetailsHtml/posOverlaysHtml, replacing the phase-1 frozen read-only card tested above. ──

def _pos_row(**overrides):
    """A managing-state position row with every WS5-7 backend field defaulted to something
    inert. Tests override only the fields the scenario needs."""
    row = {
        "trade_id": "t1", "ticker": "EOG", "entry_price": 142.78, "initial_stop": 140.48,
        "current_stop": 140.48, "remaining_qty": 30, "initial_qty": 30,
        "stop_basis": "prior_day_low", "entry_date": "2026-08-14",
        "meta": {"source": "picks"}, "state": "managing",
        "last_close": None, "last_bar_date": None, "last_open": None, "last_high": None,
        "last_low": None, "last_change_pct": None, "last_volume": None, "last_raw": "{}",
        "events": [], "stop_ack_value": None,
        "exit_reason": None, "expected_exit_price": None, "caution_flag": 0,
    }
    row.update(overrides)
    return row


def test_risk_free_locked_pending_ack(server):
    # US-1/US-2 (EOG-like): stop trailed above entry via a stop_moved event, not yet acked.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            current_stop=142.90, last_close=148.70,
            events=[{"trade_id": "t1", "ts": "2026-08-18T21:00:00Z", "trade_date": "2026-08-18",
                     "event_type": "stop_moved",
                     "payload": {"from": 142.78, "to": 142.90, "basis": "20ma"}}],
            stop_ack_value=None,
        )
        ack_capture = []
        _mock_worker(page, positions_rows=[row], ack_capture=ack_capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Stop raised")

        html = page.inner_html("#positions-content")
        assert "Risk-free" in html
        assert "once you raise your stop" in html
        # POS-CLEAN-2: the separate "lock pending" pill folded into the chip text above.
        assert "Stop raised" in html and "142.78" in html and "142.90" in html
        assert "✓ Updated" in html
        assert "-$" not in html and "−$" not in html, "no card may render negative risk"

        page.click("button:has-text('✓ Updated')")
        wait_until(page, lambda: ack_capture == ["t1"])
        assert ack_capture == ["t1"], "the ✓ Updated button must POST /positions/t1/ack-stop"
        browser.close()


def test_position_chart_draws_the_trade_story(server):
    # CHART-TRADE-STORY: buy and trim badges, the stop staircase and the day's R, from `story`.
    from playwright.sync_api import sync_playwright
    from tests.test_pwa_lookup_setup import _bars
    b = _bars()
    entry_i, trim_i = len(b["c"]) - 40, len(b["c"]) - 10
    row = _pos_row(entry_price=b["c"][entry_i], initial_stop=b["c"][entry_i] - 5, current_stop=b["c"][entry_i] + 2,
                   entry_date=b["d"][entry_i], last_close=b["c"][-1],
                   story={"stops": [[b["d"][entry_i + 10], b["c"][entry_i] + 2]],
                          "trims": [[b["d"][trim_i], b["c"][trim_i], 7]]})
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*",
                   lambda r: r.fulfill(body=json.dumps({"symbol": "X", "bars": b}), content_type="application/json",
                                       headers={"Access-Control-Allow-Origin": "*"}))
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        chart = page.locator("#pc-pos-t1")
        chart.locator(".pc-story-stop").wait_for(state="attached")
        assert chart.locator(".pc-story-B").count() == 1 and chart.locator(".pc-story-T").count() == 1
        assert chart.locator(".pc-story-r").count() >= 1
        # 39 sessions × 0.5 over a 5-point first risk
        assert "+3.9R" in chart.locator(".pc-read").inner_text()
        browser.close()


def test_risk_free_locked_acked(server):
    # Same position, already acked server-side (stop_ack_value == current_stop) — plain "locked",
    # no pending chip, banner resolved.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            current_stop=142.90, last_close=148.70,
            events=[{"trade_id": "t1", "ts": "2026-08-18T21:00:00Z", "trade_date": "2026-08-18",
                     "event_type": "stop_moved",
                     "payload": {"from": 142.78, "to": 142.90, "basis": "20ma"}}],
            stop_ack_value=142.90,
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "locked +$3.60")

        html = page.inner_html("#positions-content")
        # (142.90 - 142.78) * 30 = 3.60. NOTE: the WS5-7 mock's head-to-head example shows
        # "+$3.55" for this exact scenario, which does not match its own stated formula
        # (142.90 - 142.78) x 30 = 3.60 -- flagged to the lead as a mock arithmetic slip; the
        # implementation (posDerive) follows the spec's formula literally, so this test pins
        # the mathematically-correct figure instead of reproducing the mock's typo.
        assert "locked +$3.60" in html
        assert "lock pending" not in html
        assert "once you raise your stop" not in html
        assert "✓ Updated" in html
        assert "-$" not in html and "−$" not in html
        browser.close()


def test_up_stop_below_entry_pnl_hero(server):
    # US-3: winning but stop still below entry — P&L hero + "Open risk ... to stop" subline.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            ticker="ANET", entry_price=100.00, initial_stop=94.00, current_stop=96.00,
            remaining_qty=50, initial_qty=50, last_close=108.00,
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "unrealized")

        html = page.inner_html("#positions-content")
        assert "+$400 unrealized" in html
        assert "Open risk" in html and "to stop" in html
        assert "Risk-free" not in html
        browser.close()


def test_underwater_no_false_stop_moved_banner(server):
    # US-3 underwater: last < entry, stop unchanged (no stop_moved event) -> no banner, red P&L,
    # and NO negative open-risk figure (the phase-1 bug this whole overhaul fixes).
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            ticker="CRWD", entry_price=50.00, initial_stop=46.00, current_stop=46.00,
            remaining_qty=40, initial_qty=40, last_close=47.50,
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "unrealized")

        html = page.inner_html("#positions-content")
        assert "unrealized" in html
        assert "−$100" in html  # fmtSigned uses U+2212 MINUS SIGN, not ASCII hyphen
        assert "Stop raised" not in html, "stop never moved -- no stop-moved banner"
        assert "Open risk $60" in html
        assert "-$60" not in html and "−$60" not in html, "open risk must never render negative"
        browser.close()


def test_closing_position_shows_in_strip_not_as_card(server):
    # WS5-4a: a 'closing' position is hoisted into the confirmation strip and never renders as
    # a regular card (no posCardHtml source/date line for it). Collapsed by default.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            trade_id="t1", ticker="NVT", entry_price=172.35, initial_stop=167.44, current_stop=167.44,
            remaining_qty=13, initial_qty=13, state="closing",
            exit_reason="stop_hit", expected_exit_price=167.44, last_close=164.63,
            exit_signal_date="2026-08-14", auto_confirm_sessions=5, sessions_in_closing=2,
            events=[{"trade_id": "t1", "ts": "2026-08-18T21:00:00Z", "trade_date": "2026-08-18",
                     "event_type": "exit_signal",
                     "payload": {"reason": "stop_hit", "expected_exit_price": 167.44, "at_close": 164.63}}],
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Needs your confirmation")

        html = page.inner_html("#positions-content")
        assert "Needs your confirmation" in html
        assert "NVT" in html and "stop hit" in html
        assert "· picks · 2026-08-14" not in html, "closing rows must not render via posCardHtml"
        assert "No other open positions" in html
        assert "Confirm this fill" not in html, "collapsed strip must not show item-level actions"
        browser.close()


# ── WS5-4a confirmation strip (planning/mocks/ws5-needs-confirmation-surface.html States A/B/C,
# posConfirmStripHtml/posStripItemHtml/posConfirmExit/posStillHolding) ─────────────────────────

def test_confirm_strip_collapsed_with_two_items_summary(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        rows = [
            _pos_row(trade_id="t1", ticker="NVT", state="closing", exit_reason="stop_hit",
                     expected_exit_price=167.44, exit_signal_date="2026-08-14",
                     auto_confirm_sessions=5, sessions_in_closing=2),
            _pos_row(trade_id="t2", ticker="OUST", state="closing", exit_reason="gap_down_below_stop",
                     expected_exit_price=12.30, exit_signal_date="2026-08-15",
                     auto_confirm_sessions=5, sessions_in_closing=1),
        ]
        _mock_worker(page, positions_rows=rows)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Needs your confirmation")

        html = page.inner_html("#positions-content")
        assert "Needs your confirmation" in html
        assert "2 · show" in html
        assert "NVT" in html and "stop hit" in html
        assert "OUST" in html and "gap-down" in html
        assert "Confirm this fill" not in html and "Still holding" not in html
        browser.close()


def test_confirm_strip_absent_with_zero_closing(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(ticker="AXON", state="managing")
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "AXON")

        html = page.inner_html("#positions-content")
        assert "Needs your confirmation" not in html
        assert "confirm-strip" not in html
        assert "AXON" in html
        browser.close()


def test_confirm_strip_expanded_item_shows_full_detail(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            trade_id="t1", ticker="NVT", entry_price=172.35, initial_stop=167.44,
            current_stop=167.44, remaining_qty=13, initial_qty=13, state="closing",
            exit_reason="stop_hit", expected_exit_price=167.44,
            exit_signal_date="2026-08-14", auto_confirm_sessions=5, sessions_in_closing=2,
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Needs your confirmation")

        page.click("text=Needs your confirmation")
        wait_html(page, "#positions-content", "Confirm this fill")

        html = page.inner_html("#positions-content")
        assert "stop hit" in html
        assert "Expected fill $167.44" in html
        fill_input = page.locator("#pos-fill-t1")
        assert fill_input.input_value() == "167.44", "actual-fill input must be pre-filled with expected_exit_price"
        assert "in 3 session" in html  # auto_confirm_sessions(5) - sessions_in_closing(2) = 3
        assert "Confirm this fill" in html
        assert "Still holding" in html
        browser.close()


def test_confirm_exit_edited_fill_sent_as_exit_price(server):
    # An edited actual-fill is sent as exit_price, and the client re-fetches on success.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            trade_id="t1", ticker="NVT", state="closing", exit_reason="stop_hit",
            expected_exit_price=167.44, exit_signal_date="2026-08-14",
            auto_confirm_sessions=5, sessions_in_closing=2,
        )
        confirm_capture = []
        get_capture = []
        _mock_worker(page, positions_rows=[row], confirm_capture=confirm_capture, get_capture=get_capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Needs your confirmation")
        page.click("text=Needs your confirmation")
        wait_html(page, "#positions-content", "Confirm this fill")

        page.fill("#pos-fill-t1", "165.10")
        # A file landing now must not swap the field out (failed so on CI after #674).
        assert page.evaluate("document.activeElement.id") == "pos-fill-t1"
        page.wait_for_timeout(900)
        assert page.evaluate("document.activeElement.id") == "pos-fill-t1"
        gets_before = len(get_capture)
        page.click("button:has-text('Confirm this fill')")
        wait_until(page, lambda: len(confirm_capture) >= 1 and len(get_capture) > gets_before)

        assert len(confirm_capture) == 1
        trade_id, body = confirm_capture[0]
        assert trade_id == "t1"
        assert body.get("exit_price") == pytest.approx(165.10), "edited fill must be sent as exit_price"
        assert len(get_capture) > gets_before, "a successful confirm must re-fetch positions"
        browser.close()


def test_confirm_exit_unedited_omits_exit_price(server):
    # An unedited fill omits exit_price entirely so the server defaults to expected_exit_price.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            trade_id="t1", ticker="NVT", state="closing", exit_reason="stop_hit",
            expected_exit_price=167.44, exit_signal_date="2026-08-14",
            auto_confirm_sessions=5, sessions_in_closing=2,
        )
        confirm_capture = []
        _mock_worker(page, positions_rows=[row], confirm_capture=confirm_capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Needs your confirmation")
        page.click("text=Needs your confirmation")
        wait_html(page, "#positions-content", "Confirm this fill")

        page.click("button:has-text('Confirm this fill')")
        wait_until(page, lambda: len(confirm_capture) >= 1)

        assert len(confirm_capture) == 1
        trade_id, body = confirm_capture[0]
        assert trade_id == "t1"
        assert "exit_price" not in body, "an un-edited fill must omit exit_price"
        browser.close()


def test_still_holding_posts_to_still_holding_route(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            trade_id="t1", ticker="NVT", state="closing", exit_reason="stop_hit",
            expected_exit_price=167.44, exit_signal_date="2026-08-14",
            auto_confirm_sessions=5, sessions_in_closing=2,
        )
        still_capture = []
        _mock_worker(page, positions_rows=[row], still_capture=still_capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Needs your confirmation")
        page.click("text=Needs your confirmation")
        wait_html(page, "#positions-content", "Still holding")

        page.click("button:has-text('Still holding')")
        wait_until(page, lambda: len(still_capture) >= 1)

        assert still_capture == ["t1"], "Still holding must POST /positions/t1/still-holding"
        browser.close()


def test_no_last_bar_planned_risk_hero(server):
    # US-7: brand-new position, no ticker_quotes bar yet -- planned-risk hero, no NaN/fake $0.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            ticker="TT", entry_price=88.00, initial_stop=85.70, current_stop=85.70,
            remaining_qty=30, initial_qty=30, meta={"source": "manual"},
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Planned risk")

        html = page.inner_html("#positions-content")
        assert "Planned risk $69" in html
        assert "first engine read" in html.lower()
        assert "NaN" not in html
        browser.close()


def test_trimmed_overlay_shows_n_of_m(server):
    # Overlay: partial ATR-extension trim -- Qty row reads "N of M", trim line rendered.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            ticker="VRT", entry_price=60.00, initial_stop=58.00, current_stop=62.00,
            remaining_qty=20, initial_qty=30, last_close=86.00,
            events=[{"trade_id": "t1", "ts": "2026-08-17T21:00:00Z", "trade_date": "2026-08-17",
                     "event_type": "partial_exit",
                     "payload": {"qty": 10, "at_atr": 3, "price": 86.00, "remaining_qty": 20}}],
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "20 of 30")

        html = page.inner_html("#positions-content")
        assert "20 of 30" in html
        assert "Rule trim" in html and "held" in html
        browser.close()


def test_caution_overlay_shows(server):
    # Overlay: caution_flag counter -> soft-exit warning, only for a trade with its own two-close rule
    # (off by default since TWO-CLOSE-RULE, 2026-12-23).
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            ticker="SMCI", entry_price=40.00, initial_stop=34.50, current_stop=34.50,
            remaining_qty=25, initial_qty=25, last_close=43.50, caution_flag=1, meta={"config": {"TWO_CLOSE_EXIT": 2}},
        )
        plain = _pos_row(ticker="PLAIN", trade_id="plain-1", entry_price=40.00, initial_stop=34.50, current_stop=34.50,
                         remaining_qty=25, initial_qty=25, last_close=43.50, caution_flag=1)
        _mock_worker(page, positions_rows=[row, plain])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "closes below the 20MA")

        html = page.inner_html("#positions-content")
        assert "1 of 2 closes below the 20MA" in html
        assert "PLAIN" in html and html.count("closes below the 20MA") == 1
        browser.close()


def test_earnings_overlay_shows_within_caution_window(server):
    # Overlay (#335): days_to_earnings within EARNINGS_CAUTION_DAYS renders the calendar flag.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            ticker="ANET", entry_price=100.00, initial_stop=94.00, current_stop=96.00,
            remaining_qty=50, initial_qty=50, last_close=108.00, days_to_earnings=4,
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Earnings in 4 days")

        html = page.inner_html("#positions-content")
        assert "Earnings in 4 days" in html
        assert "📅" in html
        browser.close()


def test_earnings_overlay_hidden_for_past_earnings_date(server):
    # Overlay (#335): a negative days_to_earnings (past earnings) must never render the flag,
    # even against an un-fixed engine signal -- the PWA carries its own >= 0 client guard.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(
            ticker="ANET", entry_price=100.00, initial_stop=94.00, current_stop=96.00,
            remaining_qty=50, initial_qty=50, last_close=108.00, days_to_earnings=-5,
        )
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "ANET")

        html = page.inner_html("#positions-content")
        assert "📅" not in html
        assert "Earnings" not in html
        browser.close()


# ── WS5-5 (issue #332) — recently-closed grace window + lazy Closed history section
# (posIsLiveVisible/posClosedCardHtml/posClosedSectionHtml/posToggleClosed/posLoadClosed). The
# `?closed_within_sessions=`/`sessions_since_close` contract is already live (PR #340); these
# tests exercise only the PWA side, via _mock_worker's state/closed_within_sessions filtering. ──

def _closed_row(**overrides):
    """A settled position: state='closed' plus the WS5-5 fields (sessions_since_close,
    exit_price, closed_at, confirmation_status). Built on top of _pos_row's defaults."""
    row = _pos_row(state="closed")
    row.update({
        "sessions_since_close": 1,
        "exit_price": None,
        "closed_at": "2026-08-18T21:00:00Z",
        "confirmation_status": "confirmed",
    })
    row.update(overrides)
    return row


def test_closed_within_grace_shows_live_beyond_grace_hidden(server):
    # Case 1: a closed position within POS_GRACE_SESSIONS (2) shows in the live list with a
    # "closed" badge and its realized-R outcome; one beyond grace does not appear at all.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        grace_row = _closed_row(
            trade_id="c1", ticker="ZM", entry_price=40.00, initial_stop=38.00,
            remaining_qty=10, initial_qty=10, exit_price=45.00, sessions_since_close=1,
        )
        # (45-40)*10 = +$50 realized; 1R = (40-38)*10 = 20 -> +2.5R
        beyond_row = _closed_row(
            trade_id="c2", ticker="OLDX", entry_price=32.00, initial_stop=30.00,
            remaining_qty=5, initial_qty=5, exit_price=30.00, sessions_since_close=5,
        )
        _mock_worker(page, positions_rows=[grace_row, beyond_row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Recently closed")

        html = page.inner_html("#positions-content")
        assert "ZM" in html
        assert "Recently closed" in html
        assert "closed" in html  # the muted "closed" badge
        assert "Exited $45.00" in html
        assert "+$50" in html and "(+2.5R)" in html
        assert "OLDX" not in html, "a closed position beyond the grace window must not render live"
        browser.close()


def test_closed_section_collapsed_no_fetch_until_expanded(server):
    # Case 2: the Closed section is collapsed by default and does not hit the backend until
    # expanded; expanding fires the 60-session fetch exactly once.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        get_capture = []
        _mock_worker(page, positions_rows=[], get_capture=get_capture)
        # POS-WEEKLY-CARD: on a weekend Today fetches closed history for the "Your week" card.
        # Freeze the clock on a Wednesday so this test does not depend on the day it runs.
        page.add_init_script("(() => { const D = Date, t = D.parse('2026-12-16T17:00:00Z');"
                             " window.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(t); }"
                             " static now() { return t; } }; })();")
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Closed")

        assert "Closed" in page.inner_html("#positions-content")
        assert not any("closed_within_sessions=60" in u for u in get_capture), \
            "the Closed-section 60-session fetch must not fire before the user expands it"

        page.click("[onclick='posToggleClosed()']")
        wait_until(page, lambda: any("state=closed" in u and "closed_within_sessions=60" in u for u in get_capture))
        # negative check: give a second POST time to show up
        page.wait_for_timeout(300)

        matches = [u for u in get_capture if "state=closed" in u and "closed_within_sessions=60" in u]
        assert len(matches) == 1, f"expected exactly one Closed-section fetch on expand, got {len(matches)}"
        browser.close()


def test_closed_section_excludes_grace_rows_no_dupes(server):
    # Case 3: expanding renders closed cards from the 60-session fetch, excluding rows already
    # shown as grace cards in the live list (no dupes).
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        grace_row = _closed_row(trade_id="g1", ticker="GRC1", sessions_since_close=1)
        hist_row = _closed_row(trade_id="h1", ticker="HIST1", sessions_since_close=10)
        _mock_worker(page, positions_rows=[grace_row, hist_row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "GRC1")

        # GRC1 (within grace) renders once, live-only; HIST1 (beyond grace) is absent pre-expand.
        html = page.inner_html("#positions-content")
        assert html.count("GRC1") == 1
        assert "HIST1" not in html

        page.click("[onclick='posToggleClosed()']")
        wait_html(page, "#positions-content", "HIST1")

        html = page.inner_html("#positions-content")
        assert "HIST1" in html
        assert html.count("GRC1") == 1, "a grace-window row must not also be duplicated in the Closed section"
        # LAB-FLIP: every closed trade, grace rows included, as a chart flipper with its result.
        page.evaluate("document.querySelector('[data-deck=positions-closed]').click()")
        flip = page.inner_text("#chart-flip")
        assert "1 / 2" in flip and "GRC1" in flip and "entry" in flip
        browser.close()


def test_two_closed_trades_in_one_stock_count_once_when_marked(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, positions_rows=[_closed_row(trade_id=t, ticker=s, sessions_since_close=10)
                                           for t, s in (("a", "AAA"), ("b", "AAA"), ("c", "BBB"))])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        page.click("[onclick='posToggleClosed()']")
        page.wait_for_selector("[data-deck=positions-closed]", state="attached")
        page.evaluate("document.querySelector('[data-deck=positions-closed]').click()")
        page.keyboard.press("m")          # marks AAA and moves on
        page.evaluate("window.__chartFlipGrid(true)")
        grid = page.inner_text("#chart-flip .flip-marked")
        assert "in this list · 1" in grid and "Flip 2" not in grid
        browser.close()


def test_trade_form_opens_with_its_ticker_in_view(server):
    # JUMP-TO: links land on the form's top, not on its price box with the ticker behind the header.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 700})
        _base_routes(page)
        _mock_worker(page, positions_rows=[_pos_row()])
        _boot(page, signed_in=True)
        page.add_style_tag(content=".sticky{position:sticky}.top-0{top:0}#positions-content{padding:900px 0}")
        gap = """() => { const f = document.getElementById('manual-form'); return f ? Math.round(f.getBoundingClientRect().top
                      - document.getElementById('top-bar').getBoundingClientRect().bottom) : null; }"""
        for call in ("tookOpen('')", "tookOpen('AMD')", "manualOpenFromLookup('AMD')"):
            page.evaluate("window.switchTab('today', true)")
            page.evaluate(f"window.{call}")
            wait_until(page, lambda: page.evaluate(gap) in (7, 8, 9))
            assert page.evaluate("document.getElementById('manual-ticker').getBoundingClientRect().bottom") < 700
        browser.close()


def test_closed_card_outcome_math_and_auto_cue(server):
    # Case 4: posClosedCardHtml's realized $/R math and the "auto" confirmation-status cue.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _closed_row(
            trade_id="a1", ticker="AUTX", entry_price=100.00, initial_stop=95.00,
            remaining_qty=20, initial_qty=20, exit_price=90.00, sessions_since_close=1,
            confirmation_status="auto",
        )
        # 1R = (100-95)*20 = 100; realized = (90-100)*20 = -$200 -> -2.0R
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "AUTX")

        html = page.inner_html("#positions-content")
        assert "AUTX" in html
        assert "Exited $90.00" in html
        assert "−$200" in html, "a loss must render with the U+2212 minus sign, not a hyphen"
        assert "(−2.0R)" in html
        assert "auto" in html
        browser.close()


def test_closed_section_empty_history_shows_muted_line(server):
    # Case 5: expanding with zero closed trades in the lookback window shows the muted
    # "no closed trades" line, not a blank section.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        row = _pos_row(ticker="AXON", state="managing")
        _mock_worker(page, positions_rows=[row])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "AXON")

        page.click("[onclick='posToggleClosed()']")
        wait_html(page, "#positions-content", "No closed trades")

        html = page.inner_html("#positions-content")
        assert "No closed trades in the last ~3 months." in html
        browser.close()


# POS-FACTS (2026-12-19): each live card shows one line of radar facts for the stock.
_RADAR_MINI = {
    "schema": 6, "dates": ["2026-08-17", "2026-08-18"], "baskets": {},
    "name_fields": ["rs", "tt", "h52", "c", "atr", "e21"],
    "names": {"EOG": [91, 7, -3.4, 148.0, 2.0, 145.0]},
}


def test_pos_facts_line(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        page.route("**/radar_recent.json",
                   lambda r: r.fulfill(body=json.dumps(_RADAR_MINI), content_type="application/json"))
        _mock_worker(page, positions_rows=[_pos_row(last_close=148.70)])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "RS 91")
        html = page.inner_html("#positions-content")
        assert "TT 7/8" in html
        assert "3.4% below 52w high" in html
        assert "+1.5 ATR vs 21EMA" in html  # (148 − 145) ÷ 2
        assert html.count("pos-facts") == 1
        browser.close()


def test_pos_facts_absent_without_radar(server):
    # Default stub answers radar_recent.json 404 → no facts line, card still renders.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, positions_rows=[_pos_row(last_close=148.70)])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "EOG")
        page.wait_for_timeout(300)
        assert "pos-facts" not in page.inner_html("#positions-content")
        browser.close()


def _session_date_et():
    import sys
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    sys.path.insert(0, str(ROOT / "scripts"))
    from market_calendar import NYSE_HOLIDAYS
    now = datetime.now(ZoneInfo("America/New_York"))
    d = now.date()
    trading = lambda x: x.weekday() < 5 and x.isoformat() not in NYSE_HOLIDAYS
    if trading(d) and (now.hour, now.minute) >= (9, 30):
        return d.isoformat()
    d -= timedelta(days=1)
    while not trading(d):
        d -= timedelta(days=1)
    return d.isoformat()


# POS-TOOK-TODAY (2026-12-19): "Took a trade today?" strip at the top of Today.
def test_took_today_strip_opens_log_form(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        # The strip lists reads from the current session (POS-SESSION-DATE): today once a
        # trading day has opened, else the last trading day. Date the fixture that session.
        today = _session_date_et()
        csv_text = MORNING_FIXTURE.read_text(encoding="utf-8").replace("2026-08-09", today)
        page.route("**/sessions/morning_latest.csv", lambda r: r.fulfill(body=csv_text, content_type="text/plain"))
        _mock_worker(page, positions_rows=[_pos_row(ticker="VRT")])
        _boot(page, signed_in=True)
        page.wait_for_selector("#today-took button.took-chip:has-text('AXON')")
        html = page.inner_html("#today-took")
        assert "CLS" not in html, "setting_up reads didn't move today"
        assert "VRT" not in html, "already-open positions are left out"
        page.locator("#today-took button.took-chip:has-text('AXON')").dispatch_event("click")
        page.wait_for_selector("#manual-ticker")
        assert page.input_value("#manual-ticker") == "AXON"
        # × hides it for the rest of the ET day.
        page.click("[data-tab='today']")
        page.wait_for_selector("#today-took .today-took")
        page.locator("#today-took button[aria-label='Hide until tomorrow']").dispatch_event("click")
        assert page.inner_html("#today-took").strip() == ""
        browser.close()


def test_took_today_hidden_when_signed_out(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page)
        _boot(page, signed_in=False)
        page.wait_for_timeout(500)
        assert page.inner_html("#today-took").strip() == ""
        browser.close()


def test_took_today_skips_past_session_reads(server):
    # Fixture reads are dated 2026-08-09: none are "today", so no Morning chips.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, positions_rows=[])
        _boot(page, signed_in=True)
        page.wait_for_selector("#today-took .today-took")
        assert "AXON" not in page.inner_html("#today-took")
        browser.close()
