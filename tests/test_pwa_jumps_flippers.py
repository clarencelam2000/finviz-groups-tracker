"""JUMP-TO / LAB-FLIP (2026-12-24, owner report): a link to a Lab finding landed with its title behind the header and
drifted as the trade files loaded above it; links to a tab opened it wherever it was last scrolled. Plus the chart
flippers added to Lab, saved scans, Lookup recents and closed trades."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_until
from tests.static_server import start_static_server
from tests.test_pwa_lab_live import DAYS, HIST, LAB, LIVE, _json_route
from tests.test_pwa_lab_tab import _page

ROOT = Path(__file__).resolve().parent.parent
# Tailwind is stubbed: give the classes the layout depends on their real rules. No scroll anchoring, as on an iPhone.
CSS = (".hidden{display:none!important}.sticky{position:sticky}.top-0{top:0}.fixed{position:fixed}.inset-0{inset:0}"
       "*{overflow-anchor:none!important}.lab-section p{min-height:900px}#tab-themes{min-height:4000px}")
LAB2 = {**LAB, "sections": [
    {**LAB["sections"][0], "examples": [{"ticker": "WIN", "date": DAYS[300], "r": "+5R"}, {"ticker": "LOSE", "date": DAYS[310], "r": "-1R"}]},
    {"id": "target", "title": "Target", "paras": ["one", "two", "three"]}]}
GAP = """id => Math.round(document.getElementById(id).getBoundingClientRect().top
         - document.getElementById('top-bar').getBoundingClientRect().bottom)"""


def _open(p, port):
    b, page, errors = _page(p, port, _json_route(json.dumps(LAB2)))
    page.add_style_tag(content=CSS)
    page.route("**/raw.githubusercontent.com/**/research/lab_live.json*", _json_route(json.dumps(LIVE)))
    return b, page, errors


def test_lab_link_lands_under_the_header_and_stays_while_data_loads():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port)
            held = []
            page.route("**/raw.githubusercontent.com/**/research/lab_trades.json*", lambda r: held.append(r))
            page.evaluate("window.openLab('target')")
            wait_until(page, lambda: held and page.locator("#lab-target[open]").count() == 1)
            wait_until(page, lambda: abs(page.evaluate(GAP, "lab-target") - 8) <= 1)
            y = page.evaluate("window.scrollY")
            held[0].fulfill(body=json.dumps(HIST), content_type="application/json")
            page.wait_for_selector(".lab-dots", state="attached")
            wait_until(page, lambda: page.evaluate("window.scrollY") > y)      # the block above grew
            wait_until(page, lambda: abs(page.evaluate(GAP, "lab-target") - 8) <= 1)
            # Your own scroll ends the hold: later growth no longer pulls the page back.
            page.mouse.move(200, 500)
            page.mouse.wheel(0, 300)
            wait_until(page, lambda: abs(page.evaluate(GAP, "lab-target") + 292) <= 1)
            page.evaluate("document.body.style.paddingBottom = '500px'")
            page.wait_for_timeout(150)
            assert abs(page.evaluate(GAP, "lab-target") + 292) <= 2
            # So does a scroll with no touch on the page (iPhone status-bar tap).
            page.evaluate("window.openLab('target')")
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(150)
            page.evaluate("document.body.style.paddingBottom = '700px'")
            page.wait_for_timeout(150)
            assert page.evaluate("window.scrollY") == 0
            # A jump still held when you leave doesn't follow you to the next tab, and Back returns to its spot.
            page.evaluate("window.openLab('target')")
            at = page.evaluate("window.scrollY")
            page.evaluate("window.switchTab('themes', true)")
            page.evaluate("document.body.style.paddingBottom = '900px'")
            page.wait_for_timeout(150)
            assert page.evaluate("window.scrollY") == 0
            page.go_back()
            wait_until(page, lambda: page.evaluate("window.scrollY") == at)
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_a_link_opens_a_tab_at_its_top_and_the_tab_bar_where_you_were():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, _ = _open(p, server.port)
            page.click("[data-tab='themes']")
            page.evaluate("window.scrollTo(0, 1200)")
            page.click("[data-tab='today']")
            page.click("[data-tab='themes']")
            assert page.evaluate("window.scrollY") == 1200
            page.click("[data-tab='today']")
            page.evaluate("window.switchTab('themes', true)")
            assert page.evaluate("window.scrollY") == 0
            b.close()
    finally:
        server.terminate()


def test_no_jump_bypasses_the_helper():
    # scrollIntoView({block: 'start'}) puts a page target behind the sticky header. The Guide's own sheet is the exception.
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    left = [ln for ln in html.splitlines() if "scrollIntoView(" in ln and "block: 'start'" in ln]
    assert len(left) == 1 and "DETAILS" in left[0]


def test_lab_flippers():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port)
            page.route("**/raw.githubusercontent.com/**/research/lab_trades.json*", _json_route(json.dumps(HIST)))
            page.click("[data-tab='lab']")
            page.wait_for_selector(".lab-dots", state="attached")
            texts = page.eval_on_selector_all("#lab-content .chart-flip-btn", "els => els.map(e => e.textContent)")
            assert "▶ Flip the 1 on the list" in texts and "▶ Flip 1 chart" in texts and "▶ Flip 2 examples" in texts
            page.evaluate("document.querySelector('[data-deck=lab-now-a]').click()")
            page.wait_for_selector("#chart-flip")
            txt = page.inner_text("#chart-flip")
            assert "NOWX" in txt and "Semis" in txt and "RS 99" in txt
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_scan_and_recent_flippers():
    radar = {"schema": 6, "dates": DAYS[-2:], "baskets": {}, "name_fields": ["rs", "tt", "h52", "c", "atr", "e21"],
             "names": {"LOW": [90, 8, -3, 50, 2, 49], "TOP": [99, 8, 0, 80, 2, 79], "OUT": [40, 2, -40, 9, 1, 10], "AMD": [97, 2, -40, 9, 1, 10]}}
    scans = [{"id": "s1", "name": "Mine", "scr": {"rs": 85, "tt": 7}, "seen": None}]
    recent = [{"type": "ticker", "name": "AMD"}, {"type": "group", "name": "Energy", "groupKey": "sectors"}, {"type": "ticker", "name": "MU"}]
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port)
            page.route("**/radar_recent.json*", _json_route(json.dumps(radar)))
            page.evaluate("""([s, r]) => { localStorage.setItem('fvt_leader_scans_v1', JSON.stringify(s));
                             localStorage.setItem('fvg_lookup_recent', JSON.stringify(r)); }""", [scans, recent])
            page.reload()
            page.add_style_tag(content=CSS)
            page.wait_for_selector("[data-deck='scan:s1']", state="attached")
            page.evaluate("document.querySelector(\"[data-deck='scan:s1']\").click()")
            assert "1 / 2" in page.inner_text("#chart-flip") and "TOP" in page.inner_text("#chart-flip")   # best RS first
            page.evaluate("window.__closeChartFlip()")
            page.click("[data-tab='lookup']")
            assert page.locator("[data-deck='lookup-Recent']").inner_text() == "▶ Flip 2 charts"           # groups left out
            # Chips drawn before the radar file arrived: the facts still show once it's here.
            held = []
            page.route("**/radar_recent.json*", lambda r: held.append(r))
            page.reload()
            page.wait_for_selector("[data-deck='lookup-Recent']")
            page.click("[data-deck='lookup-Recent']")
            wait_until(page, lambda: held)
            assert "RS 97" not in page.inner_text("#chart-flip")
            for r in held:
                r.fulfill(body=json.dumps(radar), content_type="application/json")
            wait_until(page, lambda: "RS 97" in page.inner_text("#chart-flip"))
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
