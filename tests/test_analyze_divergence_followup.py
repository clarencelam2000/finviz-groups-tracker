"""Pure helpers of scripts/analyze_divergence_followup.py."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_divergence_followup as f


def _frame(c):
    c = np.asarray(c, float)
    return pd.DataFrame(dict(open=c, high=c + .5, low=c - .5, close=c, volume=1e7), index=pd.bdate_range("2020-01-01", periods=len(c)))


def _path():
    """Fast rise, dip, slow grind to a higher high, fall: RSI and PPO both lower at the second peak."""
    flat = 100 + np.sin(np.arange(80))
    a = np.linspace(101, 140, 20); b = np.linspace(139, 122, 10)
    g = np.linspace(122, 142, 35) + np.tile([0, -1.2], 18)[:35]; d = np.linspace(141, 110, 40)
    return _frame(np.r_[flat, a, b, g, d])


def test_swings_need_both_sides():
    x = np.array([1, 2, 3, 9, 3, 2, 1, 5, 6], float)
    assert list(f.swings(x, 3, 2)) == [3]
    assert 3 in f.swings(x, 3, 0) and 8 not in f.swings(x, 3, 2)


def test_bearish_divergence_found_and_dated_after_the_wait():
    z = f.indicators(_path())
    for right in (0, 5):
        E = f.finish(pd.DataFrame(f.events("X", z, "bear", right)))
        e = E[E["div"]].iloc[-1]
        assert e.d - e.i == right and e.r1 < e.r0


def test_no_look_ahead_in_the_signal():
    """Cutting the future off must not change an event already known."""
    d = _path(); keep = ["d", "i", "k", "r0", "r1", "rd", "pd_", "dist", "ma"]
    for right in (0, 2, 5):
        full = pd.DataFrame(f.events("X", f.indicators(d), "bear", right))[keep]
        cut = 146
        part = pd.DataFrame(f.events("X", f.indicators(d.iloc[:cut]), "bear", right))[keep]
        want = full[full.d < cut - 1].reset_index(drop=True)
        pd.testing.assert_frame_equal(part.reset_index(drop=True), want)


def test_bull_mirrors_bear():
    d = _path(); m = 300 - d[["open", "high", "low", "close"]]
    m = m.rename(columns={"high": "low", "low": "high"}).assign(volume=1e7)
    a = f.events("X", f.indicators(d), "bear"); b = f.events("X", f.indicators(m), "bull")
    assert [e["d"] for e in a] == [e["d"] for e in b]


def test_matched_recovers_a_known_gap():
    g = np.random.default_rng(0); n = 4000
    X = pd.DataFrame(dict(date=pd.bdate_range("2010-01-01", periods=n), dist=g.normal(size=n), ma=g.normal(size=n)))
    X["t"] = g.random(n) < 1 / (1 + np.exp(-X.dist)); X["y"] = X.dist + 0.5 * X.t
    assert abs(f.matched(X, "y")[0] - 0.5) < 0.2 < X.y[X.t].mean() - X.y[~X.t].mean() - 0.5
