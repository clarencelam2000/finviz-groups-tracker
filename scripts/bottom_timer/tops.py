"""Top timer: composite of complacency + deterioration near highs. Hillclimb on 1991-2016, test 2017-2026.
Usage: python3 tops.py <restarts> <iters> <seed>"""
import sys, json, warnings, time
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
from model import get_data, label_tops, fwd_table
from features import rz

C, Lo, H, f, Z = get_data()
idx = f.index; spx = C["^GSPC"].values; hi = H["^GSPC"].fillna(C["^GSPC"]).values; n = len(idx)
# top-signed features (higher = more top-like)
TOPF = {"rsi14": 1, "rsi2": 1, "ma50": 1, "ret20": 1, "vix_z": -1, "vix_ts3m": -1, "vvix_z": 1, "skew_z": 1,
        "hy_ch20_z": -1, "hy_vs_spx": -1, "rsp_spy": -1, "iwm_rel": -1, "kre_rel": -1, "sect_below50": 1,
        "move_z": 1, "tnx_ch20": 1, "dxy_z": 1, "cu_au": -1, "vix_spike": 1, "ig_dd63": -1}
ZT = pd.DataFrame({k: rz(s * f[k], 504, 126).fillna(0) for k, s in TOPF.items()})
FT = list(TOPF); Zm = ZT.values; dd = f["dd252"].values
T = label_tops(C["^GSPC"])
mk = pd.read_csv("/mnt/project-files/bottom-timer/data/his_markers.csv", parse_dates=["date"])
AT = np.array([idx.get_loc(d) for d in mk[mk.indicator == "AlphaTop"].date])
end_ok = np.arange(n) < n - 60
def m(a, b): return (idx >= a) & (idx <= b)
SUBS = [m("1991-01-01", "2001-12-31"), m("2002-01-01", "2008-12-31"), m("2009-01-01", "2016-12-31")]
TEST = m("2017-01-01", "2026-12-31") & end_ok
BOUNDS = {"theta": (0.2, 3.0), "near": (0.0, 0.08), "C": (10, 60), "smooth": (1, 10)}


def sig_tops(w, p):
    S = pd.Series(Zm @ w / max(w.sum(), 1e-9)).rolling(int(round(p["smooth"])), min_periods=1).mean().values
    cond = (S >= p["theta"]) & (dd >= -p["near"])
    out = []; last = -10 ** 9
    for t in np.flatnonzero(cond):
        if t > 0 and not cond[t - 1] and t - last >= p["C"]: out.append(t); last = t
    return np.array(out, dtype=int)


def score_tops(sig, mask, pre=10, post=10):
    Tm = T[mask[T]]; Sg = sig[mask[sig]]
    if len(Sg) == 0 or len(Tm) == 0: return 0.0, {}
    rec = np.mean([np.any((Sg >= t - pre) & (Sg <= t + post)) for t in Tm])
    good = []
    for s in Sg:
        near = np.any((s >= Tm - 15) & (s <= Tm + post))
        e = min(n - 1, s + 40); dd40 = spx[s + 1:e + 1].min() / spx[s] - 1 if e > s else 0
        good.append(near or dd40 <= -0.05)
    P = np.mean(good); F = 0 if P + rec == 0 else 2 * P * rec / (P + rec)
    return F, {"recall": rec, "precision": P, "n_sig": len(Sg), "n_top": len(Tm)}


def obj(w, p):
    s = sig_tops(w, p); Fs = [score_tops(s, mk_)[0] for mk_ in SUBS]
    return np.mean(Fs) - 0.5 * np.std(Fs) - 0.003 * (w > 0).sum()


def climb(seed):
    rng = np.random.default_rng(seed); k = len(FT)
    w = np.where(rng.random(k) < 0.3, rng.random(k), 0.0); w[rng.integers(k)] = 1
    p = {a: rng.uniform(*b) for a, b in BOUNDS.items()}; best = obj(w, p)
    for it in range(ITERS):
        w2, p2 = w.copy(), dict(p)
        for _ in range(rng.integers(1, 4)):
            if rng.random() < 0.55:
                j = rng.integers(k)
                if w2[j] == 0 or rng.random() < 0.15: w2[j] = 0 if w2[j] > 0 else rng.random()
                else: w2[j] = float(np.clip(w2[j] + rng.normal(0, 0.2), 0, 1))
            else:
                a = list(BOUNDS)[rng.integers(len(BOUNDS))]; lo, hi_ = BOUNDS[a]
                p2[a] = float(np.clip(p2[a] + rng.normal(0, 0.15 * (hi_ - lo)), lo, hi_))
        if w2.sum() == 0: continue
        sc = obj(w2, p2); Tt = 0.02 * (1 - it / ITERS)
        if sc >= best or rng.random() < np.exp((sc - best) / max(Tt, 1e-9)): w, p, best = w2, p2, sc
    s = sig_tops(w, p)
    return {"seed": seed, "obj": best, "w": dict(zip(FT, map(float, w))), "p": p,
            "train_F": [score_tops(s, mk_)[0] for mk_ in SUBS], "test": score_tops(s, TEST)}


if __name__ == "__main__":
    R, ITERS, SEED = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    with Pool() as pool: res = pool.map(climb, [SEED * 1000 + i for i in range(R)])
    res.sort(key=lambda r: -r["obj"])
    json.dump(res, open(f"/mnt/project-files/bottom-timer/results/tune_tops_s{SEED}.json", "w"), indent=1, default=str)
    for r in res[:8]: print(round(r["obj"], 3), np.round(r["train_F"], 2), round(r["test"][0], 2), r["test"][1])
    print("median test F", np.median([r["test"][0] for r in res]))
else:
    ITERS = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
