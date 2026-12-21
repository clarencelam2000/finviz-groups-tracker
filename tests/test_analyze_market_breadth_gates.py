"""Tests for the pure helpers in scripts/analyze_market_breadth_gates.py (BREADTH-GATES)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_market_breadth_gates as g  # noqa: E402
import market_state as ms  # noqa: E402


def test_sessions_since_counts_from_last_true():
    out = g.sessions_since([False, True, False, False, True, False])
    assert out[0] == 9999
    assert list(out[1:]) == [0, 1, 2, 0, 1]


def test_sessions_since_nan_is_false():
    out = g.sessions_since(pd.Series([np.nan, True, np.nan]))
    assert list(out) == [9999, 0, 1]


def test_rsi_bounds_and_trend():
    up = pd.Series(np.arange(1, 60, dtype=float))
    assert g.rsi_wilder(up).iloc[-1] > 99
    down = pd.Series(np.arange(60, 1, -1, dtype=float))
    assert g.rsi_wilder(down).iloc[-1] < 1


def test_ftd_series_matches_market_state_on_prefixes():
    rng = np.random.default_rng(3)
    # rally, a 15% drawdown, then a bounce with rising volume: exercises none → correction → ftd → post
    c = np.r_[np.linspace(100, 130, 120), np.linspace(130, 108, 25), np.linspace(108, 135, 80)]
    c = c * (1 + rng.normal(0, 0.004, len(c)))
    v = 1e6 * (1 + rng.random(len(c)))
    series = g.ftd_series(c, v)
    assert {"none", "correction"} <= set(series)
    for k in range(70, len(c), 7):
        assert series[k - 1] == ms.ftd_state(list(c[:k]), list(v[:k]))["state"]


def test_first_event_only_first_of_run():
    m = pd.Series([False, True, True, False, True])
    assert list(g.first_event(m)) == [False, True, False, False, True]


def test_p50_thrust():
    p = pd.Series([50, 30, 15, 25, 40, 55, 65, 70, 50, 65])
    t = g.p50_thrust(p, low=20, high=60, span=15)
    assert list(t[t].index) == [6]  # one thrust per washout: the later 65 needs a fresh close under 20
    # too slow: low more than `span` sessions back
    p2 = pd.Series([15] + [40] * 20 + [65])
    assert not g.p50_thrust(p2, span=15).any()


def test_prior_values_shifts_one_session():
    F = pd.DataFrame({"x": [1.0, 2.0, 3.0]}, index=["2020-01-02", "2020-01-03", "2020-01-06"])
    out = g.prior_values(F, ["2020-01-06", "2020-01-02"])
    assert out["x"].iloc[0] == 2.0
    assert np.isnan(out["x"].iloc[1])


def test_ev_row_per_date_weights_each_date_once():
    r = [1.0, 1.0, 1.0, -1.0]
    dates = ["2020-01-02"] * 3 + ["2020-01-03"]
    e = g.ev_row(r, [2020] * 4, dates)
    assert e["n"] == 4 and e["mean"] == pytest.approx(0.5)
    assert e["per_date"] == pytest.approx(0.0)
    assert e["dates"] == 2
    assert g.ev_row([np.nan], [2020], ["2020-01-02"]) == {"n": 0}


def test_gate_table_on_vs_rest():
    T = pd.DataFrame({"date": ["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07"],
                      "setup": ["pdh"] * 4, "r_sma50": [2.0, -1.0, -1.0, 4.0], "year": [2020] * 4})
    P = pd.DataFrame({"c": [True, False, False, True]})
    rows = g.gate_table(T, P, ["c"], {"c": 50.0}, setups=("pdh",), exits=("r_sma50",))
    assert rows[0]["cond"] == "ALL" and rows[0]["on"]["n"] == 4
    on = rows[1]
    assert on["on"]["mean"] == pytest.approx(3.0)
    assert on["rest"]["mean"] == pytest.approx(-1.0) and on["rest"]["n"] == 2
    assert on["sess_on"] == 50.0


def test_bin_and_since_masks():
    x = pd.Series([5, 15, 85, 95, np.nan])
    b = g.bin_masks(x)
    assert b["NDX p50 0-10"].tolist() == [True, False, False, False, False]
    assert b["NDX p50 90-100"].tolist() == [False, False, False, True, False]
    s = g.since_masks(pd.Series([0, 5, 200]), "NDX")
    assert s["NDX since p50<20: 0"].tolist() == [True, False, False]
    assert s["NDX since p50<20: 1-10"].tolist() == [False, True, False]
    assert s["NDX since p50<20: 121+"].tolist() == [False, False, True]


def test_downside_after_and_before():
    ret = np.array([np.nan, -0.02, 0.01, -0.005, -0.015, 0.03])
    s, big = g.downside(ret, 1, 3)           # days 2..4: +1%, -0.5%, -1.5%
    assert s == pytest.approx(-2.0) and big == 1
    s, big = g.downside(ret, 2, 2, before=True)  # days 1..2: -2%, +1%
    assert s == pytest.approx(-2.0) and big == 1
    assert g.downside(ret, 4, 3)[1] == -1    # runs past the end
    assert g.downside(ret, 1, 2, before=True)[1] == -1


def test_episode_low_until_recovery():
    close = np.array([100, 98, 95, 97, 101, 90.0])
    p50 = np.array([15, 12, 10, 30, 55, 20.0])
    k, drop, ln, rec = g.episode_low(close, p50, 0, recover=50, cap=120)
    assert (k, ln, rec) == (2, 4, True)
    assert drop == pytest.approx(-5.0)
    k, _, ln, rec = g.episode_low(close, p50, 0, recover=50, cap=2)
    assert (k, ln, rec) == (2, 2, False)


def test_fwd_path():
    c = np.array([100, 102, 99, 105.0])
    h = np.array([101, 103, 100, 106.0])
    lo = np.array([99, 101, 97, 104.0])
    r, mae, mfe = g.fwd_path(c, h, lo, 0, 3)
    assert r == pytest.approx(5.0) and mae == pytest.approx(-3.0) and mfe == pytest.approx(6.0)
    assert np.isnan(g.fwd_path(c, h, lo, 1, 3)[0])


def test_market_frame_columns_are_boolean():
    idx = pd.Index([f"2020-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 29)][:300])
    rng = np.random.default_rng(1)
    c = 100 * np.cumprod(1 + rng.normal(0, 0.01, len(idx)))
    q = pd.DataFrame({"open": c, "high": c * 1.01, "low": c * 0.99, "close": c, "volume": 1e6}, index=idx)
    B = pd.DataFrame({"pct_above_50": rng.uniform(0, 100, len(idx)), "pct_above_20": rng.uniform(0, 100, len(idx)),
                      "pct_new_low": rng.uniform(0, 20, len(idx)), "zweig_ema": rng.uniform(0.3, 0.7, len(idx))},
                     index=idx)
    F = g.market_frame(q, B, B)
    for k in ("NDX p50 >= 80", "NDX p50<20 within 20", "ctrl FTD window (app)", "x washout20, NOT QQQ 8% off"):
        assert F[k].dtype == bool
    assert (F["NDX p50 >= 80"] == (B["pct_above_50"] >= 80)).all()
