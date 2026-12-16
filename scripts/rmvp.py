"""RMVP levels — the owner's locked daily contraction-pivot spec (locked 2026-10-10).

RMVP = "Relative Measured Volatility Pivots", the owner's own reconstruction of the Deepvue
indicator (Richard Moglen's settings). Built with another agent in Oct 2026 (`rmvp.py`, brief,
and a DM Charts Pine port validated 0-mismatch against it); this file ports that LOCKED spec
to plain arrays so the PWA's JS twin (`rmvpLevels()` in docs/index.html) can match it exactly
(parity test: tests/test_rmvp.py on real Yahoo bars in tests/fixtures/rmvp/).

What it finds: a run of tight daily bars (a coil). The coil's high is a short-term breakout
level; its low is the stop reference. A level stops extending ("freezes", it is not deleted)
on the first close more than 1.5 x ADR(20) above it, or 1.0 x ADR(20) below the coil low.

Spec (owner-locked; constants below are the locked values):
  ADR(20)  = simple mean of (High - Low) over 20 bars (NOT true range).
  gauge    = (5-bar highest high - 5-bar lowest low) / ADR(20).
  tight bar: gauge < 3.0 AND the bar's own range < 2.0 x ADR.
  runs     : consecutive tight bars; runs split by <= 2 bars merge unless a gap bar is an
             "event" (|close/prev close - 1| > 3% or range >= 2.0 x ADR).
  a run needs >= 3 tight bars; a long run keeps only its last 12 bars (re-checked >= 3).
  span     = [run start - 4, run end] (union of the 5-bar gauge windows).
  width cap: span range <= (3.0 / sqrt(5)) x ADR(at run end) x sqrt(span bars).
  level    = highest High over the TIGHT bars only; coil low = lowest Low over them.
  freeze   : first later close > level + 1.5 x ADR(that bar), or < coil low - 1.0 x ADR.
  merge    : levels within 0.3% whose runs end within 30 bars -> keep the higher level's
             record, widen the coil low, earliest freeze wins.
  shown    : the 2 most recent (by run end). Stale flag past 65 bars (display only).

Deviations from the owner's original (all display extras, none touch the levels):
  - ATR(14) for `atr_away` and the 21EMA-compression flag is the app's Wilder ATR (first value
    = mean of the first 14 true ranges), and the 21EMA is seeded with the first close — the
    same maths as the PWA's "This stock" card. The original used its own `ta` module.
  - Arrays in, not a pandas DataFrame, so the JS twin can be line-for-line.
"""

from __future__ import annotations

import math

import numpy as np

# ---- Locked constants (owner, 2026-10-10). Changing one takes the read off-spec. ----
RMVP_GAUGE_BARS = 5        # gauge range window (bars)
RMVP_ADR_LEN = 20          # ADR length (mean High-Low)
RMVP_TIGHT = 3.0           # gauge below this = tight (calibrated to 7 Deepvue screenshots)
RMVP_BAR_MAX = 2.0         # a coil bar's own range must be below this x ADR
RMVP_MIN_BARS = 3          # tight bars needed for a coil
RMVP_MAX_BARS = 12         # long runs keep only their last this-many bars
RMVP_GAP_MERGE = 2         # runs split by <= this many bars merge (unless an event bar)
RMVP_EVENT_PCT = 0.03      # gap bar with a close-to-close move above this = event (breaks the coil)
RMVP_UP_FREEZE = 1.5       # level freezes on a close > level + this x ADR (Moglen's ADR multiplier)
RMVP_DOWN_FREEZE = 1.0     # ... or a close < coil low - this x ADR
RMVP_MERGE_PCT = 0.3       # levels within this % merge ...
RMVP_MERGE_WINDOW = 30     # ... when their runs end within this many bars
RMVP_MAX_LEVELS = 2        # most recent levels shown
RMVP_STALE_BARS = 65       # display-only "stale" flag past this age
RMVP_WIDTH_K = RMVP_TIGHT / math.sqrt(RMVP_GAUGE_BARS)  # 1.3416: span cap = K x ADR x sqrt(bars)
RMVP_EMA_SPAN = 21         # 21EMA-compression flag: level within 0.5 ATR of the 21EMA at run end
RMVP_COMPRESS_ATR = 0.5


def _arr(x) -> np.ndarray:
    return np.asarray(x, dtype=float)


def adr(h, l, n: int = RMVP_ADR_LEN) -> np.ndarray:
    """Mean of (high - low) over n bars; NaN before n bars."""
    r = _arr(h) - _arr(l)
    out = np.full(len(r), np.nan)
    for i in range(n - 1, len(r)):
        out[i] = r[i - n + 1:i + 1].mean()
    return out


def gauge(h, l, a, n: int = RMVP_GAUGE_BARS) -> np.ndarray:
    """(n-bar highest high - lowest low) / ADR. inf where undefined (never tight)."""
    h, l = _arr(h), _arr(l)
    out = np.full(len(h), np.inf)
    for i in range(n - 1, len(h)):
        ai = a[i]
        if np.isfinite(ai) and ai > 0:
            out[i] = (h[i - n + 1:i + 1].max() - l[i - n + 1:i + 1].min()) / ai
    return out


def wilder_atr(h, l, c, period: int = 14) -> np.ndarray:
    """Wilder ATR, first value = mean of the first `period` true ranges (PWA _setupAtr)."""
    h, l, c = _arr(h), _arr(l), _arr(c)
    out = np.full(len(c), np.nan)
    atr, trs = None, []
    for i in range(len(c)):
        tr = h[i] - l[i] if i == 0 else max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        if atr is None:
            trs.append(tr)
            if len(trs) == period:
                atr = sum(trs) / period
        else:
            atr = (atr * (period - 1) + tr) / period
        if atr is not None:
            out[i] = atr
    return out


