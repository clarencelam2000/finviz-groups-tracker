"""CHART-COMPARE (2026-12-28): the + beside the RS pills measures a stock against any ticker."""
import json

from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_group_etf as node
from tests.test_pwa_chart_weekly import CORS, _loc
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search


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


def test_a_typed_sector_etf_stays_that_etf_on_the_next_stock():
    pick = lambda sector: [(c["kind"], c["t"]) for c in node._js("rsBenchChoices", "X", {"industry": None, "sector": sector}, None, "XLK", True)]      # noqa: E731
    assert pick("Technology") == [("spy", "SPY"), ("own", "XLK")]
    assert pick("Energy") == [("spy", "SPY"), ("sector", "XLE"), ("own", "XLK")]


def test_shared_days_need_two():
    assert node._js("rsSharedDays", ["a", "b", "c"], ["b", "c"]) is True
    assert node._js("rsSharedDays", ["a", "b", "c"], ["c", "d"]) is False


def _type(page, t):
    page.locator("#rs-own .rs-own-in").fill(t)
    page.locator("#rs-own .rs-own-in").press("Enter")


def _reply(body):
    return lambda r: r.fulfill(body=json.dumps(body), content_type="application/json", headers=CORS)


def _mine(page):
    """MU doubles while the stock does its usual thing; NEW has only its first day; BUSY is a worker that is rate limited."""
    b = _bars()
    up = [100 * (1 + i / (len(b["d"]) - 1)) for i in range(len(b["d"]))]
    for sym, body in {"MU": {"bars": {**b, "o": up, "h": up, "l": up, "c": up}}, "NEW": {"bars": {k: v[-1:] for k, v in b.items()}},
                      "NOPE": {"error": "no_bars"}, "BUSY": {"error": "rate_limited"}}.items():
        page.route(f"**/bars?t={sym}", _reply(body))


def _says(page, text):
    page.wait_for_function("t => document.querySelector('#rs-own .rs-own-msg').textContent.includes(t)", arg=text)


def _on(page, chart, kind):
    pill = page.locator(f"#{chart} .pc-rs-bench-opt[data-kind='{kind}'][aria-pressed='true']")
    pill.wait_for(state="attached")
    return pill.inner_text()


def test_pick_a_ticker_from_full_screen_and_it_stays_for_the_next_stock():
    def check(page, _):
        _mine(page)
        _search(page, "AVGO", "vs 50MA")
        cap = _loc(page, ".pc-rs-cap").inner_text()
        page.evaluate("__pcFull('pc-setup')")
        page.locator("#pc-full .pc-rs-add").dispatch_event("click")
        for typed, text in (("nope", "No daily prices for NOPE."), ("busy", "BUSY didn't load"), ("new", "no prices on this chart's days"), ("avgo", "this chart")):
            _type(page, typed)
            _says(page, text)
        assert page.evaluate("localStorage.getItem('fvt_rs_own_v1')") is None
        _type(page, "mu")
        page.wait_for_selector("#rs-own", state="detached")
        assert _on(page, "pc-full", "own") == "MU"

        page.locator("#pc-full .pc-rs-add").dispatch_event("click")        # Esc and Back close the box, not the chart
        page.locator("#rs-own .rs-own-pick").wait_for(state="attached")
        page.keyboard.press("Escape")
        page.wait_for_selector("#rs-own", state="detached")
        page.locator("#pc-full .pc-rs-add").dispatch_event("click")
        page.evaluate("history.back()")
        page.wait_for_selector("#rs-own", state="detached")
        assert page.locator("#chart-full").count() == 1
        page.keyboard.press("Escape")
        page.wait_for_selector("#chart-full", state="detached")
        assert _loc(page, ".pc-rs-cap").inner_text() != cap                # MU's prices, not SPY's under MU's name

        page.reload()
        _search(page, "NVDA", "vs 50MA")
        assert _on(page, "pc-setup", "own") == "MU"
        _loc(page, ".pc-rs-add").dispatch_event("click")                  # SPY typed by hand is the SPY pill, and MU stays one tap away
        _type(page, "SPY")
        assert _on(page, "pc-setup", "spy") == "SPY"
        assert _loc(page, ".pc-rs-bench-opt[data-kind='own']").inner_text() == "MU"
    _run(check, _lookup_any)


def test_a_saved_ticker_with_no_shared_days_falls_back_and_keeps_the_pills():
    def check(page, _):
        _mine(page)
        page.evaluate("localStorage.setItem('fvt_rs_own_v1', '[\"NEW\"]'); localStorage.setItem('fvt_rs_bench_v1', 'own')")
        page.reload()
        _search(page, "AVGO", "vs 50MA")
        page.wait_for_function("(document.querySelector('#pc-setup .pc-rs-cap') || {textContent: ''}).textContent.includes('(NEW no prices on these days)')")
        assert _loc(page, ".pc-rs-add").count() == 1 and _loc(page, ".pc-rs-ema-line").count() == 1
    _run(check, _lookup_any)
