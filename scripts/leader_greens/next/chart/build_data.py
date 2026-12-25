"""build_data.py — chart-model study (leader-greens next/chart, 2026-12-24): windows, labels, hand features.

Builds three sample sets, each with a raw price window (last 250 sessions up to and including the decision close t) stored
as float16, hand features (lg_features.read 135 + 6 industry-peer features) and labels from bars > t only.
  generic : every 5th session from row 260, liquid (lg_core.liq), app RS >= 80, not SPY/QQQ   (OURS)
  ev15/ev10 : option 1 break events (events_15b / events_10b), keys t, j
Windows (big) go to $LG_SCRATCH/chartdata/win_*.npy (local disk; rebuilt by this script).
Window channels (per bar, 250 bars): O,H,L,C, e21, s50, s200 as log(x / C_t); log(V / 50-day avg V at t);
log((C/QQQ) / (C_t/QQQ_t)) (RS line).  NaN -> filled later.
Labels (generic, OURS): nh60 (a 252-session closing high within 60 sessions), race (+2 ATR before -1 ATR in 20 sessions,
touch both same bar = loss, timeout = 0), rank60 (pct rank of the 60-session return among liquid names at t),
fwd60, xs_qqq60, rs90_at63, and R of the first U&R of the prior-day low within 20 sessions (low < prior low, close >
prior low; FILLED AT THAT CLOSE, honest) under the full lg_core stop x exit menu (numba port fastsim.py).
Rerun:  python3 -I scripts/leader_greens/next/chart/build_data.py     (~10 min)
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/chart/build_data.py ...`; data
is read from and written to $LG_ROOT/next/chart/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch
files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order
and inputs: knowledge/leader-next-2026-12.md § Rerun.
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
import sys, time
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(_HERE))
from pathlib import Path
import numpy as np, pandas as pd
import lg_core as g, lg_features as f
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
import fastsim as fs
from numba import njit

OUT = Path(f"{LG}/next/chart/data")
W = 250
BIG = Path(f"{SCRATCH}/chartdata")  # windows are too big for the project mount (~250 MB file cap)


@njit(cache=True)
def windows(T, J, Ot, Ht, Lt, Ct, E21t, S50t, S200t, Vt, V50t, Qt, W):
    n = len(T)
    X = np.full((n, W, 9), np.nan, dtype=np.float32)
    for e in range(n):
        t, j = T[e], J[e]
        c0 = Ct[j, t]
        v0 = V50t[j, t]
        q0 = Qt[t]
        for k in range(W):
            i = t - W + 1 + k
            if i < 0:
                continue
            X[e, k, 0] = np.log(Ot[j, i] / c0)
            X[e, k, 1] = np.log(Ht[j, i] / c0)
            X[e, k, 2] = np.log(Lt[j, i] / c0)
            X[e, k, 3] = np.log(Ct[j, i] / c0)
            X[e, k, 4] = np.log(E21t[j, i] / c0)
            X[e, k, 5] = np.log(S50t[j, i] / c0)
            X[e, k, 6] = np.log(S200t[j, i] / c0)
            X[e, k, 7] = np.log((Vt[j, i] + 1.0) / (v0 + 1.0))
            X[e, k, 8] = np.log((Ct[j, i] / Qt[i]) / (c0 / q0))
    return X


@njit(cache=True)
def labels(T, J, Ht, Lt, Ct, At, HI, RSt):
    n = len(T)
    out = np.full((n, 3), np.nan)
    N = Ct.shape[1]
    for e in range(n):
        t, j = T[e], J[e]
        c, h, l, a = Ct[j], Ht[j], Lt[j], At[j]
        if t + 60 < N:
            hit = 0.0
            for k in range(t + 1, t + 61):
                if np.isfinite(HI[j, k]) and c[k] >= HI[j, k]:
                    hit = 1.0
                    break
            out[e, 0] = hit
        if t + 20 < N and np.isfinite(a[t]):
            up, dn = c[t] + 2 * a[t], c[t] - a[t]
            r = 0.0
            for k in range(t + 1, t + 21):
                if l[k] <= dn:
                    r = 0.0
                    break
                if h[k] >= up:
                    r = 1.0
                    break
            out[e, 1] = r
        if t + 63 < N:
            out[e, 2] = 1.0 if RSt[j, t + 63] >= 90 else 0.0
    return out


@njit(cache=True)
def ur_entry(T, J, Lt, Ct, look):
    n = len(T)
    K = np.full(n, -1, dtype=np.int64)
    P = np.full(n, np.nan)
    N = Ct.shape[1]
    for e in range(n):
        t, j = T[e], J[e]
        for k in range(t + 1, min(N, t + look + 1)):
            if Lt[j, k] < Lt[j, k - 1] and Ct[j, k] > Lt[j, k - 1]:
                K[e] = k
                P[e] = Ct[j, k]
                break
    return K, P


def main():
    t0 = time.time()
    D = g.base(g.load())
    vix = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0]
    D["VIX"] = vix.reindex(D["C"].index).ffill()
    _, t2i = g.industries()
    idx, cols = D["C"].index, D["C"].columns
    T_ = lambda k: np.ascontiguousarray(D[k].to_numpy(float).T)
    Ot, Ht, Lt, Ct, At = T_("O"), T_("H"), T_("L"), T_("C"), T_("A")
    E21t, S50t, S200t, HI, RSt = T_("e21"), T_("s50"), T_("s200"), T_("hi252"), T_("RS")
    Vt = T_("V")
    V50t = np.ascontiguousarray(g.sma(D["V"], 50).to_numpy(float).T)
    Qt = D["qqq"].to_numpy(float)
    print("loaded", round(time.time() - t0), flush=True)

    # generic sample (ours)
    liq, RS = D["liq"].to_numpy(bool), D["RS"].to_numpy(float)
    bad = np.isin(cols, ["SPY", "QQQ"])
    rows, cs = [], []
    for t in range(260, len(idx), 5):
        m = liq[t] & (RS[t] >= 80) & ~bad & np.isfinite(D["C"].to_numpy()[t]) if False else liq[t] & (RS[t] >= 80) & ~bad
        jj = np.where(m)[0]
        rows.append(np.full(len(jj), t)); cs.append(jj)
    G = pd.DataFrame(dict(t=np.concatenate(rows), j=np.concatenate(cs)))
    print("generic rows", len(G), flush=True)

    # cross-sectional forward-60 rank among liquid names (outcome)
    C = D["C"]
    fr60 = (C.shift(-60) / C - 1)
    rk = fr60.where(D["liq"]).rank(axis=1, pct=True).to_numpy(float)
    fr60a = fr60.to_numpy(float)
    q = D["qqq"].to_numpy(float)

    sets = {"generic": G}
    for d in (15, 10):
        E = pd.read_parquet(f"{LG}/opt1/events_{d}b.parquet", columns=["t", "j"])
        sets[f"ev{d}"] = E
    for name, E in sets.items():
        T = E.t.to_numpy(np.int64); J = E.j.to_numpy(np.int64)
        X = windows(T, J, Ot, Ht, Lt, Ct, E21t, S50t, S200t, Vt, V50t, Qt, W)
        np.save(BIG / f"win_{name}.npy", X.astype(np.float16))
        meta = pd.DataFrame(dict(t=T, j=J, date=idx[T].values, ticker=cols[J].values))
        if name == "generic":
            lb = labels(T, J, Ht, Lt, Ct, At, HI, RSt)
            meta["y_nh60"], meta["y_race"], meta["y_rs90_at63"] = lb[:, 0], lb[:, 1], lb[:, 2]
            meta["y_rank60"] = rk[T, J]
            meta["y_fwd60"] = fr60a[T, J] * 100
            qq = np.full(len(T), np.nan); ok = T + 60 < len(idx)
            qq[ok] = (q[T[ok] + 60] / q[T[ok]] - 1) * 100
            meta["y_xs_qqq60"] = meta["y_fwd60"] - qq
            K, P = ur_entry(T, J, Lt, Ct, 20)
            ok = K > 0
            R = np.full((len(T), len(fs.col_names())), np.nan, np.float32)
            R[ok] = fs.menu(K[ok], J[ok], P[ok], Ht, Lt, Ct, Ot, At, E21t, S50t, 250)
            Rdf = pd.DataFrame(R, columns=["UR_" + c for c in fs.col_names()])
            Rdf["UR_k"] = K
            meta = pd.concat([meta, Rdf], axis=1)
        print(name, "windows+labels", X.shape, round(time.time() - t0), flush=True)
        X1, _ = f.read(D, T, J)
        X3 = f.group_features(D, T, J, t2i)
        feats = pd.concat([X1, X3], axis=1)
        feats.to_parquet(OUT / f"feat_{name}.parquet")
        meta.to_parquet(OUT / f"meta_{name}.parquet")
        print(name, "features", feats.shape, round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
