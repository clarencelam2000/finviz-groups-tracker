"""market_breadth.py — index breadth measures from member bars (BREADTH-STUDY, 2026-12-21).

PURE functions (pandas in, pandas out). Used by the research study
`scripts/analyze_market_breadth.py`; the definitions match DeanFi's advance-decline collector
where DeanFi has the measure (checked in knowledge/market-breadth-study-2026-12.md § Rebuild check),
with point-in-time index membership instead of today's members.

Definitions (per session t, over names that are index members on t and have a close on t):
  pct_above_N   share of names whose close is strictly above their own simple N-session average of
                closes (N in MA_LENGTHS). A name with fewer than N closes counts as "not above" but
                stays in the denominator (DeanFi's rule).
  adv / dec     names with close[t] > close[t-1] / < close[t-1] (both closes present)
  adv_pct       adv / (adv + dec) * 100
  net           adv - dec;  ad_line = running sum of net (anchored at the first session)
  mcclellan     EMA(19) - EMA(39) of the ratio-adjusted net, 1000 * net / (adv + dec)
  near_high     close >= NEAR_HIGH_RATIO * highest intraday high of the last HL_WINDOW sessions
                (today included; DeanFi's "within 1% of the 52-week high")
  near_low      close <= NEAR_LOW_RATIO * lowest intraday low of the last HL_WINDOW sessions
  new_high/low  close at a HL_WINDOW-session closing high / low (classic new-high count)
  upvol_pct     volume of advancing names / volume of advancing + declining names * 100
  zweig_ema     EMA(ZWEIG_SPAN) of adv / (adv + dec)

Constants (3-places rule: here, README § Configurable parameters, CLAUDE.md):
  MA_LENGTHS       (20, 50, 200)
  HL_WINDOW        252     sessions in the 52-week high/low window
  NEAR_HIGH_RATIO  0.99    DeanFi's near-high threshold
  NEAR_LOW_RATIO   1.01    DeanFi's near-low threshold
  MCCLELLAN_FAST   19      McClellan oscillator EMA spans (standard)
  MCCLELLAN_SLOW   39
  ZWEIG_SPAN       10      Zweig breadth thrust EMA span (standard)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MA_LENGTHS = (20, 50, 200)
HL_WINDOW = 252
NEAR_HIGH_RATIO = 0.99
NEAR_LOW_RATIO = 1.01
MCCLELLAN_FAST = 19
MCCLELLAN_SLOW = 39
ZWEIG_SPAN = 10


def membership_mask(intervals: pd.DataFrame, dates: pd.Index, tickers: list[str]) -> pd.DataFrame:
    """PURE. intervals: columns ticker, start_date, end_date (blank = still a member; a name is a
    member from start_date up to the day BEFORE end_date). → bool frame dates × tickers."""
    m = pd.DataFrame(False, index=dates, columns=tickers)
    d = pd.to_datetime(pd.Index(dates))
    for r in intervals.itertuples(index=False):
        if r.ticker not in m.columns:
            continue
        s = pd.Timestamp(r.start_date)
        e = pd.Timestamp(r.end_date) if isinstance(r.end_date, str) and r.end_date else pd.Timestamp("2100-01-01")
        sel = (d >= s) & (d < e)
        m.loc[sel, r.ticker] = True
    return m


def breadth_panel(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame, V: pd.DataFrame | None,
                  member: pd.DataFrame | None = None) -> pd.DataFrame:
    """PURE. Wide frames (dates × tickers) → one row per date of breadth measures.

    Moving averages, highs and lows are computed on each name's full history (also before it
    joined the index), then counted only on the dates it is a member."""
    valid = C.notna()
    if member is not None:
        valid &= member.reindex(index=C.index, columns=C.columns, fill_value=False)
    n = valid.sum(axis=1)
    out = pd.DataFrame(index=C.index)
    out["n"] = n
    for ln in MA_LENGTHS:
        sma = C.rolling(ln, min_periods=ln).mean()
        above = (C > sma) & valid
        out[f"pct_above_{ln}"] = above.sum(axis=1) / n.replace(0, np.nan) * 100
    prev = C.shift(1)
    both = valid & prev.notna()
    up = (C > prev) & both
    dn = (C < prev) & both
    adv, dec = up.sum(axis=1), dn.sum(axis=1)
    out["adv"], out["dec"] = adv, dec
    tot = (adv + dec).replace(0, np.nan)
    out["adv_pct"] = adv / tot * 100
    out["net"] = adv - dec
    out["ad_line"] = out["net"].cumsum()
    ratio = 1000 * out["net"] / tot
    out["mcclellan"] = (ratio.ewm(span=MCCLELLAN_FAST, adjust=False).mean()
                        - ratio.ewm(span=MCCLELLAN_SLOW, adjust=False).mean())
    out["zweig_ema"] = (adv / tot).ewm(span=ZWEIG_SPAN, adjust=False).mean()
    hh = H.rolling(HL_WINDOW, min_periods=HL_WINDOW // 2).max()
    ll = L.rolling(HL_WINDOW, min_periods=HL_WINDOW // 2).min()
    out["pct_near_high"] = ((C >= NEAR_HIGH_RATIO * hh) & valid).sum(axis=1) / n.replace(0, np.nan) * 100
    out["pct_near_low"] = ((C <= NEAR_LOW_RATIO * ll) & valid).sum(axis=1) / n.replace(0, np.nan) * 100
    ch = C.rolling(HL_WINDOW, min_periods=HL_WINDOW).max()
    cl = C.rolling(HL_WINDOW, min_periods=HL_WINDOW).min()
    out["new_high"] = ((C >= ch) & valid).sum(axis=1)
    out["new_low"] = ((C <= cl) & valid).sum(axis=1)
    out["pct_new_high"] = out["new_high"] / n.replace(0, np.nan) * 100
    out["pct_new_low"] = out["new_low"] / n.replace(0, np.nan) * 100
    if V is not None:
        vol = V.reindex(index=C.index, columns=C.columns)
        uv = vol.where(up).sum(axis=1)
        dv = vol.where(dn).sum(axis=1)
        out["upvol_pct"] = uv / (uv + dv).replace(0, np.nan) * 100
    return out


def first_cross_below(x: pd.Series, level: float, reset: float | None = None) -> pd.Series:
    """PURE. True on the first session x closes below `level` after having been at/above `reset`
    (default = level). One signal per washout episode."""
    reset = level if reset is None else reset
    armed, out = True, np.zeros(len(x), dtype=bool)
    for i, v in enumerate(x.to_numpy()):
        if np.isnan(v):
            continue
        if armed and v < level:
            out[i] = True
            armed = False
        elif not armed and v >= reset:
            armed = True
    return pd.Series(out, index=x.index)


def recovery_cross(x: pd.Series, level: float, back_above: float) -> pd.Series:
    """PURE. True on the first session x closes at/above `back_above` after it was below `level`
    (the "washout then turn" signal: under 20, then back over 25, say)."""
    was_low, out = False, np.zeros(len(x), dtype=bool)
    for i, v in enumerate(x.to_numpy()):
        if np.isnan(v):
            continue
        if v < level:
            was_low = True
        elif was_low and v >= back_above:
            out[i] = True
            was_low = False
    return pd.Series(out, index=x.index)


def zweig_thrust(z: pd.Series, low=0.40, high=0.615, window=10) -> pd.Series:
    """PURE. Zweig breadth thrust: z goes from below `low` to above `high` within `window`
    sessions. True on the session it first closes above `high`."""
    out = np.zeros(len(z), dtype=bool)
    v = z.to_numpy()
    last_low = -10 ** 9
    armed = False
    for i in range(len(v)):
        if np.isnan(v[i]):
            continue
        if v[i] < low:
            last_low, armed = i, True
        if armed and v[i] > high:
            if i - last_low <= window:
                out[i] = True
            armed = False
    return pd.Series(out, index=z.index)
