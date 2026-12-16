"""
Quick search (QUICK-SEARCH, 2026-12-15): quickSearchResults() in docs/index.html, extracted
verbatim and run in Node, plus a browser check of the header search sheet.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready, wait_until

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const fns = eval(grab('    // ── Quick search (QUICK-SEARCH', '    // Ticker / group candidates from data')
  + ';({quickSearchResults, QS_SCREENS})');
const [q, ctx] = JSON.parse(process.argv[2]);
ctx.screens = ctx.screens === 'ALL' ? fns.QS_SCREENS : (ctx.screens || []);
console.log(JSON.stringify(fns.quickSearchResults(q, ctx)));
"""

CTX = {
    "tickers": [
        {"t": "NVDA", "name": "NVIDIA Corp", "industry": "Semiconductors", "pick": True},
        {"t": "NVT", "name": "nVent Electric", "industry": "Electrical Equipment & Parts", "pick": False},
        {"t": "NVDA", "name": "", "industry": "Semiconductors", "pick": False},   # dup from members
        {"t": "AMD", "name": "Advanced Micro Devices", "industry": "Semiconductors", "pick": False},
        {"t": "MU", "name": "Micron Technology", "industry": "Semiconductors", "pick": True},
    ],
    "groups": [
        {"name": "Semiconductors", "groupKey": "industries"},
        {"name": "Semiconductor Equipment & Materials", "groupKey": "industries"},
        {"name": "Technology", "groupKey": "sectors"},
        {"name": "Semiconductors", "groupKey": "themes"},        # name clash: first wins
        {"name": "Space Tech", "groupKey": "themes"},
    ],
    "screens": "ALL",
}


