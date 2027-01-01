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
        # GAP-TODAY: the card above the tape is drawn when these land, which would move the strip mid-drag.
        page.route("**/themes/gap_checks.json*", lambda r: r.fulfill(status=404))
        # TAPE-5: the tape lazy-loads participation and re-renders once it lands; serve it locally
        # and wait for it, so later innerHTML swaps in a test aren't overwritten by that re-render.
        page.route("**/themes/breadth_recent.json",
                   lambda r: r.fulfill(path=str(ROOT / "data" / "themes" / "breadth_recent.json"),
                                       content_type="application/json"))
        # EDGE-BOARD: Live edges sits above the tape. Fetched from the live site it lands mid-test and pushes the tape down
        # under a drag; these tests are about the tape, so they run without it (test_pwa_edge_board_browser.py covers the list).
        page.route("**/themes/edge_board.json", lambda r: r.fulfill(status=404, body=""))
        page.route("**/ai/**", lambda r: r.abort())
        page.route("**/releases.json",
                   lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
        page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
        page.goto(f"http://localhost:{self.PORT}/", wait_until="domcontentloaded")
        page.wait_for_selector("#market-tape .tape-chip", timeout=15000)
        page.wait_for_selector("#market-tape .tape-participation", timeout=15000)
        page.wait_for_function("!document.querySelector('#today-edges').firstElementChild")   # its held place is released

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
            # Force a group with a pick the Picks tab SHOWS onto the chip row: try groups in CSV
            # order. Taking only the first row broke when it failed the Picks base filter
            # (2026-12-19: NXT/Solar).
            import csv
            with open(ROOT / "data" / "picks" / "picks_latest.csv") as fh:
                groups = list(dict.fromkeys(r["group"] for r in csv.DictReader(fh) if r.get("group")))
            name = None
            for g in groups:
                shown = page.evaluate("""(name) => {
                  document.getElementById('market-tape').innerHTML =
                    window.tapeChipRowHtml('t', [{name, v: 0.5, rs: 1, streak: 1, isNew: false}], 'up');
                  return document.querySelectorAll('#market-tape .tape-chip-picks').length;
                }""", g)
                if shown:
                    name = g
                    break
            assert name, "no picks_latest.csv group renders a picks badge"
            badge = page.locator("#market-tape .tape-chip-picks")
            assert badge.count() == 1 and "pick" in badge.inner_text()
            badge.click()
            page.wait_for_function(
                "() => document.querySelector('.tab-btn.tab-active')?.dataset.tab === 'picks'")
            assert page.evaluate("document.querySelector('.tab-btn.tab-active')?.dataset.tab") == "picks"
            b.close()

    def test_history_strip_index_rows_and_participation(self):
        """TAPE-5: direction in the label, tap a past session for its read, SPY/QQQ rows."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            self._open(page)
            tape = page.locator("#market-tape")
            cells = tape.locator(".tape-cell")
            assert cells.count() == 30
            # Directional states say which way SPY went.
            # The last cell's label (e.g. "12/11 Trending down") is the headline read.
            label = cells.last.get_attribute("title").split(" ", 1)[1]
            head = tape.inner_text()
            assert label in head
            if label.startswith(("Trending", "Drifting")):
                assert label.endswith((" up", " down"))
            assert "over the 10 sessions" in head
            # Tap the first cell: readout for that date; tap "Today" clears it.
            d = cells.first.get_attribute("data-date")
            cells.first.click()
            ro = tape.locator(".tape-readout")
            assert ro.count() == 1 and "in 10 sessions" in ro.inner_text()
            m, dd = d.split("-")[1:]
            assert f"{int(m)}/{int(dd)}" in ro.inner_text()
            tape.locator(".tape-cell-clear").click()
            assert tape.locator(".tape-readout").count() == 0
            # TAPE-SCRUB: tapping the open day again closes it.
            cells.first.click()
            assert tape.locator(".tape-readout").count() == 1
            cells.first.click()
            assert tape.locator(".tape-readout").count() == 0
            # Index rows and participation.
            assert tape.locator(".tape-index tbody tr").count() == 2
            assert "SPY" in tape.locator(".tape-index").inner_text()
            assert "above 21EMA" in tape.locator(".tape-participation").inner_text()
            tape.locator(".tape-open-part").click()
            page.wait_for_function(
                "() => document.querySelector('.tab-btn.tab-active')?.dataset.tab === 'themes'")
            page.wait_for_selector("#themes-list >> text=Min stocks", timeout=10000)
            b.close()

    def test_tape_strip_scrub_and_keys(self):
        """TAPE-SCRUB: one target over the day strip; drag sideways scrubs, arrows step."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            self._open(page)
            tape = page.locator("#market-tape")
            strip = tape.locator(".tape-strip")
            box = strip.bounding_box()
            assert box["height"] >= 24
            labels = tape.locator(".tape-cell").evaluate_all("cs => cs.map(c => c.title)")
            sel = lambda: tape.locator(".tape-strip").get_attribute("aria-valuetext")
            y = box["y"] + box["height"] / 2
            page.mouse.move(box["x"] + 2, y)
            page.mouse.down()
            # Nothing opens on press (a scroll starting here must not change the day).
            assert tape.locator(".tape-readout").count() == 0
            page.mouse.move(box["x"] + box["width"] / 2, y, steps=5)
            page.mouse.move(box["x"] + box["width"] - 2, y, steps=5)
            page.mouse.up()
            # A drag ends on the last day and keeps it open.
            assert sel() == labels[-1]
            assert tape.locator(".tape-readout").count() == 1
            tape.locator(".tape-strip").focus()
            page.keyboard.press("ArrowLeft")
            assert sel() == labels[-2]
            assert page.evaluate("document.activeElement.classList.contains('tape-strip')")
            page.keyboard.press("Home")
            assert sel() == labels[0]
            page.keyboard.press("Escape")
            assert sel() == "Today"
            assert tape.locator(".tape-readout").count() == 0
            b.close()
