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
