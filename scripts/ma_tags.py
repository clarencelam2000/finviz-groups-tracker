"""MA tag + daily U&R — the owner's locked daily read (tag spec locked 2026-10-05).

Ported from the owner's DM Charts Pine scripts (`dmcharts-ma-tag.pine`, `dmcharts-ma-ur.pine`,
themselves ports of their `ma_tag_lib.py`). JS twin: `maTagEvents()` in docs/index.html
(parity: tests/test_rmvp.py on real Yahoo bars).

On a CLOSED daily bar, for a given MA:
  tag  = Low within [MA - eps, MA + 0.25 x ATR(14)] AND Close > MA   (eps = 1e-8 x MA)
  U&R  = a tag after >= 1 consecutive session closing below that MA, right before it.
         depth = max over those sessions of (MA_bar - Low_bar) / ATR on the tag bar
         pierce low = lowest Low over them; stop = pierce low - 0.1 x ATR.
  A close at/above the MA that is not a tag (e.g. a gap-up reclaim above the zone) resets the
  below-stretch with no event.
The owner's trigger band for U&R (0.25-1.0 ATR deep) is marked "UNPROVEN, tune from data";
the app shows every episode and only draws the in-band ones solid.

Deviations from the owner's scripts:
  - MAs: 21EMA and 50SMA only (the lines the app's chart draws). The 50EMA tag is not ported.
  - 21EMA = recursive, seeded with the first close, None before EMA_MIN_BARS (63) closes, same
    as the chart line (price_history.EMA_MIN_BARS). Pine seeds with an SMA; the owner's Python
    seeded like this, and measured the two equal after ~70 bars.
  - ATR(14) = Wilder, first value the mean of the first 14 true ranges (= Pine's ta.atr).
  - "Developing" (in the zone, close at/below the MA) is not reported.
"""

from __future__ import annotations

import numpy as np

import rmvp

MA_TAG_BAND_ATR = 0.25   # zone top = MA + this x ATR
MA_TAG_STOP_ATR = 0.1    # U&R stop = pierce low - this x ATR
MA_TAG_PIERCE = (0.25, 1.0)  # owner's U&R trigger band (ATR deep), unproven: display weight only
EMA_MIN_BARS = 63        # no 21EMA before this many closes (= price_history.EMA_MIN_BARS)
MA_TAG_MAS = ("ema21", "sma50")


def ma_series(c) -> dict[str, np.ndarray]:
    c = np.asarray(c, dtype=float)
    e = rmvp.ema(c, 21)
    e[:EMA_MIN_BARS - 1] = np.nan
    s = np.full(len(c), np.nan)
    for i in range(49, len(c)):
        s[i] = c[i - 49:i + 1].mean()
    return {"ema21": e, "sma50": s}


def ma_tag_events(h, l, c) -> list[dict]:
    """[{i, ma, kind: 'tag'|'ur', days_below, depth_atr, pierce_low, stop}] in bar order."""
    h, l, c = (np.asarray(x, dtype=float) for x in (h, l, c))
    atr = rmvp.wilder_atr(h, l, c)
    out = []
    for ma, m in ma_series(c).items():
        below, max_ex, p_low = 0, None, None
        for i in range(len(c)):
            v, a = m[i], atr[i]
            if not (np.isfinite(v) and np.isfinite(a) and a > 0):
                below, max_ex, p_low = 0, None, None
                continue
            if c[i] < v:
                below += 1
                max_ex = v - l[i] if max_ex is None else max(max_ex, v - l[i])
                p_low = l[i] if p_low is None else min(p_low, l[i])
                continue
            if v - v * 1e-8 <= l[i] <= v + MA_TAG_BAND_ATR * a and c[i] > v:
                if below >= 1:
                    out.append({"i": i, "ma": ma, "kind": "ur", "days_below": below,
                                "depth_atr": max_ex / a, "pierce_low": p_low,
                                "stop": p_low - MA_TAG_STOP_ATR * a})
                else:
                    out.append({"i": i, "ma": ma, "kind": "tag", "days_below": 0,
                                "depth_atr": None, "pierce_low": None, "stop": None})
            below, max_ex, p_low = 0, None, None
    return sorted(out, key=lambda t: (t["i"], t["ma"]))
