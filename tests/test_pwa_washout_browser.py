"""WASHOUT-SWITCH (2026-12-25) in a browser: the state line on Today's Early leaders card and the Billboard sign from a stubbed
radar_waves.json, the pop-up behind both, and an older file without the block. Same page setup as tests/test_pwa_leader_health_browser.py."""
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.static_server import start_static_server
from tests.test_pwa_billboard import _wo
from tests.test_pwa_leader_edges import FX
from tests.test_pwa_leader_health_browser import _open

ROOT = Path(__file__).resolve().parent.parent


def _waves(**kw):
    return {"schema": 10, "generated_at": "g", "coverage": None, "dates": ["2026-12-23", "2026-12-24"], "baskets": {"industry": {}},
            "emergence": FX["emergence"], **kw}


def test_line_sign_and_popup():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server, _waves(**_wo()))
            page.click("[data-tab='today']")
            page.wait_for_selector("#today-emergence .em-washout")
            text = page.inner_text("#today-emergence .em-washout")
            assert "680.84 vs 688.55, 1.1% under" in text and "+47.9% when bought while it was on" in text
            assert "1.1% under" in page.inner_text("#today-billboard [data-watch='washout_switch']")
            page.click("#today-emergence .em-washout .billboard-open")
            page.wait_for_selector("#peek-body .washout-popup")
            assert "May 2025" in page.inner_text("#peek-body .washout-popup")
            assert not errors, errors
            b.close()
            b, page, errors = _open(p, server, _waves())
            page.click("[data-tab='today']")
            page.wait_for_selector("#today-emergence .today-em")
            assert page.locator(".em-washout").count() == 0 and page.locator("[data-watch='washout_switch']").count() == 0
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
