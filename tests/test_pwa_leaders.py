"""
Themes → Leaders (LEADERS, 2026-12-15) in docs/index.html: a bottom-up, Minervini-style screen.

Node: the pure helpers (leaderPass, leaderSeriesKey, leaderGroups, leaderSort,
leaderMarketSeries) extracted verbatim and run on a small radar-shaped file. Playwright: the view
renders from a stubbed schema-4 radar file, screen pills change the groups, Stocks mode lists
names with their industry, a group opens on Radar, an older file shows the wait line, and Lookup's
"Radar today" shows the stock's RS / template line.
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
const fns = eval('const LEADERS_MIN_NAMES = 5; const LEADERS_HEAT_FULL_PCT = 50;' + grab('    const TT_CRITERIA = ', '    const LEADERS_TT_CHOICES')
  + grab('    function radarName(', '    // "How the theme unfolds"')
  + grab('    // ── SCREEN core', '    // ── end SCREEN core')
  + grab('    function leaderPass(', '    function loadLeadersPrefs(')
  + grab('    function leaderCriteriaCounts(', '    function leaderTemplateHtml(')
  + ';({leaderPass, leaderSeriesKey, leaderGroups, leaderSort, leaderMarketSeries, radarMemberIndex, leaderCriteriaCounts, leaderMissed, leaderHeatValues})');
const [fn, args] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(fns[fn](...args)));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


FIELDS = ["r3", "r10", "dv", "vr", "x21", "list", "burst", "bonde", "surge", "rs", "tt", "h52", "nh", "ttm", "tts"]


def _n(rs, tt, h52, nh=0, burst=0, dv=200.0, ttm=None, tts=None):
    if ttm is None and tt is not None:
        ttm = (1 << tt) - 1          # the first `tt` criteria met
    if tts is None and tt == 8:
        tts = 30
    return [1.0, 2.0, dv, 1.0, 3.0, "L", burst, 0, 0, rs, tt, h52, nh, ttm, tts]


DATES = ["2026-12-09", "2026-12-10", "2026-12-11"]
DATA = {
    "schema": 4, "dates": DATES, "rules": {}, "name_fields": FIELDS,
    "coverage": {"symbols": 6, "priced": 6},
    "names": {
        "AAA": _n(95, 8, 0.0, nh=1, burst=1),   # template, new high, burst
        "BBB": _n(85, 8, -10.0, tts=3),         # template, 10% off the high, passing 3 sessions
        "CCC": _n(60, 6, -30.0),                # fails
        "DDD": _n(90, 8, -3.0, dv=20.0),        # template, thin
        "EEE": _n(None, None, None),            # under a year of prices
        "FFF": _n(40, 3, -40.0),
    },
    "baskets": {
        "industry": {
            "Semis": {"members": ["AAA", "BBB", "CCC"], "n": [3, 3, 3], "tt_n": [3, 3, 3],
                      "tt": [0, 1, 2], "nh": [0, 0, 1]},
            "Software": {"members": ["DDD", "EEE", "FFF"], "n": [3, 3, 3], "tt_n": [2, 2, 2],
                         "tt": [1, 1, 1], "nh": [0, 0, 0]},
        },
        "theme": {"AI": {"members": ["AAA", "DDD"], "n": [2, 2, 2], "tt_n": [2, 2, 2],
                         "tt": [2, 2, 2], "nh": [0, 0, 1]}},
    },
}
TT = {"ttMin": 8, "newMax": 0, "rsMin": 0, "offHigh": 0, "dvMin": 0, "nh": False, "burst": False, "bonde": False, "surge": False}


def _f(sym):
    return dict(zip(FIELDS, DATA["names"][sym]))


def test_pass_is_and_and_missing_input_fails():
    assert _run("leaderPass", _f("AAA"), TT) is True
    assert _run("leaderPass", _f("CCC"), TT) is False
    assert _run("leaderPass", _f("BBB"), {**TT, "offHigh": 5}) is False
    assert _run("leaderPass", _f("AAA"), {**TT, "rsMin": 90, "nh": True, "burst": True}) is True
    assert _run("leaderPass", _f("DDD"), {**TT, "dvMin": 100}) is False
    # no year of prices: an RS floor can't be confirmed
    assert _run("leaderPass", _f("EEE"), {**TT, "ttMin": 0, "rsMin": 70}) is False
    assert _run("leaderPass", _f("CCC"), {**TT, "ttMin": 6}) is True      # 6 of 8 is enough
    assert _run("leaderPass", _f("BBB"), {**TT, "newMax": 5}) is True     # passing 3 sessions
    assert _run("leaderPass", _f("AAA"), {**TT, "newMax": 5}) is False    # passing 30
    assert _run("leaderPass", None, TT) is False


def test_only_template_alone_or_new_highs_alone_have_history():
    assert _run("leaderSeriesKey", TT) == "tt"
    assert _run("leaderSeriesKey", {**TT, "rsMin": 70}) == "tt"   # the template already needs RS 70
    assert _run("leaderSeriesKey", {**TT, "rsMin": 80}) is None
    assert _run("leaderSeriesKey", {**TT, "ttMin": 0, "nh": True}) == "nh"
    assert _run("leaderSeriesKey", {**TT, "ttMin": 7}) is None
    assert _run("leaderSeriesKey", {**TT, "newMax": 5}) is None
    assert _run("leaderSeriesKey", {**TT, "burst": True}) is None


def test_groups_count_pass_over_eligible_with_delta():
    rows = {r["name"]: r for r in _run("leaderGroups", DATA, "industry", TT, 2)}
    semis, soft = rows["Semis"], rows["Software"]
    assert [x["sym"] for x in semis["pass"]] == ["AAA", "BBB"]      # RS order
    assert semis["eligible"] == 3 and semis["share"] == pytest.approx(2 / 3)
    assert semis["delta"] == 2                                       # stored tt 0 → 2
    assert soft["eligible"] == 2 and [x["sym"] for x in soft["pass"]] == ["DDD"]  # EEE too new
    # a today-only screen has no delta
    rows = {r["name"]: r for r in _run("leaderGroups", DATA, "industry", {**TT, "burst": True}, 2)}
    assert rows["Semis"]["delta"] is None and len(rows["Semis"]["pass"]) == 1


def test_sort_modes():
    rows = _run("leaderGroups", DATA, "industry", TT, 2)
    assert [r["name"] for r in _run("leaderSort", rows, "count")] == ["Semis", "Software"]
    # Semis 2/3 > Software 1/2; minNames 1 so neither is pushed down for being small
    assert [r["name"] for r in _run("leaderSort", rows, "share", 1)] == ["Semis", "Software"]
    assert [r["name"] for r in _run("leaderSort", rows, "rising")] == ["Semis", "Software"]
    none = _run("leaderGroups", DATA, "industry", {**TT, "rsMin": 99}, 2)
    assert _run("leaderSort", none, "count") == []


def test_market_series_sums_industries_and_member_index():
    m = _run("leaderMarketSeries", DATA)
    assert m == {"tt": [1, 2, 3], "nh": [0, 0, 1], "ok": [5, 5, 5]}
    idx = _run("radarMemberIndex", DATA)
    assert idx["AAA"] == {"industry": ["Semis"], "theme": ["AI"]}
    assert idx["EEE"] == {"industry": ["Software"], "theme": []}


def _page(p, static_server, radar, prefs="{view:'leaders'}", gap=None, now=None):
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 390, "height": 844})
    route_data_locally(page)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');"
                         f"localStorage.setItem('fvt_radar_prefs_v1', JSON.stringify({prefs}));")
    page.route("**/radar_recent.json", lambda r: r.fulfill(body=json.dumps(radar), content_type="application/json"))
    page.route("**/radar_waves.json", lambda r: r.fulfill(status=404, body=""))   # else tonight's real file wins over the fixture
    if now is not None:     # the page's clock starts here
        page.add_init_script(f"{{ const D = Date, off = D.parse('{now}') - D.now(); window.Date = class extends D {{ constructor(...a) {{ if (a.length) super(...a); else super(D.now() + off); }} static now() {{ return D.now() + off; }} }}; }}")
    if gap is not None:
        page.route("**/gap_checks.json", lambda r: r.fulfill(body=json.dumps(gap), content_type="application/json"))
    page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
    page.click('.tab-btn[data-tab="themes"]')
    return b, page, errors


def _padded(n=11):
    """DATA with n sessions (default change-vs is 10d): earlier sessions copy the first one."""
    pad = n - len(DATES)
    out = json.loads(json.dumps(DATA))
    out["dates"] = [f"2026-11-{d:02d}" for d in range(10, 10 + pad)] + DATES
    for bs in out["baskets"].values():
        for b in bs.values():
            for k, v in b.items():
                if k != "members":
                    b[k] = [v[0]] * pad + v
    return out


def test_leaders_view_renders_screens_and_opens_radar(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, _padded())
        page.wait_for_selector(".leader-row")
        names = page.eval_on_selector_all(".leader-row", "els => els.map(e => e.dataset.name)")
        assert names == ["Semis", "Software"]
        assert "2 / 3" in page.inner_text(".leader-row[data-name='Semis']")
        assert "▲2" in page.inner_text(".leader-row[data-name='Semis']")
        assert "3 pass the trend template" in page.inner_text(".leader-market")
        assert "3 of 5 stocks pass" in page.inner_text(".leader-count")
        # tighten: RS ≥ 90 leaves AAA and DDD; history column goes away
        page.fill(".leader-num[data-key='rsMin']", "90")
        page.dispatch_event(".leader-num[data-key='rsMin']", "change")
        assert page.inner_text(".leader-row[data-name='Semis']").count("▲") == 0
        assert "AAA" in page.inner_text(".leader-row[data-name='Semis']")
        assert "BBB" not in page.inner_text(".leader-row[data-name='Semis']")
        saved = json.loads(page.evaluate("localStorage.getItem('fvt_leaders_prefs_v1')"))
        assert saved["scr"]["rsMin"] == 90
        # Stocks mode: names in RS order with their industry
        page.click(".leader-mode[data-mode='stocks']")
        syms = page.eval_on_selector_all(".leader-stock button[data-sym]", "els => els.map(e => e.dataset.sym)")
        assert syms == ["AAA", "DDD"]
        assert "Semis" in page.inner_text(".leader-stock") and "AI" in page.inner_text(".leader-stock")
        # a group opens on Radar
        page.click(".leader-stock .leader-grp[data-name='Semis']")
        page.wait_for_selector(".radar-row[data-name='Semis']")
        assert errors == []
        b.close()


def test_leaders_wait_for_a_schema_4_file(static_server):
    old = {**DATA, "schema": 3, "name_fields": FIELDS[:9], "names": {k: v[:9] for k, v in DATA["names"].items()}}
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, old)
        page.wait_for_selector(".leaders-wait")
        assert page.locator(".leader-row").count() == 0
        assert errors == []
        b.close()


_LOOKUP_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const data = JSON.parse(process.argv[2]);
const state = { radarData: data };
const escapeHtml = x => String(x);
const guideInfoBtn = id => `[i:${id}]`;
const radarFacts = () => ({ burst: 1, surge: 0, bonde: 0, lead: 1, mid: 1, lag: 1, waveStart: null });
const radarWaveText = () => '';
const fns = eval(grab('    const TT_CRITERIA = ', '    const LEADERS_TT_CHOICES')
  + grab('    function leaderCriteriaCounts(', '    function leaderTemplateHtml(')
  + grab('    function radarName(', '    // "How the theme unfolds"')
  + grab('    function radarLookupHtml(', '    window.__openRadar') + ';({radarLookupHtml})');
console.log(JSON.stringify([fns.radarLookupHtml('Semis', 'AAA'), fns.radarLookupHtml('Semis', 'BBB'), fns.radarLookupHtml('Software', 'EEE')]));
"""


