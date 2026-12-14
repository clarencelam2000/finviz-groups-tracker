"""Tests for scripts/analyze_radar_stages.py (pure pieces: exits, setups, R stats, bands)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_radar_stages as st  # noqa: E402


def test_next_below_first_close_under_ma():
    c = np.array([10, 11, 9, 12, 8.0])
    ma = np.array([np.nan, 10, 10, 10, 10.0])
    assert st.next_below(c, ma).tolist() == [2, 2, 2, 4, 4]


def test_next_below_never():
    c = np.array([10, 11, 12.0])
    assert st.next_below(c, np.array([5, 5, 5.0])).tolist() == [3, 3, 3]


def test_exit_on_ma_close_keeps_uncapped_tail():
    c = np.array([10, 12, 20, 40, 30.0])
    o, l = c.copy(), c - 0.5
    ma = np.array([9, 10, 15, 25, 35.0])  # first close below: bar 4
    px, k = st.exit_trade(0, 10, 9.5, o, l, c, st.next_below(c, ma))
    assert (px, k) == (30.0, 4)


def test_exit_stop_fills_at_open_on_gap():
    c = np.array([10, 11, 7.0])
    o = np.array([10, 10.5, 7.5])
    l = np.array([9.8, 10.2, 7.0])
    px, k = st.exit_trade(0, 10, 9.8, o, l, c, st.next_below(c, np.zeros(3)))
    assert (px, k) == (7.5, 2)


def test_exit_stop_intraday_fills_at_stop():
    c = np.array([10, 11, 10.5])
    o = np.array([10, 10.5, 10.6])
    l = np.array([9.8, 10.2, 9.7])
    px, k = st.exit_trade(0, 10, 9.8, o, l, c, st.next_below(c, np.zeros(3)))
    assert (px, k) == (9.8, 2)


def test_exit_entry_day_stop_counts_for_pdh():
    c = np.array([10, 11, 12.0])
    l = np.array([9.0, 9.5, 11.0])
    nb = st.next_below(c, np.zeros(3))
    assert st.exit_trade(0, 10, 9.5, c, l, c, nb, check_entry_day=True) == (9.5, 0)


def test_exit_max_hold_and_no_later_bar():
    c = np.arange(1, 11, dtype=float)
    nb = st.next_below(c, np.zeros(10))
    assert st.exit_trade(0, 1, 0.5, c, c - 0.1, c, nb, max_hold=3) == (4.0, 3)
    px, k = st.exit_trade(9, 10, 9, c, c, c, nb)
    assert np.isnan(px) and k == 9


def test_setup_triggers_levels_from_prior_bar():
    o = np.array([10, 10.2, 9.0, 10.0])
    h = np.array([10.5, 11.0, 10.0, 12.0])
    l = np.array([9.5, 10.0, 8.5, 9.9])
    c = np.array([10.0, 10.8, 9.8, 11.5])
    nan = np.full(4, np.nan)
    ma = np.array([9.0, 9.5, 9.6, 9.7])
    t = st.setup_triggers(o, h, l, c, ma, nan, nan)
    idx, ent, stp = t["pdh"]
    assert idx.tolist() == [1, 3]
    assert ent.tolist() == [10.5, 10.0]  # max(open, prior high)
    assert stp.tolist() == [9.5, 8.5]  # prior low
    # bar 2: low 8.5 < prior low 10, close 9.8 < 10 → no PDL U&R; bar 3: low 9.9 > 8.5 → none
    assert t["uar_pdl"][0].tolist() == []
    # 10 EMA U&R at bar 2: low 8.5 < prior MA 9.5, close 9.8 > 9.5; buy close, stop day's low
    i, e, s = t["uar_ema10"]
    assert i.tolist() == [2] and e.tolist() == [9.8] and s.tolist() == [8.5]
    assert t["uar_ema21"][0].tolist() == []


def test_r_stats_curve_and_big_share():
    r = np.array([-1, -1, 0.5, 3, 12, np.nan])
    d = np.array([1, 1, 2, 3, 4, 5])
    out = st.r_stats(r, d)
    assert out["trades"] == 5
    assert out["ge1R"] == 40.0 and out["ge10R"] == 20.0 and out["ge20R"] == 0.0
    assert out["big_share_of_gains"] == round(12 / 15.5 * 100, 1)
    assert out["big_dates"] == 1
    assert st.r_stats(np.array([np.nan])) == {"trades": 0}


def test_band_label_includes_below_ma():
    edges = st.MA_BANDS
    assert st.band_label(-1.5, edges) == "<-1"
    assert st.band_label(-0.7, edges) == "-1..-0.5"
    assert st.band_label(0.2, edges) == "0..0.5"
    assert st.band_label(3, edges) == ">=2"
    assert st.band_label(np.nan, edges) == "n/a"


def test_last_fire():
    F = pd.DataFrame({"g": [False, True, False, False, True]})
    assert st.last_fire(F)["g"].tolist() == [-1, 1, 1, 1, 4]


def test_rolling_line_fit_straight_line_and_noise():
    idx = pd.RangeIndex(40)
    up = np.exp(np.linspace(0, 1, 40))
    rng = np.random.default_rng(0)
    C = pd.DataFrame({"up": up, "down": up[::-1], "noise": 100 + rng.normal(0, 1, 40)}, index=idx)
    f = st.rolling_line_fit(C, 20)
    assert f["up"].iloc[-1] > 0.99
    assert f["down"].iloc[-1] < -0.99
    assert abs(f["noise"].iloc[-1]) < 0.5
    assert np.isnan(f["up"].iloc[18])


def _trades(n=3000, seed=1):
    rng = np.random.default_rng(seed)
    T = pd.DataFrame({f: rng.normal(size=n) for f in st.CUT_FEATURES})
    T["dv"] = rng.uniform(15, 2000, n)
    T["grank"] = rng.integers(1, 20, n).astype(float)
    T["gbursts20"] = rng.integers(0, 10, n).astype(float)
    T["nhnl"] = rng.normal(size=n)
    T["setup"] = rng.choice(list(st.SETUPS), n)
    T["since_burst_day"] = rng.integers(-1, 21, n)
    T["j"] = np.repeat(np.arange(n // 10), 10)[:n]
    T["r_ema21"] = rng.normal(-0.1, 1, n)
    return T


def test_scorer_floor_is_worse_half_and_minimums(monkeypatch):
    monkeypatch.setattr(st, "CUT_MIN_TRADES", 10)
    monkeypatch.setattr(st, "CUT_MIN_DATES", 5)
    T = _trades()
    years = np.where(T["j"] < 150, 2020, 2021)
    r = T["r_ema21"].to_numpy()
    sc = st._Scorer(T, years, r)
    m = np.ones(len(T), bool)
    res = sc.score(m)
    assert res["floor"] == round(min(res["exp_halves"]), 3)
    assert res["years_beat"] == "0/2"  # the pool never beats itself
    assert sc.score(np.zeros(len(T), bool)) is None


def test_search_cuts_shapes(monkeypatch):
    monkeypatch.setattr(st, "CUT_MIN_TRADES", 50)
    monkeypatch.setattr(st, "CUT_MIN_DATES", 20)
    T = _trades()
    years = np.where(T["j"] < 150, 2020, 2021)
    out = st.search_cuts(T, years, noise_runs=2)
    assert out["pairs_scored"] > 0 and out["noise_line"]["floor"] is not None
    assert "x21 in [-1,0)" in out["singles"]
    first = next(iter(out["pairs_by_floor"].values()))
    assert {"floor", "tail_lift_floor", "years_beat", "by_year"} <= set(first)
