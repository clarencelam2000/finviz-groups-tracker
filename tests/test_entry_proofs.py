"""ENTRY-PROOFS (2026-12-25, knowledge/entry-proofs-2026-12.md): the share of the drop a broken leader has won back
(scripts/leader_health.py won_back), the ex-leader's RS-line share (scripts/leader_edges.py fl_rsl_share), and the app's reads of both
in Node: the card block, the Picks chip, Today's first group, the deck and levels, the ex-leader sort, the 5-minute caveat and the
checklist's account line. The four number constants in docs/index.html must equal knowledge/entry_proofs/card_numbers.json."""
import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import leader_edges as le  # noqa: E402
import leader_health as lh  # noqa: E402

INDEX = ROOT / "docs" / "index.html"
SRC = INDEX.read_text(encoding="utf-8")
N = json.loads((ROOT / "knowledge" / "entry_proofs" / "card_numbers.json").read_text(encoding="utf-8"))
BLOCK = json.loads((ROOT / "tests" / "fixtures" / "leader_health_block.json").read_text())["block"]
EDGES = json.loads((ROOT / "tests" / "fixtures" / "leader_edges_blocks.json").read_text())
BANNED = re.compile(r"\b(sell|skip|avoid|hold off|size down|fewer shares|reduce|don't chase|wait for|buy now)\b", re.I)

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── LEADER-HEALTH (owner yes, 2026-12-24)'), b = s.indexOf('    // ── RECLAIM-CARD (owner yes, 2026-12-23)');
const c = s.indexOf('    const TOP_RS_CHECKS_HISTORY'), d = s.indexOf('    // Pure: (picks row, trend_latest ticker entry');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const [fn, args, ctx] = JSON.parse(process.argv[2]);
const state = { radarWaves: ctx.waves || null, radarData: null, tab: 'x', marketState: null };
function guideInfoBtn(id) { return '<i data-guide="' + id + '"></i>'; }
function loadRadarWaves() { return Promise.resolve(); }
const api = eval(grabFn('escapeHtml') + grabFn('_rlPx') + grabFn('_rlDay') + grabFn('restedQqqOn') + s.slice(c, d) + s.slice(a, b) + ';({leaderHealthWonHtml, leaderHealthComeback, leaderHealthChipHtml, leaderHealthCardHtml, leaderHealthTodayHtml, leaderHealthDeck, leaderHealthChartLevels, leaderHealthStopWidthHtml, _lhWonPct, fallenRslHtml, fallenTodayHtml, fallenCardHtml, fallenDeck, topRsChecksTestedText})');
console.log(JSON.stringify(api[fn](...args)));
"""


def _R(v):
    """A trade result as the app writes it."""
    return f"{'−' if v < 0 else '+'}{abs(v):.2f}R"


def _and(ys):
    ys = [str(y) for y in ys]
    return ", ".join(ys[:-1]) + (" and " if len(ys) > 1 else "") + ys[-1]


def _js(fn, *args, **ctx):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), ctx])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _text(h):
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))
    assert not BANNED.search(t), BANNED.search(t).group(0)
    assert not re.search(r"undefined|NaN|\[object", t), t
    return t


def _item(won=0.6, rs=85, ses=40, **k):
    it = copy.deepcopy(next(iter(BLOCK["items"].values())))
    return {**it, "pk": ["2026-10-01", 100.0], "lo": 60.0, "won": won, "rs": rs, "ses": ses, "h": 85.5, "a": 3.2, **k}


# ── Python: the reads ──
def test_won_back_is_the_share_from_the_low_since_the_break():
    lo = np.array([90.0, 84, 70, 60, 65, 75])
    c = np.array([95.0, 85, 72, 66, 70, 80])
    F = {"l": lo[:, None], "c": c[:, None]}
    assert lh.won_back(F, 1, 0, 100.0, 5) == (60.0, 0.5)                       # (80 - 60) / (100 - 60)
    assert lh.won_back(F, 1, 0, 100.0, 1) == (84.0, pytest.approx(1 / 16))      # the break day's own low counts
    F["l"][3] = np.nan
    assert lh.won_back(F, 1, 0, 100.0, 5)[0] == 65.0                           # a missing bar is skipped
    F["c"][5] = np.nan
    assert np.isnan(lh.won_back(F, 1, 0, 100.0, 5)[1])


def test_rs_line_share():
    n = le.FL_LOOK
    c = np.r_[np.linspace(50, 100, 100), np.linspace(99, 40, 80), np.linspace(41, 70, n - 180)]
    spy = np.full(n, 10.0)
    p = 99
    assert le.fl_rsl_share(c, spy, n - 1, p) == pytest.approx(0.5)              # flat SPY: (70 - 40) / (100 - 40)
    assert le.fl_rsl_share(c, np.linspace(10, 20, n), n - 1, p) < 0.3           # SPY rose: the RS line won back less
    s = spy.copy()
    s[-1] = np.nan
    assert np.isnan(le.fl_rsl_share(c, s, n - 1, p))


def test_blocks_carry_the_new_fields():
    b = lh.leader_health
    assert b.__doc__
    rng = pd.bdate_range("2024-01-01", periods=420)
    c = np.r_[np.linspace(20, 100, 330), np.linspace(98, 70, 30), np.linspace(71, 85, 60)]
    C = pd.DataFrame({"AAA": c}, index=rng)
    V = pd.DataFrame(3e6, index=rng, columns=["AAA"])
    rs = pd.DataFrame(95.0, index=rng, columns=["AAA"])
    it = lh.leader_health(C, C + 1, C - 1, V, rs, {"AAA": "X"}, O=C)["items"]["AAA"]
    assert it["lo"] == 69.0 and it["won"] == pytest.approx((85 - 69) / (100 - 69), abs=1e-3)
    assert it["h"] == 86.0 and it["a"] > 0


def test_no_bar_tonight_means_no_share_no_high_and_no_atr():
    rng = pd.bdate_range("2024-01-01", periods=420)
    c = np.r_[np.linspace(20, 100, 330), np.linspace(98, 70, 30), np.linspace(71, 85, 60)]
    C = pd.DataFrame({"AAA": c, "BBB": c}, index=rng)
    V, rs = (pd.DataFrame(x, index=rng, columns=C.columns) for x in (3e6, 95.0))
    H, L = C + 1, C - 1
    for d in (C, H, L):
        d.iloc[-1, 0] = np.nan
    its = lh.leader_health(C, H, L, V, rs, {"AAA": "X", "BBB": "X"}, O=C.copy())["items"]
    assert its["BBB"]["won"] and its["BBB"]["h"] == 86.0
    if "AAA" in its:
        assert its["AAA"]["won"] is None and its["AAA"]["h"] is None and its["AAA"]["a"] is None
        assert _js("leaderHealthComeback", {**its["AAA"], "ses": 40, "rs": 90}) is False


# ── the constants ──
@pytest.mark.parametrize("const,key", [("LEADER_COMEBACK", "cb"), ("LH_FIVE_MIN", "m5"), ("FALLEN_RSL", "fl")])
def test_constants_equal_the_study_numbers(const, key):
    assert json.loads(re.search(rf"const {const} = (\{{.*?\}});\n", SRC).group(1)) == N[key]


def test_study_numbers_hold_the_published_figures():
    cb = N["cb"]
    assert (cb["half"]["r"], cb["half"]["n"], cb["under"]["r"], cb["under"]["n"]) == (0.27, 7433, 0.1, 12091)      # companies as they were; 0.35 and 0.21 on today's names
    assert [b["r"] for b in cb["bands"]] == sorted(b["r"] for b in cb["bands"])      # the dose climbs
    assert (N["fl"]["hi"]["n"], N["fl"]["lo"]["n"]) == (413, 910)


# ── the app ──
def test_group_needs_half_back_rs_70_and_20_sessions():
    assert _js("leaderHealthComeback", _item()) is True and _js("leaderHealthComeback", _item(ses=119)) is True
    for k in ({"won": 0.499}, {"rs": 69}, {"ses": 19}, {"ses": 120}, {"won": None}, {"rs": None}):
        assert _js("leaderHealthComeback", _item(**k)) is False, k
    assert _js("_lhWonPct", 0.4996) == "49%"                                    # never rounds onto the cut


def test_card_block_states_the_group_the_baseline_and_the_weak_spots():
    h = _js("leaderHealthWonHtml", _item())
    t = _text(h)
    assert 'data-in="1"' in h and 'data-band="2"' in h and "width:60.0%" in h
    c, ys = N["cb"], N["cb"]["years"]
    pc = lambda v: f"{'−' if v < 0 else '+'}{abs(v):.1f}%"  # noqa: E731
    for x in ("Won back 60%", "half $80.00", "old high $100.00", f"both, half back and RS 70+, {_R(c['half']['r'])} a trade ({c['half']['n']:,})", f"RS 70+ alone {_R(c['under']['r'])}", f"half back alone {_R(c['half_lo']['r'])}",
              f"neither {_R(c['under_lo']['r'])}", f"Top 30 by RS: {_R(c['top30']['r'])}", "a break of $85.50 (tonight's high), stop 1 ATR ($3.20) under the fill", f"lost in {_and(y for y, a, _ in ys if a < 0)}",
              f"{pc(c['acct']['half'][0])} a year against {pc(c['acct']['qqq'][0])}", f"ahead on {round(c['nights'][0] * 100)}% of nights", f"worse than under half in {_and(y for y, a, b in ys if a < b)}", "picked on these same years"):
        assert x in re.sub(r" ([,.;:)])", r"\1", t), x
    assert _js("leaderHealthWonHtml", _item(won=None)) == ""


def test_card_block_outside_the_group():
    T = lambda **k: re.sub(r" ([,.;:)])", r"\1", _text(_js("leaderHealthWonHtml", _item(**k))))  # noqa: E731
    t = T(won=0.3)
    c = N["cb"]
    assert f"Under halfway (half is $80.00), RS 85: the tested entry made {_R(c['under']['r'])} a trade" in t and "Tested entry next session" not in t
    assert f"RS 60: the tested entry made {_R(c['half_lo']['r'])} a trade" in T(rs=60) and f"{_R(c['under_lo']['r'])} a trade" in T(won=0.3, rs=60)
    t = T(ses=12)
    assert "Session 12 after the break" in t and f"half back made {_R(c['early'][0][0])} and under half {_R(c['early'][1][0])}" in t
    assert "Past session 120" in T(ses=120) and "Past session 120" not in T(ses=119)


def test_an_older_radar_file_shows_nothing_new():
    items = BLOCK["items"]
    assert not any("won" in it for it in items.values())
    waves = {"schema": 9, "leader_health": BLOCK}
    t = next(iter(items))
    assert "lh-won" not in _js("leaderHealthCardHtml", t, waves=waves) and "% back" not in _js("leaderHealthChipHtml", t, waves=waves)
    assert "today-lh-back" not in _js("leaderHealthTodayHtml", BLOCK, False)


def test_today_lists_the_group_first_with_tonights_high_and_the_deck_follows():
    b = copy.deepcopy(BLOCK)
    b["items"] = {"LOW": _item(won=0.55), "TOP": _item(won=0.82), "UND": _item(won=0.2, ses=2)}
    h = _js("leaderHealthTodayHtml", b, False)
    t = _text(h)
    assert "no new high yet: 2" in t and h.index('data-sym="TOP"') < h.index('data-sym="LOW"') < h.index('data-sym="UND"')
    assert "82% back · RS 85 · over $85.50" in t and f"It lost in {_and(y for y, a, _ in N['cb']['years'] if a < 0)}" in t and f"RS 70+ but under half back {_R(N['cb']['under']['r'])}" in t
    deck = _js("leaderHealthDeck", b)
    assert [d["ticker"] for d in deck] == ["TOP", "LOW", "UND"] and f"Flip {len(deck)} charts" in t
    lv = {x["label"]: x["p"] for x in _js("leaderHealthChartLevels", b["items"]["TOP"])}
    assert lv["Half won back"] == 80.0 and lv["Tonight's high"] == 85.5
    waves = {"schema": 9, "leader_health": b}
    assert "82% back" in _js("leaderHealthChipHtml", "TOP", waves=waves) and "lh-won" in _js("leaderHealthCardHtml", "TOP", waves=waves)


def test_stop_width_block_carries_the_five_minute_check():
    t = _text(_js("leaderHealthStopWidthHtml", _item(ur={"st": "watch", "lv": 70.0, "left": 9})))
    assert "top 300 stocks by RS" in t and "83% of signals filled (hourly bars 72%)" in t and "42% of fills stopped out the same day (hourly 25%)" in t and "−0.31R a trade (hourly −0.11R)" in t


def test_ex_leaders_sort_by_the_rs_line_and_say_what_each_side_did():
    b = copy.deepcopy(EDGES["fallen"])
    base = next(iter(b["items"].values()))
    mk = lambda d, r: {**base, "ma200": d, "rs80": None, "rsl": r}  # noqa: E731
    b["items"] = {"NEW": mk("2026-12-18", 0.1), "MID": mk("2026-12-10", 0.45), "TOP": mk("2026-12-08", 0.7), "OLD": mk("2026-12-09", None)}
    h = _js("fallenTodayHtml", b, False, None)
    t = _text(h)
    assert [m for m in re.findall(r'data-sym="(TOP|MID|NEW|OLD)"', h)] == ["TOP", "MID", "NEW", "OLD"]
    S = N["fl"]
    assert "RS line 70% back" in t and f"40% or more made {_R(S['hi']['r'])} a trade ({S['hi']['n']}), under it {_R(S['lo']['r'])} ({S['lo']['n']}), all {_R(S['all'])}" in t
    assert [d["ticker"] for d in _js("fallenDeck", b)] == ["TOP", "MID", "NEW", "OLD"]
    c = _text(_js("fallenRslHtml", b["items"]["TOP"], True))
    assert "70% of its own drop won back at the 200-day close" in c and f"lost in {sum(y[3] < 0 for y in S['years'])} of 9 years" in c and f"{_R(S['x25'][0])} against {_R(S['x25'][1])}" in c and f"worse in {_and(y[0] for y in S['years'] if y[1] < y[3])}" in c
    armed = _js("fallenRslHtml", {**b["items"]["TOP"], "ma200": None}, False)    # not at the 200-day yet: neither side is marked
    assert 'data-side="na"' in armed and "hasn't come" in armed and armed.count("<b") == 1
    assert _js("fallenRslHtml", b["items"]["OLD"], True) == ""


def test_checklist_line_adds_the_account():
    """The account beside the count, on companies as they were (tests/test_dated_checklist.py holds the constant equal to its file)."""
    A = json.loads(re.search(r"const TOP_RS_CHECKS_ACCOUNT = (\{.*?\});\n", SRC).group(1))
    t, y = _text(_js("topRsChecksTestedText")), lambda v: f"{v:.1f}%".replace("-", "−")
    assert f"made {y(A['cagr'][0])} a year with a worst drop of {-A['dd'][0]}%, against {y(A['cagr'][1])} and {-A['dd'][1]}% at 0.5% on every trade" in t
    assert f"Holding QQQ made {y(A['cagr'][2])} with a worst drop of {-A['dd'][2]}%" in t and "20.8%" not in t


def test_a_name_listed_on_rs_80_alone_reads_the_rs_line_from_its_own_peak():
    n = 504
    c = np.r_[np.linspace(40, 200, 300), np.linspace(200, 100, 120), np.linspace(100, 120, n - 420)]
    rs = np.r_[np.full(260, np.nan), np.full(40, 95.0), np.full(120, 30.0), np.linspace(30, 70, n - 420)]
    rs[-3:] = 82.0                                                              # crossed two sessions ago
    c[-1] = 210.0                                                               # tonight a new peak: the listed fall's own peak still counts
    idx = pd.bdate_range("2024-01-01", periods=n)
    f = lambda x: pd.DataFrame({"AAA": x}, index=idx)  # noqa: E731
    it = le.fallen_leaders(f(c), f(np.full(n, 1e6)), f(rs), spy=pd.Series(10.0, index=idx))["items"]["AAA"]
    assert it["ma200"] is None and it["rs80"] == idx[-3].strftime("%Y-%m-%d")
    assert it["rsl"] == pytest.approx(1.1, abs=2e-3)                            # (210 - 100) / (200 - 100), flat SPY
