"""
RS line vs SPY across the radar universe (RS-LINE-RADAR, 2026-12-16) in docs/index.html.

theme_radar.py schema 5 adds each stock's `rsl` (% below its RS line's 52-week high, 0 = at a
high), per-basket counts rsl / rslp and radar_waves.json `rsl_names` {high, lead}.

Node: rsLineState, leaderPass / leaderEligible / leaderSeriesKey with the two RS line toggles,
leaderGroups eligibility, the market series (full and waves files) and pickRsLine.
Playwright: Themes → Leaders shows the toggles only on a schema-5 file and filters to the
RS-line stocks; the Picks row chip and the Today line read radar_waves.json.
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
const fns = eval('const LEADERS_MIN_NAMES = 5; const LEADERS_MIN_SCHEMA = 4; const RS_LINE_MIN_SCHEMA = 5; const state = JSON.parse(process.argv[3] || "{}");'
  + grab('    function radarName(', '    // "How the theme unfolds"')
  + grab('    // ── SCREEN core', '    // ── end SCREEN core')
  + grab('    function leaderPass(', '    function loadLeadersPrefs(')
  + grab('    let _pickRsl = ', '    function pickIndustryTemplate(')
  + ';({rsLineAvailable, rsLineState, leaderPass, leaderEligible, leaderSeriesKey, leaderGroups, leaderMarketSeries, templateMarketSeries, pickRsLine})');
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


FIELDS = ["r3", "r10", "dv", "vr", "x21", "list", "burst", "bonde", "surge", "rs", "tt", "h52", "nh", "ttm", "tts", "rsl"]


def _n(rs, tt, h52, nh, rsl):
    ttm = None if tt is None else (1 << tt) - 1
    return [1.0, 2.0, 200.0, 1.0, 3.0, "L", 0, 0, 0, rs, tt, h52, nh, ttm, 30 if tt == 8 else None, rsl]


DATES = ["2026-12-14", "2026-12-15"]
NAMES = {
    "LEAD": _n(95, 8, -4.0, 0, 0),       # RS line at a high, price 4% off its high → before price
    "BOTH": _n(90, 8, 0.0, 1, 0),        # both at highs
    "OFF": _n(80, 8, -2.0, 0, -3.5),     # line 3.5% below its high
    "NEW": _n(None, None, None, 0, None),  # under a year of prices
}
FULL = {
    "schema": 5, "dates": DATES, "name_fields": FIELDS, "names": NAMES, "rules": {"rs_line_bench": "SPY"},
    "baskets": {"industry": {
        "Semiconductors": {"members": ["LEAD", "BOTH", "OFF", "NEW"], "tt": [2, 3], "tt_n": [3, 3], "nh": [0, 1],
                           "rsl": [1, 2], "rslp": [0, 1]},
        "Banks - Regional": {"members": [], "tt": [0, 0], "tt_n": [0, 0], "nh": [0, 0],
                             "rsl": [4, 5], "rslp": [2, 2]},
    }},
}
WAVES = {
    "schema": 5, "dates": DATES, "generated_at": "x", "baskets": {"industry": {}},
    "market": {"tt": [10, 12], "tt_n": [40, 40], "nh": [3, 4], "rsl": [7, 9], "rslp": [2, 3]},
    "rsl_names": {"high": ["BOTH", "BRK-B", "LEAD"], "lead": ["LEAD"]},
}
OFF = {"ttMin": 0, "newMax": 0, "rsMin": 0, "offHigh": 0, "dvMin": 0, "nh": False, "burst": False,
       "bonde": False, "surge": False, "rsl": False, "rslp": False}


def _row(sym):
    return dict(zip(FIELDS, NAMES[sym]))


def test_rs_line_state():
    assert _run("rsLineState", _row("LEAD")) == "lead"
    assert _run("rsLineState", _row("BOTH")) == "high"
    assert _run("rsLineState", _row("OFF")) is None
    assert _run("rsLineState", _row("NEW")) is None
    # at a high but no year of prices for the template → can't say "before price"
    assert _run("rsLineState", {"rsl": 0, "nh": 0, "tt": None}) == "high"


def test_leader_pass_and_eligibility_with_rs_line_toggles():
    rsl, rslp = {**OFF, "rsl": True}, {**OFF, "rslp": True}
    assert [s for s in NAMES if _run("leaderPass", _row(s), rsl)] == ["LEAD", "BOTH"]
    assert [s for s in NAMES if _run("leaderPass", _row(s), rslp)] == ["LEAD"]
    assert _run("leaderEligible", _row("NEW"), rsl) is False      # no RS line value
    assert _run("leaderEligible", _row("OFF"), rsl) is True
    assert _run("leaderEligible", _row("NEW"), OFF) is True


def test_series_key_for_rs_line_screens():
    assert _run("leaderSeriesKey", {**OFF, "rsl": True}) == "rsl"
    assert _run("leaderSeriesKey", {**OFF, "rsl": True, "rslp": True}) == "rslp"
    assert _run("leaderSeriesKey", {**OFF, "ttMin": 8, "rsl": True}) is None     # mixed: today-only
    assert _run("leaderSeriesKey", {**OFF, "nh": True, "rsl": True}) is None
    assert _run("leaderSeriesKey", {**OFF, "ttMin": 8}) == "tt"


def test_leader_groups_rs_line_screen_counts_and_delta():
    rows = _run("leaderGroups", FULL, "industry", {**OFF, "rsl": True}, 1)
    semi = next(r for r in rows if r["name"] == "Semiconductors")
    assert [x["sym"] for x in semi["pass"]] == ["LEAD", "BOTH"]
    assert semi["eligible"] == 3 and semi["delta"] == 1 and semi["series"] == [1, 2]


def test_market_series_carry_rs_line_counts_from_either_file():
    full = _run("leaderMarketSeries", FULL)
    assert full["rsl"] == [5, 7] and full["rslp"] == [2, 3]
    waves = _run("templateMarketSeries", WAVES)
    assert waves["rsl"] == [7, 9] and waves["rslp"] == [2, 3]
    old = {**WAVES, "schema": 4, "market": {k: v for k, v in WAVES["market"].items() if not k.startswith("rsl")}}
    assert "rsl" not in _run("templateMarketSeries", old)


def test_pick_rs_line_reads_waves_names_or_the_full_file():
    assert _run("pickRsLine", "LEAD", state={"radarWaves": WAVES}) == "lead"
    assert _run("pickRsLine", "BRK.B", state={"radarWaves": WAVES}) == "high"   # Yahoo symbol form
    assert _run("pickRsLine", "OFF", state={"radarWaves": WAVES}) is None
    assert _run("pickRsLine", "BOTH", state={"radarData": FULL}) == "high"
    assert _run("pickRsLine", "LEAD", state={"radarWaves": {**WAVES, "schema": 4}}) is None


# ── Playwright ──────────────────────────────────────────────────────────────
def _picks_csv():
    with FIXTURE.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols, rows = list(reader.fieldnames), list(reader)
    base = next(r for r in rows if r["ticker"] == "ANET")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for t in ("LEAD", "OFF"):
        w.writerow(dict(base, ticker=t, Ticker=t))
    return buf.getvalue()


def _open(p, server, radar=None, waves=None, picks=None, prefs=None):
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
    page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/picks_latest.csv", lambda r: r.fulfill(body=picks or "ticker\n", content_type="text/plain"))
    rb = json.dumps(radar) if radar is not None else None
    page.route("**/radar_recent.json", lambda r: r.fulfill(body=rb, content_type="application/json") if rb else r.fulfill(status=404))
    wb = json.dumps(waves) if waves is not None else None
    page.route("**/radar_waves.json", lambda r: r.fulfill(body=wb, content_type="application/json") if wb else r.fulfill(status=404))
    page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true');"
                         + (f"localStorage.setItem('fvt_leaders_prefs_v1', JSON.stringify({json.dumps(prefs)}));" if prefs else "")
                         + "localStorage.setItem('fvt_radar_prefs_v1', JSON.stringify({view:'leaders'})); } catch(e){}")
    page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
    wait_app_ready(page)
    return b, page, errors


@pytest.fixture(scope="module")
def server():
    srv = start_static_server(ROOT / "docs")
    yield srv
    srv.terminate()


def test_leaders_rs_line_toggles_filter_and_mark_chips(server):
    with sync_playwright() as p:
        b, page, errors = _open(p, server, radar=FULL, prefs={"scr": {**OFF, "rslp": True}})
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".leader-tog[data-k='rsl']")
        page.wait_for_selector(".leader-chip")
        chips = page.eval_on_selector_all(".leader-chip", "els => els.map(e => e.dataset.sym)")
        assert chips == ["LEAD"]
        assert page.locator(".leader-chip .rsl-dot.text-blue-400").count() == 1
        assert "before price" in page.inner_text(".leader-market-rsl")
        page.click(".leader-tog[data-k='rslp']")       # off → nothing on: no groups listed
        page.click(".leader-tog[data-k='rsl']")
        page.wait_for_selector(".leader-chip[data-sym='BOTH']")
        assert sorted(page.eval_on_selector_all(".leader-chip", "els => els.map(e => e.dataset.sym)")) == ["BOTH", "LEAD"]
        assert not errors, errors
        b.close()


def test_leaders_hide_rs_line_toggles_on_a_schema_4_file(server):
    old = json.loads(json.dumps(FULL))
    old["schema"] = 4
    old["name_fields"] = FIELDS[:-1]
    old["names"] = {k: v[:-1] for k, v in NAMES.items()}
    with sync_playwright() as p:
        b, page, errors = _open(p, server, radar=old, prefs={"scr": {**OFF, "ttMin": 8, "rsl": True}})
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".leader-tog[data-k='nh']")
        assert page.locator(".leader-tog[data-k='rsl']").count() == 0
        page.wait_for_selector(".leader-chip")                 # the saved RS-line screen didn't empty the list
        page.fill(".leader-num[data-key='rsMin']", "70")
        page.dispatch_event(".leader-num[data-key='rsMin']", "change")   # any save keeps the RS-line toggle
        saved = json.loads(page.evaluate("localStorage.getItem('fvt_leaders_prefs_v1')"))
        assert saved["scr"]["rsl"] is True and saved["scr"]["rsMin"] == 70
        assert not errors, errors
        b.close()


def test_rs_line_available_needs_the_schema_and_spy():
    assert _run("rsLineAvailable", FULL) is True
    assert _run("rsLineAvailable", {**FULL, "rules": {"rs_line_bench": None}}) is False   # SPY didn't load
    assert _run("rsLineAvailable", {**FULL, "schema": 4}) is False
    assert _run("rsLineAvailable", None) is False


def test_picks_chip_and_today_line_from_waves(server):
    with sync_playwright() as p:
        b, page, errors = _open(p, server, waves=WAVES, picks=_picks_csv())
        page.click("[data-tab='today']")
        page.wait_for_selector(".today-leaders-rsl")
        assert "9 RS-line highs" in page.inner_text(".today-leaders-rsl")
        page.click("[data-tab='picks']")
        page.wait_for_selector(".pick-rsl-chip", timeout=10000)
        texts = [t.strip() for t in page.eval_on_selector_all(".pick-rsl-chip", "els => els.map(e => e.innerText)")]
        assert texts == ["RS high before price"]                 # OFF has no chip
        assert not errors, errors
        b.close()
