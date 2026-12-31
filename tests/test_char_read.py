"""CHARACTER-CHANGE: scripts/char_read.py gives the same read as the app's own charRead, on the same bars."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import char_read as cr  # noqa: E402

_JS = r"""
const fs = require('fs'), s = fs.readFileSync(process.argv[1], 'utf8');
const fn = f => { const i = s.indexOf('    function ' + f + '('); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const code = ['_wilderAtrSeries', '_setupEmaSeries', '_setupSma'].map(fn).join('') + s.slice(s.indexOf('    const PC_CC_CROSS'), s.indexOf('    const _pcCcMemo'));
const f = eval(code + ';(b => { const A = _wilderAtrSeries(b.h, b.l, b.c); return [_setupEmaSeries(b.c, 9, 63), _setupEmaSeries(b.c, 21, 63), b.c.map((_, i) => _setupSma(b.c, 50, i))].map((L, k) => charRead(b, L, A, PC_CC_FAIL, PC_CC_FAIL_SHOW, k < 2 ? PC_CC_AWAY_EMA : PC_CC_AWAY)); })');
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0, 'utf8')).map(f)));
"""


def _bars(seed, n=700):
    r = np.random.default_rng(seed)
    c = 50 * np.exp(np.cumsum(r.normal(0.0004, 0.02, n) + 0.004 * np.sin(np.arange(n) / 25)))
    return {"h": (c * (1 + np.abs(r.normal(0, 0.012, n)))).tolist(), "l": (c * (1 - np.abs(r.normal(0, 0.012, n)))).tolist(), "c": c.tolist()}


def test_same_read_as_the_app():
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    sets = [_bars(k) for k in range(40)] + [_bars(99, 30), _bars(98, 64)]   # two too short for most averages
    js = json.loads(subprocess.run(["node", "-e", _JS, str(ROOT / "docs/index.html")], input=json.dumps(sets), capture_output=True, text=True, check=True).stdout)
    stages, kinds = set(), set()
    for b, want in zip(sets, js):
        L = cr.lines(b["h"], b["l"], b["c"])
        for key, w in zip(cr.MAS, want):
            got = cr.read(b["h"], b["l"], b["c"], L[key], L["atr"], away=cr.AWAY if key == "s50" else cr.AWAY_EMA)
            assert got == w
            if got:
                stages.add(got["stage"])
                kinds |= {(e["k"], e["dir"]) for e in got["events"]}
    assert stages >= {"broke", "changed", "failed", "respected", None} and len(kinds) == 6   # every stage, both ways


def test_the_21ema_holds_from_0_3_atr_and_the_50_day_still_needs_0_5():
    """CDNA, 12/30: three closes over a flat line, a break, then 0.4 ATR under, back up to it, 0.39 under."""
    c = [102, 100.1] * 3 + [102, 99.8, 99.8, 99.6, 99.94, 99.61]
    h, l = [x + .3 for x in c], [x - .3 for x in c]
    h[1], h[3], h[5] = 102.3, 102.3, 102.3
    l[2], l[4], l[6] = 100.1, 100.1, 100.1
    line, atr = [100.0] * len(c), [1.0] * len(c)
    assert cr.read(h, l, c, line, atr, away=cr.AWAY_EMA)["stage"] == "changed"
    assert cr.read(h, l, c, line, atr)["stage"] == "broke"


def test_visits_name_the_change_once():
    b = _bars(3, 2500)
    L, v = cr.lines(b["h"], b["l"], b["c"]), []
    r = cr.read(b["h"], b["l"], b["c"], L["e21"], L["atr"], v)
    assert [x["at"] for x in v if x["kind"] == "changed"] == [e["at"] for e in r["events"] if e["k"] == "changed"]
    assert all(x["was"] >= cr.MIN_HELD for x in v if x["kind"] == "changed") and all(x["i"] <= x["at"] for x in v)


def test_the_nightly_block_lists_a_fresh_break_and_drops_an_old_or_lost_one():
    import pandas as pd
    n, hit = 420, []
    for seed in range(200):          # the first random walk that breaks a resisting 50-day late enough
        c = 60 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, .02, n)))
        vis = []
        ln = cr.lines(c + .6, c - .6, c)
        cr.read(c + .6, c - .6, c, ln["s50"], ln["atr"], vis)
        hit = [v for v in vis if v["side"] > 0 and v["kind"] == "cross" and v["was"] >= 3 and 300 < v["at"] < n - 12 and (c[v["at"]:v["at"] + 6] >= ln["s50"][v["at"]:v["at"] + 6]).all()]
        if hit:
            break
    assert hit
    ix = pd.bdate_range("2025-01-02", periods=n)
    C = pd.DataFrame({"A": c}, index=ix)
    H, L, V, rs = C + .6, C - .6, C * 0 + 5e6, C * 0 + 80
    at = hit[0]["at"]
    cut = lambda k: [f.iloc[: at + 1 + k] for f in (C, H, L, V, rs)]  # noqa: E731
    b = cr.block(*cut(0), ix[at])
    assert b["broke"]["A"] == {"d": ix[at].strftime("%Y-%m-%d"), "held": hit[0]["was"], "days": 0, "c": round(float(c[at]), 4)}
    assert cr.block(*cut(cr.BROKE_SESSIONS - 1), ix[at + cr.BROKE_SESSIONS - 1])["broke"]["A"]["days"] == cr.BROKE_SESSIONS - 1
    assert not cr.block(*cut(cr.BROKE_SESSIONS), ix[at + cr.BROKE_SESSIONS])["broke"]     # its window is over
    weak = [f if i < 4 else f * 0 + 50 for i, f in enumerate(cut(0))]
    assert not cr.block(*weak, ix[at])["broke"]                                                         # RS under the cut at the break
    thin = [f if i != 3 else f * 0 + 10 for i, f in enumerate(cut(0))]
    assert not cr.block(*thin, ix[at])["broke"]
    assert not cr.block(*cut(0), ix[at + 1])["broke"]                                                  # no bar on the radar's date


def test_study_helpers():
    import analyze_char_change as acc
    assert acc.trimmed([-100] + [1.0] * 198 + [100]) == 1.0
    m = np.repeat(np.arange(20), 10)
    on = np.tile([True] * 3 + [False] * 7, 20)
    assert acc.month_luck(np.where(on, 2.0, 0.0), on, m, runs=100) == 0
    assert acc.month_luck(m.astype(float), on, m, runs=20) == 1      # nothing within a month: every shuffle ties


def test_a_week_is_over_on_its_last_session_only():
    assert [cr.week_over(pd.Timestamp(d)) for d in ("2026-12-18", "2026-12-17", "2026-12-24", "2026-12-23", "2026-12-28")] == [True, False, True, False, False]   # Dec 25 is a holiday
    ix = pd.bdate_range("2026-12-14", "2026-12-22")
    w = cr.weekly(pd.DataFrame({"high": range(2, 9), "low": range(7), "close": range(1, 8)}, index=ix, dtype=float))
    assert w[["high", "low", "close", "last"]].to_numpy().tolist() == [[6, 0, 5, 4]]     # the week of the 21st is still trading


def _back_over(end="2026-12-18"):
    """Two years up, a dip of some weeks under the 30-week, then two weekly closes back over it. → daily close series"""
    ix = pd.bdate_range(end=end, periods=520)
    c = np.linspace(40, 100, 520)
    c[-40:-8] = 78
    c[-8:] = 102
    return pd.Series(c, index=ix)


def test_back_over_the_30_week_lists_the_settling_week_and_drops_it_after_5_sessions():
    c = _back_over()
    x, line = cr.back_over_30w(pd.DataFrame({"high": c * 1.01, "low": c * 0.99, "close": c}))
    assert x[-1]["t"] == len(c) - 1 and x[-1]["under"] >= 4 and line < c.iloc[-1]
    F = lambda s: pd.DataFrame({"UP": s})  # noqa: E731
    run = lambda s, rs: cr.block(F(s), F(s * 1.01), F(s * 0.99), F(s * 0 + 1e7), F(s * 0 + rs), s.index[-1])  # noqa: E731
    got = run(c, 93)["w30"]["UP"]
    assert got == {"d": "2026-12-18", "under": x[-1]["under"], "rs": 93, "days": 0, "c": 102.0, "both": got["both"]}
    assert run(c, cr.WEEK_RS - 1)["w30"] == {}
    more = lambda n, v: pd.concat([c, pd.Series(v, index=pd.bdate_range("2026-12-21", periods=n), dtype=float)])  # noqa: E731
    assert run(more(4, 103), 93)["w30"]["UP"]["days"] == 4 and run(more(5, 103), 93)["w30"] == {} and run(more(1, 50), 93)["w30"] == {}


def test_both_is_a_break_in_the_ten_sessions_before():
    assert cr.both(100, [90]) and cr.both(100, [100]) and not cr.both(100, [89, 101])


def test_above_200_counts_only_stocks_with_a_200_day():
    ix = pd.bdate_range("2025-01-01", periods=260)
    up, dn = np.linspace(50, 100, 260), np.linspace(100, 50, 260)
    new = np.where(np.arange(260) < 150, np.nan, 10.0)
    C = pd.DataFrame({"A": up, "B": dn, "C": up, "NEW": new}, index=ix)
    assert cr.above_200(C, ix[-1]) == 66.7
    assert cr.above_200(C, ix[100]) is None
