"""Pure pieces of scripts/analyze_momentum_rank.py (STOCKBEE-MOMRANK): the TC2000 formulas from the
handoff's acceptance list (C/C10 indexing, C/AVGC10 window incl. bar t, minv3.1 intraday-safe
volume gate, $3 price boundary, IPO per-horizon NaN)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from analyze_momentum_rank import ev, mom_avg, mom_raw, sb_prefilter  # noqa: E402


def _frame(vals):
    return pd.DataFrame({"X": vals}, index=pd.bdate_range("2026-01-01", periods=len(vals)))


def test_mom_raw_divides_by_bar_t_minus_n():
    C = _frame([10.0] * 10 + [20.0])
    assert np.isclose(mom_raw(C, 10)["X"].iloc[-1], 2.0)
    assert np.isnan(mom_raw(C, 20)["X"].iloc[-1])


def test_mom_avg_window_includes_bar_t():
    C = _frame([10.0] * 10 + [20.0])
    # last 10 bars: nine 10s and the 20 -> mean 11
    assert np.isclose(mom_avg(C, 10)["X"].iloc[-1], 20 / 11)
    assert np.isnan(mom_avg(C, 20)["X"].iloc[-1])  # 11 bars: no 20-day score, no error


def test_prefilter_uses_prior_three_sessions_only():
    C = _frame([10.0] * 12)
    ok = sb_prefilter(C, _frame([100_000] * 11 + [5_000]))  # thin today, liquid before: passes
    assert bool(ok["X"].iloc[-1])
    bad = sb_prefilter(C, _frame([200_000] * 9 + [99_999, 200_000, 500_000]))  # t-2 under 100k: fails
    assert not bool(bad["X"].iloc[-1])


def test_prefilter_price_boundary():
    V = _frame([150_000] * 12)
    assert bool(sb_prefilter(_frame([3.00] * 12), V)["X"].iloc[-1])
    assert not bool(sb_prefilter(_frame([2.99] * 12), V)["X"].iloc[-1])


def test_zero_close_is_nan_not_inf():
    C = _frame([0.0] * 10 + [5.0])
    assert not np.isinf(mom_raw(C, 10)["X"].iloc[-1])


def test_ev_shape():
    r = np.array([-1.0, -1.0, 12.0, 0.5] * 10)
    y = np.array([2018] * 20 + [2023] * 20)
    e = ev(r, y)
    assert e["n"] == 40 and np.isclose(e["exp"], 2.625) and e["ge10"] == 25.0 and e["yrs_pos"] == "2/2"
