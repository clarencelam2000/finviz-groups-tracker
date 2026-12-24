"""STACKED-EDGES (2026-12-24) in the browser: tap a box, switch entry, flip the charts, and the one chip on Picks with its pop-up."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.static_server import start_static_server
from tests.test_pwa_leaders_today_picks import _open, _waves

ROOT = Path(__file__).resolve().parent.parent
BASE = {"k": 6, "ind": "Lead Industry", "pl": 1, "n": 12, "corr": .58, "p": "lead10", "l": "with", "was": ["lead10", "with"], "c": 111.0, "atr": 5.0,
        "ext": 2.4, "hi": 112.2, "lo": 107.5, "e9": 106.8, "e21": 101.0, "s50": 95.0, "up": 1, "u9": 0}


def _stack():
    w = _waves()
    w["stack"] = {"date": "2026-12-01", "rules": {"list_n": 30, "top": 10, "with": .5, "own": .2, "sessions": 60, "share": .4, "ext_max_atr": 4.0},
                  "sign": {"share": [.2] * 9 + [.5], "on": True, "on_sessions": 1, "last_on": None},
                  "names": {"LEADA": BASE, "THINA": {**BASE, "k": 14, "pl": 3, "p": "rest", "l": "own", "corr": .1, "was": None}, "QUIETA": {**BASE, "k": 20, "pl": 2, "p": "rest", "l": "mid", "corr": .3}}}
    return w


def test_map_box_deck_and_chip():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server, json.loads(json.dumps(_stack())))
            page.click("[data-tab='today']")
            page.wait_for_selector(".today-stack")
            assert page.locator(".stack-cell").count() == 9 and page.locator(".stack-name").get_attribute("data-sym") == "LEADA"
            for c in page.locator(".stack-cell, .stack-mode, .stack-flip").all():
                assert c.evaluate("e => getComputedStyle(e).display") != "none"
            page.click(".stack-cell[data-cell='rest|own']")
            assert page.locator(".stack-name").get_attribute("data-sym") == "THINA" and "new on the list" in page.inner_text(".stack-names")
            page.click(".stack-mode[data-mode='breaks']")
            assert page.locator(".stack-mode[data-mode='breaks']").get_attribute("aria-pressed") == "true"
            assert page.locator(".stack-name").get_attribute("data-sym") == "LEADA" and "over 112.20" in page.inner_text(".stack-names")
            assert "Leaders are moving with the market" in page.inner_text("#today-billboard")
            page.click(".stack-flip")
            page.wait_for_selector("text=RS Top 30, best box first")
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector(".tab-btn")
            page.click("[data-tab='picks']")
            page.wait_for_selector(".pick-stack-chip", timeout=10000)
            assert {t.strip() for t in page.locator(".pick-stack-chip").all_inner_texts()} == {"▦ #1 in industry · RS top 10 · with SPY ›", "▦ on its own ›"}
            page.locator(".pick-stack-chip").first.click()
            page.wait_for_selector(".stack-peek")
            assert "LEADA in the RS Top 30" in page.inner_text("#peek-title") and page.locator(".stack-peek .stack-cell").count() == 18
            page.click(".stack-peek button")
            page.wait_for_function("() => document.querySelector('.tab-btn.tab-active').dataset.tab === 'lab'")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
