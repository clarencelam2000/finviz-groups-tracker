"""
RS-TODAY / RS-FILTERS (2026-12-16): a card's day vs SPY's at the same moment, and the RS pick
filters (RS line high / before price, "Today vs SPY ≥ N pts").

Runs the page's own vsSpyToday() / vsSpyTodayRow() / passesPickFilters() / normalizePickFilters()
under Node, extracted verbatim from docs/index.html (same approach as test_pwa_pick_filters.py).
pickRsLine() is stubbed with a fixed ticker → state map (its own tests live in
test_pwa_rs_line_radar.py). Skipped when `node` isn't on PATH.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const input = JSON.parse(process.argv[2]);
const state = { taxonomy: null };
const RSL = input.rsl || {};
const pickRsLine = t => RSL[t] || null;
const [passes, norm, count, vs, vsRow, PICK_FILTER_RSL, multi] = eval(
    grab('    // ── SCREEN core', '    // ── end SCREEN core') +
    grab('function _pPct', 'function _pCapB').replace(/\n    function _pCapB[\s\S]*/, '')
  + grab('const LAUNCH_NEAR_HIGH_PCT', '// ── Guide')
  + grab('function launchIsTight', '    function _pCapB')
  + grab('function _pVolRaw', '    function fmtDollarVol')
  + grab('function focusDollarVol', '    // ATR as % of price')
  + grab('const EARNINGS_MONTH_ABBR', '    // Color only upcoming dates')
  + grab('function deriveRiskMetrics', '    // __buildRiskBasisContent')
  + grab('const PICK_FILTERS_KEY', '    function loadPickFilters')
  + grab('function vsSpyToday', '    // The EOD benchmark')
  + grab('function vsSpyTodayRow', '    function pickIndustryTemplate')
  + grab('function vsSpyMulti', '    // Card row')
  + ';[passesPickFilters, normalizePickFilters, pickFiltersActiveCount, vsSpyToday, vsSpyTodayRow, PICK_FILTER_RSL, vsSpyMulti]');
const out = { cases: {}, vs: {}, rows: {} };
for (const [k, c] of Object.entries(input.cases || {})) {
  const f = norm(c.f);
  out.cases[k] = { pass: passes(c.row, f, undefined, null), active: count(f) };
}
for (const [k, c] of Object.entries(input.vs || {})) out.vs[k] = vs(c[0], c[1], c[2]);
for (const [k, v] of Object.entries(input.rows || {})) out.rows[k] = vsRow(v);
out.multi = {};
for (const [k, c] of Object.entries(input.multi || {})) out.multi[k] = multi(c[0], c[1]);
out.normDefault = norm({});
out.normBadTf = norm({ vsSpyTf: 'year' });
out.norm = norm({ rsl: ['high', 'bogus', 'lead'], minVsSpy: '-1.5' });
out.labels = PICK_FILTER_RSL;
console.log(JSON.stringify(out));
"""

BENCH = {"date": "2026-12-16", "collected_at": "2026-12-16T15:07:00Z",
         "tickers": {"SPY": {"change": -1.27, "price": 688.57}, "QQQ": {"change": -0.83}}}


def _run(**inp):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(inp)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def test_vs_spy_today_is_the_points_gap_on_the_same_date():
    out = _run(vs={
        "up_on_down_day": ["0.73", "2026-12-16", BENCH],
        "pct_string": ["-2.27%", "2026-12-16", BENCH],
        "other_date": ["1", "2026-12-15", BENCH],
        "no_change": ["", "2026-12-16", BENCH],
        "no_bench": ["1", "2026-12-16", None],
        "no_spy": ["1", "2026-12-16", {"date": "2026-12-16", "tickers": {"QQQ": {"change": 1}}}],
    })["vs"]
    assert out["up_on_down_day"]["pp"] == pytest.approx(2.0)
    assert out["up_on_down_day"]["spy"] == -1.27
    assert out["up_on_down_day"]["at"] == "2026-12-16T15:07:00Z"
    assert out["pct_string"]["pp"] == pytest.approx(-1.0)
    # A bench file from another session date must never pair with today's card.
    assert out["other_date"] is None
    assert out["no_change"] is None and out["no_bench"] is None and out["no_spy"] is None


def test_vs_spy_today_row_shows_points_and_spy_move():
    out = _run(rows={"pos": {"pp": 2.04, "spy": -1.27}, "neg": {"pp": -0.5, "spy": 0.3}, "none": None})["rows"]
    assert "vs SPY today" in out["pos"] and "+2.0 pts" in out["pos"] and "SPY -1.3%" in out["pos"]
    assert "text-emerald-400" in out["pos"]
    assert "-0.5 pts" in out["neg"] and "SPY +0.3%" in out["neg"] and "text-red-400" in out["neg"]
    assert out["none"] == ""


def test_rs_line_filter_high_includes_before_price_lead_only_lead():
    rsl = {"AAA": "high", "BBB": "lead"}
    cases = {}
    for t in ["AAA", "BBB", "CCC"]:
        cases[f"high_{t}"] = {"row": {"Ticker": t}, "f": {"rsl": ["high"]}}
        cases[f"lead_{t}"] = {"row": {"Ticker": t}, "f": {"rsl": ["lead"]}}
    # Morning rows carry a lowercase `ticker`.
    cases["morning_row"] = {"row": {"ticker": "BBB"}, "f": {"rsl": ["lead"]}}
    out = _run(rsl=rsl, cases=cases)["cases"]
    assert out["high_AAA"]["pass"] and out["high_BBB"]["pass"] and not out["high_CCC"]["pass"]
    assert not out["lead_AAA"]["pass"] and out["lead_BBB"]["pass"] and not out["lead_CCC"]["pass"]
    assert out["morning_row"]["pass"]
    assert out["high_AAA"]["active"] == 1


