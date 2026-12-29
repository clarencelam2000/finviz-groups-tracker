#!/usr/bin/env python3
"""count_triggers.py — how often common chart triggers fire in a year (QUICK-TESTS, 2026-12-29). Counts only: no trades, no results.

Research helper for planning/quick-tests.md. Rerun: python3 scripts/count_triggers.py --bars DIR, where DIR holds the radar's cached
Yahoo charts (scripts/theme_radar.py --bars-cache DIR). Check figure (bars to 2026-12-28): 1,749 stocks, 17,806 MACD crosses,
48% of them with the close under the 50MA.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

SESSIONS = 252        # the year counted
MIN_BARS = 460        # a year plus 200 sessions for the 200MA to warm up
MIN_DOLLAR_VOL = 20e6  # 20-session average, as the app's other lists


def load(path: Path) -> pd.DataFrame:
    r = json.loads(path.read_text())["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    days = pd.to_datetime(r["timestamp"], unit="s").normalize()
    return pd.DataFrame({k: q[k] for k in ("low", "close", "volume")}, index=days, dtype=float).ffill()


def crosses_up(a: pd.Series, b: pd.Series) -> pd.Series:
    """PURE. True on the session a closes over b after a session at or under it."""
    return (a > b) & (a.shift(1) <= b.shift(1))


def triggers(x: pd.DataFrame, spy: pd.Series) -> dict[str, pd.Series]:
    """PURE. {trigger: True on the sessions it fires}."""
    c = x["close"]
    ema = lambda s, n: s.ewm(span=n, adjust=False).mean()  # noqa: E731
    macd = ema(c, 12) - ema(c, 26)
    s50, s200, e21 = c.rolling(50).mean(), c.rolling(200).mean(), ema(c, 21)
    rs = c / spy.reindex(c.index)
    return {
        "MACD over signal": crosses_up(macd, ema(macd, 9)),
        "9EMA over 21EMA": crosses_up(ema(c, 9), e21),
        "21EMA over 50MA": crosses_up(e21, s50),
        "50MA over 200MA": crosses_up(s50, s200),
        "Close over 50MA": crosses_up(c, s50),
        "Undercut of 21EMA": (x["low"] < e21) & (c > e21) & (c.shift(1) > e21.shift(1)),
        "RS line over its 21EMA": crosses_up(rs, ema(rs, 21)),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", type=Path, required=True)
    d = ap.parse_args().bars
    spy, counts, under = load(d / "SPY.json")["close"], {}, []
    for f in sorted(d.glob("*.json")):
        try:
            x = load(f)
        except (KeyError, TypeError, ValueError, IndexError):
            continue
        if len(x) < MIN_BARS or not (x["close"] * x["volume"]).tail(20).mean() >= MIN_DOLLAR_VOL:
            continue
        t = triggers(x, spy)
        for k, v in t.items():
            counts.setdefault(k, []).append(int(v.tail(SESSIONS).sum()))
        hit = t["MACD over signal"].tail(SESSIONS)
        under += list((x["close"] < x["close"].rolling(50).mean())[hit[hit].index])
    for k, v in counts.items():
        lo, mid, hi = np.percentile(v, [10, 50, 90])
        print(f"{k:24s} stocks {len(v):,}  middle {mid:.0f}  10-90% {lo:.0f}-{hi:.0f}  all {sum(v):,}")
    print(f"MACD crosses with the close under the 50MA: {np.mean(under):.0%}")


if __name__ == "__main__":
    main()
