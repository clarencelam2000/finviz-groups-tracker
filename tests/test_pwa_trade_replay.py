"""TRADE-REPLAY (2026-12-23): closed trades have a chart, and Replay follows the real trade from its buy day.

Node: what was known on a day (pcStoryCut), the trade's line (pcTradeAt / pcTradeAtText), the sale, split check.
Playwright: closed card chart, and the replay from the card."""
import json
import re
import shutil
import subprocess

import pytest
from playwright.sync_api import sync_playwright

from tests.test_pwa_card_chart import HTML
from tests.test_pwa_lookup_setup import _bars
from tests.test_pwa_positions import _base_routes, _boot, _closed_row, _mock_worker, _pos_row, server, wait_html  # noqa: F401

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const c of ['_setupFmtD', 'PC_STORY_FIT_X']) code += src.match(new RegExp('\\n    (const ' + c + ' = [^\\n]*;)'))[1] + '\n';
for (const f of ['pcSigned', 'posEtDate', 'posStory', 'posStoryExit', 'pcStoryOnBars', 'pcExitWord', 'pcTradeNo', 'pcStoryFits', 'pcStoryCut', 'pcTradeWhole', 'pcTradeAt', 'pcTradeAtText']) {
  const i = src.indexOf('\n    function ' + f + '('), one = src.slice(i + 1, src.indexOf('\n', i + 1));
  code += one.trimEnd().endsWith('}') ? one + '\n' : src.slice(i, src.indexOf('\n    }\n', i) + 7);
}
console.log(JSON.stringify(eval(code + ';' + call)(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([call, list(args)])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


D = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08"]
BARS = {"d": D, "c": [99, 101, 105, 112, 108, 90], "h": [100, 102, 106, 113, 110, 95], "l": [98, 99, 103, 108, 106, 89]}
ROW = {"state": "closed", "entry_price": 100, "initial_stop": 95, "entry_date": D[1], "exit_price": 107.5, "exit_signal_date": D[4], "closed_at": D[4] + "T22:00:00Z",
       "story": {"stops": [[D[2], 97], [D[3], 103]], "trims": [[D[3], 110, 7]]}}


def test_each_day_shows_only_what_was_known():
    st = _js("posStory", ROW)
    assert st["exit"] == {"d": D[4], "p": 107.5, "c": D[4], "auto": False}
    st = _js("pcStoryOnBars", BARS, st)
    assert (st["exit"]["d"], st["exit"]["how"]) == (D[4], "day")
    assert _js("pcStoryCut", st, D[0]) is None
    buy = _js("pcStoryCut", st, D[1])
    assert buy["stops"] == [[D[1], 95]] and buy["trims"] == [] and buy["exit"] is None
    assert _js("pcStoryCut", st, D[4])["exit"]["p"] == 107.5

    def say(day, came_from):
        return _js("((b, st, d, f) => pcTradeAtText(st, pcTradeAt(b, st, d, f)))", BARS, st, day, came_from)
    assert say(D[0], D[0]) == "Before your buy"
    assert say(D[1], D[0]) == "Bought 12/2 at 100.00 · buy day · closed +0.2R · app stop 95.00"
    assert say(D[2], D[1]) == "Bought 12/2 at 100.00 · 1 session · now +1.0R · app stop moved to 97.00 · best close +1.0R"
    assert say(D[3], D[2]) == "Bought 12/2 at 100.00 · 2 sessions · now +2.4R · rule trim 12/4 at 110.00, +2.0R · app stop moved to 103.00 · best close +2.4R"
    # Sold: the close after it (90) changes nothing.
    sold = "Bought 12/2 at 100.00 · sold 12/7 at 107.50: +1.5R · best close +2.4R"
    assert say(D[4], D[3]) == sold and say(D[5], D[4]) == sold
    # A jump names the trim it passed.
    assert "rule trim 12/4" in say(D[4], D[1])


def test_the_sale_day_and_price():
    out = lambda **k: _js("posStory", {**ROW, **k})["exit"]
    assert out(exit_signal_date=None, closed_at="2026-12-09T01:30:00Z")["d"] == "2026-12-08"      # evening ET
    x = out(exit_price=None, expected_exit_price=104)
    assert x["p"] == 104 and x["auto"] is True and out(confirmation_status="auto")["auto"] is True
    assert out(state="closing") is None and out(state="managing") is None
    assert out(exit_price=None, expected_exit_price=None) is None


def test_no_r_without_a_first_stop_and_no_trade_across_a_split():
    st = _js("posStory", {**ROW, "initial_stop": None})
    text = _js("((b, st, d, f) => pcTradeAtText(st, pcTradeAt(b, st, d, f)))", BARS, st, D[4], D[3])
    assert text.startswith("Bought 12/2 at 100.00 · sold 12/7 at 107.50") and "R" not in text and "null" not in text and "NaN" not in text
    fits = lambda e: _js("pcStoryFits", BARS, {"entry": e, "d0": D[1]})
    assert fits(100) and fits(110) and not fits(400) and not fits(25)
    assert not fits(150) and not fits(125) and not fits(67)                                         # 3-for-2, 5-for-4, 2-for-3
    assert _js("pcStoryFits", BARS, {"entry": 400, "d0": "2025-01-02"})                            # before the bars: can't tell


def test_a_fill_after_the_signal_goes_on_the_day_that_traded_there():
    def say(day, came_from=D[0], **k):
        st = _js("pcStoryOnBars", BARS, _js("posStory", {**ROW, "story": None, "exit_signal_date": D[3], "closed_at": D[5] + "T22:00:00Z", **k}))
        return _js("((b, st, d, f) => pcTradeAtText(st, pcTradeAt(b, st, d, f)))", BARS, st, day, came_from)
    assert say(D[3]) == "Bought 12/2 at 100.00 · 2 sessions · now +2.4R · exit signal 12/4 · best close +2.4R"
    assert say(D[4]) == "Bought 12/2 at 100.00 · exit signal 12/4, sold 12/7 at 107.50: +1.5R · best close +2.4R"
    # A stop hit confirmed days later stays on its own day.
    assert "· sold 12/4 at 109.00: +1.8R" in say(D[3], exit_price=109)
    assert "exit_signal" not in say(D[4], exit_price=70) and "sold at 70.00 (day unclear, confirmed 12/8)" in say(D[5], exit_price=70)
    assert "modeled exit 12/4 at 107.50" in say(D[3], confirmation_status="auto")


def test_trades_that_cannot_be_followed():
    no = lambda d0: _js("pcTradeNo", D, {"d0": d0})
    assert no(D[1]) == "" and no(D[5]) == no("2026-12-09") == "No session after your buy yet"
    assert no("2026-11-02") == no(D[0]) == "Bought before this chart starts"


def _trade(b, i, out, **k):
    e = b["c"][i]
    k = {"closed_at": b["d"][out] + "T22:00:00Z", **k}
    return dict(entry_price=e, initial_stop=e - 5, entry_date=b["d"][i], exit_price=b["c"][out], exit_signal_date=b["d"][out],
                story={"stops": [[b["d"][i + 5], e + 1]], "trims": [[b["d"][i + 8], b["c"][i + 8], 7]]}, **k)


def _open(p, rows):
    b = _bars()
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 393, "height": 800})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    _base_routes(page)
    page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*",
               lambda r: r.fulfill(body=json.dumps({"symbol": "X", "bars": b}), content_type="application/json",
                                   headers={"Access-Control-Allow-Origin": "*"}))
    _mock_worker(page, positions_rows=rows)
    _boot(page, signed_in=True)
    page.click("[data-tab='positions']")
    return browser, page, errs