def _run(q, ctx=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([q, ctx or CTX])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_empty_query_returns_nothing():
    assert _run("") == [] and _run("   ") == []


def test_exact_ticker_first_and_no_lookup_row():
    out = _run("nvda")
    assert out[0]["kind"] == "ticker" and out[0]["t"] == "NVDA" and out[0]["pick"] is True
    assert not any(r["kind"] == "lookup" for r in out)
    assert sum(1 for r in out if r.get("t") == "NVDA") == 1      # de-duplicated


def test_ticker_prefix_then_lookup_row_for_unknown_symbol():
    out = _run("nv")
    tick = [r["t"] for r in out if r["kind"] == "ticker"]
    assert tick == ["NVDA", "NVT"]
    assert out[-1] == {"kind": "lookup", "t": "NV"}


def test_company_name_match():
    out = _run("micron")
    assert [r["t"] for r in out if r["kind"] == "ticker"] == ["MU"]


def test_groups_prefix_and_word_match_and_name_clash():
    out = _run("semi")
    grp = [(r["name"], r["groupKey"]) for r in out if r["kind"] == "group"]
    assert grp == [("Semiconductor Equipment & Materials", "industries"), ("Semiconductors", "industries")]
    tech = _run("tech")
    names = [r["name"] for r in tech if r["kind"] == "group"]
    assert names[0] == "Technology" and "Space Tech" in names     # prefix before word-start


def test_screens_by_label_and_keyword():
    out = _run("leaders")
    assert out[0]["kind"] == "screen" and out[0]["id"] == "themes-leaders"
    heat = _run("heatmap")
    assert [r["id"] for r in heat if r["kind"] == "screen"] == ["strength-map"]
    mp = [r["id"] for r in _run("map") if r["kind"] == "screen"]
    assert mp[:2] == ["strength-map", "vsmkt-map"]


def test_not_ticker_shaped_has_no_lookup_row():
    out = _run("trend template")
    assert not any(r["kind"] == "lookup" for r in out)
    assert any(r.get("id") == "themes-leaders" for r in out)


def test_every_screen_targets_a_real_tab_or_hub():
    import re
    html = INDEX.read_text()
    block = html[html.index("const QS_SCREENS = ["):html.index("];", html.index("const QS_SCREENS = ["))]
    tabs = set(re.findall(r"tab: '([a-z]+)'", block))
    for t in tabs:
        assert f'data-tab="{t}"' in html, t
    for sel in re.findall(r"click: '([^']+)'", block):
        attr = re.search(r"\[(data-[a-z]+)=\"([a-z]+)\"\]", sel)
        assert f'{attr.group(1)}="{attr.group(2)}"' in html, sel


def test_header_search_opens_groups_tickers_and_screens(static_server):
    tax = {"sectors": {"Technology": ["Semiconductors"]}}
    cols = "date,collected_at,group_type,name,stocks,market_cap,pe,fwd_pe,perf_day,perf_week,perf_month,perf_quarter,perf_half,perf_year,perf_ytd,avg_volume,rel_volume,change"
    snap_i = cols + "\n2026-12-15,2026-12-15T22:00:00Z,x,Semiconductors,10,900,,,0.5,1,1,2,3,4,5,1000,,0.5\n"
    snap_s = cols + "\n2026-12-15,2026-12-15T22:00:00Z,x,Technology,10,900,,,0.5,1,1,2,3,4,5,1000,,0.5\n"
    delta_i = "date,name,rank_week\n2026-12-15,Semiconductors,1\n"
    delta_s = "date,name,rank_week\n2026-12-15,Technology,1\n"
    members = {"industries": {"Semiconductors": ["NVDA", "AMD"]}}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');")
        page.route("**/data/**", lambda r: r.fulfill(status=404))
        page.route("**/finviz_sector_industry_map.json",
                   lambda r: r.fulfill(body=json.dumps(tax), content_type="application/json"))
        page.route("**/industry_members.json",
                   lambda r: r.fulfill(body=json.dumps(members), content_type="application/json"))
        page.route("**/industries/snapshots.csv", lambda r: r.fulfill(body=snap_i, content_type="text/plain"))
        page.route("**/sectors/snapshots.csv", lambda r: r.fulfill(body=snap_s, content_type="text/plain"))
        page.route("**/industries/deltas.csv", lambda r: r.fulfill(body=delta_i, content_type="text/plain"))
        page.route("**/sectors/deltas.csv", lambda r: r.fulfill(body=delta_s, content_type="text/plain"))
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        wait_app_ready(page)

        # Group → Lookup group result.
        page.locator("#qs-btn").click()
        assert page.locator("#qs-overlay").is_visible()
        page.fill("#qs-input", "semic")
        wait_until(page, lambda: "Semiconductors" in page.locator("#qs-results").inner_text())
        page.keyboard.press("Enter")
        wait_until(page, lambda: page.locator("#qs-overlay").is_hidden())
        assert page.evaluate("document.querySelector('.tab-btn.tab-active').dataset.tab") == "lookup"
        wait_until(page, lambda: "Semiconductors" in page.locator("#lookup-result").inner_text())

        # "/" opens it; a member ticker (loaded on open) is found; Escape closes.
        page.locator("body").click()
        page.keyboard.press("/")
        wait_until(page, lambda: page.locator("#qs-overlay").is_visible())
        page.fill("#qs-input", "amd")
        wait_until(page, lambda: "Semiconductors" in page.locator("#qs-results").inner_text())
        assert page.locator(".qs-row").first.inner_text().startswith("AMD")
        page.keyboard.press("Escape")
        wait_until(page, lambda: page.locator("#qs-overlay").is_hidden())

        # Screen jump: Strength → Map.
        page.locator("#qs-btn").click()
        page.fill("#qs-input", "heatmap")
        wait_until(page, lambda: "Strength → Map" in page.locator("#qs-results").inner_text())
        page.locator(".qs-row").first.click()
        wait_until(page, lambda: page.locator("#strength-map").is_visible())
        assert page.evaluate("document.querySelector('.tab-btn.tab-active').dataset.tab") == "strength"

        # Opened over the Guide hub: choosing a result closes the hub (review of #563).
        page.locator("#hub-btn").click()
        wait_until(page, lambda: page.locator("#hub-overlay").is_visible())
        page.evaluate("window.__openQuickSearch()")
        page.fill("#qs-input", "semic")
        wait_until(page, lambda: "Semiconductors" in page.locator("#qs-results").inner_text())
        page.keyboard.press("Enter")
        wait_until(page, lambda: page.locator("#hub-overlay").is_hidden())
        assert page.evaluate("document.querySelector('.tab-btn.tab-active').dataset.tab") == "lookup"
        browser.close()
