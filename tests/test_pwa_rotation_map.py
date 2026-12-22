"""
vs Mkt → Map (ROTMAP, 2026-12-14) and the scrolling tab bar (TAB-SCROLL).

The rotation map plots each group at (long-term, recent) month-scaled RS vs SPY — the same two
numbers as rsQuadrant() — with a trail over the last N sessions, lists groups that changed
quadrant over the trail, highlights a trail on tap and links to Lookup from the strip.
Synthetic deltas: 12 sessions, Technology moves from Lagging to Emerging, Energy stays Leading,
Healthcare stays Lagging.
"""
import csv
import io
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready, wait_html
from tests.static_server import start_static_server
from tests.test_functional_playwright import _snapshot_csv, _stub_cdns  # adds scripts/ to sys.path
from delta_config import delta_columns  # noqa: E402

ROOT = Path(__file__).parent.parent
DOCS = ROOT / "docs"
DATES = [f"2026-12-{d:02d}" for d in (1, 2, 3, 4, 7, 8, 9, 10, 11, 14, 15, 16)]


def _rs(short, long_):
    # Same value on each side's timeframes; rsQuadrant scales each by sqrt(21/days), so the
    # sign (which is all the quadrant and these tests depend on) is preserved.
    return {"rs_week": short, "rs_month": short, "rs_quarter": long_, "rs_half": long_,
            "rs_year": long_, "rs_score": "0.5"}


def _deltas(names=("Technology", "Energy", "Healthcare")) -> str:
    tech, energy, health = names
    cols = delta_columns()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for i, d in enumerate(DATES):
        tech_short = -3 + i * 0.6          # crosses zero part-way: Lagging → Emerging
        for name, short, long_ in [(tech, tech_short, -2),
                                   (energy, 4, 3),
                                   (health, -2, -1)]:
            row = {c: "" for c in cols}
            row.update({"date": d, "name": name, "rank_ytd": "1", "momentum_score": "0.5"})
            row.update({k: (f"{v:.2f}" if isinstance(v, float) else str(v))
                        for k, v in _rs(short, long_).items()})
            w.writerow(row)
    return buf.getvalue()


def _open(p, server, width=390, industries=None):
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": width, "height": 844})
    ctx.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');")
    page = ctx.new_page()
    _stub_cdns(page)
    snap, delta = _snapshot_csv(), _deltas()
    ind_delta = _deltas(industries) if industries else delta
    page.route("**/snapshots.csv", lambda r: r.fulfill(body=snap, content_type="text/plain"))
    page.route("**/deltas.csv", lambda r: r.fulfill(body=delta, content_type="text/plain"))
    page.route("**/industries/deltas.csv", lambda r: r.fulfill(body=ind_delta, content_type="text/plain"))
    page.route("**/picks/picks_latest.csv",
               lambda r: r.fulfill(path=str(ROOT / "data" / "picks" / "picks_latest.csv"),
                                   content_type="text/plain"))
    page.route("**/finviz_sector_industry_map.json",
               lambda r: r.fulfill(path=str(ROOT / "data" / "finviz_sector_industry_map.json"),
                                   content_type="application/json"))
    page.route("**/data/ai/**", lambda r: r.fulfill(status=404))
    page.goto(f"http://127.0.0.1:{server.port}/")
    wait_app_ready(page)
    return browser, page


def _map(page):
    page.click("#legacy-tab")
    page.click('.tab-btn[data-tab="vsmarket"]')
    page.click('#tab-vsmarket .group-toggle-btn[data-group="sectors"]')
    page.click('.vsmarket-view-btn[data-mview="map"]')
    wait_html(page, "#vsmarket-list", "rotmap-svg")


def test_rotation_map_plots_groups_trails_and_quadrant_changes():
    server = start_static_server(DOCS)
    try:
        with sync_playwright() as p:
            browser, page = _open(p, server)
            _map(page)
            names = page.eval_on_selector_all(
                "#rotmap-svg [data-rotmap-name]", "els => els.map(e => e.dataset.rotmapName).sort()")
            assert names == ["Energy", "Healthcare", "Technology"]
            # Default trail 10 sessions, a dot every 2 → 6 points per group (shared rotationTailSvg:
            # 5 fading segments, data-trail-n = points).
            pts = page.eval_on_selector(
                '[data-rotmap-name="Energy"] .rot-tail', "e => Number(e.dataset.trailN)")
            assert pts == 6
            moved = page.inner_text("#rotmap-moved")
            assert "Technology" in moved and "Lagging" in moved and "Emerging" in moved
            assert "Energy" not in moved and "Healthcare" not in moved

            # 5-session trail: every session → 6 points.
            page.click('[data-rotmap-trail="5"]')
            wait_html(page, "#vsmarket-list", "rotmap-svg")
            pts5 = page.eval_on_selector(
                '[data-rotmap-name="Energy"] .rot-tail', "e => Number(e.dataset.trailN)")
            assert pts5 == 6
            span = page.inner_text("#vsmarket-list")
            assert "Dec 9 → Dec 16" in span, span

            # Tap a dot → highlight + strip; tap the strip → Lookup.
            page.locator('[data-rotmap-name="Technology"] circle').last.dispatch_event("click")
            page.wait_for_selector("#rotmap-focus")
            assert "Technology" in page.inner_text("#rotmap-focus")
            assert page.get_attribute('[data-rotmap-name="Energy"]', "opacity") == "0.18"
            assert page.evaluate("document.querySelector('.tab-btn.tab-active').dataset.tab") == "vsmarket"
            page.click("#rotmap-focus")
            page.wait_for_function("document.querySelector('.tab-btn.tab-active').dataset.tab === 'lookup'")
            browser.close()
    finally:
        server.terminate()
        server.wait()