def test_closed_card_chart_and_replay_from_the_buy_day(server):  # noqa: F811
    b = _bars()
    i = len(b["d"]) - 30
    with sync_playwright() as p:
        browser, page, errs = _open(p, [_closed_row(**_trade(b, i, i + 12))])
        wait_html(page, "#positions-content", "Replay trade")
        assert page.locator("#pc-pos-t1").count() == 0                          # shut until asked for
        page.locator("#pos-chart-wrap-t1 .chart-toggle-bar").dispatch_event("click")
        card = page.locator("#pc-pos-t1")
        card.locator(".pc-story-S").wait_for(state="attached")
        assert card.locator(".pc-story-B").count() == 1 and card.locator(".pc-story-T").count() == 1

        full = lambda sel: page.locator("#chart-full " + sel)
        trade = lambda: full(".pc-replay-trade").inner_text()
        # A redraw of the tab while the prices load doesn't lose the tap.
        page.evaluate("document.querySelector('.pos-replay').click(); document.querySelector('.pos-replay').outerHTML += ''")
        full(".pc-replay-trade").wait_for(state="attached")
        assert "buy day" in trade() and "29 hidden" in full(".pc-replay-read").inner_text()
        assert [full(".pc-story-" + x).count() for x in "BTS"] == [1, 0, 0]
        assert full(".pc-tool-ruler").count() == 0 and full(".pc-replay-dice").count() == 0
        page.evaluate("__pcReplayStep(5)")
        assert "5 sessions" in trade() and "stop moved to" in trade()
        page.evaluate("__pcReplayStep(5)")
        assert "rule trim" in trade() and [full(".pc-story-" + x).count() for x in "BTS"] == [1, 1, 0]
        page.evaluate("__pcReplayStep(5)")
        # 12 sessions x 0.5 over a 5-point first risk
        assert re.search(r"sold .*: \+1\.2R", trade()) and full(".pc-story-S").count() == 1
        full(".pc-replay-buy").dispatch_event("click")
        assert "buy day" in trade() and full(".pc-story-S").count() == 0
        page.evaluate("__pcReplayStep(-1)")
        assert trade() == "Before your buy" and full(".pc-story-B").count() == 0
        page.evaluate("__pcFullClose()")
        assert card.locator(".pc-story-S").count() == 1 and errs == []
        browser.close()


