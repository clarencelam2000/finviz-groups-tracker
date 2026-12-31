"""GAP-DATED / LIVE-LABELS: the pure helpers of scripts/analyze_live_labels.py (no price panel needed)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_live_labels as ll  # noqa: E402

NAN = np.nan


@pytest.mark.parametrize("bar, want", [((102, 104, 101, 103), 0), ((99, 104, 98, 103), 1), ((99, 101, 98, 99.5), 2), ((98, 99, 94, 98), 3), ((98, 99, 97, 98), 4), ((98, 99, 93, 94), 5)])
def test_label(bar, want):
    assert ll.label(*bar, 100, 95, (95, NAN), 0.01) == want


def test_walk_stop_and_50_day_exit():
    o, l, c = np.array([10, 11.0, 12, 9.4]), np.array([9.8, 10.5, 11.5, 9]), np.array([10.5, 11.5, 12, 9.2])
    r, days = ll.walk(o, l, c, np.full(4, 9.0), 0, 10.0, 9.5, 0.0, True)
    assert (r, days) == (pytest.approx((9.4 - 10) / 0.5), 3)          # opened under the stop: filled at the open
    assert ll.walk(o, l, c, np.full(4, 11.8), 1, 11.0, 10.0, 0.0, True)[0] == pytest.approx((9.4 - 11) / 1)
    assert ll.walk(o, l, c, np.full(4, 9.0), 0, 10.0, 9.9, 0.0, True)[0] == pytest.approx(-1)      # the entry day's low counts


def test_near50_splits_at_two_atr():
    k = np.array([260, 261, 262, 263] * 2)
    X = {"ext": np.tile([1.0, 3.0], (300, 1)), "dates": pd.bdate_range("2019-01-01", periods=300)}
    D = pd.DataFrame({"k": k, "j": [0] * 4 + [1] * 4, "gap_r": [2.0, -1, 2, 1] + [-1.0, -1, 1, -1], "gap_hold": 1, "in_r": NAN, "in_r2": NAN})
    D["date"], D["year"] = X["dates"][D.k], [2019, 2020] * 4
    D.loc[0, ["in_r", "in_r2"]] = 1.0
    D.loc[4, ["in_r", "in_r2"]] = 0.5
    g = ll.near50(D, X)["gap"]
    assert g["near"]["R"] == 1 and g["far"]["R"] == -0.5 and g["years_ahead"] == "2/2" and g["same_night"] == [1.5, 4]


def test_one_at_a_time_skips_a_trade_that_starts_inside_another():
    d = pd.DataFrame({"j": [1, 1, 1], "k": [10, 12, 20], "hold": [5, 3, 1]})
    assert list(ll.one_at_a_time(d)) == [True, False, True]
