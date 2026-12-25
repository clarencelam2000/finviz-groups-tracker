"""TOP-RS-SCORE / MARKET-REMINDERS / LAB-V2 pure PWA helpers (Node, no browser): topRsChecks + chip,
marketReminderHtml + Webster text, labInline / labToneHtml / labBarChartSvg / labSectionHtml."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const a = s.indexOf('    // ── TOP-RS-SCORE (owner yes'), b = s.indexOf('    // ── MARKET-STATE (2026-12-17)');
const c = s.indexOf('    const LAB_WRAP_CHARS'), d = s.indexOf('    window.openLab = ');
if (a < 0 || b < 0 || c < 0 || d < 0) throw new Error('block');
const [fn, args, ctx] = JSON.parse(process.argv[2]);
const state = { trendData: ctx.trend || null, picksData: ctx.picks || null, marketState: ctx.ms || null };
function templateRadarData() { return ctx.mkt || null; }
function templateMarketSeries(x) { return x; }  // stub: ctx.mkt is already {tt, ok}
function trendFor(t) { const d = state.trendData; return d && d.tickers ? d.tickers[String(t).toUpperCase()] || null : null; }
const ecd = s.match(/const EARNINGS_CAUTION_DAYS\s*= [^;]+;/)[0];
const rs = s.slice(s.indexOf('    function rsDvolFmt('), s.indexOf('    function rsDvolText('));
const api = eval(ecd + grabFn('_pF') + grabFn('_pVolRaw') + grabFn('focusDollarVol') + grabFn('escapeHtml') + grabFn('pickRowGroup') + rs
  + s.slice(a, b) + s.slice(c, d)
  + ';({topRsTiebreaks, marketTemplateChange, topRsChecks, topRsChipHtml, topRsChecklistBlockHtml, topRsIndustryCount, marketReminderHtml, websterShort, websterDetail, labInline, labToneHtml, labBarChartSvg, labSectionHtml, labHtml, labExamplesHtml, labAddedLabel, labSectionsHtml, labList})');
console.log(JSON.stringify(api[fn](...args)));
"""


def _js(fn, *args, **ctx):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), ctx])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


GOOD = {"rs": 99, "dvol20_m": 312.0, "adr20_pct": 4.2, "uar_any": True, "stop_pct": 1.6, "ext21_atr": 0.9,
        "first21": False, "top_rs_days20": 6}


def _by(res):
    return {c["key"]: c["pass"] for c in res["checks"]}


# ── topRsChecks ────────────────────────────────────────────────────────────────────────────────
def test_all_six_pass():
    res = _js("topRsChecks", {}, GOOD, 2)
    assert res["passed"] == 6 and res["available"] == 6
    assert set(_by(res).values()) == {True}


def test_each_check_can_fail():
    cases = {"rs": {"rs": 97}, "dvol": {"dvol20_m": 142}, "adr": {"adr20_pct": 2.9}, "stop": {"stop_pct": 0.8},
             "ext21": {"ext21_atr": 0.3}, "crowd": {"top_rs_days20": 17}}
    for key, patch in cases.items():
        res = _js("topRsChecks", {}, {**GOOD, **patch}, 2)
        assert _by(res)[key] is False and res["passed"] == 5, key
    assert _by(_js("topRsChecks", {}, GOOD, 3))["crowd"] is False   # 3 in the industry = crowded


def test_stop_check_not_applicable_without_a_uar():
    res = _js("topRsChecks", {}, {**GOOD, "uar_any": False}, 1)
    assert _by(res)["stop"] is None and res["available"] == 5 and res["passed"] == 5
    assert "no U&R today" in [c for c in res["checks"] if c["key"] == "stop"][0]["detail"]


def test_first_pullback_counts_for_the_21ema_check():
    res = _js("topRsChecks", {}, {**GOOD, "ext21_atr": -0.2, "first21": True}, 1)
    assert _by(res)["ext21"] is True


def test_boundaries_are_inclusive():
    res = _js("topRsChecks", {}, {**GOOD, "rs": 98, "dvol20_m": 175, "adr20_pct": 3, "stop_pct": 1, "ext21_atr": 0.45,
                                  "top_rs_days20": 16}, 2)
    assert res["passed"] == 6
    assert _by(_js("topRsChecks", {}, {**GOOD, "top_rs_days20": 17}, 2))["crowd"] is False


def test_missing_data_is_not_counted_and_no_trend_is_null():
    assert _js("topRsChecks", {}, None, 1) is None
    res = _js("topRsChecks", {}, {"rs": 99}, None)
    assert res["available"] == 1 and res["passed"] == 1
    assert _by(res)["dvol"] is None and _by(res)["adr"] is None and _by(res)["crowd"] is None


