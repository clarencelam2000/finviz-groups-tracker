"""Tests for scripts/analyze_r_expectancy.py (issue #404). No network."""
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import analyze_r_expectancy as rx  # noqa: E402


def bars(rows, start="2026-11-02"):
    """rows = [(open, high, low, close), ...] on consecutive fake dates after `start`."""
    dates = pd.bdate_range(start, periods=len(rows)).strftime("%Y-%m-%d")
    return pd.DataFrame([(d, *r) for d, r in zip(dates, rows)],
                        columns=["date", "open", "high", "low", "close"])


# Pick day: High 10, Low 9, close 9.8 -> trigger 10, stop 9.

def test_trigger_not_filled_is_no_trade():
    fwd = bars([(9.7, 9.9, 9.5, 9.6)] + [(9.6, 9.9, 9.5, 9.7)] * 10)
    assert rx.simulate(fwd, "trigger", 10, 9.8, 9) is None


def test_trigger_fill_only_on_next_session():
    # Breaks out on session 2: outside ENTRY_WINDOW_SESSIONS=1 -> no trade.
    fwd = bars([(9.7, 9.9, 9.5, 9.6), (9.8, 10.5, 9.7, 10.4)] + [(10, 10, 10, 10)] * 10)
    assert rx.simulate(fwd, "trigger", 10, 9.8, 9) is None


def test_trigger_winner_held_to_horizon():
    fwd = bars([(9.9, 10.2, 9.8, 10.1)] + [(10.1, 10.6, 10.0, 10.5)] * 9 + [(11, 11.5, 10.9, 11)])
    r = rx.simulate(fwd, "trigger", 10, 9.8, 9, horizons=[5, 10])
    assert r["fill"] == 10 and r["risk"] == 1
    assert r["r_5"] == pytest.approx(0.5) and not r["stopped_5"]
    assert r["mfe_5"] == pytest.approx(0.6)
    assert r["r_10"] == pytest.approx(0.5)  # session 10 is index 9, close 10.5


def test_gap_up_fill_at_open_widens_risk():
    fwd = bars([(10.5, 10.8, 10.3, 10.6)] + [(10.6, 10.7, 10.5, 10.6)] * 10)
    r = rx.simulate(fwd, "trigger", 10, 9.8, 9, horizons=[5])
    assert r["fill"] == 10.5 and r["risk"] == pytest.approx(1.5)
    assert r["r_5"] == pytest.approx(0.1 / 1.5)


def test_stop_hit_later_is_minus_one():
    fwd = bars([(9.9, 10.2, 9.8, 10.1), (10.1, 10.3, 8.9, 9.0)] + [(9, 9, 9, 9)] * 10)
    r = rx.simulate(fwd, "trigger", 10, 9.8, 9, horizons=[5])
    assert r["r_5"] == pytest.approx(-1) and r["stopped_5"]
    assert r["mfe_5"] == pytest.approx(0.3)


def test_gap_below_stop_exits_at_open_worse_than_minus_one():
    fwd = bars([(9.9, 10.2, 9.8, 10.1), (8.5, 8.7, 8.2, 8.4)] + [(8, 8, 8, 8)] * 10)
    r = rx.simulate(fwd, "trigger", 10, 9.8, 9, horizons=[5])
    assert r["r_5"] == pytest.approx(-1.5)


def test_same_session_entry_and_stop_is_ambiguous_loss():
    fwd = bars([(9.5, 10.2, 8.9, 10.0)] + [(10, 11, 10, 11)] * 10)
    r = rx.simulate(fwd, "trigger", 10, 9.8, 9, horizons=[5])
    assert r["ambiguous"] and r["stopped_5"] and r["r_5"] == pytest.approx(-1)
    assert r["mfe_5"] == 0


def test_stop_before_breakout_invalidates():
    # Session 1 never reaches the trigger but breaks the stop -> no trade.
    fwd = bars([(9.5, 9.8, 8.8, 9.0)] + [(9, 9, 9, 9)] * 10)
    assert rx.simulate(fwd, "trigger", 10, 9.8, 9) is None


def test_close_entry_uses_pick_close_and_checks_stop_from_session_one():
    fwd = bars([(9.8, 9.9, 8.9, 9.1)] + [(9, 9, 9, 9)] * 10)
    r = rx.simulate(fwd, "close", 10, 9.8, 9, horizons=[5])
    assert r["fill"] == 9.8 and r["risk"] == pytest.approx(0.8)
    assert r["r_5"] == pytest.approx(-1) and r["stopped_5"]


def test_incomplete_window_is_not_done():
    fwd = bars([(9.9, 10.2, 9.8, 10.1), (10.1, 10.3, 10.0, 10.2)])
    r = rx.simulate(fwd, "trigger", 10, 9.8, 9, horizons=[5])
    assert not r["done_5"] and math.isnan(r["r_5"])


