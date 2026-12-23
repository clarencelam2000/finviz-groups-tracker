"""Tests for scripts/analyze_r_expectancy.py (issue #404). No network, no git."""
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import analyze_r_expectancy as rx  # noqa: E402


def ib(rows, start="09:30"):
    """30-minute bars: rows = [(open, high, low, close), ...] from 09:30."""
    h, m = map(int, start.split(":"))
    times = []
    for i in range(len(rows)):
        mins = h * 60 + m + 30 * i
        times.append(f"{mins // 60:02d}:{mins % 60:02d}")
    return pd.DataFrame([(t, *r) for t, r in zip(times, rows)],
                        columns=["time", "open", "high", "low", "close"])


def days(rows, ma=None):
    """Daily bars from the entry session on; `ma` = constant MA level for both exit columns."""
    d = pd.DataFrame(rows, columns=["open", "high", "low", "close"])
    d["ema21"] = d["sma50"] = ma if ma is not None else 0.0
    return d


DAY = {"open": 9.9, "high": 10.3, "low": 9.6, "close": 10.2}


# ---- entries ---------------------------------------------------------------

def test_pdh_daily_fill_and_gap():
    e = rx.entry_pdh_daily(DAY, 10.0, 9.0)
    assert e["fill"] == 10.0 and e["stop"] == 9.0 and not e["ambiguous"]
    gap = dict(DAY, open=10.5, high=10.8)
    assert rx.entry_pdh_daily(gap, 10.0, 9.0)["fill"] == 10.5
    assert rx.entry_pdh_daily(dict(DAY, high=9.9), 10.0, 9.0) is None
    assert rx.entry_pdh_daily(dict(DAY, low=8.9), 10.0, 9.0)["ambiguous"]


def test_pdh_30m_orders_the_session():
    # Breaks out in bar 2; the stop is never touched.
    e = rx.entry_pdh_30m(ib([(9.8, 9.9, 9.5, 9.8), (9.8, 10.2, 9.7, 10.1)]), 10.0, 9.0)
    assert e["bar"] == 1 and e["fill"] == 10.0 and not e["ambiguous"]
    # Stop breaks first -> plan invalidated, no trade (even if it rallies later).
    assert rx.entry_pdh_30m(ib([(9.5, 9.6, 8.9, 9.1), (9.1, 10.5, 9.1, 10.4)]), 10.0, 9.0) is None


def test_uar_daily_buys_the_close():
    e = rx.entry_uar_daily({"open": 10, "high": 10.4, "low": 9.4, "close": 10.2}, 9.8)
    assert e["fill"] == 10.2 and e["stop"] == 9.4
    assert rx.entry_uar_daily({"open": 10, "high": 10.4, "low": 9.9, "close": 10.2}, 9.8) is None  # no undercut
    assert rx.entry_uar_daily({"open": 10, "high": 10.4, "low": 9.4, "close": 9.7}, 9.8) is None   # no reclaim
    assert rx.entry_uar_daily({"open": 10, "high": 10.4, "low": 9.4, "close": 10.2}, float("nan")) is None


def test_uar_30m_first_close_back_above():
    bars = ib([(10.0, 10.1, 9.7, 9.75), (9.75, 9.9, 9.5, 9.6), (9.6, 10.0, 9.55, 9.95), (9.95, 10.2, 9.9, 10.1)])
    e = rx.entry_uar_30m(bars, 9.8)
    assert e["bar"] == 2 and e["fill"] == 9.95 and e["stop"] == 9.5
    assert rx.entry_uar_30m(ib([(10, 10.2, 9.9, 10.1)]), 9.8) is None


def test_orh30_close_above_range():
    bars = ib([(10, 10.5, 9.8, 10.2), (10.2, 10.6, 10.1, 10.4), (10.4, 10.9, 10.3, 10.7)])
    e = rx.entry_orh30(bars)
    assert e["bar"] == 2 and e["fill"] == 10.7 and e["stop"] == 9.8
    assert rx.entry_orh30(ib([(10, 10.5, 9.8, 10.2)], start="10:00")) is None


