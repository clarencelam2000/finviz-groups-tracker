"""U&R-21-BENT: pure helpers of scripts/analyze_uar21_pullback.py."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_uar21_pullback as u  # noqa: E402


def test_readings_count_closes_under_the_9ema_and_that_is_the_9ema_falling():
    rng = np.random.default_rng(3)
    c = 100 * np.exp(np.cumsum(rng.normal(0, .02, 200)))
    R = u.readings(c * 1.01, c, np.full(200, 2.0))
    e9 = u.ema(c, 9)
    fell = u.streak(np.r_[False, np.diff(e9) < 0])
    assert list(R.under9[30:]) == list(fell[30:]) and R.under9.max() > 1


def test_depth_and_sessions_since_the_high():
    c = np.r_[np.linspace(80, 100, 30), 96, 94.0]
    R = u.readings(c, c, np.full(32, 2.0))
    assert R.depth.iloc[-1] == 3 and R.since_hi.iloc[-1] == 2 and np.isnan(R.depth.iloc[5])


def test_noise_line_tells_a_planted_edge_from_none():
    rng = np.random.default_rng(1)
    n = 4000
    d = pd.DataFrame({"year": np.repeat([2019, 2020, 2022, 2023], n // 4), "under9": rng.integers(0, 6, n),
                      "depth": rng.uniform(0, 5, n), "gap921": rng.uniform(0, 1.5, n), "since_hi": rng.integers(0, 20, n)})
    d["none"] = rng.normal(0, 1, n)
    d["real"] = d.none + (d.under9 >= 1)
    assert u.noise_line(d, "real", 60)[1] == 0 and u.noise_line(d, "none", 60)[1] > .2
