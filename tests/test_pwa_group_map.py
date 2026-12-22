"""
Strength → Map (GROUP-MAP, 2026-12-15): the pure treemap pieces in docs/index.html
(groupMapSquarify, groupMapScale, groupMapColor, groupMapModel, groupMapShortName,
groupMapFmt), extracted verbatim and run in Node, plus one browser check of the tab.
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
const fns = eval(grab('    // ── Group map (GROUP-MAP', '    function loadGroupMapPrefs(')
  + ';({groupMapSquarify, groupMapScale, groupMapColor, groupMapModel, groupMapShortName, groupMapFmt})');
const [fn, args] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(fns[fn](...args)));
"""


def _call(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _overlap(a, b):
    return (min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]) > 1e-6
            and min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]) > 1e-6)


def test_squarify_fills_box_proportionally_without_overlap():
    items = [{"key": k, "value": v} for k, v in zip("abcdefg", [6, 6, 4, 3, 2, 2, 1])]
    rects = _call("groupMapSquarify", items, 0, 0, 600, 400)
    assert sorted(r["key"] for r in rects) == list("abcdefg")
    total = sum(i["value"] for i in items)
    by = {r["key"]: r for r in rects}
    for i in items:
        r = by[i["key"]]
        assert r["w"] * r["h"] == pytest.approx(i["value"] / total * 600 * 400, rel=1e-6)
        assert r["x"] >= -1e-6 and r["y"] >= -1e-6
        assert r["x"] + r["w"] <= 600 + 1e-6 and r["y"] + r["h"] <= 400 + 1e-6
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert not _overlap(a, b), (a, b)


def test_squarify_keeps_tiles_near_square():
    rects = _call("groupMapSquarify", [{"key": str(i), "value": 1} for i in range(16)], 0, 0, 400, 400)
    worst = max(max(r["w"] / r["h"], r["h"] / r["w"]) for r in rects)
    assert worst < 1.6     # 16 equal tiles in a square: a slice-and-dice layout would be 16:1


def test_squarify_drops_zero_and_handles_empty():
    assert _call("groupMapSquarify", [], 0, 0, 100, 100) == []
    assert _call("groupMapSquarify", [{"key": "a", "value": 0}], 0, 0, 100, 100) == []
    one = _call("groupMapSquarify", [{"key": "a", "value": 5}, {"key": "z", "value": 0}], 10, 20, 100, 50)
    assert one == [{"key": "a", "x": 10, "y": 20, "w": 100, "h": 50}]


def test_scale_uses_quantile_with_unit_floor():
    vals = list(range(1, 11)) + [500]          # one outlier
    assert _call("groupMapScale", vals, "%") == 10   # 90th pct of 11 values, not 500
    assert _call("groupMapScale", [0.1, -0.2, None], "%") == 1      # flat day → floor
    assert _call("groupMapScale", [1, -2], "places") == 5
    assert _call("groupMapScale", [], "pp") == 1


def test_color_neutral_at_zero_green_up_red_down():
    assert _call("groupMapColor", 0, 5) == "rgb(51,65,85)"
    assert _call("groupMapColor", 5, 5) == "rgb(5,150,105)"
    assert _call("groupMapColor", -50, 5) == "rgb(220,38,38)"      # clamped past the scale
    assert _call("groupMapColor", None, 5) == "rgb(30,41,59)"


def _rows(names, **cols):
    return [{"name": n, **{k: str(v[i]) for k, v in cols.items()}} for i, n in enumerate(names)]


def test_model_groups_by_sector_and_reads_metric_source():
    tax = {"Tech": ["Semis", "Software"], "Energy": ["Oil"]}
    ind_snap = _rows(["Semis", "Software", "Oil", "Mystery"], perf_week=[4, -2, 1, 0],
                     market_cap=[300, 100, 100, 50])
    ind_delta = _rows(["Semis", "Software", "Oil", "Mystery"], rank_week_delta_5d=[10, -3, 0, ""])
    sec_snap = _rows(["Tech", "Energy"], perf_week=[2.5, 1])
    m = _call("groupMapModel", tax, ind_snap, ind_delta, sec_snap, [], "week", "equal", 400, 400)
    tiles = {t["name"]: t for t in m["tiles"]}
    assert tiles["Semis"]["sector"] == "Tech" and tiles["Mystery"]["sector"] == "Other"
    assert tiles["Semis"]["v"] == 4 and tiles["Software"]["v"] == -2
    secs = {s["name"]: s for s in m["sectors"]}
    assert secs["Tech"]["v"] == 2.5 and secs["Other"]["v"] is None
    # Equal: Tech (2 industries) gets twice Energy's area.
    area = lambda r: r["w"] * r["h"]
    assert area(secs["Tech"]) == pytest.approx(2 * area(secs["Energy"]))
    # Tiles sit inside their sector box.
    for t in m["tiles"]:
        s = secs[t["sector"]]
        assert s["x"] - 1e-6 <= t["x"] and t["x"] + t["w"] <= s["x"] + s["w"] + 1e-6
        assert s["y"] - 1e-6 <= t["y"] and t["y"] + t["h"] <= s["y"] + s["h"] + 1e-6

    d = _call("groupMapModel", tax, ind_snap, ind_delta, sec_snap, [], "rk_week_5", "cap", 400, 400)
    dt = {t["name"]: t for t in d["tiles"]}
    assert dt["Semis"]["v"] == 10 and dt["Mystery"]["v"] is None
    assert d["metric"]["unit"] == "places"
    ds = {s["name"]: s for s in d["sectors"]}
    assert area(ds["Tech"]) == pytest.approx(4 * area(ds["Energy"]))   # 400B vs 100B
    assert area(dt["Semis"]) == pytest.approx(3 * area(dt["Software"]))


