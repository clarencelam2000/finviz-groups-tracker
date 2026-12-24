"""recheck_rule_search.py: pair sums, the cluster flips, and a planted rule found among noise."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import recheck_rule_search as rs  # noqa: E402


def _data(edge, n=8000, conds=14, seed=1):
    g = np.random.default_rng(seed)
    M = g.random((n, conds)) < .4
    r = g.normal(0, 2, n) + edge * (M[:, 0] & M[:, 1])
    return M, [str(i) for i in range(conds)], r, [np.arange(n)], (np.arange(n) >= n // 2).astype(int)


def test_pair_sums_match_masks():
    M, _, r, _, _ = _data(0, 900, 4)
    S = rs.pair_sums(M.astype(np.float32), r.astype(np.float32), block=200)
    assert abs(S[1, 2] - r[M[:, 1] & M[:, 2]].sum()) < .05 and abs(S[3, 3] - r[M[:, 3]].sum()) < .05


def test_flip_keeps_a_stock_together():
    out = rs.flip(np.array([1.0, 2, 3, 4]), np.array([0, 0, 1, 1]), np.random.default_rng(0))
    assert abs(out[1] / out[0]) == 2 and np.sign(out[0]) == np.sign(out[1]) and np.sign(out[2]) == np.sign(out[3])


def test_one_stock_repeated_is_not_a_rule():
    g = np.random.default_rng(3)
    n, stock = 6000, np.repeat(np.arange(200), 30)
    M = np.repeat(g.random((200, 12)) < .4, 30, 0)
    r = np.repeat(g.normal(0, 2, 200), 30) + g.normal(0, .1, n)
    half = np.tile([0, 1], n // 2)
    f = [str(i) for i in range(12)]
    assert rs.fair_search(M, f, r, [np.arange(n)], half, 200, 100).luck.min() <= .01      # each trade on its own: fooled
    assert rs.fair_search(M, f, r, [stock], half, 200, 100).luck.min() > .05


def test_planted_rule_is_found_and_noise_is_not():
    t = rs.fair_search(*_data(1.0), least=200, runs=120)
    top = t.iloc[0]
    assert (top.i, top.k) == (0, 1) and top.luck <= .02
    assert rs.fair_search(*_data(0), least=200, runs=120).luck.min() > .05


def test_pairs_need_different_features_and_enough_trades():
    M, f, r, y, h = _data(0, 2000, 4)
    t = rs.fair_search(M, ["a", "a", "b", "c"], r, y, h, least=100, runs=10)
    assert not ((t.i == 0) & (t.k == 1)).any() and (t.n >= 100).all()


def test_same_day_compares_only_days_with_both():
    r, day = np.array([2.0, 0, 4, 9]), np.array([0, 0, 1, 2])
    assert rs.same_day(r, day, np.array([True, False, True, False])) == (2.0, 0.0)


def test_a_good_month_for_everyone_is_not_a_rule_and_the_worst_clustering_counts():
    g = np.random.default_rng(4)
    n, month = 6000, np.repeat(np.arange(40), 150)
    M = np.repeat(g.random((40, 12)) < .4, 150, 0)
    r, half = np.repeat(g.normal(0, 1, 40), 150) + g.normal(0, .5, n), (month >= 20).astype(int)
    f = [str(i) for i in range(12)]
    assert rs.fair_search(M, f, r, [np.arange(n)], half, 200, 100).luck.min() <= .01
    assert rs.fair_search(M, f, r, [np.arange(n), month], half, 200, 100).luck.min() > .05


def test_flip_luck_and_its_print():
    g = np.random.default_rng(5)
    e = g.normal(0, 1, 500)
    e -= e.mean()
    out = rs.flip_luck(np.mean, e, .3, {"each": np.arange(500), "two": np.repeat([0, 1], 250)}, 400)
    assert out["each"] < .01 < out["two"] or out["two"] == 0
    assert rs.pct(0, 100) == "<1%" and rs.pct(.05, 100) == "5.0%"
