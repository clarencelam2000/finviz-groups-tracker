"""CHART-LEGEND-FOLD (2026-12-22): the chart's line switches fold behind the Lines button."""
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_weekly import _loc
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search


def test_folded_lists_what_is_drawn_and_lines_opens_the_switches():
    def check(page, _):
        _search(page, "AVGO", "vs 50MA")
        text = lambda: _loc(page, ".pc-legend").inner_text()
        folded = text()
        assert "21EMA" in folded and "9EMA" not in folded                         # drawn = listed, off = not
        assert [_loc(page, f".pc-ov-{k}").count() for k in ("rsi", "macd", "gaps", "ema9")] == [1, 1, 0, 0]
        _loc(page, ".pc-lines").dispatch_event("click")
        assert _loc(page, ".pc-lines").get_attribute("aria-expanded") == "true"
        assert _loc(page, ".pc-ov-gaps").count() == 1
        _loc(page, ".pc-ov-gaps").dispatch_event("click")                         # off, still open
        assert _loc(page, ".pc-ov-gaps").get_attribute("aria-pressed") == "false"
        _loc(page, ".pc-ov-ema9").dispatch_event("click")
        _loc(page, ".pc-lines").dispatch_event("click")
        assert "Gaps" not in text() and "9EMA" in text() and _loc(page, ".pc-ema9").count() == 1
    _run(check, _lookup_any)


def test_a_line_that_is_on_but_not_drawn_is_not_listed():
    def check(page, _):
        _search(page, "AVGO", "vs 50MA")
        for r in ("1M", "3M", "1Y"):
            page.evaluate(f"__priceChartRange('pc-setup','{r}')")
            text = _loc(page, ".pc-legend").inner_text()
            for word, mark in (("7+ ATR", ".pc-ext-dot"), ("MA tags", ".pc-tag"), ("RMVP", ".pc-rmvp"), ("Gaps", ".pc-gap")):
                assert (word in text) == (_loc(page, mark).count() > 0), (r, word)
        assert _loc(page, ".pc-lines").bounding_box()["height"] >= 24
    _run(check, _lookup_any)


def test_small_buttons_keep_their_24px_hit_box():
    """TAP-24: one CSS rule covers these; a line pasted into its selector list once cut four of them off (2026-12-28)."""
    def check(page, _):
        got = page.evaluate("""() => ['why-link', 'ai-brief-label', 'market-strip-open', 'chart-flip-btn', 'pc-range', 'pc-lines', 'pc-ov', 'tape-cell-clear', 'tap'].map(c => {
            const b = document.createElement('button'); b.className = c; document.body.append(b);
            const s = getComputedStyle(b), r = [c, s.minHeight, s.minWidth]; b.remove(); return r; })""")
        assert [x for x in got if x[1:] != ["24px", "24px"]] == []
    _run(check, _lookup_any)
