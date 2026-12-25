"""GROWTH-LIST (2026-12-25) PWA: Today's Quiet growers card and the stock's own card, in Node, no browser (that part: test_pwa_growth_list_browser.py)."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
CARD = ROOT / "knowledge" / "leader_greens" / "fundamentals" / "card_numbers.json"
sys.path.insert(0, str(ROOT / "scripts" / "leader_greens" / "fundamentals"))

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── RESTED-LEG (owner ask 2026-12-20)'), b = s.indexOf('    // ── RS-TODAY (2026-12-16)');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const RAW_BASE = 'x', window = {}, [fn, args, list] = JSON.parse(process.argv[2]), state = { growthList: list };
function guideInfoBtn(id) { return '<i data-guide="' + id + '"></i>'; }
const api = eval(grabFn('escapeHtml') + s.slice(a, b) + ';({growthTodayHtml, growthCardHtml, growthLiveText, growthDeck, growthItemFor, growthData, GROWTH_TESTED})');
const v = api[fn];
console.log(JSON.stringify(typeof v === 'function' ? v(...args) : v));
"""


def _js(fn, *args, data=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), data])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _item(t, s=0, **k):
    return {"t": t, "c": 50.0, "h": 51.25, "rs": 62, "p": 2, "ind": "Semiconductors", "rk": 0.82 if s else 0.31, "s": s, "g0": 48.2, "g1": 31.4, "sh": -1.6,
            "end": "2026-09-30", "filed": "2026-11-05", "first": 0, "on": "2026-12-24", **k}


LIST = {"schema": 1, "date": "2026-12-24", "from": "2026-12-24", "n": {"quiet": 9, "strong": 7},
        "items": [_item(f"ST{k}", 1) for k in range(7)] + [_item("WEAK", first=1), _item("<b>X", ind=None, rk=None)],
        "names": {"n": 0}, "trades": {"sig": 7, "wait": 7, "none": 0, "open": 0, "closed": 0, "n": 0, "r": None, "win": None}, "newest": []}
BANNED = re.compile(r"\b(sell|skip|avoid|hold off|size down|fewer shares|reduce|don't chase|chase|wait for|buy now)\b", re.I)
COLOURS = re.compile(r"\b(text|bg|border)-(emerald|green|rose|red)-\d")


def _text(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def test_strong_industries_first_with_tonights_high():
    h, t = _js("growthTodayHtml", LIST, False, False), _text(_js("growthTodayHtml", LIST, False, False))
    assert "Quiet growers: 7 in strong industries" in t and re.findall(r'gr-name[^>]*data-sym="(\w+)"', h) == [f"ST{k}" for k in range(6)]
    assert t.count("over $51.25") == 6 and "sales +31%, then +48%" in t and "RS 62" in t
    assert "Show all 9" in t and "WEAK" not in t and "behind the newest" not in t
    assert "behind the newest group data" in _text(_js("growthTodayHtml", LIST, False, True))


def test_show_all_adds_the_others_without_a_price_and_the_weak_spots():
    h = _js("growthTodayHtml", LIST, True, False)
    t = _text(h)
    assert len(re.findall("gr-name ", h)) == 9 and t.count("over $51.25") == 7, "no price where no entry was tested"
    assert "first profit" in t and "<b>X" not in h and "Show fewer" in t
    assert "7.5% vs 3.1%" in t and "QQQ 16%, 26%, 11%" in t and "The cutoffs are ours" in t


def test_tested_numbers_are_the_studys():
    import card_numbers
    card = json.loads(CARD.read_text())
    assert _js("GROWTH_TESTED") == card == json.loads(json.dumps(card_numbers.numbers()))
    t = _text(_js("growthTodayHtml", LIST, False, False))
    for x in ("4.6%", "1.8%", "2.6×", "2011–17 3.2% vs 0.7%", "+0.71R a trade", "8,897", "+0.35R", "26% won", "+0.20R, +0.36R, +1.09R", "+0.32R vs +0.04R"):
        assert x in t, x


def test_live_line():
    assert _js("growthLiveText", LIST) == "Live: log starts Dec 24. In strong industries: 7 waiting for an entry."
    run = {**LIST, "names": {"n": 12, "avg": 4.2, "mid": 1.1, "spy": 0.9, "ahead": 58, "doubled": 1}, "trades": {**LIST["trades"], "n": 3, "open": 2, "r": 0.4}}
    t = _js("growthLiveText", run)
    assert "12 stocks logged since Dec 24: +4.2% on average, the middle liquid stock +1.1%, SPY +0.9%; 1 doubled" in t
    assert "trades +0.40R on average over 3 (2 open), too few to judge" in t


def test_card_for_one_stock():
    t = _text(_js("growthCardHtml", "ST0", data=LIST))
    assert "Sales on the year +31%, then +48% in the quarter to Sep 30 (filed Nov 5). Share count −2% in the year." in t
    assert "200-day trend ahead of 82% of industries" in t and "a break of $51.25 , tonight's high" in t and "logged Dec 24" in t
    w = _text(_js("growthCardHtml", "WEAK", data=LIST))
    assert "no tested entry tonight" in w and "$51.25" not in w and "first profit after four losses" in w
    assert _js("growthCardHtml", "NOPE", data=LIST) == _js("growthCardHtml", "ST0", data=False) == ""


def test_empty_and_missing():
    assert _js("growthTodayHtml", None, False, False) == ""
    assert _js("growthData", {"schema": 0, "items": []}) is None and _js("growthData", False) is None
    t = _text(_js("growthTodayHtml", {**LIST, "items": []}, False, False))
    assert "None in a strong industry tonight" in t and "Flip" not in t and "Show all" not in t


def test_chart_deck():
    d = _js("growthDeck", LIST)
    assert len(d) == 7 and d[0]["levels"][0]["p"] == 51.25
    assert all(x["levels"] == [] for x in _js("growthDeck", {**LIST, "items": LIST["items"][7:]}))


def test_facts_not_advice():
    for h in (_js("growthTodayHtml", LIST, True, False), _js("growthCardHtml", "ST0", data=LIST), _js("growthCardHtml", "WEAK", data=LIST)):
        assert not BANNED.search(_text(h)) and not COLOURS.search(h)
        assert all("min-h-[44px]" in b or "openLab" in b for b in re.findall(r"<button[^>]*>", h))
