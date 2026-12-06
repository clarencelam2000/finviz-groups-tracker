"""Tests for scripts/bars_scoreboard.py (BARS-SCOREBOARD weekly entry scoreboard)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import bars_scoreboard as sb  # noqa: E402


def test_bar_points_order():
    assert sb.bar_points(10, 12, 9, 11) == [10, 9, 12, 11]   # green: O-L-H-C
    assert sb.bar_points(10, 12, 9, 9.5) == [10, 12, 9, 9.5]  # red: O-H-L-C


def test_walk_fills_at_level_inside_bar():
    pts = sb.bar_points(100, 101, 98, 100.5)  # 100, 98, 101, 100.5
    out, k, fill = sb.walk(pts, 0, 100, 99, None)
    assert out == "stop" and fill == 99


def test_walk_gap_through_stop_fills_at_open():
    # bar 1 closes 100, bar 2 opens 95 (gap below the 98 stop): fill at 95, not 98
    pts = sb.bar_points(100, 101, 99.5, 100) + sb.bar_points(95, 96, 94, 95.5)
    out, k, fill = sb.walk(pts, 0, 100, 98, None)
    assert out == "stop" and k == 4 and fill == 95


def test_walk_gap_offset_for_read_price_path():
    # path starts with a read price, so bar opens sit at index 1, 5, ...
    pts = [100] + sb.bar_points(100, 100.5, 99.5, 100) + sb.bar_points(95, 96, 94, 95)
    out, k, fill = sb.walk(pts, 0, 100, 98, None, gap_offset=1)
    assert out == "stop" and k == 5 and fill == 95


def test_first_reach_up():
    assert sb.first_reach_up([1, 2, 3], 0, 2.5) == (1, 2.5)
    assert sb.first_reach_up([3, 2], 0, 2.5) == (0, 3)
    assert sb.first_reach_up([1, 2], 0, 5) is None


def _day(lows, highs=None, opens=None, closes=None):
    n = len(lows)
    lows = np.array(lows, float)
    highs = np.array(highs if highs is not None else lows + 1.0, float)
    opens = np.array(opens if opens is not None else lows + 0.5, float)
    closes = np.array(closes if closes is not None else lows + 0.6, float)
    vol = np.ones(n) * 1000
    return opens, highs, lows, closes, vol


def test_pdl_undercut_and_rally_fills_at_prior_low():
    # prior low 100; the 10:00 bar dips to 99.5 and recovers above 100
    lows = [100.2, 99.5] + [100.5] * 11
    o, h, l, c, v = _day(lows)
    _, trigs = sb.find_triggers(o, h, l, c, v, dlow=100.0, yclose=101, ema21=None, sma50=None,
                                ema_rising=None, atr=2.0)
    pdl = [t for t in trigs if t[0] == "PDL2"]
    assert pdl and pdl[0][2] == 100.0


def test_pdl_too_deep_is_skipped():
    lows = [100.2, 97.0] + [100.5] * 11  # 3 below a 100 prior low with ATR 2 -> 1.5 ATR deep
    o, h, l, c, v = _day(lows)
    _, trigs = sb.find_triggers(o, h, l, c, v, dlow=100.0, yclose=101, ema21=None, sma50=None,
                                ema_rising=None, atr=2.0)
    assert not [t for t in trigs if t[0] == "PDL2"]


def test_ur_ma_needs_close_and_open_above_the_ma():
    lows = [105.2, 104.5] + [105.5] * 11
    o, h, l, c, v = _day(lows)
    _, trigs = sb.find_triggers(o, h, l, c, v, dlow=90.0, yclose=106, ema21=105.0, sma50=None,
                                ema_rising=True, atr=2.0)
    assert [t for t in trigs if t[0] == "URMA"][0][2] == 105.0
    # prior close below the MA: no undercut-and-rally at the MA
    _, trigs = sb.find_triggers(o, h, l, c, v, dlow=90.0, yclose=104, ema21=105.0, sma50=None,
                                ema_rising=True, atr=2.0)
    assert not [t for t in trigs if t[0] == "URMA"]


def test_simulate_needs_full_horizon_for_paper10():
    pts = sb.bar_points(100, 101, 99.5, 100.5)
    short = sb.simulate(pts, [(100, 101, 99, 100)] * 3, 0, 100, 98, 2.0)
    assert np.isnan(short["mA10"])
    full = sb.simulate(pts, [(100, 101, 99.5, 101)] * sb.HORIZON, 0, 100, 98, 2.0)
    assert full["mA10"] == 0.5


def _frame(rows):
    return pd.DataFrame(rows, columns=["E", "ticker", "race1", "mA10"])


def test_score_entry_per_date_edge_and_days():
    basket = _frame([("d1", "A", 0, 0.0), ("d1", "B", 1, 0.2), ("d2", "A", 0, 0.0), ("d2", "B", 0, -0.2)])
    own = _frame([("d1", "B", 1, 0.5), ("d2", "A", 0, -0.3)])
    s = sb.score_entry(own, basket, {"d1": "chop", "d2": "trend"}, {})
    # d1: 0.5 - 0.1 = 0.4 ; d2: -0.3 - (-0.1) = -0.2 -> mean 0.1
    assert round(s["edge10"], 6) == 0.1
    assert s["days"] == 50.0
    assert round(s["chop"], 6) == 0.4 and round(s["trend"], 6) == -0.2
    assert s["n"] == 2 and s["dates"] == 2


def test_score_entry_empty_is_safe():
    basket = _frame([("d1", "A", 0, 0.0)])
    s = sb.score_entry(_frame([]), basket, {}, {})
    assert s["n"] == 0 and s["dates"] == 0 and sb.grade(s) == "-"


def _s(**kw):
    base = dict(n=500, dates=30, edge10=0.12, days=70.0, chop=0.1, trend=0.1, top5_share=0.3, phases={})
    base.update(kw)
    return base


def test_grade_rules():
    assert sb.grade(_s()) == "B"
    assert sb.grade(_s(trend=-0.01)) == "C"
    assert sb.grade(_s(edge10=0.03)) == "C"
    assert sb.grade(_s(edge10=-0.01)) == "C"   # a wash, not worse
    assert sb.grade(_s(edge10=-0.06)) == "D"
    assert sb.grade(_s(days=40.0)) == "D"
    assert sb.grade(_s(top5_share=1.2)) == "D"
    assert sb.grade(_s(dates=5)) == "-"
    up = {"edge10": 0.1, "days": 65.0, "dates": 8}
    assert sb.grade(_s(phases={"up1": up, "down1": up})) == "A"
    assert sb.grade(_s(phases={"down1": up, "down2": up})) == "B"  # two falling legs are not two kinds of market


def test_spy_context_phases():
    idx = [f"2026-01-{i:02d}" for i in range(1, 31)] + [f"2026-02-{i:02d}" for i in range(1, 29)]
    closes = list(np.linspace(100, 80, 30)) + list(np.linspace(80, 100, 28))
    spy = pd.DataFrame({"c": closes}, index=idx)
    tape, phase = sb.spy_context(spy, idx)
    assert phase["2026-01-25"].startswith("down")
    assert phase["2026-02-27"].startswith("up")
    assert set(tape.values()) <= {"chop", "trend"}
