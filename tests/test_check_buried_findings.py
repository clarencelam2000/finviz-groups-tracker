"""Pure helpers of scripts/check_buried_findings.py (BURIED-FINDINGS)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_buried_findings as cb  # noqa: E402


def test_shuffle_within_date_ignores_a_day_effect():
    # all of day 2's trades are good and all are "on": picking within the day adds nothing
    r = np.r_[np.zeros(50), np.ones(50)]
    day = np.r_[np.full(50, 1), np.full(50, 2)]
    lo, hi = cb.shuffled_within_date(r, day == 2, day, draws=50)
    assert lo == hi == 0.5


def test_shift_band_is_centred_near_zero_for_noise():
    rng = np.random.default_rng(0)
    day = np.arange(1000)
    lo, hi = cb.shifted_dates(rng.normal(0, 1, 1000), (day > 100) & (day < 300), day, draws=200)
    assert lo < 0 < hi


def test_check_reports_the_edge_halves_and_top_trades():
    T = pd.DataFrame({"r": [1.0, 3.0, -1.0, -1.0] * 40, "year": [2018] * 80 + [2023] * 80, "j": np.arange(160)})
    c = cb.check(T, pd.Series([True, True, False, False] * 40))
    assert c["n"] == 80 and c["r"] == 2 and c["edge"] == 1.5 and c["years"] == (2, 2)
    assert np.allclose(c["h"], (1.5, 1.5)) and c["drop"][0] < c["edge"]
