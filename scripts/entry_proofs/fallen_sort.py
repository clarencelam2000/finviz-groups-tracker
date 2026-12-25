"""fallen_sort.py (step 12): ex-leaders at their first 200-day reclaim, by how much of its own drop the RS line (price / SPY) has won back.
"""
from core import *
import pq
e=pq.read(LG+"/next/edges/edge2_live_events.parquet"); e=e[e.exl==True].reset_index(drop=True)
assert (tick[e.j]==e.ticker.to_numpy()).all()
spy=C[tix["SPY"]]; RL=C/spy
f=[]
for j,t in zip(e.j,e.t):
    c=C[j,t-251:t+1]; p=int(np.nanargmax(c)); r=RL[j,t-251:t+1]; lo=np.nanmin(c[p:]); rl=np.nanmin(r[p:]); f.append(((c[-1]/lo-1)*100,(c[-1]-lo)/(c[p]-lo),(r[-1]/rl-1)*100,(r[-1]-rl)/(np.nanmax(r[:p+1])-rl),251-p,251-(p+int(np.nanargmin(c[p:])))))
e[["off_low","price_share","rsl_off_low","rsl_share","days_pk","days_low"]]=np.array(f)
e["rs"]=RS[e.j,e.t]; e["ext200"]=(C[e.j,e.t]/S200[e.j,e.t]-1)*100
# honest entry: next prior-day-high break within 20 sessions, 1 ATR stop (harsh same day) and prior-low stop from the file
k=e.pdh_bar.to_numpy(int); ok=k>0; j=e.j.to_numpy(); en=np.maximum(O[j,k],H[j,k-1]); a=A[j,k-1]
for x in ("s50a","t60","ch3"):
    R=sim(k,j,en,en-a,a,x)[0]; R=np.where(L[j,k]<=en-a,-1.,R); e["R1_"+x]=np.where(ok,R,np.nan)
s2=L[j,k-1]; R=sim(k,j,en,s2,a,"s50")[0]; e["Rpl"]=np.where(ok,np.where(L[j,k]<=s2,-1.,R),np.nan)
fut=np.array([np.nanmax(C[a_,b:b+253])/C[a_,b] if b+252<N else np.nan for a_,b in zip(j,e.t)]); e["x2"]=np.where(np.isfinite(fut),fut>=2,np.nan).astype(float)
for trig in ("ma200","rs80"):
    d=e[e.trig==trig]; print(trig,len(d))
    rows=[]
    for c in ("off_low","price_share","rsl_off_low","rsl_share","days_pk","days_low","rs","ext200","depth"):
        q=pd.qcut(d[c].rank(method="first"),5,labels=False)
        r=dict(fact=c)
        for z in range(5): r[f"q{z+1}"]=d.R1_s50a[q==z].mean()
        for z in (0,4): r[f"pl_q{z+1}"]=d.Rpl[q==z].mean(); r[f"t60_q{z+1}"]=d.R1_t60[q==z].mean(); r[f"x2_q{z+1}"]=d.x2[q==z].mean()*100
        for h in (1,2): m=d.half==h; r[f"hi-lo h{h}"]=d.R1_t60[m&(q>=3)].mean()-d.R1_t60[m&(q<=1)].mean()
        rows.append(r)
    tab(rows)
e.to_pickle(W/"fallen.pkl")

# ---- cut points, luck, best and worst names ----
e=pd.read_pickle(W/"fallen.pkl"); d=e[e.trig=="ma200"].copy(); d["k"]=d.pdh_bar.astype(int); d=d[d.k>0]
rng=np.random.default_rng(4)
for c in ("rsl_share","price_share"):
    print(c,d[c].quantile([.1,.25,.5,.75,.9]).round(2).tolist())
    rows=[]
    for a,b in ((-1,.2),(.2,.3),(.3,.4),(.4,.5),(.5,.6),(.6,.8),(.8,9)):
        u=d[(d[c]>a)&(d[c]<=b)]; r=dict(bin=f"{a}-{b}",**st(u.R1_s50a,u.k)); r["t60"]=u.R1_t60.mean(); r["pl"]=u.Rpl.mean(); r["x2"]=u.x2.mean()*100; rows.append(r)
    tab(rows)
    for th in (.4,.5,.6):
        m=(d[c]>=th).to_numpy(); 
        for x in ("R1_s50a","R1_t60","Rpl"):
            v=d[x].to_numpy(); ok=np.isfinite(v); g=v[m&ok].mean()-v[~m&ok].mean(); mo=pd.factorize(pd.to_datetime(d.date).dt.to_period("Q"))[0]
            L_=[]
            for z in range(500):
                p=m.copy(); 
                for q in np.unique(mo): i=np.flatnonzero(mo==q); p[i]=rng.permutation(m[i])
                L_.append(v[p&ok].mean()-v[~p&ok].mean())
            s=np.sort(v[m&ok]); yy=yrs[d.k]; w=sum(np.nanmean(v[m&(yy==y)])>np.nanmean(v[~m&(yy==y)]) for y in range(2018,2027) if (m&(yy==y)).sum()>4)
            print(c,th,x,"n",(m&ok).sum(),(~m&ok).sum(),"hi",v[m&ok].mean().round(2),"lo",v[~m&ok].mean().round(2),"luck% within quarter",(np.array(L_)>=g).mean()*100,"w/o best3",s[:-3].mean().round(2),"w/o b/w3",s[3:-3].mean().round(2),"years ahead",w,"h1/h2",[ (v[m&ok&h].mean()-v[~m&ok&h].mean()).round(2) for h in (yy<=2021,yy>=2022)])
# ---- by year, and without the April to June 2025 cluster ----
yy=yrs[d.k]; hi=(d.rsl_share>=.4).to_numpy(); q25=(d.date.astype(str).str[:7].isin(["2025-04","2025-05","2025-06"])).to_numpy()
for x in ("R1_s50a","R1_t60","Rpl"):
    v=d[x].to_numpy(); rows=[dict(what="year "+str(y),n_hi=int((hi&(yy==y)).sum()),hi=np.nanmean(v[hi&(yy==y)]) if (hi&(yy==y)).any() else np.nan,n_lo=int((~hi&(yy==y)).sum()),lo=np.nanmean(v[~hi&(yy==y)])) for y in range(2018,2027)]
    rows+=[dict(what="without Apr-Jun 2025",n_hi=int((hi&~q25).sum()),hi=np.nanmean(v[hi&~q25]),n_lo=int((~hi&~q25).sum()),lo=np.nanmean(v[~hi&~q25])),dict(what="  same, best 3 out of each side",hi=np.sort(v[hi&~q25])[:-3].mean(),lo=np.sort(v[~hi&~q25])[:-3].mean())]
    print(x); tab(rows)
