"""
Market tape history, index rows and participation totals (TAPE-5) in docs/index.html.

Runs the page's own computeTapeSeries() / computeMarketTape() / tapeStreak() / tapeLabel() /
computeIndexRows() / computeParticipationTotals() under Node, extracted verbatim (same approach
as test_pwa_participation.py), so no browser is needed. Skipped without `node`.
"""

import json
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const window = {};
const fns = eval(
    grab('const TAPE_LEADERS_N', '\n', 0) + ';'
  + grab('const TAPE_WINDOW', 'const TAPE_PART_CHANGE_SESSIONS') + 'const TAPE_PART_CHANGE_SESSIONS = 5;'
  + grab('function pf(v)', '\n    }\n') + '\n}\n'
  + grab('function _dayDiff', '    // TAPE-5 history strip')
  + ';({computeTapeSeries, computeMarketTape, tapeStreak, tapeLabel, computeIndexRows, computeParticipationTotals})');
const inp = JSON.parse(process.argv[2]);
const out = {};
for (const [k, [fn, ...args]] of Object.entries(inp)) out[k] = fns[fn](...args);
console.log(JSON.stringify(out));
"""


def _run(calls):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(calls)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _spy(moves, start=date(2026, 6, 1)):
    out, d = [], start
    for m in moves:
        while d.weekday() >= 5:
            d += timedelta(days=1)
        out.append({"date": d.isoformat(), "perf_day": str(m)})
        d += timedelta(days=1)
    return out


def test_series_last_equals_market_tape_and_is_point_in_time():
    rows = _spy([0.5, -0.4, 0.3, -0.2, 0.6, -0.5, 0.4, -0.3, 0.2, -0.1] * 4 + [-1.0] * 10)
    out = _run({"s": ["computeTapeSeries", rows], "t": ["computeMarketTape", rows],
                "early": ["computeTapeSeries", rows[:20]]})
    s, t = out["s"], out["t"]
    assert len(s) == len(rows) - 9
    assert s[-1] == t
    # A past read only uses data up to that day: the same as computing on the truncated rows.
    assert s[10] == out["early"][10]
    # Ten straight -1% days: one direction, wide vs the quiet history, net negative.
    assert t["quad"] == "trending" and t["net"] < 0 and t["direction"] > 0.9  # compounding: 9.56% net over a 10% path


def test_label_names_direction_for_directional_states():
    out = _run({
        "down": ["tapeLabel", {"quad": "trending", "net": -3.2}],
        "up": ["tapeLabel", {"quad": "drifting", "net": 1.1}],
        "chop": ["tapeLabel", {"quad": "choppy", "net": -3.0}],
        "none": ["tapeLabel", {"quad": None, "net": 0}],
    })
    assert out == {"down": "Trending down", "up": "Drifting up", "chop": "Choppy", "none": "No read"}


def test_streak_counts_current_and_previous_state():
    q = lambda x: {"quad": x, "end": x}  # noqa: E731
    series = [q("quiet"), {"quad": "choppy", "end": "a"}, {"quad": "choppy", "end": "b"},
              {"quad": "choppy", "end": "c"}, {"quad": "trending", "end": "d"}, {"quad": "trending", "end": "e"}]
    out = _run({"st": ["tapeStreak", series], "one": ["tapeStreak", series[:1]], "empty": ["tapeStreak", []]})
    assert out["st"] == {"quad": "trending", "n": 2, "since": "d", "prev": {"quad": "choppy", "n": 3}}
    assert out["one"]["prev"] is None and out["one"]["n"] == 1
    assert out["empty"] is None


def test_index_rows_parse_finviz_quote_text():
    latest = {
        "SPY": {"date": "2026-12-11", "price": "705.29", "perf_day": "0.25", "perf_week": "-3.13",
                "sma20": "-2.76%", "sma50": "-5.83%", "sma200": "-4.09%", "dist_52w_high": "781.62-9.77%"},
        "QQQ": {"date": "2026-12-10", "perf_day": "1.2", "perf_week": "", "sma20": "", "sma50": "",
                "sma200": "", "dist_52w_high": ""},   # backfilled row: quote fields blank
    }
    out = _run({"r": ["computeIndexRows", latest, ["SPY", "QQQ", "IWM"]]})["r"]
    assert [r["ticker"] for r in out] == ["SPY", "QQQ"]  # missing ticker dropped
    spy, qqq = out
    assert (spy["sma20"], spy["sma50"], spy["sma200"], spy["offHigh"]) == (-2.76, -5.83, -4.09, -9.77)
    assert spy["day"] == 0.25 and spy["week"] == -3.13
    assert qqq["sma20"] is None and qqq["offHigh"] is None and qqq["week"] is None


def test_participation_totals_weight_by_members_and_skip_nulls():
    data = {"dates": ["d1", "d2"], "baskets": {
        "A": {"n": 30, "b21": [100, None], "b10": [50, 40]},
        "B": {"n": 10, "b21": [0, 20], "b10": [None, 0]},
    }}
    out = _run({"p": ["computeParticipationTotals", data], "e": ["computeParticipationTotals", None]})
    p = out["p"]
    assert p["names"] == 40
    assert p["p21"] == [75, 20]          # (100*30 + 0*10) / 40; then B alone
    assert p["p10"] == [50, 30]          # A alone; then (40*30 + 0*10) / 40
    assert out["e"] == {"dates": [], "p21": [], "p10": [], "names": 0}
