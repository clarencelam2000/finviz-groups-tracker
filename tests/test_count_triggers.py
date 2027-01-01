import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import count_triggers as ct  # noqa: E402


def test_crosses_up_counts_the_crossing_day_only():
    a, b = pd.Series([1.0, 2, 3, 1, 2]), pd.Series([2.0, 2, 2, 2, 1])
    assert list(ct.crosses_up(a, b)) == [False, False, True, False, True]


def test_undercut_needs_the_prior_close_above():
    c = pd.Series([10.0] * 30 + [11, 11, 9, 11])
    x = pd.DataFrame({"low": [9.9] * 30 + [10.9, 9.0, 8.9, 9.0], "close": c, "volume": 1.0})
    u = ct.triggers(x, pd.Series([1.0] * len(c)))["Undercut of 21EMA"]
    assert u[31] and not u[32] and not u[33]
