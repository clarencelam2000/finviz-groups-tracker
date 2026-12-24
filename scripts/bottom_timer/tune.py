"""Hillclimb the bottom timer. Usage: python3 tune.py <objective: truth|omega> <restarts> <iters> <seed>"""
import sys, json, warnings, time
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
from model import *

OBJ = sys.argv[1]; RESTARTS = int(sys.argv[2]); ITERS = int(sys.argv[3]); SEED = int(sys.argv[4])
C, Lo, H, f, Z = get_data()
idx = Z.index; spx = C["^GSPC"].values; low = Lo["^GSPC"].fillna(C["^GSPC"]).values
Zm = Z[FEATS].values; vts = f["vix_ts3m"].values
B = label_bottoms(C["^GSPC"])
mk = pd.read_csv("/mnt/project-files/bottom-timer/data/his_markers.csv", parse_dates=["date"])
OM = np.array([idx.get_loc(d) for d in mk[mk.indicator == "Omega"].date])
n = len(idx); end_ok = np.arange(n) < n - 30          # truth labels need 30 bars of future
def m(a, b): return (idx >= a) & (idx <= b)
TRAIN = m("2008-01-01", "2016-12-31"); TEST = m("2017-01-01", "2026-12-31") & end_ok
OM_TR = m("2015-05-01", "2021-12-31"); OM_TE = m("2022-01-01", "2026-12-31")


import os
GROUPS = {"credit": ["hy_dd63", "hy_ch20_z", "ig_dd63", "em_dd63"],
          "vol": ["vix_z", "vix_spike", "vix_ts3m", "vix_ts6m", "vix9d_ts", "vvix_z", "vxn_z", "move_z", "skew_z"],
          "pricebreadth": ["dd252", "dd63", "ma50", "ma200", "rsi2", "rsi14", "ret5", "ret20", "sect_below50", "rsp_spy", "iwm_rel", "kre_rel"],
          "macro": ["tnx_ch20", "dxy_z", "cu_au"]}
GROUP = os.environ.get("GROUP", "")
ALLOW = np.ones(len(FEATS)) if not GROUP else np.array([any(k in GROUPS[g] for g in GROUP.split("+")) for k in FEATS], float)


def run(w, p):
    w = w * ALLOW
    S = Zm @ w / max(w.sum(), 1e-9)
    return signals(S, spx, vts, p)


SUBS = [m("1991-01-01", "2001-12-31"), m("2002-01-01", "2008-12-31"), m("2009-01-01", "2016-12-31")]
TRAIN_LONG = m("1991-01-01", "2016-12-31")
f20 = np.r_[spx[20:] / spx[:-20] - 1, np.full(20, np.nan)]
base20 = np.nanmean(f20[TRAIN_LONG])


def robust_truth(sig):
    Fs = [score_truth(sig, B, spx, low, mk)[0] for mk in SUBS]
    s = sig[TRAIN_LONG[sig]]
    if len(s) < 3: return 0.0
    x = f20[s] - base20; t = np.nanmean(x) / (np.nanstd(x) + 1e-9) * np.sqrt(len(s))
    return np.mean(Fs) - 0.5 * np.std(Fs) + 0.04 * np.clip(t, -3, 6)


BMAJ = label_bottoms(C["^GSPC"], dd_min=0.10)
f60 = np.r_[spx[60:] / spx[:-60] - 1, np.full(60, np.nan)]


def score_major(sig, mask):
    Bm = BMAJ[mask[BMAJ]]; Sg = sig[mask[sig]]
    if len(Sg) == 0 or len(Bm) == 0: return 0.0
    rec = np.mean([np.any((Sg >= b - 5) & (Sg <= b + 15)) for b in Bm])
    good = []
    for s in Sg:
        e = min(n - 1, s + 20); mae = low[s + 1:e + 1].min() / spx[s] - 1 if e > s else 0
        good.append(np.any((s >= Bm - 5) & (s <= Bm + 15)) or (f60[s] > 0.04 and mae > -0.04))
    P = np.mean(good); F = 0 if P + rec == 0 else 2 * P * rec / (P + rec)
    yrs = mask.sum() / 252; rate = len(Sg) / yrs
    return F - 0.1 * max(0, rate - 2.5)


