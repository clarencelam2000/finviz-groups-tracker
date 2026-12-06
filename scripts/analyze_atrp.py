#!/usr/bin/env python3
"""ATRP-regime study: does elevated ATRP (ATR% of price vs its own 50d average) predict worse pick outcomes?

Usage: python3 scripts/analyze_atrp.py [--cache DIR] [--no-fetch]
Writes nothing but the cache; prints tables. See knowledge/atrp-regime-study-2026-12.md.

Definitions (fixed by the study brief):
  TR = max(H-L, |H-prevC|, |L-prevC|); ATR14 = Wilder (seed = mean of first 14 TRs);
  first 42 ATR values discarded as warmup; ATRP = ATR/C*100; avg50 = mean ATRP over 50 sessions
  ending at t; ratio = ATRP/avg50; streak = consecutive sessions with ATRP > avg50.
Forward returns are close-to-close from the pick-date close. MAE = (C_t - min(L[t+1..t+5]))/ATR_t.
Regime = SPY close above/below its 50-day SMA on the pick date.
NOTE: picks overlap in time (same ticker/regime days repeat), so effective sample is the distinct-date
count, not the event count.
"""
import argparse, json, os, sys, time, urllib.request
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# CACHE_DEFAULT — local Yahoo bar cache; under exports/ so it is gitignored and survives reruns.
CACHE_DEFAULT = os.path.join(ROOT, "exports", "atrp_yahoo_cache")
ATR_N = 14          # Wilder period
WARMUP = 42         # ATR values discarded
AVG_N = 50          # ATRP averaging window
HORIZONS = [1, 3, 5, 10]
MAE_WIN = 5
RATIO_EDGES = [("normal <1.0", 0, 1.0), ("mild 1.0-1.2", 1.0, 1.2), ("elevated 1.2-1.5", 1.2, 1.5), ("very >=1.5", 1.5, 1e9)]
STREAK_EDGES = [("0", 0, 0), ("1-5", 1, 5), ("6-20", 6, 20), ("21+", 21, 10**9)]

# ---------- pure functions ----------
def true_range(h, l, c):
    h, l, c = map(np.asarray, (h, l, c))
    pc = np.r_[np.nan, c[:-1]]
    return np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))  # idx0 -> h-l only (fmax ignores nan); dropped below

