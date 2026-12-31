"""EVERY-SIGNAL (owner, 2026-12-30): "is there a check that we are attaching literally everything?"

The app's SIGNALS list (docs/index.html) is what a stock's sheet, an edge's page, quick search and Today's "Your names" read. These tests
fail when a tested edge, a scanner switch or a nightly list isn't claimed by a signal, and when a stock on tonight's real lists doesn't get
that signal on its own sheet. Fix a failure by adding or extending a SIGNALS row, not by editing the test.
"""
import ast
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from playwright.sync_api import sync_playwright  # noqa: E402

from tests.static_server import start_static_server  # noqa: E402
from tests.test_pwa_watch_tiers_ui import FAKE_TOKEN, _entry, _mock_worker  # noqa: E402

SRC = (ROOT / "docs/index.html").read_text()
# Radar blocks that are dates, settings or whole-market reads, not lists of stocks.
NOT_LISTS = {"coverage", "rules", "baskets", "names"}
BARS = {"d": ["2026-12-29", "2026-12-30"], "o": [1, 1], "h": [1, 1], "l": [1, 1], "v": [1, 1], "c": [1.0, 1.0]}


def _data(route):
    f = ROOT / "data" / unquote(urlparse(route.request.url).path.split("/data/")[-1])
    route.fulfill(path=str(f)) if f.is_file() else route.fulfill(status=404, body="")


@pytest.fixture(scope="module")
def app():
    srv = start_static_server(ROOT / "docs")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        _mock_worker(page, watchlist_rows=[])
        page.route("**/raw.githubusercontent.com/clarencelam2000/**", _data)
        page.route(re.compile(r"/bars\?t="), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"bars": BARS, "splits": []})))
        page.add_init_script(f"try {{ localStorage.setItem('fvt_intro_seen_v3','true'); localStorage.setItem('fv_pos_token','{FAKE_TOKEN}'); }} catch(e){{}}")
        page.goto(srv.url, wait_until="domcontentloaded")
        page.wait_for_function("() => window.__sigTest && window.SIGNALS")
        page.evaluate("() => window.__sigTest().loadSignals()")
        page.errors = errors
        yield page
        browser.close()
    srv.terminate()
    srv.wait()


def _signals(page):
    return page.evaluate("() => Object.fromEntries(Object.entries(SIGNALS).map(([k, S]) => [k, {...S, read: null}]))")


def test_every_edge_switch_and_nightly_list_belongs_to_a_signal(app):
    S = _signals(app)
    edges = [e for s in S.values() for e in s["edges"]]
    lists = [k for s in S.values() for k in s["lists"]]
    assert len(edges) == len(set(edges)) and len(lists) == len(set(lists)), "claimed twice"
    assert set(edges) == set(app.evaluate("() => window.__sigTest().edges()"))
    src = (ROOT / "scripts/edge_board.py").read_text()
    board = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, (ast.Assign, ast.AnnAssign))
                 and getattr(n.targets[0] if isinstance(n, ast.Assign) else n.target, "id", "") == "EDGES")
    assert {k.value for k in board.value.keys} <= set(edges), "edge_board.EDGES has an edge the app's SIGNALS doesn't"
    assert set(lists) == set(app.evaluate("() => Object.keys(window.__sigTest().SCREEN_TESTED)"))
    radar = json.loads((ROOT / "data/themes/radar_recent.json").read_text())
    blocks = {k for k, v in radar.items() if isinstance(v, dict) and k not in NOT_LISTS}
    assert len(blocks) >= 10
    claimed = {b for s in S.values() for b in s["blocks"]}
    assert blocks <= claimed, f"nightly lists no signal reads: {sorted(blocks - claimed)}"


def test_every_signal_can_be_found_read_and_acted_on(app):
    reading = {r["id"] for r in _reading()}
    for k, s in _signals(app).items():
        assert s["what"] and s["aka"] and s["icon"], k
        assert s["lists"] or s.get("noSwitch"), f"{k}: a scanner switch, or the reason it has none"
        assert s["role"] in ("entry", "mark", "group"), k
        assert s["study"] in reading, f"{k}: {s['study']} isn't on Lab → Reading"
        assert f"{{ id: '{s['guide']}'," in SRC, f"{k}: no Guide entry {s['guide']}"
        assert s["today"] is None or f'id="{s["today"]}"' in SRC, k


def _reading():
    d = json.loads((ROOT / "data/research/reading.json").read_text())
    out = []

    def walk(x):
        if isinstance(x, dict):
            if "id" in x:
                out.append(x)
            [walk(v) for v in x.values()]
        elif isinstance(x, list):
            [walk(v) for v in x]
    walk(d)
    return out


def test_on_tonights_real_data_each_listed_stock_shows_its_signal(app):
    bad = app.evaluate("""() => {
      const T = window.__sigTest(), by = T.tested().by, L = {}, E = {}, bad = [];
      Object.entries(SIGNALS).forEach(([id, S]) => { S.lists.forEach(k => { L[k] = id; }); S.edges.forEach(k => { E[k] = id; }); });
      Object.entries(by).forEach(([t, ks]) => Object.keys(ks).forEach(k => { const x = sigCtx(t), r = x && sigRead(L[k], x); if (r ? r.s === 'off' : x) bad.push(`${t}: switch ${k}, sheet says ${r ? r.now : 'nothing'}`); }));
      (T.state.edgeBoard.rows || []).forEach(q => { const x = sigCtx(q.t); if (!x || T.state.edgeBoard.date !== x.day) return; const r = sigRead(E[q.e], x); if (!r || r.s !== 'on') bad.push(`${q.t}: live edge ${q.e}, sheet says ${r ? r.now : 'nothing'}`); });
      return bad; }""")
    assert not bad, bad[:10]


