"""LAB-LIVE in a browser: an opened finding shows who meets it now and its past trades; a trade opens on its own
chart; a cutoff change recounts; practice hides the stock until it's done; no trade files = the plain Lab."""
import datetime as dt
import json
import re
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server
from tests.test_pwa_lab_tab import _page
from tests.test_pwa_lookup_setup import _set_clock

ROOT = Path(__file__).resolve().parent.parent


def _weekdays(d, n):
    out = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


DAYS = _weekdays(date(2023, 1, 2), 400)
CUT = 380
FACTS = {"rk1": 3, "rk0": 3, "rs": 99, "dv": 300, "adr": 5, "e21": 1, "pk": 3, "tch": 1, "clus": 1, "days": 3, "tts": 9,
         "brt": 2, "m40": 4, "leg": 2, "rest": 1, "spk": 0.3, "vdu": 0.9, "h52": -3, "mkt": 0, "q200": 1, "twin": 0, "br50": 55,
         "gap": 0, "gpt": 0, "pts": 6, "tb": 3, "chg": 1, "su": 1, "stp": 2, "sta": 0.4, "r21": 1, "hold21": 5, "why21": 1, "rq": 0.5, "holdq": 4, "whyq": 1, "best": 6, "mv": 3}


def _file(rows, dates, **extra):
    keys = ["j", "r", "why", "hold", *FACTS]
    cols = {k: [{**FACTS, **r}[k] for r in rows] for k in keys}
    syms = sorted({r["s"] for r in rows})
    cols["sym"] = [syms.index(r["s"]) for r in rows]
    return {"schema": 1, "n": len(rows), "syms": syms, "inds": ["Semis"] * len(syms), "dates": dates, "cols": cols, **extra}


HIST = _file([{"s": "WIN", "j": 300, "r": 5.0, "why": 1, "hold": 20}, {"s": "LOSE", "j": 310, "r": -1.1, "why": 0, "hold": 2, "rs": 98},
              {"s": "SLOW", "j": 320, "r": -0.4, "why": 1, "hold": 6, "rs": 98}], DAYS, cut=DAYS[CUT])
NOW_ROW = {k: FACTS[k] for k in ("rk1", "rk0", "rs", "dv", "adr", "e21", "pk", "tch", "clus", "days", "tts", "m40", "leg", "rest", "spk", "vdu", "h52")}
LIVE = _file([{"s": "OPEN", "j": 15, "r": 0.8, "why": 3, "hold": 4}], DAYS[CUT:], cut=DAYS[CUT], now={
    "date": DAYS[-1], "ranked": 1, "mkt": {"mkt": 0, "q200": 1, "twin": 0, "br50": 55, "brt": 2},
    "rows": [{"sym": "NOWX", "ind": "Semis", "up": 1, "c": 100, "atr": 4, "pl": 98, "l9": 97, "l10": 96, "l21": 92, "l50": 80, "gz": None, **NOW_ROW}]})
PDH = _file([{"s": "WIN", "j": 200 + 5 * k, "r": 2.0, "why": 1, "hold": 9} for k in range(3)], DAYS, cut=DAYS[CUT])
PDH_LIVE = _file([{"s": "OPEN", "j": 15, "r": 0.1, "why": 3, "hold": 4}], DAYS[CUT:], cut=DAYS[CUT])
LAB = {"schema": 2, "updated": "2026-12-22", "title": "Lab", "intro": ["How it was done"], "sections": [
    {"id": "a", "title": "Finding A", "added": "2026-12-17", "paras": ["The write-up"],
     "examples": [{"ticker": "WIN", "date": DAYS[300], "r": "+5R", "note": "ran"}],
     "trades": {"name": "A", "where": [["rk1", "<=", 30], ["rs", ">=", 98]], "one": True, "said": "3 trades, +1.17R", "tune": [],
                "pdh": {"where": [["rk1", "<=", 30]], "said": "", "note": "Not in the study."}, "rows": [{"where": [["rs", ">=", 99]]}, None]},
     "table": {"cols": ["Rule", "R"], "rows": [["RS 99", "+5"], ["Other", "0"]]}},
    {"title": "No trades here", "paras": ["Para two"]}]}


def _bars(sym):
    c = [50 + i * 0.1 for i in range(len(DAYS))]
    return {"d": DAYS, "o": c, "h": [x + 1 for x in c], "l": [x - 1 for x in c], "c": [x + 0.3 for x in c], "v": [1e6] * len(c)}


def _json_route(body):
    return lambda r: r.fulfill(body=body, content_type="application/json")


