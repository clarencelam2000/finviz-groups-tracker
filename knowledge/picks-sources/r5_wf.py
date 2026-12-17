import r5_hill as H, r5_hill2 as H2
from r4lib import *
A = H.A; pool = A[A.both]
H.MIN_N = 100
out = []
for Y in range(2021, 2027):
    tr = pool[pool.year < Y]; te = pool[pool.year == Y]
    b = H.climb(tr, beam=6, depth=4, log=False)
    sc, path, d, col = b
    m = pd.Series(True, index=te.index)
    for p in path:
        if p == "exit e21": continue
        if p.startswith("not "): m &= ~te[p[4:]]
        elif p.startswith("setup!="): m &= te.setup != p[7:]
        elif ">=" in p: c, v = p.split(">="); m &= te[c] >= float(v)
        elif "<=" in p: c, v = p.split("<="); m &= te[c] <= float(v)
        else: m &= te[p]
    k = te[m]; out.append(k.assign(rr=k[col]))
    print(Y, path, col, f"train {sc:+.2f} | test n {len(k)} R {k[col].mean():+.2f} cap20 {k[col].clip(upper=20).mean():+.2f} | year's 6/6 {te[te.pts==6].r.mean():+.2f} n {int((te.pts==6).sum())}", flush=True)
P = pd.concat(out); print("POOLED test n", len(P), "R", round(P.rr.mean(), 2), "cap20", round(P.rr.clip(upper=20).mean(), 2))
