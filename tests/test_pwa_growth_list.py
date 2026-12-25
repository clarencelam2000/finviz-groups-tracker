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
const api = eval(grabFn('escapeHtml') + s.slice(a, b) + ';({growthTodayHtml, growthCardHtml, growthLiveText, growthDeck, growthItemFor, growthData, newSharesCardHtml, newSharesChipHtml, newSharesTodayHtml, GROWTH_TESTED})');
const v = api[fn];
console.log(JSON.stringify(typeof v === 'function' ? v(...args) : v));
"""


def _js(fn, *args, data=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), data])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _item(t, kind="quiet", **k):
    return {"t": t, "k": kind, "c": 50.0, "h": 51.25, "rs": 62, "p": 2, "ind": "Semiconductors", "rk": {"lead": 0.82, "else": 0.95}.get(kind, 0.31), "g0": 48.2, "g1": 31.4, "sh": -1.6,
            "end": "2026-09-30", "filed": "2026-11-05", "first": 0, "on": "2026-12-24", **k}


def _score(**k):
    return {"sig": 0, "wait": 0, "none": 0, "open": 0, "closed": 0, "lost": 0, "n": 0, "r": None, "win": None, **k}


LIST = {"schema": 1, "date": "2026-12-24", "from": "2026-12-24", "n": {"quiet": 5, "lead": 8, "else": 2},
        "items": [_item(f"ST{k}", "lead", rs=95) for k in range(8)] + [_item("WEAK", first=1), _item("<b>X", ind=None, rk=None)] + [_item(f"QT{k}") for k in range(3)] + [_item(f"EL{k}", "else", rs=93) for k in range(2)],
        "issuers": {**{f"NS{k}": {"g0": 40.0, "g1": 30.0, "sh": 18.2, "end": "2026-09-30", "filed": "2026-11-05", "rs": 99 - k, "liq": 1} for k in range(8)},
                    "MID": {"g0": 40.0, "g1": 30.0, "sh": 10.4, "end": "2026-09-30", "filed": "2026-11-05", "rs": 60, "liq": 1},
                    "THN": {"g0": 40.0, "g1": 30.0, "sh": 12.0, "end": "2026-09-30", "filed": "2026-11-05", "rs": 95, "liq": 0},
                    "NEW": {"g0": 40.0, "g1": 30.0, "sh": 12.0, "end": "2026-09-30", "filed": "2026-11-05", "rs": None, "liq": 0}},
        "names": {"n": 0, "gone": 0}, "trades": {"lead": _score(sig=8, wait=8), "else": _score(sig=2, wait=2), "issuer": _score()}, "newest": []}
BANNED = re.compile(r"\b(sell|skip|avoid|hold off|size down|fewer shares|reduce|don't chase|chase|wait for|buy now)\b", re.I)
COLOURS = re.compile(r"\b(text|bg|border)-(emerald|green|rose|red)-\d")


def _text(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def test_quiet_first_and_a_price_only_in_strong_industries():
    h = _js("growthTodayHtml", LIST, False, False)
    t = _text(h)
    assert "Still quiet, to watch: 5" in t and "RS 90+ in a strong industry: 8" in t and "2 more RS 90+ growers are in other industries" in t
    assert re.findall(r'gr-name[^>]*data-sym="(\w+)"', h) == ["WEAK", "QT0", "QT1"] + [f"ST{k}" for k in range(6)] + [f"NS{k}" for k in range(6)]
    assert t.count("over $51.25") == 6 and "sales +31%, then +48%" in t and "RS 95" in t and "first profit" in t and "<b>X" not in h
    assert "Show all, with the weak spots" in t and "behind the newest" not in t
    assert "behind the newest group data" in _text(_js("growthTodayHtml", LIST, False, True))


def test_show_all_adds_the_rest_and_the_weak_spots():
    h = _js("growthTodayHtml", LIST, True, False)
    t = _text(h)
    assert len(re.findall("gr-name ", h)) == 21 and t.count("over $51.25") == 8 and "Show fewer" in t and "EL0" not in t
    for x in ("fell 40%+ at some close within a year: 14% vs 8.0%", "+0.64R, likely between −0.10R and +1.52R", "+0.41R vs +0.48R", "+0.07R vs +0.35R", "known only at that day's close", "The cutoffs are ours"):
        assert x in t, x


def test_tested_numbers_are_the_studys():
    import growth_card_numbers
    card = json.loads(CARD.read_text())
    assert _js("GROWTH_TESTED") == card == json.loads(json.dumps(growth_card_numbers.numbers()))
    t = _text(_js("growthTodayHtml", LIST, False, False))
    for x in ("4.6%", "1.8%", "14 of 15 years", "2011–17 4.3% vs 0.7%", "+1.45R a trade", "2,450", "industries +0.57R", "10 of 16 years", "+0.62R vs +0.35R", "could still be luck", "34%", "19%", "+0.17R a trade", "stocks +0.50R"):
        assert x in t, x


def test_live_line():
    t = _text(_js("growthLiveText", LIST))
    assert "Live since Dec 24. Leading: no entry yet, 8 waiting for an entry. RS 90+ in other industries: no entry yet, 2 waiting for an entry. RS 90+ with new shares: no signal yet." in t
    assert "Quiet: logged, no change to show yet." in t
    run = {**LIST, "names": {"n": 12, "gone": 1, "avg": 4.2, "mid": 1.1, "spy": None, "ahead": 58, "doubled": 1}, "trades": {**LIST["trades"], "lead": _score(sig=9, n=3, open=2, none=5, lost=1, r=-0.4)}}
    t = _text(_js("growthLiveText", run))
    assert "Quiet: 12 logged, +4.2% on average, the middle liquid stock +1.1%, SPY —, 1 doubled, 1 with no prices any more." in t
    assert "Leading: −0.40R a trade over 3 (2 open), too few to judge, 5 never broke out, 1 with no prices any more" in t


def test_card_for_one_stock():
    t = _text(_js("growthCardHtml", "ST0", data=LIST))
    assert "Sales on the year +31%, then +48% in the quarter to Sep 30 (filed Nov 5). Share count −1.6% in the year." in t
    assert "ahead of 82% of industries, inside the tested 70–90%" in t and "a break of $51.25 , tonight's high" in t and "doubled" not in t
    w = _text(_js("growthCardHtml", "WEAK", data=LIST))
    assert "still quiet" in w and "$51.25" not in w and "first profit after four losses" in w and "logged Dec 24" in w and "4.6%" in w
    e = _text(_js("growthCardHtml", "EL0", data=LIST))
    assert "outside the tested 70–90%" in e and "$51.25" not in e and "+1.45R" not in e and "added nothing" in e
    assert _js("growthCardHtml", "NOPE", data=LIST) == _js("growthCardHtml", "ST0", data=False) == ""


def test_new_shares_card_by_rs_band():
    lead, mid, none, thin = (_text(_js("newSharesCardHtml", t, data=LIST)) for t in ("NS0", "MID", "NEW", "THN"))
    assert "Share count +18.2% in the year, while sales grew +30%, then +40%" in lead
    assert "34% of RS 90+ stocks like this fell 40%+ at some close within a year, other RS 90+ stocks 19%" in lead and "6.1 points more, likely between 1.3 and 10.9; higher in 12 of 15 years" in lead
    assert "+0.17R a trade over 2,844" in lead and "behind in 10 of 16 years" in lead and "−0.29R, likely between −0.57R and +0.00R" in lead and "2018–21 +0.53R vs +0.36R" in lead
    assert "under 0% +0.70R, 0–5% +0.47R" in lead and "early-leaders names" not in lead
    assert "15% of RS 40–69 stocks like this" in mid and "28% of stocks like this" in none and "trades less than the tested stocks" in thin and "trades less" not in lead
    assert _js("newSharesCardHtml", "ST0", data=LIST) == _js("newSharesCardHtml", "NS0", data=False) == ""
    old = {k: v for k, v in LIST.items() if k != "issuers"}
    assert _js("newSharesCardHtml", "NS0", data=old) == _js("newSharesTodayHtml", old, True) == ""


def test_new_shares_chip_and_today_names():
    c = _js("newSharesChipHtml", "NS0", data=LIST)
    assert "new shares +18%" in _text(c) and "34% of RS 90+ stocks like this" in c and _js("newSharesChipHtml", "ST0", data=LIST) == ""
    t = _text(_js("newSharesTodayHtml", LIST, False))
    assert "RS 90+ with 10%+ new shares: 8" in t and "+2 more" in t and "THN" not in t and "MID" not in t


def test_empty_and_missing():
    assert _js("growthTodayHtml", None, False, False) == ""
    assert _js("growthData", {"schema": 0, "items": []}) is None and _js("growthData", False) is None
    t = _text(_js("growthTodayHtml", {**LIST, "items": [], "issuers": {}}, False, False))
    assert t.count("None tonight.") == 2 and "Flip" not in t


def test_chart_decks():
    d = _js("growthDeck", LIST, "lead")
    assert len(d) == 8 and d[0]["levels"][0]["p"] == 51.25
    q = _js("growthDeck", LIST, "quiet")
    assert len(q) == 5 and all(x["levels"] == [] for x in q)


def test_facts_not_advice():
    for h in (_js("growthTodayHtml", LIST, True, False), _js("growthCardHtml", "ST0", data=LIST), _js("growthCardHtml", "WEAK", data=LIST), _js("growthCardHtml", "EL0", data=LIST), _js("newSharesCardHtml", "NS0", data=LIST), _js("newSharesChipHtml", "NS0", data=LIST)):
        assert not BANNED.search(_text(h)) and not COLOURS.search(h)
        assert all("min-h-[44px]" in b or "openLab" in b for b in re.findall(r"<button[^>]*>", h))
