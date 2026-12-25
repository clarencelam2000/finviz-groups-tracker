"""fastsim.py — numba port of lg_core.r_menu / sim2 (same rules, same column names), for 100k+ trades (opt2, 2026-12-24).

Arrays are ticker-major (m tickers x n sessions, C-contiguous). Validated against lg_core.r_menu in build_opt2.py (--check).
Stops (codes): 0 st_01atr_daylow (owner), 1 st_prior_low (owner ask), 2 st_daylow, 3 st_swing10, 4 st_7pct, 5 st_8pct,
6 st_1atr, 7 st_15atr, 8 st_2atr. Exits: 0 x_e21, 1 x_s50, 2 x_tr3 (3-ATR chandelier on closes), 3 x_t60.
Slippage 0.02 ATR per side (lg_core.SLIP_ATR).
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/chart/fastsim.py ...`; data is
read from and written to $LG_ROOT/next/chart/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch files
under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order and
inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import numpy as np
from numba import njit

STOP_NAMES = ["st_01atr_daylow", "st_prior_low", "st_daylow", "st_swing10", "st_7pct", "st_8pct", "st_1atr", "st_15atr",
              "st_2atr"]
EXIT_NAMES = ["x_e21", "x_s50", "x_tr3", "x_t60"]
EXTRA_STOPS = [0, 3, 6]  # be1 / ts10 variants (as lg_core.r_menu)
SLIP = 0.02
BUF = 0.1


def col_names():
    cols = [f"R_{s}_{x}" for s in STOP_NAMES for x in EXIT_NAMES]
    for s in EXTRA_STOPS:
        cols += [f"R_{STOP_NAMES[s]}_x_s50_be1", f"R_{STOP_NAMES[s]}_x_s50_ts10", f"R_{STOP_NAMES[s]}_x_e21_be1"]
    return cols + ["hold_main", "why_main", "stop_atr_main"]


@njit(cache=True)
def _stop(code, i, entry, H, L, A):
    a = A[i]
    if code == 0:
        return L[i] - BUF * a
    if code == 1:
        return L[i - 1] if L[i - 1] < entry else np.nan
    if code == 2:
        return L[i]
    if code == 3:
        lo = L[i]
        for k in range(max(0, i - 9), i + 1):
            if L[k] < lo:
                lo = L[k]
        return lo - BUF * a
    if code == 4:
        return entry * 0.93
    if code == 5:
        return entry * 0.92
    if code == 6:
        return entry - a
    if code == 7:
        return entry - 1.5 * a
    return entry - 2 * a


@njit(cache=True)
def _sim(i, entry, stop, H, L, C, O, A, ma, use_ma, trail, be, ts_n, max_hold):
    """returns (R, held, reason) reason: 0 stop 1 ma 2 trail 3 time 4 open 5 maxhold 9 bad"""
    a0 = A[i]
    if not (np.isfinite(a0) and np.isfinite(entry) and np.isfinite(stop)):
        return np.nan, 0, 9
    cost = 2 * SLIP * a0
    risk = entry - stop + cost
    if risk <= 0 or stop >= entry:
        return np.nan, 0, 9
    n = len(C)
    hc = C[i]
    st = stop
    last = min(n - 1, i + max_hold)
    for k in range(i + 1, last + 1):
        if not np.isfinite(C[k]):
            continue
        if L[k] <= st:
            px = min(st, O[k])
            return (px - entry - cost) / risk, k - i, 0
        if be > 0 and H[k] >= entry + be * risk:
            st = max(st, entry)
        if C[k] > hc:
            hc = C[k]
        if use_ma and np.isfinite(ma[k]) and C[k] < ma[k]:
            return (C[k] - entry - cost) / risk, k - i, 1
        if trail > 0 and np.isfinite(A[k]) and C[k] < hc - trail * A[k]:
            return (C[k] - entry - cost) / risk, k - i, 2
        if ts_n > 0 and k - i == ts_n and C[k] < entry:
            return (C[k] - entry - cost) / risk, k - i, 3
    # last finite close
    k = last
    while k > i and not np.isfinite(C[k]):
        k -= 1
    why = 4 if (last == n - 1 and last - i < max_hold) else 5
    return (C[k] - entry - cost) / risk, k - i, why


@njit(cache=True)
def menu(T, J, PX, Ht, Lt, Ct, Ot, At, E21t, S50t, max_hold):
    ne = len(T)
    ncol = 36 + 9 + 3
    out = np.full((ne, ncol), np.nan, dtype=np.float32)
    for e in range(ne):
        i = T[e]
        if i < 1:
            continue
        j = J[e]
        entry = PX[e]
        if not np.isfinite(entry):
            continue
        H, L, C, O, A, e21, s50 = Ht[j], Lt[j], Ct[j], Ot[j], At[j], E21t[j], S50t[j]
        c = 0
        for s in range(9):
            sp = _stop(s, i, entry, H, L, A)
            for x in range(4):
                if x == 0:
                    r, h, w = _sim(i, entry, sp, H, L, C, O, A, e21, True, 0.0, 0.0, 0, max_hold)
                elif x == 1:
                    r, h, w = _sim(i, entry, sp, H, L, C, O, A, s50, True, 0.0, 0.0, 0, max_hold)
                    if s == 0:
                        out[e, 45] = h
                        out[e, 46] = w
                elif x == 2:
                    r, h, w = _sim(i, entry, sp, H, L, C, O, A, s50, False, 3.0, 0.0, 0, max_hold)
                else:
                    r, h, w = _sim(i, entry, sp, H, L, C, O, A, s50, False, 0.0, 0.0, 0, 60)
                out[e, c] = r
                c += 1
        for s in (0, 3, 6):
            sp = _stop(s, i, entry, H, L, A)
            out[e, c] = _sim(i, entry, sp, H, L, C, O, A, s50, True, 0.0, 1.0, 0, max_hold)[0]
            out[e, c + 1] = _sim(i, entry, sp, H, L, C, O, A, s50, True, 0.0, 0.0, 10, max_hold)[0]
            out[e, c + 2] = _sim(i, entry, sp, H, L, C, O, A, e21, True, 0.0, 1.0, 0, max_hold)[0]
            c += 3
        sp0 = _stop(0, i, entry, H, L, A)
        out[e, 47] = (entry - sp0) / A[i] if A[i] > 0 else np.nan
    return out


@njit(cache=True)
def find_entries(T, J, Ht, Lt, Ct, Ot, E21t, RSt, look, wait_look):
    """Per event (t, j): first entries within `look` sessions after t.
    E1 U&R of the prior-day low (low < prior low, close > prior low; fill at the prior low).
    E2 first close above the 21EMA after a close at/below it (fill at the close).
    E3 prior-day-high break (high > prior high; fill at max(open, prior high)).
    E4 wait: close of the first session with RS >= 90 within wait_look after t.
    E5 wait + U&R: first E1-type entry within `look` after that RS >= 90 day.
    Returns bars (int, -1 none) and fill prices, shape (ne, 6) with column 0 = E0 (close at t)."""
    ne = len(T)
    K = np.full((ne, 6), -1, dtype=np.int64)
    P = np.full((ne, 6), np.nan)
    for e in range(ne):
        t = T[e]
        j = J[e]
        H, L, C, O, E21, RS = Ht[j], Lt[j], Ct[j], Ot[j], E21t[j], RSt[j]
        n = len(C)
        K[e, 0] = t
        P[e, 0] = C[t]
        for k in range(t + 1, min(n, t + look + 1)):
            if K[e, 1] < 0 and L[k] < L[k - 1] and C[k] > L[k - 1]:
                K[e, 1] = k
                P[e, 1] = L[k - 1]
            if K[e, 2] < 0 and C[k] > E21[k] and C[k - 1] <= E21[k - 1]:
                K[e, 2] = k
                P[e, 2] = C[k]
            if K[e, 3] < 0 and H[k] > H[k - 1]:
                K[e, 3] = k
                P[e, 3] = max(O[k], H[k - 1])
        f = -1
        for k in range(t + 1, min(n, t + wait_look + 1)):
            if RS[k] >= 90:
                f = k
                break
        if f > 0:
            K[e, 4] = f
            P[e, 4] = C[f]
            for k in range(f + 1, min(n, f + look + 1)):
                if L[k] < L[k - 1] and C[k] > L[k - 1]:
                    K[e, 5] = k
                    P[e, 5] = L[k - 1]
                    break
    return K, P
