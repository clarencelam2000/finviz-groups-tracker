"""REVISIT-LIST: scoring a rule against the same day's other trades (scripts/shortlist_rules.py)."""
import numpy as np
import pytest

from scripts.shortlist_rules import MIN_YEAR, passes, score


def _s(r, day, m, year=None, half=None, month=None):
    day = np.asarray(day)
    z = np.zeros(len(day), int)
    return score(np.asarray(r, float), day, z if month is None else np.asarray(month), z if year is None else np.asarray(year), z if half is None else np.asarray(half), np.asarray(m, bool))


def test_gap_is_against_the_same_day_and_a_day_alone_is_left_out():
    x = _s([3, 1, 5, 4, 9], [0, 0, 1, 1, 2], [1, 0, 1, 0, 1])       # day 2 has no other trade
    assert x["n"] == 3 and x["gap"] == pytest.approx((2 + 1) / 2) and x["r"] == pytest.approx(17 / 3)


def test_months_count_equally():
    x = _s([10, 0, 10, 0, 10, 0, 1, 3], [0, 0, 1, 1, 2, 2, 3, 3], [1, 0] * 4, month=[0] * 6 + [1] * 2)
    assert x["gap"] == pytest.approx(7) and x["month_gap"] == pytest.approx((10 - 2) / 2)


def test_a_year_needs_enough_trades():
    n = MIN_YEAR
    x = _s([1, 0] * n + [1, 0], list(np.repeat(np.arange(n + 1), 2)), [1, 0] * (n + 1), year=[2020] * 2 * n + [2021] * 2)
    assert (x["years"], x["of"]) == (1, 1)


def test_the_bar():
    ok = {"h0": .1, "h1": .1, "g0": .1, "g1": .1, "month_gap": .1, "gap": .15, "years": 7}
    assert passes(ok) and not any(passes({**ok, **b}) for b in ({"h0": -.1}, {"g1": 0}, {"month_gap": -.1}, {"gap": .14}, {"years": 6}))
