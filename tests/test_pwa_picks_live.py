"""
PICKS-LIVE (2026-12-29): Watchlist → Picks live, last night's picks against the worker's live /ext quotes.

Node: the pure rules (which state a stock is in, since when, its one line, the last-30-minutes strip).
Playwright: the live pane on a stubbed clock and quotes; a failed refetch keeps the last quotes; an open row
survives new quotes; the evening view; My list and Tested entries use the same quotes.
"""

import json
import shutil
import subprocess
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server
from tests.test_pwa_ext_hours import INDEX, ROOT

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (a, b) => { const i = s.indexOf(a); if (i < 0) throw new Error(a); const j = s.indexOf(b, i); if (j < 0) throw new Error(b); return s.slice(i, j); };
const src = grab('    function _mNum(', '\n    }\n') + '\n    }\n' + grab('    // ── PICKS-LIVE (', '    // ── PICKS-LIVE view ──')
  + ';({liveQuote, liveGapNames, liveFromScrape, livePathSince, liveState, livePhrase, liveJustNow, liveSpark, say: (d, lv) => livePhrase({d, lv, s: liveState(d, lv)})})';
const fns = eval(src);
const [fn, args] = JSON.parse(process.argv[2]);
const out = fns[fn](...args);
console.log(JSON.stringify(out === undefined ? null : out));
"""
START = 1798554600   # Tue 2026-12-29 09:30 ET
LV = {"trigger": 100, "stop": 95, "atr": 4, "refs": [{"k": "prior_low", "v": 95}, {"k": "ema21", "v": 97}]}


def _js(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _day(closes, open_=None, lows=None, highs=None, **kw):
    """A live day from 5-minute closes; each bar spans 0.1 either side unless given."""
    h = highs or [c + 0.1 for c in closes]
    lo = lows or [c - 0.1 for c in closes]
    return {"date": "2026-12-29", "phase": "live", "px": closes[-1], "open": open_ or closes[0], "high": max(h), "low": min(lo),
            "path": {"start": START, "h": h, "l": lo, "c": closes}, **kw}


def _at(bars):
    return START + bars * 300


@pytest.mark.parametrize("day, sec, status, since, said", [
    (_day([98, 99, 101, 102]), "over", "triggered", 2, "Over 100.00 since 9:40"),
    (_day([102, 103, 104]), "over", "gapped_through", None, "Opened over 100.00, held"),
    (_day([102, 99, 101, 102]), "over", "gapped_through", 2, "Opened over 100.00, dipped, over since 9:40"),
    (_day([98, 101, 99]), "failed", "failed_breakout", 2, "Went over 100.00, back under since 9:40"),
    (_day([102, 99, 98.5]), "failed", "failed_breakout", 1, "Opened over 100.00, back under since 9:35"),
    (_day([98, 99, 98], highs=[98.1, 100.5, 98.1]), "failed", "failed_breakout", 1, "Touched 100.00 at 9:35, back under"),
    (_day([98, 94, 96, 98]), "back", "reclaim", 2, "Undercut prior low 95.00, back over since 9:40"),
    (_day([98, 96, 98]), "back", "reclaim", 2, "Undercut 21EMA 97.00, back over since 9:40"),
    (_day([98, 94, 99, 101]), "over", "triggered", 3, "Over 100.00 since 9:45. Undercut prior low 95.00 first"),
    (_day([98, 94, 93]), "under", "invalidated", 1, "Under the low 95.00 since 9:35"),
    (_day([94, 93, 92]), "under", "invalidated", None, "Opened under the low 95.00"),
    (_day([98, 98.4, 98]), "inside", "setting_up", None, "0.5 ATR under 100.00"),
])
def test_where_the_price_is_and_since_when(day, sec, status, since, said):
    s = _js("liveState", day, LV)
    assert (s["sec"], s["status"], s["since"]) == (sec, status, None if since is None else _at(since))
    assert _js("say", day, LV) == said


def test_the_later_of_two_events_names_the_state():
    went_over_last = _day([94, 98, 101, 99])
    undercut_last = _day([98, 101, 94, 98])
    assert _js("liveState", went_over_last, LV)["sec"] == "failed"
    assert _js("liveState", undercut_last, LV)["sec"] == "back"


def test_a_touch_of_the_level_is_not_a_cross():
    assert _js("liveState", _day([98, 99, 98], highs=[98.1, 100.02, 98.1]), LV)["sec"] == "inside"     # under 0.01 ATR


def test_no_path_still_gives_the_state_without_a_time():
    s = _js("liveState", {**_day([98, 101]), "path": None}, LV)
    assert s["sec"] == "over" and s["since"] is None
    assert _js("say", {**_day([98, 101]), "path": None}, LV) == "Over 100.00"


def test_no_quote_or_no_level():
    assert _js("liveState", None, LV)["sec"] == "none"
    assert _js("liveState", _day([98]), {"trigger": None, "stop": None, "atr": None})["sec"] == "none"
    assert _js("say", None, LV) == "No price yet"


def test_quote_parts():
    reg = {"last": 101, "open": 99, "high": 102, "low": 98, "time": 5, "vol": 10, "or": [100, 98]}
    q = {"date": "2026-12-29", "session": "regular", "prevClose": 100, "reg": reg}
    live = _js("liveQuote", q)
    assert (live["phase"], live["px"], live["or"]) == ("live", 101, [100, 98]) and live["chg"] == pytest.approx(1)
    shut = _js("liveQuote", {**q, "session": "post", "regClose": 101.5, "post": {"last": 103, "chg": 1.5, "time": 9}})
    assert (shut["phase"], shut["px"], shut["ah"]["px"]) == ("closed", 101.5, 103)
    pre = _js("liveQuote", {"date": "2026-12-29", "session": "pre", "prevClose": 100, "pre": {"last": 104, "chg": 4, "time": 3}})
    assert (pre["phase"], pre["px"]) == ("pre", 104) and _js("say", pre, LV) == "Premarket 1.0 ATR over 100.00"
    quiet = _js("liveQuote", {"date": "2026-12-29", "session": "pre", "prevClose": 98, "pre": None})
    assert _js("say", quiet, LV) == "No premarket trades. High 100.00, 0.5 ATR away"
    assert _js("liveQuote", {"error": "bad_symbol"}) is None and _js("liveQuote", None) is None


def test_the_last_30_minutes_strip():
    def x(t, sec, since):
        return {"ticker": t, "d": {"phase": "live"}, "s": {"sec": sec, "since": since}}
    now = _at(20)
    items = [x("OLD", "over", now - 1801), x("A", "over", now - 600), x("B", "back", now - 60), x("LOW", "under", now - 60), x("GAP", "over", None)]
    assert [i["ticker"] for i in _js("liveJustNow", items, now)] == ["B", "A"]


def test_every_row_line_is_a_fact_not_advice():
    src = INDEX.read_text(encoding="utf-8")
    block = src[src.index("// ── PICKS-LIVE ("):src.index("async function loadAndRender(")].lower()
    for word in ("don't chase", "chase risk", "caution</", "ok to act", "wait for"):
        assert word not in block, word


def test_the_tested_numbers_match_the_study():
    src = INDEX.read_text(encoding="utf-8")
    res = json.loads((ROOT / "knowledge" / "live_labels" / "results.json").read_text())
    now, before = res["dated_pub"]["near50"]["gap"], res["dated_early"]["near50"]["gap"]
    side = lambda k: f"{k}: {{ r: {now[k]['R']:.2f}, x20: {now['ex2020'][k == 'far']:.2f}, r0: {before[k]['R']:.2f}, n: {now[k]['n']}, win: {now[k]['win'] * 100:.0f}, aw: {now[k]['aw']:.1f} }}"  # noqa: E731
    g = res["dated_pub"]["gap"]
    assert (f"GAP_TESTED = {{ atr: 2, over: {g['all']['R']:.2f}, n: {g['all']['n']}, inday: [{g['in_stopped']['R']:.2f}, {g['in_other']['R']:.2f}], max: 4, {side('near')}, {side('far')} }}") in src


def _gapx(t, ext, px, sec="next", open_=None, low=None, cat="top_rs", pre=False):
    return {"ticker": t, "cat": cat, "ext50": ext, "d": {"px": px, "open": open_, "low": low}, "s": {"sec": sec, "pre": pre}, "lv": {"trigger": 100, "stop": 95}}


def test_gap_names_the_evening_before():
    items = [_gapx("FAR", 2.1, 99), _gapx("AWAY", 1, 96), _gapx("NEAR", 2.0, 99), _gapx("PRE", 1, 104, "over", pre=True), _gapx("OLD", 1, 99, cat="focus"), _gapx("UNDER", -0.5, 99), _gapx("NOEXT", None, 99)]
    g = _js("liveGapNames", items, 2)
    assert [x["ticker"] for x in g["wait"]] == ["PRE", "NEAR", "AWAY"] and g["in"] == [] and g["not"] == 0


def test_gap_names_after_the_open():
    items = [_gapx("UP", 1, 105, "over", 101, 100.5), _gapx("STOPPED", 1, 103, "over", 101, 94.9), _gapx("BACK", 1, 98, "failed", 102, 97), _gapx("INS", 1, 99, "inside", 98, 97), _gapx("NONE", 1, 99, "none", 101, 97)]
    g = _js("liveGapNames", items, 2)
    assert [(e["x"]["ticker"], round(e["r"], 2)) for e in g["in"]] == [("UP", 0.67), ("BACK", -0.57), ("STOPPED", -1)] and g["not"] == 1


# ── Playwright ──────────────────────────────────────────────────────────────

def _clock(iso_ms):
    return ("(() => { const D = Date, off = %d - D.now(); class FD extends D { constructor(...a) { if (a.length) super(...a); else super(D.now() + off); }"
            " static now() { return D.now() + off; } } window.Date = FD; })();" % iso_ms)


HEAD = "date,list_category,Ticker,High,Low,Price,Change,ATR,SMA20,SMA50,SMA200,Avg Volume,52W High,Company\n"


def _picks(date="2026-12-28"):
    return HEAD + "".join(f"{date},top_rs,{t},100,95,98,1.0%,4,1.00%,5.00%,10.00%,5000000,-9.00%,{t} Inc\n" for t in ("OVR", "GAP", "BCK", "FLD", "INS", "LOW"))


DAYS = {"OVR": [98, 99, 101, 102], "GAP": [102, 103, 104, 105], "BCK": [98, 94, 96, 98], "FLD": [98, 101, 99, 98], "INS": [98, 98, 98, 98], "LOW": [94, 93, 92, 92], "SPY": [600, 601, 602, 603], "QQQ": [500] * 4}


def _quotes(url, session="regular", days=None):
    out = {}
    for t in parse_qs(urlparse(url).query)["t"][0].split(","):
        c = (days or DAYS).get(t)
        if not c:
            continue
        d = _day(c)
        out[t] = {"date": "2026-12-29", "session": session, "prevClose": 600 if t == "SPY" else c[0], "regClose": c[-1] if session == "post" else None, "pre": None,
                  "post": {"last": c[-1] + 1, "chg": 1.0, "time": _at(90)} if session == "post" else None,
                  "reg": {"last": c[-1], "open": c[0], "high": d["high"], "low": d["low"], "time": _at(4), "vol": 1000, "chg": 0.5, "or": [d["high"], d["low"]], "path": d["path"]}}
    return json.dumps({"quotes": out})


class _App:
    def __init__(self, p, picks=None, now=START + 1200, session="regular", board=None, edit=None, checks=None):
        self.server = start_static_server(ROOT / "docs")
        self.fail, self.days, self.calls, self.errors, self.session, self.edit = False, None, [], [], session, edit
        self.b = p.chromium.launch(headless=True)
        page = self.page = self.b.new_page(viewport={"width": 390, "height": 844})
        papa = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
        page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
        page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papa, content_type="application/javascript"))
        page.route(lambda u: "workers.dev" in u, self._worker)
        page.route("**/picks_latest.csv*", lambda r: r.fulfill(body=picks or _picks(), content_type="text/plain"))
        for f in ("snapshots", "deltas"):
            page.route(f"**/{f}.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
        if board:
            page.route("**/edge_board.json*", lambda r: r.fulfill(body=json.dumps(board), content_type="application/json"))
        if checks:
            page.route("**/gap_checks.json*", lambda r: r.fulfill(body=json.dumps(checks), content_type="application/json"))
        page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
        page.add_init_script(_clock(now * 1000))
        page.goto(f"http://localhost:{self.server.port}/", wait_until="domcontentloaded")
        wait_app_ready(page)
        page.click("[data-tab='morning']")

    def _worker(self, route):
        u = route.request.url
        if "/ext?" not in u or self.fail:
            return route.fulfill(status=404, body="")
        self.calls.append(u)
        body = json.loads(_quotes(u, self.session, self.days))
        if self.edit:
            self.edit(body["quotes"])
        route.fulfill(body=json.dumps(body), content_type="application/json", headers={"Access-Control-Allow-Origin": "*"})

    def picks(self, text):
        self.page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        self.page.wait_for_function("t => document.getElementById('morning-list').innerText.includes(t)", arg=text)

    def close(self):
        self.b.close()
        self.server.terminate()


def _secs(page):
    return page.eval_on_selector_all(".lv-sec", "e => e.map(x => [x.id.slice(7), [...x.querySelectorAll('.lv-sum')].map(b => b.dataset.t)])")


def test_the_live_pane():
    with sync_playwright() as p:
        a = _App(p)
        try:
            a.picks("Over 100.00 since 9:40")
            page = a.page
            assert _secs(page) == [["over", ["GAP", "OVR"]], ["back", ["BCK"]], ["failed", ["FLD"]], ["inside", ["INS"]], ["under", []]]
            head = page.inner_text("#live-head")
            assert "Live" in head and "9:50 AM" in head and "SPY +0.5%" in head
            assert all("path=1" in u for u in a.calls)
            assert set(page.eval_on_selector_all(".lv-just", "e => e.map(x => x.dataset.t)")) == {"OVR", "BCK", "FLD"}
            assert page.evaluate("document.documentElement.scrollWidth") <= 390
            assert min(page.eval_on_selector_all(".lv-sum", "e => e.map(x => x.offsetHeight)")) >= 44
            page.click("#lv-GAP .lv-sum")
            page.wait_for_selector("#lv-GAP .lv-tested", state="attached")
            assert "1.2 ATR above its 50-day" in page.inner_text("#lv-GAP .lv-tested")
            assert page.eval_on_selector_all(".lv-gap", "e => e.map(x => x.dataset.t)") == ["GAP"] and "1 of 6" in page.inner_text("#live-gap")
            assert "+0.22R" in page.inner_text("#lv-GAP .lv-tested")
            page.click("#lv-OVR .lv-sum")
            assert page.locator(".lv-detail").count() == 1 and page.locator(".lv-tested").count() == 0     # one open at a time
            assert a.errors == []
        finally:
            a.close()


def test_new_quotes_move_the_numbers_under_an_open_row_and_a_failed_read_keeps_them():
    with sync_playwright() as p:
        a = _App(p)
        try:
            a.picks("Over 100.00 since 9:40")
            page = a.page
            page.click("#lv-INS .lv-sum")
            page.evaluate("ws4ToggleTicket('INS')")
            page.fill("#ws4-price-INS", "98.50")
            a.days = {**DAYS, "INS": [98, 98, 98, 99.5]}
            step = "(() => { const D = Date; class F extends D { constructor(...a) { if (a.length) super(...a); else super(F.now()); } static now() { return D.now() + 240000; } } window.Date = F; })()"
            page.evaluate(step)
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            page.wait_for_function("() => document.querySelector('#lv-INS .lv-sum').innerText.includes('99.50')", timeout=70000)
            assert page.input_value("#ws4-price-INS") == "98.50"          # what was typed stays
            a.fail = True
            page.evaluate(step)
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            page.wait_for_timeout(1500)
            assert "99.50" in page.inner_text("#lv-INS .lv-sum")
            assert a.errors == []
        finally:
            a.close()


def test_the_evening_list_shows_the_next_session():
    with sync_playwright() as p:
        a = _App(p, picks=_picks("2026-12-29"), now=START + 9 * 3600, session="post")
        try:
            a.picks("after hours")
            page = a.page
            assert [s[0] for s in _secs(page)] == ["next"]
            assert "For Wed, Dec 30" in page.inner_text("#live-head")
            assert "Over the high 100.00 after hours" in page.inner_text("#lv-OVR")
            gap = page.inner_text("#live-gap")
            assert "If it opens over its high" in gap and "over 100.00 now" in gap and "stop 95.00" in gap and page.locator(".lv-gap").count() == 6
            page.click("#lv-OVR .lv-sum")
            assert "I took it" not in page.inner_text("#lv-OVR")
            assert a.errors == []
        finally:
            a.close()


def _checks(date):
    k = lambda *v, ext=1.2, etf="SMH", x=2.0: {"n": sum(v), "k": list(v), "ext": ext, "etf": etf, "r": .7, "x": x}  # noqa: E731
    return {"schema": 1, "date": date, "qqq": {"date": date, "below": 11.2, "worst": 19.9, "zone": True, "out": True, "on_sessions": 8, "last_on": None},
            "names": {"GAP": k(1, 1, 1), "OVR": k(1, 0, 1, ext=3.1), "INS": k(1, 0, 0, ext=2.5, x=9.4), "LOW": k(1, 1, 1, etf=None, x=None)}}


def test_the_strip_groups_names_by_the_three_checks():
    with sync_playwright() as p:
        a = _App(p, picks=_picks("2026-12-29"), now=START + 9 * 3600, session="post", checks=_checks("2026-12-29"))
        try:
            a.picks("after hours")
            page = a.page
            page.wait_for_selector(".gap-step")
            assert page.eval_on_selector_all(".gap-step", "e => e.map(x => [x.dataset.n, [...x.querySelectorAll('.lv-gap')].map(b => b.dataset.t).sort()])") == [["3", ["GAP", "LOW"]], ["2", ["OVR"]], ["1", []]]
            gap = page.inner_text("#live-gap")
            assert "Nasdaq 11.2% below its high" in gap and "+0.67R" in gap and "+0.56R" in gap and "INS" in gap and "BCK" not in gap and "NaN" not in gap
            page.locator(".lv-gap[data-t=OVR]").click()
            t = page.inner_text("#lv-OVR .lv-tested")
            assert "2 of 3 checks" in t and "✗ 3.1 ATR above its 50-day" in t and "SMH, the ETF it moves with most, 2.0% above" in t and "in 2002–07" in t
            assert page.evaluate("document.documentElement.scrollWidth") <= 390
            assert a.errors == []
        finally:
            a.close()


def test_the_strip_puts_calm_stocks_first_when_it_knows_their_atr():
    checks = _checks("2026-12-29")
    for t, a in (("GAP", 6.1), ("OVR", 3.2), ("INS", 5.0), ("LOW", 3.9)):
        checks["names"][t]["a"] = a
    with sync_playwright() as p:
        a = _App(p, picks=_picks("2026-12-29"), now=START + 9 * 3600, session="post", checks=checks)
        try:
            a.picks("after hours")
            page = a.page
            page.wait_for_selector(".gap-step")
            assert page.eval_on_selector_all(".gap-step", "e => e.map(x => [x.dataset.n, [...x.querySelectorAll('.lv-gap')].map(b => b.dataset.t)])") == [["calm", ["LOW", "OVR"]], ["big", ["GAP"]], ["1", []]]
            gap = page.inner_text("#live-gap")
            assert "+0.99R" in gap and "+0.52R" in gap and "calm = moves 4% a day or less" in gap and "NaN" not in gap
            page.locator(".lv-gap[data-t=GAP]").click()
            assert "· Not calm: moves 6.1% a day" in page.inner_text("#lv-GAP .lv-tested")
            assert page.evaluate("document.documentElement.scrollWidth") <= 390 and a.errors == []
        finally:
            a.close()


def test_the_strip_during_the_day_and_with_checks_from_another_evening():
    with sync_playwright() as p:
        for date, steps in (("2026-12-28", [["3", ["GAP"]]]), ("2026-12-24", [])):
            a = _App(p, checks=_checks(date))
            try:
                a.picks("Over 100.00 since 9:40")
                page = a.page
                page.wait_for_selector("#live-gap")
                if steps:
                    page.wait_for_selector(".gap-step")
                assert page.eval_on_selector_all(".gap-step", "e => e.map(x => [x.dataset.n, [...x.querySelectorAll('.lv-gap')].map(b => b.dataset.t)])") == steps
                assert ("1 of 4" if steps else "near the 50-day") in page.inner_text("#live-gap")
                assert a.errors == []
            finally:
                a.close()


WATCH = {"id": 1, "ticker": "OVR", "level_type": None, "level_value": None, "sessions_remaining": 7, "status": "active", "tier": "focus",
         "prior_high": 100, "prior_low": 95, "atr": 4, "sma20": None, "sma50": None}


def test_my_list_reads_the_live_price():
    with sync_playwright() as p:
        a = _App(p)
        try:
            page = a.page
            page.route("**/watchlist", lambda r: r.fulfill(body=json.dumps({"watchlist": [WATCH]}), content_type="application/json"))
            page.route("**/positions**", lambda r: r.fulfill(body='{"positions": []}', content_type="application/json"))
            page.evaluate("localStorage.setItem('fv_pos_token', 'fake')")
            page.reload(wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='morning']")
            page.wait_for_selector(".watch-row[data-ticker=OVR] .watch-live")
            assert page.inner_text(".watch-row[data-ticker=OVR] .watch-live") == "Over 100.00 since 9:40"
            assert a.errors == []
        finally:
            a.close()


def test_tested_entries_read_the_live_price():
    board = json.loads((ROOT / "data/themes/edge_board.json").read_text())
    board["date"], board["rows"] = "2026-12-28", [{"t": "OVR", "e": "em", "tag": "6", "d": "2026-12-28", "c": 98, "st": "wait", "lv": 100.0, "left": 19, "gap": 0.2}]
    with sync_playwright() as p:
        a = _App(p, board=board)
        try:
            page = a.page
            page.click("#morning-subtab-btn-tested")
            page.wait_for_function("() => { const e = document.querySelector('.mt-head'); return e && e.innerText.includes('Live 9:50 AM'); }")
            assert "went over it, now $102.00" in page.inner_text(".mt-row[data-sym=OVR]")
            assert a.errors == []
        finally:
            a.close()


STEP = "(() => { const D = Date; class F extends D { constructor(...a) { if (a.length) super(...a); else super(F.now()); } static now() { return D.now() + %d; } } window.Date = F; })()"


def _new_quotes(page, ms=240000):
    page.evaluate(STEP % ms)
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")


def test_editing_the_risk_never_freezes_the_price_or_the_low():
    with sync_playwright() as p:
        a = _App(p)
        try:
            page = a.page
            page.evaluate("localStorage.setItem('fv_pos_token', 'fake')")
            a.picks("Over 100.00 since 9:40")
            page.click("#lv-OVR .lv-sum")
            page.evaluate("ws4ToggleTicket('OVR')")
            page.fill("#ws4-riskdollar-OVR", "600")
            page.evaluate("ws4SetStopBasis('OVR', 'today_low')")
            a.days = {**DAYS, "OVR": [98, 96, 101, 108]}
            _new_quotes(page)
            page.wait_for_function("() => document.getElementById('ws4-price-OVR').value === '108.00'", timeout=70000)
            assert page.input_value("#ws4-low-OVR") == "95.90" and page.input_value("#ws4-riskdollar-OVR") == "600"
            page.evaluate("ws5TakeIt('OVR')")
            assert "Log OVR: entry $108.00 · stop $95.90" in page.inner_text("#lv-OVR") and "49 sh" in page.inner_text("#lv-OVR")
            assert a.errors == []
        finally:
            a.close()


def test_yesterdays_kept_quotes_are_never_live():
    with sync_playwright() as p:
        a = _App(p)
        try:
            a.picks("Over 100.00 since 9:40")
            page = a.page
            page.click("#lv-OVR .lv-sum")
            assert "I took it" in page.inner_text("#lv-OVR")
            a.fail = True
            page.evaluate(STEP % 86400000)
            page.evaluate("__setMorningSort('az')")
            head = page.inner_text("#live-head")
            assert "Live" not in head and "Tue, Dec 29, 9:50 AM ET prices" in head
            assert "I took it" not in page.inner_text("#lv-OVR")
        finally:
            a.close()


def test_a_split_overnight_is_not_compared():
    def split(q):
        if "INS" in q:
            q["INS"]["prevClose"] = 24.5
            q["INS"]["reg"].update(last=25, open=24.6, high=25.2, low=24.4, path=None)
    with sync_playwright() as p:
        a = _App(p, edit=split)
        try:
            a.picks("Over 100.00 since 9:40")
            page = a.page
            assert ["inside", ["INS"]] not in _secs(page)
            page.click("#lv-sec-none button")
            page.click("#lv-INS .lv-sum")
            text = page.inner_text("#lv-INS")
            assert "changed scale" in text and "I took it" not in text and "Ticket" not in text
        finally:
            a.close()


def test_quotes_count_when_spy_and_qqq_do_not_load():
    def drop(q):
        for t in ("SPY", "QQQ"):
            if t in q:
                q[t] = {"error": "upstream_unavailable"}
    with sync_playwright() as p:
        a = _App(p, edit=drop)
        try:
            a.picks("Over 100.00 since 9:40")
            assert "Live 9:50 AM" in a.page.inner_text("#live-head")
        finally:
            a.close()


def test_my_list_vs_spy_uses_the_spy_of_the_same_moment():
    bench = {"date": "2026-12-29", "collected_at": "2026-12-29T14:05:00Z", "tickers": {"SPY": {"change": -1.5}}}
    csv = ("date,session,collected_at,ticker,group,list_category,trigger,stop,atr,price,open,high,low,change,status,atr_from_lod\n"
           "2026-12-29,morning,2026-12-29T14:05:00Z,OVR,X,watchlist,100,95,4,99,98,99,98,1.0,setting_up,0.2\n")
    with sync_playwright() as p:
        a = _App(p)
        try:
            page = a.page
            page.route("**/watchlist", lambda r: r.fulfill(body=json.dumps({"watchlist": [WATCH]}), content_type="application/json"))
            page.route("**/positions**", lambda r: r.fulfill(body='{"positions": []}', content_type="application/json"))
            page.route("**/morning_bench.json*", lambda r: r.fulfill(body=json.dumps(bench), content_type="application/json"))
            page.route("**/sessions/morning_latest.csv*", lambda r: r.fulfill(body=csv, content_type="text/plain"))
            page.evaluate("localStorage.setItem('fv_pos_token', 'fake')")
            page.reload(wait_until="domcontentloaded")
            wait_app_ready(page)
            page.click("[data-tab='morning']")
            page.wait_for_selector(".watch-row[data-ticker=OVR] .watch-live")
            page.wait_for_function("() => { const e = document.querySelector('#watchlist-section .vs-spy-today'); return e && e.textContent.includes('SPY +0.5%'); }")
        finally:
            a.close()