def test_bad_levels_return_none():
    fwd = bars([(10, 11, 10, 11)] * 6)
    assert rx.simulate(fwd, "trigger", 9, 9.8, 9.5) is None       # stop above trigger
    assert rx.simulate(fwd, "close", 10, 9.8, float("nan")) is None
    assert rx.simulate(fwd.iloc[:0], "close", 10, 9.8, 9) is None


def test_ma_level_and_stop_for():
    assert rx.ma_level(110, 10) == pytest.approx(100)
    assert math.isnan(rx.ma_level(110, float("nan")))
    row = {"Price": 110.0, "Low": 105.0, "SMA20": 10.0, "SMA50": 22.22222}
    assert rx.stop_for(row, "prior_low") == 105
    assert rx.stop_for(row, "20ma") == pytest.approx(100)
    assert rx.stop_for(row, "50ma") == pytest.approx(90, rel=1e-4)


def test_bars_from_chart_parses_and_skips_nulls():
    ts = [int(datetime(2026, 11, d, 14, 30, tzinfo=timezone.utc).timestamp()) for d in (2, 3, 4)]
    payload = {"chart": {"result": [{"meta": {"gmtoffset": -18000}, "timestamp": ts,
               "indicators": {"quote": [{"open": [1, None, 3], "high": [2, 2, 4],
                                         "low": [0.5, 1, 2], "close": [1.5, 1.5, 3.5]}]}}]}}
    b = rx.bars_from_chart(payload)
    assert list(b["date"]) == ["2026-11-02", "2026-11-04"]
    assert rx.bars_from_chart({}).empty


def test_build_trades_dedupes_and_keeps_buckets():
    picks = pd.DataFrame([
        {"date": "2026-11-02", "list_category": "rotation", "ticker": "AAA", "Price": 9.8,
         "High": 10.0, "Low": 9.0, "ATR": 0.5, "SMA20": 5.0, "SMA50": 10.0},
        {"date": "2026-11-02", "list_category": "leaders", "ticker": "AAA", "Price": 9.8,
         "High": 10.0, "Low": 9.0, "ATR": 0.5, "SMA20": 5.0, "SMA50": 10.0},
    ])
    b = bars([(9, 9, 9, 9), (9.9, 10.2, 9.8, 10.1)] + [(10.1, 10.6, 10.0, 10.5)] * 10, start="2026-11-02")
    t = rx.build_trades(picks, {"AAA": b}, stop_bases=["prior_low"], horizons=[5])
    assert len(t) == 2  # one per entry mode, not per bucket
    assert set(t["buckets"]) == {"leaders|rotation"}
    trig = t[t["entry_mode"] == "trigger"].iloc[0]
    assert trig["risk_atr"] == pytest.approx(2.0)
    assert rx.build_trades(picks.iloc[:0], {}).empty


def test_summarize_collapses_to_dates():
    t = pd.DataFrame({
        "date": ["d1", "d1", "d1", "d2"],
        "r_5": [1.0, 1.0, 1.0, -1.0],
        "mfe_5": [1.5, 1.5, 1.5, 0.2],
        "done_5": [True] * 4, "stopped_5": [False, False, False, True],
        "ambiguous": [False] * 4,
    })
    s = rx.summarize(t, 5)
    assert s["exp_pooled"] == pytest.approx(0.5)
    assert s["exp_dated"] == pytest.approx(0.0)  # busy d1 does not outvote d2
    assert s["win_rate"] == pytest.approx(0.75)
    assert s["avg_win_r"] == 1.0 and s["avg_loss_r"] == -1.0
    assert rx.summarize(t.iloc[:0], 5)["n"] == 0


def test_fetch_bars_uses_cache_and_injected_fetch(tmp_path):
    ts = [int(datetime(2026, 11, 2, 14, 30, tzinfo=timezone.utc).timestamp())]
    payload = {"chart": {"result": [{"meta": {"gmtoffset": -18000}, "timestamp": ts,
               "indicators": {"quote": [{"open": [1], "high": [2], "low": [0.5], "close": [1.5]}]}}]}}
    calls = []

    def fake(sym):
        calls.append(sym)
        if sym == "BAD":
            raise OSError("404")
        return payload

    out = rx.fetch_bars(["AAA", "BAD"], cache_dir=tmp_path, fetch=fake, delay_s=0)
    assert list(out) == ["AAA"] and calls == ["AAA", "BAD"]
    out2 = rx.fetch_bars(["AAA"], cache_dir=tmp_path, fetch=False, delay_s=0)
    assert list(out2) == ["AAA"] and calls == ["AAA", "BAD"]  # served from cache