def test_pivot30_triggers_on_green_high_and_redraws():
    bars = ib([
        (10.0, 10.1, 9.8, 9.85),   # red
        (9.85, 9.9, 9.6, 9.65),    # red  -> string low 9.6
        (9.65, 9.8, 9.62, 9.75),   # green -> trigger 9.8, stop 9.62
        (9.75, 9.78, 9.63, 9.7),   # red (no trigger), string low stays 9.6
        (9.7, 9.79, 9.66, 9.77),   # green -> trigger redraws to 9.79, stop 9.66
        (9.77, 9.95, 9.75, 9.9),   # breaks 9.79
    ])
    e = rx.entry_pivot30(bars)
    assert e["bar"] == 5 and e["fill"] == pytest.approx(9.79) and e["stop"] == pytest.approx(9.66)
    assert e["void"] == pytest.approx(9.6)


def test_pivot30_void_kills_setup():
    bars = ib([
        (10.0, 10.1, 9.8, 9.85), (9.85, 9.9, 9.6, 9.65),  # two reds, low 9.6
        (9.65, 9.8, 9.62, 9.75),                          # green, trigger 9.8
        (9.75, 9.76, 9.4, 9.45),                          # close below 9.6 -> void
        (9.45, 9.9, 9.45, 9.85),                          # would have broken 9.8
    ])
    assert rx.entry_pivot30(bars) is None


def test_pivot30_needs_a_string():
    bars = ib([(10, 10.1, 9.8, 9.85), (9.85, 9.95, 9.84, 9.9), (9.9, 10.2, 9.9, 10.1)])  # one red only
    assert rx.entry_pivot30(bars) is None


# ---- exits -----------------------------------------------------------------

E = {"fill": 10.0, "stop": 9.0, "bar": None, "ambiguous": False, "void": None}


def test_manage_ma_exit_and_stop():
    d = days([(10, 10.5, 9.8, 10.4), (10.4, 11.5, 10.3, 11.2), (11.2, 11.3, 10.5, 10.6)], ma=10.0)
    d.loc[2, "ema21"] = 10.8  # close 10.6 < 10.8 on session 3
    r = rx.manage(E, d, None, "ema21")
    assert r["reason"] == "ema21" and r["r"] == pytest.approx(0.6) and r["hold"] == 3
    assert r["mfe"] == pytest.approx(1.5)
    s = rx.manage(E, days([(10, 10.5, 9.8, 10.4), (10.4, 10.5, 8.8, 9.0)], ma=5), None, "ema21")
    assert s["reason"] == "stop" and s["r"] == -1
    g = rx.manage(E, days([(10, 10.5, 9.8, 10.4), (8.5, 8.6, 8.2, 8.3)], ma=5), None, "ema21")
    assert g["reason"] == "stop_gap" and g["r"] == pytest.approx(-1.5)


def test_manage_ambiguous_and_open():
    a = rx.manage(dict(E, ambiguous=True), days([(10, 11, 8.5, 10.5)]), None, "ema21")
    assert a["reason"] == "stop_ambiguous" and a["r"] == -1
    o = rx.manage(E, days([(10, 10.5, 9.8, 10.4), (10.4, 10.9, 10.3, 10.8)], ma=5), None, "sma50")
    assert o["open"] and o["r"] == pytest.approx(0.8)


def test_manage_intraday_stop_after_fill():
    bars = ib([(9.9, 10.2, 9.8, 10.1), (10.1, 10.15, 8.95, 9.1)])
    e = dict(E, bar=0)
    r = rx.manage(e, days([(9.9, 10.2, 8.95, 9.1)], ma=5), bars, "ema21")
    assert r["reason"] == "stop" and r["hold"] == 1


