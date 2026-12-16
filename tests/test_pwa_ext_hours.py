"""
EXT-HOURS (2026-12-16): premarket / after-hours reads from the worker's GET /ext.

Node: the pure helpers (ET window, which part of a quote to show, vs trigger, Morning row order).
Playwright: with the clock at 17:30 ET and /ext stubbed, Picks Focus rows carry an "AH" chip,
the levels sheet has an Ext column, and Morning → Ext hours lists the Focus names.
"""

import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlparse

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
const src = 'const window = {}; const state = {};'
  + grab('    const NYSE_HOLIDAYS', ']);') + ']);'
  + grab('    function _pF(v)', '    // ──')
  + grab('    // ── Extended hours (EXT-HOURS', '    // Fetch reads for tickers')
  + grab('    // Pure: rows for the Ext view', '    function extViewHtml()')
  + ';({etClock, extWindow, extRead, extVsTrigger, extRows})';
const fns = eval(src);
const [fn, args] = JSON.parse(process.argv[2]);
if (fn === 'etClock' || fn === 'extWindow') args[0] = new Date(args[0]);
const out = fns[fn](...args);
console.log(JSON.stringify(out === undefined ? null : out));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_et_clock_and_window():
    c = _run("etClock", "2026-12-15T14:31:00Z")            # Tue 09:31 EST
    assert c == {"date": "2026-12-15", "mins": 9 * 60 + 31, "dow": 2}
    assert _run("extWindow", "2026-12-15T09:00:00Z") == "pre"    # 04:00 ET
    assert _run("extWindow", "2026-12-15T14:29:00Z") == "pre"    # 09:29
    assert _run("extWindow", "2026-12-15T14:30:00Z") is None     # 09:30 open
    assert _run("extWindow", "2026-12-15T20:59:00Z") is None     # 15:59
    assert _run("extWindow", "2026-12-15T21:00:00Z") == "post"   # 16:00
    assert _run("extWindow", "2026-12-16T05:00:00Z") == "post"   # 00:00 overnight
    assert _run("extWindow", "2026-12-19T15:00:00Z") == "post"   # Saturday
    assert _run("extWindow", "2026-07-15T08:00:00Z") == "pre"    # 04:00 EDT
    assert _run("extWindow", "2026-12-25T13:00:00Z") == "post"   # Christmas morning: last session's AH


def _q(session, **kw):
    base = {"date": "2026-12-15", "session": session, "prevClose": 100, "regClose": 102,
            "pre": {"last": 101, "high": 101.5, "low": 100.5, "time": 1, "chg": 1.0},
            "post": {"last": 99.96, "high": 102, "low": 99.5, "time": 2, "chg": -2.0}}
    base.update(kw)
    return base


def test_ext_read_picks_the_session_part():
    pre = _run("extRead", _q("pre"))
    assert pre["label"] == "Pre" and pre["chg"] == 1.0 and pre["base"] == 100
    post = _run("extRead", _q("post"))
    assert post["label"] == "AH" and post["last"] == 99.96 and post["base"] == 102
    assert _run("extRead", _q("closed"))["label"] == "AH"           # overnight / weekend
    assert _run("extRead", _q("regular")) is None
    assert _run("extRead", _q("pre", pre=None)) is None
    assert _run("extRead", _q("post", post={"last": 1, "chg": None})) is None
    assert _run("extRead", {"error": "bad_symbol"}) is None
    assert _run("extRead", None) is None


def test_ext_vs_trigger():
    read = {"last": 105}
    assert _run("extVsTrigger", read, 100, 2.5) == pytest.approx(2.0)
    assert _run("extVsTrigger", {"last": 99}, 100, 2) == pytest.approx(-0.5)
    assert _run("extVsTrigger", read, 100, 0) is None
    assert _run("extVsTrigger", None, 100, 2) is None


def test_ext_rows_sorts():
    items = [{"ticker": "A", "src": "Focus", "score": 0.5}, {"ticker": "B", "src": "Focus", "score": 0.9},
             {"ticker": "W", "src": "Watch", "score": None}, {"ticker": "C", "src": "Focus", "score": 0.7}]
    reads = {"A": {"last": 10, "chg": -3.0}, "B": {"last": 20, "chg": 0.5}, "W": {"last": 5, "chg": 6.0}, "C": None}
    rows_by = {"A": {"High": "9", "ATR": "0.5"}, "B": {"High": "21", "ATR": ""}}
    out = _run("extRows", items, reads, rows_by, "focus")
    assert [r["ticker"] for r in out] == ["B", "C", "A", "W"]
    a = next(r for r in out if r["ticker"] == "A")
    assert a["trigger"] == 9 and a["vsTrig"] == pytest.approx(2.0)
    b = next(r for r in out if r["ticker"] == "B")
    assert b["trigger"] == 21 and b["vsTrig"] is None
    assert [r["ticker"] for r in _run("extRows", items, reads, rows_by, "move")] == ["W", "A", "B", "C"]


# ── Playwright ──────────────────────────────────────────────────────────────

# Shift the page clock to Tue 2026-12-15 17:30 ET (after hours); Playwright 1.44 has no page.clock.
_CLOCK = """
(() => { const D = Date, off = D.UTC(2026, 11, 15, 22, 30) - D.now();
  class FD extends D { constructor(...a) { if (a.length) super(...a); else super(D.now() + off); } static now() { return D.now() + off; } }
  window.Date = FD; })();
"""


def _ext_body(url):
    tickers = parse_qs(urlparse(url).query)["t"][0].split(",")
    quotes = {}
    for i, t in enumerate(tickers):
        chg = -2.5 if t == "ANET" else (0.2 if i % 2 else -0.3)
        quotes[t] = {"date": "2026-12-15", "session": "post", "prevClose": 100, "regClose": 170,
                     "pre": None, "post": {"last": 165.75 if t == "ANET" else 100, "high": 171, "low": 165,
                                           "vol": None, "time": 1797374400, "chg": chg}}
    return json.dumps({"quotes": quotes})


def test_after_hours_chip_levels_column_and_morning_view():
    server = start_static_server(ROOT / "docs")
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    body = FIXTURE.read_text(encoding="utf-8")
    calls = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            page = b.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
            page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
            page.route("**/workers.dev/**", lambda r: r.fulfill(status=404))

            def ext(route):
                calls.append(route.request.url)
                route.fulfill(body=_ext_body(route.request.url), content_type="application/json",
                              headers={"Access-Control-Allow-Origin": "*"})
            page.route(lambda u: "workers.dev/ext?" in u, ext)
            page.route("**/picks_latest.csv", lambda r: r.fulfill(body=body, content_type="text/plain"))
            page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
            page.add_init_script(_CLOCK)
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='picks']")
            page.evaluate("__setPicksView('focus')")
            page.wait_for_selector("#picks-list .ext-chip")
            chips = page.eval_on_selector_all("#picks-list .ext-chip", "els => els.map(e => e.textContent)")
            assert chips == ["AH -2.5%"], chips                 # only |move| >= 1% gets a chip
            anet = page.locator("#pick-levels tr", has_text="ANET").first.text_content()
            assert "-2.5%" in anet
            assert all(len(parse_qs(urlparse(u).query)["t"][0].split(",")) <= 20 for u in calls)

            page.click("[data-tab='morning']")
            page.evaluate("__setMorningView('ext')")
            page.wait_for_selector("#ext-view .ext-sym")
            view = page.inner_text("#ext-view")
            assert "ANET" in view and "-2.5%" in view
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