def test_dvol_falls_back_to_the_picks_row():
    row = {"Price": "50", "Avg Volume": "4M"}
    res = _js("topRsChecks", row, {**GOOD, "dvol20_m": None}, 1)
    assert _by(res)["dvol"] is True      # 50 × 4M = $200M/day


# ── chip + block ───────────────────────────────────────────────────────────────────────────────
def _ctx(trend_entry, rows=None):
    return {"trend": {"date": "d", "tickers": {"AAA": trend_entry}}, "picks": rows or []}


def test_chip_only_on_top_rs_rows_and_counts():
    row = {"Ticker": "AAA", "list_category": "top_rs", "date": "2026-12-16", "group": "Semis"}
    h = _js("topRsChipHtml", row, **_ctx(GOOD, [row]))
    assert "✓ 6/6 checks" in h and "pick-topchk-chip" in h and h.count("rounded-full align-middle") == 6
    assert "emerald" not in h and "red-" not in h                     # no verdict colours
    assert _js("topRsChipHtml", {**row, "list_category": "leaders"}, **_ctx(GOOD, [row])) == ""
    h5 = _js("topRsChipHtml", row, **_ctx({**GOOD, "uar_any": False}, [row]))
    assert "✓ 5/5 checks" in h5


def test_block_lists_each_line_and_links_to_lab():
    row = {"Ticker": "AAA", "list_category": "top_rs", "date": "2026-12-16", "group": "Semis"}
    h = _js("topRsChecklistBlockHtml", row, **_ctx({**GOOD, "dvol20_m": 142, "uar_any": False}, [row]))
    assert h.count("top-rs-check-line") == 6
    assert "✗" in h and "$142M/day (≥ $175M)" in h and "no U&amp;R today" in h
    assert "openLab('checklist')" in h and "What is this? → Lab" in h
    assert "Facts at the last close; the stop check counts only on a U&amp;R day." in h



def test_block_and_chip_show_the_tested_result():
    """CHECKS-RESULT (FINDINGS-AUDIT, 2026-12-24): the count's tested result sits beside it, with the payoff shape,
    the years, the losing years and the tested entry, stop and exit (working agreement rule 15), and no advice."""
    row = {"Ticker": "AAA", "list_category": "top_rs", "date": "2026-12-16", "group": "Semis"}
    h = _js("topRsChecklistBlockHtml", row, **_ctx(GOOD, [row]))
    assert h.count("top-rs-checks-tested") == 1
    c = json.loads((INDEX.parents[1] / "knowledge" / "dated_universe" / "checklist.json").read_text())["dated_pub"]["app"]
    hi, lo, R = c["hi"], c["lo"], lambda v: f"{'−' if v < 0 else '+'}{abs(v):.2f}R"
    for frag in (f"{R(hi['r'])} a trade ({hi['n']:,})", f"4 or fewer {R(lo['r'])} ({lo['n']:,})", f"{hi['win']}% won", f"since 2022 {R(hi['r22'])} against {R(lo['r22'])}",
                 f"Without 2020 {R(hi['no2020'])} against {R(lo['no2020'])}", "companies as they were ($1B+ that evening)",
                 f"Ahead in {c['yearsBetter']} of {c['years']} years", f"of the {c['years']} ({c['losingYears']})",
                 f"without its best 3 trades {R(hi['noBest3'])}", "9 and 21EMA rising", "no wider than 1 ATR",
                 "stop at that day&#39;s low", "close under the 50-day", "picked on these same years",
                 "count out of 5 (no U&amp;R today, so no stop to read) wasn&#39;t tested"):
        assert frag.replace("&#39;", "'") in h.replace("&#39;", "'"), frag
    low = h.lower()
    assert "skip" not in low and "size" not in low and "avoid" not in low          # facts, no advice
    chip = _js("topRsChipHtml", row, **_ctx(GOOD, [row]))
    assert f"{R(hi['r'])} a trade" in chip and "pick-topchk-chip" in chip


def test_industry_count_uses_todays_top_rs_rows_only():
    rows = [{"Ticker": t, "list_category": "top_rs", "date": "D1", "group": "Semis"} for t in ("A", "B", "C")]
    rows += [{"Ticker": "Z", "list_category": "top_rs", "date": "D0", "group": "Semis"},
             {"Ticker": "Y", "list_category": "leaders", "date": "D1", "group": "Semis"}]
    assert _js("topRsIndustryCount", rows[0], picks=rows) == 3


# ── market reminder ────────────────────────────────────────────────────────────────────────────
MS = {"date": "2026-12-16", "groups": {"my_up": False, "up_or_ftd": True, "segment": "ftd_only", "webster_trouble_both": False},
      "indices": {
          "SPY": {"above_sma50": False, "webster": {"state": "rally", "day": 17, "ftd_date": None, "line": None, "rally_low": 686.75}},
          "QQQ": {"above_sma50": False, "webster": {"state": "ftd", "day": 17, "ftd_date": "2026-12-16", "line": 627.83, "rally_low": 606.23}}}}