def test_manage_pivot_void_after_fill():
    bars = ib([(9.9, 10.2, 9.8, 10.1), (10.1, 10.15, 9.5, 9.55)])
    e = {"fill": 10.0, "stop": 9.4, "bar": 0, "ambiguous": False, "void": 9.6}
    r = rx.manage(e, days([(9.9, 10.2, 9.5, 9.55)], ma=5), bars, "ema21")
    assert r["reason"] == "void" and r["r"] == pytest.approx(-0.45 / 0.6)


def test_risk_units_floor():
    e = {"fill": 10.0, "stop": 9.95}            # 0.05 risk = 0.05 ATR
    res = {"r": 4.0, "mfe": 6.0}                # raw: +0.20 move
    u = rx.risk_units(e, res, atr=1.0, min_risk_atr=0.25, slippage_atr=0.0)
    assert u["r_raw"] == 4.0 and u["tiny"]
    assert u["r"] == pytest.approx(0.20 / 0.25) and u["atr_ret"] == pytest.approx(0.20)
    wide = rx.risk_units({"fill": 10.0, "stop": 9.0}, {"r": 1.0, "mfe": 1.0}, atr=1.0,
                         min_risk_atr=0.25, slippage_atr=0.0)
    assert wide["r"] == 1.0 and not wide["tiny"]
    assert math.isnan(rx.risk_units(e, res, atr=float("nan"))["r"])


def test_risk_units_slippage_keeps_tight_stops_large_but_finite():
    e = {"fill": 10.0, "stop": 9.99}            # 0.01-ATR stop
    res = {"r": 400.0, "mfe": 500.0}            # raw +4.0 move
    u = rx.risk_units(e, res, atr=1.0, min_risk_atr=0.0, slippage_atr=0.02)
    assert u["r"] == pytest.approx((4.0 - 0.04) / 0.03)   # ~132R, not 400R
    stopped = rx.risk_units(e, {"r": -1.0, "mfe": 0.0}, atr=1.0, min_risk_atr=0.0, slippage_atr=0.02)
    assert stopped["r"] == pytest.approx((-0.01 - 0.04) / 0.03)   # a stop-out costs > 1R


# ---- indicators / loading --------------------------------------------------

def test_rsi_wilder_bounds_and_flat():
    c = pd.Series([10, 11, 12, 13, 14, 15, 14, 13], dtype=float)
    r = rx.rsi_wilder(c, 3)
    assert r.iloc[:3].isna().all()
    assert r.iloc[5] == 100.0 and r.iloc[-1] < 50


def test_add_indicators_columns():
    n = 60
    b = pd.DataFrame({"date": pd.bdate_range("2026-01-01", periods=n).strftime("%Y-%m-%d"),
                      "open": np.linspace(10, 20, n), "high": np.linspace(10.5, 20.5, n),
                      "low": np.linspace(9.5, 19.5, n), "close": np.linspace(10, 20, n)})
    out = rx.add_indicators(b)
    assert {"ema21", "sma50", "rsi3", "atr14", "range_atr5"} <= set(out.columns)
    assert out["sma50"].iloc[48] != out["sma50"].iloc[48]  # NaN before 50 bars
    assert out["sma50"].iloc[-1] == pytest.approx(b["close"].iloc[-50:].mean())


def test_swing_low():
    lows = np.array([10, 9.5, 9.0, 9.4, 9.6, 9.8, 9.9, 10.0])
    assert rx.swing_low(lows, close_now=10.5, i=7) == 9.0
    assert math.isnan(rx.swing_low(lows, close_now=8.5, i=7))  # pivot above the close


def test_bars_from_chart_parses_and_skips_nulls():
    ts = [int(datetime(2026, 11, d, 14, 30, tzinfo=timezone.utc).timestamp()) for d in (2, 3, 4)]
    payload = {"chart": {"result": [{"meta": {"gmtoffset": -18000}, "timestamp": ts,
               "indicators": {"quote": [{"open": [1, None, 3], "high": [2, 2, 4],
                                         "low": [0.5, 1, 2], "close": [1.5, 1.5, 3.5]}]}}]}}
    assert list(rx.bars_from_chart(payload)["date"]) == ["2026-11-02", "2026-11-04"]
    assert rx.bars_from_chart({}).empty


