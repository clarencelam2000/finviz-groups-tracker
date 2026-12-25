"""GROWTH-LIST (2026-12-25) PWA: Today's Sales growers card and the stock's own card, in Node, no browser (that part: test_pwa_growth_list_browser.py)."""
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
const window = {}, [fn, args, list] = JSON.parse(process.argv[2]), state = { growthList: list };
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


def _item(t, kind="quiet", s=0, **k):
    return {"t": t, "k": kind, "c": 50.0, "h": 51.25, "rs": 62, "p": 2, "ind": "Semiconductors", "rk": 0.82 if s else 0.31, "s": s, "g0": 48.2, "g1": 31.4, "sh": -1.6,
            "end": "2026-09-30", "filed": "2026-11-05", "first": 0, "on": "2026-12-24", **k}


LIST = {"schema": 1, "date": "2026-12-24", "from": "2026-12-24", "n": {"quiet": 5, "lead": 8, "strong": 3},
        "items": [_item(f"ST{k}", "lead", int(k < 3), rs=95) for k in range(8)] + [_item("WEAK", first=1), _item("<b>X", ind=None, rk=None)] + [_item(f"QT{k}") for k in range(3)],
        "names": {"n": 0, "gone": 0}, "trades": {"sig": 8, "wait": 8, "none": 0, "open": 0, "closed": 0, "n": 0, "r": None, "win": None}, "newest": []}
BANNED = re.compile(r"\b(sell|skip|avoid|hold off|size down|fewer shares|reduce|don't chase|chase|wait for|buy now)\b", re.I)
COLOURS = re.compile(r"\b(text|bg|border)-(emerald|green|rose|red)-\d")


def _text(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def test_leaders_carry_tonights_high_and_quiet_ones_no_price():
    h = _js("growthTodayHtml", LIST, False, False)
    t = _text(h)
    assert "Leading, RS 90+: 8" in t and "Still quiet, to watch: 5" in t
    assert re.findall(r'gr-name[^>]*data-sym="(\w+)"', h) == [f"ST{k}" for k in range(6)] + ["WEAK", "QT0", "QT1"], "six leading, four quiet"
    assert t.count("over $51.25") == 6 and "sales +31%, then +48%" in t and "RS 95" in t and t.count("(strong)") == 3
    assert "Show all 13" in t and "behind the newest" not in t and "first profit" in t and "<b>X" not in h
    assert "behind the newest group data" in _text(_js("growthTodayHtml", LIST, False, True))


def test_show_all_adds_the_rest_and_the_weak_spots():
    h = _js("growthTodayHtml", LIST, True, False)
    t = _text(h)
    assert len(re.findall("gr-name ", h)) == 13 and t.count("over $51.25") == 8 and "Show fewer" in t
    assert "7.5% vs 3.1%" in t and "The cutoffs are ours" in t and "could be luck" in t and "+0.29R, likely between +0.02R and +0.59R" in t


def test_tested_numbers_are_the_studys():
    import growth_card_numbers
    card = json.loads(CARD.read_text())
    assert _js("GROWTH_TESTED") == card == json.loads(json.dumps(growth_card_numbers.numbers()))
    t = _text(_js("growthTodayHtml", LIST, False, False))
    for x in ("4.6%", "1.8%", "2011–17 3.2% vs 0.7%", "+0.64R a trade", "10,165", "stocks +0.41R", "20% won", "11 of 16 years", "+1.38R", "+0.53R", "+0.24R vs +0.31R"):
        assert x in t, x


def test_live_line():
    assert _js("growthLiveText", LIST) == "Live since Dec 24: 8 RS 90+ stocks waiting for an entry. Quiet stocks logged, no change to show yet."
    run = {**LIST, "names": {"n": 12, "gone": 1, "avg": 4.2, "mid": 1.1, "spy": None, "ahead": 58, "doubled": 1}, "trades": {**LIST["trades"], "n": 3, "open": 2, "r": 0.4}}
    t = _js("growthLiveText", run)
    assert "12 quiet stocks +4.2% on average, the middle liquid stock +1.1%, SPY —; 1 doubled; 1 with no prices any more." in t
    assert "RS 90+ trades +0.40R on average over 3 (2 open), too few to judge" in t


def test_card_for_one_stock():
    t = _text(_js("growthCardHtml", "ST0", data=LIST))
    assert "Sales on the year +31%, then +48% in the quarter to Sep 30 (filed Nov 5). Share count −1.6% in the year." in t
    assert "Sales grower, leading" in t and "ahead of 82% of industries, a strong industry" in t and "a break of $51.25 , tonight's high" in t and "doubled" not in t
    w = _text(_js("growthCardHtml", "WEAK", data=LIST))
    assert "still quiet" in w and "$51.25" not in w and "first profit after four losses" in w and "logged Dec 24" in w and "4.6%" in w
    assert _js("growthCardHtml", "NOPE", data=LIST) == _js("growthCardHtml", "ST0", data=False) == ""


def test_empty_and_missing():
    assert _js("growthTodayHtml", None, False, False) == ""
    assert _js("growthData", {"schema": 0, "items": []}) is None and _js("growthData", False) is None
    t = _text(_js("growthTodayHtml", {**LIST, "items": []}, False, False))
    assert t.count("None tonight.") == 2 and "Flip" not in t and "Show all" not in t


def test_chart_decks():
    d = _js("growthDeck", LIST, "lead")
    assert len(d) == 8 and d[0]["levels"][0]["p"] == 51.25
    q = _js("growthDeck", LIST, "quiet")
    assert len(q) == 5 and all(x["levels"] == [] for x in q)


def test_facts_not_advice():
    for h in (_js("growthTodayHtml", LIST, True, False), _js("growthCardHtml", "ST0", data=LIST), _js("growthCardHtml", "WEAK", data=LIST)):
        assert not BANNED.search(_text(h)) and not COLOURS.search(h)
        assert all("min-h-[44px]" in b or "openLab" in b for b in re.findall(r"<button[^>]*>", h))
