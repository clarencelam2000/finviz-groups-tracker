from r4lib import *
B = T[T.base & T.both & (T.rs_rank <= 30)].copy()
P = positions(B[B.pts>=5]).copy(); P["cap"]=P.r.clip(upper=20)
F={"rs":"ge","stop_pct":"ge","tt_streak":"le","br_tt_chg10":"ge"}
res=[]
for Y in range(2020,2027):
    tr=P[P.year<Y]; te=P[P.year==Y].copy(); te["tb"]=0; cuts={}
    for c,side in F.items():
        best=None
        for q in np.linspace(.2,.8,13):
            cut=tr[c].quantile(q); m=(tr[c]>=cut) if side=="ge" else (tr[c]<=cut)
            if not .3<m.mean()<.85: continue
            g=tr.cap[m].mean()-tr.cap[~m].mean()
            if best is None or g>best[0]: best=(g,cut)
        cuts[c]=round(best[1],2); te["tb"]+=((te[c]>=best[1]) if side=="ge" else (te[c]<=best[1])).astype(int)
    a=te[te.tb>=2]; b=te[te.tb<2]; res.append((a,b))
    print(Y,cuts,f"tb>=2 {a.r.mean():+.2f}/{a.cap.mean():+.2f} n{len(a)} | tb<2 {b.r.mean():+.2f}/{b.cap.mean():+.2f} n{len(b)}")
A=pd.concat([r[0] for r in res]); Bb=pd.concat([r[1] for r in res])
print("pooled tb>=2",round(A.r.mean(),2),round(A.cap.mean(),2),len(A),"| tb<2",round(Bb.r.mean(),2),round(Bb.cap.mean(),2),len(Bb))
# six-pt 6/6 alone walk-forward reference and 'young' only
for Y in range(2020,2027):
    te=P[P.year==Y]; s6=te[te.pts==6]
    print(Y,"6/6",f"{s6.r.mean():+.2f} n{len(s6)}","5/6",f"{te[te.pts==5].r.mean():+.2f}")
