from r4lib import *
B = T[T.base & T.both & (T.rs_rank <= 30)].copy()
B["tb"] = ((B.rs>=99).astype(int)+(B.stop_pct>=3.4)+(B.tt_streak<47)+(B.br_tt_chg10>0.5))
P = positions(B[B.pts>=5]).copy(); P["cap"]=P.r.clip(upper=20)
print("per-year, pts>=5 positions: tb>=2 vs tb<2  (mean R, cap20, n)")
for y,g in P.groupby("year"):
    a=g[g.tb>=2]; b=g[g.tb<2]
    print(y, f"hi {a.r.mean():+.2f} {a.cap.mean():+.2f} n{len(a):3d} | lo {b.r.mean():+.2f} {b.cap.mean():+.2f} n{len(b):3d}")
# walk-forward: for test year Y, choose 2 single-feature filters on years<Y (each keeps >=50% of train), apply to Y
feats=[c for c in P.columns if c not in {"sym","j","setup","rs_rank","stop_atr","e9_up","e21_up","r","hold","why","r_e21","date","year","industry","exit_j","pts","base","both","first21","cap","tb"} and not c.startswith("t_") and P[c].dtype!=object]
def best(train, used):
    out=[]
    for c in feats:
        if c in used: continue
        x=train[c].astype(float)
        for q in (.2,.33,.5):
            for side in ("ge","le"):
                cut=x.quantile(1-q if side=="ge" else q) if False else x.quantile(q if side=="ge" else 1-q)
                m=(x>=cut) if side=="ge" else (x<=cut)
                if m.mean()<.5 or m.mean()>.9: continue
                out.append((train.cap[m].mean()-train.cap.mean(),c,side,cut))
    return max(out)
tot=[]
for Y in range(2020,2027):
    tr=P[P.year<Y]; te=P[P.year==Y]; used=set(); m_tr=pd.Series(True,index=tr.index); m_te=pd.Series(True,index=te.index); picks=[]
    for k in range(2):
        g,c,side,cut=best(tr[m_tr],used); used.add(c); picks.append(f"{c}{'>=' if side=='ge' else '<='}{cut:.2f}")
        m_tr&=(tr[c]>=cut) if side=="ge" else (tr[c]<=cut); m_te&=(te[c]>=cut) if side=="ge" else (te[c]<=cut)
    a=te[m_te]; b=te[~m_te]; tot.append((Y,a,b))
    print(Y, picks, f"kept {a.r.mean():+.2f}/{a.cap.mean():+.2f} n{len(a)} | dropped {b.r.mean():+.2f}/{b.cap.mean():+.2f} n{len(b)}")
A=pd.concat([t[1] for t in tot]); Bd=pd.concat([t[2] for t in tot])
print("WF pooled kept", round(A.r.mean(),2), round(A.cap.mean(),2), len(A), "dropped", round(Bd.r.mean(),2), round(Bd.cap.mean(),2), len(Bd))
