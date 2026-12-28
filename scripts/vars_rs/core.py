"""core.py: shared arrays for the volatility-adjusted RS (VARS) study, 2026-12-25. Every definition is OURS unless marked.

Panel: the dated $1B+ universe of the early-leaders study (scripts/early_leaders_hold/build_wide_panel.py + signals.py wide), 2001 to
2026-12-24. A name counts on a date only if it was worth $1B+, traded $20M+ a day and printed $5+ THAT day (`liq`).
Prices for VARS, RS and the entries are split-adjusted (what the chart shows); forward returns add dividends (TR).
Look-ahead: row t of every feature uses rows <= t. A list read at the close of t-1 is traded on day t.
Env: EL (panel folder, default /tmp/el), VOUT (results, default /mnt/project-files/vars)."""
import os
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit, prange

warnings.simplefilter("ignore")
EL = Path(os.environ.get("EL", "/tmp/el"))
VOUT = Path(os.environ.get("VOUT", "/mnt/project-files/vars"))
WK = EL / "vars"
WK.mkdir(parents=True, exist_ok=True)
VOUT.mkdir(parents=True, exist_ok=True)
SLIP = 0.02       # ATR a side, as every study in this repo
BUF = 0.1         # OWNER: U&R stop 0.1 ATR under the day's low
START = "2003-01-02"
ERAS = {"03-12": (2003, 2012), "13-17": (2013, 2017), "18-21": (2018, 2021), "22-26": (2022, 2026)}

M = pd.read_pickle(EL / "sigmeta_wide.pkl")
dates, names = pd.DatetimeIndex(M["dates"]), list(M["names"])
codes, labels = np.asarray(M["codes"]), list(M["labels"])
T, N = len(dates), len(names)
yrs = dates.year.to_numpy()
t0 = dates.searchsorted(pd.Timestamp(START))
IX = {n: i for i, n in enumerate(names)}


def raw(k):
    return np.load(EL / f"wide_{k}.npy", mmap_mode="r")


def feat(k):
    return np.load(EL / f"feat_wide/{k}.npy", mmap_mode="r")


def w(k):
    return np.load(WK / f"{k}.npy", mmap_mode="r")


def roll(X, n, fn="mean", minp=None):
    return getattr(pd.DataFrame(X).rolling(n, min_periods=minp or n), fn)().to_numpy(np.float32)


def close():
    """split-adjusted close, holes up to 5 sessions filled (as signals.py)"""
    return pd.DataFrame(np.asarray(raw("C"))).ffill(limit=5).to_numpy(np.float32)


@njit(cache=True, parallel=True)
def pct_rank(S, ok):
    """per row: rank among ok names, 0-1 (average rank for ties). Names not ok are NaN."""
    t, n = S.shape
    out = np.full((t, n), np.nan, np.float32)
    for i in prange(t):
        idx = np.empty(n, np.int64)
        m = 0
        for j in range(n):
            if ok[i, j] and np.isfinite(S[i, j]):
                idx[m] = j
                m += 1
        if m < 20:
            continue
        idx = idx[:m]
        v = np.empty(m, np.float32)
        for a in range(m):
            v[a] = S[i, idx[a]]
        o = np.argsort(v)
        a = 0
        while a < m:
            b = a
            while b + 1 < m and v[o[b + 1]] == v[o[a]]:
                b += 1
            r = (a + b) / 2 + 0.5
            for k in range(a, b + 1):
                out[i, idx[o[k]]] = r / m
            a = b + 1
    return out


def tab(d, r=2):
    print((d if isinstance(d, pd.DataFrame) else pd.DataFrame(d)).round(r).to_string(), flush=True)
