"""Divergence pivot detector (DP, 2026-12-16). Research only, nothing here feeds the app yet.

Our reading of PeopleWish's "divergence pivot" (Chart Talk 19, Apr 2026; notes in
`knowledge/divergence-pivot-study-2026-12.md`). His method is a discretionary chart read; the
numbers below are OUR choices, chosen before the backtest ran and listed so they can be argued:

  1. Context: a real sell-off. The divergence low sits below the 200SMA and at least
     `DD_MIN_PCT` below the 252-session high (he: "first setup after a major sell-off";
     "the biggest moves start below the 200").
  2. Divergence: a price swing low lower than the previous one while the MACD low is higher
     (he: "MACD putting in a higher low but price putting in a lower low"). The earlier MACD
     low must be below zero (classic bullish divergence; our addition).
  3. Convergence: the next swing low where price AND MACD both make a higher low (he: "if they
     both put in a higher low at the same time, the divergence ends"). Its low is the risk.
  4. Breakout: a buy stop on the diagonal upper trendline from the sell-off peak (he: "very
     well-defined upper trend line... multi-month upper range boundary"; "buy the expansion
     candle"). Our line: from the highest high of the `PEAK_LOOKBACK` sessions before the
     divergence low, the least-steep descending line no later high pierces (so it touches at
     least one lower high). Fixed at the convergence confirm bar.

Everything is causal: a swing low with `SWING_K` bars each side is only known `SWING_K` bars
after it, and every event carries the bar it became known on.

MACD = EMA12 - EMA26 of close (`MACD_FAST`/`MACD_SLOW`; he names MACD but not its settings,
12/26 is the standard). We compare the MACD LINE, not the histogram (not stated by him).
"""
from __future__ import annotations

import numpy as np

MACD_FAST, MACD_SLOW, MACD_SIGNAL = 12, 26, 9
SWING_K = 3            # a swing low is the lowest low of SWING_K bars each side
DD_MIN_PCT = 25.0      # divergence low at least this % under the 252-session high (sell-off)
PEAK_LOOKBACK = 120    # sessions before the divergence low searched for the line's anchor high
                       # (120 ~ the last leg of the sell-off; 250 = the year high, tested as a variant)
MIN_TOUCH_GAP = 5      # the line's touch high must be at least this many bars after the peak
CONV_MAX_BARS = 90     # convergence must come within this many sessions of the divergence low
BREAK_MAX_BARS = 60    # the line break must come within this many sessions of the convergence confirm
PAIRING = "consecutive"  # "consecutive" swing lows, or "any" earlier low since the peak (notes § C)


def ema(x: np.ndarray, span: int) -> np.ndarray:
    a = 2.0 / (span + 1)
    out = np.empty(len(x))
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def macd_line(close: np.ndarray) -> np.ndarray:
    c = np.asarray(close, float)
    return ema(c, MACD_FAST) - ema(c, MACD_SLOW)


def swing_lows(low: np.ndarray, k: int = SWING_K) -> list[int]:
    """Indices i whose low is <= every low within k bars each side and < the k bars before
    (so a flat bottom counts once, at its first bar). Known at bar i + k."""
    lo = np.asarray(low, float)
    out = []
    for i in range(k, len(lo) - k):
        w = lo[i - k:i + k + 1]
        if lo[i] <= w.min() and lo[i] < lo[i - k:i].min():
            out.append(i)
    return out


def trendline(high: np.ndarray, peak: int, upto: int, min_gap: int = MIN_TOUCH_GAP):
    """(slope, touch) of the least-steep line from high[peak] that no high in (peak, upto]
    pierces, or None if that line is not descending (no diagonal upper boundary)."""
    h = np.asarray(high, float)
    js = np.arange(peak + min_gap, upto + 1)
    if len(js) == 0:
        return None
    slopes = (h[js] - h[peak]) / (js - peak)
    m = int(np.argmax(slopes))
    # A high between the peak and peak + min_gap above the line would also pierce it.
    near = np.arange(peak + 1, min(peak + min_gap, upto + 1))
    s = slopes[m]
    if len(near) and np.any(h[near] > h[peak] + s * (near - peak) + 1e-12):
        s = max(s, float(np.max((h[near] - h[peak]) / (near - peak))))
    if s >= 0:
        return None
    return float(s), int(js[m])


