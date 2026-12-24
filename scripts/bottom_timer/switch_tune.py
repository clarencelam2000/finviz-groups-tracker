"""Hillclimb a rule-based regime switch for U&R setups (objective A from the trader review).
Usage: python3 switch_tune.py <family: price|stress|all> <restarts> <iters> <seed>
Train: 2003-2009 and 2010-2016 (robust: mean - 0.5*|diff|). Validate: 2017-2022. Holdout 2023-2026 is
NOT scored here (final.py-style scoring happens once, at the end, in switch_holdout.py).
"""
import sys, json, warnings, time
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
from evaluate import C, Lo, H, f, idx, spx, n

FAM, RESTARTS, ITERS, SEED = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
import os
ev = pd.read_pickle("/mnt/project-files/bottom-timer/data/setup_events.pkl").sort_values("t").reset_index(drop=True)
EVT = ev.t.values; EVR = ev.R.values
PLACEBO = int(os.environ.get("PLACEBO", "0"))
if PLACEBO:   # placebo: circularly shift outcomes by PLACEBO*1000 events, breaking their link to dates
    EVR = np.roll(EVR, PLACEBO * 1000)
dd = f["dd252"].values <= -0.05
def m(a, b): return (idx >= a) & (idx <= b)
TR = [m("2003-01-01", "2009-12-31"), m("2010-01-01", "2016-12-31")]
VAL = m("2017-01-01", "2022-12-31")

# ---------- raw series for the condition library (all use data up to day t only)
Cl = C
def lr(x): return np.log(x).diff()
r_hy = lr(Cl["HYG"]).fillna(lr(Cl["JNK"])); r_ief = lr(Cl["IEF"]); r_shy = lr(Cl["SHY"]); r_tlt = lr(Cl["TLT"])
XR = (r_hy - 0.34 * r_ief - 0.66 * r_shy).cumsum()          # duration-matched HY excess return (2007+)
XIG = (lr(Cl["LQD"]) - 0.9 * r_ief - 0.1 * r_tlt).cumsum()   # duration-matched IG excess return (2002+)
vix = Cl["^VIX"]; v3 = Cl["^VIX3M"]; v9 = Cl["^VIX9D"]
lo5 = pd.Series(spx, idx).rolling(5, min_periods=1).min()
spxs = pd.Series(spx, idx)
secs = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLB", "XLY", "XLP", "XLU"]
above10 = pd.concat([(Cl[s] > Cl[s].rolling(10).mean()).where(Cl[s].notna()) for s in secs], axis=1).mean(axis=1)
rsi14 = f["rsi14"]


def within(b, k): return pd.Series(b, idx).fillna(False).astype(float).rolling(k, min_periods=1).max().values.astype(bool)


# condition name -> (family, function(threshold) -> bool array, threshold bounds)
LIB = {
    "P_dd":      ("price", lambda a: within((f["dd252"] <= -a).values, 10), (0.03, 0.20)),
    "P_bounce":  ("price", lambda b: (spxs >= lo5 * (1 + b)).values, (0.0, 0.06)),
    "P_thrust":  ("price", lambda c: within((above10 <= 2 / 9).values, 10) & (above10 >= c).values, (0.55, 1.0)),
    "P_rsi":     ("price", lambda x: within((rsi14 < 30).values, 10) & (rsi14 >= x).values, (30, 50)),
    "C_hy_dd":   ("stress", lambda e: within((XR - XR.rolling(63, min_periods=20).max() <= -e).values, 10), (0.005, 0.06)),
    "C_hy_rec":  ("stress", lambda g: ((XR - XR.rolling(10, min_periods=5).min()) >= g).values, (0.0, 0.03)),
    "C_ig_dd":   ("stress", lambda e: within((XIG - XIG.rolling(63, min_periods=20).max() <= -e).values, 10), (0.003, 0.04)),
    "C_diverge": ("stress", lambda h: within((spxs <= spxs.rolling(20).min()).values, 3) & ((XR - XR.rolling(20, min_periods=10).min()) >= h).values, (0.0, 0.03)),
    "V_arm":     ("stress", lambda v: within((vix >= v).values, 10), (16, 45)),
    "V_crush":   ("stress", lambda k: (vix <= k * vix.rolling(10, min_periods=1).max()).values, (0.55, 1.0)),
    "V_ts_end":  ("stress", lambda q: within(((vix / v3) >= 1.03).values, 15) & ((vix / v3) < q).values, (0.85, 1.05)),
    "V_9d_rev":  ("stress", lambda r: within(((v9 / vix) >= 1.10).values, 10) & ((v9 / vix) <= r).values, (0.85, 1.1)),
}
NAMES = [k for k, v in LIB.items() if FAM == "all" or v[0] == FAM]
CACHE = {}


