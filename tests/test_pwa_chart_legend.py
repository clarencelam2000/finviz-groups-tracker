"""CHART-LEGEND-FOLD (2026-12-22): the chart's line switches fold behind the Lines button."""
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_weekly import _loc
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search


def test_folded_lists_what_is_drawn_and_lines_opens_the_switches():
    def check(page, _):
        _search(page, "AVGO", "vs 50MA")
        text = lambda: _loc(page, ".pc-legend").inner_text()
        height = lambda: _loc(page, ".pc-legend").bounding_box()["height"]
        folded, low = text(), height()
        assert "RMVP" in folded and "Gaps" in folded and "9EMA" not in folded     # on = listed, off = not
        assert [_loc(page, f".pc-ov-{k}").count() for k in ("rsi", "macd", "gaps", "ema9")] == [1, 1, 0, 0]
        _loc(page, ".pc-lines").dispatch_event("click")
        assert _loc(page, ".pc-lines").get_attribute("aria-expanded") == "true"
        assert _loc(page, ".pc-ov-gaps").count() == 1 and height() > low
        _loc(page, ".pc-ov-gaps").dispatch_event("click")                         # off, still open
        assert _loc(page, ".pc-ov-gaps").get_attribute("aria-pressed") == "false"
        _loc(page, ".pc-ov-ema9").dispatch_event("click")
        _loc(page, ".pc-lines").dispatch_event("click")
        assert "Gaps" not in text() and "9EMA" in text() and _loc(page, ".pc-ema9").count() == 1
    _run(check, _lookup_any)
