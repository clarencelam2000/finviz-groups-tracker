"""ENGINE-RULES + PRECLOSE-CLOSE-EXITS (owner 2026-12-23, #670): the app describes the rules the worker runs.

Node-only: the functions are pure and extracted by name from docs/index.html.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ADVANCE = (ROOT / "worker-positions/src/advance.js").read_text()
FUNCS = ["escapeHtml", "posDerive", "posPrecloseRank", "posPrecloseLinesHtml", "posPrecloseItemHtml"]
HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('    const TOP_RS_ENGINE_PRESET'), b = src.indexOf('    window.ws5SetTopRsRule');
let code = src.slice(a, b) + "const fmtPerSh = v => '$' + v.toFixed(2);\n";
for (const c of ['POS_PRECLOSE_SEVERITY_META', 'POS_EXIT_REASON_LABEL']) { const i = src.indexOf('    const ' + c); code += src.slice(i, src.indexOf('};', i) + 3); }
for (const n of JSON.parse(process.argv[2])) { const i = src.indexOf('\n    function ' + n + '('); if (i < 0) throw new Error('missing ' + n);
  const one = src.slice(i + 1, src.indexOf('\n', i + 1)); code += one.trimEnd().endsWith('}') ? one + '\n' : src.slice(i, src.indexOf('\n    }\n', i) + 7); }
const [fn, args] = JSON.parse(process.argv[3]);
console.log(JSON.stringify(new Function(code + '; return ' + fn)()(...args) ?? null));
"""
ROW = {"state": "managing", "entry_price": 100, "initial_stop": 90, "current_stop": 90, "profit_floor": 90,
       "initial_qty": 60, "remaining_qty": 60, "caution_flag": 0, "peak_r": 0.6, "meta": {}}
TOP = {"config": {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none"}}
SWITCH = {"config": {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none", "WIDEN_TRAIL_BASIS": False, "BREAKEVEN_R": 999,
                     "TRIM_START_ATR": 999, "SEVERE_BREAKDOWN_ATR": 999, "EXIT_SWITCH_R": 5}}


def _js(expr, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", HARNESS, str(ROOT / "docs/index.html"), json.dumps(FUNCS), json.dumps([expr, args])],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_defaults_mirror_the_worker_engine():
    for k, v in _js("() => POS_ENGINE_DEFAULTS").items():
        raw = re.search(rf"^\s*{k}:\s*([^,]+),", ADVANCE, re.M).group(1)
        assert json.loads(raw) == v, k


def test_rule_lines_for_a_standard_trade():
    lines = _js("posExitRuleLines", {**ROW, "caution_flag": 1})
    assert lines == [
        "Stop 90.00: exits when touched",
        "A close below the 50-day; a touch does nothing",
        "Down 3 ATR or more in one day, close to close",
        "High reaches +3R (130.00): stop to entry, trim about 15% suggested",
        "Trim 10% at 7 ATR above the 50-day, and at each ATR after",
    ]
    own = {**ROW, "caution_flag": 1, "meta": {"config": {"TWO_CLOSE_EXIT": 2}}}
    assert "2 closes in a row below the 20-day (now 1); a touch does nothing" in _js("posExitRuleLines", own)
    done = {**ROW, "profit_floor": 100, "current_stop": 100}
    assert "Stop is at entry" in _js("posExitRuleLines", {**done, "peak_r": 3.2})
    assert "Stop is at entry; at +3R (130.00) trim about 15% suggested" in _js("posExitRuleLines", {**done, "peak_r": 1.4})  # the old +1R rule


def test_rule_lines_follow_the_presets():
    top = " | ".join(_js("posExitRuleLines", {**ROW, "meta": TOP, "caution_flag": 4}))
    assert "20-day" not in top and "+3R" in top and "below the 50-day" in top
    assert _js("posExitRuleLines", {**ROW, "meta": SWITCH}) == [
        "Stop 90.00: exits when touched", "A close below the 20-day until +5R, then a close below the 50-day"]


def test_trim_suggestion_once_at_3r_until_sales_are_recorded():
    assert _js("posTrimSuggestion", ROW) is None
    up = {**ROW, "peak_r": 3.1}
    assert _js("posTrimSuggestion", up) == {"r": 3, "pct": 15, "qty": 9}
    assert _js("posTrimSuggestion", {**up, "sales": {"trims": []}}) is None      # "no early sales" is an answer too
    assert _js("posTrimSuggestion", {**up, "meta": SWITCH}) is None
    assert _js("posTrimSuggestion", {**up, "initial_qty": 3})["qty"] == 1
    early = {**up, "story": {"trim_suggested": "2026-12-10"}, "sales": {"trims": [["2026-12-04", 110, 5]], "trims_date": "2026-12-04"}}
    assert _js("posTrimSuggestion", early)["qty"] == 9                              # a sale from before +3R isn't the answer
    assert _js("posTrimSuggestion", {**early, "sales": {"trims": [], "trims_date": "2026-12-10"}}) is None


def test_an_exit_on_an_old_trailed_stop_is_named():
    p = {**ROW, "state": "closing", "current_stop": 98, "exit_reason": "stop_hit"}
    assert _js("posOldRuleStop", p) == 90
    assert _js("posOldRuleStop", {**p, "current_stop": 90}) is None               # the real first stop
    assert _js("posOldRuleStop", {**p, "exit_reason": "close_below_50ma"}) is None


def test_stop_back_at_the_first_one_is_a_to_do_only_if_the_broker_had_another():
    assert _js("posDerive", {**ROW, "stop_ack_value": None})["pending"] is False
    assert _js("posDerive", {**ROW, "stop_ack_value": 98})["pending"] is True
    assert _js("posDerive", {**ROW, "stop_ack_value": 90})["pending"] is False
    # Once an own stop was recorded: following the app at 98 → lower it; your own tighter 98 → nothing to do.
    b = {"at": 98, "fresh": False, "stops": []}
    assert _js("posDerive", {**ROW, "stop_ack_value": 98, "broker": {**b, "own": False}})["pending"] is True
    assert _js("posDerive", {**ROW, "stop_ack_value": 98, "broker": {**b, "own": True}})["pending"] is False


@pytest.mark.parametrize("signal,phrase", [
    ("close_below_50ma", "close below the 50MA"), ("close_below_20ma", "close below the 20MA"),
    ("two_close_below_20ma", "2nd close in a row below the 20MA"), ("severe_breakdown", "Down 3 ATR or more on the day")])
def test_every_close_type_exit_reads_as_decided_at_the_close(signal, phrase):
    html = _js("posPrecloseItemHtml", {"ticker": "ABC", "category": "exit", "severity": "close", "signal": signal, "price": 99.5, "ref_level": 100})
    assert phrase in html and "At the close" in html and "The close decides this exit" in html and "99.50" in html


def test_trim_and_unchecked_lines():
    html = _js("posPrecloseLinesHtml", [{"category": "trim", "ticker": "UP", "at_r": 3, "pct": 0.15, "qty": 9},
                                        {"category": "unchecked", "ticker": "GAP", "missing": "moving averages"}])
    assert "reached +3R" in html and "15% (9 sh)" in html and "no moving averages in the quote" in html
    assert _js("posPrecloseLinesHtml", []) == ""
