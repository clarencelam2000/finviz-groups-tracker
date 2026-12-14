"""Pure pieces of the theme-radar outcome study (scripts/analyze_theme_radar.py)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_theme_radar as atr  # noqa: E402

DATES = pd.bdate_range("2026-01-05", periods=30)


def test_forward_excess_enters_at_close_of_next_session():
    # basket A gains 1% only on session 2; B flat. Signal on session 0 with h=1 covers
    # session 2 (entry at the close of session 1), so it sees the gain.
    R = pd.DataFrame(0.0, index=DATES, columns=["A", "B"])
    R.iloc[2, 0] = 0.01
    fx = atr.forward_excess(R, 1)
    assert fx.iloc[0, 0] > 0 and fx.iloc[0, 0] == -fx.iloc[0, 1]
    assert abs(fx.iloc[1, 0]) < 1e-12  # session 1's window is session 3: nothing


def test_score_collapses_per_date_before_averaging():
    fx = pd.DataFrame({"A": [0.02, 0.0], "B": [0.02, -0.01], "C": [0.0, 0.0]}, index=DATES[:2])
    ev = pd.DataFrame({"A": [True, False], "B": [True, True], "C": [False, False]}, index=DATES[:2])
    r = atr.score(ev, fx)
    # day 1 mean 0.02 (two events), day 2 mean -0.01 → mean of dates 0.005, not of events
    assert r["dates"] == 2 and r["events"] == 3
    assert abs(r["mean_pp"] - round(np.expm1(0.005) * 100, 2)) < 1e-9
    assert r["pos_dates"] == 50


def test_fresh_burst_needs_quiet_gap():
    z = pd.DataFrame(0, index=DATES, columns=["A"])
    burst = z.copy()
    burst.iloc[[2, 5, 28], 0] = 3   # 5 is within QUIET of 2; 28 is not (gap 23)
    counts = {"burst": burst, "lead": z, "lead_n": z + 10, "n": z + 10,
              "bonde": z, "surge": z}
    R = pd.DataFrame(0.0, index=DATES, columns=["A"])
    ev = atr.events_by_rule(counts, R, np.random.default_rng(0))
    fresh = ev["fresh_burst"]["A"]
    assert list(fresh[fresh].index) == [DATES[2], DATES[28]]
    assert ev["burst_day"]["A"].sum() == 3
