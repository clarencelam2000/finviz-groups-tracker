"""Tests for scripts/ai_brief.py (AI-BRIEF, 2026-12-14): the inputs of the AI "Daily brief"
and the figure/advice checks applied to every AI field.

The tape read must name the same state as the PWA's Today tab, so tape_series() is checked
against the page's own computeTapeSeries() run under Node (skipped without `node`).
"""

import json
import re
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ai_brief  # noqa: E402

INDEX = ROOT / "docs" / "index.html"


def _spy(moves, start=date(2026, 6, 1)):
    out, d = [], start
    for m in moves:
        while d.weekday() >= 5:
            d += timedelta(days=1)
        out.append({"date": d.isoformat(), "perf_day": m})
        d += timedelta(days=1)
    return out


# ---------------------------------------------------------------------------
# Tape parity with the PWA
# ---------------------------------------------------------------------------

def test_tape_constants_mirror_the_pwa():
    html = INDEX.read_text(encoding="utf-8")
    for name in ("TAPE_WINDOW", "TAPE_DIRECTIONAL_MIN", "TAPE_WIDE_MIN", "TAPE_MAX_SPAN_DAYS",
                 "TAPE_PART_CHANGE_SESSIONS"):
        m = re.search(rf"const {name} = ([0-9.]+);", html)
        assert m, name
        py = getattr(ai_brief, "BRIEF_PART_CHANGE_SESSIONS" if name == "TAPE_PART_CHANGE_SESSIONS" else name)
        assert float(m.group(1)) == float(py), name
    m = re.search(r"const TAPE_INDEX_TICKERS = \[([^\]]*)\]", html)
    assert tuple(re.findall(r"'([A-Z]+)'", m.group(1))) == ai_brief.BRIEF_INDEX_TICKERS


_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const fns = eval(
    grab('const TAPE_WINDOW', 'const TAPE_PART_CHANGE_SESSIONS')
  + grab('function pf(v)', '\n    }\n') + '\n}\n'
  + grab('function _dayDiff', '    // Pure: today')
  + ';({computeTapeSeries})');
const rows = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
console.log(JSON.stringify(fns.computeTapeSeries(rows)));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_tape_series_matches_pwa_on_real_benchmark_history(tmp_path):
    bench = pd.read_csv(ROOT / "data" / "benchmark" / "snapshots.csv", dtype=str)
    spy = bench[bench["ticker"] == "SPY"].drop_duplicates("date", keep="last").sort_values("date")
    rows = [{"date": r["date"], "perf_day": r["perf_day"]} for _, r in spy.iterrows()
            if pd.notna(r["perf_day"]) and r["perf_day"] != ""]
    f = tmp_path / "rows.json"
    f.write_text(json.dumps(rows))
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), str(f)],
                         capture_output=True, text=True, check=True)
    js = json.loads(res.stdout)
    py = ai_brief.tape_series([{"date": r["date"], "perf_day": float(r["perf_day"])} for r in rows])
    assert len(js) == len(py) > 30
    for a, b in zip(js, py):
        assert a["end"] == b["date"]
        assert a["quad"] == b["quad"], a["end"]
        assert a["net"] == pytest.approx(b["net"])


def test_tape_series_labels_a_one_way_fall_as_directional():
    calm = [0.3, -0.3] * 15
    rows = _spy(calm + [-1.5] * 10)
    s = ai_brief.tape_series(rows)
    assert s[-1]["quad"] == "trending" and s[-1]["net"] < 0
    st = ai_brief.tape_streak(s)
    assert st["n"] >= 1


def test_tape_series_too_short_is_empty():
    assert ai_brief.tape_series(_spy([0.1] * 9)) == []


