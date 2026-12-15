"""CARD-CHART / CHART-FLIP / PRICE-BREAK (2026-12-15): "Show chart" on Picks / Morning / Watch / Positions cards opens the
native candle + RS line chart ("Quick chart") by default, with a saved switch to TradingView.
Positions draw the trade's entry and stop; Watch draws the owner's price level.

Node: cardChartId(), posChartLevels(), watchChartLevels(), barsAfterBreak(), chartFlipItems() (pure).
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
for (const c of ['PRICE_BREAK_RATIO', 'BREAK_REAL_VOLUME_X', 'BREAK_VOLUME_LOOKBACK', 'BREAK_STALE_SHARE', '_median']) {
  code += src.match(new RegExp('\\n    (const ' + c + ' = [^\\n]*;)'))[1] + '\n';
}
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
    funcs = ["cardChartId", "posChartLevels", "watchChartLevels", "breakIsReal", "barsAfterBreak", "chartFlipItems"]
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


def _b(closes):
    n = len(closes)
    return {"d": [f"2026-11-{i + 1:02d}" for i in range(n)], "o": closes, "h": closes, "l": closes,
            "c": closes, "v": [100] * n, "x": "kept"}


def test_bars_after_break_starts_after_an_unadjusted_split():
    # EMBJ-like: $78.73 -> $18.90 overnight (x0.24).
    out = _js("barsAfterBreak", _b([80, 79, 78.73, 18.9, 19.2, 19.4]))
    assert out["bars"]["c"] == [18.9, 19.2, 19.4] and out["bars"]["d"][0] == "2026-11-04"
    assert out["bars"]["x"] == "kept"
    assert out["brk"] == {"d": "2026-11-04", "from": 78.73, "to": 18.9}
    # A reverse split (x5 up) is a break too; the newest break wins.
    out = _js("barsAfterBreak", _b([10, 2, 2.1, 11, 11.5]))
    assert out["bars"]["c"] == [11, 11.5]


def test_bars_after_break_keeps_normal_moves_and_short_tails():
    same = _b([100, 50.5, 52, 51])   # a 49.5% drop (x0.505) is under the 2.5x line
    assert _js("barsAfterBreak", same)["brk"] is None
    tail = _b([100, 101, 30])        # break on the last bar: under 2 bars after it, keep all
    out = _js("barsAfterBreak", tail)
    assert out["brk"] is None and out["bars"]["c"] == [100, 101, 30]
    assert _js("barsAfterBreak", {"c": []})["brk"] is None


def test_bars_after_break_keeps_a_real_news_jump():
    # MRNA-like: x2.8 on 40x volume is real trading, not bad data: nothing cut.
    b = _b([60.0] * 22 + [170, 172, 175])
    b["v"] = [100] * 22 + [4000, 900, 700]
    assert _js("barsAfterBreak", b)["brk"] is None
    # Same jump on flat dollar volume (an unlisted split's shape) is cut.
    b["v"] = [100] * 22 + [40, 40, 40]
    assert _js("barsAfterBreak", b)["brk"]["d"] == b["d"][22]


@pytest.mark.parametrize("sym", ["EMBJ", "SPWR", "SCCO", "BMNR", "MRNA", "WBX", "CDLR", "AGXI"])
def test_bars_after_break_matches_the_pipeline_on_real_payloads(sym):
    """SPLIT-ADJ parity: the worker applies listed splits (as yahoo_splits step 1), then the
    PWA's cut must land on the same date as scripts/yahoo_splits.py's."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import yahoo_splits as ys
    raw = json.loads((ROOT / "tests" / "fixtures" / "yahoo_splits" / f"{sym}.json").read_text())
    step1 = ys.cleaned(raw, trim=False)
    _out, info = ys.clean_chart(raw)
    r = step1["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    off = r["meta"]["gmtoffset"]
    keep = [k for k, c in enumerate(q["close"]) if c is not None]   # the worker drops null closes
    bars = {"d": [ys._local_date(r["timestamp"][k], off) for k in keep],
            "c": [q["close"][k] for k in keep], "v": [q["volume"][k] for k in keep]}
    brk = _js("barsAfterBreak", bars)["brk"]
    assert (brk or {}).get("d") == (info["cut"] or {}).get("date")


def test_break_constants_match_the_pipeline():
    import re
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import yahoo_splits as ys
    src = HTML.read_text(encoding="utf-8")
    for name in ["PRICE_BREAK_RATIO", "BREAK_REAL_VOLUME_X", "BREAK_VOLUME_LOOKBACK", "BREAK_STALE_SHARE"]:
        m = re.search(rf"const {name} = ([0-9.]+);", src)
        assert m and float(m.group(1)) == getattr(ys, name), name
    wsrc = (ROOT / "worker" / "src" / "index.js").read_text(encoding="utf-8")
    for name in ["SPLIT_MATCH_MARGIN", "SPLIT_MIN_FACTOR"]:
        m = re.search(rf"export const {name} = ([0-9.]+);", wsrc)
        assert m and float(m.group(1)) == getattr(ys, name), name


def test_chart_flip_items_dedupe_by_ticker_and_keep_the_first_score():
    rows = [{"r": {"ticker": "AAA"}, "score": 0.9}, {"r": {"ticker": "BBB"}},
            {"r": {"ticker": "AAA"}, "score": 0.1}, {"r": {"Ticker": "CCC"}, "score": None}, {"r": {}}]
    out = _js("chartFlipItems", rows)
    assert [(x["ticker"], x["score"]) for x in out] == [("AAA", 0.9), ("BBB", None), ("CCC", None)]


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


SNAP_HEADER = ("date,collected_at,group_type,name,stocks,market_cap,pe,fwd_pe,perf_day,perf_week,perf_month,"
               "perf_quarter,perf_half,perf_year,perf_ytd,avg_volume,rel_volume,change\n")


@pytest.mark.functional
def test_picks_flip_charts_steps_through_the_list_in_order():
    from tests.test_pwa_picks_chart import FIXTURE
    server = start_static_server(ROOT / "docs")

    def bars_route(route):
        sym = route.request.url.split("t=")[-1]
        route.fulfill(body=json.dumps({"symbol": sym, "bars": _bars()}), content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"})

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
            page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="", content_type="application/javascript"))
            page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/snapshots.csv", lambda r: r.fulfill(body=SNAP_HEADER, content_type="text/plain"))
            page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            page.route("**/picks_latest.csv", lambda r: r.fulfill(body=FIXTURE.read_text(encoding="utf-8"), content_type="text/plain"))
            page.route("**/finviz-ticker-lookup.salmonbaby8.workers.dev/bars*", bars_route)
            page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='picks']")
            page.locator("[onclick*='__togglePickRow']").first.wait_for()
            first_row = page.locator("[onclick*='__togglePickRow']").first.inner_text()
            btn = page.locator("text=/Flip \\d+ chart/").first
            n = int(btn.inner_text().split()[2])
            btn.click()
            page.locator("#chart-flip .price-chart").wait_for()
            assert page.locator("#chart-flip").inner_text().count(f"1 / {n}") == 1
            first = page.locator("#chart-flip .font-mono.text-2xl").inner_text()
            assert first in first_row
            page.locator("#chart-flip [aria-label='Next chart']").click()
            assert f"2 / {n}" in page.locator("#chart-flip").inner_text()
            page.keyboard.press("ArrowLeft")
            assert f"1 / {n}" in page.locator("#chart-flip").inner_text()
            page.keyboard.press("Escape")
            assert page.locator("#chart-flip").count() == 0
            browser.close()
    finally:
        server.terminate()
        server.wait()
