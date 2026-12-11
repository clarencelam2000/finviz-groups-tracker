"""
Focus parity: the PWA's JavaScript Focus ranking must match scripts/replay_picks.py (CI-GATES).

Why: Focus scoring exists twice — computeFocusScores() & friends in docs/index.html (what the
owner sees) and replay_picks.py (what every study, the scoreboard and the merge-tier "rankings
unchanged" claim rely on). Until now only a regex check on constants
(tests/test_picks_methodology.py) guarded the pair, so the formulas could drift silently
(they did once: 8f0bdfc7 "fix: replay v8 Focus group percentile"). This test loads the real
page in Chromium with real stored picks + industry deltas for recent dates, reads the Focus
list it renders, and compares it with replay_picks under the CURRENT methodology version
(the JS only implements the current one).

Compared per date: the multiset of (ticker, bucket) rows and each row's displayed score
(the page shows round(score*100); allowed slack 1 point for float rounding).

The browser clock is frozen to the picks date's evening (US/Eastern) because the earnings
penalty is measured from "now" in JS and from the replay date in Python.

Runs in the playwright-test CI job (needs Chromium).
"""

import json
import subprocess
import time
from collections import Counter
from pathlib import Path

import pytest

from scripts import picks_store, replay_picks as rp

ROOT = Path(__file__).resolve().parent.parent
PORT = 8198  # unique: other browser test files use 8181–8197
N_DATES = 3  # newest picks dates checked


def _current_version() -> str:
    return json.loads((ROOT / "data" / "picks" / "display_methodology.json").read_text())["current"]


def _recent_dates(n: int) -> list[str]:
    dates = picks_store.load_history_df(rp.PICKS_CSV, usecols=["date"])["date"].dropna().unique()
    return sorted(dates)[-n:]


def _picks_csv_for(date: str) -> str:
    df = picks_store.load_date_df(rp.PICKS_CSV, date)
    return df.to_csv(index=False)


FROZEN_CLOCK_JS = """
(() => {
  const FIXED = new Date('%sT20:00:00-05:00').getTime();
  const _Date = Date;
  class FrozenDate extends _Date {
    constructor(...a) { if (a.length === 0) super(FIXED); else super(...a); }
    static now() { return FIXED; }
  }
  window.Date = FrozenDate;
  try { localStorage.setItem('fvt_intro_seen_v3', 'true'); } catch (e) {}
})();
"""


@pytest.fixture(scope="module")
def server():
    proc = subprocess.Popen(
        ["python3", "-m", "http.server", str(PORT), "--directory", str(ROOT / "docs")],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(1)
    yield
    proc.terminate()
    proc.wait()


def _js_focus_rows(page, date: str) -> list[tuple[str, str, int]]:
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    industry_deltas = (ROOT / "data" / "industries" / "deltas.csv").read_text(encoding="utf-8")
    snap_header = (ROOT / "data" / "industries" / "snapshots.csv").read_text(encoding="utf-8").splitlines()[0]
    picks_body = _picks_csv_for(date)

    def data_route(route):
        url = route.request.url
        if url.endswith("/picks/picks_latest.csv"):
            return route.fulfill(body=picks_body, content_type="text/plain")
        if url.endswith("/industries/deltas.csv"):
            return route.fulfill(body=industry_deltas, content_type="text/plain")
        if url.endswith("snapshots.csv"):
            return route.fulfill(body=snap_header + "\n", content_type="text/plain")
        if url.endswith("deltas.csv"):
            return route.fulfill(body="date,name\n", content_type="text/plain")
        return route.fulfill(status=404, body="")

    # Everything off-box is stubbed so the result depends only on the committed data.
    page.route("**/raw.githubusercontent.com/**", data_route)
    page.route("**/cdn.tailwindcss.com/**",
               lambda r: r.fulfill(body="/* tailwind stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**",
               lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    page.add_init_script(FROZEN_CLOCK_JS % date)

    page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.click("[data-tab='picks']")
    page.wait_for_timeout(300)
    page.click("#picks-toggle-focus")
    page.wait_for_timeout(500)

    rows = page.eval_on_selector_all(
        "#tab-picks div[onclick*='__togglePickRow']",
        """els => els.map(el => {
             const m = el.getAttribute('onclick').match(/__togglePickRow\\('[^']*','([^']*)'\\)/);
             const badge = el.querySelector('.text-indigo-300');
             return [m ? m[1] : '', badge ? badge.textContent.trim() : ''];
           })""",
    )
    out = []
    for expand_key, score in rows:
        # expandKey is ticker + '_' + list_category, and categories contain '_' (all_green)
        ticker, _, cat = expand_key.partition("_")
        out.append((ticker, cat, int(score)))
    return out


@pytest.mark.functional
@pytest.mark.parametrize("date", _recent_dates(N_DATES))
def test_focus_js_matches_replay(server, date):
    from playwright.sync_api import sync_playwright

    py = rp.replay(date, view="focus", methodology_version=_current_version())
    py_rows = [(r.ticker, r.list_category, round(float(r.focus_score) * 100)) for r in py.itertuples()]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # The app counts days to earnings from the browser's local date. Pin it to New York so
        # the frozen 8 PM ET clock is still the pick date (CI runners are UTC, where it's the
        # next day and every earnings penalty shifts by one).
        page = browser.new_page(timezone_id="America/New_York")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        js_rows = _js_focus_rows(page, date)
        browser.close()

    assert not errors, f"page errors on {date}: {errors[:3]}"
    assert js_rows, f"{date}: the page rendered no Focus rows (data failed to load?)"

    js_keys = Counter((t, c) for t, c, _ in js_rows)
    py_keys = Counter((t, c) for t, c, _ in py_rows)
    only_js = sorted((js_keys - py_keys).elements())
    only_py = sorted((py_keys - js_keys).elements())
    assert not only_js and not only_py, (
        f"{date}: Focus membership differs. In the app only: {only_js[:8]}; in replay only: {only_py[:8]}"
    )

    py_score = {(t, c): s for t, c, s in py_rows}
    diffs = [(t, c, s, py_score[(t, c)]) for t, c, s in js_rows if abs(s - py_score[(t, c)]) > 1]
    assert not diffs, f"{date}: Focus scores differ (ticker, bucket, app, replay): {diffs[:8]}"
