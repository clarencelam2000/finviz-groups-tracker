from r4lib import *
A = T[T.base & (T.rs_rank <= 30)].copy()
A["tb"] = ((A.rs>=99).astype(int)+(A.stop_pct>=3.4)+(A.tt_streak<47)+(A.br_tt_chg10>0.5))
A["cap"] = A.r.clip(upper=20)
B = A[A.both]
for lab, d in (("top30 both all", B), ("6/6", B[B.pts==6]), ("6/6 tb>=2", B[(B.pts==6)&(B.tb>=2)]), ("6/6 tb>=3", B[(B.pts==6)&(B.tb>=3)]),
               (">=5 tb>=3", B[(B.pts>=5)&(B.tb>=3)]), ("6/6 tb>=2 e21 exit", B[(B.pts==6)&(B.tb>=2)])):
    show(lab, d, "r_e21" if "e21" in lab else "r"); show(lab+" cap20", d, "cap")
d = B[(B.pts==6)&(B.tb>=2)]
print("per year 6/6 tb>=2:", d.groupby("year").r.agg(["mean","count"]).round(2).T.to_string())
print("open-overlap: share of 6/6 tb>=2 trades entered while an earlier one in the same stock was open:",
      round(1-len(positions(d))/len(d),2))
