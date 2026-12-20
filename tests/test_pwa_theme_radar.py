"""
Theme radar (THEME-RADAR): waves and wording in docs/index.html, plus the Strength → Radar view.

Node part: runs the page's own radarFacts() / radarWaveText() / radarName(), extracted verbatim
(same approach as test_pwa_participation.py). Browser part: Strength → Radar renders rows from a
stubbed radar_recent.json, expands one, and a Lookup group shows its "Radar today" line.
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
const [facts, wave, nm, newWaves, fresh] = eval(
    grab('const RADAR_MIN_NAMES', '    // Thresholds for the Rotation view')
  + grab('function radarFacts', '    // "How the theme unfolds" chart')
  + grab('    function radarNewWaves', '    function openThemesView')
  + grab('    function radarFreshness', '    // Radar view line')
  + ';[radarFacts, radarWaveText, radarName, radarNewWaves, radarFreshness]');
const inp = JSON.parse(process.argv[2]);
const out = {};
if (inp.b) { out.f = facts(inp.b); out.text = wave(out.f, inp.dates); }
if (inp.names) out.name = nm(inp.names, inp.sym);
if (inp.data) out.waves = newWaves(inp.data, inp.kind);
if (inp.fresh) out.fresh = fresh(inp.fresh.data, inp.fresh.newest);
console.log(JSON.stringify(out));
"""

node_only = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _run(inp):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(inp)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _dates(n):
    return [f"2026-{6 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]


def _basket(burst, lead=None):
    n = len(burst)
    return {"n": [10] * n, "lead_n": [10] * n, "burst": burst, "lead": lead or [4] * n,
            "lag": [3] * n, "bonde": [1] * n, "surge": [2] * n, "idx": [100.0] * n}


@node_only
def test_new_wave_after_quiet_stretch():
    burst = [0] * 40 + [3, 0, 4]
    out = _run({"b": _basket(burst), "dates": _dates(43)})
    f = out["f"]
    assert f["waveStart"] == 40 and f["waveDays"] == 2 and f["sinceLast"] == 0
    assert f["waveOpen"] and f["waveFromStart"]
    assert f["burst"] == 4 and f["mid"] == 3
    assert out["text"].startswith("wave since") and "2 burst days" in out["text"] and "one today" in out["text"]


@node_only
def test_two_names_is_not_a_burst_day():
    out = _run({"b": _basket([0] * 30 + [2, 2]), "dates": _dates(32)})
    assert out["f"]["waveStart"] is None
    assert out["text"].startswith("no burst day since")


@node_only
def test_gap_of_quiet_sessions_splits_waves():
    burst = [0] * 25 + [3] + [0] * 20 + [3, 0, 0]  # 21 sessions between: two waves
    out = _run({"b": _basket(burst), "dates": _dates(len(burst))})
    assert out["f"]["waveStart"] == 46 and out["f"]["waveDays"] == 1 and out["f"]["sinceLast"] == 2


@node_only
def test_wave_older_than_window_reads_as_count():
    burst = [3, 0] * 30  # never quiet: start unknown
    out = _run({"b": _basket(burst), "dates": _dates(60)})
    assert out["f"]["waveFromStart"] is False
    assert out["text"].startswith("burst days on 30 of 60 sessions")


@node_only
def test_closed_wave_and_lead_peak():
    lead = [1, 2, 9, 5] + [4] * 30
    burst = [0] * 5 + [3] + [0] * 28
    out = _run({"b": _basket(burst, lead), "dates": _dates(34)})
    assert not out["f"]["waveOpen"] and out["text"].startswith("last burst day")
    assert out["f"]["leadPeak"] == 9 and out["f"]["leadPeakIdx"] == 2


@node_only
def test_radar_name_maps_positional_fields():
    names = {"name_fields": ["r3", "list", "burst"], "names": {"AAA": [4.2, "L", 1]}}
    assert _run({"names": names, "sym": "AAA"})["name"] == {"r3": 4.2, "list": "L", "burst": 1}
    assert _run({"names": names, "sym": "ZZZ"})["name"] is None


# ── Browser ─────────────────────────────────────────────────────────────────
def _payload():
    n = 25  # > RADAR_QUIET_SESSIONS, so a burst on the last day is a known new wave
    dates = [f"2026-11-{d:02d}" for d in range(1, n + 1)]
    fields = ["r3", "r10", "dv", "vr", "x21", "list", "burst", "bonde", "surge"]
    names = {"AAA": [6.1, 9.0, 900, 2.4, 5.0, "L", 1, 0, 1], "BBB": [4.5, 16.0, 150, 1.1, 3.0, "M", 1, 1, 0],
             "CCC": [5.0, 2.0, 120, 1.0, 2.0, "G", 1, 0, 0], "DDD": [-1.0, -3.0, 50, 0.8, -2.0, "G", 0, 0, 0]}

    def series(last, rest=0):
        return [rest] * (n - 1) + [last]
    hot = {"n": series(4, 4), "lead_n": series(4, 4), "burst": series(3), "lead": series(1, 1),
           "lag": series(2, 2), "bonde": series(1), "surge": series(1),
           "idx": [100 + i for i in range(n)], "members": ["AAA", "BBB", "CCC", "DDD"]}
    cold = {"n": series(3, 3), "lead_n": series(3, 3), "burst": series(0), "lead": series(0),
            "lag": series(3, 3), "bonde": series(0), "surge": series(0),
            "idx": [100 - i for i in range(n)], "members": ["DDD"]}
    return {"schema": 1, "dates": dates, "rules": {}, "name_fields": fields, "names": names,
            "baskets": {"industry": {"Semiconductors": hot, "Gold": cold}, "theme": {"Robotics": cold}}}


@node_only
def test_new_waves_lists_fresh_waves_only():
    data = _payload()
    out = _run({"data": data, "kind": "industry"})
    assert out["waves"] == [{"name": "Semiconductors", "start": data["dates"][-1], "burst": 3}]
    assert _run({"data": data, "kind": "theme"})["waves"] == []
    assert _run({"data": {"dates": [], "baskets": {}}, "kind": "industry"})["waves"] == []


def test_themes_radar_view_renders_and_expands(static_server):
    body = json.dumps(_payload())
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        route_data_locally(page)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true')")
        page.route("**/radar_recent.json", lambda r: r.fulfill(body=body, content_type="application/json"))
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".radar-row")
        assert page.locator("#themes-intro-box").count() == 1
        assert page.locator('.strength-view-btn[data-view="radar"]').count() == 0
        rows = page.locator(".radar-row")
        assert rows.first.get_attribute("data-name") == "Semiconductors"  # most bursting first
        text = page.inner_text("#themes-list")
        assert "New burst waves" in text and "NaN" not in text and "undefined" not in text
        page.click('.radar-row-btn[data-name="Semiconductors"]')
        page.wait_for_selector(".radar-member")
        members = page.locator('.radar-row[data-name="Semiconductors"] .radar-member')
        assert members.count() == 4
        detail = page.inner_text('.radar-row[data-name="Semiconductors"]').lower()
        assert "leading" in detail and "lagging" in detail
        page.click('.radar-kind-btn[data-kind="theme"]')
        page.wait_for_selector('.radar-row[data-name="Robotics"]')
        assert not errors, errors
        b.close()


