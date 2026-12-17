import sys
from r4lib import *
A = T[T.base & (T.rs_rank <= 30)].copy()
A["tb"] = ((A.rs>=99).astype(int)+(A.stop_pct>=3.4)+(A.tt_streak<47)+(A.br_tt_chg10>0.5))
A["stop_atr_f"] = A.stop_atr
SKIP = {"sym","j","setup","r","hold","why","r_e21","date","year","industry","exit_j","base","first21","cap","stop_atr"}
num = [c for c in A.columns if c not in SKIP and A[c].dtype != object and A[c].dtype != bool and not c.startswith("t_")]
boo = [c for c in A.columns if c.startswith("t_") or c in ("both","first21","at_high","e9_up","e21_up")]
boo = [c for c in boo if c in A.columns and A[c].dtype == bool]
SETUPS = sorted(A.setup.unique())
MIN_N, MIN_YRS = int(sys.argv[1]) if len(sys.argv) > 1 else 150, 6

def score(d, col):
    if len(d) < MIN_N: return -9
    g = d.groupby("year")[col].agg(["sum","count"])
    if (g["count"] >= 5).sum() < MIN_YRS: return -9
    g = g.drop(g["sum"].idxmax())
    return g["sum"].sum() / g["count"].sum()

def cands(d):
    for c in num:
        x = d[c]
        if x.notna().mean() < .8: continue
        for q in (.1,.2,.3,.4,.5,.6,.7,.8,.9):
            v = x.quantile(q)
            yield (f"{c}>={v:.4g}", d[x >= v]); yield (f"{c}<={v:.4g}", d[x <= v])
    for c in boo:
        yield (f"{c}", d[d[c]]); yield (f"not {c}", d[~d[c]])
    for s in SETUPS:
        yield (f"setup!={s}", d[d.setup != s])

def climb(pool, beam=6, depth=6, log=True):
    states = [(score(pool, "r"), [], pool, "r"), (score(pool, "r_e21"), ["exit e21"], pool, "r_e21")]
    best = max(states, key=lambda s: s[0])
    for k in range(depth):
        nxt = []
        for sc, path, d, col in states:
            for lab, dd in cands(d):
                s2 = score(dd, col)
                if s2 > sc + 0.02: nxt.append((s2, path + [lab], dd, col))
        if not nxt: break
        nxt.sort(key=lambda s: -s[0]); seen = set(); states = []
        for s in nxt:
            key = (len(s[2]), round(s[0], 4))
            if key in seen: continue
            seen.add(key); states.append(s)
            if len(states) >= beam: break
        if states[0][0] > best[0]: best = states[0]
        if log: print(f" depth {k+1}: {states[0][0]:+.2f} n {len(states[0][2])} {states[0][3]} {states[0][1]}", flush=True)
    return best

if __name__ == "__main__":
    for mk, pool in (("both", A[A.both]), ("any", A)):
        print("=== market", mk, "min n", MIN_N)
        b = climb(pool)
        print("BEST", round(b[0], 2), b[1], b[3]); show("  in-sample", b[2], b[3])
