"""Tests for scripts/analyze_late_overheat.py (BREADTH-LATE-OVERHEAT-CHECK): the pure condition,
overlap, per-month and drawdown helpers, and path_facts' recomputed R against exit_trade."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_late_overheat as alo  # noqa: E402
from analyze_radar_stages import SLIPPAGE_ATR  # noqa: E402


def _frame(n=300):
    idx = pd.Index([f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)])
    F = pd.DataFrame(index=idx)
    F["ndx_p50"] = 85.0
    F["ndx_since"] = np.arange(n, dtype=float)       # sessions since the last washout
    F["qqq_rsi"] = 75.0
    F["qqq_ext_atr"] = 3.5
    F["qqq_dd"] = -0.01
    F.iloc[0, F.columns.get_loc("qqq_dd")] = -0.09    # an 8% drawdown on the first session only
    return F


def test_overheat_conditions_late_and_twin():
    D = alo.overheat_conditions(_frame())
    assert not D[alo.LATE].iloc[120] and D[alo.LATE].iloc[121]
    twin = D["twin QQQ RSI>70 & no 8% dd 120"]
    assert not twin.iloc[120] and twin.iloc[121]          # calm needs > 120 sessions since the drawdown
    assert D["late overheat AND twin RSI"].iloc[200]
    assert not D["late overheat, NOT twin RSI"].iloc[200]
    assert D["QQQ RSI>70 alone"].all()


def test_overheat_conditions_nan_is_false():
    F = _frame()
    F["qqq_dd"] = np.nan
    D = alo.overheat_conditions(F)
    assert not D["twin no 8% dd 120"].any()


def test_overlap_and_months():
    a = pd.Series([True, True, False, False])
    b = pd.Series([False, True, True, False])
    o = alo.overlap(a, b)
    assert o == {"a": 2, "b": 2, "both": 1, "jaccard": 1 / 3}
    m = alo.months_per_trade(pd.Series(["2020-01-02", "2020-01-05", "2020-03-01"]), span_months=3)
    assert m["months_with"] == 2 and m["per_active_month"] == 1.5 and m["per_span_month"] == 1.0


def test_summed_r_drawdown_orders_by_date():
    dd = alo.summed_r_drawdown(np.array([-1.0, 2.0, -1.0]), np.array(["2020-03", "2020-01", "2020-02"]))
    # date order: +2, -1, -1 -> running 2, 1, 0 -> max drawdown -2
    assert dd["max_dd"] == -2.0


def test_path_facts_recomputes_r_and_mae():
    cal = pd.Index([f"2020-01-{d:02d}" for d in range(1, 31)])
    c = np.r_[np.linspace(10, 12, 25), [11.0, 9.0, 9.0, 9.0, 9.0]]
    bars = pd.DataFrame({"open": c, "high": c + 0.2, "low": c - 0.2, "close": c}, index=cal)
    bars.iloc[20, bars.columns.get_loc("low")] = bars["low"].iloc[19] - 0.1   # undercut the prior low
    T = pd.DataFrame({"date": [cal[20]], "sym": ["X"], "setup": ["uar_pdl"], "r_ema21": [np.nan], "r_sma50": [np.nan]})
    P = alo.path_facts(T, {"X": bars}, cal, max_hold=120)
    row = P.iloc[0]
    j = 20
    assert row["j"] == j
    a = row["atr"]
    ent = bars["close"].iloc[j] + SLIPPAGE_ATR * a
    assert np.isclose(row["entry"], ent)
    assert np.isclose(row["risk"], ent - bars["low"].iloc[j])
    assert row["mae_r_sma50"] <= 0 and row["mfe_r_sma50"] >= 0
    assert np.isfinite(row["rr_ema21"]) and np.isfinite(row["rr_sma50"])
