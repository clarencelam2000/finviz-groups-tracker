"""
Playwright functional tests for the Today-tab market tape rotation chips:
"Gaining strength vs own trend" / "Fading vs own trend" rows, each chip tappable
(opens the group peek sheet), showing regime + RS numbers, a picks-count badge,
and NEW / Nd streak markers (computeTapeRotation()).

Uses real production data so the streak/NEW logic runs over real delta history.

Run with Playwright installed:
    python3 -m pytest tests/test_pwa_tape_chips.py -v -m functional
"""

from pathlib import Path

import pytest
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.functional
class TestTapeChips:
    PORT = None  # set by the `server` fixture to a free port (tests/static_server.py)

    @pytest.fixture(autouse=True, scope="class")
    def server(self):
        proc = start_static_server(ROOT / "docs")
        type(self).PORT = proc.port
        yield proc
        proc.terminate()
        proc.wait()

    @staticmethod
    def _serve(path):
        return lambda r: r.fulfill(path=str(path), content_type="text/plain")

    def _open(self, page):
        papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
        page.route("**/cdn.tailwindcss.com/**",
                   lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
        page.route("**/cdnjs.cloudflare.com/**",
                   lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
        for g in ("sectors", "industries", "benchmark"):
            for f in ("snapshots", "deltas"):
                p = ROOT / "data" / g / f"{f}.csv"
                if p.exists():
                    page.route(f"**/{g}/{f}.csv", self._serve(p))
        page.route("**/fetch_log.csv", lambda r: r.fulfill(body="", content_type="text/plain"))
        page.route("**/finviz_sector_industry_map.json",
                   lambda r: r.fulfill(path=str(ROOT / "data" / "finviz_sector_industry_map.json"),
                                       content_type="application/json"))
        page.route("**/picks/picks_latest.csv",
                   lambda r: r.fulfill(path=str(ROOT / "data" / "picks" / "picks_latest.csv"),
                                       content_type="text/plain"))
        page.route("**/ai/**", lambda r: r.abort())
        page.route("**/releases.json",
                   lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
        page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
        page.goto(f"http://localhost:{self.PORT}/", wait_until="domcontentloaded")
        page.wait_for_selector("#market-tape .tape-chip", timeout=15000)

    def test_rows_numbers_and_tap(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            self._open(page)
            assert page.locator("#market-tape .tape-rotation[data-side='up'] .tape-chip").count() == 5
            assert page.locator("#market-tape .tape-rotation[data-side='down'] .tape-chip").count() == 5
            first = page.locator("#market-tape .tape-chip").first.inner_text()
            assert "RS" in first and "+" in first
            name = page.locator("#market-tape .tape-chip").first.get_attribute("data-name")
            page.locator("#market-tape .tape-chip").first.click()
            page.locator("#peek-overlay").wait_for(state="visible")
            assert not page.locator("#peek-overlay").is_hidden()
            assert name in page.locator("#peek-body").inner_text()
            b.close()

    def test_rotation_streak_and_new(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            self._open(page)
            res = page.evaluate("""() => {
              const mk = (d, n, v) => ({date: d, name: n, regime_short_long: String(v), rs_month: '1'});
              const rows = [
                mk('2026-01-01','A',0.9), mk('2026-01-01','B',0.8), mk('2026-01-01','C',-0.9),
                mk('2026-01-02','A',0.9), mk('2026-01-02','C',0.8), mk('2026-01-02','B',-0.9),
              ];
              return window.computeTapeRotation(rows, 1);
            }""")
            assert res["leaders"][0]["name"] == "A" and res["leaders"][0]["streak"] == 2
            assert res["leaders"][0]["isNew"] is False
            assert res["faders"][0]["name"] == "B" and res["faders"][0]["isNew"] is True
            single = page.evaluate("() => window.computeTapeRotation([{date:'2026-01-01',name:'A',regime_short_long:'0.5'}], 1)")
            assert single["leaders"][0]["isNew"] is False  # no prior day: never flag NEW
            assert page.evaluate("() => window.computeTapeRotation([], 5).leaders.length") == 0
            b.close()

    def test_picks_badge_jumps_to_picks(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            self._open(page)
            # Force a group that has picks in data/picks/picks_latest.csv onto the chip row.
            import csv
            with open(ROOT / "data" / "picks" / "picks_latest.csv") as fh:
                name = next(csv.DictReader(fh))["group"]
            page.evaluate("""(name) => {
              document.getElementById('market-tape').innerHTML =
                window.tapeChipRowHtml('t', [{name, v: 0.5, rs: 1, streak: 1, isNew: false}], 'up');
            }""", name)
            badge = page.locator("#market-tape .tape-chip-picks")
            assert badge.count() == 1 and "pick" in badge.inner_text()
            badge.click()
            page.wait_for_function(
                "() => document.querySelector('.tab-btn.tab-active')?.dataset.tab === 'picks'")
            assert page.evaluate("document.querySelector('.tab-btn.tab-active')?.dataset.tab") == "picks"
            b.close()
