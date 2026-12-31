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

import signals_night  # noqa: E402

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
        page.errors, page.url_root = errors, srv.url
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
      const NEAR_LISTS = ['armed', 'rested', 'ind1'], T = window.__sigTest(), by = T.tested().by, L = {}, E = {}, bad = [];
      Object.entries(SIGNALS).forEach(([id, S]) => { S.lists.forEach(k => { L[k] = id; }); S.edges.forEach(k => { E[k] = id; }); });
      Object.entries(by).forEach(([t, ks]) => Object.keys(ks).forEach(k => { const x = sigCtx(t), r = x && sigRead(L[k], x); if (!r || r.s === 'off' || (r.s === 'near' && !NEAR_LISTS.includes(k))) bad.push(`${t}: switch ${k}, sheet says ${r ? r.now : 'nothing'}`); }));
      (T.state.edgeBoard.rows || []).forEach(q => { const x = sigCtx(q.t); if (!x || T.state.edgeBoard.date !== x.day) return; const r = sigRead(E[q.e], x); if (!r || r.s !== 'on') bad.push(`${q.t}: live edge ${q.e}, sheet says ${r ? r.now : 'nothing'}`); });
      return bad; }""")
    assert not bad, bad[:10]


def test_an_entry_still_to_come_shows_its_price_and_a_past_one_isnt_counted_as_on(app):
    # The board file itself says which entries are still waiting: a missing price can't hide behind "past".
    bad = app.evaluate("""() => {
      const T = window.__sigTest(), E = {}, bad = [];
      Object.entries(SIGNALS).forEach(([id, S]) => S.edges.forEach(k => { E[k] = id; }));
      T.state.edgeBoard.rows.filter(q => q.st === 'wait' && q.e !== 'gs').forEach(q => { const x = sigCtx(q.t); if (!x || T.state.edgeBoard.date !== x.day) return; const r = sigRead(E[q.e], x); if (!r || r.past || !/[0-9]/.test(r.go || '')) bad.push(`${q.e} ${q.t}: ${r && r.go}`); });
      Object.keys(SIGNALS).filter(id => SIGNALS[id].role === 'entry').forEach(id => sigNames(id).on.forEach(q => { if (!q.r.go && !q.r.in) bad.push(`${id} ${q.t} counted as on with nothing to enter`); }));
      return bad; }""")
    assert not bad, bad[:10]


def test_first_hold_is_a_tested_entry_at_rs_90_only(app):
    got = app.evaluate("""() => {
      const T = window.__sigTest(), d = T.state.radarData, day = d.dates[d.dates.length - 1];
      return [95, 60].map(rs => { const r = SIGNALS.broke50.read({ k: 'ZZZ', f: { rs, c: 50 }, block: () => ({ date: day, rules: { held: 3, rs: 60 }, broke: {}, turn: { s50: { up: { ZZZ: 0 } } } }) }); return [r.role || 'entry', !!r.res]; }).concat([sigNames('broke50').fact.some(q => q.r.res)]); }""")
    assert got == [["entry", True], ["mark", False], False]


def test_an_old_sales_grower_list_shows_no_price(app):
    got = app.evaluate("""() => {
      const T = window.__sigTest(), g = T.state.growthList, t = g.items.find(r => r.k === 'lead' && sigCtx(r.t)).t, was = sigRead('sales', sigCtx(t)).s;
      T.state.growthList = { ...g, date: '2020-01-02' };
      const now = [sigRead('sales', sigCtx(t)), sigRead('shares', sigCtx(t))];
      T.state.growthList = g;
      return [was, ...now]; }""")
    assert got == ["on", None, None]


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
    got = app.evaluate("() => screenMisses({ mc: 16200, dv: 1 }, { rr: { mc: { min: 50, max: null } }, ext: {}, lists: [], flags: [], tested: [] })")
    assert len(got) == 1 and "16.2" in got[0] and "needs 50" in got[0]


# ── The live card inside What's New and the intro (WN_DEMOS.everything, 2026-12-31) ──
BIG = {"current": "2030.01.02", "releases": [
    {"version": "2030.01.02", "date": "2030-01-02", "title": "Big", "tag": "feature", "big": True, "why": "w", "demo": "everything", "notes": ["Lookup: a", "App: c"]},
    {"version": "2030.01.01", "date": "2030-01-01", "title": "Two", "tag": "fix", "notes": ["Lookup: b"]}]}


def _visit(app, seen, first_load=_data):
    """A new visitor's page: their own storage, the real data files, and BIG as the release list."""
    page = app.context.browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block").new_page()
    page.set_default_timeout(15000)
    page.route(re.compile(r"^https?://(?!localhost|127)"), lambda r: r.abort())
    page.route("**/raw.githubusercontent.com/clarencelam2000/**", _data)
    page.route("**/radar_recent.json*", first_load)
    page.route("**/releases.json", lambda r: r.fulfill(body=json.dumps(BIG), content_type="application/json"))
    page.add_init_script(f"if (location.protocol !== 'about:') Object.entries({json.dumps(seen)}).forEach(([k, v]) => localStorage.setItem(k, v))")
    page.goto(app.url_root, wait_until="domcontentloaded")
    return page


