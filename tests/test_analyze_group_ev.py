"""GROUP-EV research script: the EV-notes helper (pure, no data files)."""
import numpy as np

from scripts import analyze_group_ev as g


def test_ev_counts_win_rate_payoff_streak_and_halves(monkeypatch):
    monkeypatch.setattr(g, "MIN_N", 1)
    r = np.array([-1.0, -1.0, -1.0, 4.0, 12.0, -1.0, np.nan])
    y = np.array([2018, 2018, 2019, 2023, 2024, 2024, 2024])
    o = g.ev(r, y)
    assert o["n"] == 6                      # NaN dropped
    assert o["exp"] == round(12 / 6, 3)     # (-4 + 16) / 6
    assert o["win"] == round(200 / 6, 3)
    assert o["avgW"] == 8.0 and o["avgL"] == -1.0 and o["payoff"] == 8.0
    assert o["ge10"] == round(100 / 6, 3)
    assert o["big_share"] == 75.0           # 12R of the 16R won came from 5R+ trades
    assert o["streak"] == 3                 # three losses in a row to start
    assert o["h1"] == -1.0 and o["h2"] == 5.0  # (4 + 12 - 1) / 3
    assert o["yrs_pos"] == "2/4" and o["worst_yr"] == -1.0


def test_ev_empty_and_all_losers():
    assert g.ev(np.array([np.nan]), np.array([2020])) == {"n": 0}
    o = g.ev(np.array([-1.0, -0.5]), np.array([2020, 2020]))
    assert o["avgW"] is None and o["payoff"] is None and o["big_share"] is None
    assert o["streak"] == 2