def test_serialize_tape_names_direction_and_ma_distances():
    rows = _spy([0.3, -0.3] * 15 + [-1.5] * 10)
    bench = pd.DataFrame([{"date": r["date"], "ticker": "SPY", "perf_day": str(r["perf_day"]),
                           "perf_week": "-3", "perf_month": "-5", "sma20": "-2.76%",
                           "sma50": "-5.83%", "sma200": "1.20%",
                           "dist_52w_high": "781.62-9.77%"} for r in rows])
    out = ai_brief.serialize_tape(bench)
    assert "State: Trending down" in out
    assert "2.8% below its 20MA" in out and "1.2% above its 200MA" in out
    assert "9.8% below its 52-week high" in out


def test_serialize_tape_empty():
    assert "No benchmark data" in ai_brief.serialize_tape(pd.DataFrame())


# ---------------------------------------------------------------------------
# Participation
# ---------------------------------------------------------------------------

def test_participation_is_member_weighted_and_reports_change():
    data = {"dates": [f"2026-12-0{i}" for i in range(1, 8)],
            "baskets": {"A": {"n": 30, "b21": [60] * 6 + [30], "b10": [50] * 7},
                        "B": {"n": 10, "b21": [80] * 6 + [None], "b10": [None] * 7}}}
    t = ai_brief.participation_totals(data)
    assert t["p21"][0] == pytest.approx((60 * 30 + 80 * 10) / 40)
    assert t["p21"][-1] == pytest.approx(30)  # B missing that day: only A counts
    out = ai_brief.serialize_participation(data)
    assert "30% above their 21EMA" in out and "5 sessions earlier: 65%" in out


def test_participation_respects_as_of_and_empty():
    data = {"dates": ["2026-12-01", "2026-12-02"],
            "baskets": {"A": {"n": 1, "b21": [10, 90], "b10": [10, 90]}}}
    assert "10% above" in ai_brief.serialize_participation(data, as_of="2026-12-01")
    assert "No participation data" in ai_brief.serialize_participation({})


# ---------------------------------------------------------------------------
# Leadership + picks
# ---------------------------------------------------------------------------

def _deltas():
    return pd.DataFrame({
        "name": ["Alpha", "Beta", "Gamma"],
        "regime_short_long": [0.1, 0.5, -0.2],
        "rank_month": [2, 1, 3], "rank_quarter": [1, 3, 2], "rank_half": [1, 4, 2],
    })


def test_leadership_orders_rotation_and_leaders_with_pick_counts():
    snap = pd.DataFrame({"name": ["Alpha", "Beta", "Gamma"], "perf_week": [1.0, 2.0, -1.0],
                         "perf_month": [3.0, 4.0, -2.0]})
    out = ai_brief.serialize_leadership(snap, _deltas(), {"Beta": "Tech"}, {"Beta": (3, 1)})
    rot = out.split("Sustained")[0]
    assert rot.index("Beta (Tech)") < rot.index("Alpha")
    assert "3 picks (1 Focus)" in out and "1mo rank 1 of 3" in out
    lead = out.split("Sustained")[1]
    assert lead.index("Alpha") < lead.index("Gamma") < lead.index("Beta")


def test_leadership_missing_columns_does_not_crash():
    out = ai_brief.serialize_leadership(None, pd.DataFrame({"name": ["X"]}))
    assert out.startswith("GROUP LEADERSHIP")


def test_serialize_picks_clusters_earnings_extension_and_stale_note():
    picks = pd.DataFrame({
        "date": ["2026-12-10"] * 4, "ticker": ["AAA", "BBB", "CCC", "DDD"],
        "group": ["G1", "G1", "G2", "G3"],
        "Earnings": ["Dec 15/a", "Jan 30/b", "", "Dec 12/b"],
        "52W High": ["-3.00%", "-12.40%", "0.00%", "-1%"],
    })
    focus = pd.DataFrame({"ticker": ["AAA", "BBB", "CCC"], "group": ["G1", "G1", "G2"],
                          "list_category": ["rotation"] * 3,
                          "atr_ext_50": [1.0, 3.4, 0.2], "focus_score": [0.9, 0.8, 0.5]})
    out = ai_brief.serialize_picks(picks, focus, "2026-12-11", date(2026, 12, 11))
    assert "4 stocks from 3 industry groups; 3 are Focus candidates" in out
    assert "NOTE: this list is from 2026-12-10" in out
    assert "G1 2 (AAA, BBB)" in out
    assert "1. AAA: G1, score 90, 1.0 ATR above the 50MA, 3% below its 52-week high, earnings in 4 days" in out
    assert "Earnings within 10 days among the top 25 Focus: AAA (4d)." in out
    assert "More than 3 ATR above the 50MA among the top 25 Focus: BBB (3.4)." in out