def test_a_big_update_opens_catch_me_up_with_the_live_card(app):
    # They saw the entry when it held one bullet: the slide still tells all of it.
    h = 5381
    for ch in "Lookup: a":
        h = (h * 33 ^ ord(ch)) & 0xFFFFFFFF
    old = ""
    while h:
        h, d = divmod(h, 36)
        old = "0123456789abcdefghijklmnopqrstuvwxyz"[d] + old
    page = _visit(app, {"fvt_intro_seen_v3": "true", "fvt_seen_release_v1": "2029.01.01", "fvt_seen_notes_v1": json.dumps([old])})
    page.locator("#update-banner-see", has_text="Show me").click()
    story = page.locator("#wn-story")
    assert story.locator("ul li").count() == 2
    story.locator("[data-st=try]").click()
    story.locator(".wn-try .sig-card").wait_for()
    # An edge lists the stocks its own page does; tapping one shows that stock, and none of it turns the slide.
    story.locator("[data-try-edge=gap]").click()
    want = app.evaluate("() => { const n = sigNames('gap'); return (n.on.length ? n.on : n.near).slice(0, 8).map(q => q.t); }")
    assert story.locator(".wn-try-names [data-try]").all_inner_texts() == want
    if want:
        story.locator(".wn-try-names [data-try]").first.click()
        assert story.locator(".sig-card").get_attribute("data-sym") == want[0]
    # Typed text is shown as text.
    story.locator(".wn-try-in").fill("<b>x")
    story.locator(".wn-try-in").press("Enter")
    assert "<B>X" in story.locator(".wn-try-card").inner_text()
    story.locator(".wn-try-in").press("ArrowRight")
    assert "1 of 2" in story.inner_text()
    # A row on the card opens its own page, with What's New out of the way.
    story.locator(".wn-try-in").fill(next(iter(json.loads((ROOT / "data/themes/radar_recent.json").read_text())["names"])))
    story.locator(".wn-try-in").press("Enter")
    story.locator("[data-fold=off] summary").click()
    story.locator("[data-fold=off] [data-sig]").first.click()
    page.wait_for_selector("#peek-overlay:not(.hidden)")
    assert story.count() == 0
    page.wait_for_selector("#hub-overlay.hidden", state="attached")   # by class: the stylesheet is blocked here
    page.context.close()


def test_the_intro_has_the_live_card_and_a_failed_load_can_be_retried(app):
    down = [True]
    page = _visit(app, {}, lambda r: r.abort() if down[0] else _data(r))
    btn = page.locator("#intro-slides button", has_text="Try it on a stock")
    btn.click()
    page.locator("#intro-slides .wn-demo", has_text="load the lists").wait_for()
    down[0] = False
    btn.click()
    page.locator("#intro-slides .wn-try .sig-card").wait_for()
    page.context.close()


def test_close_stocks_carry_their_odds_likeliest_first(app):
    """CLOSE-NAMES (2026-12-31): how often a stock this close turned on, on the edge's page and the stock's sheet."""
    got = app.evaluate("() => Object.keys(SIGNALS).map(id => [id, sigNames(id).near.map(q => [q.t, q.r.odds ? q.r.odds.p : 0, q.r.odds ? q.r.odds.text : ''])])")
    seen = 0
    for sid, near in got:
        assert [p for _, p, _ in near] == sorted((p for _, p, _ in near), reverse=True), sid
        for t, p, text in near[:3]:
            if p:
                seen += 1
                assert text in app.evaluate("([t, id]) => stockSignalsHtml(t, true)", [t, sid]), (sid, t)
                assert text in app.evaluate("([t, id]) => signalPageHtml(id, t)", [t, sid]), (sid, t)
    assert seen, "no close stock with odds on tonight's real lists"
    assert app.evaluate("() => [sigOdds(['ema', 0.1]).text, sigOdds(['ma200', 8]).text, sigOdds(['ma200', 30]), sigOdds(null)]") == [
        "About 72 in 100 stocks this near turned on within 5 sessions", "About 4 in 100 stocks this near turned on within 5 sessions", None, None]


