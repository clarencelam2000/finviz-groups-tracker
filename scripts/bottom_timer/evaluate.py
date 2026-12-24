"""Evaluate tuned models: ensemble, baselines (random + simple rules), forward returns, Omega side by side."""
import sys, json, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from model import *

C, Lo, H, f, Z = get_data()
idx = Z.index; spx = C["^GSPC"].values; low = Lo["^GSPC"].fillna(C["^GSPC"]).values
Zm = Z[FEATS].values; vts = f["vix_ts3m"].values
B = label_bottoms(C["^GSPC"]); n = len(idx)
mk = pd.read_csv("/mnt/project-files/bottom-timer/data/his_markers.csv", parse_dates=["date"])
OM = np.array([idx.get_loc(d) for d in mk[mk.indicator == "Omega"].date])
end_ok = np.arange(n) < n - 30
def m(a, b): return (idx >= a) & (idx <= b)
TRAIN = m("2008-01-01", "2016-12-31"); TEST = m("2017-01-01", "2026-12-31") & end_ok
OMWIN = m("2015-05-01", "2026-12-01")


def run(w, p):
    w = np.array([w[k] for k in FEATS]) if isinstance(w, dict) else w
    return signals(Zm @ w / max(w.sum(), 1e-9), spx, vts, p)


def ensemble(models, frac=0.4, within=3, cd=10):
    votes = np.zeros(n)
    for r in models:
        s = run(r["w"], r["p"]); x = np.zeros(n); x[s] = 1
        votes += pd.Series(x).rolling(within, min_periods=1).max().values
    v = votes / len(models)
    cond = v >= frac; out = []; last = -10 ** 9
    for t in np.flatnonzero(cond):
        if t - last >= cd and not cond[t - 1]: out.append(t); last = t
    return np.array(out, dtype=int), v


def random_baseline(k_per_year, mask, trials=2000, seed=0):
    rng = np.random.default_rng(seed); pos = np.flatnonzero(mask)
    yrs = mask.sum() / 252; k = max(1, int(round(k_per_year * yrs))); Fs = []; R20 = []
    for _ in range(trials):
        s = np.sort(rng.choice(pos, k, replace=False))
        Fs.append(score_truth(s, B, spx, low, mask)[0])
        R20.append(np.nanmean([spx[min(n - 1, t + 20)] / spx[t] - 1 for t in s]))
    return np.array(Fs), np.array(R20)


def summarize(name, sig):
    out = {"name": name}
    for lab, mask in [("train", TRAIN), ("test", TEST)]:
        F, d = score_truth(sig, B, spx, low, mask); out[f"F_{lab}"] = round(F, 3); out[f"{lab}_detail"] = d
        ft = fwd_table(sig[mask[sig]], spx, low, idx)
        for h in (5, 20, 60):
            out[f"{lab}_fwd{h}_mean"] = round(float(ft[f"fwd{h}"].mean()), 4) if len(ft) else None
            out[f"{lab}_fwd{h}_win"] = round(float((ft[f"fwd{h}"] > 0).mean()), 3) if len(ft) else None
    Fo, do = score_match(sig, OM, OMWIN); out["omega_F"] = round(Fo, 3); out["omega_detail"] = do
    return out


if __name__ == "__main__":
    pass

def rule_signals(cond, cd=15):
    out = []; last = -10 ** 9
    for t in np.flatnonzero(cond):
        if t - last >= cd and t > 0 and not cond[t - 1]: out.append(t); last = t
    return np.array(out, dtype=int)


def baselines():
    vt = np.nan_to_num(f["vix_ts3m"].values, nan=-1)
    was_back = pd.Series(vt > 0).rolling(10, min_periods=1).max().values.astype(bool)
    r1 = rule_signals(was_back & (vt < -0.03))                                   # VIX term structure re-normalizes
    rs = f["rsi14"].values; dd = f["dd252"].values
    r2 = rule_signals((pd.Series(rs < 30).rolling(10, min_periods=1).max().values.astype(bool)) & (rs >= 35) & (dd <= -0.07))
    hy = np.nan_to_num(f["hy_dd63"].values); h5 = np.nan_to_num(f["hy_ch5"].values)
    r3 = rule_signals((pd.Series(hy < -0.02).rolling(10, min_periods=1).max().values.astype(bool)) & (h5 > 0.003) & (vt < 0))
    return {"rule_vix_termstructure": r1, "rule_rsi_oversold_in_dd": r2, "rule_credit_turn": r3}


if __name__ == "__main__":
    tr = json.load(open("/mnt/project-files/bottom-timer/results/tune_truth_s2.json"))
    om = json.load(open("/mnt/project-files/bottom-timer/results/tune_omega_s3.json"))
    rows = [summarize("best_truth_single", run(tr[0]["w"], tr[0]["p"])),
            summarize("best_omega_single", run(om[0]["w"], om[0]["p"]))]
    for K in (5, 10, 20):
        for fr in (0.3, 0.5):
            s, _ = ensemble(tr[:K], frac=fr); rows.append(summarize(f"ens_truth_top{K}_f{fr}", s))
            s, _ = ensemble(om[:K], frac=fr); rows.append(summarize(f"ens_omega_top{K}_f{fr}", s))
    for k, s in baselines().items(): rows.append(summarize(k, s))
    rows.append(summarize("HIS_omega_markers", OM))
    df = pd.DataFrame(rows)
    cols = ["name", "F_train", "F_test", "omega_F", "train_fwd20_mean", "test_fwd5_mean", "test_fwd20_mean", "test_fwd60_mean", "test_fwd20_win", "test_fwd60_win"]
    df["n_test"] = [r["test_detail"].get("n_sig") for r in rows]; df["rec_test"] = [round(r["test_detail"].get("recall", 0), 2) for r in rows]
    df["prec_test"] = [round(r["test_detail"].get("precision", 0), 2) for r in rows]
    pd.set_option("display.width", 250)
    print(df[cols + ["n_test", "rec_test", "prec_test"]].to_string())
    for lab, mask in [("test", TEST)]:
        Fs, R20 = random_baseline(2.0, mask)
        print(f"random 2/yr {lab}: F median {np.median(Fs):.2f} 95th {np.percentile(Fs,95):.2f}; fwd20 mean {np.mean(R20):.4f} 95th {np.percentile(R20,95):.4f}")
        Fs, R20 = random_baseline(1.0, mask)
        print(f"random 1/yr {lab}: F median {np.median(Fs):.2f} 95th {np.percentile(Fs,95):.2f}; fwd20 mean {np.mean(R20):.4f} 95th {np.percentile(R20,95):.4f}")
    allr = np.array([spx[min(n-1,t+20)]/spx[t]-1 for t in np.flatnonzero(TEST)]); print("unconditional test fwd20 mean", allr.mean().round(4))
    df.to_csv("/mnt/project-files/bottom-timer/results/eval_round1.csv", index=False)
