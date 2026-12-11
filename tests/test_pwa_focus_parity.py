"""Focus score parity: the PWA's computeFocusScores (JS) vs replay_picks._replay_focus (Python).

PICKS-3B-FOCUSTEST. The Morning scrape universe (`collect_morning.select_focus_universe`) is
built from the Python replay, while the owner reads the JS Focus list in the app. The two
are kept in step only by `display_methodology.json` constants (tests/test_picks_methodology.py),
which catches a changed number but not a changed formula. This test runs both on one real
day (2026-12-10, every column as written by the pipeline) and requires the same candidates
with the same score.

The browser clock is pinned to the picks date: the PWA measures days-to-earnings from the
wall clock, the replay from the picks date, so on any later day an earnings-ramp name
(HEI, 2026-12-15 report) legitimately differs (found 2026-12-11: 25 in the app vs 31 replay).

Scores are compared at the badge's integer resolution (round(score × 100)), ±1 for rounding.
The page script is an IIFE, so the JS side is read from the rendered Focus badges.

Browser test: runs in CI's playwright-test job (skipped by the `test` job's grep).
    python3 -m pytest tests/test_pwa_focus_parity.py -v
"""

import subprocess
import sys
import time
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import replay_picks  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "focus_parity"
PICKS = FIX / "picks_2026-12-10.csv"
DELTAS = FIX / "industries_deltas_2026-12-10.csv"
DATE = "2026-12-10"
PORT = 8198

SNAP_HEADER = ("date,collected_at,group_type,name,stocks,market_cap,pe,fwd_pe,perf_day,"
               "perf_week,perf_month,perf_quarter,perf_half,perf_year,perf_ytd,avg_volume,"
               "rel_volume,change\n")

# Freeze Date.now()/new Date() at noon local on the picks date (Playwright 1.44 has no
# page.clock). Arguments still construct normal dates.
FREEZE_CLOCK = """
(() => {
  const fixed = new Date('%sT12:00:00').getTime();
  const Real = Date;
  class Fake extends Real {
    constructor(...a) { a.length ? super(...a) : super(fixed); }
    static now() { return fixed; }
  }
  window.Date = Fake;
})();
""" % DATE


def _py_scores() -> dict:
    orig = (replay_picks.PICKS_CSV, replay_picks.INDUSTRY_DELTAS_CSV)
    replay_picks.PICKS_CSV, replay_picks.INDUSTRY_DELTAS_CSV = PICKS, DELTAS
    try:
        df = replay_picks.replay(DATE, "focus")
    finally:
        replay_picks.PICKS_CSV, replay_picks.INDUSTRY_DELTAS_CSV = orig
    return {t: round(s * 100) for t, s in zip(df["ticker"], df["focus_score"])}


def _js_scores() -> dict:
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT),
                               "--directory", str(ROOT / "docs")],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        papaparse = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 430, "height": 900})
            page.add_init_script(FREEZE_CLOCK)
            page.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true')")
            # Broad stubs first: Playwright tries the last-registered matching route first.
            page.route("**/*.csv", lambda r: r.fulfill(body="date\n", content_type="text/plain"))
            page.route("**/*.json", lambda r: r.fulfill(body="{}", content_type="application/json"))
            page.route("**/cdn.tailwindcss.com/**",
                       lambda r: r.fulfill(body="/* tw */", content_type="application/javascript"))
            page.route("**/cdnjs.cloudflare.com/**",
                       lambda r: r.fulfill(body=papaparse, content_type="application/javascript"))
            page.route("**/releases.json", lambda r: r.fulfill(
                body='{"current":"","releases":[]}', content_type="application/json"))
            page.route("**/finviz_sector_industry_map.json", lambda r: r.fulfill(
                body='{"sectors":{}}', content_type="application/json"))
            page.route("**/snapshots.csv",
                       lambda r: r.fulfill(body=SNAP_HEADER, content_type="text/plain"))
            page.route("**/industries/deltas.csv", lambda r: r.fulfill(
                body=DELTAS.read_text(encoding="utf-8"), content_type="text/plain"))
            page.route("**/picks_latest.csv", lambda r: r.fulfill(
                body=PICKS.read_text(encoding="utf-8"), content_type="text/plain"))
            page.goto(f"http://127.0.0.1:{PORT}/", wait_until="networkidle")
            page.evaluate("window.switchTab('picks')")
            page.wait_for_selector("#picks-list", state="attached")
            page.evaluate("window.__setPicksView('focus')")
            page.wait_for_selector("span.font-mono.text-indigo-300", timeout=15000)
            rows = page.evaluate("""() => [...document.querySelectorAll('span.font-mono.text-indigo-300')]
                .map(s => [s.parentElement.innerText.trim().split(/\\s+/)[0].replace(/\\d+$/, ''),
                           Number(s.innerText)])""")
            browser.close()
    finally:
        server.terminate()
    return {t: s for t, s in rows}


@pytest.fixture(scope="module")
def scores():
    return _js_scores(), _py_scores()


def test_same_focus_candidates(scores):
    js, py = scores
    assert len(py) > 50  # the 2026-12-10 pool has 70+ distinct Focus names
    assert set(js) == set(py), (
        f"only in app: {sorted(set(js) - set(py))}; only in replay: {sorted(set(py) - set(js))}")


def test_same_focus_scores(scores):
    js, py = scores
    off = {t: (js[t], py[t]) for t in py if t in js and abs(js[t] - py[t]) > 1}
    assert not off, f"app vs replay Focus score (×100) differs: {off}"