def cond(name, th):
    key = (name, round(th, 4))
    if key not in CACHE:
        CACHE[key] = np.nan_to_num(np.asarray(LIB[name][1](th), dtype=float), nan=0.0).astype(bool)
    return CACHE[key]


def signals(active, ths, cd):
    c = np.ones(n, bool)
    for k in active: c &= cond(k, ths[k])
    out = []; last = -10 ** 9
    for t in np.flatnonzero(c):
        if t - last >= cd and (t == 0 or not c[t - 1]): out.append(t); last = t
    return np.array(out, int)


def on_mask(sig, W):
    on = np.zeros(n, bool)
    for t in sig: on[t + 1:min(n, t + 1 + W)] = True
    return on


def lift_in(on, pm):
    sel = pm[EVT]; o = on[EVT] & sel; off = (~on[EVT]) & dd[EVT] & sel
    if o.sum() == 0 or off.sum() == 0: return np.nan, o.sum()
    return EVR[o].mean() - EVR[off].mean(), o.sum()


def evaluate(active, ths, cd, W):
    sig = signals(active, ths, cd); on = on_mask(sig, W)
    Ls = []; pen = 0.0
    for pm in TR:
        L, non = lift_in(on, pm)
        share = on[pm & dd].mean() if (pm & dd).any() else 0
        nsig = (pm[sig]).sum() if len(sig) else 0
        if not (0.08 <= share <= 0.5): pen += 0.5
        if nsig < 3: pen += 0.5
        if non < 300: pen += 0.5
        Ls.append(L if L == L else -1.0)
    J = np.mean(Ls) - 0.5 * abs(Ls[0] - Ls[1]) - 0.01 * len(active) - pen
    return J, sig, on, Ls


def climb(seed):
    rng = np.random.default_rng(seed)
    active = [str(x) for x in rng.choice(NAMES, size=rng.integers(1, 3), replace=False)]
    ths = {k: rng.uniform(*LIB[k][2]) for k in NAMES}
    cd = int(rng.integers(5, 40)); W = int(rng.integers(5, 40))
    best, *_ = evaluate(active, ths, cd, W)
    for it in range(ITERS):
        a2, t2, cd2, W2 = list(active), dict(ths), cd, W
        mv = rng.random()
        if mv < 0.25:
            k = NAMES[rng.integers(len(NAMES))]
            if k in a2 and len(a2) > 1: a2.remove(k)
            elif k not in a2 and len(a2) < 4: a2.append(k)
        elif mv < 0.8:
            k = a2[rng.integers(len(a2))]; lo, hi = LIB[k][2]
            t2[k] = float(np.clip(t2[k] + rng.normal(0, 0.12 * (hi - lo)), lo, hi))
        elif mv < 0.9: cd2 = int(np.clip(cd + rng.integers(-5, 6), 3, 60))
        else: W2 = int(np.clip(W + rng.integers(-5, 6), 5, 60))
        sc, *_ = evaluate(a2, t2, cd2, W2)
        T = 0.01 * (1 - it / ITERS)
        if sc >= best or rng.random() < np.exp((sc - best) / max(T, 1e-9)):
            active, ths, cd, W, best = a2, t2, cd2, W2, sc
    J, sig, on, Ls = evaluate(active, ths, cd, W)
    Lv, nv = lift_in(on, VAL)
    return {"seed": seed, "J": J, "active": active, "ths": {k: ths[k] for k in active}, "cd": cd, "W": W,
            "train_lifts": Ls, "val_lift": Lv, "val_nOn": int(nv), "n_sig_val": int(VAL[sig].sum()) if len(sig) else 0}


if __name__ == "__main__":
    t0 = time.time()
    with Pool() as pool: res = pool.map(climb, [SEED * 1000 + i for i in range(RESTARTS)])
    res.sort(key=lambda r: -r["J"])
    json.dump(res, open(f"/mnt/project-files/bottom-timer/results/switch_{FAM}{'_placebo'+str(PLACEBO) if PLACEBO else ''}_s{SEED}.json", "w"), indent=1, default=float)
    print("done", round(time.time() - t0), "s")
    for r in res[:8]:
        print(round(r["J"], 3), np.round(r["train_lifts"], 3), "val", round(r["val_lift"], 3), r["val_nOn"], r["n_sig_val"], r["active"], {k: round(v, 3) for k, v in r["ths"].items()}, r["cd"], r["W"])
    v = [r["val_lift"] for r in res if r["val_lift"] == r["val_lift"]]
    from scipy.stats import spearmanr
    print("val lift median %.3f  share>0 %.2f  spearman(J,val) %.2f" % (np.median(v), np.mean(np.array(v) > 0), spearmanr([r["J"] for r in res], [r["val_lift"] for r in res]).correlation))
