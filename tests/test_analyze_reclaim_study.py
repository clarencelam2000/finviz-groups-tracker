"""RECLAIM-WATCH / MA-CROSS: pure helpers of analyze_ma_cross.py and analyze_reclaim_watch.py."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_ma_cross as x  # noqa: E402
import analyze_reclaim_watch as w  # noqa: E402


def test_cross_is_bought_even_when_the_day_closes_back_under():
    # closes under 100, crosses in bar 1, fails by the close
    d = x.walk([101, 99, 101], [101, 102, 101], [98, 98.5, 97], [99, 101, 97.5], 100, pre=1)
    assert d["cross"] == (1, 100, 98, False)            # at the level, stop = the low before that bar
    assert d["bar"] == (1, 101, 98, False) and d["read330"][1] == 101 and "close" not in d


def test_cross_that_opens_over_the_level_pays_the_open_and_a_new_low_in_that_bar_counts_as_stopped():
    assert x.walk([99, 101], [99.5, 103], [98, 99], [99, 102], 100)["cross"] == (1, 101, 98, False)
    assert x.walk([99, 99], [99.5, 103], [98, 97], [99, 102], 100)["cross"][3] is True


def test_dip_inside_one_bar_is_bought_at_that_bars_close_and_no_undercut_is_no_trade():
    # opened under, touched the level in bar 0 and failed: only the best-case way buys it
    assert x.walk([99, 98], [101, 99], [98, 97], [99, 98], 100) == {"best": (0, 100, 98, False)}
    d = x.walk([101, 102], [103, 104], [99, 101], [102, 103], 100)
    assert d["cross"] == d["bar"] == (0, 102, 99, False) and d["close"] == (1, 103, 99, False)
    assert x.walk([101], [102], [100.5], [101], 100) == {}


def test_rest_of_day_stops_at_the_open_on_a_gap():
    assert x.rest_of_day([10, 8], [9.5, 7], 0, 9) == 8 and x.rest_of_day([10, 9.5], [9.5, 8], 0, 9) == 9
    assert x.rest_of_day([10, 9.5], [8, 9.4], 0, 9) is None     # the entry bar itself doesn't count


def test_shuffles_stay_inside_the_year():
    yr = np.repeat([2020, 2021], 50)
    g = [np.nonzero(yr == y)[0] for y in (2020, 2021)]
    for how in (w.slide, w.deal):
        ix = how(g, np.random.default_rng(1))
        assert sorted(ix) == list(range(100)) and (yr[ix] == yr).all()


def _cuts(n, rng):
    real = rng.random(n) < .5
    tiny = np.zeros(n, bool)
    tiny[rng.choice(n, 12, replace=False)] = True
    return [real, tiny]


def test_a_tiny_cut_drowns_a_real_edge_in_raw_gaps_but_not_in_fair_ones():
    rng = np.random.default_rng(4)
    n, yr = 2000, np.repeat([2019, 2020, 2022, 2023], 500)
    cuts, whole = _cuts(n, rng), [np.ones(n, bool)]
    r = rng.standard_t(3, n) + .35 * cuts[0]
    assert w.luck(r, yr, 0, cuts, whole, w.deal, fair=False, runs=400)[1] > .1
    assert w.luck(r, yr, 0, cuts, whole, w.deal, fair=True, runs=400)[1] < .03


def test_fair_line_is_honest_when_nothing_is_there():
    rng = np.random.default_rng(9)
    yr = np.repeat([2019, 2022], 200)
    hits = []
    for _ in range(120):
        cuts = [rng.random(400) < p for p in (.5, .3, .05)]
        r = rng.normal(0, 1, 400)
        best = max(range(3), key=lambda k: w.gaps(r[:, None], cuts, [np.ones(400, bool)])[k, 0] * np.sqrt(cuts[k].mean() * (1 - cuts[k].mean())))
        hits.append(w.luck(r, yr, best, cuts, [np.ones(400, bool)], w.slide, runs=150)[1] <= .05)
    assert np.mean(hits) < .12


def test_draw_compares_with_the_same_days_only():
    d = pd.to_datetime(["2024-01-02", "2024-01-03"])
    base = pd.DataFrame({"date": np.repeat(d, 50), "r": np.repeat([1.0, -1.0], 50)})
    ev = pd.DataFrame({"date": [d[0], d[0], d[1]], "r": [2.0, 2.0, 2.0]})
    m, b, p = w.draw(ev, base, "r", runs=200)
    assert m == 2 and abs(b - 1 / 3) < 1e-9 and p < .01


def test_split_watch_keeps_one_reclaim_per_day_and_takes_it_out_of_the_baseline():
    t = pd.DataFrame({"sym": list("AAABB"), "date": pd.Timestamp("2024-01-02"), "setup": ["rec_e9_lod", "rec_e21_lod", "any", "any", "rec_e9_lod"],
                      "recent": True, "now": [False] * 4 + [True]})
    one, base = w.split_watch(t)
    assert list(one.sym) == ["A"] and list(base.sym) == ["B"]
