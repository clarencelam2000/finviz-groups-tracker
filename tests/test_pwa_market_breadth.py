"""
Market breadth card on Today (MARKET-BREADTH, 2026-12-21): pure helpers in docs/index.html.

Runs the page's own breadthIndexRowText() / breadthWashoutText() / breadthThrustText() /
breadthOverheatText() / breadthPricedNote() / breadthStaleNote() / deanfiLiveText() /
breadthChartSvg() / breadthCardHtml() under Node, extracted verbatim between their markers
(same approach as test_pwa_participation.py), so no browser is needed. Skipped without `node`.
Also checks the card against the real data/market/breadth.json.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
REAL = ROOT / "data" / "market" / "breadth.json"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const BASE = '';
const escapeHtml = v => String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const F = eval(
    grab('const BREADTH_URL', '    // ── end MARKET-BREADTH constants')
  + grab('const BREADTH_INDEX_ORDER', '    let _breadthP')
  + ';({breadthIndexRowText, breadthWashoutText, breadthThrustText, breadthOverheatText, breadthPricedNote, breadthStaleNote, deanfiLiveText, breadthChartSvg, breadthCardHtml, BREADTH_CHANGE_SESSIONS, BREADTH_RECENT_WASHOUT, BREADTH_DEANFI_MIN_STOCKS})');
const calls = JSON.parse(process.argv[2]);
console.log(JSON.stringify(calls.map(([fn, args]) => F[fn](...args))));
"""


def _run(*calls):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(list(calls))],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


CONST = {"washout_level": 20, "thrust_from": 20, "thrust_to": 60, "thrust_within": 15, "overheat_level": 80}


def _idx(**kw):
    b = {
        "label": "Nasdaq-100", "members": 101, "priced": 101,
        "dates": ["2026-12-%02d" % d for d in (10, 11, 12, 15, 16, 17, 18)],
        "p20": [50, 52, 55, 60, 62, 63, 64.4],
        "p50": [35.6, 30.7, 22.8, 26.7, 38.6, 41.0, 48.5],
        "p200": [50, 50, 50, 50, 50, 50, 50.5],
        "latest": {"date": "2026-12-18", "adv": 84, "dec": 17, "p20": 64.4, "p50": 48.5, "p200": 50.5},
        "washout": {"level": 20, "last_date": "2026-03-30", "sessions_since": 183, "low": 13.3,
                    "low_date": "2026-03-30", "start_date": "2026-03-26"},
        "thrust": {"from": 20, "to": 60, "within": 15, "last_date": "2026-04-15", "sessions_since": 172},
        "overheat": {"level": 80, "streak": 0},
    }
    b.update(kw)
    return b


def _deanfi(date="2026-12-21", total=503, gen="2026-12-21T19:45:00+00:00"):
    return {"metadata": {"generated_at": gen, "total_stocks_analyzed": total},
            "data": {"date": date,
                     "advances_declines": {"advances": 405, "declines": 97, "total_stocks": total},
                     "moving_averages": {"above_20_day_ma": {"percentage": 42.94},
                                         "above_50_day_ma": {"percentage": 43.14},
                                         "above_200_day_ma": {"percentage": 52.88}}}}


def test_row_text_has_readings_and_change():
    [t] = _run(["breadthIndexRowText", [_idx()]])
    # 5 sessions before the last of 7 values = index 1 (30.7 → 31%)
    assert t == "% above 50-day: 49% (5 sessions ago 31%) · 20-day 64% · 200-day 51% · 84 up / 17 down"


def test_row_text_short_history_and_missing():
    short = _idx(p50=[40, 48.5])
    [t, none] = _run(["breadthIndexRowText", [short]], ["breadthIndexRowText", [{"label": "x"}]])
    assert "sessions ago" not in t and t.startswith("% above 50-day: 49%")
    assert none == ""


def test_washout_old_recent_null():
    old = _idx()
    recent = _idx(washout={"level": 20, "last_date": "2026-12-10", "sessions_since": 6, "low": 12.0,
                           "low_date": "2026-12-08"})
    today = _idx(washout={"level": 20, "last_date": "2026-12-18", "sessions_since": 0, "low": 15.0,
                          "low_date": "2026-12-18"})
    none = _idx(washout={"level": 20, "last_date": None, "sessions_since": None, "low": None, "low_date": None,
                         "window_start": "2025-10-07", "window_sessions": 302})
    a, b, c, d, e = _run(["breadthWashoutText", [old, CONST]], ["breadthWashoutText", [recent, CONST]],
                         ["breadthWashoutText", [today, CONST]], ["breadthWashoutText", [none, CONST]],
                         ["breadthWashoutText", [{"label": "x"}, CONST]])
    assert a == {"text": "Last close under 20% above the 50-day: Mar 30, 183 sessions ago (low 13%)", "recent": False}
    assert b == {"text": "Last close under 20% above the 50-day: Dec 10, 6 sessions ago (low 12% on Dec 8)", "recent": True}
    assert c["recent"] is True and "Dec 18, the last close" in c["text"]
    assert d == {"text": "Last close under 20% above the 50-day: none since Oct 7, 2025", "recent": False}
    assert e is None


def test_washout_level_comes_from_constants():
    [a] = _run(["breadthWashoutText", [_idx(), dict(CONST, washout_level=15)]])
    assert a["text"].startswith("Last close under 15% above the 50-day")


