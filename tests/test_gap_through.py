"""GAP-THROUGH (2026-12-29): the pure parts of scripts/analyze_gap_through.py."""

import numpy as np
import pandas as pd
import pytest

from scripts import analyze_gap_through as g


def _bars(rows):
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=pd.bdate_range("2026-01-05", periods=len(rows)).strftime("%Y-%m-%d"))


def test_gap_is_open_minus_the_prior_high_in_the_prior_days_atr():
    flat = [[10, 11, 9, 10]] * 20                       # ATR 2
    f = g.day_facts(_bars(flat + [[12, 13, 11.5, 12.5], [12, 14, 11, 13]])).iloc[-2:]
    assert f["gap"].iloc[0] == pytest.approx(0.5)       # opened 1 over the 11 high
    assert f["gap"].iloc[1] == pytest.approx(-1 / f["atr"].iloc[1])
    assert f["stop_chk"].iloc[0] == pytest.approx(1.5, abs=0.05)      # bought at 12, prior low 9


def test_bins_put_an_open_at_the_high_with_the_breaks_during_the_day():
    b = g.gap_bin(pd.Series([-1.0, 0.0, 0.05, 0.3, 5.0]))
    assert list(b.astype(str)) == [g.GAP_NAMES[0], g.GAP_NAMES[0], g.GAP_NAMES[1], g.GAP_NAMES[3], g.GAP_NAMES[5]]


def test_a_day_that_touched_both_depends_on_the_order():
    b = _bars([[10, 11, 9, 10], [10, 12, 8.9, 12], [12, 20, 12, 20], [20, 20, 9.5, 10]])
    s50 = np.array([10.0, 10, 11, 15])
    stopped = g.r_50day(b, 1, 11, 9, 1, True, s50)
    ran = g.r_50day(b, 1, 11, 9, 1, False, s50)
    assert stopped == pytest.approx((9 - 11 - 0.04) / 2.02)
    assert ran == pytest.approx((10 - 11 - 0.04) / 2.02)      # closed under the 50-day on the last bar
    gapped_stop = _bars([[10, 11, 9, 10], [11, 12, 10, 12], [8, 8.5, 7, 8]])
    assert g.r_50day(gapped_stop, 1, 11, 9, 1, True, np.array([10.0, 10, 10])) == pytest.approx((8 - 11 - 0.04) / 2.02)   # out at the open, under the stop
