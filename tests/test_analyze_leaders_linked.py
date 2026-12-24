"""LEADERS-LINKED: the reading and its on/off table (scripts/analyze_leaders_linked.py)."""
import numpy as np
import pandas as pd

from scripts import market_state as ms
from scripts.analyze_leaders_linked import by_stretch, pullback, read, runs, share_linked


def test_share_counts_only_names_on_the_list_that_day():
    idx = pd.bdate_range("2024-01-01", periods=30)
    b = pd.Series(np.random.default_rng(0).normal(size=30), idx)
    R = pd.DataFrame({"with": b * 2, "against": -b, "off_list": b}, idx)
    on = pd.DataFrame({"with": True, "against": True, "off_list": False}, idx)
    s = share_linked(R, b, on, n=10)
    assert s.iloc[-1] == .5
    on.iloc[-1] = False
    assert np.isnan(share_linked(R, b, on, n=10).iloc[-1])      # an empty list is no reading, not 0%


def test_runs_counts_stretches():
    assert runs([True, True, False, True]) == 2
    assert runs([False, False]) == 0


def test_read_compares_on_with_off():
    n = 200
    d = pd.DataFrame({"date": pd.bdate_range("2021-09-01", periods=n), "r_eng_no2c": np.tile([2., -1.], n // 2)})
    d["year"] = d.date.dt.year
    g = read(d, np.tile([True, False], n // 2), 50)
    assert (g["n"], g["on"], g["off"], g["g0"], g["g1"], g["y"]) == (100, 2, -1, 3, 3, "2/2")
    assert np.isnan(read(d, np.arange(n) < 5, 50)["on"])        # under 20 trades: no number


def test_pullback_matches_the_billboard():
    c = pd.Series(100 * np.exp(np.cumsum(np.random.default_rng(3).normal(.001, .015, 420))))
    p = pullback(c)
    want = [ms.pullback_read(c.tolist()[:i + 1])["on"] for i in range(200, 420)]
    assert p.iloc[200:].tolist() == want
    assert 0 < sum(want) < len(want)


def test_by_stretch_takes_out_whole_stretches():
    flag = np.array([0, 1, 1, 0, 1, 0, 1, 0, 1, 0], bool)
    r = np.array([0, 5, 5, 0, 1, 0, 1, 0, -1, 0], float)
    x = by_stretch(r, np.arange(10), flag)
    assert (x["n"], x["ahead"], x["starts"][0]) == (4, 3, 1)
    assert round(x["gap"], 2) == 2.2
    assert round(x["b1"], 2) == .33
