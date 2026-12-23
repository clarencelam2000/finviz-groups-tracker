"""Tests for scripts/analyze_divergence.py's pure pieces (DIVERGENCE, 2026-12-22)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_divergence as ad  # noqa: E402


def test_pivots_highs_and_lows():
    x = np.array([1, 2, 3, 2, 1, 2, 4, 2, 1, 2, 5, 1, 0.5], float)
    assert list(ad.pivots(x, 2, "h")) == [2, 6, 10]
    assert list(ad.pivots(x, 2, "l")) == [4, 8]


def test_pair_events_needs_higher_high_inside_gap():
    x = np.array([1, 2, 3, 2, 1, 2, 4, 2, 1, 2, 5, 1, 0.5], float)
    p = ad.pivots(x, 2, "h")
    assert ad.pair_events(x, p, gap=(2, 60), kind="h") == [(6, 2), (10, 6)]
    assert ad.pair_events(x, p, gap=(5, 60), kind="h") == []          # pivots only 4 apart
    y = x.copy(); y[10] = 3.5                                          # lower high: no pair at 10
    assert ad.pair_events(y, ad.pivots(y, 2, "h"), gap=(2, 60), kind="h") == [(6, 2)]


def test_nh_events_picks_prior_extreme_and_cools_off():
    c = np.r_[np.linspace(1, 2, 70), np.linspace(2, 1.5, 10), np.linspace(1.5, 2.2, 10)]
    ev = ad.nh_events(c, "h")
    assert ev[0] == (60, 55)            # q = highest close in [0, 55]
    assert all(b[0] - a[0] >= ad.NH_COOL for a, b in zip(ev, ev[1:]))
    assert ev[-1][1] == 69              # the earlier peak


def test_race_down_first_and_both_counts_as_down():
    h = np.array([10.5, 10.5, 12.5]); low = np.array([9.5, 9.5, 9.5])
    assert ad.race(h, low, 10.0, 1.0) == 1
    assert ad.race(np.array([12.5]), np.array([7.5]), 10.0, 1.0) == -1   # same bar touches both
    assert ad.race(np.array([10.5]), np.array([9.5]), 10.0, 1.0) == 0


def test_armed_exit_waits_for_a_close_above_the_average():
    o = np.array([10, 10, 10, 11, 12, 11, 10.0]); low = o - 0.5; c = o + 0.2
    ma = np.array([11, 11, 11, 11, 11, 11.5, 11.5])
    assert ad.armed_exit(1, 9.0, o, low, c, ma, 60) == (pytest.approx(11.2), 5)
    # stop hit before any close above the average
    low2 = low.copy(); low2[2] = 8.5
    assert ad.armed_exit(1, 9.0, o, low2, c, ma, 60) == (9.0, 2)


def test_rsi_bounds_and_all_up_run():
    C = pd.DataFrame({"a": np.linspace(10, 20, 40), "b": 10 + np.sin(np.arange(40))})
    r = ad.rsi(C)
    assert r["b"].dropna().between(0, 100).all()
    assert np.isnan(r["a"].iloc[-1]) or r["a"].iloc[-1] == 100     # no down day: RSI undefined -> 100 in indicators()


def test_div_state_three_way():
    T = pd.DataFrame({f"age_bear_piv5_{x}": [3, 9999, 9999] for x in ad.INDS})
    for x in ad.INDS:
        T[f"age_bearctl_piv5_{x}"] = [9999, 4, 9999]
    assert list(ad.div_state(T, "bear", "piv5", "macd", 10)) == [2, 1, 0]
    assert list(ad.div_state(T, "bear", "piv5", "any", 10)) == [2, 1, 0]
