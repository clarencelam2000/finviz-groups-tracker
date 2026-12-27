"""LEADER-HEALTH (2026-12-24) in a browser: Today's "Top RS leaders in a 15% pullback" card and the Picks chip from a
stubbed radar_waves.json (schema 9, items from tests/fixtures/leader_health_block.json); a schema-8 file shows neither.
Same page setup as tests/test_pwa_leaders_today_picks.py."""
import csv
import io
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "picks_latest.csv"
BLOCK = json.loads((ROOT / "tests" / "fixtures" / "leader_health_block.json").read_text())["block"]


def _waves(schema=9):
    w = {"schema": schema, "generated_at": "g", "coverage": None, "dates": ["2026-12-17", "2026-12-18"], "baskets": {"industry": {}}}
    if schema >= 9:
        w["leader_health"] = BLOCK
    return w


def _picks():
    with FIXTURE.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols, rows = list(reader.fieldnames), list(reader)
    base = next(r for r in rows if r["ticker"] == "ANET")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for t in ("SMMT", "AMN", "PLAIN"):
        w.writerow(dict(base, ticker=t, Ticker=t))
    return buf.getvalue()


def _open(p, server, waves):
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
    page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    body = _picks()
    page.route("**/picks_latest.csv", lambda r: r.fulfill(body=body, content_type="text/plain"))
    page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/radar_recent.json", lambda r: r.fulfill(status=404))
    wb = json.dumps(waves)
    page.route("**/radar_waves.json", lambda r: r.fulfill(body=wb, content_type="application/json"))
    page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
    page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
    wait_app_ready(page)
    return b, page, errors


def test_today_card_and_picks_chip():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server, _waves())
            page.click("[data-tab='today']")
            page.wait_for_selector("#today-leader-health .today-lh")
            text = page.inner_text("#today-leader-health")
            assert f"in a 15% pullback: {len(BLOCK['items'])}" in text and "By green flags" in text and "By health score" in text
            assert "Left the list in the last 5 sessions" in text and "Live record" in text
            four = json.loads((ROOT / "knowledge" / "leader_greens" / "card_numbers.json").read_text())["by_greens"]["4"]["e5"]["r"]
            assert f"+{four:.2f}R" in text and "How it was tested" in text
            page.click("[data-tab='picks']")
            page.wait_for_selector(".pick-lh-chip", timeout=10000)
            chips = page.locator(".pick-lh-chip")
            assert {chips.nth(i).inner_text() for i in range(chips.count())} == {"↘ 15% pullback · health +3 · 4/4 green", "↘ 15% pullback · health +1 · 2/4 green"}
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_older_waves_file_shows_neither():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server, _waves(schema=8))
            page.click("[data-tab='picks']")
            page.wait_for_selector("text=PLAIN")
            page.wait_for_timeout(500)
            assert page.locator(".pick-lh-chip").count() == 0
            page.click("[data-tab='today']")
            page.wait_for_timeout(300)
            assert page.inner_text("#today-leader-health").strip() == ""
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
