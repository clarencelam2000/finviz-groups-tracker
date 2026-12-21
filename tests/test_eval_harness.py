"""eval_harness: the standard metrics (knowledge/eval-metrics-harness.md) on hand-built cases."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import eval_harness as eh  # noqa: E402


def test_distribution_payoff_numbers():
    d = eh.distribution([3.0, -1.0, -1.0, 5.0, -1.0])
    assert d["n"] == 5 and d["win"] == 0.4 and d["avg_win"] == 4.0 and d["avg_loss"] == -1.0
    assert d["payoff"] == 4.0 and d["profit_factor"] == 8 / 3
    assert math.isclose(d["expectancy"], 0.4 * 4 - 0.6 * 1) and math.isclose(d["mean"], 1.0)
    assert d["max"] == 5.0 and d["min"] == -1.0 and d["median"] == -1.0
    assert eh.distribution([])["n"] == 0


def test_fwd_window_pads_past_the_end():
    X = np.arange(10.0).reshape(5, 2)
    w = eh.fwd_window(X, np.array([0, 3]), np.array([1, 0]), 3)
    assert w[0].tolist() == [3.0, 5.0, 7.0]
    assert w[1, 0] == 8.0 and np.isnan(w[1, 1:]).all()


def test_excursions_and_e_ratio():
    H = np.array([[11, 12, 13]], float)
    L = np.array([[9.5, 9, 10]], float)
    ex = eh.excursions(H, L, [10.0], [1.0], days=(1, 3))
    assert ex["by_day"][1]["mfe_atr"] == 1 and ex["by_day"][1]["mae_atr"] == -0.5 and ex["by_day"][1]["e_ratio"] == 2
    assert ex["by_day"][3]["mfe_atr"] == 3 and ex["by_day"][3]["mae_atr"] == -1
    assert ex["time_to_mfe"]["median"] == 3 and ex["time_to_mae"]["median"] == 2


def test_barrier_race_stop_first_on_a_shared_bar_and_timeout():
    H = np.array([[10.5, 12.1], [12.5, 13], [10.2, 10.3]], float)
    L = np.array([[9.5, 9.8], [8.9, 9], [9.9, 9.9]], float)
    r = eh.barrier_race(H, L, [10, 10, 10], [1, 1, 1], up=2, down=1)
    assert r.tolist() == [1, -1, 0]
    races = eh.barrier_races(H, L, [10, 10, 10], [1, 1, 1], races=((2, 1),))
    assert races["+2/-1"]["hit"] == 1 / 3 and races["+2/-1"]["timeout"] == 1 / 3


def test_squat_and_green_day():
    C = np.array([[9.0, 11, 12], [10.5, 10.6, 10.7]])
    s = eh.squat(C, entry_low=[9.5, 9.5], entry=[10, 10], days=(3,))
    assert s["below_low_3d"] == 0.5 and s["green_d1"] == 0.5


def test_relative_and_risk():
    rel = eh.relative([0.10, 0.02], [0.05, 0.04], beta=[2.0, 1.0], atr_pct=[0.05, 0.02])
    assert math.isclose(rel["excess"]["mean"], 0.015)
    assert math.isclose(rel["alpha_beta_adj"]["mean"], ((0.10 - 0.10) + (0.02 - 0.04)) / 2)
    assert math.isclose(rel["vol_adj"]["mean"], (2 + 1) / 2)
    rr = eh.risk_ratios([2.0, -1.0, -1.0, 4.0])
    assert rr["sortino"] > rr["sharpe"] > 0


def test_ulcer_r_curve_counts_from_zero():
    u = eh.ulcer(np.cumsum([-1.0, -1.0, 5.0, -1.0]))
    assert u["max_dd"] == -2.0 and u["longest_underwater"] == 2
    p = eh.ulcer([100.0, 50.0, 100.0], kind="price")
    assert p["max_dd"] == -50.0


def test_operations():
    sig = pd.DataFrame({"A": [1, 1, 0, 0], "B": [0, 1, 1, 0], "C": [0, 1, 1, 0]}, dtype=bool)
    o = eh.operations(sig, group_of={"A": "x", "B": "y", "C": "y"}, hold=2)
    assert o["zero_days"] == 0.25 and o["per_day_mean"] == 1.5
    assert math.isclose(o["max_group_share_mean"], 2 / 3)
    assert math.isclose(o["turnover"], (2 / 3 + 0) / 2)


def test_newey_west_is_smaller_than_naive_on_overlapping_returns():
    rng = np.random.default_rng(0)
    daily = rng.normal(0.001, 0.02, 3000)
    h10 = pd.Series(daily).rolling(10).sum().dropna().to_numpy()
    naive = h10.mean() / (h10.std(ddof=1) / math.sqrt(len(h10)))
    nw = eh.newey_west_t(h10, lag=9)
    assert abs(nw) < abs(naive) / 2
    assert math.isclose(eh.newey_west_t(daily, 0), daily.mean() / (daily.std() / math.sqrt(len(daily))), rel_tol=1e-9)


def test_rank_ic_quintiles_and_double_sort():
    rng = np.random.default_rng(1)
    n = 40 * 50
    df = pd.DataFrame({"date": np.repeat(np.arange(40), 50), "f": rng.random(n), "g": rng.random(n)})
    df["y"] = df["f"] + rng.normal(0, 0.3, n)
    ic = eh.rank_ic(df, "f", "y")
    s = eh.ic_summary(ic, 0)
    assert s["days"] == 40 and s["mean_ic"] > 0.5 and s["pos_days"] == 1.0
    qt = eh.quintile_table(df, "f", {"mean_y": lambda d: d["y"].mean()})
    assert qt["n"].sum() == n and eh.monotonic(qt["mean_y"].tolist()) == "up"
    g = eh.double_sort(df, "f", "g", lambda d: len(d))
    assert g.shape == (3, 3) and sum(int(x) for x in g.to_numpy().ravel()) == n
    assert eh.monotonic([1, 3, 2]) == "peak Q2" and eh.monotonic([3, 2, 1]) == "down"


def test_distribution_ev_notes_match_evlib():
    # pattern 18 / evlib.ev(): tail shares, big share, halves, years positive, worst year, losing streak
    r = [12.0, -1, -1, -1, 6, -1] * 10 + [-1, -1, -1, 2] * 10
    years = [2018] * 60 + [2023] * 40
    dates = list(range(100))
    d = eh.distribution(r, years=years, dates=dates)
    assert math.isclose(d["share_5r"], 20 / 100) and math.isclose(d["share_10r"], 10 / 100)
    assert math.isclose(d["big_share"], (120 + 60) / (120 + 60 + 20))
    assert math.isclose(d["h1"], 14 / 6) and math.isclose(d["h2"], -1 / 4)
    assert d["years_pos"] == "1/2" and math.isclose(d["worst_year"], -0.25) and d["worst_year_at"] == 2023
    assert math.isclose(d["by_year"][2018], 14 / 6) and math.isclose(d["by_year"][2023], -0.25)
    assert "profit_factor" in d and "tail_ratio" in d and "payoff" in d   # a strict superset of evlib.ev()
    assert d["streak"] == 4   # the first part ends on −1, then −1, −1, −1


def test_distribution_halves_need_30_trades_and_streak_uses_dates():
    d = eh.distribution([1.0] * 10 + [-1.0] * 40, years=[2019] * 10 + [2024] * 40)
    assert math.isnan(d["h1"]) and d["h2"] == -1.0
    d = eh.distribution([-1.0, 5.0, -1.0, -1.0], dates=[3, 0, 1, 2])   # in date order: 5, -1, -1, -1
    assert d["streak"] == 3
    assert "share_5r" not in eh.distribution([0.01, -0.02], tail_r=())


def test_bracket_key_name():
    H = np.array([[12.5, 13]], float)
    L = np.array([[9.8, 9.9]], float)
    races = eh.barrier_races(H, L, [10], [1], races=((2, 1),))
    assert races["+2/-1"]["bracket_r_timeout_0"] == 2.0
