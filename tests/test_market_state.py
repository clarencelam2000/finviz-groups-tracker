"""market_state (MARKET-STATE): uptrend booleans + the follow-through-day state machine."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import market_state as ms  # noqa: E402


def _rise(n, start=100.0, g=0.002):
    return [start * (1 + g) ** i for i in range(n)]


def test_uptrend_true_on_steady_rise():
    c = _rise(120)
    r = ms.market_state(c, [1e6] * 120)
    assert r["uptrend"] is True and r["state"] == "none"
    assert r["drawdown_pct"] == 0.0


def test_uptrend_false_when_below_ema():
    c = _rise(119) + [_rise(119)[-1] * 0.9]
    r = ms.market_state(c, [1e6] * 120)
    assert r["above_ema21"] is False and r["uptrend"] is False


def _correction_then_rally(rally_gain_day=4, rally_gain=0.015, vol_up=True):
    # 100 rising bars, then a 10% drop over 5 bars (correction), then flat, then a rally attempt
    c = _rise(100)
    pk = c[-1]
    for i in range(1, 6):
        c.append(pk * (1 - 0.02 * i))
    low = c[-1]
    vol = [1e6] * len(c)
    # day 1 = the low bar (index len-1); next bars small ups, day `rally_gain_day` gains rally_gain
    for d in range(2, rally_gain_day + 1):
        prev = c[-1]
        c.append(prev * (1 + (rally_gain if d == rally_gain_day else 0.001)))
        vol.append(2e6 if (d == rally_gain_day and vol_up) else 0.9e6)
    return c, vol, low


def test_correction_then_ftd_day_counts():
    c, vol, low = _correction_then_rally()
    r = ms.market_state(c, vol, [f"d{i}" for i in range(len(c))])
    assert r["state"] == "ftd" and r["ftd_day"] == 1 and r["rally_low"] == round(low, 4)
    # 3 more sessions of holding above the rally low → ftd day 4
    for _ in range(3):
        c.append(c[-1] * 1.001); vol.append(1e6)
    r = ms.market_state(c, vol, [f"d{i}" for i in range(len(c))])
    assert r["state"] == "ftd" and r["ftd_day"] == 4 and r["ftd_date"] == f"d{len(c) - 4}"


def test_no_ftd_without_volume_or_before_day4():
    c, vol, _ = _correction_then_rally(vol_up=False)
    assert ms.market_state(c, vol)["state"] == "correction"
    c, vol, _ = _correction_then_rally(rally_gain_day=3)
    assert ms.market_state(c, vol)["state"] == "correction"


def test_failed_ftd_back_to_correction():
    c, vol, low = _correction_then_rally()
    c.append(low * 0.99); vol.append(1e6)  # close under the rally low
    r = ms.market_state(c, vol)
    assert r["state"] == "correction" and r["ftd_day"] is None and r["rally_low"] is None


def test_ftd_expires_to_post_after_window():
    c, vol, _ = _correction_then_rally()
    for _ in range(ms.FTD_WINDOW):
        c.append(c[-1] * 1.0005); vol.append(1e6)
    r = ms.market_state(c, vol)
    assert r["state"] == "post" and r["ftd_day"] is None


def test_too_short_none():
    assert ms.market_state([1.0] * 30, [1.0] * 30) is None


# --- MARKET-REMINDERS: Webster states, above_sma50, groups ---------------------------------------

def _ohlc(c, pad=0.5):
    return [x + pad for x in c], [x - pad for x in c]


def _webster_path():
    """Rise 100 bars, fall to a bottom under EMA21/50SMA, then a rally with a day-4+ qualifying day."""
    c = _rise(100)
    for i in range(1, 11):
        c.append(c[-1] * 0.985)
    vol = [1e6] * len(c)
    for d in range(2, 6):  # rally days 1..5 (day 1 = first up bar)
        c.append(c[-1] * (1.002 if d < 5 else 1.015))
        vol.append(2e6 if d == 5 else 0.9e6)
    return c, vol


def test_webster_up_out_rally_ftd_then_trouble():
    c, vol = _webster_path()
    h, l = _ohlc(c)
    w = ms.webster_states(h, l, c, vol)
    assert w["states"][99] == "up"
    assert "rally" in w["states"][100:112]  # the first down day closing mid-range already starts a rally attempt
    assert w["states"][-1] == "ftd" and w["ftd_idx"] == len(c) - 1
    assert w["line"] == l[-1]
    # a close under the FTD day's low turns it to trouble, the line stays
    c2 = c + [l[-1] - 0.3]
    h2, l2 = _ohlc(c2)
    w2 = ms.webster_states(h2, l2, c2, vol + [1e6])
    assert w2["states"][-1] == "trouble" and w2["line"] == l[-1]


def test_webster_rally_low_break_resets_to_out_and_new_peak_ends_cycle():
    c, vol = _webster_path()
    c = c[:-1]; vol = vol[:-1]  # rally day 4, no FTD yet
    h, l = _ohlc(c)
    w = ms.webster_states(h, l, c, vol)
    assert w["states"][-1] == "rally" and w["days"][-1] == 4 and w["rally_low"] is not None
    # an intraday low under the rally low: back to "out" (a down day closing weak, so no new rally day)
    c3 = c + [c[-1] * 0.97]; h3, l3 = _ohlc(c3, 0.1); l3[-1] = w["rally_low"] - 5; h3[-1] = c3[-1] + 40  # close in the bottom of a wide range: not a pink day
    w3 = ms.webster_states(h3, l3, c3, vol + [1e6])
    assert w3["states"][-1] == "out" and w3["rally_low"] is None


def test_webster_never_leaves_up_on_a_steady_rise():
    c = _rise(120)
    h, l = _ohlc(c)
    w = ms.webster_states(h, l, c, [1e6] * 120)
    assert set(w["states"]) == {"up"} and w["ftd_idx"] is None and w["line"] is None


def test_record_has_sma50_and_webster():
    c, vol = _webster_path()
    h, l = _ohlc(c)
    dates = [f"d{i:03d}" for i in range(len(c))]
    r = ms.market_state(c, vol, dates, high=h, low=l)
    assert r["above_sma50"] is False and r["sma50"] == round(sum(c[-50:]) / 50, 4)
    assert r["webster"]["state"] == "ftd" and r["webster"]["ftd_date"] == dates[-1]
    assert r["webster"]["line"] == round(l[-1], 4)
    # without high/low (old callers): no webster key, sma50 facts still there
    assert "webster" not in ms.market_state(c, vol, dates)


def _rec(up, state, above, wb="up"):
    return {"uptrend": up, "state": state, "above_sma50": above, "webster": {"state": wb}}


def test_groups_segments():
    steady = _rise(120)
    flat = [100.0] * 120
    both = ms.groups_read({"SPY": _rec(True, "none", True), "QQQ": _rec(True, "none", True)},
                          {"SPY": steady, "QQQ": steady})
    assert both["segment"] == "both" and both["my_up"] and both["up_or_ftd"]
    ftd_only = ms.groups_read({"SPY": _rec(False, "correction", False), "QQQ": _rec(False, "ftd", False)},
                              {"SPY": flat, "QQQ": flat})
    assert ftd_only["segment"] == "ftd_only" and not ftd_only["my_up"]
    up_only = ms.groups_read({"SPY": _rec(True, "none", True), "QQQ": _rec(False, "none", False)},
                             {"SPY": flat, "QQQ": flat})
    assert up_only["segment"] == "up_only"
    my_only = ms.groups_read({"SPY": _rec(False, "none", True), "QQQ": _rec(False, "none", True)},
                             {"SPY": flat, "QQQ": flat})
    assert my_only["segment"] == "my_up_only"
    neither = ms.groups_read({"SPY": _rec(False, "none", False, "trouble"),
                              "QQQ": _rec(False, "correction", False, "trouble")},
                             {"SPY": flat, "QQQ": flat})
    assert neither["segment"] == "neither" and neither["webster_trouble_both"] is True


def test_groups_none_for_old_records_or_missing_index():
    old = {"uptrend": True, "state": "none"}
    assert ms.groups_read({"SPY": old, "QQQ": old}, {}) is None
    assert ms.groups_read({"SPY": _rec(True, "none", True)}, {}) is None


def test_rebounding_needs_deep_drop_then_recovery():
    c = _rise(100)
    for i in range(1, 11):
        c.append(c[-1] * 0.985)           # ~14% off the high
    for i in range(12):
        c.append(c[-1] * 1.012)           # recovers above a rising EMA21
    assert ms.rebounding(c) is True
    assert ms.rebounding(_rise(120)) is False   # never 8% down



def test_above_sma200_fact_and_null_under_200_closes():
    """RESTED-LEG (2026-12-20): the index record carries above_sma200 / sma200, null without 200 closes."""
    up = [100 + k * 0.4 for k in range(260)]
    v = [1e6] * len(up)
    r = ms.market_state(up, v)
    assert r["above_sma200"] is True and r["sma200"] > 0
    short = ms.market_state(up[:150], v[:150])
    assert short["above_sma200"] is None and short["sma200"] is None


# ── QQQ overbought read (TWIN-DISPLAY) ─────────────────────────────────────────────────────────────
def test_rsi_wilder_matches_pandas_ewm():
    import pandas as pd
    c = [100, 101, 100.5, 102, 103, 102.2, 104, 104.5, 103.9, 105, 106, 105.5, 107, 108, 107.4, 109]
    d = pd.Series(c).diff()
    up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    want = (100 - 100 / (1 + up / dn)).tolist()
    got = ms.rsi_wilder(c)
    assert got[0] is None
    assert all(abs(g - w) < 1e-9 for g, w in zip(got[1:], want[1:]))


def test_overbought_on_after_long_calm_rise():
    c = _rise(300, g=0.004)  # steady rise: RSI high, never 8% under the high
    r = ms.overbought_read(c, [f"d{i}" for i in range(300)])
    assert r["on"] is True and r["rsi14"] > 70 and r["pct_below_high"] == 0.0
    assert r["since_drop_capped"] is True and r["sessions_since_drop"] == 299
    assert r["on_sessions"] == 300 - 121  # on from the first session past 120 calm ones
    assert r["last_date"] == "d299"


def test_overbought_off_soon_after_a_drop():
    c = _rise(150, g=0.004)
    pk = c[-1]
    c += [pk * 0.9]  # a close 10% under the high
    c += [c[-1] * (1.004) ** i for i in range(1, 80)]  # strong rally, RSI high again
    r = ms.overbought_read(c)
    assert r["sessions_since_drop"] == 74 and r["since_drop_capped"] is False  # last close 8%+ under: 5 sessions in
    assert r["on"] is False and r["on_sessions"] == 0


def test_overbought_none_when_short():
    assert ms.overbought_read(_rise(50)) is None


# ── QQQ pullback above its 200-day (BILLBOARD-WATCHLIST) ───────────────────────────────────────────
def _pullback_path():
    c = _rise(260, g=0.004)
    return c + [c[-1] * 0.915] + [c[-1] * 0.95] * 40  # one close 8.5% off the high, then 5% off


def test_pullback_window_and_run():
    c = _pullback_path()
    d = [f"d{i:03d}" for i in range(len(c))]
    at = lambda n: ms.pullback_read(c[:261 + n], d[:261 + n])  # noqa: E731  n sessions after the drop
    assert ms.pullback_read(c[:260], d[:260])["on"] is False      # no drop yet
    assert ms.pullback_read(c[:260])["sessions_since_drop"] is None
    assert at(0)["on"] is True and at(0)["on_sessions"] == 1
    assert at(20)["on"] is True and at(20)["on_sessions"] == 21    # 20 sessions back still counts
    r = at(21)
    assert r["on"] is False and r["on_sessions"] == 0 and r["last_on"] == {"start": "d260", "end": "d280"}


def test_last_on_ignores_the_partial_first_year():
    d = [f"d{i:03d}" for i in range(400)]
    assert ms._runs([False] * 240 + [True] * 5 + [False] * 155, d) == (0, None)
    assert ms._runs([False] * 300 + [True] * 5 + [False] * 95, d) == (0, {"start": "d300", "end": "d304"})


def test_pullback_needs_the_200_day():
    c = _rise(260, g=0.004)
    r = ms.pullback_read(c + [c[-1] * 0.5])
    assert r["above_sma200"] is False and r["on"] is False and r["sessions_since_drop"] == 0
    assert ms.pullback_read(_rise(199)) is None


def test_signs_match_the_study_masks():
    """Both Billboard reads, bar by bar, equal the masks scripts/analyze_billboard_signs.py tested."""
    import numpy as np
    import pandas as pd
    import analyze_billboard_signs as bs
    rng = np.random.default_rng(4)
    c = list(100 * np.cumprod(1 + rng.normal(0.0006, 0.012, 700)))
    s = pd.Series(c)
    dd = (s / s.rolling(ms.PEAK_WINDOW, min_periods=ms.PEAK_MIN).max() - 1).to_numpy()
    pull = bs.within(np.nan_to_num(dd, nan=0.0) <= -0.08, 20) & (s > s.rolling(200).mean()).to_numpy()
    calm = bs.clock_since(np.array(c))["last"]
    rsi = ms.rsi_wilder(c)
    seen = set()
    for i in range(199, 700):
        got = ms.pullback_read(c[:i + 1])["on"]
        assert got == pull[i], i
        seen.add(got)
        ob = ms.overbought_read(c[:i + 1])
        if np.isfinite(calm[i]):
            assert ob["sessions_since_drop"] == calm[i] and ob["on"] == bool(rsi[i] > 70 and calm[i] > 120), i
    assert seen == {True, False}
