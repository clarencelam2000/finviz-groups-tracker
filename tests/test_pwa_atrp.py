"""
Playwright functional tests for the ATRP regime row (ATRP-REGIME, 2026-12-04).

The Picks card's "Volatility & setup" section reads the DERIVED data/picks/atrp_latest.json
(scripts/price_history.atrp_stats) and shows ATRP, its ratio to its own 50-session average,
the streak above that average and the pre-run normal, as plain facts. Owner directive
(2026-12-05, CLAUDE.md § The app shows facts, not advice): no chip, no sizing advice, no verdict
colour. A missing file must not break the card.

Run by CI's `playwright-test` job: browser tests are found by grepping for `from playwright`,
so there is no `--ignore=` list to maintain (#489).
    python3 -m pytest tests/test_pwa_atrp.py -v -m functional
"""

import csv
import io
import json
from pathlib import Path

import pytest
from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "picks_latest.csv"
PORT = None  # set by the `server` fixture to a free port (tests/static_server.py)



def _anet_csv():
    with FIXTURE.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        base = next(r for r in reader if r["ticker"] == "ANET")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    w.writerow(base)
    return buf.getvalue(), base


@pytest.fixture(scope="module")
def server():
    global PORT
    proc = start_static_server(ROOT / "docs")
    PORT = proc.port
    yield proc
    proc.terminate()
    proc.wait()


def _panel_text(atrp_doc):
    """Open Picks, expand the ANET card, return its risk panel text. atrp_doc=None → 404."""
    from playwright.sync_api import sync_playwright
    body, _ = _anet_csv()
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page()
        page.route("**/cdn.tailwindcss.com/**",
                   lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
        page.route("**/cdnjs.cloudflare.com/**",
                   lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
        page.route("**/picks_latest.csv", lambda r: r.fulfill(body=body, content_type="text/plain"))
        if atrp_doc is None:
            page.route("**/atrp_latest.json*", lambda r: r.fulfill(status=404, body="404"))
        else:
            page.route("**/atrp_latest.json*", lambda r: r.fulfill(
                body=json.dumps(atrp_doc), content_type="application/json"))
        page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
        page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
        page.route("**/releases.json",
                   lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
        page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
        page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
        wait_app_ready(page)
        page.click("[data-tab='picks']")
        page.locator("[onclick*='__togglePickRow']").first.wait_for()
        page.locator("[onclick*='__togglePickRow']").first.click()
        page.locator("[id^='risk-panel-']").first.wait_for()
        text = page.locator("[id^='risk-panel-']").first.inner_text()
        b.close()
    return text


def _doc(stats):
    return {"date": "2026-12-04", "generated_at": "2026-12-04T22:00:00Z",
            "atr_period": 14, "avg_window": 50, "tickers": {"ANET": stats}}


ADVICE_WORDS = ("Wide-range", "size down", "wider stop", "fewer shares", "chopped")


@pytest.mark.functional
def test_long_streak_shows_facts_only(server):
    text = _panel_text(_doc({"atrp": 4.93, "avg50": 3.823, "ratio": 1.289,
                             "streak": 21, "base_pre": 3.422}))
    assert "Daily range (ATRP)" in text, text
    assert "4.93% a day · 1.29× its 50-day avg (3.82%)" in text, text
    assert "above its 50-day avg 21 sessions in a row" in text, text
    assert "1.44× the 3.42% avg before this run" in text, text
    for w in ADVICE_WORDS:
        assert w not in text, (w, text)


@pytest.mark.functional
def test_no_streak_shows_row_without_prerun(server):
    text = _panel_text(_doc({"atrp": 3.1, "avg50": 3.26, "ratio": 0.951,
                             "streak": 0, "base_pre": None}))
    assert "3.10% a day · 0.95× its 50-day avg (3.26%)" in text, text
    assert "at or below its 50-day avg today" in text, text
    assert "before this run" not in text, text


@pytest.mark.functional
def test_missing_file_omits_row_card_still_renders(server):
    text = _panel_text(None)
    assert "Volatility & setup" in text, text
    assert "Daily range (ATRP)" not in text, text
