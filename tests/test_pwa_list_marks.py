"""LIST-MARKS: the nightly tested lists on Morning, Watchlist and Positions, from one function."""
import json

import pytest
from playwright.sync_api import sync_playwright

from tests import test_pwa_watch_tiers_ui as wt
from tests.static_server import start_static_server
from tests.test_pwa_picks_atr_earnings import _single_row_csv

# Tonight's file with only the lists' names replaced, so the Today cards draw from complete items.
WAVES = json.loads((wt.ROOT / "data" / "themes" / "radar_waves.json").read_text())


def _one(block, key, sym, **kw):
    items = WAVES[block][key]
    WAVES[block][key] = {sym: {**next(iter(items.values()), {}), **kw}}


_one("emergence", "items", "AXON", p=5)
_one("fallen", "items", "AXON", ma200="2026-12-18", c=65.41, s200=69.44)
WAVES["fallen"]["armed"] = {}
_one("leader_health", "items", "AXON", sc=2, won=0.62)
_one("stack", "names", "NVDA", p="lead10", l="with", corr=0.6)
WAVES["reclaims"] = {"date": WAVES["dates"][-1], "items": {"NVDA": {"ma": "e9", "ind": "Semiconductors", "rs": 90, "left": 3, "c": 10.0, "dv": 50.0, "n": 1, "both": 0, "stop": 9.5, "sa": 0.5, "on": 0}},
                     "watch": {}, "first": {}, "first_top": [], "rules": WAVES["reclaims"]["rules"]}
WAVES["character"] = {**WAVES["character"], "w30": {"AXON": {"d": "2026-12-11", "under": 5, "rs": 85, "days": 0, "c": 50, "both": 0}}, "week": {"ma": 30, "rs": 75, "top": 90, "sessions": 5}}
WAVES["vars"]["items"] = {"NVDA": [58, 166, 1], "ANET": [74, 4, 5]}   # ANET = the picks fixture row


def _drop(x, sym):
    """AMD stands for "on no list", and tonight's real file can put it on one (a 21EMA turn on Dec 31)."""
    if isinstance(x, dict):
        return {k: _drop(v, sym) for k, v in x.items() if k != sym}
    return [_drop(v, sym) for v in x if v != sym] if isinstance(x, list) else x


WAVES = _drop(WAVES, "AMD")


@pytest.fixture(scope="module")
def server():
    proc = start_static_server(wt.ROOT / "docs")
    wt.PORT = proc.port
    yield proc
    proc.terminate()
    proc.wait()


def test_marks_on_the_watchlist_and_positions(server):
    pos = {"trade_id": "t1", "ticker": "NVDA", "state": "open", "entry_price": 10, "initial_stop": 9, "current_stop": 9,
           "initial_qty": 10, "entry_date": "2026-12-10"}
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/radar_waves.json", lambda r: r.fulfill(body=json.dumps(WAVES), content_type="application/json"))
        page.route("**/growth_list.json", lambda r: r.fulfill(status=404, body=""))
        wt._setup(page)
        page.route(lambda u: "workers.dev" in u and u.split("?")[0].endswith("/positions"),
                   lambda r: r.fulfill(body=json.dumps({"positions": [pos]}), content_type="application/json"))
        page.reload(wait_until="domcontentloaded")   # positions load at start-up: ask again now they are stubbed
        wt.wait_app_ready(page)
        wt._open_watchlist(page)
        marks = lambda root, sym: page.eval_on_selector_all(f"{root} .list-marks[data-sym={sym}] [data-list]", "els => els.map(e => e.textContent)")
        page.wait_for_selector("#watchlist-section .list-marks[data-sym=NVDA]")                                     # visible with Details closed
        assert marks("#watchlist-section", "AXON") == ["⇡ early 5/6", "15% pullback, health +2, 62% won back", "↺ ex-leader crossed the 200-day Dec 18, under it again", "⟲ back over its 30-week Dec 11"]
        assert marks("#watchlist-section", "NVDA") == ["#1 in industry, RS top 10", "moves with SPY", "↩ back over the 9EMA", "RS from a few big days (58 of 126)"]
        assert marks("#watchlist-section", "AMD") == []                                                              # on no list: no line
        page.click("[data-tab='positions']")
        page.wait_for_selector(".pos-card .list-marks")
        assert marks(".pos-card", "NVDA") == ["#1 in industry, RS top 10", "moves with SPY", "↩ back over the 9EMA", "RS from a few big days (58 of 126)"]
        page.click(".pos-card .list-marks")
        page.wait_for_function("document.getElementById('ticker-input').value === 'NVDA'")                            # the cards are there
        assert errors == []
        b.close()


def test_marks_on_an_open_live_row_and_the_picks_row(server):
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.route("**/radar_waves.json", lambda r: r.fulfill(body=json.dumps(WAVES), content_type="application/json"))
        wt._setup(page)
        head = (wt.ROOT / "data/picks/sessions/morning_latest.csv").read_text().splitlines()[0].split(",")
        row = {"date": "2026-12-14", "session": "morning", "ticker": "NVDA", "list_category": "sustained_leaders", "group": "Semiconductors",
               "trigger": "10", "stop": "9", "atr": "1", "price": "10.5", "open": "10", "high": "11", "low": "10", "change": "1%", "status": "triggered"}
        csv = ",".join(head) + "\n" + ",".join(row.get(h, "") for h in head) + "\n"
        page.route("**/sessions/morning_latest.csv", lambda r: r.fulfill(body=csv, content_type="text/plain"))
        page.route("**/picks_latest.csv", lambda r: r.fulfill(body=_single_row_csv({}), content_type="text/plain"))
        page.reload(wait_until="domcontentloaded")
        wt.wait_app_ready(page)
        page.click("[data-tab='morning']")
        page.locator("#morning-subtab-btn-picks").dispatch_event("click")
        page.wait_for_selector("#lv-NVDA")
        page.evaluate("__liveOpen('NVDA')")
        page.wait_for_selector(".list-marks[data-sym=NVDA]")
        assert "moves with SPY" not in page.inner_text(".list-marks[data-sym=NVDA]") and page.locator(".pick-stack-chip").count() >= 1
        page.click("[data-tab='picks']")
        page.wait_for_selector(".pick-vars-chip")
        assert page.inner_text(".pick-vars-chip") == "VARS days 74: steady"
        b.close()
