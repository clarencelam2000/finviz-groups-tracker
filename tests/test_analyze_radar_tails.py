"""Pure pieces of the theme-radar tail study (scripts/analyze_radar_tails.py)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_radar_tails as art  # noqa: E402

DATES = pd.bdate_range("2026-01-05", periods=40)


def _arr(v):
    return np.array(v, dtype=float)


def test_ohlc_from_chart_reads_all_fields_and_skips_null_closes():
    ts = [1767625200 + 86400 * i for i in range(3)]  # 2026-01-05.. 15:00 UTC
    q = {"open": [1, 2, 3], "high": [2, 3, 4], "low": [0.5, 1.5, 2.5],
         "close": [1.5, None, 3.5], "volume": [10, 20, 30]}
    df = art.ohlc_from_chart({"chart": {"result": [{"timestamp": ts, "indicators": {"quote": [q]}}]}})
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert len(df) == 2 and df.close.tolist() == [1.5, 3.5]
    assert art.ohlc_from_chart({"chart": {"result": []}}) is None


def test_simulate_stop_at_open_when_gapping_through():
    # signal i=0, entry close of 1 at 10, stop = low of 1 = 9; session 2 opens 8 → exit 8
    o, h, l, c = _arr([10, 10, 8, 8]), _arr([10, 10.5, 8.5, 9]), _arr([9, 9, 7.5, 7]), _arr([10, 10, 8, 8])
    e = _arr([np.nan] * 4)
    a = _arr([1, 1, 1, 1])
    t = art.simulate(0, o, h, l, c, e, a, "lod")
    slip = art.SLIPPAGE_ATR
    assert abs(t["r"] - ((8 - slip) - (10 + slip)) / ((10 + slip) - 9)) < 1e-9
    assert t["hold"] == 1


def test_simulate_exits_on_close_below_ema_and_keeps_the_tail_uncapped():
    n = 30
    c = _arr(np.linspace(10, 40, n))
    c[-1] = 30
    e = c - 1
    e[-1] = 35  # close below the EMA on the last bar
    l = c - 0.5
    t = art.simulate(0, c, c + 0.5, l, c, e, np.ones(n), "atr")
    assert t["hold"] == n - 2 and t["r"] > 15 and not t["open"]


def test_simulate_max_hold_and_missing_data():
    n = 80
    c = _arr(np.linspace(10, 20, n))
    t = art.simulate(0, c, c + 0.1, c - 0.1, c, c - 5, np.ones(n), "atr", max_hold=10)
    assert t["hold"] == 10
    assert art.simulate(n - 1, c, c, c, c, c, np.ones(n)) is None   # no entry bar
    assert art.simulate(0, c, c, c, c, c, np.full(n, np.nan)) is None  # no ATR


def test_trade_stats_counts_tails_and_dates_without_trimming():
    t = pd.DataFrame({"date": [DATES[0], DATES[0], DATES[1], DATES[2]],
                      "r": [-1.0, -1.0, 12.0, 30.0], "tiny": [False] * 4})
    s = art.trade_stats(t)
    assert s["trades"] == 4 and s["exp_r"] == 10.0
    assert s["exp_r_per_date"] == round((-1 + 12 + 30) / 3, 3)
    assert s["tail_n"] == 2 and s["tail_dates"] == 2 and s["max_r"] == 30.0
    assert s["win_pct"] == 50.0
    assert art.trade_stats(pd.DataFrame(columns=["date", "r"]))["trades"] == 0


def test_big_runs_finds_non_overlapping_runs():
    v = [1.0] * 5 + [1.1, 1.2, 1.4] + [1.0] * 5 + [1.05, 1.3] + [1.0] * 3
    s = pd.Series(v, index=DATES[:len(v)])
    runs = art.big_runs(s, min_gain=0.25, min_len=2)
    assert [(r[0], r[1]) for r in runs] == [(DATES[4], DATES[7]), (DATES[12], DATES[14])]


def test_capture_counts_a_fire_just_before_the_trough_and_scores_lift():
    v = [1.0] * 20 + list(np.linspace(1.0, 2.0, 11)) + [2.0] * 9
    idx = pd.DataFrame({"A": v, "B": [1.0] * 40}, index=DATES)
    fires = pd.DataFrame(False, index=DATES, columns=["A", "B"])
    fires.iloc[18, 0] = True     # two sessions before the trough (inside the QUIET lead-in)
    fires.iloc[35, 1] = True     # never early in a run
    r = art.capture(idx, fires, DATES)
    assert r["runs"] == 1 and r["caught_early"] == 1 and r["recall_pct"] == 100.0
    assert r["fires"] == 2 and r["precision_pct"] == 50.0
    assert r["lift"] == round(0.5 / (r["base_rate_pct"] / 100), 2) or abs(
        r["lift"] - 0.5 / (r["base_rate_pct"] / 100)) < 0.02
