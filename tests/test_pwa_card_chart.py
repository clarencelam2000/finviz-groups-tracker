"""CARD-CHART (2026-12-15): "Show chart" on Picks / Morning / Watch / Positions cards opens the
native candle + RS line chart ("Quick chart") by default, with a saved switch to TradingView.
Positions draw the trade's entry and stop; Watch draws the owner's price level.

Node: cardChartId(), posChartLevels(), watchChartLevels() (pure).
Playwright: a Positions card's chart shows Entry/Stop lines; the TradingView pill swaps in the
iframe and is remembered for the next card chart.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server
from tests.test_pwa_lookup_setup import _bars
from tests.test_pwa_positions import FAKE_TOKEN, _base_routes, _mock_worker, _pos_row

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "docs" / "index.html"

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [funcs, call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const f of funcs) {
  const i = src.indexOf('\n    function ' + f + '(');
  const j = src.indexOf('\n    }\n', i);
  code += src.slice(i, j + 7);
}
const fn = eval(code + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    funcs = ["cardChartId", "posChartLevels", "watchChartLevels"]
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([funcs, call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_card_chart_id_is_dom_safe_and_keeps_surfaces_apart():
    assert _js("cardChartId", "pick", "BRK.B_0") == "pc-pick-BRK_B_0"
    assert _js("cardChartId", "watch", "AAPL") != _js("cardChartId", "morning", "AAPL")


def test_position_levels_use_current_stop_then_initial_and_skip_blanks():
    lv = _js("posChartLevels", {"entry_price": "142.78", "current_stop": 145.1, "initial_stop": 140.48})
    assert [(x["label"], x["p"]) for x in lv] == [("Entry", 142.78), ("Stop", 145.1)]
    lv = _js("posChartLevels", {"entry_price": 142.78, "current_stop": None, "initial_stop": 140.48})
    assert lv[1]["p"] == 140.48
    assert _js("posChartLevels", {"entry_price": None, "current_stop": "", "initial_stop": None}) == []


def test_watch_level_only_for_price_levels():
    assert _js("watchChartLevels", {"level_type": "above", "level_value": "55.5"}) == [
        {"p": 55.5, "label": "Your level", "cls": "text-amber-300"}]
    assert _js("watchChartLevels", {"level_type": "reclaim_20ma", "level_value": None}) == []
    assert _js("watchChartLevels", None) == []


@pytest.mark.functional
def test_position_card_chart_draws_entry_and_stop_and_remembers_tradingview():
    server = start_static_server(ROOT / "docs")
    calls = []

    def bars_route(route):
        sym = route.request.url.split("t=")[-1]
        calls.append(sym)
        route.fulfill(body=json.dumps({"symbol": sym, "bars": _bars()}), content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"})

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            _base_routes(page)
            _mock_worker(page, positions_rows=[_pos_row(ticker="EOG", entry_price=175.0, current_stop=170.0,
                                                        initial_stop=168.0, last_close=179.5)])
            page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*", bars_route)
            page.add_init_script("try { localStorage.clear(); localStorage.setItem('fvt_intro_seen_v3','true');"
                                 f" localStorage.setItem('fv_pos_token','{FAKE_TOKEN}'); }} catch(e){{}}")
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='positions']")
            page.locator(".pos-chart-toggle").first.wait_for()
            page.locator(".pos-chart-toggle").first.click()
            page.locator(".card-chart .price-chart").first.wait_for()

            tags = page.locator(".card-chart .pc-level").all_inner_texts()
            assert tags == ["Entry 175.00", "Stop 170.00"]
            assert page.locator(".card-chart iframe").count() == 0
            assert "EOG" in calls and "SPY" in calls
            assert page.locator(".card-chart .pc-rs").count() == 1

            page.locator(".card-chart .cc-src[data-src='tv']").click()
            page.locator(".card-chart iframe").wait_for(state="attached")
            assert page.evaluate("localStorage.getItem('fvt_card_chart_src_v1')") == "tv"

            # Close and reopen: the saved choice opens TradingView straight away.
            page.locator(".pos-chart-toggle").first.click()
            page.locator(".pos-chart-toggle").first.click()
            page.locator(".card-chart iframe").wait_for(state="attached")
            assert page.locator(".card-chart .price-chart").count() == 0
            browser.close()
    finally:
        server.terminate()
        server.wait()
