from r4lib import *
B = T[T.base & T.both & (T.rs_rank <= 30)]
P = positions(B[B.pts >= 5]).copy(); P["r_cap"] = P.r.clip(upper=20)
print("pool score>=5 top30 positions", len(P))
skip = {"sym","j","setup","rs_rank","stop_atr","e9_up","e21_up","r","hold","why","r_e21","date","year","industry","exit_j","pts","base","both","first21","r_cap"}
rows = []
for c in P.columns:
    if c in skip or c.startswith("t_") or P[c].dtype == object: continue
    x = P[c].astype(float)
    if x.nunique() < 4: 
        g = P.groupby(x)
        rows.append((c, "cat", " | ".join(f"{k}:{v.r.mean():+.2f}/{v.r_cap.mean():+.2f}({len(v)})" for k, v in g if len(v) >= 30))); continue
    q = pd.qcut(x.rank(method="first"), 5, labels=False)
    m = P.groupby(q).r.mean(); mc = P.groupby(q).r_cap.mean()
    h1 = P[P.year <= 2021].groupby(q[P.year <= 2021]).r_cap.mean(); h2 = P[P.year > 2021].groupby(q[P.year > 2021]).r_cap.mean()
    edges = x.quantile([.2, .4, .6, .8]).round(2).tolist()
    spread = mc.iloc[-1] - mc.iloc[0]
    rows.append((c, f"{spread:+.2f}", f"cuts {edges} | R {' '.join(f'{v:+.2f}' for v in m)} | cap20 {' '.join(f'{v:+.2f}' for v in mc)} | h1 {' '.join(f'{v:+.2f}' for v in h1)} | h2 {' '.join(f'{v:+.2f}' for v in h2)}"))
rows.sort(key=lambda t: -abs(float(t[1])) if t[1] != "cat" else 0)
for r in rows: print(r[0], r[1], r[2])
