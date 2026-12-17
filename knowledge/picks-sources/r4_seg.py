from r4lib import *
A = T[T.base & (T.rs_rank <= 30)].copy()
A["tb"]=((A.rs>=99).astype(int)+(A.stop_pct>=3.4)+(A.tt_streak<47)+(A.br_tt_chg10>0.5))
up = A.t_my_up; uof = A.t_up_or_ftd
seg = np.select([up&uof, (~up)&uof, up&(~uof)], ["both","ftd_only","my_up_only"], "neither")
A["seg"]=seg
trouble = (A.w_SPY==4)|(A.w_QQQ==4); A["trouble_any"]=trouble; A["trouble_both"]=(A.w_SPY==4)&(A.w_QQQ==4)
print("segments, all checklist scores, positions within segment")
for s in ("both","ftd_only","my_up_only","neither"):
    show(f"{s} all", positions(A[A.seg==s])); show(f"{s} score>=5", positions(A[(A.seg==s)&(A.pts>=5)])); show(f"{s} 6/6", positions(A[(A.seg==s)&(A.pts==6)]))
for lab,m in (("webster trouble either",A.trouble_any),("webster trouble both",A.trouble_both),("no trouble",~A.trouble_any)):
    show(lab+" all", positions(A[m])); show(lab+" score>=5", positions(A[m&(A.pts>=5)]))
print("webster codes SPY x outcomes (score>=5):")
for k,g in A[A.pts>=5].groupby("w_SPY"): show(f"SPY webster {k}", positions(g))
for k,g in A[A.pts>=5].groupby("w_QQQ"): show(f"QQQ webster {k}", positions(g))
print("\n6/6 tb>=2 both market per year")
S=positions(A[(A.seg=="both")&(A.pts==6)&(A.tb>=2)])
show("6/6 tb>=2",S); show("6/6 tb>=2 ex2020",S[S.year!=2020]); show("6/6 tb>=2 cap20",S.assign(r=S.r.clip(upper=20)))
print(S.groupby("year").r.agg(["mean","median","count"]).round(2))
S5=positions(A[(A.seg=="both")&(A.pts>=5)&(A.tb>=2)]); show("score>=5 tb>=2 ex2020",S5[S5.year!=2020])
S6=positions(A[(A.seg=="both")&(A.pts==6)]); show("6/6 ex2020",S6[S6.year!=2020])
print("\nexamples: top 3 per year, 6/6 both, positions")
for y,g in S6.groupby("year"):
    print(y, "; ".join(f"{r.sym} {str(r.date)[:10]} {r.setup} {r.r:+.1f}R hold {int(r.hold)}" for r in g.nlargest(3,"r").itertuples()))
    print("   worst:", "; ".join(f"{r.sym} {str(r.date)[:10]} {r.r:+.1f}R" for r in g.nsmallest(2,"r").itertuples()))
