"""
Themes → Ranks (THEME-RANKS, 2026-12-14) in docs/index.html.

Node: basketRankSeries() + basketRankRows() extracted verbatim and run on small radar-shaped
inputs. Playwright: the Ranks view renders from a stubbed radar file, the pills switch window /
change / sort, and a row opens that basket on the Radar.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright
from tests.static_server import route_data_locally


ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const fns = eval('const THEME_RANK_MIN_NAMES = 5;'
  + grab('    function basketRankSeries(', '    function loadThemeRankPrefs(')
  + ';({basketRankSeries, basketRankRows})');
const [data, kind, win, back] = JSON.parse(process.argv[2]);
const series = fns.basketRankSeries(data, kind, win);
console.log(JSON.stringify({ series, rows: fns.basketRankRows(series, back) }));
"""


def _run(data, kind="theme", win=2, back=2):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([data, kind, win, back])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


DATES = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]


def _b(idx, n=10):
    return {"idx": idx, "n": [n] * len(idx)}


DATA = {"dates": DATES, "baskets": {"theme": {
    "Up": _b([100, 100, 100, 110, 120]),        # was mid, now best
    "Flat": _b([100, 105, 110, 110, 110]),      # was best, now 0%
    "Down": _b([100, 100, 100, 95, 90]),
    "Tiny": _b([100, 200, 300, 400, 500], n=3),  # fewer than THEME_RANK_MIN_NAMES stocks today
}}}


def test_ranks_by_window_return_and_change():
    out = _run(DATA)
    s, rows = out["series"], out["rows"]
    assert s["n"] == 3 and "Tiny" not in s["names"]
    assert s["ranks"]["Up"] == [None, None, 2, 1, 1]
    assert s["ranks"]["Flat"][2] == 1 and s["ranks"]["Flat"][4] == 2
    assert [r["name"] for r in rows] == ["Up", "Flat", "Down"]
    up = rows[0]
    assert up["ret"] == pytest.approx(20.0) and up["prev"] == 2 and up["delta"] == 1
    assert rows[1]["delta"] == -1  # Flat fell from #1 to #2


def test_ties_share_the_better_rank_and_missing_prev_is_null():
    data = {"dates": DATES[:3], "baskets": {"industry": {
        "A": _b([100, 100, 110]), "B": _b([100, 100, 110]), "C": _b([100, 100, 100])}}}
    rows = _run(data, kind="industry", win=1, back=5)["rows"]
    assert [(r["name"], r["rank"]) for r in rows] == [("A", 1), ("B", 1), ("C", 3)]
    assert all(r["prev"] is None and r["delta"] is None for r in rows)


def test_short_history_and_missing_kind_give_no_rows():
    assert _run(DATA, win=10)["series"]["n"] == 0
    assert _run(DATA, kind="industry")["rows"] == []
    assert _run({"dates": [], "baskets": {}})["series"]["names"] == []


def test_ranks_view_renders_and_switches(static_server):
    # 30 sessions so the default 1M (21-session) window has data: 25 flat days, then DATA's moves.
    pad = [f"2026-11-{d:02d}" for d in range(1, 26)]
    baskets = {k: {"idx": [100] * 25 + v["idx"], "n": [v["n"][0]] * 30} for k, v in DATA["baskets"]["theme"].items()}
    radar = json.dumps({"schema": 3, "dates": pad + DATES, "rules": {}, "name_fields": [], "names": {},
                        "baskets": {"theme": baskets, "industry": {}}})
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        route_data_locally(page)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');"
                             "localStorage.setItem('fvt_radar_prefs_v1', JSON.stringify({view:'ranks'}));")
        page.route("**/radar_recent.json", lambda r: r.fulfill(body=radar, content_type="application/json"))
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".theme-rank-row")
        names = page.eval_on_selector_all(".theme-rank-row", "els => els.map(e => e.dataset.name)")
        assert names == ["Up", "Flat", "Down"]
        assert "+20.0%" in page.inner_text(".theme-rank-row[data-name='Up']")
        page.click(".rank-sort-btn[data-sort='down']")
        names = page.eval_on_selector_all(".theme-rank-row", "els => els.map(e => e.dataset.name)")
        assert names[0] == "Down"  # tied #1 five sessions ago (all flat), #3 now
        saved = json.loads(page.evaluate("localStorage.getItem('fvt_theme_rank_prefs_v1')"))
        assert saved["sort"] == "down"
        # GROUP-DETAIL: a row opens its panel in place; the panel's Radar › opens the Radar.
        page.click(".theme-rank-row[data-name='Up']")
        page.wait_for_selector(".gd-panel[data-name='Up'] .gd-chart")
        page.click(".gd-panel[data-name='Up'] .gd-radar")
        page.wait_for_selector(".radar-row[data-name='Up']")
        assert errors == []
        b.close()


