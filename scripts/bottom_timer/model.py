"""Stress-then-ease bottom timer + labels + scoring. Shared by tune.py and report.py."""
import numpy as np, pandas as pd
from features import load, build, standardize, STRESS

FEATS = list(STRESS)
P_NAMES = ["theta", "L", "delta", "rho", "kappa", "C"]
BOUNDS = {"theta": (0.3, 3.5), "L": (3, 40), "delta": (0.05, 2.5), "rho": (0.0, 0.04), "kappa": (-0.2, 0.5), "C": (3, 40)}  # run s8 used theta (-0.5,3.5), rho (0,0.08), C (3,60)


def get_data():
    C, Lo, H = load()
    f = build(C, Lo, H)
    Z = standardize(f)
    return C, Lo, H, f, Z


def label_bottoms(close, dd_min=0.08, half=30, merge=20):
    """Hindsight 'true' bottoms: lowest close within +-half bars and >= dd_min below the prior 252d high."""
    c = close.values; n = len(c); out = []
    hi252 = close.rolling(252, min_periods=60).max().values
    for t in range(n):
        lo, hi = max(0, t - half), min(n, t + half + 1)
        if c[t] == c[lo:hi].min() and 1 - c[t] / hi252[t] >= dd_min:
            if out and t - out[-1] < merge:
                if c[t] < c[out[-1]]: out[-1] = t
            else:
                out.append(t)
    return np.array(out, dtype=int)


def label_tops(close, fwd_dd=0.07, half=30, merge=20):
    """Hindsight tops: highest close within +-half bars, followed by a >= fwd_dd decline within 60 bars."""
    c = close.values; n = len(c); out = []
    for t in range(n):
        lo, hi = max(0, t - half), min(n, t + half + 1)
        if c[t] == c[lo:hi].max() and t + 5 < n and c[t + 1:min(n, t + 61)].min() / c[t] - 1 <= -fwd_dd:
            if out and t - out[-1] < merge:
                if c[t] > c[out[-1]]: out[-1] = t
            else:
                out.append(t)
    return np.array(out, dtype=int)


def signals(S, close, vts, p):
    """Fire when composite stress S peaked >= theta within L bars and has since eased by delta,
    with price >= rho above its 5-day low close and VIX/VIX3M-1 <= kappa; cooldown C bars."""
    L = int(round(p["L"])); Cd = int(round(p["C"]))
    s = pd.Series(S)
    pk = s.rolling(L, min_periods=1).max().values
    armed = pk >= p["theta"]
    eased = S <= pk - p["delta"]
    c = close
    lo5 = pd.Series(c).rolling(5, min_periods=1).min().values
    turn = c >= lo5 * (1 + p["rho"])
    ts_ok = np.nan_to_num(vts, nan=-1.0) <= p["kappa"]
    cond = armed & eased & turn & ts_ok
    out = []; last = -10 ** 9
    for t in np.flatnonzero(cond):
        if t - last >= Cd and not (t > 0 and cond[t - 1]):
            out.append(t); last = t
    return np.array(out, dtype=int)


def score_truth(sig, bottoms, close, lows, mask, pre=5, post=12, ret_win=20):
    """F1 of (recall of true bottoms, precision of signals) inside mask."""
    n = len(close)
    B = bottoms[mask[bottoms]]; Sg = sig[mask[sig]]
    if len(Sg) == 0 or len(B) == 0: return 0.0, {}
    hit = np.array([np.any((Sg >= b - pre) & (Sg <= b + post)) for b in B])
    good = []
    for s in Sg:
        near = np.any((s >= B - pre) & (s <= B + 15)) if len(B) else False
        e = min(n - 1, s + ret_win)
        fr = close[e] / close[s] - 1
        mdd = lows[s + 1:e + 1].min() / close[s] - 1 if e > s else 0
        good.append(near or (fr > 0.02 and mdd > -0.03))
    R = hit.mean(); P = np.mean(good)
    F = 0 if R + P == 0 else 2 * P * R / (P + R)
    return F, {"recall": R, "precision": P, "n_sig": len(Sg), "n_bot": len(B), "hits": int(hit.sum())}


def score_match(sig, ref, mask, tol=4):
    """F1 of matching reference marker indices (e.g. Omega) within +-tol bars, inside mask."""
    R_ = ref[mask[ref]]; Sg = sig[mask[sig]]
    if len(R_) == 0 or len(Sg) == 0: return 0.0, {}
    rec = np.mean([np.any(np.abs(Sg - r) <= tol) for r in R_])
    prec = np.mean([np.any(np.abs(R_ - s) <= tol) for s in Sg])
    F = 0 if rec + prec == 0 else 2 * rec * prec / (rec + prec)
    return F, {"recall": rec, "precision": prec, "n_sig": len(Sg), "n_ref": len(R_)}


def fwd_table(sig, close, lows, idx, horizons=(5, 20, 60)):
    rows = []
    n = len(close)
    for s in sig:
        r = {"date": idx[s].date(), "close": round(float(close[s]), 2)}
        for h in horizons:
            r[f"fwd{h}"] = close[s + h] / close[s] - 1 if s + h < n else np.nan
        e = min(n - 1, s + 20)
        r["mae20"] = lows[s + 1:e + 1].min() / close[s] - 1 if e > s else np.nan
        rows.append(r)
    return pd.DataFrame(rows)
