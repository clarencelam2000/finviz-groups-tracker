"""Tests for scripts/analyze_overheat_twin_sweep.py (TWIN-SWEEP): the session mask, run count, per-session sums
and the circular-shift noise band."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_overheat_twin_sweep as tws  # noqa: E402
import analyze_market_breadth_gates as agm  # noqa: E402


def test_twin_mask_rsi_and_calm():
    rsi = np.array([75, 75, 75, 75, 60, 75], float)
    dd = np.array([-0.09, -0.01, -0.01, -0.01, -0.01, -0.01])
    m = tws.twin_mask(rsi, dd, 70, 2, 0.08)       # calm: more than 2 sessions since the 8% drawdown
    assert m.tolist() == [False, False, False, True, False, True]
    assert tws.twin_mask(rsi, dd, None, 0, 0.08).all()                 # no condition at all
    assert tws.twin_mask(rsi, dd, 70, 0, 0.08).tolist() == [True, True, True, True, False, True]


def test_twin_mask_nan_reads_false():
    rsi = np.array([np.nan, 80.0])
    dd = np.array([np.nan, np.nan])
    assert not tws.twin_mask(rsi, dd, 70, 0, 0.08)[0]
    assert not tws.twin_mask(rsi, dd, None, 10, 0.08).any()


def test_runs_counts_stretches():
    assert tws.runs(np.array([True, True, False, True, False, False, True])) == 3
    assert tws.runs(np.array([False, False])) == 0


def test_session_sums_and_gated_mean():
    prior = np.array([0, 0, 2, -1, 3])
    r = np.array([1.0, -1.0, 2.0, 5.0, np.nan])
    s, c = tws.session_sums(prior, r, 4)
    assert s.tolist() == [0.0, 0.0, 2.0, 0.0] and c.tolist() == [2.0, 0.0, 1.0, 0.0]
    mean, n = tws.gated_mean(np.array([True, False, True, False]), s, c)
    assert n == 3 and np.isclose(mean, 2.0 / 3)


def test_noise_band_brackets_zero_for_a_flat_series():
    s = np.ones(400)
    c = np.ones(400)
    mask = np.zeros(400, bool)
    mask[100:120] = True
    lo, hi = tws.noise_band(mask, s, c, base=1.0, valid=np.ones(400, bool), shifts=50, min_shift=20)
    assert lo == 0.0 and hi == 0.0


def test_prior_index_matches_prior_values():
    """Look-ahead guard: the sweep reads a condition at the same session as agm.prior_values (shift 1)."""
    cal = ["2017-01-03", "2017-01-04", "2017-01-05", "2017-01-06"]
    F = pd.DataFrame({"x": [10.0, 20.0, 30.0, 40.0]}, index=cal)
    dates = ["2017-01-06", "2017-01-04", "2017-01-05"]
    idx = tws.prior_index(cal, dates)
    assert idx.tolist() == [2, 0, 1]
    assert F["x"].to_numpy()[idx].tolist() == agm.prior_values(F, dates)["x"].tolist()


def test_scored_priors_keeps_first_entry_day():
    cal = pd.Index(["2016-12-29", "2016-12-30", "2017-01-03", "2017-01-04"])
    assert tws.scored_priors(cal, "2017-01-01").tolist() == [False, True, True, True]


def test_noise_band_flags_a_real_effect():
    """A mask on the one stretch of losing sessions sits below the 5th percentile of its shifted copies."""
    s = np.ones(600)
    s[300:330] = -2.0
    c = np.ones(600)
    mask = np.zeros(600, bool)
    mask[300:330] = True
    base = s.mean()
    lo, hi = tws.noise_band(mask, s, c, base=base, valid=np.ones(600, bool), shifts=100, min_shift=60)
    edge = s[mask].mean() - base
    assert edge < lo <= hi


def test_sessions_since_counts_from_last_hit():
    out = tws.sessions_since(np.array([False, True, False, False, True, False]))
    assert np.isnan(out[0]) and out[1:].tolist() == [0, 1, 2, 0, 1]
