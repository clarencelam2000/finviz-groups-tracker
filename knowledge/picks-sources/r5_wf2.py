"""Walk-forward of the constrained beam search, every test year gets a rule (constraints scaled to the
training years). Compares the rule's trades on year Y with plain 6/6 on year Y (same exit)."""
import r5_hill as H, r5_hill2 as H2
from r4lib import *
A = H.A; pool = A[A.both]
def apply(path, te):
    m = pd.Series(True, index=te.index)
    for p in path:
        if p == "exit e21": continue
        if p.startswith("not "): m &= ~te[p[4:]]
        elif p.startswith("setup!="): m &= te.setup != p[7:]
        elif ">=" in p: c, v = p.split(">="); m &= te[c] >= float(v)
        elif "<=" in p: c, v = p.split("<="); m &= te[c] <= float(v)
        else: m &= te[p]
    return te[m]
rows = []
for Y in range(2020, 2027):
    tr = pool[pool.year < Y]; te = pool[pool.year == Y]
    ny = tr.year.nunique(); H.MIN_YRS = max(2, ny - 1); H.MIN_N = max(60, len(tr) // 25)
    sc, path, d, col = H.climb(tr, beam=6, depth=4, log=False)
    k = apply(path, te); base = te[te.pts == 6]
    rows.append((Y, len(k), k[col].sum(), len(base), base[col].sum(), base.r.sum()))
    print(Y, f"train yrs {ny} minN {H.MIN_N} | rule {path} exit {col} train {sc:+.2f} | test n {len(k)} R {k[col].mean():+.2f} cap20 {k[col].clip(upper=20).mean():+.2f}"
          f" | 6/6 same year n {len(base)} R({col}) {base[col].mean():+.2f}", flush=True)
R = pd.DataFrame(rows, columns=["Y", "n", "sum", "n6", "sum6", "sum6_s50"])
for lab, m in (("2020-26", R.Y >= 2020), ("2021-26", R.Y >= 2021)):
    r = R[m]; print(f"POOLED {lab}: search rules n {r.n.sum()} R {r['sum'].sum()/max(1,r.n.sum()):+.2f} | 6/6 n {r.n6.sum()} R {r.sum6.sum()/r.n6.sum():+.2f}")
