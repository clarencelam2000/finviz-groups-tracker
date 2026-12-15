"""Tests for scripts/analyze_leaders.py (LEADERS study) — pure frame builder on synthetic bars."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_leaders as al  # noqa: E402


def test_basket_frames_share_count_and_median_index():
    n = 320
    idx = pd.bdate_range("2025-01-02", periods=n)
    cols = {"UP1": np.linspace(50, 150, n), "UP2": np.linspace(60, 160, n), "FLAT": np.full(n, 100.0)}
    for i in range(6):
        cols[f"F{i}"] = np.linspace(100, 100 + i, n)
    C = pd.DataFrame(cols, index=idx)
    baskets = {"Hot": ["UP1", "UP2", "FLAT"], "Cold": [f"F{i}" for i in range(6)], "Tiny": ["UP1"]}
    share, count, elig, bidx = al.basket_frames(baskets, C)
    assert set(share.columns) == {"Hot", "Cold"}               # Tiny < MIN_BASKET_NAMES
    last = idx[-1]
    assert count.at[last, "Hot"] == 2 and elig.at[last, "Hot"] == 3
    assert share.at[last, "Hot"] == 2 / 3 * 100
    assert count.at[last, "Cold"] == 0
    assert np.isnan(share.iloc[0]["Hot"])                       # no template read yet
    assert bidx["Hot"].iloc[-1] > 1.0                           # median member (UP2) rose
