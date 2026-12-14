"""
Lookup week-rank chart (LOOKUP-CHART, 2026-12-14) in docs/index.html.

Node part: rankChartModel() (pure) extracted verbatim, no browser.
Browser part: the chart renders on a group lookup, a touch tap leaves the reading up after
the finger lifts (the old sparkline hid it on lift and iOS cancelled any drag), a tap
elsewhere clears it, and a range pill re-renders the chart and saves the choice.
"""

import csv
import io
import json
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server
from tests.test_pwa_lookup_signal import STRONG, WEAK, _group_csvs

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const fns = eval(
    grab('    const RANK_CHART_RANGES', '    // Daily history for one group')
  + grab('    function rankChartModel(', '    function rankChartRangeKey(')
  + ';({rankChartModel, rankChartBursts})');
const args = JSON.parse(process.argv[2]);
if (args[0] === 'bursts') { console.log(JSON.stringify(fns.rankChartBursts(...args.slice(1)))); process.exit(0); }
const [rows, n, sessions] = args;
const m = fns.rankChartModel(rows, n, sessions);
if (m) delete m.y;
console.log(JSON.stringify(m));
"""


def _model(rows, n, sessions, extra=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    args = ["bursts", *extra] if rows == "bursts" else [rows, n, sessions]
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(args)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _bursts(radar, name, min_names=3, quiet=20):
    return _model("bursts", None, None, extra=[radar, name, min_names, quiet])


def _row(i, wk, mo=None, rs=None, hi=False):
    return {"date": f"2026-11-{i + 1:02d}", "wk": wk, "mo": mo, "rs": rs, "hi": hi}


def test_model_needs_two_sessions():
    assert _model([], 144, 63) is None
    assert _model([_row(0, 10)], 144, 63) is None


def test_model_fixed_scale_and_facts():
    rows = [_row(0, 100, 90, -2.0), _row(1, 40, 80, 1.0, True), _row(2, 20, 70, 3.0),
            _row(3, 30, None, None)]
    m = _model(rows, 144, 63)
    assert m["N"] == 144
    assert m["topCut"] == 36                       # ceil(144 × 0.25)
    assert m["change"] == 70                       # #100 → #30 = up 70 places
    assert m["best"]["wk"] == 20 and m["worst"]["wk"] == 100
    assert m["daysInTop"] == 2                     # #20 and #30
    assert (m["beatDays"], m["rsDays"], m["highDays"]) == (2, 3, 1)
    # Fixed 1..n scale, rank 1 at the top: y(1) = 5, y(144) = 95 (5% padding).
    ys = {p["wk"]: p["y"] for p in m["pts"]}
    assert ys[100] == pytest.approx(5 + 99 / 143 * 90, abs=0.01)
    assert m["pts"][0]["x"] == 0 and m["pts"][-1]["x"] == 100
    assert m["pts"][-1]["ym"] is None             # missing month rank → no dashed point


def test_model_takes_last_sessions_and_widens_scale():
    rows = [_row(i, 5 + i) for i in range(10)]
    m = _model(rows, 11, 4)
    assert [p["wk"] for p in m["pts"]] == [11, 12, 13, 14]
    assert m["N"] == 14                            # a rank above n widens the scale
    assert m["change"] == -3


def test_bursts_mark_days_and_new_waves():
    dates = [f"d{i:03d}" for i in range(60)]
    burst = [0] * 60
    for i in (5, 25, 26, 50):          # 5: too early to call a start; 25: start; 26: same wave; 50: 24 quiet → start
        burst[i] = 4
    burst[30] = 2                      # below the 3-stock line: counted, not a burst day
    burst[40] = None
    radar = {"dates": dates, "baskets": {"industry": {"Airlines": {"burst": burst}}}}
    b = _bursts(radar, "Airlines")
    assert b["d025"] == {"bu": 4, "start": True}
    assert b["d026"] == {"bu": 4, "start": False}
    assert b["d005"] == {"bu": 4, "start": False}
    assert b["d050"]["start"] is True
    assert b["d030"] == {"bu": 2, "start": False}
    assert b["d040"] == {"bu": None, "start": False}


def test_bursts_quiet_gap_counts_from_last_burst_day():
    dates = [f"d{i:03d}" for i in range(60)]
    burst = [0] * 60
    burst[21] = 3
    burst[35] = 3                      # 14 sessions after 21: same wave, not a start
    burst[55] = 3                      # 20 after 35: new wave
    radar = {"dates": dates, "baskets": {"industry": {"X": {"burst": burst}}}}
    b = _bursts(radar, "X")
    assert [d for d, v in b.items() if v["start"]] == ["d021", "d055"]


def test_bursts_empty_when_no_basket():
    assert _bursts({"dates": ["a"], "baskets": {"industry": {}}}, "Nope") == {}
    assert _bursts(None, "Nope") == {}


# ── browser ──────────────────────────────────────────────────────────────────

def _history_csv(single_csv, name, sessions):
    rows = list(csv.DictReader(io.StringIO(single_csv)))
    base = next(r for r in rows if r["name"] == name)
    others = [r for r in rows if r["name"] != name]
    out = io.StringIO()
    fields = list(base.keys()) + [c for c in ("rank_month", "rs_month", "rs_new_high") if c not in base]
    w = csv.DictWriter(out, fieldnames=fields, restval="")
    w.writeheader()
    d = date(2026, 3, 2)
    days = []
    while len(days) < sessions:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += timedelta(days=1)
    for i, ds in enumerate(days):
        r = dict(base, date=ds, rank_week=str(1 + (i * 7) % 2), rank_month=str(1 + i % 2),
                 rs_month=str(-1.0 + 0.05 * i), rs_new_high="1" if i % 10 == 0 else "0")
        w.writerow(r)
    for r in others:
        w.writerow(dict(r, date=days[-1]))
    return out.getvalue()


def _run(fn, radar=None, part=None):
    server = start_static_server(ROOT / "docs")
    ind_snap, ind_delta = _group_csvs([("Semiconductors", 1, STRONG), ("Coal", 2, WEAK)], "industries")
    sec_snap, sec_delta = _group_csvs([("Technology", 1, STRONG), ("Energy", 2, WEAK)], "sectors")
    ind_hist = _history_csv(ind_delta, "Semiconductors", 80)
    last_date = list(csv.DictReader(io.StringIO(ind_hist)))[-1]["date"]
    ind_snap = ind_snap.replace(next(csv.DictReader(io.StringIO(ind_snap)))["date"], last_date)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(ignore_https_errors=True, has_touch=True, is_mobile=True,
                                      viewport={"width": 390, "height": 844})
            ctx.add_init_script("localStorage.setItem('fvt_intro_seen_v3','true');")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/cdn.tailwindcss.com/**",
                       lambda r: r.fulfill(body="/* tailwind stub */", content_type="application/javascript"))
            papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
            page.route("**/cdnjs.cloudflare.com/**",
                       lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
            page.route("**/industries/snapshots.csv", lambda r: r.fulfill(body=ind_snap, content_type="text/plain"))
            page.route("**/industries/deltas.csv", lambda r: r.fulfill(body=ind_hist, content_type="text/plain"))
            page.route("**/sectors/snapshots.csv", lambda r: r.fulfill(body=sec_snap, content_type="text/plain"))
            page.route("**/sectors/deltas.csv", lambda r: r.fulfill(body=sec_delta, content_type="text/plain"))
            if radar is not None:
                page.route("**/themes/radar_recent.json",
                           lambda r: r.fulfill(body=json.dumps(radar(last_date)), content_type="application/json"))
            if part is not None:
                page.route("**/themes/breadth_recent.json",
                           lambda r: r.fulfill(body=json.dumps(part(last_date)), content_type="application/json"))
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded", timeout=15000)
            wait_app_ready(page)
            page.evaluate("window.__lookupGroup('Semiconductors', 'industries')")
            page.wait_for_selector(".rc-card .rc-plot", timeout=10000)
            fn(page)
            assert not errors, errors
            ctx.close()
    finally:
        server.terminate()


def test_chart_renders_with_default_range_and_strip():
    def check(page):
        card = page.locator(".rc-card").first
        assert card.locator(".rc-range[aria-pressed='true']").inner_text() == "3M"
        assert "63 sessions" in card.inner_text()
        assert "over 3M" in card.inner_text()
        assert "Week rank" in card.inner_text()
        assert card.locator("rect").count() >= 63   # beat-S&P strip, one cell per session
    _run(check)


def test_tap_keeps_reading_then_tap_elsewhere_clears():
    def check(page):
        # Tailwind is stubbed here, so "shown" = the tip lost its `hidden` class.
        plot = page.locator(".rc-plot").first
        plot.scroll_into_view_if_needed()
        box = plot.bounding_box()
        page.touchscreen.tap(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5)
        tip = page.locator(".rc-card .spark-tip").first
        shown = lambda: "hidden" not in (tip.get_attribute("class") or "").split()
        assert shown()                               # still up after the finger lifted
        assert "Wk #" in tip.inner_text()
        assert "vs S&P (1mo)" in tip.inner_text()
        page.touchscreen.tap(box["x"] + 5, max(5, box["y"] - 150))   # outside the chart
        assert not shown()
    _run(check)


def test_range_pill_rerenders_and_saves():
    def check(page):
        page.locator(".rc-range", has_text="1M").first.click()
        card = page.locator(".rc-card").first
        assert "21 sessions" in card.inner_text()
        assert card.locator(".rc-range[aria-pressed='true']").inner_text() == "1M"
        assert page.evaluate("localStorage.getItem('fvt_rank_chart_range_v1')") == "1M"
    _run(check)


def _radar_stub(last_date):
    # 40 weekdays ending on the chart's last session; a new wave 10 sessions before the end.
    d, days = date.fromisoformat(last_date), []
    while len(days) < 40:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d -= timedelta(days=1)
    days.reverse()
    burst = [0] * 40
    burst[29] = 5
    burst[30] = 4
    return {"dates": days, "names": {}, "name_fields": [],
            "baskets": {"industry": {"Semiconductors": {"burst": burst, "surge": [0] * 40}}}}


def test_radar_row_and_wave_marker_on_industry_chart():
    def check(page):
        card = page.locator(".rc-card").first
        page.wait_for_selector(".rc-card .rc-bursts", timeout=10000)
        text = card.inner_text()
        assert "burst days 2/40" in text
        assert "new wave" in text
        pts = json.loads(card.locator(".rc-wrap").get_attribute("data-points"))
        assert sum(p["ws"] for p in pts) == 1
        start = next(i for i, p in enumerate(pts) if p["ws"])
        assert pts[start]["bu"] == 5
        # Tap the wave day: the tip names it.
        plot = page.locator(".rc-plot").first
        plot.scroll_into_view_if_needed()
        box = plot.bounding_box()
        page.touchscreen.tap(box["x"] + box["width"] * pts[start]["x"] / 100, box["y"] + box["height"] * 0.5)
        tip = page.locator(".rc-card .spark-tip").first.inner_text()
        assert "new wave" in tip and "5 bursting" in tip
    _run(check, radar=_radar_stub)


def test_no_radar_row_without_radar_data():
    def check(page):
        assert page.locator(".rc-card .rc-bursts").count() == 0
        assert "burst days" not in page.locator(".rc-card").first.inner_text()
    _run(check)


def _part_stub(last_date):
    # 40 weekdays ending on the chart's last session: 20% for 20 sessions, then 80% → one thrust.
    d, days = date.fromisoformat(last_date), []
    while len(days) < 40:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d -= timedelta(days=1)
    days.reverse()
    b21 = [20.0] * 20 + [80.0] * 20
    return {"dates": days, "baskets": {"Semiconductors": {"n": 25, "b21": b21, "b10": b21}}}


def test_participation_panel_and_thrust_on_industry_chart():
    def check(page):
        page.wait_for_selector(".rc-card .rc-part", timeout=10000)
        card = page.locator(".rc-card").first
        text = card.inner_text()
        assert ">21EMA" in text and "thrust" in text
        pts = json.loads(card.locator(".rc-wrap").get_attribute("data-points"))
        assert sum(p["th"] for p in pts) == 1
        assert pts[-1]["p21"] == 80
        thrust = next(p for p in pts if p["th"])
        plot = page.locator(".rc-plot").first
        plot.scroll_into_view_if_needed()
        box = plot.bounding_box()
        page.touchscreen.tap(box["x"] + box["width"] * thrust["x"] / 100, box["y"] + box["height"] * 0.5)
        tip = page.locator(".rc-card .spark-tip").first.inner_text()
        assert "80% above the 21EMA" in tip and "thrust" in tip
    _run(check, part=_part_stub)


def test_no_participation_panel_without_breadth_data():
    def check(page):
        assert page.locator(".rc-card .rc-part").count() == 0
        assert ">21EMA" not in page.locator(".rc-card").first.inner_text()
    _run(check)