def test_today_says_what_a_stock_already_on_an_edge_is_also_close_to(app):
    odds = {"p": 45, "text": "About 45 in 100 stocks this near turned on within 5 sessions"}
    html = app.evaluate("""o => { const on = { S: SIGNALS.gap, go: 'opens over $1' }, near = { S: SIGNALS.box, now: 'x', odds: o };
      return [[on], []].map(a => mySignalsHtml({ total: 1, rows: [{ k: 'AAA', tag: 'held', on: a, near: [near] }] }, '2026-12-30')); }""", odds)
    assert "Also close: RS Top 30, best boxes, 45 in 100" in html[0] and odds["text"] not in html[0]
    assert odds["text"] in html[1] and "Also close" not in html[1]


# ── SIGNAL-NEAR-ALERT: what turned on tonight ──
def test_new_names_come_first_and_are_marked_only_from_tonights_file(app):
    got = app.evaluate("""([a, b]) => { const s = window.__sigTest().state, keep = s.signalsNight, day = s.radarData.dates.at(-1);
      const on = sigNames('pullback').on.filter(x => !x.r.in).map(x => x.t), t = on.at(-1), run = () => { const m = mySignalRows(); return [m.rows.map(r => r.k), mySignalsHtml(m, day)]; };
      s.watchlistData = [{ ...a, ticker: on[0] }, { ...b, ticker: t }];
      s.signalsNight = { date: day, new: { pullback: { [t]: null } } }; const now = run(), page = sigNames('pullback').on[0].t, html = signalPageHtml('pullback');
      s.signalsNight = { date: '2020-01-02', new: { pullback: { [t]: null } } }; const old = run();
      s.signalsNight = false; const none = run();
      s.signalsNight = keep; s.watchlistData = []; return { t, now, old, none, page, html }; }""", [_entry(1, "X", "focus"), _entry(2, "Y", "focus")])
    assert got["now"][0][0] == got["t"] == got["page"]
    assert got["now"][1].count('class="sig-new') == 1 and "1 new tonight" in got["now"][1] and got["html"].count('class="sig-new') == 1
    assert "sig-new" not in got["old"][1] + got["none"][1]


def test_the_bell_says_whether_this_phone_gets_the_push(app):
    on, off, unknown = app.evaluate("() => [true, false, null].map(mySignalsBellHtml)")
    assert "gets a push" in on and "<button" not in on
    assert "Turn on" in off and "__watchAlertsOn" in off
    assert "push" not in unknown and "min-h" in unknown


def test_the_nightly_file_reads_every_edge_with_an_entry(app):
    f = json.loads((ROOT / "data/themes/signals_night.json").read_text())
    entry = {k for k, s in _signals(app).items() if s["role"] == "entry"}
    assert set(f["edges"]) == entry and set(f["read"]) <= entry


def test_refresh_asks_for_the_new_names_again():
    i = SRC.index("window.__refresh = ")
    assert "state.signalsNight = null" in SRC[i:i + 6000]


def test_without_tonights_live_edges_list_nothing_is_lost(tmp_path):
    """edge_board.py can fail alone. Its edges must be left out that evening, not filed as past their entry (which hid them for 5 sessions)."""
    (tmp_path / "data").mkdir()
    for d in (ROOT / "data").iterdir():
        if d.name != "themes":
            (tmp_path / "data" / d.name).symlink_to(d)
    (tmp_path / "data/themes").mkdir()
    for f in (ROOT / "data/themes").iterdir():
        if f.name != "edge_board.json":
            (tmp_path / "data/themes" / f.name).symlink_to(f)
    b = json.loads((ROOT / "data/themes/edge_board.json").read_text())
    (tmp_path / "data/themes/edge_board.json").write_text(json.dumps({**b, "date": "2020-01-02"}))
    out = signals_night.read_app(tmp_path)
    assert set(out["built"]) <= {"sales"} and set(out["on"]) | set(out["past"]) <= {"sales"}
