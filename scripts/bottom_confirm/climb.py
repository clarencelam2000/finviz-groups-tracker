# ruff: noqa: B023, F841  (lambdas are used inside the loop iteration that defines them; kept as run)
"""BOTTOM-CONFIRM (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from a work folder holding
data/ (bottom_timer pickles from the research-data branch, breadth.parquet) and raw/extra_yahoo.pkl; paths are that folder's."""
# Combined scores (PLAN.md + addendum): greedy count score with restarts, sparse logistic, LightGBM; three nulls. Locked years unused.
import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
from multiprocessing import Pool
from sklearn.model_selection import GroupKFold
from calgroups import cal_groups
D=pd.read_parquet("data/rows.parquet").sort_values(["low_id","j"]).reset_index(drop=True)
D=D[(D.low_date<"2023-01-01")&D.held20.notna()].reset_index(drop=True)
SIG=[c for c in D.columns if len(c)>2 and c[1]=="_" and c[0] in "ABCDEFGHP"]
US=["^GSPC","^NDX","^RUT","^DJI"]; BP=["bounce_atr","j","depth","d50","d200"]
def litm(d,sigs):
    M=np.zeros((len(d),len(sigs)),np.float32)
    for i,s in enumerate(sigs):
        v=d[s]; M[:,i]=v.fillna(0).groupby(d.low_id).cummax().values
    return M
def fit(X,y,l2=1e-3,it=25):
    X1=np.c_[np.ones(len(X)),X]; w=np.zeros(X1.shape[1])
    for _ in range(it):
        p=1/(1+np.exp(-X1@w)); g=X1.T@(p-y)+l2*w; H=(X1*(p*(1-p))[:,None]).T@X1+l2*np.eye(len(w)); step=np.linalg.solve(H,g); w-=step
        if np.abs(step).max()<1e-6: break
    return w
def pred(w,X): return 1/(1+np.exp(-(np.c_[np.ones(len(X)),X]@w)))
def ll(p,y): p=np.clip(p,1e-4,1-1e-4); return -(y*np.log(p)+(1-y)*np.log(1-p))
class Setup:
    def __init__(s,d,sigs):
        s.d=d; s.y=d.held20.values.astype(float); B=d[BP].fillna(d[BP].median()).values; s.mu=B.mean(0); s.sd=B.std(0)+1e-9; s.B=(B-s.mu)/s.sd
        s.L=litm(d,sigs); s.sigs=sigs; s.folds=list(GroupKFold(5).split(d,groups=cal_groups(d)))
        s.base=s.cvll(None)
    def cvll(s,extra):
        tot=0.0
        for tr,te in s.folds:
            X=s.B if extra is None else np.c_[s.B,extra]
            w=fit(X[tr],s.y[tr]); tot+=ll(pred(w,X[te]),s.y[te]).sum()
        return tot/len(s.y)
    def gain(s,sel,L=None):
        L=s.L if L is None else L
        return s.base-s.cvll(L[:,sel].sum(1)[:,None]) if len(sel) else 0.0
def greedy(S,L=None,first=None,kmax=8,seed=0):
    rng=np.random.default_rng(seed); sel=[] if first is None else [first]; best=S.gain(sel,L)
    while len(sel)<kmax:
        cand=[i for i in range(len(S.sigs)) if i not in sel]; g=np.array([S.gain(sel+[i],L) for i in cand])
        if g.max()<=best+1e-5: break
        sel.append(cand[int(g.argmax())]); best=g.max()
    return sel,best
def climb(S,L=None,restarts=5,seed=0):
    rng=np.random.default_rng(seed); g1=np.array([S.gain([i],L) for i in range(len(S.sigs))]); top=np.argsort(-g1)[:12]
    firsts=[int(top[0])]+list(rng.choice(top[1:],restarts-1,replace=False))
    runs=[greedy(S,L,first=int(f),seed=seed) for f in firsts]; return max(runs,key=lambda r:r[1])
def shuffle_L(S,seed,mode):
    rng=np.random.default_rng(seed); d=S.d; L=S.L; out=np.zeros_like(L)
    key=d.mkt+"|"+(d.low_date.dt.year//10).astype(str)
    lows=d.groupby("low_id").indices; grp={}
    for lid,ix in lows.items(): grp.setdefault(key.iloc[ix[0]],[]).append(lid)
    for g,ids in grp.items():
        ids=sorted(ids,key=lambda k:d.low_date.iloc[lows[k][0]])
        perm=list(rng.permutation(ids)) if mode=="shuffle" else ids[10:]+ids[:10] if len(ids)>10 else ids[1:]+ids[:1]
        for a,b in zip(ids,perm):
            ia=lows[a]; ib=lows[b]; ja=d.j.values[ia]; jb=dict(zip(d.j.values[ib],ib))
            for r,jj in zip(ia,ja):
                src=jb.get(jj, ib[-1] if jj>d.j.values[ib[-1]] else ib[0]); out[r]=L[src]
    return out
def job(args):
    name,kind,seed=args; S=SETS[name]
    if kind=="real": sel,g=climb(S,seed=seed); return (name,kind,seed,g,[S.sigs[i] for i in sel])
    if kind in("shuffle","shift"): Ls=shuffle_L(S,seed,kind); sel,g=climb(S,Ls,seed=seed); return (name,kind,seed,g,[S.sigs[i] for i in sel])
def usable(d): return [s for s in SIG if d[s].notna().mean()>=0.8 and d[s].fillna(0).sum()>=10]
usd=D[D.mkt.isin(US)]
LONG=usd[usd.low_date<"2009-01-01"].reset_index(drop=True); MOD=usd[(usd.low_date>="2009-01-01")&(usd.low_date<"2016-01-01")].reset_index(drop=True)
SETS={"long":Setup(LONG,usable(LONG)),"modern":Setup(MOD,usable(MOD))}
if __name__=="__main__":
    print({k:(len(v.d),len(v.sigs),round(v.base,4)) for k,v in SETS.items()},flush=True)
    jobs=[(n,"real",0) for n in SETS]+[(n,k,s) for n in SETS for k in ("shuffle",) for s in range(1,21)]+[(n,"shift",s) for n in SETS for s in range(1,6)]
    with Pool(4) as P: res=P.map(job,jobs,chunksize=1)
    out={}
    for name in SETS:
        S=SETS[name]; real=[r for r in res if r[0]==name and r[1]=="real"][0]; k=len(real[4])
        sh=[r[3] for r in res if r[0]==name and r[1]=="shuffle"]; st=[r[3] for r in res if r[0]==name and r[1]=="shift"]
        rng=np.random.default_rng(7); rnd=[S.gain(list(rng.choice(len(S.sigs),k,replace=False))) for _ in range(200)]
        out[name]=dict(k=k,signs=real[4],gain=real[3],null_shuffle95=float(np.percentile(sh,95)),null_shuffle=sh,null_shift=st,null_shift_max=float(max(st)),null_random95=float(np.percentile(rnd,95)),base_ll=S.base)
        print(name,json.dumps({kk:v for kk,v in out[name].items() if kk not in("null_shuffle","null_shift")}),flush=True)
    json.dump(out,open("results/climb.json","w"),indent=1,default=float)
