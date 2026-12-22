"""
NAV-HISTORY (2026-12-16): browser history for tabs and Lookup results.

The phone's Back button / gesture goes back one screen (or closes the open sheet) instead of
leaving the app, and #<tab> / #lookup/<TICKER> / #lookup/<kind>/<group> open straight there.

Node: the pure helpers (navHashFor, navParse, navStep) and NAV_TABS vs the tab bar.
Playwright: tab hops + Back/Forward, Back closes Quick search and stays put, group deep link.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready, wait_until
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const i = s.indexOf('    const NAV_TABS'); const j = s.indexOf('    function navPush(', i);
if (i < 0 || j < 0) throw new Error('nav block not found');
const fns = eval(s.slice(i, j) + ';({navHashFor, navParse, navStep, NAV_TABS})');
const [fn, args] = JSON.parse(process.argv[2]);
const out = fn === 'NAV_TABS' ? fns.NAV_TABS : fns[fn](...args);
console.log(JSON.stringify(out === undefined ? null : out));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_nav_tabs_match_the_tab_bar():
    html = INDEX.read_text(encoding="utf-8")
    bar = re.findall(r'class="tab-btn[^"]*" data-tab="([a-z]+)"', html)
    assert bar and sorted(_run("NAV_TABS")) == sorted(bar)


def test_hash_round_trips():
    for route in [{"tab": "picks"}, {"sym": "BRK-B"}, {"group": "Semiconductors", "key": "industries"},
                  {"group": "Drug Manufacturers—General", "key": "industries"},
                  {"group": "Space Tech", "key": "themes"}, {"group": "Energy", "key": "sectors"}]:
        h = _run("navHashFor", route)
        back = _run("navParse", h)
        if "sym" in route:
            assert back == {"tab": "lookup", "sym": "BRK-B"}
        elif "group" in route:
            assert back == {"tab": "lookup", "group": route["group"], "key": route["key"]}
        else:
            assert back == route
    assert _run("navHashFor", {"sym": "nvda"}) == "#lookup/NVDA"


def test_parse_ignores_hashes_it_did_not_write():
    for h in ["", "#", "#nope", "#lookup/", "#lookup/has space", "#lookup/foo/Bar", "#lookup/%E0%A4%A",
              "#lookup/industries/", "#picks/bogus", "#movers/focus", "#themes/a/b"]:
        assert _run("navParse", h) is None, h
    assert _run("navParse", "#lookup/nvda") == {"tab": "lookup", "sym": "NVDA"}
    assert _run("navHashFor", {"group": "X", "key": "bogus"}) == ""
    assert _run("navHashFor", {"tab": "bogus"}) == ""


def test_sub_view_hashes_round_trip():
    # NAV-HISTORY-VIEWS: Themes / Picks / Morning sub-views ride in the hash.
    for tab, view in [("themes", "leaders"), ("themes", "etfs"), ("picks", "focus"), ("morning", "watchlist")]:
        h = _run("navHashFor", {"tab": tab, "view": view})
        assert h == f"#{tab}/{view}"
        assert _run("navParse", h) == {"tab": tab, "view": view}
    # A view the tab doesn't have is dropped, not written.
    assert _run("navHashFor", {"tab": "picks", "view": "leaders"}) == "#picks"
    assert _run("navHashFor", {"tab": "movers", "view": "focus"}) == "#movers"
    assert _run("navStep", "#themes/radar", "#themes/leaders") == "push"


def test_step_push_replace_or_nothing():
    assert _run("navStep", "#today", "#picks") == "push"
    assert _run("navStep", "#picks", "#picks") is None
    assert _run("navStep", "#picks", "") is None
    # switchTab('lookup') pushed #lookup for the result about to show: the result replaces it.
    assert _run("navStep", "#lookup", "#lookup/NVDA") == "replace"
    assert _run("navStep", "#lookup/NVDA", "#lookup/AMD") == "push"


# ── Playwright ──────────────────────────────────────────────────────────────

def _page(p, port, path="/"):
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
    page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    page.route("**/workers.dev/**", lambda r: r.fulfill(status=404))
    page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
    page.goto(f"http://localhost:{port}{path}", wait_until="domcontentloaded")
    wait_app_ready(page)
    return b, page, errors


def _where(page):
    return page.evaluate("() => [location.hash, document.querySelector('.tab-btn.tab-active').dataset.tab]")


def test_back_walks_tabs_and_closes_search_first():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port)
            assert _where(page) == ["", "today"]
            page.click("#legacy-tab")
            page.click("[data-tab='movers']")
            page.click("#legacy-tab")
            page.click("[data-tab='strength']")
            assert _where(page) == ["#strength", "strength"]
            page.go_back()
            wait_until(page, lambda: _where(page)[1] == "movers")
            assert _where(page) == ["#movers", "movers"]
            # Back with Quick search open closes it and stays on Movers.
            page.click("#qs-btn")
            qs_open = "() => !document.getElementById('qs-overlay').classList.contains('hidden')"
            assert page.evaluate(qs_open)
            page.go_back()
            page.wait_for_function(f"() => !({qs_open})()")
            assert _where(page) == ["#movers", "movers"]
            page.go_back()
            wait_until(page, lambda: _where(page)[1] == "today")
            assert _where(page)[1] == "today"
            page.go_forward()
            wait_until(page, lambda: _where(page)[1] == "movers")
            assert _where(page) == ["#movers", "movers"]
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_back_steps_between_sub_views():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port, "/#themes/radar")
            assert _where(page) == ["#themes/radar", "themes"]
            page.click(".themes-view-btn[data-tview='leaders']")
            assert _where(page) == ["#themes/leaders", "themes"]
            page.click("[data-tab='picks']")
            assert _where(page)[0] in ("#picks/all", "#picks/focus")
            page.go_back()
            wait_until(page, lambda: _where(page)[0] == "#themes/leaders")
            assert page.evaluate("() => document.querySelector('.themes-view-btn.bg-slate-600').dataset.tview") == "leaders"
            page.go_back()
            wait_until(page, lambda: _where(page)[0] == "#themes/radar")
            assert page.evaluate("() => document.querySelector('.themes-view-btn.bg-slate-600').dataset.tview") == "radar"
            # A deep link to a sub-view opens it.
            page.evaluate("() => { location.hash = '#morning/watchlist'; }")
            wait_until(page, lambda: _where(page)[1] == "morning")
            assert page.evaluate("() => !document.getElementById('morning-subtab-watchlist').classList.contains('hidden')")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_group_deep_link_opens_lookup():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port, "/#lookup/industries/Semiconductors")
            assert _where(page) == ["#lookup/industries/Semiconductors", "lookup"]
            assert page.input_value("#ticker-input") == "Semiconductors"
            page.click("[data-tab='picks']")
            page.go_back()
            wait_until(page, lambda: _where(page)[1] == "lookup")
            assert _where(page) == ["#lookup/industries/Semiconductors", "lookup"]
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_unreplayable_lookup_and_peek_order_add_no_stray_entries():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port)
            n0 = page.evaluate("history.length")
            page.click("[data-tab='today']")          # the tab already shown: no entry
            assert page.evaluate("history.length") == n0
            # Text Back couldn't replay (two words) pushes nothing beyond the Lookup tab itself.
            page.click("[data-tab='lookup']")
            page.fill("#ticker-input", "nvda tsla")
            page.press("#ticker-input", "Enter")
            page.wait_for_timeout(300)
            assert _where(page) == ["#lookup", "lookup"]
            page.click("[data-tab='picks']")
            page.go_back()
            wait_until(page, lambda: _where(page)[1] == "lookup")
            assert _where(page) == ["#lookup", "lookup"]
            # A group result from another tab: one entry, and the URL names the group.
            page.click("#legacy-tab")
            page.click("[data-tab='movers']")
            n1 = page.evaluate("history.length")
            page.evaluate("window.__lookupGroup('Semiconductors', 'industries')")
            assert _where(page) == ["#lookup/industries/Semiconductors", "lookup"]
            assert page.evaluate("history.length") == n1 + 1
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_switch_tab_comes_before_group_lookup_everywhere():
    # doGroupLookup before switchTab('lookup') left the URL at a bare #lookup with an extra entry.
    html = INDEX.read_text(encoding="utf-8")
    bad = re.findall(r"doGroupLookup\([^;]*\);\s*switchTab\('lookup'\)", html)
    assert not bad, bad
