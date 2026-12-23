"""DIVERGENCE-STREAKS: pure pieces of scripts/analyze_divergence_streaks.py."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_divergence_streaks as ds  # noqa: E402


def frame(peaks, rsi):
    """Price legs up to each peak and back, with the indicator set at each high."""
    n = 60 + 20 * len(peaks)
    c, r = 90 - np.arange(n) * 1e-3, np.full(n, 50.0)   # tiny drift down: a flat line has tied "highs"
    for i, (p, v) in enumerate(zip(peaks, rsi)):
        k = 70 + 20 * i
        c[k - 9:k + 1] = np.linspace(90, p, 10)
        c[k:k + 10] = np.linspace(p, 90, 10)[: len(c[k:k + 10])]
        r[k - 2:k + 3] = v
    ix = pd.bdate_range("2020-01-01", periods=n)
    return pd.DataFrame({"high": c + .5, "low": c - .5, "close": c, "atr": 1.0, "rsi": r, "ppo": r / 10}, index=ix)


def at(E, d):
    return E[E.d == d].iloc[0]


def test_strings_count_consecutive_diverging_steps():
    E = ds.strings(frame([100, 103, 106], [80, 70, 60]))
    assert (at(E, 90).n, at(E, 110).n, at(E, 110).up) == (1, 2, 2)


def test_string_resets_when_indicators_confirm():
    e = at(ds.strings(frame([100, 103, 106], [80, 60, 70])), 110)
    assert e.n == 0 and e.up == 2 and bool(e.conf)


def test_no_look_ahead():
    z = frame([100, 103, 106], [80, 70, 60])
    full, cut = ds.strings(z), ds.strings(z.iloc[:111])
    pd.testing.assert_frame_equal(full[full.d <= 110].reset_index(drop=True), cut)


def test_weekly_bars():
    ix = pd.bdate_range("2024-01-01", periods=10)
    d = pd.DataFrame({k: np.arange(10.0) for k in ("open", "high", "low", "close", "volume")}, index=ix)
    w = ds.weekly(d)
    assert list(w.open) == [0, 5] and list(w.high) == [4, 9] and list(w.low) == [0, 5] and list(w.volume) == [10, 35]


def test_spells_counts_separate_runs():
    assert ds.spells([True, True, False, True, False]) == 2 and ds.spells([False]) == 0


def test_exit_after_never_exits_later_than_the_normal_exit():
    b = np.array([False, False, True, False, True, False])
    assert ds.exit_after(5, None, b) == (5, 5) and ds.exit_after(5, 2, b) == (2, 4)
    assert ds.exit_after(5, 4, b) == (4, 5) and ds.exit_after(3, 4, b) == (3, 3)