def _open(p, port, files=True):
    b, page, errors = _page(p, port, lambda r: r.fulfill(body=json.dumps(LAB), content_type="application/json"))
    if files:
        for name, obj in (("lab_trades", HIST), ("lab_live", LIVE)):
            body = json.dumps(obj)
            page.route(f"**/raw.githubusercontent.com/**/research/{name}.json*", _json_route(body))
    asked = []

    def bars(r):
        q = dict(x.split("=") for x in r.request.url.split("?")[1].split("&"))
        asked.append(q)
        r.fulfill(body=json.dumps({"symbol": q["t"], **{k: q[k] for k in ("from", "to") if k in q}, "bars": _bars(q["t"])}),
                  content_type="application/json", headers={"access-control-allow-origin": "*"})
    page.route(lambda u: "workers.dev/bars" in u, bars)
    page.click("[data-tab='lab']")
    page.wait_for_selector("details.lab-section")
    return b, page, errors, asked


def test_finding_shows_now_past_trades_chart_and_cutoffs():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors, asked = _open(p, server.port)
            page.wait_for_selector(".lab-dots")
            txt = page.inner_text("#labt-a")
            assert "Meet it now 1" in txt and "NOWX" in txt and "OPEN" in txt
            assert "+1.17R" in page.inner_text(".lab-ev") and "3" in page.inner_text(".lab-ev")
            assert "1 still open, not counted" in txt
            assert page.locator(".lab-count:visible").inner_text() == "1 now"
            assert "The write-up" in page.inner_text("#lab-a")            # the study stays, unfolded
            # winners first, losers one tap away
            assert page.locator(".lab-trade").count() == 1
            page.click("button:has-text('Losers')")
            assert page.locator(".lab-trade").count() == 2 and "LOSE" in page.locator(".lab-trade").first.inner_text()
            # its own chart, with the facts of that day and the next loser one tap on
            page.locator(".lab-trade").first.click()
            page.wait_for_selector("#chart-full .lab-result")
            assert "LOSE" in page.inner_text(".pc-full-title") and "1 of 2" in page.inner_text("#chart-full")
            q = [a for a in asked if a["t"] == "LOSE"][0]
            assert q["from"] < DAYS[310] < q["to"]
            page.click("#chart-full button:has-text('Next')")
            page.wait_for_function("() => document.querySelector('.pc-full-title').textContent.includes('SLOW')")
            page.click(".pc-full-close")
            # a cutoff
            page.click(".lab-tune-btn")
            page.locator(".lab-knob:has-text('RS rating') .lab-cell:has-text('99')").click()
            assert "+5.00R" in page.inner_text(".lab-ev") and page.locator(".lab-changed").count() == 1
            page.click(".lab-reset")
            assert "+1.17R" in page.inner_text(".lab-ev")
            # the write-up's example opens the same trade
            page.click(".lab-example button")
            page.wait_for_function("() => (document.querySelector('.pc-full-title') || {textContent: ''}).textContent.includes('WIN')")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_the_other_entry_exit_and_the_studys_own_lines():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors, _ = _open(p, server.port)
            got = []
            for name, obj in (("lab_pdh", PDH), ("lab_pdh_live", PDH_LIVE)):
                def serve(r, _req, body=json.dumps(obj), name=name):
                    got.append(name)
                    r.fulfill(body=body, content_type="application/json")
                page.route(f"**/raw.githubusercontent.com/**/research/{name}.json*", serve)
            page.wait_for_selector(".lab-dots")
            ev = lambda: page.inner_text(".lab-ev")  # noqa: E731
            # another exit: its own R, and back again
            page.click(".lab-ex-21")
            assert "+1.00R" in ev() and "with another exit" in page.inner_text(".lab-changed")
            assert "under 21EMA" in page.locator(".lab-trade").first.inner_text()
            page.click(".lab-ex-50")
            assert "+1.17R" in ev() and page.locator(".lab-changed").count() == 0
            # a line of the study's table opens its own trades; a line without a rule does nothing
            assert page.locator("tr.lab-door").count() == 1
            page.click("tr.lab-door")
            assert "+5.00R" in ev() and "RS 99" in page.inner_text(".lab-changed")
            assert "The study’s line: R +5" in page.inner_text(".lab-said")
            page.click(".lab-ex-21")                                       # another exit: no longer that line
            assert "RS 99" not in page.inner_text(".lab-changed") and page.locator(".lab-said").count() == 0
            page.click("button:has-text('Back to the study’s')")
            assert "+1.17R" in ev()
            # added up
            page.click("button:has-text('Added up')")
            assert page.locator(".lab-sum").count() == 1 and page.locator(".lab-dots circle").count() == 0
            page.click("button:text-is('Trades')")
            # the prior-day-high break is fetched only now
            assert not got
            page.click(".lab-ent-pdh")
            page.wait_for_function("() => document.querySelector('.lab-ev') && document.querySelector('.lab-ev').innerText.includes('+2.00R')")
            assert sorted(set(got)) == ["lab_pdh", "lab_pdh_live"]
            assert "Not in the study." in page.inner_text(".lab-said") and page.locator(".lab-practice-btn").count() == 0
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_practice_hides_the_stock_until_done():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors, _ = _open(p, server.port)
            page.wait_for_selector(".lab-dots")
            page.click(".lab-practice-main")
            page.wait_for_selector(".pc-quiz-done")
            shown = page.inner_text("#chart-full")
            html = page.inner_html("#chart-full")
            # neither the name nor the year, whichever setup was drawn
            assert "Which stock?" in shown and not re.search(r"\d+/\d+/\d\d|\b20[12]\d\b", shown)
            assert not any(s in html for s in ("WIN", "LOSE", "SLOW"))
            assert "Checklist" in shown
            page.click(".pc-quiz-done")                                    # pass
            page.wait_for_selector(".lab-reveal")
            assert "You passed. The rule made" in page.inner_text(".lab-reveal")
            assert any(s in page.inner_text(".pc-full-title") for s in ("WIN", "LOSE", "SLOW"))
            page.click("button:has-text('Next setup')")
            page.wait_for_selector(".pc-quiz-done")
            page.click(".pc-practice-buy")
            page.click(".pc-replay-next")
            page.click(".pc-quiz-done")
            page.wait_for_selector(".lab-reveal")
            assert "You made" in page.inner_text(".lab-reveal")
            s = page.evaluate("() => JSON.parse(localStorage.getItem('fvt_lab_practice_v1'))")
            assert s["took"]["n"] == 1 and s["passed"]["n"] == 1 and len(set(s["seen"])) == 2
            # closing on a trade you hold counts it too, once
            page.click("button:has-text('Next setup')")
            page.wait_for_selector(".pc-quiz-done")
            page.click(".pc-practice-buy")
            page.click(".pc-replay-next")
            page.click(".pc-full-close")
            assert page.evaluate("() => JSON.parse(localStorage.getItem('fvt_lab_practice_v1')).took.n") == 2
            assert "Your practice so far" in page.inner_text("#lab-now-card")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_without_the_trade_files_the_write_ups_still_read():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors, _ = _open(p, server.port, files=False)
            page.wait_for_function("() => document.body.innerText.includes('The past trades didn’t load')")
            txt = page.inner_text("#lab-content")
            assert "The write-up" in txt and "Tonight’s list didn’t load" in txt and "NaN" not in txt and "undefined" not in txt
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_in_market_hours_a_name_back_above_its_line_shows_on_top():
    server = start_static_server(ROOT / "docs")
    today = _weekdays(date.fromisoformat(DAYS[-1]), 2)[1]
    up = _bars("NOWX")
    up["c"][-1] = 100
    for k, v in (("d", today), ("o", 99), ("h", 101), ("l", 97.5), ("c", 99.5), ("v", 5e5)):
        up[k] = [*up[k], v]
    try:
        with sync_playwright() as p:
            b, page, errors = _page(p, server.port, lambda r: r.fulfill(body=json.dumps(LAB), content_type="application/json"))
            _set_clock(page, dt.datetime.fromisoformat(f"{today}T17:00:00"))
            page.reload(wait_until="domcontentloaded")
            wait_app_ready(page)
            for name, obj in (("lab_trades", HIST), ("lab_live", LIVE)):
                page.route(f"**/raw.githubusercontent.com/**/research/{name}.json*", _json_route(json.dumps(obj)))
            page.route(lambda u: "workers.dev/bars" in u, lambda r: r.fulfill(
                body=json.dumps({"symbol": "NOWX", "bars": up}), content_type="application/json",
                headers={"access-control-allow-origin": "*"}))
            page.click("[data-tab='lab']")
            page.wait_for_selector(".lab-hot")
            assert "NOWX" in page.inner_text(".lab-hot")
            # 0.5 ATR and 2% to the day's low, back above the prior low only
            assert "back above prior low" in page.inner_text(".lab-now-chip")
            page.click(".lab-hot button")
            page.wait_for_selector("#chart-full .lab-facts")
            assert "low 97.50, now 99.50, back above its prior low" in page.inner_text(".pc-full-note")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