def test_model_unknown_metric_falls_back_and_missing_cap_uses_median():
    snap = _rows(["A", "B", "C"], perf_day=[1, 2, 3], market_cap=[10, "", 30])
    m = _call("groupMapModel", {}, snap, [], [], [], "nope", "cap", 300, 300)
    assert m["metric"]["id"] == "day"
    t = {x["name"]: x for x in m["tiles"]}
    area = lambda r: r["w"] * r["h"]
    assert area(t["B"]) == pytest.approx(area(t["C"]))   # median of [10, 30] = 30 (upper middle)


def test_short_names_keep_family_tags_where_needed():
    assert _call("groupMapShortName", "Utilities - Regulated Gas") == "Reg Gas"
    assert _call("groupMapShortName", "Banks - Diversified") == "Bank Div"
    assert _call("groupMapShortName", "Insurance - Diversified") == "Ins Div"
    assert _call("groupMapShortName", "REIT - Office") == "REIT Office"
    assert _call("groupMapShortName", "Software - Application") == "SW Application"
    assert _call("groupMapShortName", "Oil & Gas E&P") == "O&G E&P"
    assert _call("groupMapShortName", "Airlines") == "Airlines"


def test_fmt_by_unit():
    assert _call("groupMapFmt", 2.345, "%") == "+2.3%"
    assert _call("groupMapFmt", -12.6, "%") == "−13%"
    assert _call("groupMapFmt", 0, "pp") == "0.0pp"
    assert _call("groupMapFmt", -7.4, "places") == "−7"
    assert _call("groupMapFmt", None, "%") == "—"


# ── Browser: the tab draws, pills switch + persist, a tile opens the group sheet ──

def test_map_view_draws_and_opens_group(static_server):
    tax = {"sectors": {"Technology": ["Semis", "Software - Application"], "Energy": ["Oil & Gas E&P"]}}
    snap_cols = "date,collected_at,group_type,name,stocks,market_cap,pe,fwd_pe,perf_day,perf_week,perf_month,perf_quarter,perf_half,perf_year,perf_ytd,avg_volume,rel_volume,change"
    def snap(rows):
        lines = [snap_cols]
        for n, cap, wk in rows:
            lines.append(f"2026-12-15,2026-12-15T22:00:00Z,x,{n},10,{cap},,,0.5,{wk},1,2,3,4,5,1000,,0.5")
        return "\n".join(lines) + "\n"
    ind = snap([("Semis", 900, 3.2), ("Software - Application", 600, -1.5), ("Oil & Gas E&P", 300, -4)])
    sec = snap([("Technology", 1500, 1.1), ("Energy", 300, -4)])
    delta = "date,name,rank_week\n2026-12-15,Semis,1\n2026-12-15,Software - Application,2\n2026-12-15,Oil & Gas E&P,3\n"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');")
        page.route("**/data/**", lambda r: r.fulfill(status=404))
        page.route("**/finviz_sector_industry_map.json",
                   lambda r: r.fulfill(body=json.dumps(tax), content_type="application/json"))
        page.route("**/industries/snapshots.csv", lambda r: r.fulfill(body=ind, content_type="text/plain"))
        page.route("**/sectors/snapshots.csv", lambda r: r.fulfill(body=sec, content_type="text/plain"))
        page.route("**/industries/deltas.csv", lambda r: r.fulfill(body=delta, content_type="text/plain"))
        page.route("**/sectors/deltas.csv", lambda r: r.fulfill(body=delta, content_type="text/plain"))
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        wait_app_ready(page)
        page.click("#legacy-tab")
        page.locator("[data-tab='strength']").click()
        page.locator(".strength-view-btn[data-view='map']").click()
        wait_until(page, lambda: page.locator(".gmap-tile").count() == 3)
        assert page.locator("#strength-group-toggle").is_hidden()
        assert page.locator("#strength-list").is_hidden()
        box = page.locator("#gmap-box").inner_text()
        assert "SW Application" in box and "+3.2%" in box
        assert "TECHNOLOGY" in box.upper()

        page.locator(".gmap-metric[data-metric='month']").click()
        wait_until(page, lambda: "Return, 1 month" in page.locator("#strength-map").inner_text())
        prefs = page.evaluate("JSON.parse(localStorage.getItem('fvt_group_map_prefs_v1'))")
        assert prefs == {"metric": "month", "size": "equal"}

        page.locator(".gmap-tile[data-gmap-name='Semis']").click()
        wait_until(page, lambda: page.locator("#peek-overlay").is_visible())
        assert "Semis" in page.locator("#peek-body").inner_text()

        page.locator("#peek-close").click()
        page.locator(".strength-view-btn[data-view='sustained']").click()
        wait_until(page, lambda: page.locator("#strength-map").is_hidden())
        assert page.locator("#strength-group-toggle").is_visible()
        browser.close()