def test_fetch_bars_cache_and_injected_fetch(tmp_path):
    ts = [int(datetime(2026, 11, 2, 14, 30, tzinfo=timezone.utc).timestamp())]
    payload = {"chart": {"result": [{"meta": {"gmtoffset": -18000}, "timestamp": ts,
               "indicators": {"quote": [{"open": [1], "high": [2], "low": [0.5], "close": [1.5]}]}}]}}
    calls = []

    def fake(sym):
        calls.append(sym)
        if sym == "BAD":
            raise OSError("404")
        return payload

    assert list(rx.fetch_bars(["AAA", "BAD"], cache_dir=tmp_path, fetch=fake, delay_s=0)) == ["AAA"]
    assert list(rx.fetch_bars(["AAA"], cache_dir=tmp_path, fetch=False, delay_s=0)) == ["AAA"]
    assert calls == ["AAA", "BAD"]


def test_load_30m_missing_ref_is_empty(tmp_path):
    assert rx.load_30m("no-such-ref", repo=tmp_path) == {}


# ---- end to end ------------------------------------------------------------

def _daily(n=70, start="2026-08-03"):
    c = np.linspace(50, 60, n)
    return pd.DataFrame({"date": pd.bdate_range(start, periods=n).strftime("%Y-%m-%d"),
                         "open": c - 0.1, "high": c + 0.5, "low": c - 0.5, "close": c})


def test_build_trades_end_to_end_and_summary():
    b = _daily()
    pick_date = b["date"].iloc[60]
    p = b.iloc[60]
    picks = pd.DataFrame([
        {"date": pick_date, "list_category": "rotation", "ticker": "AAA", "Price": p.close,
         "High": p.high, "Low": p.low, "ATR": 1.0},
        {"date": pick_date, "list_category": "leaders", "ticker": "AAA", "Price": p.close,
         "High": p.high, "Low": p.low, "ATR": 1.0},
    ])
    trades, elig = rx.build_trades(picks, {"AAA": b}, {})
    assert len(elig) == 1 and elig["buckets"].iloc[0] == "leaders|rotation"
    pdh = trades[trades["setup"] == "pdh"]
    assert set(pdh["exit"]) == set(rx.EXIT_RULES)   # one trade per exit, not per bucket
    assert not elig["has_30m"].iloc[0]
    assert "orh30" not in set(trades["setup"])      # needs 30-minute bars
    s = rx.summarize(pdh[pdh["exit"] == "ema21"], eligible=1)
    assert s["n"] == 1 and s["fill_rate"] == 1.0
    empty_t, empty_e = rx.build_trades(picks.iloc[:0], {}, {})
    assert empty_t.empty and empty_e.empty


def test_summarize_collapses_to_dates():
    t = pd.DataFrame({
        "date": ["d1", "d1", "d1", "d2"], "r": [1.0, 1.0, 1.0, -1.0], "atr_ret": [1, 1, 1, -1],
        "hold": [2, 2, 2, 1], "open": [False] * 4, "reason": ["ema21"] * 3 + ["stop"],
        "ambiguous": [False] * 4, "risk_atr": [1.0] * 4, "tiny": [False] * 4,
    })
    s = rx.summarize(t)
    assert s["exp_pooled"] == pytest.approx(0.5) and s["exp_dated"] == pytest.approx(0.0)
    assert s["win_rate"] == pytest.approx(0.75) and s["stop_share"] == pytest.approx(0.25)
    assert rx.summarize(t.iloc[:0])["n"] == 0