def test_tab_bar_scrolls_on_a_phone_and_keeps_labels_on_one_line():
    server = start_static_server(DOCS)
    try:
        with sync_playwright() as p:
            browser, page = _open(p, server, width=390)
            # Tailwind is stubbed in browser tests (_stub_cdns), so give the tab bar the real
            # definitions of the utilities it uses; the layout under test is their combination.
            page.add_style_tag(content=(
                ".flex{display:flex}.flex-1{flex:1 1 0%}.overflow-x-auto{overflow-x:auto}.flex-auto{flex:1 1 auto}"
                ".shrink-0{flex-shrink:0}.px-3{padding-left:.75rem;padding-right:.75rem}"
                ".py-2\\.5{padding-top:.625rem;padding-bottom:.625rem}.whitespace-nowrap{white-space:nowrap}"
                ".text-xs{font-size:.75rem;line-height:1rem}"))
            info = page.evaluate("""() => {
                const bar = document.getElementById('tab-bar');
                // Line count of each label: a wrapped "vs Mkt" gives 2 rects (button heights
                // can't show it, flex stretches every button to the same height).
                const lines = [...bar.querySelectorAll('.tab-btn')].map(b => {
                    const r = document.createRange(); r.selectNodeContents(b);
                    return new Set([...r.getClientRects()].map(x => Math.round(x.top))).size;
                });
                return { scrolls: bar.scrollWidth > bar.clientWidth, maxLines: Math.max(...lines),
                         overflowX: getComputedStyle(bar).overflowX };
            }""")
            assert info["scrolls"] and info["overflowX"] == "auto", info
            assert info["maxLines"] == 1, info   # no label wraps to two lines
            page.evaluate("switchTab('positions')")
            vis = page.evaluate("""() => {
                const bar = document.getElementById('tab-bar').getBoundingClientRect();
                const b = document.querySelector('.tab-btn[data-tab="positions"]').getBoundingClientRect();
                return b.left >= bar.left - 0.5 && b.right <= bar.right + 0.5;
            }""")
            assert vis, "active tab should be scrolled fully into view"
            browser.close()
    finally:
        server.terminate()
        server.wait()


def _busiest_pick_group(exclude=None):
    rows = list(csv.DictReader(open(ROOT / "data" / "picks" / "picks_latest.csv", encoding="utf-8")))
    counts = {}
    for r in rows:
        if r["group"] != exclude:
            counts[r["group"]] = counts.get(r["group"], 0) + 1
    return max(counts, key=counts.get)


def test_industries_map_rings_groups_with_picks_and_links_to_them():
    picked = _busiest_pick_group()
    server = start_static_server(DOCS)
    try:
        with sync_playwright() as p:
            browser, page = _open(p, server, industries=(picked, "No Such Group A", "No Such Group B"))
            page.click("#legacy-tab")
            page.click('.tab-btn[data-tab="vsmarket"]')
            page.click('#tab-vsmarket .group-toggle-btn[data-group="industries"]')
            page.click('.vsmarket-view-btn[data-mview="map"]')
            wait_html(page, "#vsmarket-list", "rotmap-picks-ring")
            ringed = page.eval_on_selector_all(
                "#rotmap-svg [data-rotmap-name]:has(.rotmap-picks-ring)", "els => els.map(e => e.dataset.rotmapName)")
            assert ringed == [picked], ringed
            assert "with stocks in today's picks" in page.inner_text("#vsmarket-list")
            page.locator(f'[data-rotmap-name="{picked}"] circle').last.dispatch_event("click")
            page.wait_for_selector("#rotmap-focus-picks")
            page.click("#rotmap-focus-picks")
            page.wait_for_function("document.querySelector('.tab-btn.tab-active').dataset.tab === 'picks'")
            # Picks now filtered to that one group (TAPE-4 group filter): another picked group is gone.
            other = _busiest_pick_group(exclude=picked)
            page.wait_for_function("n => document.getElementById('picks-list').innerText.includes(n)",
                                   arg=picked, timeout=10000)
            text = page.inner_text("#picks-list")
            assert picked in text and other not in text, (picked, other)
            browser.close()
    finally:
        server.terminate()
        server.wait()
