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


def test_triage_features_flag_and_event_gap():
    """One +80% gap day then a flat week: the gap makes most of the 40-day move (spike40 near 1),
    sessions since the 10-day high count the flat days, and leg40 sees the gap."""
    import numpy as np
    import pandas as pd

    from analyze_momentum_rank_triage import features
    n = 80
    idx = pd.bdate_range("2025-01-01", periods=n)
    c = np.r_[np.linspace(10, 10.4, 70), [18.0], np.full(9, 18.0)]
    C = pd.DataFrame({"X": c}, index=idx)
    H, L, O = C * 1.01, C * 0.99, C.shift(1).fillna(C)
    O.iloc[70] = 17.5
    H.iloc[71:] = 18.1          # flat flag under the gap day's high
    H.iloc[70] = 18.5
    V = pd.DataFrame({"X": np.full(n, 1e6)}, index=idx)
    A = (H - L).rolling(14, min_periods=1).mean()
    f = features(O, H, L, C, V, A)
    assert f["spike40"]["X"].iloc[-1] > 0.9
    assert f["since_hi10"]["X"].iloc[-1] == 9.0
    assert f["leg40"]["X"].iloc[-1] > 1.7
    assert abs(f["flag_depth"]["X"].iloc[-1] - (18.0 / 18.5 - 1)) < 1e-9