def test_min_vs_spy_filter_allows_negative_floor_and_hides_missing():
    out = _run(cases={
        "above": {"row": {"_vsSpy": 1.5}, "f": {"minVsSpy": 1, "vsSpyTf": "day"}},
        "below": {"row": {"_vsSpy": 0.5}, "f": {"minVsSpy": 1, "vsSpyTf": "day"}},
        "neg_floor": {"row": {"_vsSpy": -0.4}, "f": {"minVsSpy": -0.5, "vsSpyTf": "day"}},
        "missing": {"row": {"_vsSpy": None}, "f": {"minVsSpy": -10, "vsSpyTf": "day"}},
        "off": {"row": {}, "f": {}},
    })
    c = out["cases"]
    assert c["above"]["pass"] and not c["below"]["pass"] and c["neg_floor"]["pass"]
    assert not c["missing"]["pass"], "no SPY read can't confirm the floor -> hidden"
    assert c["off"]["pass"] and c["off"]["active"] == 0
    assert out["norm"]["rsl"] == ["high", "lead"]
    assert out["norm"]["minVsSpy"] == -1.5
    assert out["labels"] == {"high": "RS line high", "lead": "RS high before price"}


_SORT_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const i = s.indexOf('function sortMorningEntries'), j = s.indexOf('// Sort-mode pill row', i);
const ATR_FROM_LOD_CLEAN = 0.6;
const sortMorningEntries = eval('(' + s.slice(i, j).trim().replace(/\/\/[^\n]*$/, '') + ')');
const es = JSON.parse(process.argv[2]);
console.log(JSON.stringify(sortMorningEntries(es, 'vs_spy').map(e => e.r.ticker)));
"""


def test_morning_vs_spy_sort_is_highest_first_and_no_read_last():
    es = [{"r": {"ticker": "B"}, "vsSpy": {"pp": 0.5}}, {"r": {"ticker": "A"}, "vsSpy": None},
          {"r": {"ticker": "C"}, "vsSpy": {"pp": 2.0}}, {"r": {"ticker": "D"}, "vsSpy": {"pp": -1}},
          {"r": {"ticker": "E"}}]
    res = subprocess.run(["node", "-e", _SORT_HARNESS, str(INDEX), json.dumps(es)],
                         capture_output=True, text=True, check=True)
    assert json.loads(res.stdout) == ["C", "B", "D", "A", "E"]


def test_vs_spy_filter_window_defaults_to_1m_and_reads_its_own_field():
    """RS-TF (owner 2026-12-16): the vs SPY filter reads 1M by default; 1D/1W on request."""
    row = {"_vsSpy": 3.0, "_vsSpyW": -1.0, "_vsSpyM": 0.5}
    out = _run(cases={
        "default_month_pass": {"row": row, "f": {"minVsSpy": 0}},
        "default_month_fail": {"row": row, "f": {"minVsSpy": 1}},
        "week_fail": {"row": row, "f": {"minVsSpy": 0, "vsSpyTf": "week"}},
        "day_pass": {"row": row, "f": {"minVsSpy": 2, "vsSpyTf": "day"}},
        "month_missing": {"row": {"_vsSpy": 5}, "f": {"minVsSpy": -10}},
        "tf_only": {"row": {}, "f": {"vsSpyTf": "week"}},
    })
    c = out["cases"]
    assert c["default_month_pass"]["pass"] and not c["default_month_fail"]["pass"]
    assert not c["week_fail"]["pass"] and c["day_pass"]["pass"]
    assert not c["month_missing"]["pass"]
    assert c["tf_only"]["pass"] and c["tf_only"]["active"] == 0, "the window alone is not a filter"
    assert out["normDefault"]["vsSpyTf"] == "month" and out["normBadTf"]["vsSpyTf"] == "month"


def test_vs_spy_multi_is_perf_minus_spy_on_the_same_date():
    spy = {"date": "2026-12-15", "week": -2.0, "month": 1.5}
    out = _run(multi={
        "ok": [{"date": "2026-12-15", "Perf Week": "1.0%", "Perf Month": "4.5%"}, spy],
        "other_date": [{"date": "2026-12-12", "Perf Week": "1", "Perf Month": "1"}, spy],
        "blank": [{"date": "2026-12-15", "Perf Week": "", "Perf Month": "-"}, spy],
        "no_spy": [{"date": "2026-12-15", "Perf Month": "1"}, None],
    })["multi"]
    assert out["ok"]["_vsSpyW"] == pytest.approx(3.0) and out["ok"]["_vsSpyM"] == pytest.approx(3.0)
    assert out["other_date"] == {"_vsSpyW": None, "_vsSpyM": None}
    assert out["blank"] == {"_vsSpyW": None, "_vsSpyM": None}
    assert out["no_spy"] == {"_vsSpyW": None, "_vsSpyM": None}
