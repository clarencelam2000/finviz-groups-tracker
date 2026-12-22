"""
QQQ overbought read, Today billboard and Picks banner (TWIN-DISPLAY, 2026-12-22).

Runs the page's own pure helpers (qqqObRead, billboardPosts, billboardTagCounts, qqqObFacts,
billboardHtml, qqqObPopupHtml, qqqObPicksBannerHtml) under Node, extracted verbatim from
docs/index.html, so no browser is needed. Skipped without `node`.
Checks: nothing shows for an older market_state.json, one light line when off, the tested
results when on, the Picks banner only while on, the RSI curve in the pop-up, no advice words
and no temporary study name ("twin") in what the app shows.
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
const escapeHtml = v => String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const guideInfoBtn = id => `[guide:${id}]`;
const F = eval(
    grab('const QQQ_OB_TESTED', '    // Opens the pop-up in the shared slide-up sheet')
  + grab('    // Pure: (market_state doc) → the Picks banner', '    function _wireBillboard')
  + ';({qqqObRead, billboardPosts, billboardTagCounts, qqqObFacts, billboardHtml, qqqObPopupHtml, qqqObPicksBannerHtml, QQQ_OB_TESTED, BILLBOARD_TAGS})');
const calls = JSON.parse(process.argv[2]);
console.log(JSON.stringify(calls.map(([fn, args]) => F[fn](...args))));
"""


def _run(*calls):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(list(calls))],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _ms(**kw):
    ob = {"on": True, "rsi14": 79.6, "pct_below_high": 0.0, "sessions_since_drop": 172,
          "since_drop_capped": False, "on_sessions": 6, "rsi_level": 70, "calm_sessions": 120,
          "drop": 0.08, "last_date": "2024-07-10"}
    ob.update(kw)
    return {"date": ob["last_date"], "qqq_overbought": ob}


OFF = dict(on=False, rsi14=56.2, pct_below_high=10.75, sessions_since_drop=0, on_sessions=0, last_date="2026-12-21")
ADVICE = ("skip", "avoid", "size down", "hold off", "don't buy", "reduce")


def test_older_file_shows_nothing():
    old = {"date": "2026-12-21", "indices": {}}
    out = _run(["billboardHtml", [old]], ["qqqObPicksBannerHtml", [old]], ["qqqObRead", [old]], ["billboardHtml", [None]])
    assert out == ["", "", None, ""]


def test_off_is_one_light_line():
    [h, posts] = _run(["billboardHtml", [_ms(**OFF)]], ["billboardPosts", [_ms(**OFF)]])
    assert "billboard-empty" in h and "nothing posted" in h
    assert "off · QQQ RSI(14) 56.2 · 10.8% below its 52-week closing high" in h
    assert "since an 8% drop" not in h          # 0 sessions: the % below already says it
    assert "−0.57R" not in h                     # results only while posted
    assert posts == []


def test_on_posts_facts_results_and_tags():
    [h] = _run(["billboardHtml", [_ms()]])
    assert "QQQ overbought after a long calm run" in h and "on 6 sessions" in h
    for v in ("79.6", "0.0%", "172"):
        assert v in h
    assert "−0.57R a trade</b> vs +0.09R" in h
    assert "Wins 9% vs 17%" in h and "10R+ 1.2% vs 2.6%" in h       # payoff shape, not the average alone
    assert "inside the noise line" in h and "not tested enough (2 trades)" in h
    assert "Short-term overbought · 1" in h and "Late in a long run · 1" in h
    assert "Washout" not in h                     # only tags with a post show


def test_tag_counts_follow_tag_order():
    [c] = _run(["billboardTagCounts", [[{"tags": ["late_run"]}, {"tags": ["st_overbought", "late_run"]}]]])
    assert [(t["id"], t["n"]) for t in c] == [("st_overbought", 1), ("late_run", 2)]


def test_banner_only_while_on():
    on, off = _run(["qqqObPicksBannerHtml", [_ms()]], ["qqqObPicksBannerHtml", [_ms(**OFF)]])
    assert off == ""
    assert "Prior-day-high breaks tested <b>−0.57R</b> a trade vs +0.09R" in on and "on 6 sessions" in on


def test_capped_since_reads_over():
    [f] = _run(["qqqObFacts", [_ms(sessions_since_drop=299, since_drop_capped=True)["qqq_overbought"]]])
    assert f.endswith("over 299 sessions since an 8% drop")


def test_popup_curve_marks_where_rsi_sits():
    [p] = _run(["qqqObPopupHtml", [_ms()]])
    for lvl, e in ((55, "−0.27R"), (70, "−0.66R"), (80, "−0.74R")):
        assert f'data-level="{lvl}"' in p and e in p
    assert "Top 10 −0.80R · Top 20 −0.73R · Top 30 −0.66R · Top 50 −0.53R" in p
    # RSI 79.6 sits over 75, not over 80: that row is bold
    row75 = p[p.index('data-level="75"'):p.index('data-level="80"')]
    assert "font-semibold" in row75


def test_curve_is_monotonic_and_matches_constants():
    out = subprocess.run(["node", "-e", _HARNESS.replace("console.log(JSON.stringify(calls.map(([fn, args]) => F[fn](...args))));",
                                                          "console.log(JSON.stringify(F.QQQ_OB_TESTED));"),
                          str(INDEX), "[]"], capture_output=True, text=True, check=True)
    tested = json.loads(out.stdout)
    edges = [e for _, e, _ in tested["curve"]]
    assert edges == sorted(edges, reverse=True)   # worse as QQQ RSI rises
    assert tested["pdh"]["r"] < tested["pdh"]["listR"]


def test_no_advice_or_temporary_name_in_app_copy():
    out = _run(["billboardHtml", [_ms()]], ["billboardHtml", [_ms(**OFF)]],
               ["qqqObPopupHtml", [_ms()]], ["qqqObPicksBannerHtml", [_ms()]])
    for h in out:
        low = h.lower()
        assert "twin" not in low
        for w in ADVICE:
            assert w not in low, w
