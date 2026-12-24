"""spy_pairs.py — SPY lower low, stock higher low (and the reverse), read with no look-ahead (RS-PAIR-STUDY, 2026-12-24).

Python twin of `rsPairs()` in docs/index.html (parity: tests/test_spy_pairs.py runs both), with three settings the app
fixes: the swing window, closes or wicks, daily or weekly bars. All functions are PURE. For the high side pass negated prices.

  swing   an extreme of `s` bars each side, and beyond the bar before it (known s bars later)
  event   SPY's swing low y sits under a = its lowest swing low since it last traded at or under y (at least 0.05%: 0.1% as shown)
  pair    the stock's first low sa (its lowest swing low within s bars of a) and its next swing low sb (the latest one up to
          y + s) with sb above sa, nothing under sa since. Known on k = max(y, sb) + s. Over at the first bar back at or under sa.
"""
from __future__ import annotations

import numpy as np

SWING = 2       # the app's PC_SWING_BARS


def swings(x: np.ndarray, s: int = SWING) -> np.ndarray:
    n, out = len(x), np.zeros(len(x), bool)
    if n < 2 * s + 1:
        return out
    w = np.lib.stride_tricks.sliding_window_view(x, 2 * s + 1)
    mid = x[s:n - s]
    with np.errstate(invalid="ignore"):
        out[s:n - s] = (mid == w.min(1)) & (mid < x[s - 1:n - s - 1])      # a NaN in the window makes min NaN: no swing
    return out


def pct(x: float, y: float) -> float:
    """% from x to y as the app shows it (one decimal, halves up like Math.round)."""
    return float(np.floor((y / x - 1) * 1000 + .5) / 10)


def lowest(x, sw, i: int, j: int) -> int:
    """Latest of the lowest swing bars in i..j, -1 if none."""
    i = max(i, 0)
    q = np.nonzero(sw[i:j + 1])[0]
    if not len(q):
        return -1
    v = x[i + q]
    return int(i + q[np.nonzero(v == v.min())[0][-1]])


def broke(b, sw, y: int, up: int = 1) -> int:
    """The swing low that bar y went under, or -1."""
    q = np.nonzero(b[:y] <= b[y])[0]
    a = lowest(b, sw, int(q[-1]) + 1 if len(q) else 0, y - 1)
    return a if a >= 0 and pct(b[a], b[y]) * up < 0 else -1


def events(b, s: int = SWING, up: int = 1, wait: bool = True) -> list[tuple[int, int]]:
    """[(a, y)]: every confirmed break. wait=False: every bar that is under the earlier low at that moment (no confirmation)."""
    sw, out = swings(b, s), []
    for y in np.nonzero(sw)[0] if wait else range(s + 1, len(b)):
        if not wait and not b[y] == b[y]:
            continue
        k = sw if wait else np.where(np.arange(len(b)) + s <= y, sw, False) if sw[max(0, y - s):y].any() else sw
        a = broke(b, k, int(y), up)
        if a >= 0:
            out.append((a, int(y)))
    return out


def pairs(c, ev, s: int = SWING, up: int = 1, wait: bool = True) -> list[dict]:
    """The stock's answer to each SPY event it held through: {a, y, sa, sb, k, end}; end = None while it still holds."""
    sw, n, out = swings(c, s), len(c), []
    for a, y in ev:
        known = sw
        if not wait:
            known = sw.copy()
            known[max(0, y - s + 1):] = False
        sa = lowest(c, known, a - s, a + s)
        if sa < 0 or sa >= y:
            continue
        if wait:
            q = np.nonzero(sw[sa + 1:min(y + s, n - 1) + 1])[0]
            if not len(q):
                continue
            sb = int(sa + 1 + q[-1])
            k = max(y, sb) + s
            if k >= n or not np.min(c[sb:y + s + 1]) >= c[sb]:
                continue
        else:
            sb = int(sa + 1 + np.argmin(c[sa + 1:y + 1]))
            k = y
        if pct(c[sa], c[sb]) * up <= 0 or not np.min(c[sa + 1:k + 1]) > c[sa]:
            continue
        gone = np.nonzero(c[k + 1:] <= c[sa])[0]
        out.append({"a": a, "y": y, "sa": sa, "sb": sb, "k": k, "end": int(k + 1 + gone[0]) if len(gone) else None})
    return out


def last_known(ks, n: int) -> np.ndarray:
    """Per bar: the newest k at or before it, -1 before the first."""
    out = np.full(n, -1)
    ks = [k for k in ks if k < n]
    out[ks] = ks
    return np.maximum.accumulate(out)


def held(ps: list[dict], n: int) -> np.ndarray:
    """Per bar: index into ps of the newest-known pair still holding at that close, -1 for none."""
    out = np.full(n, -1)
    for i in sorted(range(len(ps)), key=lambda i: (ps[i]["k"], ps[i]["y"])):
        out[ps[i]["k"]:ps[i]["end"] or n] = i
    return out