def test_serialize_picks_without_focus_or_picks():
    assert "No picks list" in ai_brief.serialize_picks(pd.DataFrame(), None, "2026-12-11",
                                                       date(2026, 12, 11))
    picks = pd.DataFrame({"date": ["2026-12-11"], "ticker": ["A"], "group": ["G"]})
    out = ai_brief.serialize_picks(picks, pd.DataFrame(), "2026-12-11", date(2026, 12, 11))
    assert "NOTE" not in out and "Top" not in out


def test_build_brief_inputs_uses_data_dir_and_degrades_when_files_are_missing(tmp_path):
    out = ai_brief.build_brief_inputs(pd.DataFrame(), _deltas(), "2026-12-11", data_dir=tmp_path)
    assert "No benchmark data" in out and "No participation data" in out
    assert "No picks list" in out and "GROUP LEADERSHIP (3 industries)" in out


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def test_unmatched_figures_rounds_at_printed_precision():
    src = "momentum 0.717, rank 72 of 144, wk=-3.2%, 1,234 names"
    assert ai_brief.unmatched_figures("momentum 0.72 at rank 72, down 3.2%, 1,234", src) == []
    assert ai_brief.unmatched_figures("momentum 0.467", src) == ["0.467"]
    assert ai_brief.unmatched_figures("score 0.71", src) == ["0.71"]  # 0.717 rounds to 0.72


def test_figures_ignore_sp500_and_glued_identifiers():
    assert ai_brief.figures("beats the S&P 500 on 5 of 6") == ["5", "6"]
    assert ai_brief.figures("rs_slope2 and v3") == []
    assert ai_brief.figures("−3.2%") == ["3.2"]


def test_figure_check_shape():
    assert ai_brief.figure_check("up 2.5% and 7", "2.5 7") == {"figures": 2, "unmatched": []}
    assert ai_brief.figure_check("", "x") == {"figures": 0, "unmatched": []}


def test_advice_phrases_catch_advice_not_facts():
    assert ai_brief.advice_phrases("Traders should consider buying ABC") == ["buying", "consider", "should"]
    assert ai_brief.advice_phrases("Advertising Agencies lead Rotation; 31% above the 21EMA.") == []
    assert ai_brief.advice_phrases("set stops under the low") == ["stops"]


GOOD = ("- **Tape:** Trending down; SPY -3.2% over 10 sessions.\n"
        "- **Participation:** 31% above the 21EMA.\n- **Leadership:** Entertainment leads.\n"
        "- **Picks:** AMX tops Focus.\n- **Watch:** Nothing flagged.")
SRC = "SPY over the 10 sessions: -3.2%. 31% above their 21EMA"


def test_brief_problems_accepts_a_good_brief_and_names_each_problem():
    assert ai_brief.brief_problems(GOOD, SRC) == []
    bad = GOOD.replace("31%", "44%").replace("Nothing flagged", "consider trimming")
    probs = ai_brief.brief_problems(bad, SRC)
    assert any("44" in p for p in probs)
    assert any("consider" in p for p in probs)
    probs = ai_brief.brief_problems("- **Tape:** x", SRC)
    assert any("exactly 5 bullets" in p for p in probs)
    assert any("**Watch:**" in p for p in probs)
