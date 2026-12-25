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


# ── the constants ──
@pytest.mark.parametrize("const,key", [("LEADER_COMEBACK", "cb"), ("LH_FIVE_MIN", "m5"), ("FALLEN_RSL", "fl"), ("TOP_RS_CHECKS_ACCOUNT", "ck")])
def test_constants_equal_the_study_numbers(const, key):
    assert json.loads(re.search(rf"const {const} = (\{{.*?\}});\n", SRC).group(1)) == N[key]


def test_study_numbers_hold_the_published_figures():
    cb = N["cb"]
    assert (cb["half"]["r"], cb["half"]["n"], cb["under"]["r"], cb["under"]["n"]) == (0.35, 6346, 0.08, 22985)
    assert [b["r"] for b in cb["bands"]] == sorted(b["r"] for b in cb["bands"])      # the dose climbs
    assert (N["fl"]["hi"]["n"], N["fl"]["lo"]["n"]) == (335, 736)


# ── the app ──
def test_group_needs_half_back_rs_70_and_20_sessions():
    assert _js("leaderHealthComeback", _item()) is True
    for k in ({"won": 0.499}, {"rs": 69}, {"ses": 19}, {"won": None}, {"rs": None}):
        assert _js("leaderHealthComeback", _item(**k)) is False, k
    assert _js("_lhWonPct", 0.4996) == "49%"                                    # never rounds onto the cut


def test_card_block_states_the_group_the_baseline_and_the_weak_spots():
    h = _js("leaderHealthWonHtml", _item())
    t = _text(h)
    assert 'data-in="1"' in h and 'data-band="2"' in h and "width:60.0%" in h
    for x in ("Won back 60%", "half $80.00", "old high $100.00", "+0.35R a trade", "+0.08R", "+0.16R", "74% against 29%", "$85.50", "1 ATR is $3.20",
              "2018 −0.21R against −0.08R", "nearly all of it 2025", "+7.5% a year (worst drop −51%)", "+17.6%", "picked on these same years"):
        assert x in t, x
    assert _js("leaderHealthWonHtml", _item(won=None)) == ""


def test_card_block_outside_the_group():
    assert "Halfway back is $80.00" in _text(_js("leaderHealthWonHtml", _item(won=0.3)))
    assert "RS 60 under 70" in _text(_js("leaderHealthWonHtml", _item(rs=60)))
    t = _text(_js("leaderHealthWonHtml", _item(ses=12)))
    assert "12 sessions after the break" in t and "+0.12R against +0.05R" in t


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
    assert "82% back · RS 85 · over $85.50" in t and "Lost in 2018, 2022 and 2026" in t
    deck = _js("leaderHealthDeck", b)
    assert [d["ticker"] for d in deck] == ["TOP", "LOW", "UND"] and f"Flip {len(deck)} charts" in t
    lv = {x["label"]: x["p"] for x in _js("leaderHealthChartLevels", b["items"]["TOP"])}
    assert lv["Half won back"] == 80.0 and lv["Tonight's high"] == 85.5
    waves = {"schema": 9, "leader_health": b}
    assert "82% back" in _js("leaderHealthChipHtml", "TOP", waves=waves) and "lh-won" in _js("leaderHealthCardHtml", "TOP", waves=waves)


def test_stop_width_block_carries_the_five_minute_check():
    t = _text(_js("leaderHealthStopWidthHtml", _item(ur={"st": "watch", "lv": 70.0, "left": 9})))
    assert "83% of signals filled against 72%" in t and "42% of fills stopped out the same day against 25%" in t and "−0.31R against −0.11R" in t


def test_ex_leaders_sort_by_the_rs_line_and_say_what_each_side_did():
    b = copy.deepcopy(EDGES["fallen"])
    base = next(iter(b["items"].values()))
    mk = lambda d, r: {**base, "ma200": d, "rs80": None, "rsl": r}  # noqa: E731
    b["items"] = {"NEW": mk("2026-12-18", 0.1), "MID": mk("2026-12-10", 0.45), "TOP": mk("2026-12-08", 0.7), "OLD": mk("2026-12-09", None)}
    h = _js("fallenTodayHtml", b, False, None)
    t = _text(h)
    assert [m for m in re.findall(r'data-sym="(TOP|MID|NEW|OLD)"', h)] == ["TOP", "MID", "NEW", "OLD"]
    assert "RS line 70% back" in t and "40% or more made +1.27R a trade (335), under it −0.21R (736)" in t
    assert [d["ticker"] for d in _js("fallenDeck", b)] == ["TOP", "MID", "NEW", "OLD"]
    c = _text(_js("fallenRslHtml", b["items"]["TOP"], True))
    assert "70% of its own drop won back at the 200-day close" in c and "lost in 7 of 9 years" in c and "+0.46R against −0.21R" in c
    assert _js("fallenRslHtml", b["items"]["OLD"], True) == ""


def test_checklist_line_adds_the_account():
    t = _text(_js("topRsChecksTestedText"))
    assert "20.8% a year with a worst drop of 50%, against 16.9% and 55%" in t and "81% of them" in t
