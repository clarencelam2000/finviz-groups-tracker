"""ndx_fresh_low.py — is the Nasdaq 100 within 1 ATR of a fresh pullback low? (U&R-FRESH-LOW, 2027-01-02)

PURE. The bottom study's pullback rule (scripts/bottom_confirm/build.py, knowledge/bottom-confirm-2027-01.md), read at one close:
  a pullback starts when the close is 5%+ under its 252-session closing high and ends when it closes at that high again;
  its low is the lowest close so far; a session 1 to 15 sessions after that low, closing above it, with the low 5%+ under
  the highest close of the year before, is "after a pullback low"; the bounce = (close - low close) / ATR(14, Wilder).
  FRESH = after a pullback low with the bounce at most 1 ATR: the study's "0-1" bucket.
Tested (knowledge/investigations/dated-rereads-2027-01.md, the dated panel, the app's Top 30 rule, 50-day exit, 2018-26):
  a Top 30 U&R of the prior low bought the session after a FRESH close made -0.30R vs +0.19R for all Top 30 U&Rs at $5B+,
  -0.16R vs +0.14R at $1B+ (a partial pass of the study's 0.3R bar); the cut was ahead in 2019, 2023 and 2024. Facts only; the app
  shows them, it does not skip trades. FL_TESTED is checked against knowledge/rules_audit/dated_rereads.json by tests.
Bars come from the radar's own Yahoo fetch (2 years), so a pullback older than that is read from where the bars start.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FL_PULLBACK = 0.05      # a pullback: close 5%+ under the 252-session closing high (bottom study)
FL_HIGH_WIN = 252       # sessions in that high
FL_HIGH_MIN = 200       # sessions needed before the high counts (bottom study: min_periods 200)
FL_DAYS = (1, 15)       # sessions after the low that count as "after a pullback low"
FL_BOUNCE_ATR = 1.0     # FRESH: bounce off the low at most this many ATR
FL_ATR_N = 14           # Wilder ATR
# Tested results shown beside the state (dated panel, 50-day exit): [cut R, all Top 30 U&Rs R, trades in the cut]
FL_TESTED = {"5B": [-0.30, 0.19, 656], "1B": [-0.16, 0.14, 650]}


def _atr(h: pd.Series, l: pd.Series, c: pd.Series, n: int = FL_ATR_N) -> pd.Series:
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def states(df: pd.DataFrame) -> list[dict]:
    """PURE. Daily bars (close, high, low; ET session index) → one dict per session, oldest first:
    {date, after_low, fresh, sessions_since_low, low_date, low_close, bounce_atr, depth}. Every field uses closes up to that row."""
    c = df["close"].astype(float)
    h = df["high"].astype(float).fillna(c) if "high" in df else c
    low = df["low"].astype(float).fillna(c) if "low" in df else c
    C, a = c.to_numpy(), _atr(h, low, c).to_numpy()
    hi = c.rolling(FL_HIGH_WIN, min_periods=FL_HIGH_MIN).max().to_numpy()
    out, inep, lowi, ep_start = [], False, None, None
    for t in range(len(C)):
        row = {"date": str(pd.Timestamp(c.index[t]).date()), "after_low": False, "fresh": False}
        out.append(row)
        if np.isnan(hi[t]) or np.isnan(C[t]):
            continue
        if not inep:
            if C[t] <= (1 - FL_PULLBACK) * hi[t]:
                inep, ep_start, lowi = True, t, t
            continue
        if C[t] >= hi[t]:
            inep = False
            continue
        if C[t] < C[lowi]:
            lowi = t
            continue
        j = t - lowi
        if not (FL_DAYS[0] <= j <= FL_DAYS[1]) or not C[t] > C[lowi]:
            continue
        depth = C[lowi] / max(np.nanmax(C[max(0, ep_start - FL_HIGH_WIN):lowi + 1]), 1e-9) - 1
        if depth > -FL_PULLBACK or not a[t] > 0:
            continue
        b = (C[t] - C[lowi]) / a[t]
        row.update(after_low=True, fresh=bool(b <= FL_BOUNCE_ATR), sessions_since_low=int(j),
                   low_date=str(pd.Timestamp(c.index[lowi]).date()), low_close=round(float(C[lowi]), 2),
                   bounce_atr=round(float(b), 2), depth=round(float(depth), 4))
    return out


def block(df: pd.DataFrame | None) -> dict | None:
    """PURE. The radar block `ndx_low`: {date, last, prev, rules, tested}. `last` is the latest close (a U&R tomorrow reads it),
    `prev` the close before (today's U&R read it). None without bars."""
    if df is None or len(df) < FL_HIGH_MIN + 2:
        return None
    s = states(df)
    return {"date": s[-1]["date"], "last": s[-1], "prev": s[-2],
            "rules": {"pullback": FL_PULLBACK, "days": list(FL_DAYS), "bounce_atr": FL_BOUNCE_ATR}, "tested": FL_TESTED}
