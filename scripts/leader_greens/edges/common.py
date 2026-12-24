"""common.py — shared loader + honest-entry simulator for next/edges (2026-12-24). Every choice is OURS.

load_D(): lg_core panel frames (cached to cache_D.pkl). sim(T, J, PX): full R menu (fastsim.menu == lg_core.r_menu,
owner stop 0.1 ATR under the entry-day low, 50SMA-close exit main; 0.02 ATR slippage per side).
Honest entries only (never the hindsight E1 'U&R filled at the prior low'):
  close  = buy the signal-day close;
  urc    = first U&R of the prior-day low (low < prior low, close > prior low) within `look`, FILLED AT THE CLOSE;
  pdh    = first prior-day-high break within `look`, filled at max(open, prior high) (owner stop slightly optimistic:
           the day's low can print after the fill; the prior-day-low stop column is the clean read);
  e21    = first close back above the 21EMA within `look`, filled at the close.
"""

# Repo copy (2026-12-24, LEADER-EDGES): paths go through LG_ROOT (default /mnt/project-files/leader-greens, the study's
# folder); the repo's scripts/leader_greens (lg_core.py) and this folder are on sys.path, so the scripts run from a checkout
# once LG_ROOT holds the panel (panel/*.parquet) and the opt2 / opt3 / opt4 outputs. Outputs go to $LG_ROOT/next/edges.
import os as _os, sys as _sys  # noqa: E401,E402
LG_ROOT = _os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")
_sys.path[:0] = [_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."),
                 LG_ROOT + "/code"]

import sys, pickle
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, LG_ROOT + "/code")
sys.path.insert(0, LG_ROOT + "/next/edges")
import lg_core as g
import fastsim as fs
from numba import njit

HERE = Path(LG_ROOT + "/next/edges")
MAIN = "R_st_01atr_daylow_x_s50"


def load_D():
    p = Path("/tmp/edges_cache_D.pkl")  # scratch cache (project folder caps file size)
    if p.exists():
        return pickle.load(open(p, "rb"))
    D = g.base(g.load())
    keep = {k: D[k] for k in ("O", "H", "L", "C", "V", "A", "DV50", "liq", "RS", "s50", "s100", "s200", "e21", "hi252", "qqq", "spy")}
    pickle.dump(keep, open(p, "wb"), protocol=4)
    return keep


_ARR = {}


def arrays(D):
    if not _ARR:
        for k in ("H", "L", "C", "O", "A", "e21", "s50"):
            _ARR[k] = np.ascontiguousarray(D[k].to_numpy(float).T)
    return _ARR


@njit(cache=True)
def _find(T, J, Ht, Lt, Ct, Ot, E21t, look):
    ne = len(T)
    K = np.full((ne, 4), -1, dtype=np.int64)
    P = np.full((ne, 4), np.nan)
    for e in range(ne):
        t = T[e]; j = J[e]
        H, L, C, O, E21 = Ht[j], Lt[j], Ct[j], Ot[j], E21t[j]
        n = len(C)
        if np.isfinite(C[t]):
            K[e, 0] = t; P[e, 0] = C[t]
        for k in range(t + 1, min(n, t + look + 1)):
            if K[e, 1] < 0 and L[k] < L[k - 1] and C[k] > L[k - 1]:
                K[e, 1] = k; P[e, 1] = C[k]
            if K[e, 2] < 0 and H[k] > H[k - 1]:
                K[e, 2] = k; P[e, 2] = max(O[k], H[k - 1])
            if K[e, 3] < 0 and C[k] > E21[k] and C[k - 1] <= E21[k - 1]:
                K[e, 3] = k; P[e, 3] = C[k]
    return K, P


ENTRIES = ["close", "urc", "pdh", "e21"]


def entries_R(D, T, J, look=20, cols=None):
    """For events (session row T, ticker col J) -> DataFrame with, per entry, bar + R columns (prefix '<entry>_')."""
    a = arrays(D)
    T = np.asarray(T, np.int64); J = np.asarray(J, np.int64)
    K, P = _find(T, J, a["H"], a["L"], a["C"], a["O"], a["e21"], look)
    names = fs.col_names()
    out = {}
    for x, en in enumerate(ENTRIES):
        ok = K[:, x] >= 0
        M = np.full((len(T), len(names)), np.nan, np.float32)
        if ok.any():
            M[ok] = fs.menu(K[ok, x], J[ok], P[ok, x], a["H"], a["L"], a["C"], a["O"], a["A"], a["e21"], a["s50"], g.MAX_HOLD)
        out[f"{en}_bar"] = K[:, x]
        for c, nm in enumerate(names):
            if cols is None or nm in cols:
                out[f"{en}_{nm}"] = M[:, c]
    return pd.DataFrame(out)


def ev(r):
    """EV notes (ours): n, mean, median, win, avg win, avg loss, 5R+/10R+ share, max, PF, drop-top-1/3 means."""
    r = np.asarray(r, float); r = r[np.isfinite(r)]
    if len(r) == 0:
        return dict(n=0)
    w = r[r > 0]; l = r[r <= 0]; s = np.sort(r)
    return dict(n=int(len(r)), mean=round(r.mean(), 3), median=round(float(np.median(r)), 2), win=round((r > 0).mean() * 100, 1),
                avg_win=round(w.mean(), 2) if len(w) else np.nan, avg_loss=round(l.mean(), 2) if len(l) else np.nan,
                r5=round((r >= 5).mean() * 100, 1), r10=round((r >= 10).mean() * 100, 1), max=round(r.max(), 1),
                pf=round(w.sum() / -l.sum(), 2) if l.sum() < 0 else np.nan,
                drop1=round(s[:-1].mean(), 3) if len(s) > 1 else np.nan, drop3=round(s[:-3].mean(), 3) if len(s) > 3 else np.nan)


def dedup(df, bar_col, tick_col="j"):
    """one trade per (ticker, entry bar) (ours)."""
    d = df[df[bar_col] >= 0]
    return d.drop_duplicates([tick_col, bar_col])
