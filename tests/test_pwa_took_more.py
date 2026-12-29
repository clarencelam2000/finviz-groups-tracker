"""
Tests for the "Took a trade" follow-ups (POS-TOOK-TODAY, 2026-12-19):
  1. manualFormDirty(m, sym): pure test behind tookOpen's "Replace the trade you were typing?" confirm.
  2. The same strip on the Morning tab (#morning-took), shared hide state, signed-in only.
  3. POS-CLOSE-ONE-TAP: one-tap "Sold at $X" in the collapsed confirmation strip.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.pw_waits import wait_html, wait_until
from tests.test_pwa_positions import _base_routes, _boot, _mock_worker, _pos_row, server  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "docs" / "index.html"

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [call, args] = JSON.parse(process.argv[2]);
const i = src.indexOf('\n    function manualFormDirty(');
const j = src.indexOf('\n    }\n', i);
const fn = eval(src.slice(i, j + 7) + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _dirty(m, sym):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps(["manualFormDirty", [m, sym]])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_form_dirty_only_when_open_and_typed_for_another_ticker():
    base = {"open": True, "ticker": "", "entry": "", "stopPrice": "", "stopPct": "", "qty": "", "risk": ""}
    assert _dirty(base, "AXON") is False                                   # open but empty
    assert _dirty({**base, "open": False, "entry": "10"}, "AXON") is False  # closed form
    assert _dirty({**base, "ticker": "NVT"}, "AXON") is True               # other ticker typed
    assert _dirty({**base, "entry": "10.5"}, "AXON") is True               # numbers, no ticker
    assert _dirty({**base, "ticker": "axon", "entry": "10"}, "AXON") is False  # same ticker (case-blind)
    assert _dirty({**base, "ticker": "AXON", "qty": "5"}, "") is True      # Other over a typed form
    assert _dirty({**base, "qty": "  "}, "AXON") is False                  # whitespace only
    assert _dirty(None, "AXON") is False
    # Every typed field counts, and a form waiting on its review step does too.
    for k in ("stopRef", "entryDate", "earningsDays", "pasteNote"):
        assert _dirty({**base, k: "x"}, "AXON") is True, k
    assert _dirty({**base, "confirm": {"payload": {}}}, "AXON") is True


def test_took_open_same_ticker_keeps_the_typed_form(server):
    # Tapping AXON again while an AXON form is half typed must not wipe entry/stop/size.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, positions_rows=[])
        _boot(page, signed_in=True)
        dialogs = []
        page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
        from tests.test_pwa_manual_entry import _wait_positions_settled
        page.evaluate("tookOpen('AXON')")
        page.wait_for_selector("#manual-entry")
        _wait_positions_settled(page)   # a background load re-rendering mid-fill mixed the fields in CI
        page.fill("#manual-entry", "10.50")
        page.fill("#manual-stopprice", "9.80")
        page.click("[data-tab='today']")
        page.evaluate("tookOpen('axon')")
        page.wait_for_selector("#manual-entry")
        _wait_positions_settled(page)
        assert page.input_value("#manual-ticker").upper() == "AXON"
        assert page.input_value("#manual-entry") == "10.50"
        assert page.input_value("#manual-stopprice") == "9.80"
        assert dialogs == []
        browser.close()


def test_took_strip_shows_on_morning_and_hide_is_shared(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, positions_rows=[])
        _boot(page, signed_in=True)
        page.click("[data-tab='morning']")
        page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        page.wait_for_selector("#morning-took .today-took")
        assert "Took a trade today?" in page.inner_html("#morning-took")
        page.locator("#morning-took button[aria-label='Hide until tomorrow']").dispatch_event("click")
        assert page.inner_html("#morning-took").strip() == ""
        page.click("[data-tab='today']")
        page.wait_for_timeout(300)
        assert page.inner_html("#today-took").strip() == "", "hide state is shared with Today"
        browser.close()


def test_took_strip_hidden_on_morning_when_signed_out(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page)
        _boot(page, signed_in=False)
        page.click("[data-tab='morning']")
        page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        page.wait_for_timeout(500)
        assert page.inner_html("#morning-took").strip() == ""
        browser.close()


def _closing(**kw):
    d = dict(trade_id="t1", ticker="NVT", state="closing", exit_reason="stop_hit",
             expected_exit_price=167.44, exit_signal_date="2026-08-14",
             auto_confirm_sessions=5, sessions_in_closing=2)
    d.update(kw)
    return _pos_row(**d)


def test_collapsed_strip_one_tap_sold_confirms_at_modeled_price(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, positions_rows=[_closing()], confirm_capture=capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Sold at $167.44")
        assert "Confirm this fill" not in page.inner_html("#positions-content")  # still collapsed
        page.click("button.pos-sold-btn")
        wait_until(page, lambda: len(capture) >= 1)
        trade_id, body = capture[0]
        assert trade_id == "t1"
        assert "exit_price" not in body, "one-tap sends no edited fill; server defaults to expected_exit_price"
        browser.close()


def test_collapsed_strip_omits_sold_button_without_expected_price(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, positions_rows=[_closing(expected_exit_price=None)])
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Needs your confirmation")
        assert "pos-sold-btn" not in page.inner_html("#positions-content")
        assert "1 · show" in page.inner_html("#positions-content")
        browser.close()


def test_collapsed_strip_uses_a_typed_fill_when_one_is_stored(server):
    # A fill typed in the expanded view, then collapsed: the one-tap button shows and sends it.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, positions_rows=[_closing()], confirm_capture=capture)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Sold at $167.44")
        page.locator("text=1 · show").first.click()
        page.wait_for_selector("text=Confirm this fill")
        page.locator("#positions-content input[type='number']").first.fill("166.10")
        page.locator("text=hide ▴").first.click()
        wait_html(page, "#positions-content", "Sold at $166.10")
        page.click("button.pos-sold-btn")
        wait_until(page, lambda: len(capture) >= 1)
        assert capture[0][1].get("exit_price") == pytest.approx(166.10)
        browser.close()


def test_one_tap_409_reloads_instead_of_asking_to_retry(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        gets = []
        _mock_worker(page, positions_rows=[_closing()], confirm_status=409, get_capture=gets)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Sold at $167.44")
        n = len(gets)
        page.click("button.pos-sold-btn")
        wait_until(page, lambda: len(gets) > n)
        page.wait_for_timeout(300)
        assert "try again" not in page.inner_html("#positions-content")
        browser.close()


def test_one_tap_409_with_a_typed_fill_says_it_was_not_saved(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, positions_rows=[_closing()], confirm_status=409)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Sold at $167.44")
        page.locator("text=1 · show").first.click()
        from tests.test_pwa_manual_entry import _wait_positions_settled
        _wait_positions_settled(page)   # a background redraw mid-fill dropped the typed value in CI
        page.locator("#positions-content input[type='number']").first.fill("166.10")
        assert page.locator("#positions-content input[type='number']").first.input_value() == "166.10"
        page.locator("text=hide ▴").first.click()
        page.click("button.pos-sold-btn")
        page.wait_for_function("document.getElementById('pos-undo-toast') && document.getElementById('pos-undo-toast').textContent.includes(\"wasn't saved\")")
        assert "$166.10" in page.inner_text("#pos-undo-toast")
        browser.close()


def test_close_shows_undo_and_undo_unconfirms(server):
    # POS-CLOSE-UNDO: after a confirm, "Closed NVT · Undo"; Undo posts /unconfirm once.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        capture = []
        _mock_worker(page, positions_rows=[_closing()], confirm_capture=capture)
        undos = []

        def unconfirm(route):
            undos.append(route.request.url)
            route.fulfill(status=200, body=json.dumps({"position": {"trade_id": "t1", "state": "closing"}}),
                          content_type="application/json")
        page.route(lambda url: url.endswith("/unconfirm"), unconfirm)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Sold at $167.44")
        page.click("button.pos-sold-btn")
        page.wait_for_function("document.getElementById('pos-undo-toast') && document.getElementById('pos-undo-toast').textContent.includes('Closed NVT')")
        page.evaluate("posUndoClose('t1'); posUndoClose('t1')")
        page.wait_for_function("document.getElementById('pos-undo-toast') && document.getElementById('pos-undo-toast').textContent.includes('back to confirm')")
        assert len(undos) == 1 and undos[0].endswith("/positions/t1/unconfirm")
        browser.close()