def atr_wilder(h, l, c, n=ATR_N):
    """Wilder ATR aligned to bars; NaN before index n. Seed = mean of TRs at idx 1..n."""
    tr = true_range(h, l, c)
    out = np.full(len(tr), np.nan)
    if len(tr) <= n:
        return out
    out[n] = tr[1:n + 1].mean()
    for i in range(n + 1, len(tr)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out

def atrp_series(h, l, c, n=ATR_N, warmup=WARMUP, avg_n=AVG_N):
    """DataFrame with atr, atrp, avg50, ratio, streak. First `warmup` ATR values are blanked."""
    atr = atr_wilder(h, l, c, n)
    valid = np.where(~np.isnan(atr))[0]
    atr_u = atr.copy()
    atr_u[valid[:warmup]] = np.nan
    atrp = pd.Series(atr_u / np.asarray(c, float) * 100)
    avg = atrp.rolling(avg_n, min_periods=avg_n).mean()
    ratio = atrp / avg
    above = (atrp > avg).fillna(False).to_numpy()
    streak = np.zeros(len(above), int)
    for i in range(len(above)):
        streak[i] = (streak[i - 1] + 1 if i else 1) if above[i] else 0
    return pd.DataFrame({"atr": atr_u, "atrp": atrp, "avg50": avg, "ratio": ratio, "streak": streak})

def forward_stats(c, l, atr, i, horizons=HORIZONS, mae_win=MAE_WIN):
    """Forward close-to-close % returns, MAE in ATR, stopped-at-1-ATR flag for bar index i."""
    r = {}
    for h in horizons:
        r[f"r{h}"] = (c[i + h] / c[i] - 1) * 100 if i + h < len(c) else np.nan
    if i + mae_win < len(c):
        mn = np.min(l[i + 1:i + mae_win + 1])
        r["mae"] = (c[i] - mn) / atr[i]
        r["stop"] = float(mn < c[i] - atr[i])
    else:
        r["mae"], r["stop"] = np.nan, np.nan
    return r

def bucketize(s, edges):
    out = pd.Series(index=s.index, dtype=object)
    for name, lo, hi in edges:
        out[(s >= lo) & (s < hi if hi > lo else s <= hi)] = name
    return out

# ---------- I/O ----------
def fetch_bars(sym, cache, allow_net=True):
    path = os.path.join(cache, sym.replace("/", "_") + ".json")
    if os.path.exists(path):
        raw = json.load(open(path))
    elif not allow_net:
        return None
    else:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            raw = json.load(urllib.request.urlopen(req, timeout=20))
        except Exception as e:
            raw = {"error": str(e)}
        json.dump(raw, open(path, "w"))
        time.sleep(0.2)
    try:
        res = raw["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        off = res["meta"].get("gmtoffset", 0)
        d = pd.to_datetime(pd.Series(res["timestamp"]) + off, unit="s").dt.strftime("%Y-%m-%d")
        df = pd.DataFrame({"date": d, "h": q["high"], "l": q["low"], "c": q["close"]}).dropna()
        return df.drop_duplicates("date", keep="last").reset_index(drop=True)
    except Exception:
        return None

def build_events(picks, cache, allow_net):
    ev = picks[["date", "ticker"]].drop_duplicates()
    spy = fetch_bars("SPY", cache, allow_net)
    spy["sma50"] = spy.c.rolling(50).mean()
    reg = dict(zip(spy.date, np.where(spy.c > spy.sma50, "SPY>50d", "SPY<50d")))
    reg = {d: (v if not np.isnan(s) else None) for (d, v), s in zip(reg.items(), spy.sma50)}
    rows, failed, tickers = [], [], sorted(ev.ticker.unique())
    for k, t in enumerate(tickers):
        b = fetch_bars(t.replace(".", "-"), cache, allow_net)
        if b is None or len(b) < 120:
            failed.append(t); continue
        s = atrp_series(b.h, b.l, b.c)
        c, l, atr = b.c.to_numpy(), b.l.to_numpy(), s.atr.to_numpy()
        idx = {d: i for i, d in enumerate(b.date)}
        for d in ev[ev.ticker == t].date:
            i = idx.get(d)
            if i is None or np.isnan(s.ratio[i]) or d not in reg or reg[d] is None:
                continue
            r = forward_stats(c, l, atr, i)
            r.update(date=d, ticker=t, ratio=s.ratio[i], streak=int(s.streak[i]), atrp=s.atrp[i], regime=reg[d])
            rows.append(r)
        if k % 200 == 0:
            print(f"  ...{k}/{len(tickers)} tickers", file=sys.stderr)
    df = pd.DataFrame(rows)
    for h in HORIZONS:  # same move in ATR units: fwd % / ATRP%
        df[f"a{h}"] = df[f"r{h}"] / df.atrp
    df["ratio_b"] = bucketize(df.ratio, RATIO_EDGES)
    df["streak_b"] = bucketize(df.streak, STREAK_EDGES)
    return df, failed, len(tickers)

def summarize(df, col, order, horizons=(5, 10)):
    rows = []
    groups = [("POOL (all picks)", df)] + [(n, df[df[col] == n]) for n in order]
    for name, g in groups:
        row = {"bucket": name, "n": len(g), "dates": g.date.nunique()}
        for h in horizons:
            r, a = g[f"r{h}"].dropna(), g[f"a{h}"].dropna()
            row.update({f"mean{h}%": r.mean(), f"med{h}%": r.median(), f"hit{h}%": (r > 0).mean() * 100,
                        f"meanATR{h}": a.mean(), f"medATR{h}": a.median()})
        row["stop1ATR%"] = g.stop.mean() * 100
        row["medMAE_ATR"] = g.mae.median()
        rows.append(row)
    return pd.DataFrame(rows)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=CACHE_DEFAULT)
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import picks_store
    picks = picks_store.load_history_df(os.path.join(ROOT, "data/picks/history"),
                                        usecols=["date", "ticker", "list_category"]).dropna(subset=["date", "ticker"])
    ndist = picks.drop_duplicates(["date", "ticker"]).shape[0]
    df, failed, ntick = build_events(picks, a.cache, not a.no_fetch)
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.float_format", lambda x: f"{x:.2f}")
    print(f"Pick dates {picks.date.min()}..{picks.date.max()}; unique (date,ticker) {ndist}; tickers {ntick}; "
          f"failed fetch {len(failed)}; usable events {len(df)}; distinct dates {df.date.nunique()}")
    print("regime dates:", df.groupby('regime').date.nunique().to_dict())
    for col, order, title in [("ratio_b", [e[0] for e in RATIO_EDGES], "BY ATRP/avg50 RATIO"),
                              ("streak_b", [e[0] for e in STREAK_EDGES], "BY ABOVE-AVERAGE STREAK")]:
        for rg, sub in [("ALL", df)] + [(r, df[df.regime == r]) for r in ["SPY>50d", "SPY<50d"]]:
            print(f"\n=== {title} | {rg} ===")
            print(summarize(sub, col, order).to_string(index=False))
    df.to_csv(os.path.join(a.cache, "events.csv"), index=False)
    print("\nfailed tickers:", failed[:50])

if __name__ == "__main__":
    main()
