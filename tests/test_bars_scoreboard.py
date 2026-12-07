"""Tests for scripts/bars_scoreboard.py (BARS-SCOREBOARD weekly entry scoreboard)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import bars_scoreboard as sb  # noqa: E402


def test_bar_points_order():
    assert sb.bar_points(10, 12, 9, 11) == [10, 9, 12, 11]   # green: O-L-H-C
    assert sb.bar_points(10, 12, 9, 9.5) == [10, 12, 9, 9.5]  # red: O-H-L-C


def test_walk_fills_at_level_inside_bar():
    pts = sb.bar_points(100, 101, 98, 100.5)  # 100, 98, 101, 100.5
    out, k, fill = sb.walk(pts, 0, 100, 99, None)
    assert out == "stop" and fill == 99


def test_walk_gap_through_stop_fills_at_open():
    # bar 1 closes 100, bar 2 opens 95 (gap below the 98 stop): fill at 95, not 98
    pts = sb.bar_points(100, 101, 99.5, 100) + sb.bar_points(95, 96, 94, 95.5)
    out, k, fill = sb.walk(pts, 0, 100, 98, None)
    assert out == "stop" and k == 4 and fill == 95


def test_walk_gap_offset_for_read_price_path():
    # path starts with a read price, so bar opens sit at index 1, 5, ...
    pts = [100] + sb.bar_points(100, 100.5, 99.5, 100) + sb.bar_points(95, 96, 94, 95)
    out, k, fill = sb.walk(pts, 0, 100, 98, None, gap_offset=1)
    assert out == "stop" and k == 5 and fill == 95


def test_first_reach_up():
    assert sb.first_reach_up([1, 2, 3], 0, 2.5) == (1, 2.5)
    assert sb.first_reach_up([3, 2], 0, 2.5) == (0, 3)
    assert sb.first_reach_up([1, 2], 0, 5) is None


def _day(lows, highs=None, opens=None, closes=None):
    n = len(lows)
    lows = np.array(lows, float)
    highs = np.array(highs if highs is not None else lows + 1.0, float)
    opens = np.array(opens if opens is not None else lows + 0.5, float)
    closes = np.array(closes if closes is not None else lows + 0.6, float)
    vol = np.ones(n) * 1000
    return opens, highs, lows, closes, vol


def test_pdl_undercut_and_rally_fills_at_prior_low():
    # prior low 100; the 10:00 bar dips to 99.5 and recovers above 100
    lows = [100.2, 99.5] + [100.5] * 11
    o, h, l, c, v = _day(lows)
    _, trigs = sb.find_triggers(o, h, l, c, v, dlow=100.0, yclose=101, ema21=None, sma50=None,
                                ema_rising=None, atr=2.0)
    pdl = [t for t in trigs if t[0] == "PDL2"]
    assert pdl and pdl[0][2] == 100.0


def test_pdl_too_deep_is_skipped():
    lows = [100.2, 97.0] + [100.5] * 11  # 3 below a 100 prior low with ATR 2 -> 1.5 ATR deep
    o, h, l, c, v = _day(lows)
    _, trigs = sb.find_triggers(o, h, l, c, v, dlow=100.0, yclose=101, ema21=None, sma50=None,
                                ema_rising=None, atr=2.0)
    assert not [t for t in trigs if t[0] == "PDL2"]


def test_ur_ma_needs_close_and_open_above_the_ma():
    lows = [105.2, 104.5] + [105.5] * 11
    o, h, l, c, v = _day(lows)
    _, trigs = sb.find_triggers(o, h, l, c, v, dlow=90.0, yclose=106, ema21=105.0, sma50=None,
                                ema_rising=True, atr=2.0)
    assert [t for t in trigs if t[0] == "URMA"][0][2] == 105.0
    # prior close below the MA: no undercut-and-rally at the MA
    _, trigs = sb.find_triggers(o, h, l, c, v, dlow=90.0, yclose=104, ema21=105.0, sma50=None,
                                ema_rising=True, atr=2.0)
    assert not [t for t in trigs if t[0] == "URMA"]


def test_simulate_needs_full_horizon_for_paper10():
    pts = sb.bar_points(100, 101, 99.5, 100.5)
    short = sb.simulate(pts, [(100, 101, 99, 100)] * 3, 0, 100, 98, 2.0)
    assert np.isnan(short["mA10"])
    full = sb.simulate(pts, [(100, 101, 99.5, 101)] * sb.HORIZON, 0, 100, 98, 2.0)
    assert full["mA10"] == 0.5


def _frame(rows):
    return pd.DataFrame(rows, columns=["E", "ticker", "race1", "mA10"])


def test_score_entry_per_date_edge_and_days():
    basket = _frame([("d1", "A", 0, 0.0), ("d1", "B", 1, 0.2), ("d2", "A", 0, 0.0), ("d2", "B", 0, -0.2)])
    own = _frame([("d1", "B", 1, 0.5), ("d2", "A", 0, -0.3)])
    s = sb.score_entry(own, basket, {"d1": "chop", "d2": "trend"}, {})
    # d1: 0.5 - 0.1 = 0.4 ; d2: -0.3 - (-0.1) = -0.2 -> mean 0.1
    assert round(s["edge10"], 6) == 0.1
    assert s["days"] == 50.0
    assert round(s["chop"], 6) == 0.4 and round(s["trend"], 6) == -0.2
    assert s["n"] == 2 and s["dates"] == 2


def test_score_entry_empty_is_safe():
    basket = _frame([("d1", "A", 0, 0.0)])
    s = sb.score_entry(_frame([]), basket, {}, {})
    assert s["n"] == 0 and s["dates"] == 0 and sb.grade(s) == "-"


def _s(**kw):
    base = dict(n=500, dates=30, edge10=0.12, days=70.0, chop=0.1, trend=0.1, top5_share=0.3, phases={})
    base.update(kw)
    return base


def test_grade_rules():
    assert sb.grade(_s()) == "B"
    assert sb.grade(_s(trend=-0.01)) == "C"
    assert sb.grade(_s(edge10=0.03)) == "C"
    assert sb.grade(_s(edge10=-0.01)) == "C"   # a wash, not worse
    assert sb.grade(_s(edge10=-0.06)) == "D"
    assert sb.grade(_s(days=40.0)) == "D"
    assert sb.grade(_s(top5_share=1.2)) == "D"
    assert sb.grade(_s(dates=5)) == "-"
    up = {"edge10": 0.1, "days": 65.0, "dates": 8}
    assert sb.grade(_s(phases={"up1": up, "down1": up})) == "A"
    assert sb.grade(_s(phases={"down1": up, "down2": up})) == "B"  # two falling legs are not two kinds of market


def test_spy_context_phases():
    idx = [f"2026-01-{i:02d}" for i in range(1, 31)] + [f"2026-02-{i:02d}" for i in range(1, 29)]
    closes = list(np.linspace(100, 80, 30)) + list(np.linspace(80, 100, 28))
    spy = pd.DataFrame({"c": closes}, index=idx)
    tape, phase = sb.spy_context(spy, idx)
    assert phase["2026-01-25"].startswith("down")
    assert phase["2026-02-27"].startswith("up")
    assert set(tape.values()) <= {"chop", "trend"}


# --- PR 471 review fixes ---------------------------------------------------

def test_first_reach_up_gap_fills_at_open():
    # 09:30 bar high 10.00 closes 9.95; 10:00 bar opens 10.20 -> a 10.01 break fills at 10.20
    pts = sb.bar_points(9.9, 10.0, 9.8, 9.95) + sb.bar_points(10.2, 10.3, 10.1, 10.25)
    assert sb.first_reach_up(pts, 3, 10.01) == (4, 10.2)
    # inside a bar the fill is still at the level
    assert sb.first_reach_up(pts, 0, 9.97) == (1, 9.97)


def test_bars_ok_rejects_missing_slot():
    full = np.array([[t, 1, 1, 1, 1, 1] for t in sb.TIMES], dtype=object)
    assert sb.bars_ok(full)
    assert sb.bars_ok(full[:12])                    # only 15:30 missing
    assert not sb.bars_ok(np.delete(full, 1, 0))    # no 10:00 bar
    assert not sb.bars_ok(full[:7])                 # half day


def _bars_frame(ticker, day, rows):
    return pd.DataFrame([dict(ticker=ticker, date=day, t=sb.TIMES[i], open=o, high=h, low=l, close=c, volume=1000)
                         for i, (o, h, l, c) in enumerate(rows)])


def _daily(dates, closes, lows=None):
    df = pd.DataFrame({"o": closes, "h": [c + 1 for c in closes], "l": lows or [c - 1 for c in closes],
                       "c": closes, "v": 1}, index=dates)
    df["ema21"] = df["c"]
    df["sma50"] = np.nan
    return df


def test_build_trades_uses_split_adjusted_levels():
    D, E = "2026-01-02", "2026-01-05"
    dates = [D, E] + [f"2026-01-{d:02d}" for d in range(6, 20)]
    # Finviz on D (pre-split): price 200, low 196, ATR 8. Yahoo after a 2:1 split: close 100, low 98.
    picks = pd.DataFrame([dict(date=D, ticker="X", ATR=8.0, Low=196.0, Price=200.0)])
    rows = [(99.5, 100, 99, 99.6), (99.0, 99.2, 97.6, 98.6)] + [(98.6, 99, 98.5, 98.8)] * 11
    bars = _bars_frame("X", E, rows)
    daily = {"SPY": _daily(dates, [500.0] * len(dates)),
             "X": _daily(dates, [100.0] * len(dates), lows=[98.0] + [97.0] * (len(dates) - 1))}
    T = sb.build_trades(bars, picks, daily, log=lambda *_: None)
    pdl = T[T["trig"] == "PDL2"]
    assert len(pdl) == 1                      # dip 0.4 below the adjusted low of 98, ATR rescaled to 4
    assert round(pdl.iloc[0]["risk_atr"], 3) == round((98.0 - (97.6 - 0.1 * 4)) / 4, 3)


def test_build_status_sees_rest_of_read_bar(tmp_path):
    # 10:05 read at 50.00, low so far 49.80 -> stop 49.80 - 0.1*1 = 49.70.
    # The 10:00 bar later trades to 49.20, then the 10:30 bar opens 49.90: stopped at 49.70.
    sess = tmp_path / "data" / "picks" / "sessions"
    sess.mkdir(parents=True)
    (sess / "morning.csv").write_text("date,ticker,atr,price,low,status\n2026-01-05,X,1.0,50.0,49.8,triggered\n")
    rows = [(49.9, 50.1, 49.8, 50.0), (50.0, 50.2, 49.2, 49.5), (49.9, 50.5, 49.8, 50.4)] + [(50.4, 50.6, 50.3, 50.5)] * 10
    arr = np.array([[sb.TIMES[i], o, h, l, c, 1000] for i, (o, h, l, c) in enumerate(rows)], dtype=object)
    dates = ["2026-01-05"] + [f"2026-01-{d:02d}" for d in range(6, 20)]
    daily = {"X": _daily(dates, [51.0] * len(dates))}
    S = sb.build_status(tmp_path, {("X", "2026-01-05"): arr}, daily, {"2026-01-05"})
    assert len(S) == 1
    assert round(S.iloc[0]["mA10"], 2) == -0.30   # (49.70 - 50.00) / 1.0


def test_headline_names_each_baseline():
    es = [dict(key="ur_pdl", name="Undercut & rally at the prior-day low", grade="B"),
          dict(key="pdh", name="Prior-high break at 10:05", grade="B"),
          dict(key="orb", name="Opening range break", grade="C")]
    h = sb.headline_for(es)
    assert "beat a plain 10:00 buy: undercut & rally at the prior-day low" in h
    assert "10:05 trigger beat the rest of that morning's names" in h
    assert sb.headline_for([dict(key="pdh", name="x", grade="A")]).startswith("The 10:05 trigger")
    assert sb.headline_for([]) == "No entry beat its baseline this run."


def test_bar_scale_only_on_split_sized_gaps():
    df = _daily(["2026-01-05"], [100.0])
    assert sb.bar_scale(df, "2026-01-05", 97.0) == 1.0        # normal last-bar drift
    assert sb.bar_scale(df, "2026-01-05", 200.0) == 2.0       # 2:1 split since the archive
    assert sb.bar_scale(df, "2026-01-06", 200.0) == 1.0       # day not in the daily frame
    assert sb.bar_scale(None, "2026-01-05", 200.0) == 1.0


def test_build_trades_rescales_daily_to_archived_bars():
    # Bars archived before a 2:1 split (prices ~200); Yahoo daily re-fetched after it (~100).
    # Without rescaling, the prior low (98) sits far below every bar and the forward path
    # (~100) reads as a 50% loss.
    D, E = "2026-01-02", "2026-01-05"
    dates = [D, E] + [f"2026-01-{d:02d}" for d in range(6, 20)]
    picks = pd.DataFrame([dict(date=D, ticker="X", ATR=8.0, Low=196.0, Price=200.0)])
    rows = [(199, 200, 198, 199.2), (198.0, 198.4, 195.2, 197.2)] + [(197.2, 198, 197, 197.6)] * 11
    bars = _bars_frame("X", E, rows)
    daily = {"SPY": _daily(dates, [500.0] * len(dates)),
             "X": _daily(dates, [100.0] * len(dates), lows=[98.0] + [97.0] * (len(dates) - 1))}
    daily["X"].loc[E, "c"] = 98.8                              # E's close on Yahoo's (post-split) scale
    T = sb.build_trades(bars, picks, daily, log=lambda *_: None)
    pdl = T[T["trig"] == "PDL2"]
    assert len(pdl) == 1                                       # prior low rescaled to 196, undercut seen
    at10 = T[T["trig"] == "AT10"].iloc[0]
    assert abs(at10["fwd10"]) < 1.0                            # no fake 50% loss on the forward path
