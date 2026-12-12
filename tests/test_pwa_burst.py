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

Run by CI's `playwright-test` job: browser tests are found by grepping for `from playwright`,
so there is no `--ignore=` list to maintain (#489).
    python3 -m pytest tests/test_pwa_burst.py -v -m functional
"""

import csv
import io
import re
from pathlib import Path

import pytest
from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "picks_latest.csv"
PORT = None  # set by the `server` fixture to a free port (tests/static_server.py)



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
    global PORT
    proc = start_static_server(ROOT / "docs")
    PORT = proc.port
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
        wait_app_ready(page)
        page.click("[data-tab='picks']")
        page.click("#picks-toggle-focus")  # sync re-render: DOM is updated when the click returns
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
        wait_app_ready(page)
        page.click("[data-tab='picks']")
        page.wait_for_selector("#tab-picks span:has-text('3-up +3.0 ATR')")
        chip = page.locator("#tab-picks span", has_text="3-up +3.0 ATR").first
        assert chip.count() == 1
        inside = chip.evaluate("el => !!el.closest('.w-16')")
        b.close()
    assert not inside, "3-up chip is inside the w-16 ticker column again"


# ── ATRP-RUN20-UI (2026-12-11): "1mo run top N%" chip + Guide deep link ─────────────────────
@pytest.mark.functional
def test_run_rank_chip_renders_and_opens_guide(server):
    """Chip shows each pick's Perf Month rank within the whole picks pool (ceil((1-pct)*100),
    min 1), a blank Perf Month gets no chip, and tapping the chip opens the Guide at the
    `run_rank` entry (expanded) without toggling the row."""
    from playwright.sync_api import sync_playwright
    cols, base = _anet()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    # 10 tickers with Perf Month 1%..10%; strictly-lower share = 0.0 … 0.9
    for i in range(1, 11):
        w.writerow(dict(base, ticker=f"RR{i:02d}", Ticker=f"RR{i:02d}", **{"Perf Month": f"{i}.00%"}))
    # same ticker again under another list category must not change the pool (dedupe by ticker)
    w.writerow(dict(base, ticker="RR10", Ticker="RR10", list_category="emerging", **{"Perf Month": "10.00%"}))
    w.writerow(dict(base, ticker="RRBLNK", Ticker="RRBLNK", **{"Perf Month": ""}))
    body = buf.getvalue()
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 430, "height": 900})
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
        wait_app_ready(page)
        page.click("[data-tab='picks']")
        page.wait_for_selector("#tab-picks .run-rank-chip")
        chips = page.locator("#tab-picks .run-rank-chip")
        texts = chips.all_inner_texts()
        # only the top 20% (RUN_RANK_SHOW_TOP_PCT) carry a chip; the blank one never does
        assert sorted(set(texts)) == ["1mo run top 10%", "1mo run top 20%"], texts
        top = page.locator("#tab-picks .run-rank-chip[data-run-rank='10']").first
        assert top.inner_text() == "1mo run top 10%"
        expanded_before = page.locator("[id^='risk-panel-']:not(.hidden)").count()
        top.click()
        entry = page.locator("#guide-run_rank")
        entry.wait_for(state="attached")
        page.wait_for_function("() => document.querySelector('#guide-run_rank')?.open === true")
        assert entry.count() == 1
        assert entry.evaluate("el => el.open") is True
        guide_text = entry.inner_text()
        b.close()
    assert expanded_before == 0
    assert "top 20%" in guide_text
    assert "preliminary" in guide_text.lower()