def test_replay_from_an_open_card_with_its_chart_shut_and_after_a_split(server):  # noqa: F811
    b = _bars()
    i = len(b["d"]) - 30
    live = {k: v for k, v in _trade(b, i, i + 12).items() if not k.startswith("exit")}
    with sync_playwright() as p:
        browser, page, errs = _open(p, [_pos_row(**live), _closed_row(**{**_trade(b, i, i + 12), "entry_price": 4000, "initial_stop": 3900}, trade_id="t2")])
        page.locator("#pc-pos-t1 .pc-story-B").wait_for(state="attached")
        page.locator("#pos-chart-wrap-t1 .chart-toggle-bar").dispatch_event("click")
        page.locator(".pos-replay[data-trade='t1']").dispatch_event("click")
        page.locator("#chart-full .pc-replay-trade").wait_for(state="attached")
        assert "buy day" in page.locator("#chart-full .pc-replay-trade").inner_text()
        page.evaluate("__pcFullClose()")
        page.locator(".pos-replay[data-trade='t2']").dispatch_event("click")
        page.wait_for_function("document.querySelector(\".pos-replay[data-trade='t2']\").innerText.includes('split')")
        assert page.locator("#chart-full").count() == 0
        # A redraw keeps the reason; bought on the last bar says so on the card, without opening the chart.
        page.evaluate("posToggleClosed()")
        assert "split" in page.locator(".pos-replay[data-trade='t2']").inner_text()
        page.locator("#pos-chart-wrap-t2 .chart-toggle-bar").dispatch_event("click")
        page.locator("#pos-chart-wrap-t2 .pc-story-off").wait_for(state="attached")
        assert page.locator("#pc-pos-t2 .pc-story-B").count() == 0 and errs == []
        browser.close()


def test_bought_on_the_last_bar_says_so_and_full_screen_replays_as_usual(server):  # noqa: F811
    b = _bars()
    with sync_playwright() as p:
        browser, page, errs = _open(p, [_pos_row(entry_price=b["c"][-1], initial_stop=b["c"][-1] - 5, entry_date=b["d"][-1], story={"stops": [], "trims": []})])
        page.locator("#pc-pos-t1 .pc-story-B").wait_for(state="attached")
        page.locator(".pos-replay").dispatch_event("click")
        page.wait_for_function("document.querySelector('.pos-replay').innerText.includes('No session after your buy yet')")
        assert page.locator("#chart-full").count() == 0
        page.evaluate("__pcFull('pc-pos-t1');__pcReplay()")
        assert "40 hidden" in page.locator("#chart-full .pc-replay-read").inner_text()
        assert page.locator("#chart-full .pc-replay-dice").count() == 1 and page.locator("#chart-full .pc-story-B").count() == 0
        assert errs == []
        browser.close()


