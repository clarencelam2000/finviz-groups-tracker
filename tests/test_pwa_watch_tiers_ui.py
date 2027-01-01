"""WATCH-TIERS (2026-12-20) browser flows: the Watchlist tab grouped by list
(Focus / Ready / Later / Not sorted), one-tap list change, the chart flipper's 1/2/3 keys and
"Watch all marked on", the note in the + Watch panel, and the Today Focus strip.

The finviz-positions worker is mocked (helpers shared with test_pwa_watchlist.py); daily bars
for "since added" are stubbed so the figure is known.
"""
import json
import re
from pathlib import Path

import pytest
from tests.pw_waits import wait_app_ready, wait_html, wait_until
from tests.static_server import start_static_server
from tests.test_pwa_watchlist import FAKE_TOKEN, _base_routes, _mock_worker

ROOT = Path(__file__).resolve().parent.parent
PORT = None


def _entry(id_, ticker, tier=None, note=None, **kw):
    meta = {"added_date": "2026-12-10"}
    if tier:
        meta["tier"] = tier
    if note:
        meta["note"] = note
    row = {"id": id_, "ticker": ticker, "level_type": None, "level_value": None,
           "sessions_remaining": 7, "status": "active", "prior_high": 143.0, "prior_low": 138.0,
           "atr": 5.0, "sma20": None, "sma50": None, "created_at": "2026-12-10T20:00:00Z", "meta": meta}
    row.update(kw)
    return row


ROWS = [
    _entry(1, "AXON", "focus", note="tight flag, watch 145"),
    _entry(2, "NVDA", "later"),
    _entry(3, "AMD"),
]

BARS = {"d": ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"], "o": [1, 1, 1, 1],
        "h": [1, 1, 1, 1], "l": [1, 1, 1, 1], "v": [1, 1, 1, 1], "c": [95.0, 100.0, 104.0, 110.0]}
SPY = dict(BARS, c=[600.0, 600.0, 603.0, 606.0])


def _bars(route):
    t = route.request.url.split("t=")[-1]
    route.fulfill(status=200, content_type="application/json",
                  body=json.dumps({"bars": SPY if t == "SPY" else BARS, "splits": []}))


def _setup(page, rows=ROWS, capture=None, patch_capture=None):
    _base_routes(page)
    _mock_worker(page, watchlist_rows=rows, capture=capture, patch_capture=patch_capture)
    page.route(re.compile(r"/bars\?t="), _bars)
    page.add_init_script(
        "try { localStorage.clear(); localStorage.setItem('fvt_intro_seen_v3','true');"
        f" localStorage.setItem('fv_pos_token','{FAKE_TOKEN}'); }} catch(e){{}}"
    )
    page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
    wait_app_ready(page)


def _open_watchlist(page):
    page.click("[data-tab='morning']")
    page.wait_for_selector("#watchlist-section .watch-row")


@pytest.fixture(scope="module")
def server():
    global PORT
    proc = start_static_server(ROOT / "docs")
    PORT = proc.port
    yield proc
    proc.terminate()
    proc.wait()


