"""washout.py — the washout switch, read nightly by theme_radar.py (WASHOUT-SWITCH, 2026-12-25). The rule and its numbers are OURS, not the owner's.

The early-leaders list paid as a one-year basket when it was bought after a market washout, with QQQ over its 200-day average
(knowledge/early-leaders-hold-2026-12.md). The switch has two halves, both read at the close:
  washed out  at some close in the last WO_LOOK sessions, WO_LINE or fewer of the radar's stocks were above their own 200-day average
  turned      QQQ closes above its 200-day average
`near` marks a miss worth seeing: the share got to WO_NEAR or lower and QQQ closed WO_QQQ_OFF or more under its high. It does not turn the switch on
(three cases since 2003, knowledge/washout-switch-2026-12.md). Read live on today's radar names, the share sits about a point above the study's own count.
Facts and tested results only: the app shows how far each half is from being met, never what to do or how much.

Constants (also in README § Configurable parameters and CLAUDE.md):
  WO_LINE       0.35  share of stocks above their 200-day that counts as washed out
  WO_NEAR       0.40  up to this share it is a near miss, when QQQ also fell
  WO_QQQ_OFF    0.15  ... this far under its high
  WO_LOOK       126   sessions back that a low counts
  WO_SMA        200   the average, for the stocks and for QQQ
  WO_HIGH       252   sessions of QQQ's closing high
  WO_MIN_NAMES  500   fewer stocks with a 200-day than this on a session: no share that session
"""
import numpy as np
import pandas as pd

WO_LINE = 0.35
WO_LOOK = 126
WO_SMA = 200
WO_NEAR = 0.40
WO_QQQ_OFF = 0.15
WO_MIN_NAMES = 500
WO_HIGH = 252


def share_above(C: pd.DataFrame, n: int = WO_SMA, least: int = WO_MIN_NAMES) -> pd.Series:
    """PURE. Per session: share of the names with an n-session average that close above it; NaN under `least` names."""
    Cf = C.ffill(limit=5)
    m = Cf.rolling(n, min_periods=n).mean()
    k = (m.notna() & Cf.notna()).sum(axis=1)
    return ((Cf > m).sum(axis=1) / k.where(k >= least)).astype(float)


def _run(flag: list[bool], days: list[str]) -> tuple[int, str | None]:
    """PURE. (sessions in a row it has been true up to the last one, the first of them)."""
    n = 0
    while n < len(flag) and flag[-1 - n]:
        n += 1
    return n, days[-n] if n else None


def washout(C: pd.DataFrame, qqq: pd.Series, min_names: int = WO_MIN_NAMES) -> dict | None:
    """PURE. The radar's `washout` block for the last session, or None without a full look-back, a QQQ 200-day or a QQQ close that session.
    {date, on, on_sessions, on_since; washed, share (tonight), low, low_date (the lowest share in the look-back), left (sessions after tonight that the
    washout still counts, null when not washed), near; off_low, off_date (QQQ's deepest close under its high in the look-back, %); qqq, sma200, turned; n, rules}."""
    if not len(C) or not np.isfinite(qqq.reindex(C.index[-1:]).to_numpy(float)).all():
        return None
    s = share_above(C, least=min_names)
    q = qqq.reindex(C.index).ffill(limit=5)
    sma = q.rolling(WO_SMA, min_periods=WO_SMA).mean()
    off = q / q.rolling(WO_HIGH, min_periods=WO_SMA).max() - 1
    low = s.rolling(WO_LOOK, min_periods=WO_LOOK).min()
    if not np.isfinite([low.iloc[-1], sma.iloc[-1]]).all():
        return None
    washed, turned = low <= WO_LINE, q > sma
    days = [d.strftime("%Y-%m-%d") for d in C.index]
    n, since = _run((washed & turned).tolist(), days)
    b, o = s.iloc[-WO_LOOK:], off.iloc[-WO_LOOK:]
    h = np.nonzero(b.to_numpy() <= WO_LINE)[0]
    return {"date": days[-1], "on": bool(n), "on_sessions": n, "on_since": since,
            "washed": bool(len(h)), "share": round(float(s.iloc[-1]), 4), "low": round(float(b.min()), 4), "low_date": b.idxmin().strftime("%Y-%m-%d"),
            "left": int(h[-1]) if len(h) else None, "near": bool(not len(h) and b.min() <= WO_NEAR and o.min() <= -WO_QQQ_OFF),
            "off_low": round(float(o.min()) * 100, 1), "off_date": o.idxmin().strftime("%Y-%m-%d"),
            "qqq": round(float(q.iloc[-1]), 2), "sma200": round(float(sma.iloc[-1]), 2), "turned": bool(turned.iloc[-1]), "n": int(C.iloc[-1].notna().sum()),
            "rules": {"line": WO_LINE, "near": WO_NEAR, "look": WO_LOOK, "sma": WO_SMA, "qqq_off": round(WO_QQQ_OFF * 100, 1)}}
