"""Does the break-day card depend on our 15% break and our outcome cut-offs? Rebuild episodes at 10/15/20% breaks and
score the three price/volume flags (thin cushion, faded 6-month trend, heavy-volume break). Usage: python3 -I sensitivity.py <panel dir> <leader_panel.parquet> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
pdir, lpf, outd = sys.argv[1:4]
ld = lambda k: pd.read_parquet(os.path.join(pdir, f"{k}.parquet")).astype("float64")
C, V = ld("close"), ld("volume")
st = [c for c in C.columns if c not in ("SPY", "QQQ", "IWM")]
C, V = C[st], V[st]
LP = pd.read_parquet(lpf)[st]
N = len(C); idx = C.index
ldr21 = LP.astype(float).rolling(22, min_periods=1).max().values > 0
d200 = (C / C.rolling(200).mean() - 1).values; r126 = (C / C.shift(126) - 1).values; vv = (V / V.rolling(50).mean()).values
out = []
for brk in (0.10, 0.15, 0.20):
    for good, bad in ((0.70, 0.65), (0.75, 0.60)):
        recs = []
        Cv = C.values
        for j in range(len(st)):
            c = Cv[:, j]; pv, pi, armed = -1.0, -1, True
            for t in range(N):
                x = c[t]
                if not np.isfinite(x): continue
                if x > pv: pv, pi, armed = x, t, True; continue
                if armed and x <= (1 - brk) * pv and ldr21[pi, j] and t - pi <= 252:
                    armed = False
                    if N - 1 - t < 252: continue
                    fut = c[t + 1:t + 253]; nh = np.where(fut > pv)[0]
                    nhk = int(nh[0]) + 1 if len(nh) else None
                    seg = c[t:t + nhk] if nhk else c[t:t + 253]
                    tr = np.nanmin(seg) / pv
                    o = "recovered" if (nhk and tr > good) else ("final" if (nhk is None and tr <= bad) else "mixed")
                    if o == "mixed" or idx[t] < pd.Timestamp("2017-12-01"): continue
                    card = int(d200[t, j] <= 0.10) + int(r126[t, j] < 0.30) + int(vv[t, j] >= 2.0)
                    recs.append((idx[t], o == "final", card))
        R = pd.DataFrame(recs, columns=["d", "y", "card"])
        for part, m in (("2017-20", R.d < "2021"), ("2022-25", R.d >= "2022")):
            X = R[m]
            out.append({"break": brk, "pullback_if_trough_above": good, "final_if_trough_at_or_below": bad, "period": part, "n": len(X), "base": X.y.mean(),
                        "final_0": X.y[X.card == 0].mean(), "final_2plus": X.y[X.card >= 2].mean(), "auc": roc_auc_score(X.y, X.card)})
        print(out[-2:], flush=True)
O = pd.DataFrame(out); O.to_csv(os.path.join(outd, "sensitivity_break_threshold.csv"), index=False); print(O.round(3).to_string())
