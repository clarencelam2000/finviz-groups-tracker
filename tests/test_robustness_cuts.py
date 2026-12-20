"""robustness_cuts: the cuts agree with a planted edge and stay near a coin flip on a random rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import robustness_cuts as rc  # noqa: E402


def _frame(n=3000, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.to_datetime("2018-01-01") + pd.to_timedelta(rng.integers(0, 9 * 365, n), unit="D")
    d = pd.DataFrame({"date": dates, "sym": rng.choice([f"S{i}" for i in range(60)], n), "r": rng.normal(0, 1, n)})
    d["year"] = d["date"].dt.year
    return d.sort_values("date").reset_index(drop=True), rng


def test_planted_edge_passes_every_cut():
    d, rng = _frame()
    m = pd.Series(rng.random(len(d)) < 0.3, index=d.index)
    d.loc[m, "r"] += 1.0
    s = rc.suite(d, m)
    assert s["edge"] > 0.5
    assert s["halves"]["h1"] > 0 and s["halves"]["h2"] > 0
    assert s["odd_even"]["odd"] > 0 and s["odd_even"]["even"] > 0
    assert s["loyo"]["worst"] > 0
    assert s["year_wins"]["wins"] == s["year_wins"]["years"]
    assert s["bootstrap"]["p_beats"] > 0.99
    assert s["random_halves"]["both_halves"] > 0.95


def test_random_rule_is_near_a_coin_flip():
    d, rng = _frame(seed=1)
    m = pd.Series(rng.random(len(d)) < 0.3, index=d.index)
    s = rc.suite(d, m)
    assert 0.1 < s["bootstrap"]["p_beats"] < 0.9
    assert s["random_halves"]["both_halves"] < 0.6


def test_drop_top_removes_the_named_stocks():
    d, rng = _frame(seed=2)
    m = pd.Series(d["sym"] == "S1", index=d.index)
    d.loc[m, "r"] += 5
    s = rc.drop_top(d, m)
    assert s["top"][0] == "S1"
    assert np.isnan(s["drop1"])   # nothing left in the rule once its only stock is dropped
