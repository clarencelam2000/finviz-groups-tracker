"""LAYER-ORDER (2026-12-31): whatever opened last is on top. The Everything sheet and the Guide used to
open under the flipper and the full-screen chart, so a tap on a chart seemed to do nothing."""
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_lookup_setup import _lookup_any, _run, _search

# Tailwind is stubbed in this harness: just the layout rules that decide what covers what.
_CSS = (".fixed{position:fixed}.absolute{position:absolute}.inset-0{top:0;right:0;bottom:0;left:0}.hidden{display:none!important}"
        ".overflow-y-auto{overflow-y:auto}.translate-y-full{transform:translateY(100%)}"
        "#peek-sheet,#hub-sheet{left:0;right:0;bottom:0;height:75vh}")

# What a finger in the middle of the lower half of the screen would actually touch.
_HIT = """() => {
  const e = document.elementFromPoint(innerWidth / 2, innerHeight * 0.6);
  const l = e && e.closest('#intro-overlay,#peek-overlay,#hub-overlay,#chart-flip,#chart-full,#wn-story,#qs-overlay');
  return l ? l.id : null;
}"""


def _top(page, layer):
    page.wait_for_function(f"({_HIT})() === '{layer}'")
    page.wait_for_timeout(350)   # the slide
    assert page.evaluate(_HIT) == layer


def test_a_sheet_opened_from_a_chart_is_on_top_and_back_closes_it_first():
    def check(page, _):
        page.add_style_tag(content=_CSS)
        _search(page, "AVGO", "vs 50MA")
        page.evaluate("__pcFull('pc-setup')")
        _top(page, "chart-full")
        page.wait_for_selector("#chart-full .pc-full-all:not(.hidden)")
        page.locator("#chart-full .pc-full-all").dispatch_event("click")        # its own ◎
        _top(page, "peek-overlay")
        page.keyboard.press("Escape")
        _top(page, "chart-full")
        page.locator("#chart-full .pc-replay-btn").dispatch_event("click")       # a replay hides the future, ◎ included
        page.wait_for_selector("#chart-full .pc-full-all", state="hidden")
        page.locator("#chart-full .pc-replay-btn").dispatch_event("click")
        for opener, layer in (("__stockSignals('AVGO')", "peek-overlay"), ("__openHub('guide', 'every_signal')", "hub-overlay")):
            for close in ("page.keyboard.press('Escape')", "page.evaluate('history.back()')"):
                page.evaluate(opener)
                _top(page, layer)
                eval(close)
                _top(page, "chart-full")
        # A sheet opened over the Guide opened over the chart: the last one wins, whichever it is.
        page.evaluate("__openHub('guide')")
        _top(page, "hub-overlay")
        page.evaluate("__stockSignals('AVGO')")
        _top(page, "peek-overlay")
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        # The replayed intro over a chart: keys don't reach the chart, and Back closes the intro.
        page.evaluate("showIntroOverlay()")
        _top(page, "intro-overlay")
        page.keyboard.press("Escape")
        assert page.locator("#chart-full").count() == 1
        page.evaluate("history.back()")
        _top(page, "chart-full")
        page.evaluate("__stockSignals('AVGO')")
        _top(page, "peek-overlay")
        # Leaving for another screen from the sheet takes the chart away too.
        page.evaluate("__sigGo('today', 'today-billboard')")
        page.wait_for_selector("#chart-full", state="detached")

    _run(check, _lookup_any)


def test_the_flipper_guide_and_search_stack_in_the_order_opened():
    def check(page, _):
        page.add_style_tag(content=_CSS)
        page.evaluate("__openHub('guide')")
        _top(page, "hub-overlay")
        page.evaluate("__openSignals()")
        _top(page, "peek-overlay")
        page.evaluate("history.back()")
        _top(page, "hub-overlay")

    _run(check, _lookup_any)


def test_a_drag_down_inside_a_sheet_is_not_pull_to_refresh():
    drag = """sel => {
      const el = document.querySelector(sel), fire = (type, y) => { const e = new Event(type, { bubbles: true });
        Object.defineProperty(e, 'touches', { value: [{ clientY: y }] }); el.dispatchEvent(e); };
      fire('touchstart', 100); fire('touchmove', 180);
      const h = document.getElementById('pull-indicator').style.height; fire('touchend', 180); return h; }"""

    def check(page, _):
        page.evaluate("window.scrollTo(0, 0)")
        assert page.evaluate(drag, "#tab-bar") == "36px"        # the page itself still pulls
        page.evaluate("__openSignals()")
        assert page.evaluate(drag, "#peek-body") in ("", "0px")

    _run(check, _lookup_any)
