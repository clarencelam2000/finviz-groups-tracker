"""
Playwright functional tests for the R2 3-up burst down-rank in the Picks Focus view
(owner's locked rule, ported 2026-12-02 — knowledge/swing-style-rulings.md).

burstPenaltyFrac() reads the close_spark column (raw Yahoo closes): the Focus score is cut
0% at a 2 ATR three-day burst → 50% at 4 ATR, only when the last 3 closes each rose. A plain
3-up with a small net move must NOT be penalized (regression guard for the owner's ruling).
The "3-up +X ATR" chip shows on the collapsed row only when the penalty fires.

The page script is an IIFE (no globals), so everything is asserted through the rendered DOM:
all rows share ANET's fixture inputs, so their base scores are identical and the rendered
Focus score badges differ only by the burst haircut.

In CI's --ignore= list (Playwright needs a browser the `test` job doesn't install).
    python3 -m pytest tests/test_pwa_burst.py -v -m functional
"""

import csv
import io
import re
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "picks_latest.csv"
PORT = 8191


def _anet():
    with FIXTURE.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = list(reader.fieldnames)
        rows = list(reader)
    if "close_spark" not in cols:
        cols.append("close_spark")
    return cols, next(r for r in rows if r["ticker"] == "ANET")


def _spark(atr, deltas_atr, start=100.0):
    """Closes starting at `start`, each next close = prev + delta × ATR."""
    closes = [start]
    for d in deltas_atr:
        closes.append(closes[-1] + d * atr)
    return "|".join(f"{c:.4f}" for c in closes)


def _body(cases):
    cols, base = _anet()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for t, cs in cases.items():
        w.writerow(dict(base, ticker=t, Ticker=t, close_spark=cs))
    return buf.getvalue()


@pytest.fixture(scope="module")
def server():
    proc = subprocess.Popen(
        ["python3", "-m", "http.server", str(PORT), "--directory", str(ROOT / "docs")],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(1)
    yield proc
    proc.terminate()
    proc.wait()


def _focus_text(picks_body):
    from playwright.sync_api import sync_playwright
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page()
        page.route("**/cdn.tailwindcss.com/**",
                   lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
        page.route("**/cdnjs.cloudflare.com/**",
                   lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
        page.route("**/picks_latest.csv", lambda r: r.fulfill(body=picks_body, content_type="text/plain"))
        page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
        page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
        page.route("**/releases.json",
                   lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
        page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
        page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
        page.wait_for_timeout(1000)
        page.click("[data-tab='picks']")
        page.wait_for_timeout(300)
        page.click("#picks-toggle-focus")
        page.wait_for_timeout(300)
        text = page.locator("#tab-picks").inner_text()
        b.close()
    return text


def _score(text, ticker):
    m = re.search(rf"\b{ticker}\s*(\d+)", text)
    assert m, f"no Focus score badge for {ticker} in:\n{text}"
    return int(m.group(1))


@pytest.mark.functional
def test_burst_ramp_and_plain_3up_exempt(server):
    _, base = _anet()
    atr = float(base["ATR"])
    text = _focus_text(_body({
        "CALMUP": _spark(atr, [0.1, 0.1, 0.1]),   # plain 3-up, +0.3 ATR → no penalty
        "ATTWO":  _spark(atr, [0.5, 0.5, 1.0]),   # +2.0 ATR exactly → no penalty
        "MIDBST": _spark(atr, [1.0, 1.0, 1.0]),   # +3 ATR → 25% cut
        "MAXBST": _spark(atr, [2.0, 2.0, 2.0]),   # +6 ATR → capped at 50%
        "NOSTRK": _spark(atr, [3.0, -0.5, 2.0]),  # +4.5 ATR but one down close → none
        "NODATA": "",                              # no close history → none
    }))
    calm = _score(text, "CALMUP")
    for t in ("ATTWO", "NOSTRK", "NODATA"):
        assert _score(text, t) == calm, f"{t} should carry no burst penalty"
    assert abs(_score(text, "MIDBST") - 0.75 * calm) <= 1
    assert abs(_score(text, "MAXBST") - 0.5 * calm) <= 1


@pytest.mark.functional
def test_row_chip_only_when_penalty_fires(server):
    _, base = _anet()
    atr = float(base["ATR"])
    text = _focus_text(_body({
        "HOTCO": _spark(atr, [1.0, 1.0, 1.0]),
        "CALMCO": _spark(atr, [0.1, 0.1, 0.1]),
    }))
    assert "3-up +3.0 ATR" in text
    assert text.count("3-up +") == 1, text


@pytest.mark.functional
def test_row_chips_render_outside_ticker_column(server):
    """BURST-CHIP-WRAP (2026-12-10): wide row chips must not sit inside the fixed-width (w-16)
    ticker column, where they overflowed onto the ATR-extension number on phones (DEO
    "3-up +2.3 ATR" drawn over "4.7×"). Structural check, so it holds with Tailwind stubbed."""
    from playwright.sync_api import sync_playwright
    _, base = _anet()
    atr = float(base["ATR"])
    body = _body({"HOTCO": _spark(atr, [1.0, 1.0, 1.0])})
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page()
        page.route("**/cdn.tailwindcss.com/**",
                   lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
        page.route("**/cdnjs.cloudflare.com/**",
                   lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
        page.route("**/picks_latest.csv", lambda r: r.fulfill(body=body, content_type="text/plain"))
        page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
        page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
        page.route("**/releases.json",
                   lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
        page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
        page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
        page.wait_for_timeout(1000)
        page.click("[data-tab='picks']")
        page.wait_for_timeout(500)
        chip = page.locator("#tab-picks span", has_text="3-up +3.0 ATR").first
        assert chip.count() == 1
        inside = chip.evaluate("el => !!el.closest('.w-16')")
        b.close()
    assert not inside, "3-up chip is inside the w-16 ticker column again"
