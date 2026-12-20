"""
Group detail panel on Themes → Participation and Ranks (GROUP-DETAIL, 2026-12-18) in docs/index.html.

Node: groupDetailModel() / groupDetailMembers() / heatColor() / rankHeatValue() extracted from the
page and run on small radar- and breadth-shaped inputs. Playwright: a Participation row and a Ranks
row open their panel (chart + stocks), the change column and Rising sort, and the heat map.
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
const src = grab('const PART_THRUST_LO', '    // Thresholds for the Rotation view')
  + grab('function partThrustIdx', '    async function loadParticipation')
  + grab('    function basketReturn(', '    // Pure: order Radar rows')
  + grab('    function radarName(', '    // "How the theme unfolds" chart')
  + grab('    function basketRankSeries(', '    function loadThemeRankPrefs(')
  + grab('    function gdEma(', '    const _gdModels = {};')
  + 'const RS_LINE_EMA = 21;' + grab('    function rsLineEma(', '    // RS benchmark (RS-LINE-BENCH');
const fns = eval(src + ';({groupDetailModel, groupDetailMembers, heatColor, rankHeatValue, gdEma})');
const [fn, args] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(fns[fn](...args)));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


DATES = [f"2026-11-{d:02d}" for d in range(2, 32)][:30]


def _radar():
    up = [100 + i for i in range(30)]            # rising basket
    down = [130 - i for i in range(30)]
    flat = [100] * 30
    b = lambda idx, mem: {"idx": idx, "n": [10] * 30, "lead_n": [10] * 30, "lead": [6] * 30, "lag": [1] * 30,
                          "tt": [3] * 30, "tt_n": [8] * 30, "nh": [2] * 30, "burst": [0] * 29 + [4], "members": mem}
    return {"schema": 6, "dates": DATES, "name_fields": ["rs", "c", "atr", "e21"],
            "names": {"AAA": [90, 11.0, 1.0, 10.0], "BBB": [70, 9.0, 1.0, 10.0], "CCC": [95, 10.3, 1.0, 10.0],
                      "DDD": [None, 5.0, None, 6.0]},
            "baskets": {"industry": {"Up": b(up, ["AAA", "BBB", "CCC", "DDD", "ZZZ"]), "Down": b(down, []),
                                     "Flat": b(flat, [])}}}


def _part():
    b21 = [20] * 15 + [25, 40, 55, 72, 75] + [74] * 10   # thrust at index 18
    return {"dates": DATES, "baskets": {"Up": {"n": 40, "b21": b21, "b10": [50] * 30}}}


def test_model_lines_facts_and_rank():
    m = _run("groupDetailModel", _radar(), _part(), "industry", "Up", 21, {"rankWin": 5, "backs": [5, 10]})
    assert len(m["dates"]) == 21 and m["dates"][-1] == DATES[-1]
    assert m["ret"][0] == 0 and m["ret"][-1] == pytest.approx((129 / 109 - 1) * 100)
    assert m["rank"][-1] == 1 and m["rankN"] == 3
    f = m["facts"]
    assert f["p21"] == 74 and f["p10"] == 50
    assert f["chg"] == {"5": 0, "10": -1}           # 74 − 74, 74 − 75
    assert f["lastThrust"] == DATES[18] and f["thrustAgo"] == 11
    assert m["thrust"][m["dates"].index(DATES[18])] is True
    assert f["lead"] == 6 and f["lag"] == 1 and f["mid"] == 3 and f["tt"] == 3 and f["burst"] == 4
    assert f["ret"]["1w"] == pytest.approx((129 / 124 - 1) * 100)
    assert f["ext"] > 0                               # rising basket sits above its own EMA


def test_model_rs_line_vs_spy():
    # GD-RS: idx ÷ SPY close by date; SPY flat → the RS line tracks the basket; missing SPY day → null.
    spy = {"d": DATES[:-1], "c": [50.0] * 29}
    m = _run("groupDetailModel", _radar(), _part(), "industry", "Up", 21, {"spyBars": spy})
    assert len(m["rs"]) == len(m["dates"]) == 21
    assert m["rs"][0] == (100 + 9) / 50 and m["rs"][-1] is None
    assert len(m["rsEma"]) == 21 and m["rsEma"][-2] is not None   # warmed on the whole file
    assert _run("groupDetailModel", _radar(), _part(), "industry", "Up", 21)["rs"] is None


def test_model_without_radar_or_breadth():
    only_part = _run("groupDetailModel", None, _part(), "industry", "Up", 63)
    assert only_part["hasRadar"] is False and only_part["hasPart"] is True and len(only_part["dates"]) == 30
    assert all(v is None for v in only_part["rank"])
    only_radar = _run("groupDetailModel", _radar(), None, "industry", "Up", 63)
    assert only_radar["hasPart"] is False and only_radar["facts"]["p21"] is None
    assert _run("groupDetailModel", _radar(), _part(), "industry", "Nope", 21) is None


def test_members_split_by_21ema_and_near():
    out = _run("groupDetailMembers", _radar(), ["AAA", "BBB", "CCC", "DDD", "ZZZ"], 0.5)
    assert [r["sym"] for r in out["above"]] == ["CCC", "AAA"]   # strongest RS first
    assert [r["sym"] for r in out["below"]] == ["BBB", "DDD"]   # null RS last
    assert [r["sym"] for r in out["near"]] == ["CCC"]           # 0.3 ATR above
    assert out["missing"] == 1                                  # ZZZ has no radar row
    assert out["below"][1]["d"] is None                         # no ATR → no distance


def test_heat_colours_and_rank_scale():
    assert _run("heatColor", 0) == "rgb(239,68,68)"
    assert _run("heatColor", 50) == "rgb(51,65,85)"
    assert _run("heatColor", 100) == "rgb(16,185,129)"
    assert _run("heatColor", None) == "#1e293b"
    assert _run("rankHeatValue", 1, 5) == 100 and _run("rankHeatValue", 5, 5) == 0
    assert _run("rankHeatValue", None, 5) is None


def _fixture_files():
    radar = _radar()
    radar["coverage"] = {"symbols": 5, "priced": 4}
    part = _part()
    part["baskets"]["Down"] = {"n": 40, "b21": [30] * 20 + [60] * 10, "b10": [60] * 30}
    return json.dumps(radar), json.dumps({"schema": 1, **part})


def test_participation_and_ranks_rows_open_a_panel(static_server):
    radar, part = _fixture_files()
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        route_data_locally(page)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');"
                             "localStorage.setItem('fvt_part_min_stocks_v1','8');"
                             "localStorage.setItem('fvt_radar_prefs_v1', JSON.stringify({view:'participation'}));")
        page.route("**/radar_recent.json", lambda r: r.fulfill(body=radar, content_type="application/json"))
        page.route("**/breadth_recent.json", lambda r: r.fulfill(body=part, content_type="application/json"))
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".part-row[data-name='Up']")
        # 21EMA sort: Up (74) first; Rising at 10d: Down 60 − 30 = +30 beats Up 74 − 75 = −1
        assert page.eval_on_selector_all(".part-row", "els => els.map(e => e.dataset.name)") == ["Up", "Down"]
        page.click(".part-sort-btn[data-sort='chg']")
        names = page.eval_on_selector_all(".part-row", "els => els.map(e => e.dataset.name)")
        assert names == ["Down", "Up"]
        assert json.loads(page.evaluate("localStorage.getItem('fvt_part_prefs_v1')"))["sort"] == "chg"
        page.click(".part-row[data-name='Up']")
        page.wait_for_selector(".gd-panel[data-name='Up'] .gd-members")
        txt = page.inner_text(".gd-panel[data-name='Up']")
        assert "Above 21EMA · 2 of 4" in txt and "Below 21EMA · 2 of 4" in txt
        assert "last thrust" in txt.lower()
        # range pill keeps the panel open
        page.click(".gd-panel[data-name='Up'] .gd-range[data-range='1m']")
        page.wait_for_selector(".gd-panel[data-name='Up'] .gd-chart")
        # heat map view
        page.click(".part-view-btn[data-pview='heat']")
        page.wait_for_selector(".heat-cells")
        # Ranks: industries, row opens the same panel
        page.click(".themes-view-btn[data-tview='ranks']")
        page.click(".rank-kind-btn[data-kind='industry']")
        page.click(".rank-win-btn[data-win='1w']")
        page.wait_for_selector(".theme-rank-row[data-name='Up']")
        page.click(".theme-rank-row[data-name='Up']")
        page.wait_for_selector(".gd-panel[data-name='Up'] .gd-chart")
        assert "#1 of 3" in page.inner_text(".gd-panel[data-name='Up']")
        page.click(".rank-view-btn[data-view='heat']")
        page.wait_for_selector(".heat-cells")
        assert errors == []
        b.close()
