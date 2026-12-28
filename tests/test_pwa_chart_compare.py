"""CHART-COMPARE (2026-12-28): the + beside the RS pills measures a stock against any ticker."""
import json

from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_group_etf as node
from tests.test_pwa_chart_weekly import CORS, _loc
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search


def test_your_ticker_is_the_last_choice_and_never_the_stock_itself():
    info = {"industry": None, "sector": "Technology"}
    pick = lambda sym, own: [(c["kind"], c["t"]) for c in node._js("rsBenchChoices", sym, info, None, own)]      # noqa: E731
    assert pick("NVDA", "AVGO") == [("spy", "SPY"), ("sector", "XLK"), ("own", "AVGO")]
    assert pick("NVDA", "NVDA") == pick("NVDA", "XLK") == pick("NVDA", None) == [("spy", "SPY"), ("sector", "XLK")]


def test_typed_tickers_are_cleaned_and_kept_newest_first():
    add = lambda xs, t: node._js("rsOwnAdd", xs, t)      # noqa: E731
    assert add(["MU"], " $avgo ") == ["AVGO", "MU"] and add(["MU", "AVGO"], "avgo") == ["AVGO", "MU"]
    assert add(list("ABCDEF"), "BRK-B") == ["BRK-B", "A", "B", "C", "D", "E"]
    assert add([], "") is None and add([], "a b") is None and add([], "<b>") is None


def _type(page, t):
    page.locator("#rs-own .rs-own-in").fill(t)
    page.locator("#rs-own .rs-own-in").press("Enter")


def test_pick_a_ticker_from_full_screen_and_it_stays_for_the_next_stock():
    def check(page, _):
        page.route("**/bars?t=NOPE", lambda r: r.fulfill(body=json.dumps({"error": "no_bars"}), content_type="application/json", headers=CORS))
        _search(page, "AVGO", "vs 50MA")
        page.evaluate("__pcFull('pc-setup')")
        page.locator("#pc-full .pc-rs-add").dispatch_event("click")
        _type(page, "nope")
        page.wait_for_function("document.querySelector('#rs-own .rs-own-msg').textContent === 'No daily prices for NOPE.'")
        assert page.evaluate("localStorage.getItem('fvt_rs_own_v1')") is None
        _type(page, "avgo")
        assert "this chart" in page.locator("#rs-own .rs-own-msg").inner_text()
        _type(page, "mu")
        page.wait_for_selector("#rs-own", state="detached")
        on = page.locator("#pc-full .pc-rs-bench-opt[aria-pressed='true']")
        assert on.inner_text() == "MU" and on.get_attribute("data-kind") == "own"

        page.locator("#pc-full .pc-rs-add").dispatch_event("click")        # Esc closes the box, not the chart
        page.locator("#rs-own .rs-own-pick").wait_for(state="attached")
        page.keyboard.press("Escape")
        page.wait_for_selector("#rs-own", state="detached")
        assert page.locator("#chart-full").count() == 1
        page.keyboard.press("Escape")
        page.wait_for_selector("#chart-full", state="detached")

        _search(page, "NVDA", "vs 50MA")
        page.wait_for_selector("#pc-setup .pc-rs-bench-opt[data-kind='own'][aria-pressed='true']", state="attached")
        assert "NaN" not in _loc(page, ".pc-rs-cap").inner_text()
        _loc(page, ".pc-rs-add").dispatch_event("click")                  # a known one typed by hand lights its own pill
        _type(page, "SPY")
        page.wait_for_selector("#pc-setup .pc-rs-bench-opt[data-kind='spy'][aria-pressed='true']", state="attached")
    _run(check, _lookup_any)
