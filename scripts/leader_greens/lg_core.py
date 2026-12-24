"""lg_core.py — shared core for the leader-greens studies (long-only flip of leader-tops), 2026-12-24.

Everything is OUR choice unless marked "owner". Look-ahead rule: a feature for an event on session t uses rows <= t
(the decision is taken at t's close; entries fill at t's close + slippage, or later). Outcomes use rows > t.

Data: /mnt/project-files/leader-greens/panel/*.parquet = 10y daily Yahoo bars (split-adjusted o/h/l/c/v) for today's
~2,308 radar names (2016-12-19 .. 2026-12-18). SURVIVORSHIP: today's members only (names that died are missing).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PANEL = Path("/mnt/project-files/leader-greens/panel")
REPO = Path("/home/claude/finviz-groups-tracker")
sys.path.insert(0, str(REPO / "scripts"))

# ---- constants (ours) -------------------------------------------------------------------------
LIQ_DV = 20e6          # 50-day average dollar volume floor for "liquid"
LIQ_PRICE = 5.0        # price floor
RS_LEADER = 90         # "top RS leader" = app RS rating >= 90 (app rs_rating, 63/126/189/252 weights 2/1/1/1)
SLIP_ATR = 0.02        # slippage per side, in ATR (repo standard SLIPPAGE_ATR)
STOP_BUF_ATR = 0.1     # owner's U&R stop: 0.1 ATR under the day's low (owner rule, daily briefs 2026-12-07)
MAX_HOLD = 250


def load(min_date=None):
    F = {k: pd.read_parquet(PANEL / f"{k}.parquet") for k in "ohlcv"}
    idx = F["c"].index
    cols = F["c"].columns
    F = {k: v.reindex(index=idx, columns=cols) for k, v in F.items()}
    # drop sessions with thin coverage (holidays/partial rows)
    cov = F["c"].notna().sum(axis=1) / F["c"].notna().sum(axis=1).rolling(20, min_periods=1).median()
    keep = cov > 0.8
    F = {k: v[keep] for k, v in F.items()}
    C = F["c"].ffill(limit=5)
    O, H, L = (F[k].fillna(C) for k in "ohl")
    V = F["v"].fillna(0)
    return dict(O=O, H=H, L=L, C=C, V=V)


def sma(x, n):
    return x.rolling(n, min_periods=n).mean()


def ema(x, n):
    return x.ewm(span=n, adjust=False, min_periods=n).mean()


def atr(H, L, C, n=14):
    pc = C.shift(1)
    tr = np.maximum(H - L, np.maximum((H - pc).abs(), (L - pc).abs()))
    tr = pd.DataFrame(np.asarray(tr), index=C.index, columns=C.columns)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean(), tr


def rs_rating(C):
    from theme_radar import rs_rating as _r
    return _r(C)


def base(D):
    """Adds standard frames to D in place and returns it."""
    C, H, L, V = D["C"], D["H"], D["L"], D["V"]
    D["A"], D["TR"] = atr(H, L, C)
    D["DV50"] = sma(C * V, 50)
    D["liq"] = (D["DV50"] >= LIQ_DV) & (C >= LIQ_PRICE)
    D["RS"] = rs_rating(C)
    for n in (10, 20, 50, 100, 150, 200):
        D[f"s{n}"] = sma(C, n)
    for n in (9, 10, 21, 50):
        D[f"e{n}"] = ema(C, n)
    D["hi252"] = C.rolling(252, min_periods=200).max()
    D["lo252"] = C.rolling(252, min_periods=200).min()
    D["qqq"] = C["QQQ"]
    D["spy"] = C["SPY"]
    return D


def industries():
    j = json.load(open(PANEL / "industry_members.json"))["industries"]
    t2i = {}
    for g, ms in j.items():
        for m in ms:
            t2i.setdefault(m, g)
    return j, t2i


# ---- trade simulator -------------------------------------------------------------------------
def sim_trade(i, entry, stop, H, L, C, O, exit_ma=None, trail_atr=None, A=None, max_hold=MAX_HOLD, time_exit=None):
    """One long trade in one ticker (1-D numpy arrays). Enter at `entry` on bar i (filled at bar i), stop below.
    Exit: stop (fill at min(stop, open) if gapped), or close below exit_ma[k] (fill at that close), or chandelier
    trail (highest close - trail_atr*ATR), or time_exit bars. Returns (R, bars_held, reason, mfe_atr, mae_atr)."""
    a0 = A[i] if A is not None else np.nan
    risk = entry - stop + 2 * SLIP_ATR * a0 if A is not None else entry - stop
    if not np.isfinite(risk) or risk <= 0:
        return np.nan, 0, "bad", np.nan, np.nan
    n = len(C)
    hc = C[i]
    mfe = 0.0
    mae = 0.0
    last = min(n - 1, i + max_hold)
    for k in range(i + 1, last + 1):
        if L[k] <= stop:
            px = min(stop, O[k])
            return (px - entry - 2 * SLIP_ATR * a0) / risk, k - i, "stop", mfe, mae
        mfe = max(mfe, (H[k] - entry) / a0)
        mae = min(mae, (L[k] - entry) / a0)
        hc = max(hc, C[k])
        if exit_ma is not None and np.isfinite(exit_ma[k]) and C[k] < exit_ma[k]:
            return (C[k] - entry - 2 * SLIP_ATR * a0) / risk, k - i, "ma", mfe, mae
        if trail_atr is not None and np.isfinite(A[k]) and C[k] < hc - trail_atr * A[k]:
            return (C[k] - entry - 2 * SLIP_ATR * a0) / risk, k - i, "trail", mfe, mae
        if time_exit is not None and k - i >= time_exit:
            return (C[k] - entry - 2 * SLIP_ATR * a0) / risk, k - i, "time", mfe, mae
    if last == n - 1 and last - i < max_hold:
        return (C[last] - entry - 2 * SLIP_ATR * a0) / risk, last - i, "open", mfe, mae
    return (C[last] - entry - 2 * SLIP_ATR * a0) / risk, last - i, "maxhold", mfe, mae


# ---- metric helpers -------------------------------------------------------------------------
def dist(r):
    r = np.asarray(r, float)
    r = r[np.isfinite(r)]
    if len(r) == 0:
        return dict(n=0)
    w = r[r > 0]
    lo = r[r <= 0]
    return dict(n=len(r), mean=r.mean(), median=np.median(r), win=(r > 0).mean(), avg_win=w.mean() if len(w) else np.nan,
                avg_loss=lo.mean() if len(lo) else np.nan, p10=np.percentile(r, 10), p90=np.percentile(r, 90),
                min=r.min(), max=r.max(), skew=pd.Series(r).skew(), share_5r=(r >= 5).mean(), share_10r=(r >= 10).mean(),
                pf=w.sum() / abs(lo.sum()) if lo.sum() != 0 else np.nan)


def auc(y, s):
    """Mann-Whitney AUC of score s for binary y (nan-safe)."""
    y = np.asarray(y, float)
    s = np.asarray(s, float)
    m = np.isfinite(y) & np.isfinite(s)
    y, s = y[m], s[m]
    p = (y == 1).sum()
    q = (y == 0).sum()
    if p < 5 or q < 5:
        return np.nan
    rk = pd.Series(s).rank().to_numpy()
    return (rk[y == 1].sum() - p * (p + 1) / 2) / (p * q)


def lift_top(y, s, frac=0.1):
    y = np.asarray(y, float)
    s = np.asarray(s, float)
    m = np.isfinite(y) & np.isfinite(s)
    y, s = y[m], s[m]
    if len(y) < 50:
        return np.nan
    k = max(1, int(len(y) * frac))
    top = np.argsort(-s)[:k]
    return y[top].mean() / max(y.mean(), 1e-9)


def sim2(i, entry, stop, H, L, C, O, A, exit_ma=None, trail_atr=None, be_at_r=None, time_stop=None, max_hold=MAX_HOLD):
    """sim_trade plus: be_at_r = move stop to entry once the high reaches entry + be_at_r*risk;
    time_stop = (n, min_r): exit at the close of bar i+n if the close is still below entry + min_r*risk."""
    a0 = A[i]
    if not (np.isfinite(a0) and np.isfinite(entry) and np.isfinite(stop)):
        return np.nan, 0, "bad"
    risk = entry - stop + 2 * SLIP_ATR * a0
    if risk <= 0 or stop >= entry:
        return np.nan, 0, "bad"
    n = len(C)
    hc = C[i]
    st = stop
    last = min(n - 1, i + max_hold)
    cost = 2 * SLIP_ATR * a0
    for k in range(i + 1, last + 1):
        if L[k] <= st:
            px = min(st, O[k])
            return (px - entry - cost) / risk, k - i, "stop"
        if be_at_r is not None and H[k] >= entry + be_at_r * risk:
            st = max(st, entry)
        hc = max(hc, C[k])
        if exit_ma is not None and np.isfinite(exit_ma[k]) and C[k] < exit_ma[k]:
            return (C[k] - entry - cost) / risk, k - i, "ma"
        if trail_atr is not None and np.isfinite(A[k]) and C[k] < hc - trail_atr * A[k]:
            return (C[k] - entry - cost) / risk, k - i, "trail"
        if time_stop is not None and k - i == time_stop[0] and C[k] < entry + time_stop[1] * risk:
            return (C[k] - entry - cost) / risk, k - i, "time"
    return (C[last] - entry - cost) / risk, last - i, ("open" if last == n - 1 and last - i < max_hold else "maxhold")


# Stop menu. "owner" = his rule or his ask; the rest are ours (common stops, coordinator list 2026-12-24).
STOPS = {
    "st_01atr_daylow": "owner: 0.1 ATR under the entry day's low",
    "st_prior_low": "owner ask 2026-12-24: the prior day's low",
    "st_daylow": "ours: the entry day's low, no buffer",
    "st_swing10": "ours: lowest low of the last 10 sessions minus 0.1 ATR (swing / pullback low)",
    "st_7pct": "ours (O'Neil style): 7% under entry",
    "st_8pct": "ours (O'Neil style): 8% under entry",
    "st_1atr": "ours: 1 ATR under entry",
    "st_15atr": "ours: 1.5 ATR under entry",
    "st_2atr": "ours: 2 ATR under entry",
}
EXITS = {
    "x_e21": "close below the 21EMA",
    "x_s50": "close below the 50SMA",
    "x_tr3": "chandelier: close 3 ATR under the highest close since entry",
    "x_t60": "time: the 60th session's close",
}


def stop_price(name, i, entry, H, L, A):
    a = A[i]
    if name == "st_01atr_daylow":
        return L[i] - STOP_BUF_ATR * a
    if name == "st_prior_low":
        return L[i - 1] if L[i - 1] < entry else np.nan
    if name == "st_daylow":
        return L[i]
    if name == "st_swing10":
        return np.nanmin(L[max(0, i - 9): i + 1]) - STOP_BUF_ATR * a
    if name == "st_7pct":
        return entry * 0.93
    if name == "st_8pct":
        return entry * 0.92
    if name == "st_1atr":
        return entry - a
    if name == "st_15atr":
        return entry - 1.5 * a
    if name == "st_2atr":
        return entry - 2 * a
    raise KeyError(name)


def r_menu(i, entry, H, L, C, O, A, e21, s50, max_hold=MAX_HOLD):
    """Dict of R for every stop x exit, plus breakeven-after-1R and time-stop variants on the owner stop."""
    out = {}
    for s in STOPS:
        sp = stop_price(s, i, entry, H, L, A)
        for x in EXITS:
            kw = dict(exit_ma=e21 if x == "x_e21" else (s50 if x == "x_s50" else None),
                      trail_atr=3.0 if x == "x_tr3" else None, max_hold=60 if x == "x_t60" else max_hold)
            r, held, why = sim2(i, entry, sp, H, L, C, O, A, **kw)
            out[f"R_{s}_{x}"] = r
            if s == "st_01atr_daylow" and x == "x_s50":
                out["hold_main"], out["why_main"] = held, why
        if s in ("st_01atr_daylow", "st_swing10", "st_1atr"):
            out[f"R_{s}_x_s50_be1"] = sim2(i, entry, sp, H, L, C, O, A, exit_ma=s50, be_at_r=1.0, max_hold=max_hold)[0]
            out[f"R_{s}_x_s50_ts10"] = sim2(i, entry, sp, H, L, C, O, A, exit_ma=s50, time_stop=(10, 0.0), max_hold=max_hold)[0]
            out[f"R_{s}_x_e21_be1"] = sim2(i, entry, sp, H, L, C, O, A, exit_ma=e21, be_at_r=1.0, max_hold=max_hold)[0]
        if s == "st_01atr_daylow":
            out["stop_atr_main"] = (entry - sp) / A[i]
    return out
