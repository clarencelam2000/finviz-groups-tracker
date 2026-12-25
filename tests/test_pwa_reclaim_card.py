"""RECLAIM-CARD (2026-12-23) PWA helpers in Node, no browser: Today's card, the watch order, the chart deck and the
Picks "#1 in industry" chip."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"
RERUN = json.loads((INDEX.parents[1] / "knowledge" / "dated_universe" / "top_rs.json").read_text())["dated"]      # companies as they were (DATED-UNIVERSE-RERUN)


def _R(v):
    return ("" if abs(v) < .005 else "−" if v < 0 else "+") + f"{abs(v):.2f}R"
_HARNESS = r"""
const s = require('fs').readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── RECLAIM-CARD (owner yes'), b = s.indexOf('    // ── STACKED-EDGES (owner ask');
const grab = f => { const i = s.indexOf('\n    function ' + f + '('); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const oneLine = f => { const i = s.indexOf('    function ' + f + '('); return s.slice(i, s.indexOf('\n', i) + 1); };
const [fn, args, waves] = JSON.parse(process.argv[2]);
if (fn === 'reclaimChart') args[3] = new Date(args[3] || '2026-12-23T15:00:00Z');
const state = { radarWaves: waves };
const guideInfoBtn = id => '<i data-guide="' + id + '"></i>';
const api = eval(s.match(/const EARLY_YEARS = \{[\s\S]*?\};/)[0] + grab('escapeHtml') + oneLine('_rlDay') + s.slice(s.indexOf('    const NYSE_HOLIDAYS = '), s.indexOf('    // Local-calendar date ->')) + grab('barsLastIsOpen') + grab('nyseNextSession') + grab('nyseSessionOver') + s.slice(a, b) + ';({reclaimTodayHtml, reclaimDeck, reclaimChart, reclaimData, indFirstChipHtml, ownMovesChipHtml, reclaimLevel, RECLAIM_WATCH_SHOWN})');
console.log(JSON.stringify(typeof api[fn] === 'function' ? api[fn](...args) : api[fn]));
"""
ITEM = {"rs": 96, "left": 2, "ind": "Apparel Retail", "c": 179.5, "dv": 268, "ma": "e9", "n": 1, "both": 0, "stop": 177.08, "sa": .31, "on": 0}
W = {"rs": 97, "left": 3, "ind": "X", "c": 10, "dv": 20, "lv": {"e21": [10.5, 2], "e9": [10.2, 4]}, "gap": .4}
RD = {"date": "2026-12-22", "items": {"ANF": ITEM}, "watch": {f"W{k}": {**W, "gap": 1 - k / 10} for k in range(8)},
      "first": {"BRK-B": "Insurance - Diversified"}}


def _js(fn, *args, waves=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), waves])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_card_lists_reclaims_then_the_nearest_watch_names():
    h = _js("reclaimTodayHtml", RD, False)
    assert "back above 9EMA" in h and "1d under · RS 96 · low 177.08" in h and "Dec 22 close" in h
    assert h.count('class="today-reclaim-name') == 1 + _js("RECLAIM_WATCH_SHOWN") and "Show all 8" in h
    assert h.index('data-sym="W7"') < h.index('data-sym="W6"')          # nearest first
    assert "over 10.20" in h and "9EMA · 0.3 ATR away" in h               # the lower average is met first
    assert _js("reclaimTodayHtml", RD, True).count('class="today-reclaim-name') == 9


def test_card_shows_the_result_beside_its_baseline_and_no_advice():
    h = _js("reclaimTodayHtml", RD, False)
    c = RERUN["RECLAIM_HISTORY"]
    assert f"{_R(c['r'])}</b> a trade, against {_R(c['base'])}" in h and f"{_R(c['r22'])} against {_R(c['base22'])}" in h and f"{_R(c['open'])} against {_R(c['openBase'])}" in h
    assert "stop at the day's low, the app's exits" in h
    assert not any(w in h.lower() for w in ("skip", "avoid", "size", "should", "nan", "undefined"))


def test_empty_night_and_missing_block():
    h = _js("reclaimTodayHtml", {"date": "2026-12-22", "items": {}, "watch": {}}, False)
    assert "None closed back above at this close" in h and "Flip" not in h and "Show all" not in h
    assert _js("reclaimTodayHtml", None, False) == "" and _js("reclaimData", {"schema": 8}) is None


def test_chart_deck_leaves_the_line_to_the_chart():
    d = _js("reclaimDeck", RD)
    assert d[0]["ticker"] == "ANF" and d[1]["ticker"] == "W7" and len(d) == 9 and not any(x["levels"] for x in d)


def test_every_chart_draws_the_stop_or_the_price_to_close_over():
    days = ["2026-12-21", "2026-12-22"]
    back = _js("reclaimChart", RD, "anf", days)
    assert back["level"]["p"] == 177.08 and back["level"]["label"] == "Tested stop" and "after 1 close under. Tested stop" in back["text"]
    soon = _js("reclaimChart", RD, "W7", days + ["2026-12-23"])      # the session the price is for
    assert soon["level"]["p"] == 10.2 and soon["level"]["label"] == "Close over 9EMA"
    assert "4 closes under the 9EMA on Dec 22" in soon["text"] and soon["text"].endswith("next close over 10.20")
    assert _js("reclaimChart", RD, "W7", days, "2026-12-23T21:01:00Z") is None      # that session has closed, even on older bars
    assert _js("reclaimChart", RD, "ANF", days + ["2026-12-23"], "2026-12-23T21:01:00Z")["level"]["p"] == 177.08
    cap = {**RD, "watch": {"BRK-B": {**W, "cap": 11}}}
    assert _js("reclaimChart", cap, "BRK.B", days)["text"].endswith("over 10.20, under 11.00")


def test_chart_draws_nothing_for_other_stocks_or_an_old_radar():
    assert _js("reclaimChart", RD, "XYZ", ["2026-12-22"]) is None and _js("reclaimChart", None, "ANF", ["2026-12-22"]) is None
    assert _js("reclaimChart", RD, "ANF", ["2026-12-22", "2026-12-23", "2026-12-24"]) is None


def test_industry_chip_only_for_tonights_list_leaders():
    I = RERUN["IND_FIRST_HISTORY"]  # noqa: E741
    h = _js("indFirstChipHtml", "brk.b", waves={"reclaims": RD})
    assert "#1 in industry" in h and "Insurance - Diversified" in h and _R(I["r"]) in h and _R(I["rest"]) in h
    assert "RS top 10</span>" not in h and _R(I["top"]) in h                # a file from before first_top
    assert "#1 in industry · RS top 10</span>" in _js("indFirstChipHtml", "brk.b", waves={"reclaims": {**RD, "first_top": ["BRK-B"]}})
    assert "RS top 10</span>" not in _js("indFirstChipHtml", "brk.b", waves={"reclaims": {**RD, "first_top": []}})
    assert _js("indFirstChipHtml", "ANF", waves={"reclaims": RD}) == "" and _js("indFirstChipHtml", "ANF", waves=False) == ""


def test_own_moves_chip_shows_the_number_and_both_results():
    h = _js("ownMovesChipHtml", "brk.b", waves={"reclaims": {**RD, "own": {"BRK-B": -0.04}}})
    assert ">Moves on its own −0.04</span>" in h and "−0.04 correlation" in h and (lambda o: f"{_R(o['brk'])} a trade ({o['nBrk']:,}), the rest {_R(o['brkRest'])}")(RERUN["OWN_MOVES_HISTORY"]) in h
    assert "NaN" not in h and "0.00 correlation" in _js("ownMovesChipHtml", "A", waves={"reclaims": {**RD, "own": {"A": 0}}})
    assert _js("ownMovesChipHtml", "ANF", waves={"reclaims": {**RD, "own": {"BRK-B": .1}}}) == ""
    assert _js("ownMovesChipHtml", "ANF", waves={"reclaims": RD}) == "" and _js("ownMovesChipHtml", "ANF", waves=False) == ""


def test_card_says_when_prices_are_behind_and_shows_the_upper_limit():
    rd = {**RD, "watch": {"AA": {**W, "cap": 11}}}
    assert "over 10.20, under 11.00" in _js("reclaimTodayHtml", rd, False)
    assert "Prices end Dec 22" in _js("reclaimTodayHtml", rd, False, True) and "Prices end" not in _js("reclaimTodayHtml", rd, False, False)