def detect(high, low, close, sma200=None, k: int = SWING_K, dd_min: float = DD_MIN_PCT,
           pairing: str = PAIRING, need_macd: bool = True, macd=None,
           peak_lookback: int = PEAK_LOOKBACK) -> list[dict]:
    """PURE. Every divergence -> convergence setup in the series, in time order.

    Returns dicts with: div (index of the divergence low), div_prev (the earlier low it is
    compared to), conv (index of the convergence low), known (bar the convergence is known on
    = conv + k), conv_low, peak, slope, touch, line_at_known, and `entry` from `breakout()`
    (None when the line never broke). `need_macd=False` drops the MACD conditions (price-only
    ablation: lower low, then higher low, then the same line)."""
    h, l, c = (np.asarray(x, float) for x in (high, low, close))
    n = len(c)
    m = macd_line(c) if macd is None else np.asarray(macd, float)
    s200 = None if sma200 is None else np.asarray(sma200, float)
    hi252 = np.array([h[max(0, i - 251):i + 1].max() for i in range(n)])
    lows = swing_lows(l, k)
    mlow = {i: float(m[max(0, i - k):i + k + 1].min()) for i in lows}
    out: list[dict] = []
    div = None          # (index, earlier index) of the live divergence low
    last_conv_div = None
    for pos, i in enumerate(lows):
        if pos == 0:
            continue
        prev = lows[pos - 1]
        # 1) does i start or extend a divergence?
        if l[i] < l[prev]:
            ctx = (dd_min <= 0 or (1 - l[i] / hi252[i]) * 100 >= dd_min) and \
                  (s200 is None or (np.isfinite(s200[i]) and c[i] < s200[i]))
            cand = [prev] if pairing == "consecutive" else \
                [j for j in lows[:pos] if j >= i - peak_lookback and l[j] > l[i]]
            hit = None
            for j in reversed(cand):
                if not need_macd or (mlow[i] > mlow[j] and mlow[j] < 0):
                    hit = j
                    break
            div = (i, hit) if (ctx and hit is not None) else None
            continue
        # 2) higher low: convergence if MACD also makes a higher low
        if div is None or div[0] == last_conv_div:
            continue
        d = div[0]
        if i - d > CONV_MAX_BARS:
            div = None
            continue
        if need_macd and not mlow[i] > mlow[d]:
            continue    # price higher low, MACD lower: not converged yet
        known = i + k
        if known >= n:
            continue
        peak = max(0, d - peak_lookback) + int(np.argmax(h[max(0, d - peak_lookback):d + 1]))
        tl = trendline(h, peak, known)
        ev = {"div": d, "div_prev": div[1], "conv": i, "known": known, "conv_low": float(l[i]),
              "div_low": float(l[d]), "peak": peak, "slope": None, "touch": None,
              "line_at_known": None, "entry": None, "macd_div": float(mlow[d]),
              "macd_conv": float(mlow[i])}
        last_conv_div = d
        if tl is not None:
            slope, touch = tl
            ev.update(slope=slope, touch=touch, line_at_known=h[peak] + slope * (known - peak))
            ev["entry"] = breakout(h, l, c, ev)
        out.append(ev)
    return out


def line_at(ev: dict, t: int, high0: float) -> float:
    return high0 + ev["slope"] * (t - ev["peak"])


def breakout(h, l, c, ev: dict, max_bars: int = BREAK_MAX_BARS, o=None) -> dict | None:
    """First bar after `known` whose high reaches the line, before any low under the
    convergence low and within max_bars. Fill = the line (or the open if it gapped over;
    the caller supplies opens via `o` for that, else the line). If the close on the known bar
    is already above the line, the break came before the convergence: returns
    {"already": True}."""
    k0 = ev["known"]
    hp = h[ev["peak"]]
    if c[k0] > line_at(ev, k0, hp):
        return {"already": True, "t": None}
    for t in range(k0 + 1, min(len(c), k0 + 1 + max_bars)):
        if l[t] < ev["conv_low"] and h[t] < line_at(ev, t, hp):
            return None     # support broke first: setup failed before entry
        trig = line_at(ev, t, hp)
        if h[t] >= trig:
            fill = trig if o is None else max(trig, o[t])
            return {"already": False, "t": t, "trigger": float(trig), "fill": float(fill)}
    return None
