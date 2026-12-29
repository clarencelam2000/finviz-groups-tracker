"""PICKS-FROM-LISTS: one open trade at a time per stock and list."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_picks_buckets as pb  # noqa: E402
import edge_board as eb  # noqa: E402


def _rise(n=140, drop=None):
    c = 100 * 1.005 ** np.arange(n)
    if drop:
        c[drop:] = c[drop - 1] * 0.8
    return eb.series(c * 0.999, c * 1.004, c * 0.99, c), n - 1


def test_a_stock_listed_every_day_is_one_trade_until_it_is_sold():
    S, end = _rise()
    got = pb.one_at_a_time(S, np.arange(70, 120), end)
    assert [t for t, _ in got] == [70] and got[0][1] > 0


def test_a_new_trade_needs_the_last_one_sold_and_a_close_over_the_50_day():
    S, end = _rise(drop=100)
    assert [t for t, _ in pb.one_at_a_time(S, np.array([70, 80, 99, 105, 110]), end)] == [70]
    assert pb.one_at_a_time(S, np.array([105]), end) == []


def test_every_day_counts_each_listed_night():
    S, end = _rise()
    got = pb.every_day(S, np.arange(70, 75), end)
    assert [t for t, _ in got] == [70, 71, 72, 73, 74] and got[0][1] == pb.one_at_a_time(S, np.array([70]), end)[0][1]
