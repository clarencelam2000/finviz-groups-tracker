"""Tests for scripts/radar_measures.py and scripts/analyze_radar_measures.py (THEME-RADAR-MEASURES)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import radar_measures as rm  # noqa: E402
import analyze_radar_measures as am  # noqa: E402
import analyze_radar_position as pos  # noqa: E402


def _panel(values: dict, n=None):
    n = n or len(next(iter(values.values())))
    idx = pd.bdate_range("2024-01-01", periods=n)
    return pd.DataFrame(values, index=idx)


def test_true_range_uses_prior_close_gaps():
    H = _panel({"a": [10.0, 12.0]})
    L = _panel({"a": [9.0, 11.5]})
    C = _panel({"a": [9.5, 12.0]})
    tr = rm.true_range(H, L, C)
    assert tr["a"].iloc[0] == pytest.approx(1.0)
    assert tr["a"].iloc[1] == pytest.approx(2.5)   # high − prior close beats high − low


def test_roll_line_exact_line_has_zero_deviation():
    y = _panel({"a": np.arange(30, dtype=float) * 0.5 + 3})
    slope, dev = rm._roll_line(y, 20)
    assert slope["a"].iloc[-1] == pytest.approx(0.5)
    assert dev["a"].iloc[-1] == pytest.approx(0.0, abs=1e-6)
    assert np.isnan(slope["a"].iloc[18])


def _ohlc(close):
    C = _panel({"s": close})
    H, L = C * 1.01, C * 0.99
    O = C.shift(1).fillna(C)
    V = pd.DataFrame(1e6, index=C.index, columns=C.columns)
    A = rm.true_range(H, L, C).rolling(14).mean()
    return O, H, L, C, V, A


def test_orderly_features_separate_trend_from_chop():
    t = np.arange(120)
    rng = np.random.default_rng(0)
    smooth = _ohlc(100 * np.exp(0.004 * t))
    chop = _ohlc(100 + 5 * np.sin(t * 1.3) + rng.normal(0, 1, 120))
    fs = rm.orderly_features(*smooth)
    fc = rm.orderly_features(*chop)
    last = lambda f, k: f[k]["s"].iloc[-1]  # noqa: E731
    assert last(fs, "chop14") < last(fc, "chop14")
    assert last(fs, "line_dev") < last(fc, "line_dev")
    assert last(fs, "line_slope") > last(fc, "line_slope")
    assert last(fs, "ema_cross40") == 0 and last(fc, "ema_cross40") > 5
    assert last(fs, "above10_share") == 1.0
    assert last(fs, "pullback_atr") == pytest.approx(0.0)
    assert 0 < last(fs, "chop14") < 100 and 0 < last(fc, "chop14") < 100


def test_cond_mean_and_down_up_ratio():
    x = _panel({"a": [1.0, 3.0, 1.0, 3.0]})
    cond = _panel({"a": [True, False, True, False]})
    m = rm._cond_mean(x, cond, n=4)
    assert m["a"].iloc[-1] == pytest.approx(1.0)
    none = rm._cond_mean(x, cond & False, n=4)
    assert np.isnan(none["a"].iloc[-1])


def test_orderly_score_ranks_and_min_parts():
    idx = pd.bdate_range("2024-01-01", periods=1)
    feat = {k: pd.DataFrame({"good": [0.0], "bad": [1.0]}, index=idx) for k, _ in rm.ORDERLY_PARTS}
    sc = rm.orderly_score(feat)
    assert sc["good"].iloc[0] > sc["bad"].iloc[0]          # every part is "lower = more orderly"
    feat2 = {k: v.copy() for k, v in feat.items()}
    for k, _ in rm.ORDERLY_PARTS[:3]:
        feat2[k]["good"] = np.nan
    assert np.isnan(rm.orderly_score(feat2)["good"].iloc[0])   # 6 of 9 parts < ORDERLY_MIN_PARTS


def test_basket_index_and_group_measures():
    C = _panel({"a": [10.0, 11.0, 12.1], "b": [20.0, 20.0, 20.0]})
    b = rm.basket_index(C, ["a", "b"])
    assert b.iloc[0] == 1.0
    assert b.iloc[1] == pytest.approx(1.05)
    n = 80
    t = np.arange(n, dtype=float)
    C = _panel({"up": 100 + t, "down": 200 - t, "flat": np.full(n, 50.0)})
    V = pd.DataFrame(1e6, index=C.index, columns=C.columns)
    spy = pd.Series(100.0, index=C.index)
    G = rm.group_measures(C, V, {"g": ["up", "down", "flat"]}, spy)
    last = {k: v["g"].iloc[-1] for k, v in G.items()}
    assert last["p21"] == pytest.approx(100 / 3)            # only "up" above its 21 EMA (flat equals it)
    assert last["p_hi20"] == pytest.approx(200 / 3)         # "up" and "flat" at a 20-day closing high
    assert last["p_rs20"] == pytest.approx(100 / 3)
    assert 0.0 < last["flow_up20"] < 1.0
    assert last["dvol_ratio"] == pytest.approx(1.0, rel=0.1)
    assert last["p21_chg10"] == pytest.approx(0.0)


def test_group_rank_change_counts_climbers():
    # Two groups: "late" is flat then rallies, "early" rallies then goes flat. Once "late"
    # overtakes on 20-session return, its rank improves (positive change) and "early" falls.
    n = 60
    early = np.r_[100 + 2.0 * np.arange(30), np.full(30, 158.0)]
    late = np.r_[np.full(30, 100.0), 100 + 3.0 * np.arange(30)]
    C = _panel({"e": early, "l": late})
    V = pd.DataFrame(1e6, index=C.index, columns=C.columns)
    spy = pd.Series(100.0, index=C.index)
    G = rm.group_measures(C, V, {"early": ["e"], "late": ["l"]}, spy)
    for k in rm.RANK_CHG_NS:
        assert f"g_rank_chg{k}" in G
    ch = G["g_rank_chg10"]
    assert ch["late"].max() == 1 and ch["early"].min() == -1   # two groups: rank 2 -> 1 and 1 -> 2
    assert ch["late"].iloc[-1] == 0                            # settled: no change in the last 10
    assert np.isnan(ch["late"].iloc[0])                        # no rank 10 sessions back yet


def test_group_ft_series_counts_from_wave_day():
    burst_cum = np.array([0, 1, 1, 2, 3])
    basket = np.array([1.0, 1.0, 1.1, 1.2, 1.2])
    p21 = np.array([40.0, 50.0, 55.0, 70.0, 60.0])
    up = np.cumsum([0, 1, 1, 0, 1.0])
    tot = np.cumsum([1, 1, 1, 1, 1.0])
    g = rm.group_ft_series(1, burst_cum, basket, None, p21, up, tot)
    assert g["bursts"][1] == 1 and g["bursts"][4] == 3      # the wave day counts
    assert g["basket_up"][3] == pytest.approx(20.0)
    assert g["part_up"][3] == pytest.approx(20.0)
    assert g["flow"][4] == pytest.approx(2 / 3)
    assert "basket_rs" not in g


def test_held_above_and_new_high_since():
    c = np.array([5.0, 6, 7, 4, 8])
    ma = np.array([np.nan, 5, 5, 5, 5])
    h = rm.held_above(c, ma, 1)
    assert list(h) == [True, True, True, False, False]
    hi = np.array([np.nan, 5, 6, 7, 7])
    nh = rm.new_high_since(c, hi, 1)
    assert list(nh) == [False, False, True, True, True]


def test_simulate_position_accepts_boolean_gate():
    n = 30
    c = np.linspace(10, 13, n)
    o, l = c - 0.05, c - 0.2
    a = np.full(n, 0.5)
    trail = c - 5
    ent = np.full(n, np.nan)
    stp = np.full(n, np.nan)
    ent[2], stp[2] = c[2], l[2]
    intra = np.zeros(n, bool)
    no = np.zeros(n, bool)
    res = pos.simulate_position(0, o, l, c, trail, a, ent, stp, intra, no, probe=0.5, cut=True, adds=2)
    assert res["cut"] and res["end"] == pos.CUT_SESSION
    yes = np.ones(n, bool)
    res2 = pos.simulate_position(0, o, l, c, trail, a, ent, stp, intra, yes, probe=0.5, cut=True, adds=2)
    assert not res2["cut"]
    # a count gate still works and matches the boolean form
    cnt = np.full(n, 5)
    res3 = pos.simulate_position(0, o, l, c, trail, a, ent, stp, intra, cnt, probe=0.5, cut=True, adds=2, ft_min=3)
    assert res3["r"] == pytest.approx(res2["r"])


def test_opportunity_and_group_share():
    cols = pd.Index(["a", "b"])
    T = pd.DataFrame({"sym": ["a", "a", "b"], "j": [3, 3, 8], "r_ema21": [1.0, 4.0, 2.0]})
    opp = am.opportunity(T, cols, 12, 3.0)
    assert opp[2, 0] == 1 and opp[3, 0] == 0                # entry on 3 counts for t in [3 − WINDOW, 2]
    assert opp[:, 1].sum() == 0
    elig = np.ones((12, 2))
    elig[:, 1] = 0
    S = am.group_share(opp, elig, cols, {"g": ["a", "b"]}, pd.RangeIndex(12))
    assert S["g"].iloc[2] == 1.0                            # b not eligible → share over a only


def test_quintile_share_and_band_share():
    idx = pd.bdate_range("2024-01-01", periods=3)
    M = pd.DataFrame([[1, 2, 3, 4, 5]] * 3, index=idx, columns=list("abcde"), dtype=float)
    S = pd.DataFrame([[0, 0, 0.5, 0.5, 1.0]] * 3, index=idx, columns=list("abcde"))
    q = am.quintile_share(M, S)
    assert q["q_mean_pct"]["1"] == 0.0 and q["q_mean_pct"]["5"] == 100.0
    assert q["q5_minus_q1_pp"] == 100.0 and q["years_positive"] == "1/1"
    b = am.band_share(M * 20, S, (30, 50, 70))
    assert b["<30"]["mean_pct"] == 0.0 and b[">=70"]["mean_pct"] == 75.0


def test_attach_and_quintile_table():
    idx = pd.RangeIndex(4)
    P = pd.DataFrame({"a": [1.0, 2, 3, 4], "b": [10.0, 20, 30, 40]}, index=idx)
    T = pd.DataFrame({"sym": ["a", "b", "zz"], "j": [1, 3, 2]})
    out = am.attach(T, {"f": P}, P.columns)
    assert out["f"].tolist()[:2] == [1.0, 30.0] and np.isnan(out["f"].iloc[2])
    rng = np.random.default_rng(0)
    x = rng.normal(size=1000)
    r = x * 2
    qt = am.quintile_table(x, r, np.full(1000, 2024), np.arange(1000))
    assert qt["q"]["5"]["exp"] > qt["q"]["1"]["exp"]
    assert qt["years_q5_better"] == "1/1"
