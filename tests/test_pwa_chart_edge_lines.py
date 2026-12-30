"""CHART-EDGE-LINES (2026-12-28): tonight's tested entries on a chart, in Node (docs/index.html `edgeChart`, `pcDaySoFar`)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"
_HARNESS = r"""
const fs = require('fs'), s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── RESTED-LEG (owner ask 2026-12-20)'), b = s.indexOf('    // ── RS-TODAY (2026-12-16)');
const gct = s.slice(s.indexOf('    const GAP_CHECKS_TESTED = {'), s.indexOf('    // Pure: gap_checks.json'));   // the gap trade's checks, defined with the Billboard signs
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const window = {}, state = {}, NYSE_HOLIDAYS = new Set(['2026-12-25']);
function guideInfoBtn(id) { return ''; }
function barsLastIsOpen(d, now) { return new Date(now).getUTCHours() < 21; }
const [fn, args] = JSON.parse(process.argv[2]);
if (fn === 'edgeChart' && args[3]) args[3] = new Date(args[3]);
const api = eval(['escapeHtml', 'nyseNextSession', 'nyseSessionOver', 'pcDaySoFar'].map(grabFn).join('') + gct + s.slice(a, b) + ';({ edgeChart, edgeLevels, pcDaySoFar, pcEdgeHtml, edges: () => Object.fromEntries(Object.entries(ebEdges()).map(([k, v]) => [k, v.vs ? v.vs("lead10|with") : null])), ids: () => EC_EDGES })');
console.log(JSON.stringify(api[fn](...args)));
"""
NOON, EVENING = "2026-12-28T17:00:00Z", "2026-12-28T22:00:00Z"
EDGES = {"st_u": "undercut", "st_b": "over", "lh3": "dip", "lhg": "dip", "em": "over", "fl": "over", "rc": "close", "rl": "close", "gs": "over", "gp": "gap"}


def _js(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def _row(e, lv, **k):
    return {"t": "ABC", "e": e, "tag": "lead10|with", "d": "2026-12-24", "c": 105.0, "st": "wait", "lv": lv, "left": 1, "gap": 0.3, **k}


def _board(*rows):
    return {"schema": 1, "date": "2026-12-24", "edges": {k: {"name": k, "entry": v} for k, v in EDGES.items()}, "rows": list(rows), "score": {}}


def _bars(h=106.0, lo=104.0, c=105.0, last="2026-12-28"):
    d = ["2026-12-23", "2026-12-24"] + ([last] if last > "2026-12-24" else [])
    return {"d": d, "h": [110, 110, h][:len(d)], "l": [101, 101, lo][:len(d)], "c": [105, 105, c][:len(d)]}


TWO = _board(_row("st_u", 103.0), _row("st_b", 107.0, s=103.0), _row("lh3", 103.02))


def test_one_line_per_price_with_every_name_it_has():
    got = _js("edgeChart", TWO, "ABC", _bars(), NOON)
    assert [(x["p"], x["label"]) for x in got["levels"]] == [(103.0, "Undercut / Tested stop"), (107.0, "Break")]
    assert [r["h"] for r in got["rows"]] == ["RS Top 30 undercut", "RS Top 30 break", "Leader pullback"]
    assert all(r["now"] == "" for r in got["rows"])


@pytest.mark.parametrize("bars,want", [
    (_bars(h=107.5), ["", "Traded over $107.00 today", ""]),
    (_bars(lo=102.0, c=102.5), ["Traded under $103.00 today, now under", "", "Traded under $103.02 today, now under"]),
    (_bars(lo=102.0, c=104.0), ["Traded under $103.00 today, now back above", "", "Traded under $103.02 today, now back above"]),
    (_bars(last="2026-12-24"), ["", "", ""]),       # the day before is never "today", however far it reached
])
def test_what_today_did_so_far(bars, want):
    assert [r["now"] for r in _js("edgeChart", TWO, "ABC", bars, NOON)["rows"]] == want


def test_fresher_five_minute_bars_win_over_the_daily_bar():
    day = _js("pcDaySoFar", {"tf": "5", "day": "2026-12-28", "npre": 1, "h": [120, 106, 107.5], "l": [90, 104, 104], "c": [100, 105, 106]})
    assert day == {"d": "2026-12-28", "h": 107.5, "l": 104, "c": 106}      # the premarket bar doesn't count
    assert _js("edgeChart", TWO, "ABC", _bars(), NOON, day)["rows"][1]["now"] == "Traded over $107.00 today"
    assert _js("pcDaySoFar", {"tf": "5", "day": "2026-12-28", "npre": 1, "h": [1], "l": [1], "c": [1]}) is None
    five = {"tf": "15", "day": "2026-12-28", "npre": 0, "s0": 1, "h": [120, 107.5], "l": [90, 104], "c": [100, 106]}
    assert _js("pcDaySoFar", five) == day                                  # 5D: its newest session only
    assert _js("pcDaySoFar", _bars()) is None                              # daily bars


@pytest.mark.parametrize("board,ticker,bars,now", [
    (TWO, "ABC", _bars(), EVENING),                                    # that session has closed
    (TWO, "ABC", _bars(last="2026-12-29"), NOON),                      # bars run past it: an old file
    (TWO, "ABC", {"d": ["2026-12-23"], "h": [1], "l": [1], "c": [1]}, NOON),   # bars end before the list's prices
    (TWO, "XYZ", _bars(), NOON),
    (TWO, "ABC", {**_bars(), "c": [52.5, 52.5, 52.0]}, NOON),          # a 2:1 split since the board
    (None, "ABC", _bars(), NOON),
    (_board(_row("st_u", 103.0, st="in"), _row("rc", 105.0, st="in", s=101.0), _row("rl", 105.0), _row("gs", 105.0)), "ABC", _bars(), NOON),
])
def test_draws_nothing(board, ticker, bars, now):
    assert _js("edgeChart", board, ticker, bars, now) is None


def test_every_edge_on_the_board_is_drawn_or_left_out_on_purpose():
    """A new edge needs a baseline to stand beside its R, and a place on the chart."""
    ids, edges = _js("ids"), _js("edges")
    assert set(edges) - set(ids) == {"rl", "rc", "gs", "gp"}
    for k in ids:
        r, base, who = edges[k][:3]
        assert r > base and who, k


@pytest.mark.parametrize("edge,tag", [("em", "5"), ("em", "6"), ("lhg", "3"), ("lhg", "4"), ("fl", "ma200"), ("lh3", ""), ("st_u", "lead|with"), ("st_b", "lead10|mid")])
def test_every_tag_reads_without_a_hole(edge, tag):
    row = _js("edgeChart", _board(_row(edge, 107.0, tag=tag)), "ABC", _bars(), NOON, None, True)["rows"][0]
    assert row["vs"].startswith("Tested +") and not re.search(r"undefined|NaN|null", json.dumps(row))


def test_dotted_tickers_match_the_boards_spelling():
    assert _js("edgeChart", _board({**_row("em", 107.0), "t": "BRK-B"}), "BRK.B", _bars(), NOON)["levels"][0]["label"] == "Break"


def test_words_carry_the_reads_high_note_and_no_advice():
    html = _js("pcEdgeHtml", _js("edgeChart", TWO, "ABC", _bars(h=107.5), NOON))
    text = re.sub(r"<[^>]+>", "", html)
    assert "reads too high" in text and "stop 0.1 ATR under that day's low" in text and "undefined" not in text and "NaN" not in text
    assert not re.search(r"\b(skip|avoid|buy|size|wait for)\b", text, re.I)


def test_the_row_shows_its_dated_result_for_this_market():
    b = _board(_row("lh3", 103.0))
    q = lambda z: {"date": b["date"], "below": 9.0, "zone": z}  # noqa: E731
    on, off, none = (_js("edgeChart", b, "ABC", _bars(), NOON, None, x)["rows"][0] for x in (q(True), q(False), None))
    assert "in its zone, as now" in on["dated"] and "outside its zone, as now" in off["dated"] and "zone" not in none["dated"] and "in 2008–17" in none["dated"]
    assert all("% won, winners +" in x["vs"] for x in (on, off, none))


def test_lines_join_the_ones_the_chart_already_has():
    ec = _js("edgeChart", TWO, "ABC", _bars(), NOON)["levels"]
    got = _js("edgeLevels", [{"p": 103.0, "label": "Prior-day low"}, {"p": 99.0, "label": "Tested stop"}], ec)
    assert [(x["p"], x["label"]) for x in got] == [(103.0, "Prior-day low / Tested stop"), (99.0, "Tested stop"), (107.0, "Break")]
    got = _js("edgeLevels", [{"p": 99.0, "label": "Tested stop"}], ec)
    assert got[1]["label"] == "Undercut / Tested stop (RS Top 30)"
