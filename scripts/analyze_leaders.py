"""analyze_leaders.py — does the bottom-up leader count say anything about a group's next weeks?
(LEADERS study, 2026-12-15). Research only: nothing here goes into app copy.

Per Finviz industry (same baskets and bars as scripts/theme_radar.py), every session with a full
trend-template read, rank industries by:

- `share`     : % of the basket's members passing Minervini's trend template today
- `count_chg` : passing count now minus TT_CHANGE_SESSIONS (10) sessions ago (leaders arriving)
- `ret_1m`    : the basket's own 21-session return (the plain momentum baseline)
- `share+chg` : share rank + count_chg rank (both firing)

Take the top TOP_N (10) each day and measure the basket's forward return over HORIZONS
(10 / 20 sessions) minus the median basket's forward return that day. Dates step by STEP
(5 sessions) so windows overlap less. Split by SPY regime (close above / below its 50-day SMA).

Baskets need MIN_ELIGIBLE (8) members with a template read. Today's member lists for every past
day (survivorship), and only ~11 months of template history (2 years of bars minus a 273-session
warmup), so one tape dominates. Read the numbers as "48 observations, don't size on it".

Usage:
    python scripts/analyze_leaders.py --bars-cache DIR      # DIR = theme_radar.py --bars-cache
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import theme_radar as tr  # noqa: E402
from price_history import yahoo_symbol  # noqa: E402

TOP_N = 10
HORIZONS = (10, 20)
STEP = 5
TT_CHANGE_SESSIONS = 10
MIN_ELIGIBLE = 8
RET_WINDOW = 21
REGIME_SMA = 50


def load(cache: Path):
    baskets = tr.load_baskets()["industry"]
    syms = sorted({yahoo_symbol(t) for v in baskets.values() for t in v} | {"SPY"})
    bars = {}
    for s in syms:
        p = cache / f"{s}.json"
        if p.exists():
            df = tr.bars_from_chart(json.loads(p.read_text()))
            if df is not None:
                bars[s] = df
    return baskets, bars


def basket_frames(baskets, C):
    """PURE. → (share, count, eligible, idx) DataFrames, sessions x industries."""
    tt = tr.trend_template(C.drop(columns=["SPY"], errors="ignore"))
    share, count, elig, idx = {}, {}, {}, {}
    rets = C.pct_change(fill_method=None)
    for name, tickers in baskets.items():
        cols = [c for c in dict.fromkeys(yahoo_symbol(t) for t in tickers) if c in tt["tt"].columns]
        if len(cols) < tr.MIN_BASKET_NAMES:
            continue
        e = tt["tt_ok"][cols].sum(axis=1)
        n = tt["tt"][cols].sum(axis=1)
        elig[name], count[name] = e, n
        share[name] = (n / e.replace(0, np.nan)) * 100
        idx[name] = (1 + rets[cols].median(axis=1).fillna(0)).cumprod()
    f = lambda d: pd.DataFrame(d)  # noqa: E731
    return f(share), f(count), f(elig), f(idx)


def run(baskets, bars):
    C = pd.DataFrame({s: b["close"] for s, b in bars.items()}).sort_index()
    share, count, elig, idx = basket_frames(baskets, C)
    spy = C["SPY"]
    above = spy > spy.rolling(REGIME_SMA).mean()
    signals = {
        "share": share,
        "count_chg": count - count.shift(TT_CHANGE_SESSIONS),
        "ret_1m": (idx / idx.shift(RET_WINDOW) - 1) * 100,
    }
    signals["share+chg"] = -(signals["share"].rank(axis=1, ascending=False)
                             + signals["count_chg"].rank(axis=1, ascending=False))
    first = elig.sum(axis=1).gt(0).idxmax()
    dates = [d for d in C.index[C.index.get_loc(first) + TT_CHANGE_SESSIONS::STEP]]
    rows = []
    for h in HORIZONS:
        fwd = (idx.shift(-h) / idx - 1) * 100
        for d in dates:
            if pd.isna(fwd.loc[d]).all():
                continue
            ok = elig.loc[d] >= MIN_ELIGIBLE
            med = fwd.loc[d][ok].median()
            for name, sig in signals.items():
                s = sig.loc[d][ok].dropna()
                if len(s) < TOP_N * 2:
                    continue
                top = s.sort_values(ascending=False).index[:TOP_N]
                ex = fwd.loc[d, top].mean() - med
                if pd.notna(ex):
                    rows.append({"h": h, "date": d, "signal": name, "excess": ex,
                                 "regime": "SPY>50" if above.loc[d] else "SPY<50"})
    return pd.DataFrame(rows), share, count, elig


def stock_level(baskets, bars):
    """Leaders in leading groups? Among stocks passing the template on a date, forward return of
    those whose industry share is in the top third minus those in the bottom third (median stock
    of each side), same dates and horizons. Returns rows {h, date, regime, excess}."""
    C = pd.DataFrame({s: b["close"] for s, b in bars.items()}).sort_index()
    spy = C["SPY"]
    above = spy > spy.rolling(REGIME_SMA).mean()
    X = C.drop(columns=["SPY"])
    tt = tr.trend_template(X)
    share, _, elig, _ = basket_frames(baskets, C)
    home = {}
    for name, tickers in baskets.items():
        for t in tickers:
            home.setdefault(yahoo_symbol(t), name)
    first = elig.sum(axis=1).gt(0).idxmax()
    dates = list(C.index[C.index.get_loc(first) + TT_CHANGE_SESSIONS::STEP])
    rows = []
    for h in HORIZONS:
        fwd = (X.shift(-h) / X - 1) * 100
        for d in dates:
            ok = share.loc[d][elig.loc[d] >= MIN_ELIGIBLE].dropna()
            if len(ok) < 30 or fwd.loc[d].isna().all():
                continue
            hi, lo = ok.quantile(2 / 3), ok.quantile(1 / 3)
            passing = [c for c in X.columns if bool(tt["tt"].at[d, c]) and home.get(c) in ok.index]
            top = [c for c in passing if ok[home[c]] >= hi]
            bot = [c for c in passing if ok[home[c]] <= lo]
            if len(top) < 10 or len(bot) < 10:
                continue
            ex = fwd.loc[d, top].median() - fwd.loc[d, bot].median()
            if pd.notna(ex):
                rows.append({"h": h, "date": d, "excess": ex, "n_top": len(top), "n_bot": len(bot),
                             "regime": "SPY>50" if above.loc[d] else "SPY<50"})
    return pd.DataFrame(rows)


def report(df):
    out = []
    for h in HORIZONS:
        out.append(f"\n## Forward {h} sessions: top {TOP_N} industries minus the median industry (pp)\n")
        out.append("| Signal | All dates | Days > 0 | SPY > 50SMA | SPY < 50SMA | Dates |")
        out.append("|---|---|---|---|---|---|")
        for sig, g in df[df.h == h].groupby("signal"):
            r = {k: v.excess.mean() for k, v in g.groupby("regime")}
            out.append(f"| {sig} | {g.excess.mean():+.2f} | {(g.excess > 0).mean():.0%} | "
                       f"{r.get('SPY>50', float('nan')):+.2f} | {r.get('SPY<50', float('nan')):+.2f} | {len(g)} |")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    args = ap.parse_args(argv)
    baskets, bars = load(args.bars_cache)
    if "SPY" not in bars:
        print("SPY not in the cache: fetch it with theme_radar.fetch_one('SPY', cache_dir=...)")
        return 1
    df, share, count, elig = run(baskets, bars)
    print(f"{len(bars)} symbols, {df.date.nunique()} dates {df.date.min():%Y-%m-%d} → {df.date.max():%Y-%m-%d}")
    print(report(df))
    st = stock_level(baskets, bars)
    print(f"\n## Template stocks in top-third-share industries minus bottom-third (median stock, pp)\n")
    print("| Horizon | All dates | Days > 0 | SPY > 50SMA | SPY < 50SMA | Dates | Stocks per side (median) |")
    print("|---|---|---|---|---|---|---|")
    for h, g in st.groupby("h"):
        r = {k: v.excess.mean() for k, v in g.groupby("regime")}
        print(f"| {h} | {g.excess.mean():+.2f} | {(g.excess > 0).mean():.0%} | {r.get('SPY>50', float('nan')):+.2f} | "
              f"{r.get('SPY<50', float('nan')):+.2f} | {len(g)} | {int(g.n_top.median())} / {int(g.n_bot.median())} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
