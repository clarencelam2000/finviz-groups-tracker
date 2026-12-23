"""TRADE-FILLS (2026-12-23, #670): the owner's real sales on a Positions card.

Node: shares held, $ and R with recorded sales. Playwright: the editor, what it sends, and errors."""
import json
import shutil
import subprocess

import pytest
from playwright.sync_api import sync_playwright

from tests.test_pwa_card_chart import HTML
from tests.test_pwa_lookup_setup import _bars
from tests.test_pwa_positions import _base_routes, _boot, _closed_row, _mock_worker, _pos_row, server, wait_html, wait_until  # noqa: F401

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [f, row] = JSON.parse(process.argv[2]);
let code = '';
for (const n of ['posDerive', 'posClosedOutcome']) { const i = src.indexOf('\n    function ' + n + '('); code += src.slice(i, src.indexOf('\n    }\n', i) + 7); }
console.log(JSON.stringify(eval(code + ';' + f)(row)));
"""
ROW = {"entry_price": 100, "initial_stop": 95, "current_stop": 95, "initial_qty": 40, "remaining_qty": 30, "exit_price": 90, "last_close": 110}


def _js(f, row):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    return json.loads(subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([f, row])], capture_output=True, text=True, check=True).stdout)


def test_shares_dollars_and_r_use_your_sales_once_recorded():
    d = _js("posDerive", ROW)
    assert d["qty"] == 30 and d["real"] is False and d["banked"] == 0
    out = _js("posClosedOutcome", ROW)
    assert out["usd"] == -300 and out["r"] == -2                       # as before: the shares the rule left
    mine = {**ROW, "sales": {"trims": [["2026-12-02", 110, 10], ["2026-12-03", 120, 10]], "exit_date": None, "rev": 1}}
    d = _js("posDerive", mine)
    assert d["qty"] == 20 and d["banked"] == 300 and d["unrealized"] == 200
    out = _js("posClosedOutcome", mine)
    assert out["usd"] == 100 and out["r"] == 0.5                       # 300 - 200, over 40 x 5
    none = _js("posClosedOutcome", {**ROW, "sales": {"trims": [], "exit_date": None, "rev": 1}})
    assert none["usd"] == -400 and none["r"] == -2                     # you sold nothing early: all 40


def _open(p, rows, answer, sent):
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 320, "height": 800})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    _base_routes(page)
    page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*",
               lambda r: r.fulfill(body=json.dumps({"symbol": "X", "bars": _bars()}), content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}))
    _mock_worker(page, positions_rows=rows)

    def sales(route, request):
        if request.method == "OPTIONS":
            route.fulfill(status=204, headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"})
            return
        sent.append((request.url.split("/positions/")[1], json.loads(request.post_data)))
        status, body = answer(len(sent))
        route.fulfill(status=status, body=json.dumps(body), content_type="application/json", headers={"Access-Control-Allow-Origin": "*"})
    page.route("**/positions/*/sales", sales)
    _boot(page, signed_in=True)
    page.click("[data-tab='positions']")
    return browser, page, errs


def test_record_a_sale_from_the_rule_trim_and_keep_it_after_an_error(server):  # noqa: F811
    row = _pos_row(entry_date="2026-08-03", remaining_qty=22.5, last_close=148.7, story={"stops": [], "trims": [["2026-08-12", 160.5, 7]]})
    sent = []
    ok = {"ok": True, "sales": {"trims": [["2026-08-12", 159.8, 10]], "exit_date": None, "rev": 9}}
    with sync_playwright() as p:
        browser, page, errs = _open(p, [row], lambda n: (409, {"error": "changed on another device, reload"}) if n == 1 else (200, ok), sent)
        wait_html(page, "#positions-content", "My sales")
        assert "Rule trim" in page.inner_text(".pos-chips") and "not recorded" in page.inner_text("#positions-content")
        page.locator(".pos-sales-open").dispatch_event("click")
        page.locator(".pos-sales-rule").dispatch_event("click")
        assert page.get_by_label("Sale 1 date").input_value() == "2026-08-12"
        page.locator(".pos-sales-save").dispatch_event("click")
        assert "needs a date, a price and shares" in page.inner_text(".pos-sales-err") and sent == []
        page.get_by_label("Sale 1 price").fill("159.8")
        page.get_by_label("Sale 1 shares").fill("10")
        page.locator(".pos-sales-save").dispatch_event("click")
        wait_html(page, "#positions-content", "changed since you opened it (no sales on file)")
        assert page.get_by_label("Sale 1 shares").input_value() == "10"           # nothing typed is lost
        page.locator(".pos-sales-save").dispatch_event("click")
        wait_html(page, "#positions-content", "1 recorded")
        assert sent[1] == ("t1/sales", {"trims": [{"date": "2026-08-12", "price": 159.8, "qty": 10}], "rev": 0})
        chips = page.inner_text(".pos-chips")
        assert "Sold 10 sh" in chips and "20 of 30 held" in chips and "Rule trim" not in chips and errs == []
        browser.close()


def test_closed_trade_records_the_sale_date_and_no_early_sales(server):  # noqa: F811
    row = _closed_row(entry_date="2026-08-03", exit_price=150, exit_signal_date="2026-08-14", remaining_qty=20,
                      sales={"trims": None, "exit_date": None, "rev": 0})
    sent = []
    ok = {"ok": True, "sales": {"trims": [], "exit_date": "2026-08-17", "rev": 3}}
    fixed = []
    with sync_playwright() as p:
        browser, page, errs = _open(p, [row], lambda n: (200, ok), sent)
        wait_html(page, "#positions-content", "My sales")
        assert "trim rule" in page.inner_text("#positions-content")
        page.locator(".pos-sales-open").dispatch_event("click")
        page.locator(".pos-sales-exit").fill("2026-08-17")
        page.locator(".pos-sales-none").check()
        page.route("**/positions/*/correct-exit", lambda r, q: (fixed.append(json.loads(q.post_data or "null")), r.fulfill(
            body='{"position":{}}', content_type="application/json", headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"})))
        page.get_by_label("Exit price").fill("151")
        page.locator(".pos-sales-save").dispatch_event("click")
        wait_html(page, "#positions-content", "no early sales")
        assert sent == [("t1/sales", {"trims": [], "rev": 0, "exit_date": "2026-08-17"})]
        text = page.inner_text("#positions-content")
        assert "closed Aug 17" in text and "+$246.60" in text and {"exit_price": 151} in fixed and "trim rule" not in text and errs == []   # 30 x 8.22
        browser.close()


def test_confirming_an_exit_can_carry_the_sale_date(server):  # noqa: F811
    row = _pos_row(state="closing", entry_date="2026-08-03", expected_exit_price=140, exit_signal_date="2026-08-14", exit_reason="stop_hit")
    got = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _base_routes(page)
        _mock_worker(page, positions_rows=[row], confirm_capture=got)
        _boot(page, signed_in=True)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "Needs your confirmation")
        page.evaluate("posToggleStrip()")
        page.locator(".pos-sold-on").fill("2026-08-17")
        page.evaluate("posToggleStrip()")
        assert "Aug 17" in page.locator(".pos-sold-btn").inner_text()                  # one tap sends the day too
        page.locator(".pos-sold-btn").dispatch_event("click")
        wait_until(page, lambda: len(got) == 1)
        assert got[0] == ("t1", {"exit_date": "2026-08-17"})
        browser.close()


def test_the_sale_date_alone_leaves_the_sales_unrecorded(server):  # noqa: F811
    sent = []
    row = _closed_row(entry_date="2026-08-03", exit_price=150, exit_signal_date="2026-08-14", remaining_qty=20)
    with sync_playwright() as p:
        browser, page, errs = _open(p, [row], lambda n: (200, {"ok": True, "sales": {"trims": None, "exit_date": "2026-08-17", "rev": 1}}), sent)
        wait_html(page, "#positions-content", "My sales")
        page.locator(".pos-sales-open").dispatch_event("click")
        page.locator(".pos-sales-exit").fill("2026-08-17")
        page.locator(".pos-sales-save").dispatch_event("click")
        wait_html(page, "#positions-content", "rest sold Aug 17")
        assert sent[0][1]["trims"] is None and "trim rule" in page.inner_text("#positions-content") and errs == []
        browser.close()
