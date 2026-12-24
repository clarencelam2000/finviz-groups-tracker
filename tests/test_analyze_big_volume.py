"""BIG-VOLUME-BREAKOUT: the breakout sets and the yes/no comparison (scripts/analyze_big_volume.py)."""
import numpy as np
import pandas as pd
import pytest

from scripts.analyze_big_volume import at_the_close, breakouts, drop_top, exit_50, low_first, pair


def test_one_row_per_stock_day_and_entry():
    day = pd.Timestamp("2024-01-02")
    T = pd.DataFrame([(s, day, k) for s, k in (("A", "pdh"), ("A", "brk_e9_pdl"), ("A", "brk_e21_pdl"), ("A", "uar_e21"), ("B", "hh20"), ("B", "rmvp_pdl"), ("B", "rmvp_coil"))], columns=["sym", "date", "setup"])
    d = breakouts(T)
    assert sorted(zip(d.sym, d.kind)) == [("A", "base"), ("A", "pdh"), ("B", "coil"), ("B", "hh20")]


def _d():
    return pd.DataFrame({"sym": list("ABCDAB"), "j": [1, 1, 2, 2, 3, 3], "year": [2021, 2021, 2023, 2023, 2023, 2023], "r_eng_no2c": [10.0, 0, 2, 0, 4, 1]})


def test_drop_top_takes_out_whole_stocks():
    assert drop_top(_d(), 1) == pytest.approx(.75) and drop_top(_d(), 2) == pytest.approx(1 / 3)


def test_pair_reads_eras_and_the_same_day():
    g = pair(_d(), np.array([True, False, True, False, True, False]))
    assert g["n"] == 3 and g["yes"] == pytest.approx(16 / 3) and g["no"] == pytest.approx(1 / 3)
    assert g["gap0"] == 10 and g["gap1"] == pytest.approx(2.5) and g["same_day"] == pytest.approx(5)


def test_the_close_is_read_in_r_and_a_day_under_the_stop_is_stopped():
    d = pd.DataFrame({"entry": 10.0, "stop": 9.0, "atr": 0.0, "close": [9.5, 12.0, 11.0], "low": [9.2, 9.8, 8.9], "r_s50a": [-1.0, 5.0, -1.0]})
    z = at_the_close(d)
    assert z.alive.tolist() == [True, True, False] and z.red.tolist() == [True, False, False]
    assert z.now_r[0] == -.5 and z.late[0] == -1                  # bought at 9.50, stopped at 9
    assert z.late[1] == 1 and np.isnan(z.late[2])                 # sold at 15: +3 on 3 of risk


def test_exit_50_waits_for_a_close_over_the_average():
    c, s50 = np.array([10.0, 9.8, 10.5, 9.9]), np.full(4, 10.2)
    assert exit_50(c, c - .1, c, s50, 0, 9.0) == 9.9               # under it from the start: sold only after closing over
    assert exit_50(np.array([10, 8.5, 10, 10]), c - 2, c, s50, 0, 9.0) == 8.5
    assert exit_50(np.full(4, 10.4), np.full(4, 10.0), np.array([10.5, 10.1, 10.6, 9.9]), s50, 0, 9.0) == 10.1    # over it at the entry's close: armed


def test_slippage_is_charged_once_each_way():
    z = at_the_close(pd.DataFrame({"entry": 10.0, "stop": 9.0, "atr": 1.0, "close": [10.5], "low": [9.5], "r_s50a": [(12 - 10 - .04) / 1.02]}))
    assert z.now_r[0] == pytest.approx(.46 / 1.02) and z.late[0] == pytest.approx((12 - 10.5 - .04) / 1.52)


def test_low_first_keeps_certain_stops_and_red_closes_out():
    # entry 10, stop 9; next day sells at 12 (under the 50-day after closing over it) unless stopped
    c = np.array([[11.0, 11, 8.9, 9.8], [12, 12, 12, 12]])
    o = np.array([[9.5, 10.0, 9.5, 9.5], [11, 11, 11, 11]])
    low, s50 = np.array([[8.5, 8.5, 8.5, 9.5], [11, 11, 11, 11.0]]), np.array([[10.0] * 4, [13.0] * 4])
    D = pd.DataFrame({"entry": 10.0, "stop": 9.0, "atr": 0.0, "r_s50a": [-1.0, -1, -1, 2], "alive": [False, False, False, True]})
    brk, late, bad = low_first(D, o, low, c, s50, np.zeros(4, int), np.arange(4))
    assert brk.tolist() == [2, -1, -1, 2] and bad == 0        # bought at the open, and closed under the stop: stopped for sure
    assert late[0] == .5 and late[1] == .5 and np.isnan(late[2]) and np.isnan(late[3])