def test_the_sale_shows_on_its_day_when_it_gapped_under_everything(server):  # noqa: F811
    b = _bars()
    i = len(b["d"]) - 15
    b_gap = {k: list(v) for k, v in b.items()}
    for k in "ohlc":
        b_gap[k][i + 6:] = [x * 0.6 for x in b[k][i + 6:]]
    row = {**_trade(b, i, i + 5), "exit_price": round(b_gap["c"][i + 6], 2), "closed_at": b["d"][i + 6] + "T22:00:00Z", "story": {"stops": [], "trims": []}}
    with sync_playwright() as p:
        browser, page, _ = _open(p, [_closed_row(**row)])
        page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*",
                   lambda r: r.fulfill(body=json.dumps({"symbol": "X", "bars": b_gap}), content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}))
        page.locator(".pos-replay").dispatch_event("click")
        page.locator("#chart-full .pc-replay-trade").wait_for(state="attached")
        page.evaluate("__priceChartRange('pc-full','1M');__pcReplayStep(5)")
        assert page.locator("#chart-full .pc-story-S").count() == 0 and "exit signal" in page.locator("#chart-full .pc-replay-trade").inner_text()
        page.evaluate("__pcReplayStep(1)")
        assert page.locator("#chart-full .pc-story-S").count() == 1 and "sold" in page.locator("#chart-full .pc-replay-trade").inner_text()
        browser.close()


def test_your_sales_replace_the_rule_trims_and_the_sale_date_wins():
    mine = {**ROW, "initial_qty": 40, "exit_signal_date": D[3], "closed_at": D[5] + "T22:00:00Z",
            "sales": {"trims": [[D[2], 104, 10]], "exit_date": D[4], "rev": 5}}
    st = _js("pcStoryOnBars", BARS, _js("posStory", mine))
    say = lambda day, frm: _js("((b, st, d, f) => pcTradeAtText(st, pcTradeAt(b, st, d, f)))", BARS, st, day, frm)
    assert "sold 10 on 12/3 at 104.00, +0.8R" in say(D[2], D[1]) and "rule trim" not in say(D[3], D[1])
    # (10 x 4 + 30 x 7.5) over 40 shares x a 5-point risk
    assert "exit signal 12/4, sold 12/7 at 107.50: +1.5R · whole trade +1.3R" in say(D[4], D[3])
    # No sale date: the rest was sold on or after the last early sale, and nothing is told before its day.
    late = {**mine, "exit_price": 109, "sales": {"trims": [[D[4], 107, 10]], "exit_date": None, "rev": 5}}
    st = _js("pcStoryOnBars", BARS, _js("posStory", late))
    assert st["exit"]["d"] == D[4] and "whole" not in say(D[3], D[2]) and "sold" not in say(D[3], D[2])
    none = _js("posStory", {**ROW, "sales": {"trims": [], "exit_date": None, "rev": 1}})
    assert none["trims"] == [] and none["real"] is True


def test_your_broker_stop_shows_in_the_replay_from_its_day():
    row = {**ROW, "state": "managing", "broker": {"own": 99, "date": D[3], "fresh": True, "stops": [[D[3], 99]]}}
    st = _js("posStory", row)
    say = lambda day, frm: _js("((b, st, d, f) => pcTradeAtText(st, pcTradeAt(b, st, d, f)))", BARS, st, day, frm)
    assert "your stop 99.00" in say(D[3], D[2]) and "your stop 99" not in say(D[2], D[1])
    assert _js("pcStoryCut", st, D[2])["mine"] == [[D[1], 95]] and _js("posStory", ROW)["mine"] is None
