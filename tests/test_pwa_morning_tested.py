"""MORNING-TESTED: Morning → Tested entries: each entry against the read's quote, which read is used, and the tested lists as Picks filters."""
import json
import shutil
import subprocess

import pytest
from playwright.sync_api import sync_playwright

from tests import test_pwa_watch_tiers_ui as wt
from tests.static_server import start_static_server

INDEX = wt.ROOT / "docs" / "index.html"

_JS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const line = f => { const i = s.indexOf('    function ' + f + '('); return s.slice(i, s.indexOf('\n', i)); };
const api = eval('const EB_LIVE_BASIS = 0.03, EB_READ_BY = 650;' + line('_rlPx') + '\n' + line('_rcR') + grab('ebLive') + grab('ebLiveRead') + grab('etClock') + grab('ebReadLate') + ';({ebLive, ebLiveRead, ebReadLate: (d, n) => ebReadLate(d, new Date(n))})');
const [fn, args] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(api[fn](...args)));
"""


def _js(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _JS, str(INDEX), json.dumps([fn, list(args)])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


W = {"st": "wait", "lv": 100.0}


@pytest.mark.parametrize("row, entry, q, group, words", [
    (W, "over", [98, 97, 99, 96, 1], "ahead", "2.0% under it"),
    (W, "over", [98, 97, 100, 96, 1], "ahead", "under it"),                               # a touch is not a break
    ({**W, "s": 95}, "over", [102, 99, 103, 98, 1], "in", "went over it, now $102.00 (+2.0%)"),
    (W, "over", [102, 101, 103, 98, 1], "in", "opened over it at $101.00"),
    (W, "over", [99, 98, 103, 98, 1], "in", "back under"),
    ({**W, "s": 95}, "over", [97, 98, 103, 94, 1], "in", "low $94.00 is at or under the stop"),
    (W, "dip", [101, 102, 103, 100.5, 1], "ahead", "1.0% above it"),
    (W, "dip", [99, 102, 103, 98, 1], "under", "1.0% under the line"),
    (W, "dip", [101, 102, 103, 98, 1], "in", "dipped to $98.00 and back"),
    (W, "undercut", [101, 102, 103, 98, 1], "under", "the tested entry is a close above"),   # not in before the close
    (W, "dip", [99, 98, 103, 97, 1], "in", "opened under it, traded back up to it"),         # filled for certain
    (W, "dip", [99, 98, 99.5, 97, 1], "under", "under the line"),
    (W, "over", None, "none", ""),
    ({**W, "c": 99}, "over", [51, 50, 52, 49, 3], "none", "a split?"),                        # 2 for 1 overnight
    ({**W, "c": 99}, "over", [102, 99, 103, 98, 3], "in", "went over it"),
    (W, "over", [98, None, None, None, None], "ahead", "under it"),                       # blank high: nothing claimed
    ({"st": "in", "lv": 100.0, "s": 95}, "close", [104, 100, 105, 99, 1], "held", "+0.80R"),
    ({"st": "in", "lv": 100.0, "s": 95}, "close", [96, 100, 101, 94, 1], "held", "at or under the stop"),
])
def test_an_entry_against_its_quote(row, entry, q, group, words):
    v = _js("ebLive", row, entry, q)
    assert v["g"] == group and words in v["tx"], v


def test_the_read_must_be_for_this_list():
    b = {"date": "2026-12-28"}
    rd = lambda date, board, at: {"date": date, "board": board, "collected_at": at, "quotes": {}}
    am, pm = rd("2026-12-29", "2026-12-28", "2026-12-29T15:06:00Z"), rd("2026-12-29", "2026-12-28", "2026-12-29T20:31:00Z")
    old = rd("2026-12-28", "2026-12-24", "2026-12-28T20:31:00Z")
    assert _js("ebLiveRead", b, [am, pm]) == {**pm, "older": {}} and _js("ebLiveRead", b, [am, old]) == am
    assert _js("ebLiveRead", b, [rd("2026-12-29", None, "2026-12-29T15:06:00Z")]) is None      # a run with no read
    assert _js("ebLiveRead", b, [old, False]) is None                                          # last session's quotes say nothing about tonight's prices


def test_a_short_second_read_keeps_the_first_ones_quotes():
    b = {"date": "2026-12-28"}
    am = {"date": "2026-12-29", "board": "2026-12-28", "collected_at": "2026-12-29T15:06:00Z", "quotes": {"APP": [1], "BH": [2]}}
    pm = {**am, "collected_at": "2026-12-29T20:31:00Z", "quotes": {"BH": [3]}}
    got = _js("ebLiveRead", b, [am, pm])
    assert got["quotes"] == {"APP": [1], "BH": [3]} and got["older"] == {"APP": "2026-12-29T15:06:00Z"}


def test_a_read_that_never_came_is_said():
    late = lambda t: _js("ebReadLate", "2026-12-29", t)
    assert [late(t) for t in ("2026-12-29T04:00:00Z", "2026-12-29T15:49:00Z", "2026-12-29T15:50:00Z", "2026-12-30T05:30:00Z")] == [False, False, True, True]


@pytest.fixture(scope="module")
def server():
    proc = start_static_server(wt.ROOT / "docs")
    wt.PORT = proc.port
    yield proc
    proc.terminate()
    proc.wait()


BOARD = json.loads((wt.ROOT / "data/themes/edge_board.json").read_text())
BOARD["date"] = "2026-12-28"
BOARD["rows"] = [{"t": "APP", "e": "em", "tag": "6", "d": "2026-12-28", "c": 99, "st": "wait", "lv": 100.0, "left": 19, "gap": 0.2},
                 {"t": "AVAH", "e": "lh3", "tag": "3", "d": "2026-12-28", "c": 101, "st": "wait", "lv": 100.0, "left": 1, "gap": 0.6},
                 {"t": "BH", "e": "em", "tag": "5", "d": "2026-12-28", "c": 90, "st": "wait", "lv": 100.0, "left": 19, "gap": 0.9}]
READ = {"date": "2026-12-29", "session": "morning", "collected_at": "2026-12-29T15:06:00Z", "board": "2026-12-28",
        "quotes": {"APP": [102, 99, 103, 98, 3], "AVAH": [99, 101, 102, 98, -1], "BH": [92, 90, 93, 89, 2]}}


def _open(p, read):
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 320, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    wt._setup(page)
    page.route("**/edge_board.json*", lambda r: r.fulfill(body=json.dumps(BOARD), content_type="application/json"))
    page.route("**/morning_edges.json*", lambda r: r.fulfill(body=json.dumps(read), content_type="application/json") if read else r.fulfill(status=404, body=""))
    page.route("**/pre_close_edges.json*", lambda r: r.fulfill(status=404, body=""))
    page.reload(wait_until="domcontentloaded")
    wt.wait_app_ready(page)
    page.click("[data-tab='morning']")
    page.click("#morning-subtab-btn-tested")
    page.wait_for_selector(".mt-row")
    return b, page, errors


def test_the_pane_groups_by_what_happened_and_is_remembered(server):
    with sync_playwright() as p:
        b, page, errors = _open(p, READ)
        got = page.eval_on_selector_all(".mt-group", "g => g.map(x => [x.dataset.g, [...x.querySelectorAll('.mt-row')].map(r => r.dataset.sym)])")
        assert got == [["in", ["APP"]], ["under", ["AVAH"]], ["ahead", ["BH"]]]
        assert "10:06 AM ET" in page.inner_text(".mt-head") and "1 reached the tested entry price" in page.inner_text(".mt-head")
        assert "went over it, now $102.00" in page.inner_text(".mt-row[data-sym=APP]") and "tested +" in page.inner_text(".mt-row[data-sym=APP]")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert min(page.eval_on_selector_all("#morning-subtabs button", "e => e.map(x => x.offsetHeight)")) >= 24
        page.reload(wait_until="domcontentloaded")
        wt.wait_app_ready(page)
        page.click("[data-tab='morning']")
        page.wait_for_selector(".mt-row")                                                    # opens on the pane last used
        page.click(".mt-row[data-sym=APP]")
        page.wait_for_function("document.getElementById('ticker-input').value === 'APP'")
        assert errors == []
        b.close()


def test_before_the_first_read_the_list_still_shows(server):
    with sync_playwright() as p:
        b, page, errors = _open(p, None)
        head = page.inner_text(".mt-head")
        assert ("about 10:05 am ET" in head or "No price read came in" in head) and page.locator(".mt-now").count() == 0
        assert page.eval_on_selector_all(".mt-row", "e => e.map(x => x.dataset.sym)") == ["APP", "AVAH", "BH"]   # nearest first
        assert errors == []
        b.close()
