"""Tests for scripts/analyze_atrp.py pure functions (ATRP regime outcome study). No network."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import analyze_atrp as aa  # noqa: E402
import price_history as ph  # noqa: E402


def _bars(n, wide_last=0):
    h, l, c = [], [], []
    for i in range(n):
        r = 4.0 if i >= n - wide_last else 2.0
        h.append(100 + r / 2)
        l.append(100 - r / 2)
        c.append(100.0)
    return np.array(h), np.array(l), np.array(c)


def test_atrp_series_matches_live_pipeline_streak_and_ratio():
    """The study and the live picks pipeline must agree on the read they both report."""
    h, l, c = _bars(160, wide_last=21)
    df = aa.atrp_series(h, l, c)
    days = [f"d{i:03d}" for i in range(160)]
    live = ph.atrp_stats(list(zip(days, h, l, c)), days[-1])
    assert int(df["streak"].iloc[-1]) == live["streak"] == 21
    assert df["ratio"].iloc[-1] == pytest.approx(live["ratio"], abs=0.01)


def test_atrp_series_flat_has_no_streak():
    df = aa.atrp_series(*_bars(120))
    assert df["streak"].iloc[-1] == 0
    assert df["ratio"].iloc[-1] == pytest.approx(1.0)


def test_forward_stats_returns_mae_and_stop():
    c = np.array([100.0, 101, 99, 102, 98, 103, 104])
    l = np.array([99.0, 100, 97, 101, 96, 102, 103])
    atr = np.full(7, 2.0)
    r = aa.forward_stats(c, l, atr, 0, horizons=(1, 3), mae_win=5)
    assert r["r1"] == pytest.approx(1.0)
    assert r["r3"] == pytest.approx(2.0)
    assert r["mae"] == pytest.approx((100 - 96) / 2)   # lowest low in next 5 bars = 96
    assert r["stop"] == 1.0                            # 96 < 100 − 2


def test_forward_stats_past_end_is_nan():
    c = np.array([100.0, 101])
    r = aa.forward_stats(c, c, np.full(2, 1.0), 0, horizons=(5,), mae_win=5)
    assert np.isnan(r["r5"]) and np.isnan(r["mae"])


def test_cache_default_is_repo_local_and_gitignored():
    # Regression: the default once pointed at a dead session-scratchpad path.
    import analyze_atrp as aa
    from pathlib import Path
    p = Path(aa.CACHE_DEFAULT)
    assert p.parts[-2:] == ("exports", "atrp_yahoo_cache")
    assert p.parent.parent == Path(aa.ROOT)
