"""LAB-TAB: the Lab tab renders data/research/lab.json (sections, table, notes), escapes text,
and shows "Lab results didn't load" + Retry when the file is missing."""
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent

LAB = {
    "schema": 1, "updated": "2026-12-17", "title": "Backtest lab",
    "intro": ["Intro <b>text</b>"],
    "sections": [
        {"id": "a", "title": "Best rule <script>x</script>", "paras": ["Para one"],
         "table": {"cols": ["Rule", "Trades", "R/trade"], "rows": [["Rule A", "2,002", "+0.66"], ["Rule B", "900", "+0.10"]]},
         "notes": ["A note"]},
        {"title": "Second card", "paras": ["Para two"]},
    ],
}


def _page(p, port, lab_route):
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
    page.route("**/raw.githubusercontent.com/**/research/lab.json*", lab_route)
    page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    page.route("**/workers.dev/**", lambda r: r.fulfill(status=404))
    page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
    page.goto(f"http://localhost:{port}/", wait_until="domcontentloaded")
    wait_app_ready(page)
    return b, page, errors


def test_lab_is_the_last_tab_before_legacy():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    bar = re.findall(r'class="tab-btn[^"]*" data-tab="([a-z]+)"', html)
    # LEGACY-TAB: the old tabs' buttons sit in #legacy-bar, after the tab bar.
    assert bar[-7:] == ["positions", "lab", "movers", "momentum", "strength", "vsmarket", "oldpicks"]
    assert html.index('data-tab="lab"') < html.index('id="legacy-tab"') < html.index('id="legacy-bar"')


def test_lab_renders_sections_table_and_escapes():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port, lambda r: r.fulfill(
                body=json.dumps(LAB), content_type="application/json"))
            page.click("[data-tab='lab']")
            page.wait_for_selector("details.lab-section")
            assert page.locator("details.lab-section").count() == 2
            assert page.locator("details.lab-section[open]").count() == 1      # first open only
            txt = page.inner_text("#lab-content")
            assert "Backtest lab" in txt and "Updated 2026-12-17" in txt
            assert "Research only: past results, not advice." in txt
            assert "Intro <b>text</b>" in txt and "<script>x</script>" in txt   # escaped, shown literally
            assert page.locator("#lab-content script").count() == 0
            assert page.locator(".lab-table th").count() == 3
            assert page.locator(".lab-table tbody tr").count() == 2
            assert "2,002" in page.inner_text(".lab-table")
            assert "A note" in txt
            assert page.evaluate("() => location.hash") == "#lab/tonight"
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_lab_failed_load_shows_retry_then_recovers():
    server = start_static_server(ROOT / "docs")
    state = {"ok": False}

    def route(r):
        if state["ok"]:
            r.fulfill(body=json.dumps(LAB), content_type="application/json")
        else:
            r.fulfill(status=404)
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port, route)
            page.click("[data-tab='lab']")
            page.wait_for_selector(".lab-failed")
            assert "Lab results didn't load" in page.inner_text("#lab-content")
            state["ok"] = True
            page.click(".lab-failed button")
            page.wait_for_selector("details.lab-section")
            assert page.locator(".lab-failed").count() == 0
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_sub_tabs_sort_findings_and_a_link_opens_the_right_one():
    lab = {"sections": [
        {"id": "old", "title": "Old entry", "topic": "entries", "added": "2026-12-01", "paras": ["p"]},
        {"id": "new", "title": "New entry", "topic": "entries", "added": "2026-12-20", "paras": ["p"]},
        {"id": "lead", "title": "A leader", "topic": "leaders", "added": "2026-12-10", "paras": ["p"]}]}
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port, lambda r: r.fulfill(body=json.dumps(lab), content_type="application/json"))
            page.click("[data-tab='lab']")
            page.wait_for_selector("#lab-tabs")
            assert page.evaluate("() => location.hash") == "#lab/tonight"
            assert "New entry" in page.inner_text(".lab-newest button >> nth=0")
            page.locator("[data-lab-tab='entries']").dispatch_event("click")
            shown = "[...document.querySelectorAll('.lab-pane:not(.hidden) summary')].map(x => x.textContent.split(' ·')[0])"
            assert page.evaluate(shown) == ["New entry", "Old entry"]
            page.evaluate("openLab('lead')")
            page.wait_for_function("location.hash === '#lab/leaders'")
            assert page.evaluate(shown) == ["A leader"]
            page.go_back()
            page.wait_for_function("document.querySelector('.lab-pane:not(.hidden)').dataset.pane === 'entries'")
            page.reload(wait_until="domcontentloaded")                  # lab.json not loaded yet: the link still gets its own address
            page.evaluate("switchTab('today', true)")
            page.evaluate("openLab('lead')")
            page.wait_for_function("location.hash === '#lab/leaders'")
            page.go_back()
            page.wait_for_function("location.hash !== '#lab/leaders'")
            assert page.evaluate("location.hash") == "#today"               # one Back step, not two
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
