"""TRADE-STOPS (2026-12-23, #670): the owner's real broker stop on a Positions card.

Node: risk figures with an own stop, and the to-do list. Playwright: the editor, the card and the chart line."""
import json

from playwright.sync_api import sync_playwright

from tests.test_pwa_lookup_setup import _bars
from tests.test_pwa_my_sales import _js
from tests.test_pwa_positions import _base_routes, _boot, _mock_worker, _pos_row, server, wait_html  # noqa: F401

ROW = {"entry_price": 100, "initial_stop": 95, "current_stop": 104, "initial_qty": 10, "remaining_qty": 10, "last_close": 110, "state": "managing"}


def _own(price, fresh):
    return {**ROW, "broker": {"at": price, "date": "2026-12-03", "fresh": fresh, "stops": [["2026-12-03", price]]}}


def test_risk_uses_your_stop_and_the_app_keeps_its_own():
    d = _js("posDerive", ROW)
    assert (d["curStop"], d["openRisk"], d["lockedIn"], d["pending"]) == (104, 60, 40, True)
    d = _js("posDerive", _own(98, True))
    assert (d["curStop"], d["appStop"], d["openRisk"], d["riskFree"], d["lockedIn"], d["pending"]) == (98, 104, 120, False, 0, False)
    assert _js("posDerive", _own(98, False))["pending"] is True                  # the app moved again: back on the to-do list
    d = _js("posDerive", _own(105, False))                                        # yours is tighter: nothing to do
    assert (d["curStop"], d["pending"]) == (105, False)
    d = _js("posDerive", _own(104, False))                                        # the app caught up with yours
    assert (d["ownStop"], d["acked"], d["pending"]) == (False, True, False)
    closed = _js("posDerive", {**_own(98, True), "state": "closed"})
    assert closed["curStop"] == 104 and closed["ownStop"] is False


def test_set_my_stop_then_back_to_the_apps(server):  # noqa: F811
    b = _bars()
    i = len(b["d"]) - 30
    e = b["c"][i]
    row = _pos_row(entry_date=b["d"][i], entry_price=e, initial_stop=e - 5, current_stop=e - 2, last_close=b["c"][-1],
                   story={"stops": [[b["d"][i + 5], e - 2]], "trims": []}, stop_ack_value=None)
    mine = round(e - 3, 2)
    sent = []
    cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}

    def answer():
        def go(route, request):
            own = json.loads(request.post_data)["price"] if request.method != "OPTIONS" else 0
            if own:
                sent.append(json.loads(request.post_data))
            route.fulfill(content_type="application/json", headers=cors, body=json.dumps(
                {"ok": True, "current_stop": e - 2, "stop_ack_value": None if own == mine else e - 2,
                 "broker": {"at": own, "date": b["d"][-5], "fresh": True, "stops": [[b["d"][-8], mine], [b["d"][-5], own]]}}))
        return go
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 320, "height": 800})
        errs = []
        page.on("pageerror", lambda x: errs.append(str(x)))
        _base_routes(page)
        page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*",
                   lambda r: r.fulfill(body=json.dumps({"symbol": "X", "bars": b}), content_type="application/json", headers=cors))
        _mock_worker(page, positions_rows=[row])
        page.route("**/positions/t1/stop", answer())
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        page.locator("#pc-pos-t1 .pc-story-stop").wait_for(state="attached")
        assert page.locator(".pc-story-mine").count() == 0 and "Update at your broker (1)" in page.inner_text("#positions-content")
        page.locator(".pos-stop-open").dispatch_event("click")
        page.get_by_label("My stop").fill("0")
        page.locator(".pos-stop-save").dispatch_event("click")
        assert "Enter a stop price" in page.inner_text(".pos-stop-err") and sent == []
        page.get_by_label("My stop").fill("9999")
        page.locator(".pos-stop-save").dispatch_event("click")
        assert "Tap Save again" in page.inner_text(".pos-stop-err") and sent == []
        page.get_by_label("My stop").fill(str(mine))
        page.locator(".pos-stop-save").dispatch_event("click")
        wait_html(page, "#positions-content", "· app's")
        assert sent == [{"price": mine, "seen": e - 2}]
        assert "My stop" in page.inner_text(".pos-levels") and "Update at your broker" not in page.inner_text("#positions-content")
        page.locator(".pc-story-mine").first.wait_for(state="attached")
        tops = page.eval_on_selector_all("#pc-pos-t1 .pc-level", "els => els.map(e => [e.textContent.split(' ')[0], parseFloat(e.style.top.slice(5))])")
        assert [t[0] for t in tops] == ["Entry", "App", "My"] and tops[1][1] - tops[0][1] >= 3 and tops[2][1] - tops[1][1] >= 3
        page.evaluate("__pcRulerToggle('pc-pos-t1')")
        assert page.locator("#pc-pos-t1").inner_html().count(str(mine)) > 1             # the ruler opens on your stop
        page.evaluate("__pcRulerToggle('pc-pos-t1')")
        page.locator(".pos-stop-open").dispatch_event("click")
        page.get_by_label("My stop").fill(str(round(e - 2, 2)))
        page.locator(".pos-stop-save").dispatch_event("click")
        wait_html(page, "#positions-content", "same as the app's")
        assert sent[1]["price"] == round(e - 2, 2) and "My stop" not in page.inner_text(".pos-levels") and errs == []
        browser.close()
