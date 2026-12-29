"""
NAV-SCROLL / LANDSCAPE-NAV / LEGACY-TAB (2026-12-22, owner report from the phone).

Back from a stock returned to the top of the list; the tab bar floated mid-page after rotating;
Movers / Momentum / Strength / vs Mkt moved under one Legacy tab.
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_until
from tests.static_server import start_static_server
from tests.test_pwa_nav_history import _page, _where

ROOT = Path(__file__).resolve().parent.parent
# Tailwind is stubbed in browser tests: give the classes this file depends on their real rules.
CSS = (".hidden{display:none!important}.sticky{position:sticky}.top-0{top:0}.flex{display:flex}"
       "#tab-themes,#tab-picks{min-height:4000px}")


def _open(p, port, path="/"):
    b, page, errors = _page(p, port, path)
    page.add_style_tag(content=CSS)
    return b, page, errors


def _y(page):
    return page.evaluate("Math.round(window.scrollY)")


def _scroll(page, y):
    page.evaluate("y => new Promise(r => { window.scrollTo(0, y); requestAnimationFrame(() => requestAnimationFrame(r)); })", y)


def test_back_and_forward_keep_the_scroll_position():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port, "/#themes/leaders")
            _scroll(page, 1500)
            page.evaluate("window.__lookupSym('DELL')")
            wait_until(page, lambda: _where(page)[0] == "#lookup/DELL")
            assert _y(page) == 0
            page.go_back()
            wait_until(page, lambda: _where(page)[0] == "#themes/leaders")
            page.wait_for_timeout(200)   # a late browser restore would land here
            assert _y(page) == 1500
            page.go_forward()
            wait_until(page, lambda: _where(page)[0] == "#lookup/DELL")
            assert page.input_value("#ticker-input") == "DELL"
            # Two entries on the same tab keep their own positions.
            page.click("[data-tab='themes']")
            _scroll(page, 900)
            page.evaluate("document.querySelector('.themes-view-btn[data-tview=ranks]').click()")
            _scroll(page, 300)
            page.go_back()
            wait_until(page, lambda: _where(page)[0] == "#themes/leaders")
            assert _y(page) == 900
            page.go_forward()
            wait_until(page, lambda: _where(page)[0] == "#themes/ranks")
            assert _y(page) == 300
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_back_waits_for_a_screen_that_is_still_loading():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port, "/#picks/all")
            _scroll(page, 1500)
            page.click("[data-tab='lab']")
            page.add_style_tag(content="#tab-picks{min-height:0!important}#tab-picks.grown{min-height:4000px!important}")
            page.go_back()
            wait_until(page, lambda: _where(page)[0] == "#picks/all")
            assert _y(page) < 1500
            page.evaluate("document.getElementById('tab-picks').classList.add('grown')")
            wait_until(page, lambda: _y(page) == 1500)
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_tab_bar_stays_under_the_header_after_rotating():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port, "/#themes/leaders")
            # Stand-in for the notch inset, which only a real phone has: tall header upright, short sideways.
            page.add_style_tag(content="@media (orientation:portrait){#header{padding-top:60px!important}}"
                                       "@media (orientation:landscape){#header{padding-top:8px!important}}")
            for w, h in [(390, 844), (844, 390), (390, 844)]:
                page.set_viewport_size({"width": w, "height": h})
                _scroll(page, 600)
                top, hb, bar = page.evaluate("""() => { const r = i => document.getElementById(i).getBoundingClientRect();
                    return [r('header').top, r('header').bottom, r('tab-bar').top]; }""")
                assert top == 0 and abs(bar - hb) < 1, (w, top, hb, bar)
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_legacy_tab_groups_the_old_tabs():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port)
            labels = page.eval_on_selector_all("#tab-bar button", "bs => bs.map(b => b.textContent.trim())")
            assert labels == ["Today", "Themes", "AI", "Lookup", "Picks", "Watchlist", "Positions", "Lab", "Legacy"]
            assert not page.is_visible("#legacy-bar")
            page.click("#legacy-tab")
            assert _where(page) == ["#movers", "movers"] and page.is_visible("#legacy-bar")
            page.click("#legacy-bar [data-tab='vsmarket']")
            assert _where(page) == ["#vsmarket", "vsmarket"]
            page.click("[data-tab='picks']")
            assert not page.is_visible("#legacy-bar")
            assert not page.evaluate("document.getElementById('legacy-tab').classList.contains('tab-active')")
            page.click("#legacy-tab")            # reopens the last one used
            assert _where(page) == ["#vsmarket", "vsmarket"]
            assert page.evaluate("document.getElementById('legacy-tab').classList.contains('tab-active')")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
