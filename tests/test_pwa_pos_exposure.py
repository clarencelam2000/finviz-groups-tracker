"""POS-EXPOSURE (2026-12-19): Positions → Exposure panel. Pure model tests run in Node;
one Playwright test opens the panel on the signed-in Positions tab."""
import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

import pytest
from tests.pw_waits import wait_app_ready, wait_html
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "docs" / "index.html"
FUNCS = ["posDerive", "posExposureLookup", "radarName", "posExposureModel", "posExposureHtml"]

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [names, call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const n of names) {
  const i = src.indexOf('\n    function ' + n + '(');
  if (i < 0) throw new Error('missing ' + n);
  const j = src.indexOf('\n    }\n', i);
  code += src.slice(i, j + 7) + '\n';
}
const fn = eval('const escapeHtml = s => String(s); const fmtUsd = v => "$" + Math.round(v);' + code + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([FUNCS, call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def pos(tid, ticker, entry, stop, qty, last=None, state="open"):
    return {"trade_id": tid, "ticker": ticker, "entry_price": entry, "initial_stop": stop,
            "current_stop": stop, "initial_qty": qty, "remaining_qty": qty, "last_close": last,
            "state": state}


MEMBERS = {"Semiconductors": ["AAA", "BBB"], "Software - Application": ["CCC"]}
TAX = {"Technology": ["Semiconductors", "Software - Application"]}
CTX = {"picks": [], "members": MEMBERS, "taxonomy": TAX,
       "radar": {"name_fields": ["rs"], "names": {"AAA": [91]}}}


def test_value_fallback_and_null_last_close():
    rows = [pos("a", "AAA", 10, 9, 100, last=12), pos("b", "BBB", 20, 18, 50)]  # BBB no last
    m = _js("posExposureModel", rows, CTX)
    by = {x["ticker"]: x for x in m["positions"]}
    assert by["AAA"]["value"] == 1200 and by["BBB"]["value"] == 1000  # entry fallback
    assert by["BBB"]["openRisk"] is None and by["BBB"]["riskShare"] is None
    assert m["openRisk"] == 300 and by["AAA"]["riskShare"] == pytest.approx(100)


def test_pct_sums_to_100_and_sorted():
    rows = [pos("a", "AAA", 10, 9, 100, last=12), pos("b", "BBB", 20, 18, 50, last=25),
            pos("c", "CCC", 5, 4, 10, last=5)]
    m = _js("posExposureModel", rows, CTX)
    assert sum(x["pctBook"] for x in m["positions"]) == pytest.approx(100)
    assert sum(g["pctBook"] for g in m["byIndustry"]) == pytest.approx(100)
    assert sum(g["pctBook"] for g in m["bySector"]) == pytest.approx(100)
    vals = [x["value"] for x in m["positions"]]
    assert vals == sorted(vals, reverse=True)
    assert {x["ticker"]: x["rs"] for x in m["positions"]}["AAA"] == 91


def test_shared_industry_grouping():
    rows = [pos("a", "AAA", 10, 9, 100, last=12), pos("b", "BBB", 20, 18, 50, last=25),
            pos("c", "CCC", 5, 4, 10, last=5)]
    m = _js("posExposureModel", rows, CTX)
    semi = next(g for g in m["byIndustry"] if g["name"] == "Semiconductors")
    assert semi["count"] == 2 and semi["shared"] is True and semi["tickers"] == ["BBB", "AAA"]
    soft = next(g for g in m["byIndustry"] if g["name"] == "Software - Application")
    assert soft["shared"] is False
    assert m["bySector"][0]["name"] == "Technology" and m["bySector"][0]["count"] == 3


def test_unknown_industry_and_closed_rows_excluded():
    rows = [pos("a", "ZZZ", 10, 9, 10, last=10), pos("b", "AAA", 10, 9, 10, last=10, state="closing"),
            pos("c", "BBB", 10, 9, 10, last=10, state="closed")]
    m = _js("posExposureModel", rows, CTX)
    assert m["n"] == 1
    assert m["positions"][0]["industry"] == "Unknown" and m["positions"][0]["sector"] == "Unknown"


def test_unmapped_names_are_not_a_shared_group_and_unpriced_rows_are_marked():
    # Two names with no industry (ETFs, names outside the members file) are not one
    # concentration: no "2 in" chip; the label reads "Not mapped". A row with no last close
    # is valued at entry and says so; the header counts how many are priced.
    rows = [pos("a", "SPY", 10, 9, 10, last=10), pos("b", "SMH", 10, 9, 10),
            pos("c", "AAA", 10, 9, 10, last=10)]
    m = _js("posExposureModel", rows, CTX)
    unk = next(g for g in m["byIndustry"] if g["name"] == "Unknown")
    assert unk["count"] == 2 and unk["shared"] is False
    assert m["nPriced"] == 2
    import re
    text = re.sub(r"<[^>]+>", " ", _js("posExposureHtml", m))
    assert "Unknown" not in text and "Not mapped" in text and "2 in" not in text
    assert "2 of 3 priced" in text and text.count("at entry") == 1


def test_class_share_dot_matches_finviz_hyphen():
    ctx = {**CTX, "members": {**MEMBERS, "Insurance - Diversified": ["BRK-B"]},
           "taxonomy": {**TAX, "Financial": ["Insurance - Diversified"]}}
    m = _js("posExposureModel", [pos("a", "BRK.B", 10, 9, 10, last=10)], ctx)
    assert (m["positions"][0]["industry"], m["positions"][0]["sector"]) == ("Insurance - Diversified", "Financial")


def test_picks_row_wins_over_members():
    ctx = {**CTX, "picks": [{"Ticker": "AAA", "Industry": "Biotech", "Sector": "Healthcare"}]}
    m = _js("posExposureModel", [pos("a", "AAA", 10, 9, 10, last=10)], ctx)
    assert (m["positions"][0]["industry"], m["positions"][0]["sector"]) == ("Biotech", "Healthcare")


def test_empty_input_and_html():
    m = _js("posExposureModel", [], CTX)
    assert m["n"] == 0 and m["book"] == 0 and m["positions"] == []
    assert _js("posExposureHtml", m) == ""
    m2 = _js("posExposureModel", [pos("a", "AAA", 10, 9, 10, last=10),
                                 pos("b", "BBB", 10, 9, 10, last=10)], CTX)
    html = _js("posExposureHtml", m2)
    assert "By sector" in html and "By industry" in html and "2 in Semiconductors" in html


# ── Playwright ─────────────────────────────────────────────────────────────────────────
PORT = None
FAKE_TOKEN = "fake-pos-token-abc123"


@pytest.fixture(scope="module")
def server():
    global PORT
    proc = start_static_server(ROOT / "docs")
    PORT = proc.port
    yield proc
    proc.terminate()
    proc.wait()


def _json(route, obj, status=200):
    route.fulfill(status=status, body=json.dumps(obj), content_type="application/json")


def test_exposure_panel_opens_and_lists_groups(server):
    from playwright.sync_api import sync_playwright
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    rows = [{**pos("a", "AAA", 10, 9, 100, last=12), "stop_basis": "prior_day_low", "entry_date": "2026-12-10", "meta": {}},
            {**pos("b", "BBB", 20, 18, 50, last=25), "stop_basis": "prior_day_low", "entry_date": "2026-12-10", "meta": {}}]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        # CI pins playwright 1.44: "**/positions**" style globs don't match subpaths, so route by predicate.
        page.route(lambda u: "cdn.tailwindcss.com" in u,
                   lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
        page.route(lambda u: "cdnjs.cloudflare.com" in u,
                   lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
        page.route("**/*.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
        page.route("**/picks_latest.csv", lambda r: r.fulfill(body="date,list_category,Ticker\n", content_type="text/plain"))
        page.route("**/releases.json", lambda r: _json(r, {"current": "", "releases": []}))
        for name in ("radar_waves.json", "theme_members.json"):
            page.route(f"**/{name}", lambda r: r.fulfill(status=404, body=""))
        page.route("**/radar_recent.json", lambda r: _json(r, {"name_fields": ["rs"], "names": {"AAA": [88]}, "dates": []}))
        page.route("**/finviz_sector_industry_map.json", lambda r: _json(r, {"sectors": TAX}))
        page.route("**/industry_members.json", lambda r: _json(r, {"industries": MEMBERS}))
        page.route("**/watchlist*", lambda r: _json(r, {"watchlist": []}))
        page.route(lambda u: "/positions" in urlparse(u).path,
                   lambda r: _json(r, {"positions": rows if r.request.method == "GET" else {}}))
        page.add_init_script("try { localStorage.clear(); localStorage.setItem('fvt_intro_seen_v3','true');"
                             f" localStorage.setItem('fv_pos_token','{FAKE_TOKEN}'); }} catch(e){{}}")
        page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
        wait_app_ready(page)
        page.click("[data-tab='positions']")
        wait_html(page, "#positions-content", "pos-exposure")
        assert page.get_attribute("details.pos-exposure", "open") is None  # closed by default
        page.click("details.pos-exposure > summary")
        wait_html(page, "#pos-exposure-body", "2 in Semiconductors")
        html = page.inner_html("#pos-exposure-body")
        assert "By sector" in html and "Technology" in html and "RS 88" in html
        browser.close()