def test_load_picks_reads_monthly_history(tmp_path):
    hist = tmp_path / "history"
    hist.mkdir()
    hdr = "date,list_category,ticker,Price,High,Low,ATR,extra\n"
    (hist / "picks_2026-11.csv").write_text(hdr + "2026-11-30,a,AAA,10,11,9,0.5,x\n")
    (hist / "picks_2026-12.csv").write_text(hdr + "2026-12-01,a,BBB,20,21,19,1.0,y\n")
    df = rx.load_picks(hist)
    assert list(df.columns) == rx.PICK_COLS
    assert list(df["ticker"]) == ["AAA", "BBB"]
    assert df["High"].tolist() == [11.0, 21.0]


# ---- 5-minute entries, management passes, features (R-EXP-5M / ENGINE / ARIEL) ----

def ib5(rows):
    return ib(rows).assign(time=[f"{(570 + 5 * i) // 60:02d}:{(570 + 5 * i) % 60:02d}" for i in range(len(rows))])


def test_uar_5m_buys_the_cross():
    bars = ib5([(10.0, 10.1, 9.7, 9.75), (9.75, 9.78, 9.5, 9.6), (9.6, 10.0, 9.55, 9.95)])
    e = rx.entry_uar_5m(bars, 9.8)
    assert e["bar"] == 2 and e["fill"] == 9.8 and e["stop"] == 9.5 and not e["order_risk"]
    # A cross bar that also makes a new low can't be ordered -> order_risk.
    assert rx.entry_uar_5m(ib5([(10.0, 10.1, 9.7, 9.75), (9.75, 9.9, 9.5, 9.85)]), 9.8)["order_risk"]
    # Dip under and close back above inside one bar counts, stop = that bar's low.
    e = rx.entry_uar_5m(ib5([(10.0, 10.1, 9.6, 9.9)]), 9.8)
    assert e["bar"] == 0 and e["fill"] == 9.8 and e["stop"] == 9.6
    assert rx.entry_uar_5m(ib5([(10, 10.2, 9.9, 10.1)]), 9.8) is None


def test_orh5_uses_first_30_minutes_and_a_close():
    rows = [(10, 10.5, 9.8, 10.2)] + [(10.2, 10.4, 10.0, 10.3)] * 5   # 09:30-09:55 range 9.8-10.5
    rows += [(10.3, 10.7, 10.2, 10.45), (10.45, 10.8, 10.4, 10.6)]    # wick above, then a close above
    e = rx.entry_orh5(ib5(rows))
    assert e["bar"] == 7 and e["fill"] == 10.6 and e["stop"] == 9.8
    assert rx.entry_orh5(ib5(rows[:4])) is None


def test_intraday_from_chart_regular_session_only():
    base = int(datetime(2026, 11, 2, 14, 30, tzinfo=timezone.utc).timestamp())   # 09:30 ET
    ts = [base - 300, base, base + 300, base + 390 * 60]                          # 09:25, 09:30, 09:35, 16:00
    q = {"open": [1, 2, 3, 4], "high": [1, 2, 3, 4], "low": [1, 2, 3, 4], "close": [1, 2, None, 4]}
    out = rx.intraday_from_chart({"chart": {"result": [{"meta": {"exchangeTimezoneName": "America/New_York"},
                                                        "timestamp": ts, "indicators": {"quote": [q]}}]}})
    assert list(out) == ["2026-11-02"] and list(out["2026-11-02"]["time"]) == ["09:30"]
    assert rx.intraday_from_chart({}) == {}


def mdays(rows, sma20, sma50, atr=1.0, sma10=None):
    d = pd.DataFrame(rows, columns=["open", "high", "low", "close"])
    d["sma20"], d["sma50"], d["atr14"] = sma20, sma50, atr
    d["sma10"] = sma10 if sma10 is not None else sma20
    return d


ENTRY = {"fill": 10.0, "stop": 9.0, "bar": None, "ambiguous": False, "void": None}


V1_ENTRY = {**ENTRY, "engine_cfg": rx.ENGINE_RULES_V1}   # the rules before ENGINE-RULES (2026-12-23)


