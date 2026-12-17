"""MA tag + daily U&R: the owner's daily read (tag spec locked 2026-10-05), with one change for
the app (MA-TAG-UNDERCUT, 2026-12-15).

Ported from the owner's DM Charts Pine scripts (`dmcharts-ma-tag.pine`, `dmcharts-ma-ur.pine`,
themselves ports of their `ma_tag_lib.py`). JS twin: `maTagEvents()` in docs/index.html
(parity: tests/test_rmvp.py on real Yahoo bars).

Locked rule (`rule="locked"`, the owner's scripts), on a CLOSED daily bar, for a given MA:
  tag  = Low within [MA - eps, MA + 0.25 x ATR(14)] AND Close > MA   (eps = 1e-8 x MA)
  U&R  = a tag after >= 1 consecutive session closing below that MA, right before it.
         depth = max over those sessions of (MA_bar - Low_bar) / ATR on the tag bar
         pierce low = lowest Low over them; stop = pierce low - 0.1 x ATR.
  A close at/above the MA that is not a tag (e.g. a gap-up reclaim above the zone) resets the
  below-stretch with no event.

App rule (`rule="app"`, the default; what the chart draws): the same, minus the lower bound.
A bar whose Low trades UNDER the MA and that closes back above it is a tag ("undercut",
`under` = True, `depth_atr` = how far under) or, after >= 1 close below, a U&R whose depth and
pierce low include that bar's own Low. Why: the lower bound made the daily U&R fire almost only
on gap-up reclaims (1.2 per stock-year on the 21EMA vs 15 for any close back above) and left
undercut-and-hold days unmarked (15.6 per stock-year). Of the 1,370 trades on the picks study's
best setup (uar5_ema21, buy the intraday cross back over the 21EMA), the locked rule marked 2
entry days; 777 were undercut days. The upper bound stays: a gap-up that closes back above
without reaching the zone is not a U&R (the owner's scripts exclude it on purpose).
Study: knowledge/rmvp-tune-study-2026-12.md. The owner's U&R trigger band (0.25-1.0 ATR deep,
"unproven, tune from data") did not sort outcomes over 10 years, so the app no longer weights by it.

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


def ma_tag_events(h, l, c, rule: str = "app") -> list[dict]:
    """[{i, ma, kind: 'tag'|'ur', under, days_below, depth_atr, pierce_low, stop}] in bar order.
    rule="app" (default, the chart) lets the bar's Low sit under the MA; rule="locked" is the
    owner's original (Low at/above the MA). For a plain tag, depth_atr is how far the bar's own
    Low went under the MA (None for a touch from above, and always None under "locked")."""
    if rule not in ("app", "locked"):
        raise ValueError(rule)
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
            floor_ok = rule == "app" or l[i] >= v - v * 1e-8
            if floor_ok and l[i] <= v + MA_TAG_BAND_ATR * a and c[i] > v:
                under = bool(l[i] < v - v * 1e-8)
                if below >= 1:
                    ex = max(max_ex, v - l[i]) if under else max_ex
                    pl = min(p_low, l[i]) if under else p_low
                    out.append({"i": i, "ma": ma, "kind": "ur", "under": under, "days_below": below,
                                "depth_atr": ex / a, "pierce_low": pl,
                                "stop": pl - MA_TAG_STOP_ATR * a})
                else:
                    out.append({"i": i, "ma": ma, "kind": "tag", "under": under, "days_below": 0,
                                "depth_atr": (v - l[i]) / a if under else None,
                                "pierce_low": l[i] if under else None, "stop": None})
            below, max_ex, p_low = 0, None, None
    return sorted(out, key=lambda t: (t["i"], t["ma"]))