@node_only
def test_radar_freshness_names_both_dates():
    d = {"dates": ["2026-12-10", "2026-12-11"]}
    assert _run({"fresh": {"data": d, "newest": "2026-12-14"}})["fresh"] == \
        {"last": "2026-12-11", "newest": "2026-12-14", "behind": True}
    assert _run({"fresh": {"data": d, "newest": "2026-12-11"}})["fresh"]["behind"] is False
    assert _run({"fresh": {"data": {"dates": []}, "newest": "2026-12-11"}})["fresh"] is None
    assert _run({"fresh": {"data": d, "newest": None}})["fresh"] is None


@node_only
def test_waves_file_shape_gives_the_same_new_waves():
    full = _payload()
    small = {"dates": full["dates"], "baskets": {k: {n: {"burst": b["burst"]} for n, b in bs.items()}
                                                 for k, bs in full["baskets"].items()}}
    for kind in ("industry", "theme"):
        assert _run({"data": small, "kind": kind})["waves"] == _run({"data": full, "kind": kind})["waves"]


def test_trader_filter_sort_and_prefs_persist(static_server):
    full = _payload()
    body = json.dumps(full)
    waves_body = json.dumps({"dates": full["dates"], "baskets": {
        k: {n: {"burst": b["burst"]} for n, b in bs.items()} for k, bs in full["baskets"].items()}})
    full_requests = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        route_data_locally(page)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true')")
        page.route("**/radar_recent.json", lambda r: (full_requests.append(r.request.url),
                                                      r.fulfill(body=body, content_type="application/json")))
        page.route("**/radar_waves.json", lambda r: r.fulfill(body=waves_body, content_type="application/json"))
        url = static_server(ROOT / "docs").url
        page.goto(url, wait_until="domcontentloaded")
        # Today: one line naming the new wave, from the small waves file only (RADAR-TODAY-SIZE)
        page.wait_for_selector("#today-radar-line .today-wave-chip")
        assert "Semiconductors" in page.inner_text("#today-radar-line")
        assert full_requests == []
        page.click("#today-radar-line .today-wave-chip")
        page.wait_for_function("() => document.querySelector('.tab-btn.tab-active').dataset.tab === 'themes'")
        page.wait_for_selector('.radar-row[data-name="Semiconductors"] .radar-member')
        # Martin Luk: only the Leading/Lagging read, sorted by Leading %, no burst waves strip
        page.click('.radar-trader-btn[data-trader="luk"]')
        sorts = page.eval_on_selector_all(".radar-sort-btn", "els => els.map(e => e.dataset.sort)")
        assert sorts == ["lead", "ret", "name"]  # 1M sort (RADAR-ORDER) is on every trader
        assert page.eval_on_selector(".radar-sort-btn.bg-slate-600", "e => e.dataset.sort") == "lead"
        assert page.locator(".radar-wave-chip").count() == 0
        assert "Martin Luk" in page.inner_text(".radar-trader-note")
        assert "Burst" not in page.inner_text(".radar-legend")
        # Saved: survives a reload
        page.reload(wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".radar-row")
        assert page.eval_on_selector(".radar-trader-btn.bg-sky-600", "e => e.dataset.trader") == "luk"
        # Back to All: every column and the waves strip return
        page.click('.radar-trader-btn[data-trader="all"]')
        assert page.locator(".radar-wave-chip").count() == 1
        # Participation sub-view lives on Themes too
        page.click('.themes-view-btn[data-tview="participation"]')
        assert page.eval_on_selector(".themes-view-btn.bg-slate-600", "e => e.dataset.tview") == "participation"
        assert not errors, errors
        b.close()