def test_engine_rules_3r_breakeven_and_no_trailing_stop():
    # Day 1 high +1.2R: the stop stays at 9. Day 2 dips under both averages, closes above: held.
    # Day 3 high +3R -> stop to entry; day 4 touches entry -> out at 10.
    d = mdays([(10, 10.2, 9.9, 10.1), (10.1, 11.2, 10.0, 11.0), (11.0, 11.5, 10.3, 11.2),
               (11.5, 13.0, 11.4, 12.8), (12.5, 12.6, 9.9, 11.5)], sma20=10.8, sma50=10.6)
    res = rx.manage(ENTRY, d, None, "engine")
    assert res["reason"] == "stop_hit" and res["hold"] == 5 and res["r"] == pytest.approx(0.0)
    # the older rules sold the day-2 dip on the trailing stop
    assert rx.manage(V1_ENTRY, d, None, "engine")["hold"] == 3


def test_engine_trails_to_20sma_and_gaps():
    d = mdays([(10, 10.2, 9.9, 10.1), (10.1, 10.2, 9.95, 10.0), (10.0, 10.1, 9.95, 9.98)],
              sma20=10.05, sma50=8.0)
    # Day 1 (first advanced bar) trails the stop up to the 20SMA (10.05); day 2 opens at
    # 10.0, under it -> filled at the open (advance.js gap_down_below_stop).
    res = rx.manage(V1_ENTRY, d, None, "engine")
    assert res["reason"] == "gap_down_below_stop" and res["hold"] == 3 and res["r"] == pytest.approx(0.0)


def test_engine_two_closes_below_20sma():
    # The stop trails to the 20SMA, so two closes below it only exit when the 20SMA rises
    # faster than price: day 1 closes under 9.2 (caution, stop -> 9.2), day 2 holds 9.2 but
    # closes under the risen 9.4.
    d = mdays([(10, 10.2, 9.9, 10.1), (10.1, 10.2, 9.1, 9.15), (9.3, 9.4, 9.25, 9.3)], sma20=9.2, sma50=8.0)
    d.loc[2, "sma20"] = 9.4
    res = rx.manage(V1_ENTRY, d, None, "engine")
    assert res["reason"] == "two_close_below_20ma" and res["hold"] == 3 and res["r"] == pytest.approx(-0.7)


def test_engine_breakeven_and_trim():
    # +1R high on day 1 ratchets the floor to entry; 50SMA far below, ATR 0.1 -> ext >= 7 trims.
    d = mdays([(10, 10.1, 9.9, 10.0), (10.0, 11.2, 9.95, 11.0), (11.0, 11.1, 9.5, 9.6)],
              sma20=float("nan"), sma50=10.2, atr=0.1)
    res = rx.manage(V1_ENTRY, d, None, "engine")
    # Day 1: (11.0 - 10.2)/0.1 = 8 ATR -> trims at 7 and 8 (10% then 10% of the rest) at 11.0.
    # Day 2: stop = max(floor 10.0, 50SMA 10.2) = 10.2 is hit.
    sold = 1 - 0.9 * 0.9
    assert res["reason"] == "stop_hit"
    assert res["r"] == pytest.approx((sold * 11.0 + (1 - sold) * 10.2 - 10.0) / 1.0)


def test_ariel_cut_and_trim():
    d = mdays([(10, 10.1, 9.9, 10.0), (10.0, 10.1, 9.5, 9.8)], sma20=5.0, sma50=5.0)
    assert rx.manage(ENTRY, d, None, "ariel")["reason"] == "cut_day1"
    d = mdays([(10, 10.1, 9.9, 10.0), (10.0, 10.6, 9.9, 10.5), (10.5, 11.1, 10.4, 11.0),
               (11.0, 11.0, 9.95, 10.1)], sma20=5.0, sma50=5.0, sma10=5.0)
    res = rx.manage(ENTRY, d, None, "ariel")
    # Trim 1/3 at 11.0 on day 2, stop -> 10.0 (breakeven) is hit on day 3.
    assert res["reason"] == "stop" and res["r"] == pytest.approx((11.0 / 3 + 2 / 3 * 10.0 - 10.0))