def test_every_name_shown_as_on_has_a_price_or_says_none_is_waiting(app):
    bad = app.evaluate("""() => Object.keys(SIGNALS).flatMap(id => sigNames(id).on.filter(q => q.r.role === 'entry' && !q.r.go && !q.r.in && !q.r.past).map(q => `${id} ${q.t}`))""")
    assert not bad, bad[:10]


def test_app_copies_of_pipeline_rules_match():
    import edge_board
    boxes = json.loads(re.search(r"const STACK_EDGE_BOXES = (\[.*?\])", SRC).group(1).replace("'", '"'))
    assert [tuple(b.split("|")) for b in boxes] == list(edge_board.MAP_BOXES)
    assert int(re.search(r"const LH_FLAGS_MIN = (\d+)", SRC).group(1)) == edge_board.LHG_MIN
    g = re.search(r"half back with RS 70\+ made \+([\d.]+)R a trade.*?neither \+([\d.]+)R", SRC)
    assert re.search(r"const LH_WON_R = \[([\d., ]+)\]", SRC).group(1) == f"{g.group(1)}, {g.group(2)}"
    six, x20, low = re.search(r"const LAB6_TESTED = \{ six: ([\d.]+), x20: ([\d.]+), low: (-?[\d.]+)", SRC).groups()
    row = next(ln for ln in (ROOT / "knowledge/alpha-register.md").read_text().splitlines() if "CHECKS-DATED" in ln)
    assert f"6 of 6 +{six}R, +{x20}R without 2020" in row and f"4 or fewer {low.replace('-', '−')}R" in row


def test_weekly_read_counts_only_finished_weeks(app):
    got = app.evaluate("""() => {
      const d = [], c = []; let t = Date.UTC(2025, 0, 6);
      for (let w = 0; w < 40; w++) for (let i = 0; i < 5; i++) { d.push(new Date(t + (w * 7 + i) * 864e5).toISOString().slice(0, 10)); c.push(w < 38 ? 100 - w * 0.5 : 120); }
      const all = sigWeek({ d, c }), cut = sigWeek({ d: d.slice(0, -3), c: c.slice(0, -3) });
      return [all.over, cut.over, sigWeek({ d: d.slice(0, 50), c: c.slice(0, 50) })]; }""")
    assert got == [2, 1, None]


def test_sheet_opens_from_a_stock_and_an_edge_opens_by_name(app):
    app.click("#qs-btn")
    app.fill("#qs-input", "gap trade")
    app.wait_for_selector("#qs-results >> text=Gap trade")
    app.keyboard.press("Enter")
    app.wait_for_selector("#peek-body .sig-page[data-sig='gap']")
    links = app.eval_on_selector_all("#peek-body .sig-link", "e => e.map(x => x.dataset.kind)")
    assert links == ["today", "scan", "scan", "read", "guide"]
    t = app.evaluate("() => Object.keys(window.__sigTest().state.radarData.stack.names)[0]")
    app.evaluate("t => window.__stockSignals(t)", t)
    app.wait_for_selector("#peek-body .sig-card .sig-ranks")
    assert "undefined" not in app.inner_text("#peek-body") and "NaN" not in app.inner_text("#peek-body")
    app.click("#peek-body .sig-row, #peek-body [data-sig]")
    app.wait_for_selector("#peek-body .sig-page .sig-own")
    app.click(".sig-back")
    app.wait_for_selector("#peek-body .sig-card")
    app.click("#peek-close")
    app.wait_for_selector("#peek-overlay", state="hidden")


def test_todays_own_names_show_what_fires_and_nothing_without_a_list(app):
    assert app.inner_html("#today-mine") == ""
    t = app.evaluate("() => (sigNames('gap').on[0] || sigNames('early').on[0] || sigNames('pullback').on[0]).t")
    m = app.evaluate("([t, row]) => { window.__sigTest().state.watchlistData = [{ ...row, ticker: t }]; return mySignalRows(); }", [t, _entry(1, t, "focus")])
    assert m["total"] == 1 and m["rows"][0]["tag"] == "Focus" and m["rows"][0]["on"]
    app.evaluate("() => { window.__sigTest().state.watchlistData = []; }")
    assert not app.errors, app.errors


def test_a_screen_says_what_a_stock_misses(app):
    got = app.evaluate("""() => { const x = sigCtx('GKOS') || sigCtx(Object.keys(window.__sigTest().state.radarData.names)[0]);
      return [screenMisses(x.f, { ttMin: 0, rsMin: 1, lists: [], flags: [], tested: [], ext: {}, rr: {} }), screenMisses({ ...x.f, rs: 50 }, { ttMin: 0, rsMin: 90, lists: [], flags: [], tested: [], ext: {}, rr: {} })]; }""")
    assert got == [[], ["RS 50, needs 90"]]
