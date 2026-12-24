"""fastsim.py — vectorized copy of lg_core.sim2 / r_menu (same rules, same slippage), for ~10^5 trades. Ours.
validate() compares it with lg_core.r_menu on random trades (run: python3 -I fastsim.py)."""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
import numpy as np

import lg_core as g

SL = g.SLIP_ATR


def _first(mask):
    w = np.flatnonzero(mask)
    return w[0] if len(w) else 10 ** 9


def sim_fast(i, entry, stop, W, exit_kind=None, be=None, time_stop=None, max_hold=g.MAX_HOLD):
    """W: dict of forward slices from i+1 (L,H,C,O,A,ma21,ma50) plus C_i, n_rem (bars after i)."""
    a0 = W["a0"]
    if not (np.isfinite(a0) and np.isfinite(entry) and np.isfinite(stop)):
        return np.nan, 0, "bad"
    risk = entry - stop + 2 * SL * a0
    if risk <= 0 or stop >= entry:
        return np.nan, 0, "bad"
    cost = 2 * SL * a0
    m = min(max_hold, W["n_rem"])
    if m <= 0:
        return np.nan, 0, "bad"
    L, H, C, O, A = (W[k][:m] for k in "LHCOA")
    ks_mask = L <= stop
    if be is not None:
        kb = _first(H >= entry + be * risk)
        st2 = max(stop, entry)
        idx = np.arange(m)
        ks_mask = ks_mask | ((idx > kb) & (L <= st2))
    else:
        kb = 10 ** 9
    ks = _first(ks_mask)
    kx = 10 ** 9
    if exit_kind == "e21":
        ma = W["e21"][:m]
        kx = _first(np.isfinite(ma) & (C < ma))
    elif exit_kind == "s50":
        ma = W["s50"][:m]
        kx = _first(np.isfinite(ma) & (C < ma))
    elif exit_kind == "tr3":
        hc = np.maximum.accumulate(np.r_[W["Ci"], C])[1:]
        kx = _first(np.isfinite(A) & (C < hc - 3.0 * A))
    if time_stop is not None:
        n_, mr = time_stop
        if n_ - 1 < m and C[n_ - 1] < entry + mr * risk:
            kx = min(kx, n_ - 1)
    if ks <= kx and ks < m:
        st = stop if ks <= kb else max(stop, entry)
        px = min(st, O[ks])
        return (px - entry - cost) / risk, ks + 1, "stop"
    if kx < m:
        return (C[kx] - entry - cost) / risk, kx + 1, "exit"
    why = "open" if m == W["n_rem"] and m < max_hold else "maxhold"
    return (C[m - 1] - entry - cost) / risk, m, why


def window(i, H, L, C, O, A, e21, s50, max_hold=g.MAX_HOLD):
    n = len(C)
    e = min(n, i + 1 + max_hold)
    return dict(L=L[i + 1:e], H=H[i + 1:e], C=C[i + 1:e], O=O[i + 1:e], A=A[i + 1:e], e21=e21[i + 1:e], s50=s50[i + 1:e],
                a0=A[i], Ci=C[i], n_rem=n - 1 - i)


EXK = {"x_e21": ("e21", None), "x_s50": ("s50", None), "x_tr3": ("tr3", None), "x_t60": (None, 60)}


def r_menu_fast(i, entry, H, L, C, O, A, e21, s50, stops=None):
    W = window(i, H, L, C, O, A, e21, s50)
    out = {}
    for s in (stops or g.STOPS):
        sp = g.stop_price(s, i, entry, H, L, A)
        for x, (kind, mh) in EXK.items():
            r, held, why = sim_fast(i, entry, sp, W, exit_kind=kind, max_hold=mh or g.MAX_HOLD)
            out[f"R_{s}_{x}"] = r
            if s == "st_01atr_daylow" and x == "x_s50":
                out["hold_main"], out["why_main"] = held, why
        if s in ("st_01atr_daylow", "st_swing10", "st_1atr"):
            out[f"R_{s}_x_s50_be1"] = sim_fast(i, entry, sp, W, "s50", be=1.0)[0]
            out[f"R_{s}_x_s50_ts10"] = sim_fast(i, entry, sp, W, "s50", time_stop=(10, 0.0))[0]
            out[f"R_{s}_x_e21_be1"] = sim_fast(i, entry, sp, W, "e21", be=1.0)[0]
        if s == "st_01atr_daylow":
            out["stop_atr_main"] = (entry - sp) / A[i]
    return out


def validate(nt=300, seed=1):
    D = g.base(g.load())
    C, H, L, O, A, e21, s50 = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "A", "e21", "s50"))
    rng = np.random.default_rng(seed)
    bad = 0
    tot = 0
    for _ in range(nt):
        j = rng.integers(C.shape[1])
        i = rng.integers(300, C.shape[0] - 2)
        if not np.isfinite(C[i, j]) or not np.isfinite(A[i, j]):
            continue
        entry = C[i, j]
        a = g.r_menu(i, entry, H[:, j], L[:, j], C[:, j], O[:, j], A[:, j], e21[:, j], s50[:, j])
        b = r_menu_fast(i, entry, H[:, j], L[:, j], C[:, j], O[:, j], A[:, j], e21[:, j], s50[:, j])
        for k in a:
            if k.startswith("R_"):
                tot += 1
                x, y = a[k], b[k]
                if not ((np.isnan(x) and np.isnan(y)) or abs(x - y) < 1e-9):
                    bad += 1
                    if bad < 10:
                        print("mismatch", k, i, j, x, y)
    print("checked", tot, "mismatches", bad)


if __name__ == "__main__":
    validate()