def test_pick_features_basic():
    n = 60
    c = np.linspace(10, 16, n)
    b = pd.DataFrame({"date": [f"d{i}" for i in range(n)], "open": c, "high": c + 0.5, "low": c - 0.5,
                      "close": c, "volume": [100.0] * (n - 2) + [300.0, 100.0]})
    b = rx.add_indicators(b)
    f = rx.pick_features(b, n - 2)
    assert f["relvol"] == pytest.approx(3.0)
    assert f["clv"] == pytest.approx(0.5) and f["ext50"] > 0 and f["ret20_pct"] > 0


def test_archive_loaders_read_only_their_folder(tmp_path):
    import gzip as _gz
    import subprocess as sp

    def put(rel, rows):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        body = "ticker,ts_et,open,high,low,close,volume,fetched_at\n" + "".join(
            f"A,{ts},1,2,0.5,1.5,10,2026-12-06T00:00:00Z\n" for ts in rows)
        p.write_bytes(_gz.compress(body.encode()))

    put("30m/2026/2026-W49.csv.gz", ["2026-12-03 09:30", "2026-12-03 10:00"])
    put("5m/2026/2026-W49-seed.csv.gz", ["2026-12-03 09:30", "2026-12-03 09:35", "2026-12-03 09:40"])
    for cmd in (["init", "-q"], ["add", "-A"],
                ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        sp.run(["git", *cmd], cwd=tmp_path, check=True)
    m30 = rx.load_30m("HEAD", repo=tmp_path)
    m5 = rx.load_5m_archive("HEAD", repo=tmp_path)
    assert list(m30[("A", "2026-12-03")]["time"]) == ["09:30", "10:00"]
    assert list(m5[("A", "2026-12-03")]["time"]) == ["09:30", "09:35", "09:40"]


def test_pdh_uses_yahoo_pick_day_bar_not_finviz_row():
    # A split after the pick date: Yahoo bars are adjusted, the Finviz row is not (2x here).
    # The trigger and stop must come from the Yahoo bar, or the trade is on the wrong scale.
    b = _daily()
    pick_date = b["date"].iloc[60]
    p = b.iloc[60]
    picks = pd.DataFrame([{"date": pick_date, "list_category": "rotation", "ticker": "AAA",
                           "Price": p.close * 2, "High": p.high * 2, "Low": p.low * 2, "ATR": 2.0}])
    trades, _ = rx.build_trades(picks, {"AAA": b}, {}, exits=["ema21"])
    pdh = trades[trades["setup"] == "pdh"].iloc[0]
    assert pdh["stop"] == pytest.approx(p.low)
    assert pdh["fill"] == pytest.approx(max(b["open"].iloc[61], p.high))


def _coil_bars(extra=()):
    """Choppy warm-up (never tight), 8 tight bars at ~100 (coil high 100.5, low 99.9), + extra."""
    rows = []
    for k in range(25):
        mid = 95 + (5 if k % 2 else -5)
        rows.append((mid, mid + 2, mid - 2, mid))
    for k in range(8):
        rows.append((100.2, 100.4 + (0.1 if k == 7 else 0), 99.9, 100.2))
    rows += list(extra)
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"])


def test_rmvp_trigger_nearest_live_level_no_lookahead():
    b = _coil_bars()
    i = len(b) - 1
    assert rx.rmvp_trigger(b, i) == (pytest.approx(100.5), pytest.approx(99.9))
    # later bars (a breakout) must not change the read as of bar i
    b2 = _coil_bars([(101, 112, 100.8, 111), (111, 113, 109, 112)])
    assert rx.rmvp_trigger(b2, i) == (pytest.approx(100.5), pytest.approx(99.9))
    # once the close is above the level, there is no level above it
    assert rx.rmvp_trigger(b2, len(b2) - 1) is None
