"""
Picks "⚡ wave M/D" chip (THEME-RADAR-PICKS, owner yes 2026-12-14): a pick row shows it when the
stock's own Industry started a new burst wave in the radar's last RADAR_NEW_WAVE_SESSIONS (5)
sessions. Display only (not a Focus score input).
"""

import csv
import io
import json
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "picks_latest.csv"


def _picks():
    with FIXTURE.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols, rows = list(reader.fieldnames), list(reader)
    base = next(r for r in rows if r["ticker"] == "ANET")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for t, ind in (("WAVEA", "Wave Industry"), ("OLDW", "Old Wave"), ("QUIET", "Quiet Industry")):
        w.writerow(dict(base, ticker=t, Ticker=t, Industry=ind))
    return buf.getvalue()


def _radar():
    dates = [f"2026-10-{d:02d}" for d in range(1, 31)] + [f"2026-11-{d:02d}" for d in range(1, 11)]
    def burst(*idx):
        a = [0] * len(dates)
        for i in idx:
            a[i] = 4
        return a
    return {"schema": 1, "dates": dates, "baskets": {"industry": {
        "Wave Industry": {"burst": burst(37, 38)},     # new wave 3 sessions ago → chip
        "Old Wave": {"burst": burst(25, 30)},          # started 15 sessions ago → no chip
        "Quiet Industry": {"burst": burst()},
    }}}


def test_wave_chip_only_on_fresh_wave_industry():
    server = start_static_server(ROOT / "docs")
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    body, radar = _picks(), json.dumps(_radar())
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            page = b.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/cdn.tailwindcss.com/**",
                       lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
            page.route("**/cdnjs.cloudflare.com/**",
                       lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
            page.route("**/picks_latest.csv", lambda r: r.fulfill(body=body, content_type="text/plain"))
            page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            page.route("**/radar_waves.json", lambda r: r.fulfill(body=radar, content_type="application/json"))
            page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='picks']")
            page.wait_for_selector(".pick-wave-chip", timeout=10000)
            chips = page.locator(".pick-wave-chip")
            texts = {chips.nth(i).inner_text() for i in range(chips.count())}
            assert texts == {"⚡ wave 11/8"}
            title = chips.first.get_attribute("title")
            assert title.startswith("Wave Industry: new burst wave since")
            # Each chip sits in a WAVEA row: the nearest ancestor whose text names one of the three
            # tickers (textContent glues words together, so no \b in the pattern).
            owners = page.evaluate("""() => [...document.querySelectorAll('.pick-wave-chip')].map(c => {
                for (let el = c.parentElement; el; el = el.parentElement) {
                    const m = (el.textContent || '').match(/(WAVEA|OLDW|QUIET)/);
                    if (m) return m[1];
                }
                return null;
            })""")
            assert owners and set(owners) == {"WAVEA"}, owners
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
