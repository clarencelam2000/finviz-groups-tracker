"""STACKED-EDGES (2026-12-24): the study's cells, the app's copy of its numbers, and the map, chip and deck in Node."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from scripts import analyze_stacked_edges as se
from scripts import theme_radar as tr
from scripts.analyze_leaders_linked import LEVEL
from scripts.analyze_spy_linked import LINKED

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
R = se.APP


@pytest.fixture(scope="module")
def trades():
    return se.cell(pd.read_csv(ROOT / "knowledge/dated_universe/top30_trades.csv.gz", parse_dates=["date"]))


_HARNESS = r"""
const s = require('fs').readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── RECLAIM-CARD (owner yes'), b = s.indexOf('    // The "M40 #k" chip for one ticker');
const grab = f => { const i = s.indexOf('\n    function ' + f + '('); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const oneLine = f => { const i = s.indexOf('    function ' + f + '('); return s.slice(i, s.indexOf('\n', i) + 1); };
const [fn, args, waves] = JSON.parse(process.argv[2]);
const state = { radarWaves: waves }, window = {};
const guideInfoBtn = id => '<i data-guide="' + id + '"></i>';
const api = eval(s.match(/const EARLY_YEARS = \{[\s\S]*?\};/)[0] + grab('escapeHtml') + oneLine('_rlDay') + s.slice(s.indexOf('    const NYSE_HOLIDAYS = '), s.indexOf('    // Local-calendar date ->')) + grab('barsLastIsOpen') + grab('nyseNextSession') + grab('nyseSessionOver') + s.slice(a, b)
  + ';({STACK_GRID, STACK_ALL, STACK_DIP, STACK_BEST, STACK_SHAPE, stackData, stackSorted, stackLines, stackLineText, stackMove, stackTodayHtml, stackDeck, stackCardHtml, stackChipHtml, stackDipText})');
console.log(JSON.stringify(typeof api[fn] === 'function' ? api[fn](...args) : api[fn]));
"""


def _js(fn, *args, waves=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), waves])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _it(**kw):
    return {"k": 6, "ind": "Telecom Services", "pl": 1, "n": 33, "corr": .58, "p": "lead10", "l": "with", "was": ["lead10", "with"], "c": 111.0, "atr": 5.0,
            "ext": 2.4, "hi": 112.2, "lo": 107.5, "e9": 106.8, "e21": 101.0, "s50": 95.0, "up": 1, "u9": 0, **kw}


RULES = {"list_n": 30, "top": 10, "with": .5, "own": .2, "sessions": 60, "share": .4, "ext_max_atr": 4.0}
RD = {"date": "2026-12-21", "rules": RULES, "sign": {}, "names": {
    "NOPE": _it(k=2, p="rest", pl=3, l="own", corr=.1, was=None),
    "BEST": _it(), "UP": _it(k=9, l="mid", corr=.4, was=["rest", "mid"], u9=2, c=105.0),
    "FAR": _it(k=1, ext=5.2), "LONE": _it(k=3, p=None, pl=None, n=2)}}


# ── The study ────────────────────────────────────────────────────────────────
def test_cell_reads_place_and_link():
    d = pd.DataFrame({"place": [1, 1, 3, 1], "ten": [True, False, True, True], "c60": [.5, .19, .2, .1], "drug": [False, False, False, True]})
    out = se.cell(d)
    assert out.p.tolist() == ["lead10", "lead", "rest", "lead10"] and out.k.tolist() == ["with", "own", "mid", "mid"]
    for (_, r), want in zip(d.iterrows(), zip(out.p, out.k)):          # the nightly reader draws the same boxes
        assert tr.stack_cell(r.place, bool(r.ten), r.c60, bool(r.drug)) == want


def test_radar_uses_the_studies_levels():
    assert (tr.RC_WITH_CORR, tr.RC_SIGN_SHARE) == (LINKED, LEVEL)


def test_check_figure(trades):
    x = se.pick(trades, "u21")
    x = x[x.p == "lead10"]
    assert len(x) == 697 and round(x[R].mean(), 2) == .52         # before the rerun on companies as they were: 726 at +1.27R


# ── The app's copy of the numbers ────────────────────────────────────────────
def test_app_numbers_are_the_saved_trades(trades):
    G, A, D, S = (_js(k) for k in ("STACK_GRID", "STACK_ALL", "STACK_DIP", "STACK_SHAPE"))
    assert G == json.loads(json.dumps(se.grid(trades)))
    for mode in ("breaks", "undercuts"):
        x = se.pick(trades, mode)
        assert A[mode] == round(x[R].mean(), 2)
        for p in se.PLACES:
            r = x[x.p == p][R]
            assert S[mode][p] == [round((r > 0).mean() * 100), round(r[r > 0].mean(), 1), round(r[r <= 0].mean(), 2)], (mode, p)
    x = se.pick(trades, "u21")
    for p, y in (("first", x[x.p != "rest"]), ("rest", x[x.p == "rest"])):
        assert D[p] == [round(y[y.u9][R].mean(), 2), round(y[~y.u9][R].mean(), 2)], p


def test_best_box_line_is_the_saved_trades(trades):
    for mode, b in _js("STACK_BEST").items():
        x = se.pick(trades, mode)
        y = x[(x.p == "lead10") & (x.k == "with")]
        assert y.groupby("sym")[R].sum().idxmax() == b["sym"]
        got = [y[y.date < "2022"][R].mean(), y[y.date >= "2022"][R].mean(), y[y.sym != b["sym"]][R].mean(), x[x.sym != b["sym"]][R].mean()]
        assert [round(v, 2) for v in got] == [b["old"], b["now"], b["without"], b["listWithout"]]


# ── The map ──────────────────────────────────────────────────────────────────
def test_best_box_first_and_untested_names_left_out():
    assert [t for t, _ in _js("stackSorted", RD, "undercuts")] == ["BEST", "UP", "NOPE"]


def test_lines_are_tomorrows_tested_entries():
    b = _js("stackLines", _it(), "breaks")
    assert len(b) == 1 and b[0]["p"] == 112.2 and b[0]["how"] == "over" and b[0]["atr"] == pytest.approx(.24)
    u = _js("stackLines", _it(c=105.0), "undercuts")
    assert [x["atr"] for x in u] == sorted(x["atr"] for x in u) and u[0]["label"] == "9EMA" and u[0]["how"] == "close over"
    assert _js("stackLineText", {"p": 101, "how": "dip under"}).startswith("dip under 101") and _js("stackLines", _it(up=0), "undercuts") == []


def test_card_opens_on_the_best_box_and_counts_names():
    h = _js("stackTodayHtml", RD, "undercuts", None, False)
    assert h.count('class="stack-cell') == 9 and re.search(r'data-cell="lead10\|with" aria-pressed="true"', h)
    assert 'data-sym="BEST"' in h and 'data-sym="NOPE"' not in h and "Moved to a better box tonight: UP" in h
    b = _js("STACK_GRID")["undercuts"]["lead10"]["with"]
    assert f"+{b[0]:.2f}R a trade over {b[1]} trades, whole list +{_js('STACK_ALL')['undercuts']:.2f}R" in h and "2 of 5 not placed" in h and "▶ Flip 3 charts" in h
    assert "Without VRT, its biggest: +0.61R, list +0.08R" in h and "winners +11.5R" in h
    assert 'data-sym="NOPE"' in _js("stackTodayHtml", RD, "breaks", "rest|own", False)
    assert "Prices end Dec 21" in _js("stackTodayHtml", RD, "breaks", None, True)


def test_card_without_data_or_names():
    assert _js("stackData", {"schema": 8}) is None and _js("stackTodayHtml", None, "breaks", None, False) == ""
    h = _js("stackTodayHtml", {**RD, "names": {"FAR": _it(ext=5)}}, "breaks", None, False)
    assert "No stock in this box tonight" in h and "Flip" not in h


def test_no_advice_or_broken_text():
    w = {"stack": RD}
    out = [_js("stackTodayHtml", RD, m, None, False) for m in ("breaks", "undercuts")] + [_js("stackCardHtml", t, waves=w) for t in RD["names"]] + [_js("stackChipHtml", t, waves=w) for t in RD["names"]]
    for h in out:
        text = re.sub(r"<[^>]+>", " ", h).lower()
        assert not any(k in text for k in ("skip", "avoid", "size down", "should", "nan", "undefined", "null"))


def test_chip_is_one_and_falls_back():
    w = {"stack": RD, "reclaims": {"first": {"BEST": "Telecom"}, "first_top": ["BEST"], "own": {"BEST": .1}}}
    c = _js("stackChipHtml", "BEST", waves=w)
    assert c.count("<span") == 1 and "#1 in industry · RS top 10 · with SPY" in c and "bg-emerald-700" in c
    assert "on its own" in _js("stackChipHtml", "NOPE", waves=w) and _js("stackChipHtml", "ELSE", waves=w) == ""
    old = _js("stackChipHtml", "BEST", waves={"reclaims": w["reclaims"]})
    assert "#1 in industry" in old and "Moves on its own" in old


def test_dip_line_only_after_a_close_under_the_9ema():
    assert _js("stackDipText", _it()) == "" and "+0.19R, straight down +0.51R" in _js("stackDipText", _it(u9=2)) and _js("stackDipText", _it(u9=2, up=0)) == ""


def test_moves_and_deck():
    assert _js("stackMove", _it(was=None), "breaks")["t"] == "new on the list" and _js("stackMove", _it(), "breaks") is None
    assert _js("stackMove", _it(l="mid", was=["lead10", "with"]), "breaks")["t"].startswith("▼")
    d = _js("stackDeck", RD, "breaks")
    assert [x["ticker"] for x in d] == ["BEST", "UP", "NOPE"] and [x["label"] for x in d[0]["levels"]] == ["Break", "Tested stop"]
