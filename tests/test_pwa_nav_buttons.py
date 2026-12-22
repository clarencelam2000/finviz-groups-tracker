"""
NAV-BUTTONS (2026-12-16): on-screen Back / Forward pill for the installed app.

Node: navLogSet / navCan / navLabel. Playwright: pill hidden in a browser tab by default,
shown when forced (fvt_nav_buttons='1') once there is somewhere to go; Back/Forward buttons
move between tabs; long-press Back lists history and a row jumps several screens.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_until
from tests.static_server import start_static_server
from tests.test_pwa_nav_history import _page, _where

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const pick = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); if (i < 0 || j < 0) throw new Error(a); return s.slice(i, j); };
const src = pick('    const NAV_TABS', '    function navPush(') + pick('    function navLogSet(', '    function navSaveLog(');
const fns = eval(src + ';({navLogSet, navCan, navLabel})');
const [fn, args] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(fns[fn](...args)));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_log_push_drops_forward_entries_replace_keeps_them():
    log = ["#today", "#movers", "#picks"]
    assert _run("navLogSet", log, 1, "#ai", True) == ["#today", "#ai"]
    assert _run("navLogSet", log, 1, "#ai", False) == ["#today", "#ai", "#picks"]
    assert _run("navLogSet", [], 2, "#ai", False) == [None, None, "#ai"]


def test_can():
    assert _run("navCan", 0, 1) == {"back": False, "fwd": False}
    assert _run("navCan", 1, 3) == {"back": True, "fwd": True}
    assert _run("navCan", 2, 3) == {"back": True, "fwd": False}


def test_labels():
    names = {"picks": "Picks", "today": "Today"}
    assert _run("navLabel", "#picks", names) == "Picks"
    assert _run("navLabel", "", names) == "Today"
    assert _run("navLabel", "#lookup/NVDA", names) == "Lookup · NVDA"
    assert _run("navLabel", "#lookup/industries/Semiconductors", names) == "Semiconductors (industry)"
    assert _run("navLabel", "#weird", names) == "Screen"


def _visible(page):
    return page.evaluate("() => !document.getElementById('nav-pill').classList.contains('hidden')")


def test_pill_hidden_in_a_browser_tab_by_default():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port)
            page.click("#legacy-tab")
            page.click("[data-tab='movers']")
            assert not _visible(page)
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_pill_buttons_and_long_press_history():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port)
            page.evaluate("localStorage.setItem('fvt_nav_buttons','1')")
            assert not _visible(page)            # first screen: nowhere to go
            for t in ["movers", "strength", "picks"]:
                page.click(f"[data-tab='{t}']")
            assert _visible(page)
            assert page.is_disabled("#nav-fwd") and not page.is_disabled("#nav-back")
            page.click("#nav-back")
            wait_until(page, lambda: _where(page)[1] == "strength")
            assert not page.is_disabled("#nav-fwd")
            page.click("#nav-fwd")
            wait_until(page, lambda: _where(page)[1] == "picks")
            # Long-press Back: list of 4 screens, jump straight to Today (3 back).
            page.dispatch_event("#nav-back", "contextmenu")
            rows = page.locator("#nav-menu [data-nav-go]")
            assert rows.count() == 4
            page.click("#nav-menu [data-nav-go='-3']")
            wait_until(page, lambda: _where(page)[1] == "today")
            assert page.locator("#nav-menu").count() == 0
            assert page.is_disabled("#nav-back") and not page.is_disabled("#nav-fwd")
            # Forward survives a reload (log kept in sessionStorage).
            page.reload(wait_until="domcontentloaded")
            wait_until(page, lambda: page.evaluate("!!document.getElementById('nav-pill')"))
            wait_until(page, lambda: _visible(page))
            assert not page.is_disabled("#nav-fwd")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_jump_with_search_open_keeps_index_in_step():
    # Review fix: a several-step jump while a sheet is open re-pushes above where the browser
    # landed, so the pill and log stay in step with real history.
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port)
            page.evaluate("localStorage.setItem('fvt_nav_buttons','1')")
            for t in ["movers", "strength", "picks"]:
                page.click(f"[data-tab='{t}']")
            page.click("#qs-btn")
            page.evaluate("history.go(-2)")   # lands on Movers (index 1) with search open
            page.wait_for_function("() => document.getElementById('qs-overlay').classList.contains('hidden')")
            assert _where(page)[1] == "picks"  # sheet closed, screen kept
            st = page.evaluate("history.state.navI")
            assert st == 2
            page.click("#nav-back")
            wait_until(page, lambda: _where(page)[1] == "movers")
            assert page.evaluate("history.state.navI") == 1
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_label_for_unknown_slot():
    assert _run("navLabel", None, {}) == "Earlier screen"
