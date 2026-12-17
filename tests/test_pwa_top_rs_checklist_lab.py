"""TOP-RS-SCORE / MARKET-REMINDERS / LAB-V2 in a real page: the checks pill + expanded Checklist on Top RS
rows, the market line on Picks/Today, and the openLab deep link into a schema-2 Lab section."""
import csv
import io
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "picks_latest.csv"
DATE = "2026-06-25"

LAB2 = {
    "schema": 2, "updated": "2026-12-17", "title": "Backtest lab",
    "sections": [
        {"id": "first", "title": "First card", "paras": ["x"]},
        {"id": "checklist", "title": "Six-point checklist", "callout": "**Six of six** earned +3.31R",
         "kpis": [{"label": "6/6", "value": "+3.31R", "sub": "both tapes"}, {"label": "3/6", "value": "−0.70R"}],
         "paras": ["==Highlighted== and __underlined__"],
         "chart": {"type": "bar", "title": "By checks passed", "labels": ["3", "4", "5", "6"],
                   "values": [-0.7, -0.25, 1.12, 3.31], "unit": "R", "series2": [-1, 0, 1, 2], "labels2": ["2017–21", "2022–26"]},
         "table": {"cols": ["Checks", "R"], "rows": [["5", "+1.12"], ["6", "+3.31"]], "tone_cols": [1], "bold_rows": [1], "caption": "cap"},
         "examples": [{"ticker": "NVDA", "date": "2020-06", "r": "+9.10", "note": "ran 40 sessions"}]},
        {"id": "market", "title": "Market segments", "paras": ["m"]},
    ],
}

MS = {"date": DATE, "generated_at": "x", "ftd": {"window": 40}, "groups": {
    "my_up": False, "up_or_ftd": True, "segment": "ftd_only", "webster_trouble_both": False},
    "indices": {
        "SPY": {"last_date": DATE, "close": 680, "uptrend": False, "above_ema21": False, "ema21_rising": False,
                "ema21_above_sma50": False, "sma50_rising": False, "state": "correction", "ftd_date": None,
                "ftd_day": None, "drawdown_pct": -10.6, "rally_low": None, "above_sma50": False, "sma50": 690,
                "webster": {"state": "rally", "day": 17, "ftd_date": None, "line": None, "rally_low": 686.75}},
        "QQQ": {"last_date": DATE, "close": 620, "uptrend": False, "above_ema21": False, "ema21_rising": False,
                "ema21_above_sma50": False, "sma50_rising": False, "state": "ftd", "ftd_date": "2026-06-24",
                "ftd_day": 2, "drawdown_pct": -15.8, "rally_low": 606.2, "above_sma50": False, "sma50": 640,
                "webster": {"state": "ftd", "day": 17, "ftd_date": "2026-06-24", "line": 627.83, "rally_low": 606.23}}}}


def _top_rs_csv():
    rows = list(csv.DictReader(io.StringIO(FIXTURE.read_text(encoding="utf-8"))))
    for r in rows:
        if r["ticker"] in ("ANET", "STX"):
            r["list_category"] = "top_rs"
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


TREND = {"date": DATE, "rs_date": "2026-06-24", "tickers": {
    "ANET": {"rs": 99, "dvol20_m": 312.0, "adr20_pct": 4.2, "uar_any": True, "stop_pct": 1.6, "ext21_atr": 0.9,
             "first21": False, "top_rs_days20": 6},
    "STX": {"rs": 97, "dvol20_m": 142.0, "adr20_pct": 3.4, "uar_any": False, "stop_pct": 2.0, "ext21_atr": 1.2,
            "first21": False, "top_rs_days20": 18},
}}


def _page(p, port):
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
    page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    page.route("**/workers.dev/**", lambda r: r.fulfill(status=404))
    page.route("**/picks_latest.csv", lambda r: r.fulfill(body=_top_rs_csv(), content_type="text/plain"))
    page.route("**/trend_latest.json*", lambda r: r.fulfill(body=json.dumps(TREND), content_type="application/json"))
    page.route("**/market_state.json*", lambda r: r.fulfill(body=json.dumps(MS), content_type="application/json"))
    page.route("**/research/lab.json*", lambda r: r.fulfill(body=json.dumps(LAB2), content_type="application/json"))
    page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/releases.json", lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
    page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
    page.goto(f"http://localhost:{port}/", wait_until="domcontentloaded")
    wait_app_ready(page)
    return b, page, errors


def test_checklist_chip_block_market_line_and_lab_deeplink():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port)
            page.click("[data-tab='picks']")
            page.wait_for_selector(".pick-topchk-chip")
            chips = page.locator(".pick-topchk-chip")
            texts = sorted(chips.all_inner_texts())
            assert any("6/6 checks" in t for t in texts), texts           # ANET
            assert any("2/5 checks" in t for t in texts), texts   # STX: no U&R (n/a), RS 97, $142M and stale fail
            assert page.locator("#picks-market .market-reminder").count() == 1
            m = page.inner_text("#picks-market")
            assert "SPY < 50SMA" in m and "FTD window only" in m and "Webster: SPY rally day 17" in m
            # expand the ANET row → Checklist block with the Lab link
            page.locator("[onclick*='__togglePickRow']", has=page.locator("text=ANET")).first.click()
            page.wait_for_selector(".top-rs-checklist")
            blk = page.locator(".top-rs-checklist").first
            assert blk.locator(".top-rs-check-line").count() == 6
            assert "RS 99 (≥ 98)" in blk.inner_text()
            blk.locator("text=What is this? → Lab").click()
            page.wait_for_selector("#lab-checklist[open]")
            assert page.locator("#tab-lab:not(.hidden)").count() == 1
            lab = page.inner_text("#lab-checklist")
            assert "Six of six" in lab and "+3.31R" in lab and "NVDA" in lab and "cap" in lab
            assert page.locator("#lab-checklist svg rect").count() == 8
            assert page.locator("#lab-checklist .lab-callout strong").count() == 1
            assert page.locator("#lab-checklist mark").count() == 1 and page.locator("#lab-checklist u").count() == 1
            assert page.locator("#lab-checklist td .text-emerald-400").count() >= 2
            # market link from Today opens the market section
            page.click("[data-tab='today']")
            page.wait_for_selector("#today-market-state .market-reminder")
            assert "line in the sand 627.83" in page.inner_text("#today-market-state")
            page.locator("#today-market-state .market-reminder button").click()
            page.wait_for_selector("#lab-market[open]")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_old_market_file_and_no_trend_show_nothing_new():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
            b = p.chromium.launch(headless=True)
            page = b.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
            page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
            page.route("**/workers.dev/**", lambda r: r.fulfill(status=404))
            page.route("**/picks_latest.csv", lambda r: r.fulfill(body=_top_rs_csv(), content_type="text/plain"))
            old = {"date": DATE, "indices": {"SPY": {"uptrend": True, "state": "none", "last_date": DATE},
                                            "QQQ": {"uptrend": True, "state": "none", "last_date": DATE}}}
            page.route("**/market_state.json*", lambda r: r.fulfill(body=json.dumps(old), content_type="application/json"))
            page.route("**/trend_latest.json*", lambda r: r.fulfill(status=404))
            page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='picks']")
            page.locator("[onclick*='__togglePickRow']").first.wait_for()
            assert page.locator(".pick-topchk-chip").count() == 0
            assert page.locator("#picks-market .market-reminder").count() == 0
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
