"""Tests for scripts/analyze_radar_position.py (one position: probe, cut, adds)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_radar_position as ps  # noqa: E402

N = 40


def _bars(close):
    c = np.asarray(close, float)
    return c.copy(), c - 0.2, c, np.ones(len(c))  # o, l, c, atr (slippage 0.02)


def _no_trig():
    return np.full(N, np.nan), np.full(N, np.nan), np.zeros(N, bool)


def test_probe_then_trail_exit_sizes_r():
    c = np.r_[np.full(3, 10.0), np.arange(10, 10 + N - 3, dtype=float)]
    o, l, c, a = _bars(c)
    ent, stp, intra = _no_trig()
    ent[2], stp[2] = 10.0, 9.0          # probe at the close of bar 2, stop 9
    trail = np.zeros(N)
    trail[20] = 1e9                       # close below the trail on bar 20
    ft = np.ones(N)
    res = ps.simulate_position(0, o, l, c, trail, a, ent, stp, intra, ft, probe=0.5, cut=False, adds=0)
    exit_px = c[20]
    r = ((exit_px - 0.02) - (10 + 0.02)) / (10 + 0.02 - 9)
    assert res["risk"] == 0.5 and res["lots"] == 1 and abs(res["r"] - 0.5 * r) < 1e-9 and res["end"] == 20


def test_cut_without_follow_through():
    c = np.full(N, 10.0)
    o, l, c, a = _bars(c)
    ent, stp, intra = _no_trig()
    ent[1], stp[1] = 10.0, 9.0
    ft = np.ones(N)                       # only the wave day: no follow-through
    res = ps.simulate_position(0, o, l, c, np.zeros(N), a, ent, stp, intra, ft, probe=0.5, cut=True,
                               cut_session=10, ft_min=3)
    assert res["cut"] and res["end"] == 10
    assert abs(res["r"] - 0.5 * (-0.04 / 1.02)) < 1e-9


def test_add_needs_follow_through_and_keeps_own_stop():
    c = np.r_[np.full(6, 10.0), np.full(N - 6, 12.0)]
    o, l, c, a = _bars(c)
    ent, stp, intra = _no_trig()
    ent[1], stp[1] = 10.0, 9.0
    ent[3], stp[3] = 10.0, 9.5            # before follow-through: no add
    ent[8], stp[8] = 12.0, 11.0           # after follow-through: add
    ft = np.r_[np.ones(5), np.full(N - 5, 3.0)]
    res = ps.simulate_position(0, o, l, c, np.zeros(N), a, ent, stp, intra, ft, probe=0.5, cut=True,
                               adds=2, cut_session=10, ft_min=3, max_hold=20)
    assert res["lots"] == 2 and not res["cut"]


def test_intraday_add_stopped_same_day():
    c = np.full(N, 10.0)
    o, l, c, a = _bars(c)
    l[4] = 8.0
    ent, stp, intra = _no_trig()
    ent[1], stp[1] = 10.0, 7.0
    ent[4], stp[4], intra[4] = 10.5, 9.0, True
    ft = np.full(N, 3.0)
    res = ps.simulate_position(0, o, l, c, np.zeros(N), a, ent, stp, intra, ft, probe=0.5, cut=False,
                               adds=1, max_hold=10)
    # the add bought 10.5 and was stopped at 9.0 the same day
    add_r = ((9.0 - 0.02) - (10.5 + 0.02)) / (10.5 + 0.02 - 9.0)
    probe_r = ((c[11] - 0.02) - 10.02) / (10.02 - 7.0)
    assert res["lots"] == 2 and abs(res["r"] - (add_r + 0.5 * probe_r)) < 1e-9


def test_no_probe_in_window_returns_none():
    c = np.full(N, 10.0)
    o, l, c, a = _bars(c)
    ent, stp, intra = _no_trig()
    ent[9], stp[9] = 10.0, 9.0           # outside the 5-session probe window
    assert ps.simulate_position(0, o, l, c, np.zeros(N), a, ent, stp, intra, np.ones(N)) is None


def test_add_only_waits_for_follow_through():
    c = np.full(N, 10.0)
    o, l, c, a = _bars(c)
    ent, stp, intra = _no_trig()
    ent[2], stp[2] = 10.0, 9.0
    ent[7], stp[7] = 10.0, 9.0
    ft = np.r_[np.ones(6), np.full(N - 6, 3.0)]
    res = ps.simulate_position(0, o, l, c, np.zeros(N), a, ent, stp, intra, ft, probe=1.0, cut=False,
                               adds=0, need_ft_first=True, max_hold=5)
    assert res["first"] == 7


def test_daily_trigger_priority():
    o = np.array([10, 10, 10.0])
    h = np.array([10.5, 11.0, 11.5])
    l = np.array([9.5, 9.0, 10.5])
    c = np.array([10.0, 10.8, 11.2])
    e = np.array([9.5, 9.6, 9.7])
    nan = np.full(3, np.nan)
    ent, stp, intra = ps.daily_trigger(o, h, l, c, nan, e, nan)
    # bar 1: pdh (h 11 > 10.5) and U&R 21 EMA (low 9 < 9.5, close 10.8 > 9.5): U&R wins
    assert ent[1] == 10.8 and stp[1] == 9.0 and not intra[1]
    assert intra[2] and ent[2] == 11.0
