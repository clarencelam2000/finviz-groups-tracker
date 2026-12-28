"""CHART-EDGE-LINES (2026-12-28) in a browser: which charts draw tonight's tested entries, and the switch."""
import json
from datetime import datetime, timedelta

from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_weekly import CORS, _loc, _serve
from tests.test_pwa_lookup_setup import _bars, _lookup_any, _run, _search, _set_clock
from tests.test_pwa_watchlist import FAKE_TOKEN, _mock_worker


def _board(page):
    b = _bars()
    # The stub's bars end on a fixed day; the page's clock is set to the day after so that session is still ahead.
    c = b["c"][-1]
    row = {"t": "AVGO", "e": "st_b", "tag": "lead10|with", "d": b["d"][-1], "c": c, "st": "wait", "lv": c + 1, "left": 1, "gap": 0.5, "s": c - 1}
    body = json.dumps({"schema": 1, "date": b["d"][-1], "small_n": 30, "edges": {"st_b": {"name": "x", "entry": "over"}}, "rows": [row], "score": {}, "trades": []})
    page.route("**/edge_board.json", lambda r: r.fulfill(body=body, content_type="application/json"))
    _set_clock(page, datetime.fromisoformat(b["d"][-1]) + timedelta(hours=36))   # noon UTC the next day


def _open(page, sym):
    page.locator("[data-tab='lookup']").click()
    _search(page, sym, "vs 50MA")


def test_lines_and_switch_but_not_on_weekly_or_in_a_replay():
    def check(page, _):
        _board(page)
        _serve(page, {"ok": True}, [])
        page.reload()
        _open(page, "AVGO")
        _loc(page, ".pc-edge").wait_for(state="attached")
        assert _loc(page, ".pc-level").count() == 2 and "Tested +" in _loc(page, ".pc-edge").inner_text()
        # The words sit under the chart's buttons, so their late arrival can't move the chart.
        assert page.evaluate("""() => { const q = s => document.querySelector('#pc-setup ' + s);
            return !!(q('.pc-legend').compareDocumentPosition(q('.pc-edge')) & Node.DOCUMENT_POSITION_FOLLOWING); }""")
        _loc(page, ".pc-lines").dispatch_event("click")
        _loc(page, ".pc-ov-edge").dispatch_event("click")
        assert _loc(page, ".pc-edge").count() == 0 and _loc(page, ".pc-level").count() == 0
        assert "line-through" in _loc(page, ".pc-ov-edge").get_attribute("class")
        _loc(page, ".pc-ov-edge").dispatch_event("click")
        assert _loc(page, ".pc-edge").count() == 1
        page.evaluate("__pcFull('pc-setup')")
        assert _loc(page, ".pc-edge", "pc-full").count() == 1
        page.evaluate("__pcReplay()")
        assert _loc(page, ".pc-edge", "pc-full").count() == 0
        page.evaluate("__pcFullClose()")
        _loc(page, ".pc-week").dispatch_event("click")
        page.wait_for_function("document.querySelector('#pc-setup svg[aria-label^=Weekly]')")
        assert _loc(page, ".pc-edge").count() == 0
        _loc(page, ".pc-week").dispatch_event("click")
        _open(page, "NVDA")
        assert _loc(page, ".pc-edge").count() == 0 and _loc(page, ".pc-ov-edge").count() == 0
    _run(check, _lookup_any)


def test_no_lines_on_a_stock_you_hold():
    def check(page, _):
        _board(page)
        _mock_worker(page)
        page.route("**/positions**", lambda r: r.fulfill(content_type="application/json", body=json.dumps({"positions": [
            {"trade_id": "1", "ticker": "AVGO", "state": "open", "entry_price": 100, "initial_stop": 95, "initial_qty": 10, "entry_date": "2025-10-01"}]})))
        page.evaluate(f"localStorage.setItem('fv_pos_token','{FAKE_TOKEN}')")
        page.reload()
        page.locator("[data-tab='positions']").click()
        page.locator("text=AVGO").first.wait_for(state="attached")
        _open(page, "AVGO")
        page.wait_for_timeout(500)
        assert _loc(page, ".pc-read").count() == 1 and _loc(page, ".pc-edge").count() == 0
    _run(check, _lookup_any)


def test_1d_reads_today_from_its_own_bars_and_names_the_line():
    def check(page, _):
        _board(page)
        page.reload()
        _open(page, "AVGO")
        _loc(page, ".pc-edge").wait_for(state="attached")
        assert _loc(page, ".pc-edge-now").count() == 0
        b, day = _bars(), None
        c = b["c"][-1]
        day = page.evaluate("new Date().toISOString().slice(0, 10)")
        px = [c + 0.5, c + 2.5, c + 1.5, c + 2.2]
        for sym in ("AVGO", "SPY"):
            page.route(f"**/bars?t={sym}&tf=5", lambda r: r.fulfill(content_type="application/json", headers=CORS, body=json.dumps({
                "symbol": "X", "tf": "5", "day": day, "session": "regular", "prev": c, "npre": 0,
                "bars": {"d": [f"{day} 09:{m}" for m in (30, 35, 40, 45)], "o": px, "h": px, "l": px, "c": px, "v": [9] * 4}})))
        _loc(page, ".pc-day").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='5-minute price chart']", state="attached")
        assert "Traded over" in _loc(page, ".pc-edge-now").inner_text()           # the daily bars don't have today yet
        labels = " ".join(_loc(page, ".pc-level").all_inner_texts())
        assert "Break" in labels and "Prior high" not in labels
    _run(check, _lookup_any)


def test_the_live_edges_flip_draws_each_line_once():
    def check(page, _):
        _board(page)
        page.reload()
        page.locator("[data-tab='today']").click()
        page.locator("#today-edges .eb-flip").dispatch_event("click")
        _loc(page, ".pc-edge", "pc-flip").wait_for(state="attached")
        labels = _loc(page, ".pc-level", "pc-flip").all_inner_texts()
        assert len(labels) == 2 and "Break" in labels[0] + labels[1] and "Tested stop" in labels[0] + labels[1]
    _run(check, _lookup_any)