def ema(c, span: int = RMVP_EMA_SPAN) -> np.ndarray:
    """Recursive EMA, alpha 2/(span+1), seeded with the first close (price_history.ema_last)."""
    c = _arr(c)
    out = np.full(len(c), np.nan)
    a, e = 2 / (span + 1), None
    for i, v in enumerate(c):
        e = v if e is None else a * v + (1 - a) * e
        out[i] = e
    return out


def contractions(h, l, c) -> list[tuple[int, int, int, int, list[int]]]:
    """Qualifying coils: [(span_start, span_end, run_start, run_end, tight_positions)]."""
    h, l, c = _arr(h), _arr(l), _arr(c)
    n = len(c)
    if n == 0:
        return []
    a = adr(h, l)
    g = gauge(h, l, a)
    rng = h - l
    tight = np.array([bool(g[i] < RMVP_TIGHT and np.isfinite(a[i]) and a[i] > 0
                           and rng[i] < RMVP_BAR_MAX * a[i]) for i in range(n)])

    def is_event(i: int) -> bool:
        chg = abs(c[i] / c[i - 1] - 1) if i > 0 and c[i - 1] else 0.0
        wide = bool(np.isfinite(a[i]) and a[i] > 0 and rng[i] >= RMVP_BAR_MAX * a[i])
        return chg > RMVP_EVENT_PCT or wide

    runs, s = [], None
    for i in range(n):
        if tight[i] and s is None:
            s = i
        elif not tight[i] and s is not None:
            runs.append([s, i - 1])
            s = None
    if s is not None:
        runs.append([s, n - 1])
    merged: list[list[int]] = []
    for r in runs:
        if merged and r[0] - merged[-1][1] - 1 <= RMVP_GAP_MERGE \
                and not any(is_event(i) for i in range(merged[-1][1] + 1, r[0])):
            merged[-1][1] = r[1]
        else:
            merged.append(r)

    out = []
    for rs, re in merged:
        if sum(tight[rs:re + 1]) < RMVP_MIN_BARS:
            continue
        rs = max(rs, re - RMVP_MAX_BARS + 1)
        tights = [i for i in range(rs, re + 1) if tight[i]]
        if len(tights) < RMVP_MIN_BARS:
            continue
        sp = max(rs - RMVP_GAUGE_BARS + 1, 0)
        ae = a[re]
        if not (np.isfinite(ae) and ae > 0):
            continue
        width = (h[sp:re + 1].max() - l[sp:re + 1].min()) / ae
        if width <= RMVP_WIDTH_K * math.sqrt(re - sp + 1):
            out.append((sp, re, rs, re, tights))
    return out


def rmvp_levels(h, l, c, dates=None, max_levels: int | None = RMVP_MAX_LEVELS) -> list[dict]:
    """Levels, most recent run first. max_levels=None returns every merged level (research).

    Each: price, coil_low, run_start/run_end/span_start (bar indexes), freeze (index or None),
    live, age (bars since run end), stale, forming (run ends on the last bar), pct_away /
    atr_away (level vs the last close), ema21_compressed, and start/end dates when given."""
    h, l, c = _arr(h), _arr(l), _arr(c)
    n = len(c)
    spans = contractions(h, l, c)
    if not spans:
        return []
    a = adr(h, l)
    cands = []
    for sp, e, rs, re, tights in spans:
        price = float(h[tights].max())
        low = float(l[tights].min())
        freeze = None
        for i in range(e + 1, n):
            ai = a[i]
            if not (np.isfinite(ai) and ai > 0):
                continue
            if c[i] > price + RMVP_UP_FREEZE * ai or c[i] < low - RMVP_DOWN_FREEZE * ai:
                freeze = i
                break
        cands.append({"price": price, "coil_low": low, "span_start": sp, "run_start": rs,
                      "run_end": e, "freeze": freeze})
    # Greedy merge, highest level first (stable on ties, like the original's sort).
    cands.sort(key=lambda x: -x["price"])
    merged: list[dict] = []
    for x in cands:
        hit = next((m for m in merged
                    if abs(x["price"] - m["price"]) / m["price"] * 100 <= RMVP_MERGE_PCT
                    and abs(x["run_end"] - m["run_end"]) <= RMVP_MERGE_WINDOW), None)
        if hit is None:
            merged.append(dict(x))
        else:
            hit["coil_low"] = min(hit["coil_low"], x["coil_low"])
            if x["freeze"] is not None and (hit["freeze"] is None or x["freeze"] < hit["freeze"]):
                hit["freeze"] = x["freeze"]
    merged.sort(key=lambda x: -x["run_end"])
    if max_levels is not None:
        merged = merged[:max_levels]
    atr = wilder_atr(h, l, c)
    e21 = ema(c)
    last, atr_now = c[-1], atr[-1]
    out = []
    for m in merged:
        e = m["run_end"]
        ae = atr[e]
        age = n - 1 - e
        d = {**m, "live": m["freeze"] is None, "age": age, "stale": age > RMVP_STALE_BARS,
             "forming": e == n - 1,
             "pct_away": (m["price"] / last - 1) * 100,
             "atr_away": (m["price"] - last) / atr_now if np.isfinite(atr_now) and atr_now > 0 else None,
             "ema21_compressed": bool(np.isfinite(ae) and ae > 0
                                      and abs(m["price"] - e21[e]) <= RMVP_COMPRESS_ATR * ae)}
        if dates is not None:
            d["start"], d["end"] = str(dates[m["run_start"]]), str(dates[e])
        out.append(d)
    return out
