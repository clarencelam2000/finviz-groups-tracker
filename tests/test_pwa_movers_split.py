"""
Movers lists hold only groups that moved (MOVERS-SPLIT, 2026-12-14). With 11 sectors the old
top-10 / bottom-10 slices put the same sector in both lists and 0-change sectors under
"Top Gainers". Gainers = moved up, losers = moved down, unchanged counted in a note;
"1 spot" is singular.
"""
import csv
import io
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready, wait_html
from tests.static_server import start_static_server
from tests.test_functional_playwright import _snapshot_csv, _stub_cdns  # adds scripts/ to sys.path
from delta_config import LOOKBACK_WINDOWS, delta_columns  # noqa: E402

DOCS = Path(__file__).parent.parent / "docs"
W = f"{LOOKBACK_WINDOWS[0]}d"


def _deltas(moves) -> str:
    cols = delta_columns()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for i, (name, mv) in enumerate(moves, start=1):
        row = {c: "" for c in cols}
        row.update({"date": "2026-12-11", "name": name, "rank_ytd": str(i),
                    "momentum_score": "0.5", f"rank_ytd_delta_{W}": str(mv)})
        w.writerow(row)
    return buf.getvalue()


def _lists(moves):
    server = start_static_server(DOCS)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context()
            ctx.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');")
            page = ctx.new_page()
            _stub_cdns(page)
            snap, delta = _snapshot_csv(), _deltas(moves)
            page.route("**/snapshots.csv", lambda r: r.fulfill(body=snap, content_type="text/plain"))
            page.route("**/deltas.csv", lambda r: r.fulfill(body=delta, content_type="text/plain"))
            page.route("**/data/ai/**", lambda r: r.fulfill(status=404))
            page.goto(f"http://127.0.0.1:{server.port}/")
            wait_app_ready(page)
            page.click("#legacy-tab")
            page.click('.tab-btn[data-tab="movers"]')
            wait_html(page, "#losers-list", "over")
            out = page.evaluate("""() => ({
                g: [...document.querySelectorAll('#gainers-list [data-mover-name]')].map(e => e.dataset.moverName),
                l: [...document.querySelectorAll('#losers-list [data-mover-name]')].map(e => e.dataset.moverName),
                gText: document.getElementById('gainers-list').innerText,
                lText: document.getElementById('losers-list').innerText })""")
            browser.close()
            return out
    finally:
        server.terminate()
        server.wait()


def test_lists_hold_only_groups_that_moved_and_do_not_overlap():
    out = _lists([("Technology", 2), ("Energy", 0), ("Healthcare", -1), ("Utilities", 1)])
    assert out["g"] == ["Technology", "Utilities"], out
    assert out["l"] == ["Healthcare"], out
    assert "+2 spots" in out["gText"] and "+1 spot" in out["gText"]
    assert "+1 spots" not in out["gText"]
    assert "-1 spot" in out["lText"] and "-1 spots" not in out["lText"]
    assert "1 sector unchanged" in out["lText"], out["lText"]


def test_empty_side_says_nothing_moved():
    out = _lists([("Technology", 0), ("Energy", -3)])
    assert out["g"] == [] and "No sector moved up" in out["gText"], out
    assert out["l"] == ["Energy"]