def test_washout_recent_boundary():
    at = _idx(washout={"level": 20, "last_date": "2026-11-18", "sessions_since": 20, "low": 18, "low_date": "2026-11-18"})
    past = _idx(washout={"level": 20, "last_date": "2026-11-17", "sessions_since": 21, "low": 18, "low_date": "2026-11-17"})
    a, b = _run(["breadthWashoutText", [at, CONST]], ["breadthWashoutText", [past, CONST]])
    assert a["recent"] is True and b["recent"] is False


def test_thrust_text():
    none = _idx(thrust={"from": 20, "to": 60, "within": 15, "last_date": None, "sessions_since": None})
    a, b = _run(["breadthThrustText", [_idx(), CONST]], ["breadthThrustText", [none, CONST]])
    assert a == "Last thrust (under 20% to over 60% above the 50-day within 15 sessions): Apr 15, 172 sessions ago"
    assert b == ""


def test_overheat_text():
    a, b, c = _run(["breadthOverheatText", [_idx(overheat={"level": 80, "streak": 3}), CONST]],
                   ["breadthOverheatText", [_idx(overheat={"level": 80, "streak": 1}), CONST]],
                   ["breadthOverheatText", [_idx(), CONST]])
    assert a == "80%+ above the 50-day for 3 sessions"
    assert b == "80%+ above the 50-day for 1 session"
    assert c == ""


def test_priced_and_stale_notes():
    a, b, c, d, e = _run(["breadthPricedNote", [_idx(priced=99)]], ["breadthPricedNote", [_idx()]],
                         ["breadthStaleNote", [{"date": "2026-12-17"}, "2026-12-18"]],
                         ["breadthStaleNote", [{"date": "2026-12-18"}, "2026-12-18"]],
                         ["breadthStaleNote", [{"date": "2026-12-18"}, None]])
    assert a == "99 of 101 priced" and b == ""
    assert c == "Breadth stops at 12/17; the newest group data is 12/18"
    assert d == "" and e == ""


def test_deanfi_line_rules():
    a, b, c, d, e, f = _run(
        ["deanfiLiveText", [_deanfi(), "2026-12-18"]],                  # newer session → shown
        ["deanfiLiveText", [_deanfi(date="2026-12-18"), "2026-12-18"]],  # same session → hidden
        ["deanfiLiveText", [_deanfi(date="2026-12-17"), "2026-12-18"]],  # older → hidden
        ["deanfiLiveText", [_deanfi(total=300), "2026-12-18"]],          # few names priced → hidden
        ["deanfiLiveText", [None, "2026-12-18"]],
        ["deanfiLiveText", [_deanfi(), None]])
    assert a == "S&P 500 now (DeanFi, 2:45 PM ET): 43% above 50-day · 20-day 43% · 200-day 53% · 405 up / 97 down"
    assert b == c == d == e == f == ""


def test_deanfi_line_names_the_day_when_computed_on_another_day():
    [a] = _run(["deanfiLiveText", [_deanfi(gen="2026-12-22T14:00:00+00:00"), "2026-12-18"]])
    assert a.startswith("S&P 500 now (DeanFi, 12/22 9:00 AM ET):")


def test_chart_has_both_series_and_guides():
    doc = {"constants": CONST, "indices": {"ndx": _idx(), "spx": _idx(label="S&P 500")}}
    [svg, svg20, empty] = _run(["breadthChartSvg", [doc, "p50"]], ["breadthChartSvg", [doc, "p20"]],
                               ["breadthChartSvg", [{"indices": {}}, "p50"]])
    assert 'class="breadth-line-ndx"' in svg and 'class="breadth-line-spx"' in svg
    assert 'data-level="20"' in svg and 'data-level="80"' in svg
    assert "50-day" in svg and "20-day" in svg20
    assert empty == ""


def test_chart_breaks_on_null():
    doc = {"constants": CONST, "indices": {"ndx": _idx(p50=[30, None, 40, 41, 42, 43, 44])}}
    [svg] = _run(["breadthChartSvg", [doc, "p50"]])
    path = svg.split('class="breadth-line-ndx" d="')[1].split('"')[0]
    assert path.count("M") == 2 and "breadth-line-spx" not in svg


def test_card_on_real_file():
    doc = json.loads(REAL.read_text())
    newer = _deanfi(date="2099-01-02")
    [html, stale_html, live_html] = _run(
        ["breadthCardHtml", [doc, None, doc["date"], "p50"]],
        ["breadthCardHtml", [doc, None, "2099-01-01", "p50"]],
        ["breadthCardHtml", [doc, newer, doc["date"], "p50"]])
    assert "Market breadth" in html and "Nasdaq-100" in html and "S&amp;P 500" in html
    assert html.index('data-index="ndx"') < html.index('data-index="spx"')
    assert "breadth-line-ndx" in html and "breadth-line-spx" in html
    assert "breadth-stale" not in html and "breadth-stale" in stale_html
    assert "breadth-live" not in html and "S&amp;P 500 now (DeanFi" in live_html
    assert "NaN" not in html and "undefined" not in html
    for word in ("bullish", "bearish", "buy", "sell"):
        assert word not in html.lower()


def test_card_empty_without_indices():
    a, b = _run(["breadthCardHtml", [None, None, None, "p50"]], ["breadthCardHtml", [{"indices": {}}, None, None, "p50"]])
    assert a == "" and b == ""
