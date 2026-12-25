"""sizing_facts.py (step 10): recent-results counts by entry date, marked to the prior close, on the Lab's Top 30 U&R list -> W/lab30f.pkl.
"""
from core import *
import pq
X=pq.read(LG+"/next/sizing/trades_lab30.parquet"); X=X.sort_values(["k","rk1"]).reset_index(drop=True)
print(len(X),X.R.mean(),X.columns.tolist())
k=X.k.to_numpy(np.int64);j=X.j.to_numpy(np.int64);en=X.entry.to_numpy();stp=X.stop.to_numpy();at=X.atr.to_numpy();xi=X.xi.to_numpy(np.int64);R=X.R.to_numpy()
risk=en-stp+2*SLIP*at
def mtm(i,p):   # R so far at the close of session p for signals i (arrays)
    pp=np.minimum(p,xi[i]); m=(C[j[i],pp]-en[i]-2*SLIP*at[i])/risk[i]
    return np.where(p>=xi[i],R[i],m)
n=len(X); out={}
for N in (10,20,50,100):
    a=np.full(n,np.nan); w=np.full(n,np.nan)
    first=np.searchsorted(k,k,side="left")          # signals entered before today
    for q in range(n):
        c=first[q]
        if c>=N:
            i=np.arange(c-N,c); r=mtm(i,k[q]-1); a[q]=r.mean(); w[q]=(r>0).mean()
    out[f"ent_mR{N}"],out[f"ent_win{N}"]=a,w
f10=mtm(np.arange(n),k+10)
for N in (10,20,50,100):
    a=np.full(n,np.nan); w=np.full(n,np.nan); c0=np.searchsorted(k,k-10,side="left")
    for q in range(n):
        c=c0[q]
        if c>=N: r=f10[c-N:c]; a[q]=r.mean(); w[q]=(r>0).mean()
    out[f"r10_mR{N}"],out[f"r10_win{N}"]=a,w
wk=pd.DatetimeIndex(dates).isocalendar(); wk=(wk.year*100+wk.week).to_numpy()
for lab,fn in (("wk",lambda q:(wk[k]==wk[k[q]])&(k<k[q])),("d5",lambda q:(k<k[q])&(k>=k[q]-5)),("d10",lambda q:(k<k[q])&(k>=k[q]-10))):
    w=np.full(n,np.nan);a=np.full(n,np.nan)
    for q in range(n):
        lo=np.searchsorted(k,k[q]-11); i=np.arange(lo,first[q]); i=i[fn(q)[lo:first[q]]] if len(i) else i
        if len(i)>=3: r=mtm(i,k[q]-1); w[q]=(r>0).mean(); a[q]=r.mean()
    out[lab+"_win"],out[lab+"_mR"]=w,a
for c,v in out.items(): X[c]=v
X["ent_close10"]=X.str_mR10
X.to_pickle(W/"lab30f.pkl")
rows=[]
for c in list(out)+["str_win10","str_mR10","str_win20","str_mR20","lead_above50","liq_above50","vix"]:
    v=X[c]; q=pd.qcut(v.rank(method="first"),5,labels=False)
    r=dict(fact=c)
    for z in range(5): r[f"q{z+1}"]=X.R[q==z].mean()
    ic=v.corr(X.R.rank(),method="spearman") if False else np.corrcoef(v.rank()[v.notna()],X.R.rank()[v.notna()])[0,1]
    y=X.year
    for h,m in (("h1",y<=2021),("h2",y>=2022)): r["hi-lo_"+h]=X.R[m&(q>=3)].mean()-X.R[m&(q<=1)].mean()
    r["rho"]=ic; rows.append(r)
tab(rows)
