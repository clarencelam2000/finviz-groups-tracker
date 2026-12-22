"""
Movers tab after the January YTD reset (YTD-RESET, 2026-12-12). compute_deltas leaves
rank_ytd_delta_Wd blank when the lookback reaches into the prior year; the Movers tab
must then say "YTD restarted with the new year" (Month data exists) rather than
"Data accumulating…", and the default message must come back when nothing exists.
"""
import csv
import io
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server
from tests.test_functional_playwright import _snapshot_csv, _stub_cdns  # adds scripts/ to sys.path
from delta_config import LOOKBACK_WINDOWS, delta_columns  # noqa: E402

DOCS = Path(__file__).parent.parent / "docs"
W = f"{LOOKBACK_WINDOWS[0]}d"


def _deltas(month_delta: bool) -> str:
    cols = delta_columns()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for i, name in enumerate(["Technology", "Energy", "Healthcare"], start=1):
        row = {c: "" for c in cols}
        row.update({"date": "2027-01-06", "name": name, "rank_ytd": str(i),
                    "rank_month": str(i), "momentum_score": "0.5"})
        if month_delta:
            row[f"rank_month_delta_{W}"] = str(2 - i)
        w.writerow(row)
    return buf.getvalue()


def _movers_placeholder(month_delta: bool):
    server = start_static_server(DOCS)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context()
            ctx.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');")
            page = ctx.new_page()
            _stub_cdns(page)
            snap, delta = _snapshot_csv(), _deltas(month_delta)
            page.route("**/snapshots.csv", lambda r: r.fulfill(body=snap, content_type="text/plain"))
            page.route("**/deltas.csv", lambda r: r.fulfill(body=delta, content_type="text/plain"))
            page.route("**/data/ai/**", lambda r: r.fulfill(status=404))
            page.goto(f"http://127.0.0.1:{server.port}/")
            wait_app_ready(page)
            page.click("#legacy-tab")
            page.click('.tab-btn[data-tab="movers"]')
            page.wait_for_function(
                "!document.getElementById('movers-placeholder').classList.contains('hidden')",
                timeout=10000)
            out = page.evaluate("""() => ({
                ytd: !document.getElementById('movers-ph-ytd').classList.contains('hidden'),
                dflt: !document.getElementById('movers-ph-default').classList.contains('hidden'),
                text: document.getElementById('movers-placeholder').innerText })""")
            browser.close()
            return out
    finally:
        server.terminate()
        server.wait()


def test_ytd_blank_but_month_present_says_ytd_restarted():
    out = _movers_placeholder(month_delta=True)
    assert out["ytd"] and not out["dflt"], out
    assert "YTD restarted with the new year" in out["text"] and W in out["text"]


def test_no_delta_data_at_all_keeps_the_accumulating_message():
    out = _movers_placeholder(month_delta=False)
    assert out["dflt"] and not out["ytd"], out
    assert "Data accumulating" in out["text"]
