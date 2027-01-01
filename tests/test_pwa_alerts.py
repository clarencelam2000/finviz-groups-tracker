"""ALERTS-PAGE in the browser: the bell in the header, what it says for each phone, scans whose alert starts on, and a sign-up that heals itself."""
import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.static_server import route_data_locally

ROOT = Path(__file__).resolve().parents[1]
SCR = {"ttMin": 8, "rsMin": 90}
LAST = {"positions": "2026-12-28", "levels": "2026-12-30", "signals": None, "scans": None, "gap": None, "market": None}
# A phone: what it may show (perm) and whether it has a sign-up. window.__subs counts new sign-ups.
PHONE = """(() => { let sub = %s; window.__subs = 0; const mk = () => ({ endpoint: 'https://push/me', toJSON: () => ({ endpoint: 'https://push/me', keys: { p256dh: 'a', auth: 'b' } }), unsubscribe: async () => { sub = null; return true; } });
  if (sub) sub = mk();
  const N = function () {}; N.permission = '%s'; N.requestPermission = async () => (N.permission = N.permission === 'default' ? 'granted' : N.permission); Object.defineProperty(window, 'Notification', { value: N, configurable: true });
  if (!window.PushManager) window.PushManager = function () {};
  const reg = { pushManager: { getSubscription: async () => sub, subscribe: async () => { window.__subs++; return (sub = mk()); } }, addEventListener() {}, update: async () => {} };
  Object.defineProperty(navigator.serviceWorker, 'ready', { get: () => Promise.resolve(reg), configurable: true }); navigator.serviceWorker.getRegistration = async () => reg; navigator.serviceWorker.register = async () => reg; })();"""


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


class App:
    def __init__(self, browser, static_server, *, signed=True, perm="granted", sub=True, scans=None, held=None, off=False, test=None):
        self.puts, self.subs, self.tests, self.errors, self.dialogs = [], [], [], [], []
        self.page = page = browser.new_page(viewport={"width": 390, "height": 844})
        route_data_locally(page)
        keep = {"fvt_intro_seen_v3": "true", **({"fv_pos_token": "a.b.c"} if signed else {}), **({"fvt_alerts_off_v1": "1"} if off else {}),
                **({"fvt_leader_scans_v1": json.dumps(scans)} if scans else {})}
        page.add_init_script(f"for (const [k, v] of Object.entries({json.dumps(keep)})) localStorage.setItem(k, v);" + PHONE % ("true" if sub else "null", perm))

        def server(r):
            u, m = r.request.url, r.request.method
            body = json.loads(r.request.post_data or "{}") if m in ("PUT", "POST") else {}
            if "/scans" in u and m == "PUT":
                self.puts.append({"id": u.rsplit("/", 1)[1], **body})
                return r.fulfill(json={"scan": {"alert": body["alert"]}})
            if u.endswith("/scans"):
                return r.fulfill(json={"scans": held or []})
            if u.endswith("/push/subscribe"):
                self.subs.append(body)
            if u.endswith("/push/test"):
                self.tests.append(body)
                return r.fulfill(json=test or {"ok": True})
            if u.endswith("/push/status"):
                return r.fulfill(json={"devices": 1, "last": LAST})
            return r.fulfill(json={"positions": [], "watchlist": []})
        page.route(re.compile(r"finviz-positions.*"), server)
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("dialog", lambda d: (self.dialogs.append(d.message), d.accept("My scan")))
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        page.wait_for_function("() => window.__sigTest && window.__sigTest().state.latestSnapshotDate")
        page.wait_for_timeout(700)

    def open(self):
        self.page.click("#alerts-btn")
        self.page.wait_for_selector("#alerts-page")
        self.page.wait_for_timeout(500)
        return self.page.inner_text("#alerts-page")

    def dot(self):
        return self.page.is_visible("#alerts-dot")

    def done(self):
        self.page.close()
        assert self.errors == []


@pytest.fixture
def app(browser, static_server):
    made = []

    def make(**kw):
        made.append(App(browser, static_server, **kw))
        return made[-1]
    yield make
    for a in made:
        a.done()


def test_a_phone_with_alerts_on_shows_every_kind_its_last_date_and_a_working_test(app):
    a = app()
    text = a.open()
    assert not a.dot() and "On for this phone" in text
    for kind in ("Your stocks", "The market", "Gap trade", "Saved scans", "Watchlist levels", "Positions"):
        assert kind in text
    assert text.count("None sent yet") == 4 and "Last: Dec 30" in text and "Last: Dec 28" in text
    a.page.click("text=Send a test")
    a.page.wait_for_selector("text=Sent. It should show")
    assert a.tests == [{"endpoint": "https://push/me"}]
    assert a.page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_a_test_that_fails_says_so(app):
    a = app(test={"ok": False, "reason": "gone"})
    a.open()
    a.page.click("text=Send a test")
    a.page.wait_for_selector("text=dropped its sign-up")
    assert "Turn on" in a.page.inner_text(".alerts-head") and a.dot()


def test_a_dropped_sign_up_comes_back_on_opening_the_app(app):
    a = app(sub=False)
    assert a.page.evaluate("window.__subs") == 1 and len(a.subs) == 1 and not a.dot()


def test_turned_off_here_stays_off_until_turned_on(app):
    a = app(sub=False, off=True)
    assert a.page.evaluate("window.__subs") == 0 and a.dot()
    assert "Off on this phone" in a.open()
    a.page.click(".alerts-head >> text=Turn on")
    a.page.wait_for_selector("text=On for this phone")
    assert not a.dot() and a.page.evaluate("localStorage.getItem('fvt_alerts_off_v1')") is None
    a.page.click(".alerts-head >> text=Turn off")
    a.page.wait_for_selector("text=Off on this phone")
    assert a.page.evaluate("localStorage.getItem('fvt_alerts_off_v1')") == "1" and a.dot()


