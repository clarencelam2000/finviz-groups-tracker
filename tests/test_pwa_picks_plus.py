"""
PICKS-PLUS (2026-12-16): Picks / Morning additions.

- FOCUS-DEDUP: a stock whose group is in two buckets is listed once in Focus (both buckets on
  its subtitle). Scoring per (ticker, bucket) row is unchanged.
- PICK-LEVELS: Focus "Next-session levels" sheet (trigger = pick-day High, stop = pick-day Low,
  the levels collect_morning.py checks), with a Copy button.
- MORNING-TRIG-GAP: "Vs trigger" row on Morning cards (ATR and %).
- MARKET-STRIP: the Today tape / SPY-QQQ / participation / trend-template reads on Picks and Morning.

Node: the pure helpers. Playwright: Focus shows each ticker once, the levels sheet and the strip.
"""

import csv
import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
FIXTURE = ROOT / "tests" / "fixtures" / "picks_latest.csv"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const constLine = name => { const m = s.match(new RegExp('const ' + name + '\\s*= [^;]+;')); if (!m) throw new Error(name); return m[0]; };
const src = 'const window = {}; const state = {};'
  + ['TAPE_PART_CHANGE_SESSIONS', 'LEADERS_BACKS', 'EARNINGS_CAUTION_DAYS'].map(constLine).join('\n')
  + grab('    const EARNINGS_MONTH_ABBR', ';\n') + ';\n'
  + grab('    function _pF(v)', '    // ──')
  + grab('    function parseEarningsInfo(', '    // Color only upcoming')
  + grab('    function partLastIdx(', '    // partThrustFirst')
  + grab('    function tapeStreak(', '    // Pure: the newest benchmark row')
  + grab('    const TAPE_QUADS', '    // Tape rotation chips')
  + grab('    // ── PICKS-PLUS', '    let _msLoading')
  + ';({focusDedupe, pickLevels, pickLevelsText, morningTriggerGap, marketStripModel, marketIdxFromBars})';
const fns = eval(src);
const [fn, args] = JSON.parse(process.argv[2]);
if (fn === 'pickLevels') args[1] = new Date(args[1]);
const out = fns[fn](...args);
console.log(JSON.stringify(out === undefined ? null : out));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _it(t, cat, score):
    return {"r": {"ticker": t, "list_category": cat}, "score": score}


def test_focus_dedupe_merges_buckets_keeps_first():
    out = _run("focusDedupe", [_it("AAA", "rotation", 0.9), _it("BBB", "leaders", 0.8),
                               _it("AAA", "emerging", 0.9), _it("AAA", "rotation", 0.9), _it("", "x", 1)])
    assert [o["r"]["ticker"] for o in out] == ["AAA", "BBB"]
    assert out[0]["cats"] == ["rotation", "emerging"] and out[0]["score"] == 0.9
    assert out[1]["cats"] == ["leaders"]
    assert _run("focusDedupe", None) == []


def test_pick_levels_and_text():
    row = {"ticker": "ABC", "High": "105", "Low": "100", "Price": "103", "ATR": "2.5", "Earnings": "Dec 20/a"}
    lv = _run("pickLevels", row, "2026-12-15T12:00:00")
    assert lv["trigger"] == 105 and lv["stop"] == 100
    assert lv["riskAtr"] == pytest.approx(2.0) and lv["riskPct"] == pytest.approx(5 / 105 * 100)
    assert lv["toTrigAtr"] == pytest.approx(0.8) and lv["earnDays"] == 5
    # past earnings / no ATR / bad high-low
    lv2 = _run("pickLevels", {**row, "ATR": "", "Earnings": "Dec 01/a"}, "2026-12-15T12:00:00")
    assert lv2["riskAtr"] is None and lv2["toTrigAtr"] is None and lv2["earnDays"] is None
    assert _run("pickLevels", {**row, "High": "99"}, "2026-12-15T12:00:00") is None
    assert _run("pickLevels", {**row, "Low": ""}, "2026-12-15T12:00:00") is None
    txt = _run("pickLevelsText", [lv, {**lv2, "ticker": "XY"}], "12/15")
    lines = txt.split("\n")
    assert lines[0] == "Focus levels for the next session (from the 12/15 close)"
    assert lines[1].startswith("ABC") and "trigger 105.00" in lines[1] and "stop 100.00" in lines[1]
    assert "risk 2.0 ATR / 4.8%" in lines[1] and "earnings in 5d" in lines[1]
    assert "risk — / 4.8%" in lines[2] and "earnings" not in lines[2]