def test_ranks_wait_for_a_median_index_file(static_server):
    """A radar file before schema 3 (mean-based idx) shows a wait line, not ranks."""
    radar = json.dumps({"schema": 2, "dates": DATES, "rules": {}, "name_fields": [], "names": {},
                        "baskets": DATA["baskets"]})
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        route_data_locally(page)
        page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');"
                             "localStorage.setItem('fvt_radar_prefs_v1', JSON.stringify({view:'ranks'}));")
        page.route("**/radar_recent.json", lambda r: r.fulfill(body=radar, content_type="application/json"))
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".theme-rank-wait")
        assert page.locator(".theme-rank-row").count() == 0
        b.close()


def test_ranks_and_etfs_mark_groups_that_held_when_spy_broke(static_server):
    """RS-PAIR-GROUPS: an arrow on each row, SPY's break and the count above, tap = only those."""
    n, pad = 30, [f"2026-11-{d:02d}" for d in range(1, 31)]
    spy = [100 + 0.1 * i for i in range(20)] + [100, 99, 96, 98, 99, 97, 95, 97, 98, 99]
    held = [60 + 0.1 * i for i in range(20)] + [50, 48, 47, 46, 50, 49, 48, 49, 52, 53]
    bk = lambda idx: {"idx": idx, "n": [10] * n}
    radar = json.dumps({"schema": 3, "dates": pad, "rules": {}, "name_fields": [], "names": {},
                        "baskets": {"theme": {"Held": bk(held), "Fell": bk(spy)}, "industry": {}}})
    board = json.dumps({"schema": 1, "as_of": pad[-1], "dates": pad, "market": "SPY", "etfs": {
        "SPY": {"kind": "market", "c": spy}, "HLD": {"kind": "sector", "name": "Held Fund", "c": held},
        # Listed 8 sessions ago and ranked first: too short to see SPY's break, which must still show.
        "NEW": {"kind": "sector", "name": "New Fund", "c": [None] * 22 + [10, 12, 14, 16, 18, 20, 22, 24]}}})
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        route_data_locally(page)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');"
                             "localStorage.setItem('fvt_radar_prefs_v1', JSON.stringify({view:'ranks'}));")
        page.route("**/radar_recent.json", lambda r: r.fulfill(body=radar, content_type="application/json"))
        page.route("**/etf_board.json", lambda r: r.fulfill(body=board, content_type="application/json"))
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        for view, row, name in (("ranks", ".theme-rank-row", "Held"), ("etfs", ".etf-board-row", "HLD")):
            page.click(f".themes-view-btn[data-tview='{view}']")
            page.wait_for_selector(".pair-filter")
            btn = page.locator(".pair-filter[data-side='low']")
            assert "1 " in btn.inner_text() and "11/23 → 11/27 (-1.0%)" in btn.inner_text()
            if view == "etfs":
                page.click(".etf-win-btn[data-win='1w']")
                assert "NEW" in page.locator(row).first.inner_text()
            total = page.locator(row).count()
            assert total == (3 if view == "etfs" else 2) and page.locator(row + " .spy-pair").count() == 1
            btn.click()
            assert page.locator(row).count() == 1 and name in page.locator(row).inner_text()
            page.click(".pair-filter[data-side='low']")
            assert page.locator(row).count() == total
            if view == "ranks":
                page.click(".theme-rank-row[data-name='Held']")
                assert "Held higher 11/24 → 11/27 (+4.3%)" in page.locator(".gd-pair").inner_text()
        assert errors == []
        b.close()