def objective(w, p, mask_t=TRAIN, mask_o=OM_TR):
    sig = run(w, p)
    pen = 0.003 * (w > 0).sum()
    if OBJ in ("major", "majorhyb"):
        Fs = [score_major(sig, mk) for mk in SUBS]; sc = np.mean(Fs) - 0.5 * np.std(Fs)
        if OBJ == "majorhyb": sc = 0.5 * sc + 0.5 * score_match(sig, OM, mask_o)[0]
        return sc - pen
    if OBJ == "robust": return robust_truth(sig) - pen
    if OBJ == "hybrid": return 0.5 * robust_truth(sig) + 0.5 * score_match(sig, OM, mask_o)[0] - pen
    ft, _ = score_truth(sig, B, spx, low, mask_t)
    if OBJ == "truth": return ft - pen
    fo, _ = score_match(sig, OM, mask_o)
    return 0.5 * ft + 0.5 * fo - pen


def rand_p(rng):
    return {k: rng.uniform(*BOUNDS[k]) for k in P_NAMES}


def climb(seed):
    rng = np.random.default_rng(seed)
    w = np.where(rng.random(len(FEATS)) < 0.3, rng.random(len(FEATS)), 0.0)
    w = w * ALLOW
    if w.sum() == 0: w[rng.choice(np.flatnonzero(ALLOW))] = 1
    p = rand_p(rng); best = objective(w, p); temp = 0.02
    for it in range(ITERS):
        w2, p2 = w.copy(), dict(p)
        for _ in range(rng.integers(1, 4)):
            if rng.random() < 0.55:
                j = rng.integers(len(FEATS))
                if w2[j] == 0 or rng.random() < 0.15: w2[j] = 0 if w2[j] > 0 else rng.random()
                else: w2[j] = float(np.clip(w2[j] + rng.normal(0, 0.2), 0, 1))
            else:
                k = P_NAMES[rng.integers(len(P_NAMES))]; lo, hi = BOUNDS[k]
                p2[k] = float(np.clip(p2[k] + rng.normal(0, 0.15 * (hi - lo)), lo, hi))
        if (w2 * ALLOW).sum() == 0: continue
        sc = objective(w2, p2)
        T = temp * (1 - it / ITERS)
        if sc >= best or (T > 0 and rng.random() < np.exp((sc - best) / T)):
            w, p, best = w2, p2, sc
    # final greedy polish
    sig = run(w, p)
    tr, trd = score_truth(sig, B, spx, low, TRAIN); te, ted = score_truth(sig, B, spx, low, TEST)
    otr, otrd = score_match(sig, OM, OM_TR); ote, oted = score_match(sig, OM, OM_TE)
    return {"seed": seed, "obj": best, "w": dict(zip(FEATS, map(float, w))), "p": p,
            "truth_train": tr, "truth_train_d": trd, "truth_test": te, "truth_test_d": ted,
            "omega_train": otr, "omega_train_d": otrd, "omega_test": ote, "omega_test_d": oted}


if __name__ == "__main__":
    t0 = time.time()
    with Pool() as pool:
        res = pool.map(climb, [SEED * 1000 + i for i in range(RESTARTS)])
    res.sort(key=lambda r: -r["obj"])
    out = f"/mnt/project-files/bottom-timer/results/tune_{OBJ}{('_' + GROUP) if GROUP else ''}_s{SEED}.json"
    json.dump(res, open(out, "w"), indent=1, default=str)
    print("done", round(time.time() - t0), "s ->", out)
    for r in res[:8]:
        print(f"obj {r['obj']:.3f} | truth tr {r['truth_train']:.2f} te {r['truth_test']:.2f} | omega tr {r['omega_train']:.2f} te {r['omega_test']:.2f} | nsig_te {r['truth_test_d'].get('n_sig')}")
    te = [r["truth_test"] for r in res]; ot = [r["omega_test"] for r in res]
    print("all restarts: truth test median %.2f  omega test median %.2f" % (np.median(te), np.median(ot)))