def test_reminder_shows_facts_and_lab_link():
    h = _js("marketReminderHtml", MS, "picks")
    assert "SPY &lt; 50SMA" in h and "QQQ &lt; 50SMA" in h and "FTD window only" in h
    assert "Webster: SPY rally day 17, QQQ FTD Dec 16" in h
    assert "openLab('market')" in h and "market-reminder-amber" in h
    for word in ("size down", "skip", "avoid", "wider stop"):
        assert word not in h.lower()


def test_reminder_amber_only_for_ftd_only_neither_or_trouble_both():
    def amber(g):
        return "market-reminder-amber" in _js("marketReminderHtml", {**MS, "groups": g}, "picks")
    base = {"my_up": True, "up_or_ftd": True, "webster_trouble_both": False}
    assert amber({**base, "segment": "ftd_only"}) and amber({**base, "segment": "neither"})
    assert not amber({**base, "segment": "both"}) and not amber({**base, "segment": "up_only"})
    assert amber({**base, "segment": "both", "webster_trouble_both": True})


def test_reminder_today_has_webster_detail_and_old_files_show_nothing():
    h = _js("marketReminderHtml", MS, "today")
    assert "line in the sand 627.83 (that day&#39;s low)" in h or "line in the sand 627.83" in h
    assert "rally attempt day 17, rally low 686.75" in h
    assert _js("marketReminderHtml", None, "picks") == ""
    old = {"date": "d", "indices": {"SPY": {"uptrend": True, "state": "none"}, "QQQ": {"uptrend": True, "state": "none"}}}
    assert _js("marketReminderHtml", old, "picks") == ""
    assert _js("marketReminderHtml", False, "picks") == ""


def test_webster_text():
    assert _js("websterShort", {"state": "trouble"}) == "FTD in trouble"
    assert _js("websterShort", {"state": "up"}) == "no correction tracked"
    assert _js("websterShort", {"state": "ftd", "ftd_date": "2026-12-16"}) == "FTD Dec 16"


# ── Lab v2 ─────────────────────────────────────────────────────────────────────────────────────
def test_lab_inline_markup_and_xss():
    assert _js("labInline", "a **bold** ==hi== __under__ z") .count("<strong") == 1
    h = _js("labInline", "**x** ==y== __z__")
    assert "<mark" in h and "<u " in h and ">x</strong>" in h
    x = _js("labInline", "<img src=x onerror=alert(1)> **<script>alert(2)</script>** ==\"><svg onload=1>==")
    assert "<img" not in x and "<script" not in x and "<svg" not in x
    assert "&lt;img" in x and "&lt;script&gt;" in x
    assert _js("labInline", "plain & text") == "plain &amp; text"
    assert _js("labInline", None) == ""


def test_lab_tone_colours_each_number_by_sign():
    h = _js("labToneHtml", "+7.48 / +1.28")
    assert h.count("text-emerald-400") == 2
    h = _js("labToneHtml", "−0.70")
    assert "text-red-400" in h and "−0.70" in h
    assert "text-slate-400" in _js("labToneHtml", "0.00")
    mixed = _js("labToneHtml", "+1.12 / −0.5")
    assert "text-emerald-400" in mixed and "text-red-400" in mixed
    assert "<script" not in _js("labToneHtml", "+1 <script>")


def test_lab_bar_chart_svg():
    svg = _js("labBarChartSvg", {"title": "By year", "labels": ["2020", "2021"], "values": [3.31, -0.7], "unit": "R"})
    assert svg.count("<rect") == 2 and "#34d399" in svg and "#f87171" in svg and "+3.31R" in svg and "−0.70R" in svg
    assert "viewBox" in svg and "<line" in svg
    two = _js("labBarChartSvg", {"labels": ["a", "b"], "values": [1, 2], "series2": [0.5, -1], "labels2": ["2017–21", "2022–26"]})
    assert two.count("<rect") == 4 and "2017–21" in two and "2022–26" in two
    assert _js("labBarChartSvg", {"labels": [], "values": []}) == ""
    assert _js("labBarChartSvg", None) == ""
    esc = _js("labBarChartSvg", {"labels": ["<b>x</b>"], "values": [1]})
    assert "<b>" not in esc


