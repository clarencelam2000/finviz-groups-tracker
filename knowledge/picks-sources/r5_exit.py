from r4lib import *
A = T[T.base & (T.rs_rank <= 30)].copy()
A["tb"] = ((A.rs>=99).astype(int)+(A.stop_pct>=3.4)+(A.tt_streak<47)+(A.br_tt_chg10>0.5))
B = A[A.both]
def yr(d, c): return " ".join(f"{y%100}:{v:+.1f}" for y, v in d.groupby("year")[c].mean().items())
for lab, m in (("all top30", B.pts >= 0), ("score>=5", B.pts >= 5), ("6/6", B.pts == 6), ("6/6 tb>=2", (B.pts == 6) & (B.tb >= 2)), ("6/6 tb>=3", (B.pts == 6) & (B.tb >= 3)), ("5+ tb>=3", (B.pts >= 5) & (B.tb >= 3))):
    d = B[m]
    for c in ("r", "r_e21"):
        e = show(f"{lab} exit {'50SMA' if c=='r' else '21EMA'}", d, c)
        print("      ex2020", round(d[d.year != 2020][c].mean(), 2), "| median", round(d[c].median(), 2), "|", yr(d, c))