def test_morning_trigger_gap():
    g = _run("morningTriggerGap", {"price": "101", "trigger": "100", "atr": "2"})
    assert g["atr"] == pytest.approx(0.5) and g["pct"] == pytest.approx(1.0)
    g = _run("morningTriggerGap", {"price": "99", "trigger": "100", "atr": ""})
    assert g["atr"] is None and g["pct"] == pytest.approx(-1.0)
    assert _run("morningTriggerGap", {"price": "", "trigger": "100", "atr": "2"}) is None
    assert _run("morningTriggerGap", None) is None


def test_market_strip_model():
    series = [{"quad": "drifting", "net": 1.2, "end": "2026-12-14"}, {"quad": "trending", "net": -2.0, "end": "2026-12-15"},
              {"quad": "trending", "net": -2.5, "end": "2026-12-16"}]
    part = {"dates": [f"d{i}" for i in range(7)], "p21": [40, 41, 42, 43, 44, 45, None], "p10": []}
    tt = {"tt": [10, 11, 12, 13, 14, 15, 30], "ok": [100] * 7, "nh": [1] * 7}
    m = _run("marketStripModel", series, [{"ticker": "SPY", "day": -1.0, "sma20": -0.5, "sma50": 2.0}], part, tt)
    assert m["tape"]["label"] == "Trending down" and m["tape"]["n"] == 2
    assert m["part"] == {"v": 45, "chg": 5, "date": "d5"}          # last non-null vs 5 sessions before it
    assert m["tt"]["n"] == 30 and m["tt"]["chg"] == 19 and m["tt"]["pct"] == pytest.approx(30)
    assert m["idx"][0]["sma50"] == 2.0
    assert _run("marketStripModel", [], [], None, None) is None
    only_idx = _run("marketStripModel", [], [{"ticker": "SPY", "day": 0.1}], None, None)
    assert only_idx["tape"] is None and only_idx["idx"][0]["sma20"] is None


def test_market_idx_from_bars():
    c = [100.0] * 50 + [110.0]
    bars = {"d": [f"d{i}" for i in range(51)], "c": c}
    r = _run("marketIdxFromBars", "SPY", bars)
    assert r["day"] == pytest.approx(10.0) and r["date"] == "d50"
    assert r["sma20"] == pytest.approx((110 / (100 * 19 / 20 + 110 / 20) - 1) * 100)
    assert r["sma50"] == pytest.approx((110 / (100 * 49 / 50 + 110 / 50) - 1) * 100)
    assert _run("marketIdxFromBars", "SPY", {"d": ["a"], "c": [1]}) is None


# ── Playwright ──────────────────────────────────────────────────────────────

def _picks_doubled():
    """Every fixture row twice: once as its own bucket, once as 'rotation' (a group in two buckets)."""
    with FIXTURE.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols, rows = list(reader.fieldnames), list(reader)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow(r)
        w.writerow(dict(r, list_category="rotation"))
    return buf.getvalue()


def test_focus_lists_each_ticker_once_with_levels_sheet_and_strip():
    server = start_static_server(ROOT / "docs")
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    body = _picks_doubled()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            page = b.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
            page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
            page.route("**/workers.dev/**", lambda r: r.fulfill(status=404))
            page.route("**/picks_latest.csv", lambda r: r.fulfill(body=body, content_type="text/plain"))
            page.route("**/snapshots.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
            bench = "date,collected_at,ticker,perf_day,perf_week,perf_month,perf_quarter,perf_half,perf_year,perf_ytd,price,prev_close,high,low,sma20,sma50\n"
            bench += "".join(f"2026-11-{d:02d},x,SPY,{0.3 if d % 2 else -0.2},0,0,0,0,0,0,600,599,601,598,-1.20%,2.50%\n" for d in range(2, 28))
            page.route("**/benchmark/snapshots.csv", lambda r: r.fulfill(body=bench, content_type="text/plain"))
            page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='picks']")
            page.evaluate("__setPicksView('focus')")
            page.wait_for_selector("#pick-levels")
            subs = page.locator("#picks-list [data-pick-group-lookup]")
            texts = [subs.nth(i).inner_text() for i in range(subs.count())]
            assert texts and all("Rotation" in t for t in texts)
            assert any("Leaders · Rotation" in t for t in texts), texts
            tickers = page.eval_on_selector_all("#pick-levels .pick-levels-sym", "els => els.map(e => e.textContent)")
            assert tickers and len(tickers) == len(set(tickers)) == len(texts)
            assert "ANET" in tickers
            anet = page.locator("#pick-levels tr", has_text="ANET").first.text_content()
            assert "170.16" in anet and "159.46" in anet
            strip = page.inner_text("#market-strip-picks")
            assert "MARKET" in strip.upper() and "SPY" in strip and "+0.3%" in strip and "Choppy" in strip
            assert page.locator("#market-strip-picks", has_text="<20").count() == 1
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