def test_lookup_radar_line_shows_rs_and_template():
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _LOOKUP_HARNESS, str(INDEX), json.dumps(DATA)],
                       capture_output=True, text=True, check=True)
    aaa, bbb, eee = json.loads(r.stdout)
    assert "RS <span class=\"text-emerald-300\">95</span>" in aaa and "8 of 8" in aaa
    assert "at a new 52-week closing high" in aaa and "[i:leaders]" in aaa
    assert "10.0% below its 52-week closing high" in bbb and "(3 sessions)" in bbb
    assert "radar-me-tt" not in eee          # under a year of prices: no line


def test_criteria_counts_and_missed_labels():
    out = _run("leaderCriteriaCounts", DATA)
    assert out["eligible"] == 5                         # EEE has no year of prices
    assert out["counts"][0] == 5 and out["counts"][7] == 3   # AAA/BBB/DDD meet all 8
    missed = _run("leaderMissed", (1 << 6) - 1)          # first 6 met
    assert missed == ["Within 25% of the 52-week high", "RS rating 70+"]
    assert _run("leaderMissed", None) is None


def test_leader_heat_values_scale_to_full_at_half_passing():
    # HEAT-MORE: passing / members with a year of prices, 50%+ = full colour, gaps stay null.
    out = _run("leaderHeatValues", [1, 5, None, 9, 2], [10, 10, 10, 10, 0], 4)
    assert out == [100.0, None, 100.0, None]
    assert _run("leaderHeatValues", [2], [10], 40) == [40.0]
