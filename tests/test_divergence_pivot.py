"""Tests for scripts/divergence_pivot.py (DP-STUDY, research detector)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import divergence_pivot as DP  # noqa: E402


def _series():
    """A sell-off from 100 with swing lows at 20 (60), 40 (50: lower low), 60 (55: higher
    low), then a rally through the descending line. MACD is supplied by hand so the test
    controls which lows diverge."""
    n = 120
    low = np.full(n, 0.0)
    # descending ramp with three V bottoms
    base = np.linspace(100, 70, n)
    low[:] = base
    for i, v in ((20, 60.0), (40, 50.0), (60, 55.0)):
        for d in range(-6, 7):
            low[i + d] = min(low[i + d], v + abs(d) * 1.5)
    high = low + 2.0
    high[0] = 110.0                      # sell-off peak
    high[30] = high[30] + 8              # a lower high the line rests on
    high[70:] = np.linspace(80, 120, n - 70)   # breakout leg
    low[70:] = high[70:] - 2.0
    close = (high + low) / 2
    macd = np.zeros(n)
    macd[17:24] = -5.0                   # first low: deep MACD low
    macd[37:44] = -3.0                   # second low: price lower, MACD higher -> divergence
    macd[57:64] = -1.0                   # third low: both higher -> convergence
    return high, low, close, macd


def test_swing_lows_finds_v_bottoms():
    _, low, _, _ = _series()
    sl = DP.swing_lows(low)
    for i in (20, 40, 60):
        assert i in sl


def test_swing_lows_flat_bottom_counts_once():
    low = np.array([5, 4, 3, 1, 1, 1, 3, 4, 5, 6.0])
    assert DP.swing_lows(low, k=2) == [3]


def test_trendline_is_least_steep_unpierced_line():
    high = np.array([10, 9, 8, 9.5, 7, 6, 8.5, 5, 4, 3.0])
    slope, touch = DP.trendline(high, 0, 9, min_gap=1)
    assert slope < 0
    line = high[0] + slope * np.arange(10)
    assert np.all(high[1:] <= line[1:] + 1e-9)
    assert abs(high[touch] - line[touch]) < 1e-9


def test_trendline_none_when_not_descending():
    assert DP.trendline(np.array([5, 6, 7, 8, 9.0]), 0, 4, min_gap=1) is None


def test_detect_divergence_convergence_breakout():
    high, low, close, macd = _series()
    evs = DP.detect(high, low, close, None, dd_min=0, macd=macd)
    assert len(evs) == 1
    ev = evs[0]
    assert (ev["div"], ev["conv"], ev["known"]) == (40, 60, 63)
    assert ev["slope"] is not None and ev["slope"] < 0
    e = ev["entry"]
    assert e is not None and not e["already"] and e["t"] > ev["known"]
    assert e["fill"] >= e["trigger"]


def test_detect_no_divergence_when_macd_also_lower():
    high, low, close, macd = _series()
    macd[37:44] = -8.0                   # lower low in price AND MACD: no divergence
    assert DP.detect(high, low, close, None, dd_min=0, macd=macd) == []


def test_price_only_ablation_ignores_macd():
    high, low, close, macd = _series()
    macd[37:44] = -8.0
    evs = DP.detect(high, low, close, None, dd_min=0, macd=macd, need_macd=False)
    assert len(evs) == 1 and evs[0]["conv"] == 60


def test_context_gate_blocks_shallow_selloff():
    high, low, close, macd = _series()
    assert DP.detect(high, low, close, None, dd_min=90, macd=macd) == []


def test_causal_events_do_not_change_with_future_bars():
    high, low, close, macd = _series()
    full = DP.detect(high, low, close, None, dd_min=0, macd=macd)
    cut = 66
    part = DP.detect(high[:cut], low[:cut], close[:cut], None, dd_min=0, macd=macd[:cut])
    assert [(e["div"], e["conv"], e["slope"]) for e in part] == \
           [(e["div"], e["conv"], e["slope"]) for e in full]