def test_rows_are_grouped_by_list_with_note_and_since_added(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _setup(page)
        _open_watchlist(page)

        tickers = lambda tier: page.eval_on_selector_all(
            f".watch-tier[data-tier='{tier}'] .watch-row", "els => els.map(e => e.dataset.ticker)")
        assert tickers("focus") == ["AXON"]
        assert tickers("ready") == []
        assert tickers("later") == ["NVDA"]
        assert tickers("none") == ["AMD"]
        html = page.inner_html("#watchlist-section")
        assert "tight flag, watch 145" in html
        assert "3 names · 2 on a list" in html
        # Ready is empty: says how to fill it.
        assert "press 2 in the chart flipper" in html
        # Bars: 100 on the 12/10 close → 110 now = +10.0%; SPY +1.0% → +9.0 pts.
        page.wait_for_selector(".watch-row[data-ticker='AXON'] .watch-since")
        since = page.inner_text(".watch-row[data-ticker='AXON'] .watch-since")
        assert "+10.0% since Dec 10" in since and "2d" in since and "+9.0 pts" in since
        # The full card is folded under Details, and opens in place.
        card = page.locator("#watch-card-AXON")
        assert "hidden" in card.get_attribute("class")
        page.locator(".watch-row[data-ticker='AXON'] .watch-details-btn").click()
        assert "hidden" not in card.get_attribute("class")
        assert "I took it" in card.inner_html()
        browser.close()


def test_tap_a_list_sends_patch_and_tap_again_unsorts(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        patches = []
        _setup(page, patch_capture=patches)
        _open_watchlist(page)

        page.locator(".watch-row[data-ticker='AMD'] .watch-tier-btn[data-tier='ready']").first.click()
        wait_until(page, lambda: len(patches) == 1)
        assert patches[0] == ("3", {"tier": "ready"})
        # The lit button on AXON (Focus) again → unsort (null).
        page.locator(".watch-row[data-ticker='AXON'] .watch-tier-btn[data-tier='focus']").first.click()
        wait_until(page, lambda: len(patches) == 2)
        assert patches[1] == ("1", {"tier": None})
        browser.close()


def test_flipper_key_moves_the_chart_on_screen_and_watch_all_marked(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        patches = []
        _setup(page, patch_capture=patches)
        _open_watchlist(page)

        # Flip the Focus list (AXON only) and press 3 → Later.
        page.locator(".watch-tier[data-tier='focus'] .chart-flip-btn").click()
        page.wait_for_selector("#chart-flip .flip-tiers")
        page.keyboard.press("3")
        wait_until(page, lambda: len(patches) == 1)
        assert patches[0] == ("1", {"tier": "later"})
        # Wait for the save + reload to finish (buttons enabled again) before the next keys.
        wait_until(page, lambda: page.locator("#chart-flip .flip-tiers .watch-tier-btn[disabled]").count() == 0)

        # Mark it (the last chart, so the grid opens by itself), put every marked name on Ready.
        page.keyboard.press("m")
        page.wait_for_selector("#chart-flip .flip-marked-watch")
        page.locator("#chart-flip .flip-marked-watch button:has-text('Ready')").click()
        wait_until(page, lambda: len(patches) == 2)
        assert patches[1] == ("1", {"tier": "ready"})
        wait_html(page, "#chart-flip", "✓ 1 on Ready")
        browser.close()


def test_list_tap_on_a_name_not_watched_adds_it_on_that_list(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        posts = []
        _setup(page, rows=[], capture=posts)
        # Same handler the flipper's list buttons and 1/2/3 keys call.
        page.evaluate("() => __watchSetTier('MSFT', 'focus')")
        wait_until(page, lambda: len(posts) == 1)
        assert posts == [{"ticker": "MSFT", "tier": "focus"}]
        browser.close()


def test_edit_panel_saves_a_note_with_the_level(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        posts = []
        _setup(page, capture=posts)
        _open_watchlist(page)

        page.locator(".watch-row[data-ticker='NVDA'] .watch-details-btn").click()
        page.locator("#watch-card-NVDA >> text=⋯").dispatch_event("click")
        page.locator("text=Edit level & note").first.dispatch_event("click")
        note = page.locator("#quickwatch-note-qw_watch_NVDA")
        note.wait_for()
        note.fill("too hot, wait for 21EMA")
        page.locator("button:has-text('Save level & note')").first.dispatch_event("click")
        wait_until(page, lambda: len(posts) == 1)
        assert posts[0] == {"ticker": "NVDA", "note": "too hot, wait for 21EMA"}
        browser.close()


def test_today_shows_the_focus_list(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _setup(page)
        page.click("[data-tab='today']")
        page.wait_for_selector("#today-watch .today-watch-chip")
        chips = page.eval_on_selector_all("#today-watch .today-watch-chip", "els => els.map(e => e.dataset.sym)")
        assert chips == ["AXON"]
        assert "Focus list · 1" in page.inner_text("#today-watch")
        browser.close()


def test_list_tap_after_a_failed_load_patches_and_never_posts_over_the_level(server):
    """Review of PR #629: on an unloaded list a watched name looked new, so a list tap POSTed
    {ticker, tier} and the upsert wiped the saved level. Now the tap loads the list first."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        posts, patches, gets = [], [], []
        _base_routes(page)
        _mock_worker(page, watchlist_rows=ROWS, capture=posts, patch_capture=patches)

        def first_get_fails(route):
            if route.request.method == "GET":
                gets.append(1)
                if len(gets) == 1:
                    return route.fulfill(status=500, body="{}", content_type="application/json")
                return route.fulfill(status=200, body=json.dumps({"watchlist": ROWS}),
                                     content_type="application/json")
            route.fallback()

        page.route("**/watchlist", first_get_fails)  # registered last, so it runs first
        page.route(re.compile(r"/bars\?t="), _bars)
        page.add_init_script(
            "try { localStorage.clear(); localStorage.setItem('fvt_intro_seen_v3','true');"
            f" localStorage.setItem('fv_pos_token','{FAKE_TOKEN}'); }} catch(e){{}}"
        )
        page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
        wait_app_ready(page)
        wait_until(page, lambda: len(gets) >= 1)
        page.wait_for_timeout(300)
        page.evaluate("() => __watchSetTier('NVDA', 'focus')")  # NVDA is watched (id 2)
        wait_until(page, lambda: len(patches) == 1)
        assert patches[0] == ("2", {"tier": "focus"})
        assert posts == []

        browser.close()


def test_renew_sits_on_the_row_and_renews_the_whole_list(server):
    from playwright.sync_api import sync_playwright
    rows = [_entry(1, "AXON", "focus"), _entry(2, "NVDA", "later", sessions_remaining=42), _entry(3, "AMD"), _entry(4, "OLD", status="expired", sessions_remaining=0)]
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 390, "height": 844})
        sent = []
        _setup(page, rows=rows, patch_capture=sent)
        _open_watchlist(page)
        assert page.inner_text("[data-tab='morning']") == "Watchlist"
        row = page.locator(".watch-row[data-ticker='AXON'] > div > .watch-renew")
        assert row.inner_text() == "↻ Renew to 20"
        assert page.locator(".watch-row[data-ticker='NVDA'] .watch-renew").count() == 0      # already full
        assert page.locator("#watch-expired-bin .watch-renew").count() == 1
        row.dispatch_event("click")
        wait_until(page, lambda: len(sent) == 1)
        assert sent[0] == ("1", {"renew": True})
        page.wait_for_selector(".watch-renew-all:not([disabled])")
        assert page.inner_text(".watch-renew-all") == "↻ Renew all 2"
        page.locator(".watch-renew-all").dispatch_event("click")
        wait_until(page, lambda: len(sent) == 3)
        b.close()


def test_renew_all_says_so_when_one_name_does_not_save(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 390, "height": 844})
        rows = [_entry(1, "AXON"), _entry(3, "AMD")]
        _setup(page, rows=rows, patch_capture=[])
        _open_watchlist(page)

        def patch(route):
            if route.request.method != "PATCH":
                return route.fallback()
            if route.request.url.endswith("/3"):
                return route.fulfill(status=500, body="{}")
            rows[0]["sessions_remaining"] = 20          # saved: only AMD is still short of its full count
            return route.fallback()
        page.route(re.compile(r"/watchlist/\d+$"), patch)
        page.locator(".watch-renew-all").dispatch_event("click")
        page.wait_for_function("(document.querySelector('.watch-renew-all') || {}).textContent === 'Some not saved, try again'")
        assert page.locator(".watch-row[data-ticker='AXON'] .watch-renew").count() == 0
        b.close()


# A browser that can take pushes: permission "denied" first, then window.__allow = true grants it.
PUSH_STUB = """
  const sub = { endpoint: 'https://push/1', toJSON: () => ({ endpoint: 'https://push/1', keys: { p256dh: 'a', auth: 'b' } }), unsubscribe: async () => true };
  let has = null;
  const reg = { pushManager: { getSubscription: async () => has, subscribe: async () => (has = sub) } };
  Object.defineProperty(navigator, 'serviceWorker', { value: { ready: Promise.resolve(reg), getRegistration: async () => reg,
    register: async () => reg, addEventListener() {}, controller: null } });
  window.PushManager = window.PushManager || function () {};
  window.Notification = { get permission() { return window.__allow ? 'granted' : 'default'; }, requestPermission: async () => (window.__allow ? 'granted' : 'denied') };
"""


def test_alert_line_says_what_pushes_and_offers_to_turn_on(server):
    """LIVE-CROSS-PUSH: Focus stocks and own levels count; a device with no push gets the button."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.add_init_script(PUSH_STUB)
        _setup(page, rows=[*ROWS, _entry(4, "MCK", "later", level_type="above", level_value=150.0)])
        page.route("**/push/subscribe", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        _open_watchlist(page)
        page.wait_for_selector(".watch-alerts-on")
        assert "Focus: over the prior high" in page.inner_text(".watch-alerts")
        page.click(".watch-alerts-on")
        page.wait_for_function("document.querySelector('.watch-alerts').innerText.includes('permission denied')")
        page.evaluate("window.__allow = true")
        page.click(".watch-alerts-on")
        page.wait_for_function("document.querySelector('.watch-alerts').innerText.includes('2 stocks can alert')")
        assert page.query_selector(".watch-alerts-on") is None
        browser.close()
