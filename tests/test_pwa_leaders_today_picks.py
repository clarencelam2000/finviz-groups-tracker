"""
Trend-template count outside Themes (owner yes 2026-12-15):

- LEADERS-TAPE: the Today tab's "Trend template" line, the market-wide count of stocks passing
  (sum over industries), from radar_waves.json `market` (schema 4+). Tap → Themes → Leaders.
- LEADERS-PICKS: a display-only "TT n/m" chip on Picks rows, from the row's industry `tt_now`.

Node: the pure readers (templateMarketSeries, industryTemplateNow) on both radar files.
Playwright: the Today line and the Picks chip from a stubbed waves file; an older file shows neither.
"""

import csv
import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
FIXTURE = ROOT / "tests" / "fixtures" / "picks_latest.csv"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const fns = eval('const LEADERS_MIN_SCHEMA = 4; const state = JSON.parse(process.argv[3] || "{}");'
  + grab('    function leaderMarketSeries(', '    function loadLeadersPrefs(')
  + ';({templateMarketSeries, industryTemplateNow, templateRadarData})');
const [fn, args] = JSON.parse(process.argv[2]);
const out = fns[fn](...args);
console.log(JSON.stringify(out === undefined ? null : out));
"""


def _run(fn, *args, state=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)]), json.dumps(state or {})],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


DATES = [f"2026-11-{d:02d}" for d in range(10, 30)] + ["2026-12-01"]   # 21 sessions
N = len(DATES)


def _waves(schema=4):
    w = {"schema": schema, "generated_at": "g", "coverage": None, "dates": DATES, "baskets": {"industry": {
        "Lead Industry": {"burst": [0] * N, "tt_now": [6, 12]},
        "Thin Industry": {"burst": [0] * N, "tt_now": [2, 3]},      # under LEADERS_MIN_NAMES: no chip
        "Quiet Industry": {"burst": [0] * N, "tt_now": [0, 20]},
    }}}
    if schema >= 4:
        w["market"] = {"tt": list(range(100, 100 + N)), "tt_n": [1000] * N, "nh": [5] * (N - 1) + [9]}
    else:
        for b in w["baskets"]["industry"].values():
            b.pop("tt_now")
    return w


FULL = {"schema": 4, "dates": ["2026-12-10", "2026-12-11"], "baskets": {"industry": {
    "A": {"tt": [1, 2], "tt_n": [5, 6], "nh": [0, 1]},
    "B": {"tt": [3, 4], "tt_n": [7, 8], "nh": [1, 1]}}}}


def test_market_series_from_either_file():
    w = _waves()
    m = _run("templateMarketSeries", w)
    assert m["tt"][-1] == 100 + N - 1 and m["ok"][-1] == 1000 and m["nh"][-1] == 9
    assert _run("templateMarketSeries", FULL) == {"tt": [4, 6], "nh": [1, 2], "ok": [12, 14]}
    assert _run("templateMarketSeries", _waves(schema=3)) is None
    assert _run("templateMarketSeries", {**w, "market": {"tt": [1]}}) is None   # misaligned
    assert _run("templateMarketSeries", None) is None
    # schema 4 but nothing to sum (waves file without `market`, or full file without `tt`): no false "0 pass"
    assert _run("templateMarketSeries", {k: v for k, v in w.items() if k != "market"}) is None
    no_tt = json.loads(json.dumps(FULL))
    del no_tt["baskets"]["industry"]["A"]["tt"]
    assert _run("templateMarketSeries", no_tt) is None


def test_template_source_prefers_a_schema_4_file():
    w = _waves()
    old_full = {"schema": 3, "dates": DATES, "baskets": {}}
    assert _run("templateRadarData", state={"radarData": FULL, "radarWaves": w})["schema"] == 4
    assert "market" in _run("templateRadarData", state={"radarData": old_full, "radarWaves": w})
    assert _run("templateRadarData", state={"radarData": old_full, "radarWaves": None})["schema"] == 3
    assert _run("templateRadarData", state={"radarData": None, "radarWaves": None}) is None


def test_industry_template_now_from_either_file():
    assert _run("industryTemplateNow", _waves(), "Lead Industry") == {"tt": 6, "n": 12}
    assert _run("industryTemplateNow", FULL, "B") == {"tt": 4, "n": 8}
    assert _run("industryTemplateNow", _waves(), "Nope") is None
    assert _run("industryTemplateNow", _waves(schema=3), "Lead Industry") is None
    assert _run("industryTemplateNow", _waves(), "") is None


def _picks():
    with FIXTURE.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols, rows = list(reader.fieldnames), list(reader)
    base = next(r for r in rows if r["ticker"] == "ANET")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for t, ind in (("LEADA", "Lead Industry"), ("THINA", "Thin Industry"), ("QUIETA", "Quiet Industry"),
                   ("NOIND", "Unknown Industry")):
        w.writerow(dict(base, ticker=t, Ticker=t, Industry=ind))
    return buf.getvalue()


def _open(p, server, waves):
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
    page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    body = _picks()
    page.route("**/picks_latest.csv", lambda r: r.fulfill(body=body, content_type="text/plain"))
    page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/radar_recent.json", lambda r: r.fulfill(status=404))
    wb = json.dumps(waves)
    page.route("**/radar_waves.json", lambda r: r.fulfill(body=wb, content_type="application/json"))
    page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
    page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
    wait_app_ready(page)
    return b, page, errors


def test_today_line_and_picks_chip():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server, _waves())
            page.click("[data-tab='today']")
            page.wait_for_selector("#today-leaders-line .today-leaders-open")
            text = page.inner_text("#today-leaders-line")
            assert "Trend template" in text and f"{100 + N - 1} stocks pass" in text and "(12%)" in text
            assert "9 new highs" in text
            assert "▲5" in text and "▲10" in text and "▲20" in text     # +1 per session vs 5/10/20d
            assert page.locator("#today-leaders-line .leader-spark").count() == 1
            # Picks: chip only on the industry with 5+ members read; text n/m
            page.click("[data-tab='picks']")
            page.wait_for_selector(".pick-tt-chip", timeout=10000)
            chips = page.locator(".pick-tt-chip")
            texts = {chips.nth(i).inner_text() for i in range(chips.count())}
            assert texts == {"TT 6/12", "TT 0/20"}
            title = page.locator(".pick-tt-chip", has_text="TT 6/12").first.get_attribute("title")
            assert title.startswith("Lead Industry: 6 of its 12 largest stocks")
            # Tap the Today line → Themes → Leaders
            page.click("[data-tab='today']")
            page.click("#today-leaders-line .today-leaders-open")
            page.wait_for_function("() => document.querySelector('.tab-btn.tab-active').dataset.tab === 'themes'")
            assert page.eval_on_selector(".themes-view-btn.bg-slate-600", "e => e.dataset.tview") == "leaders"
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_older_waves_file_shows_neither():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server, _waves(schema=3))
            page.click("[data-tab='picks']")
            page.wait_for_selector("text=LEADA")
            page.wait_for_timeout(500)                     # the waves file has landed and re-rendered
            assert page.locator(".pick-tt-chip").count() == 0
            page.click("[data-tab='today']")
            page.wait_for_timeout(300)
            assert page.inner_text("#today-leaders-line").strip() == ""
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