def test_a_new_phone_asks_only_on_a_tap(app):
    a = app(perm="default", sub=False)
    assert a.dot() and a.subs == []
    a.open()
    a.page.click(".alerts-head >> text=Turn on")
    a.page.wait_for_selector("text=On for this phone")
    assert len(a.subs) == 1


def test_blocked_and_signed_out_say_what_to_do(app):
    assert "Notifications are blocked" in app(perm="denied", sub=False).open()
    a = app(signed=False)
    text = a.open()
    assert "Sign in" in text and "Watchlist levels" in text and not a.dot()
    assert a.page.locator("#alerts-page [role=switch]").count() == 0


def test_a_scan_the_server_never_saw_starts_on_and_one_he_turned_off_stays_off(app):
    mine = [{"id": "new1", "name": "Tight leaders", "scr": {"ttMin": 7}, "seen": None}, {"id": "off1", "name": "Quiet", "scr": SCR, "seen": None}]
    held = [{"id": "off1", "name": "Quiet", "scr": SCR, "alert": False, "updated_at": "2026-12-29T12:00:00Z"}]
    a = app(scans=mine, held=held)
    a.page.wait_for_timeout(1500)
    assert [(p["id"], p["alert"]) for p in a.puts] == [("new1", True)]
    radar = json.loads((ROOT / "data/themes/radar_recent.json").read_text())["dates"][-1]
    assert a.puts[0]["seen"]["date"] == radar and isinstance(a.puts[0]["seen"]["syms"], list)
    a.page.evaluate("document.querySelector('[data-tab=themes]').click()")
    a.page.evaluate("document.querySelector('.themes-view-btn[data-tview=leaders], [data-view=leaders]')?.click()")
    a.open()
    sw = a.page.locator("#alerts-page .alert-sw[data-id]")
    states = {sw.nth(i).get_attribute("data-id"): sw.nth(i).inner_text() for i in range(sw.count())}
    assert states["new1"] == "On" and states["off1"] == "Off"
    a.page.click(".alert-sw[data-id=off1]")
    a.page.wait_for_timeout(600)
    assert a.puts[-1]["id"] == "off1" and a.puts[-1]["alert"] is True and a.page.inner_text(".alert-sw[data-id=off1]") == "On"


def test_the_bell_on_leaders_says_on_or_off_and_a_saved_screen_starts_on(app):
    a = app(scans=[{"id": "off1", "name": "Quiet", "scr": SCR, "seen": None}], held=[{"id": "off1", "name": "Quiet", "scr": SCR, "alert": False, "updated_at": "2026-12-29T12:00:00Z"}])
    a.page.evaluate("location.hash = '#themes/leaders'")
    a.page.reload()
    a.page.wait_for_selector(".scan-bell")
    bell = a.page.locator(".scan-bell")
    assert "Off" in bell.first.inner_text() and bell.first.bounding_box()["height"] >= 44
    bell.first.click()
    a.page.wait_for_function("() => document.querySelector('.scan-bell').innerText.includes('On')")
    n = len(a.puts)
    a.page.fill(".leader-num[data-key=rsMin]", "95")
    a.page.press(".leader-num[data-key=rsMin]", "Tab")
    a.page.click("text=+ Save this screen")
    a.page.wait_for_function("() => document.querySelectorAll('.scan-bell').length === 2 && [...document.querySelectorAll('.scan-bell')].every(b => b.innerText.includes('On'))")
    assert len(a.puts) == n + 1 and a.puts[-1]["name"] == "My scan" and a.puts[-1]["alert"] is True


def test_every_link_on_the_page_goes_somewhere(app):
    a = app()
    for label, tab in (("Your names tonight", "today"), ("Leaders", "themes"), ("Watchlist", "morning"), ("Positions", "positions")):
        a.open()
        a.page.click(f"#alerts-page button:has-text('{label} ›')")
        a.page.wait_for_function("t => window.__sigTest().state.tab === t", arg=tab)
        a.page.wait_for_selector("#alerts-page", state="hidden")
    out = app(signed=False)
    out.open()
    out.page.click(".alerts-head button:text-is('Sign in')")
    out.page.wait_for_function("() => window.__sigTest().state.tab === 'positions'")


def test_the_same_screen_saved_on_two_devices_alerts_once_and_a_scan_deleted_meanwhile_stays_deleted(app):
    held = [{"id": "s1", "name": "On the desktop", "scr": SCR, "alert": True, "updated_at": "2026-12-29T12:00:00Z"}]
    a = app(scans=[{"id": "s2", "name": "On the phone", "scr": SCR, "seen": None}], held=held)
    a.page.wait_for_timeout(1000)
    assert a.puts == []
    b = app(scans=[{"id": "s3", "name": "Gone", "scr": SCR, "seen": None}])
    b.page.wait_for_timeout(800)
    b.puts.clear()
    b.page.evaluate("localStorage.setItem('fvt_leader_scans_v1', '[]')")
    b.page.evaluate("window.alertsUpkeep()")
    b.page.wait_for_timeout(500)
    assert b.puts == []


def test_turning_off_while_the_opening_check_runs_wins(app):
    a = app()
    a.page.evaluate("() => { localStorage.removeItem('fvt_alerts_seen_v1'); const p = window.alertsUpkeep(); localStorage.setItem('fvt_alerts_off_v1', '1'); return p; }")
    assert a.page.evaluate("localStorage.getItem('fvt_alerts_off_v1')") == "1"
    a.page.evaluate("() => { localStorage.setItem('fvt_alerts_off_v1', '1'); return window.posDisableAlerts(); }")
    assert a.dot()
