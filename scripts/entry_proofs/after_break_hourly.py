"""after_break_hourly.py (step 6): the same groups on hourly fills, five stops, prior-day-high break and U&R.
"""
from walk import *
X=pd.read_pickle(W/"trig15.pkl"); X=X[(X.k>=HD0)].reset_index(drop=True)
rows=[]
for nm,kind in (("pdh",0),("ur",1)):
    z=X[X.nm==nm] if nm=="pdh" else X[X.nm=="any"]
    k,j=z.k.to_numpy(),z.j.to_numpy()
    if nm=="ur": m=L[j,k]<L[j,k-1]; z=z[m]; k,j=k[m],j[m]
    lv=H[j,k-1] if kind==0 else L[j,k-1]
    for sk in range(5):
        T=trades(k,j,lv,kind,sk); T.index=z.index; Y=pd.concat([z[["e","k","j","d","op","rec","rs","ab50p","green"]],T],axis=1); Y.to_pickle(W/f"h_{nm}_{sk}.pkl")
        if sk==0: print(nm,"events",len(Y),"hourly usable",Y.ok.mean().round(3),"filled",Y[Y.ok==1].en.notna().mean().round(3))
        Y=Y[Y.en.notna()]
        cb=(Y.op==1)&(Y.d>=21)&(Y.rec>=.5)
        for lab,m in (("days 1-20",Y.d<=20),("days 21-120",Y.d>=21),("  >50d",(Y.d>=21)&Y.ab50p),("  <50d",(Y.d>=21)&~Y.ab50p),("  comeback",cb),("  comeback RS70",cb&(Y.rs>=70)),("  open, <half back",(Y.op==1)&(Y.d>=21)&(Y.rec<.5)),("  open,<half,RS<50",(Y.op==1)&(Y.d>=21)&(Y.rec<.5)&(Y.rs<50))):
            u=Y[m]; r=dict(entry=nm,stop=SN[sk],grp=lab,n=len(u),sameday=u.sd.mean()*100,w=u.w.median())
            for x in ("s50","s50a","t60"): r[x]=u["R_"+x].mean()
            f=u.groupby("e").head(1); r["first_s50a"]=f.R_s50a.mean(); r["first_t60"]=f.R_t60.mean(); r["nf"]=len(f)
            yy=yrs[u.k]
            for y in (2024,2025,2026): r[f"t60_{y}"]=u.R_t60[yy==y].mean()
            s=np.sort(u.R_t60.dropna()); r["t60_x3"]=s[:-3].mean(); r["win"]=(u.R_t60>0).mean()*100
            rows.append(r)
tab(rows)