def test_lab_section_v2_pieces_and_schema1_compat():
    sec = {"id": "checklist", "title": "T", "callout": "**Big** claim", "kpis": [{"label": "R", "value": "+3.31", "sub": "both"}],
           "paras": ["p ==hl=="], "chart": {"type": "bar", "labels": ["a"], "values": [1]},
           "table": {"cols": ["Rule", "R"], "rows": [["A", "+1.0"], ["B", "−2.0"]], "tone_cols": [1], "bold_rows": [1], "caption": "cap **b**"},
           "examples": [{"ticker": "nvda", "date": "2020-06", "r": "+9.1", "note": "ran"}], "notes": ["n"]}
    h = _js("labSectionHtml", sec, True)
    assert 'id="lab-checklist"' in h and "lab-callout" in h and "lab-kpi" in h and "lab-chart" in h
    assert "lab-row-bold" in h and "lab-table-caption" in h and "lab-example" in h and "__lookupSym('NVDA')" in h
    assert h.count("text-emerald-400") >= 2 and "text-red-400" in h
    old = _js("labSectionHtml", {"title": "Old", "paras": ["x"], "table": {"cols": ["a"], "rows": [["1"]]}}, False)
    assert "<details" in old and "lab-callout" not in old and 'id="lab-' not in old
    assert "1</td>" in old
    bad_id = _js("labSectionHtml", {"id": 'a"><script>', "title": "T"}, False)
    assert "<script" not in bad_id


def test_lab_batches_and_added_dates():
    # LAB-BATCH: a heading wherever `batch` changes, an "added Dec 18" chip per dated section.
    assert _js("labAddedLabel", "2026-12-18") == "Dec 18"
    assert _js("labAddedLabel", "") == "" and _js("labAddedLabel", "Dec 18") == ""
    secs = [{"title": "A", "batch": "Old round", "added": "2026-12-17"},
            {"title": "B", "batch": "Old round", "added": "2026-12-17"},
            {"title": "C", "batch": "New <b>", "added": "2026-12-18"}]
    h = _js("labSectionsHtml", secs)
    assert h.count("lab-batch") == 2 and "added Dec 18" in h and "<b>" not in h
    assert h.count("lab-added") == 3 and h.count(" open") == 1
    plain = _js("labSectionsHtml", [{"title": "X"}])
    assert "lab-batch" not in plain and "lab-added" not in plain


# ── TOP-RS-TIEBREAKS ───────────────────────────────────────────────────────────────────────────
MKT_UP = {"tt": [100] * 10 + [120], "ok": [1000] * 11}   # 10.0% -> 12.0% over 10 sessions = +2.0 pts


def test_market_template_change():
    assert abs(_js("marketTemplateChange", MKT_UP, 10) - 2.0) < 1e-9
    assert _js("marketTemplateChange", {"tt": [1, 2], "ok": [10, 10]}, 10) is None
    assert _js("marketTemplateChange", None, 10) is None


def test_tiebreaks_all_four():
    t = {**GOOD, "rs": 99, "stop_pct": 3.5, "tts": 12}
    res = _js("topRsTiebreaks", t, 2.0)
    assert res["passed"] == 4 and res["available"] == 4
    res = _js("topRsTiebreaks", {**t, "rs": 98, "stop_pct": 2.0, "tts": 47}, 0.3)
    assert res["passed"] == 0 and res["available"] == 4


def test_tiebreaks_na_cases():
    # no U&R today -> stop n/a; no market read -> n/a; tts 0 = template computed, not passing today = passes
    res = _js("topRsTiebreaks", {**GOOD, "uar_any": False, "tts": 0}, None)
    by = {x["key"]: x["pass"] for x in res["items"]}
    assert by["stop34"] is None and by["mkt"] is None and by["young"] is True
    # tts null (no template read) or an old file without the key -> n/a
    for t in ({**GOOD, "tts": None}, GOOD):
        by = {x["key"]: x["pass"] for x in _js("topRsTiebreaks", t, None)["items"]}
        assert by["young"] is None


def test_chip_and_block_show_tiebreaks():
    row = {"list_category": "top_rs", "Ticker": "AAA", "date": "2026-12-16", "Industry": "Semis"}
    trend = {"tickers": {"AAA": {**GOOD, "stop_pct": 3.5, "tts": 12}}}
    chip = _js("topRsChipHtml", row, trend=trend, picks=[row], mkt=MKT_UP)
    assert "+4/4" in chip
    block = _js("topRsChecklistBlockHtml", row, trend=trend, picks=[row], mkt=MKT_UP)
    assert "Tiebreaks · 4/4" in block and 'data-tb="young"' in block


def test_lab_section_takes_string_notes_and_paras():
    """Issue #643: a section whose notes (or paras) is one string, not a list, threw
    'sec.notes.map is not a function' and blanked the Lab tab. A string now reads as one item."""
    h = _js("labSectionHtml", {"title": "T", "paras": "One para.", "notes": "One note."}, False)
    assert "One para." in h and "<li>One note.</li>" in h
    assert _js("labList", ["a", None, "", "b"]) == ["a", "b"]
    assert _js("labList", "  ") == [] and _js("labList", 5) == [] and _js("labList", None) == []
