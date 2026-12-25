"""sizing_paths.py (step 11): the published accounts reproduced, then 150 random versions of every rule. About 3 minutes.
"""
from account import *
X=pd.read_pickle(W/"lab30f.pkl").sort_values(["k","rk1","rs_prev"],ascending=[True,True,False]).reset_index(drop=True)
rows=[]
for r in (.001,.002,.003,.004,.005): rows.append(dict(rule=f"flat {r*100:.1f}%",**go(X,r)))
b=X.lead_above50>=65; rows.append(dict(rule="breadth65 .5/.2",**go(X,np.where(b,.005,.002))))
rows.append(dict(rule="pts>=5 .5/.1",**go(X,np.where(X.pts>=5,.005,.001))))
tab(rows)

# ---- 150 versions ----
X=pd.read_pickle(W/"lab30f.pkl").sort_values(["k","rk1"]).reset_index(drop=True)
def trail_med(v,n=250):  # threshold known at the time: median of the fact over the prior 250 signals
    return pd.Series(v).rolling(n,min_periods=100).median().shift(1).to_numpy()
R={}
def two(name,m,lo=.002,hi=.005):
    m=np.asarray(m); R[name]=np.where(m==1,hi,np.where(m==0,lo,(lo+hi)/2))
def cond(v,thr): v=np.asarray(v,float); return np.where(np.isfinite(v)&np.isfinite(thr),(v>=thr).astype(float),np.nan)
R["flat .5"]=np.full(len(X),.005); R["flat .3"]=np.full(len(X),.003); R["flat .2"]=np.full(len(X),.002)
for t in (50,55,60,65,70,75,80): two(f"breadth>={t}",cond(X.lead_above50,np.full(len(X),t)))
two("breadth 3tier",np.where(X.lead_above50>=65,1,np.where(X.lead_above50>=50,2,0))); R["breadth 3tier"]=np.where(X.lead_above50>=65,.005,np.where(X.lead_above50>=50,.003,.002))
two("breadth trail-med",cond(X.lead_above50,trail_med(X.lead_above50)))
two("QQQ>200d",X.q200); two("vix<=20",X.vix<=20); two("liq>=50",X.liq_above50>=50)
two("pts>=5",X.pts>=5); two("pts>=5 .1",X.pts>=5,.001); two("rank<=10",X.rk1<=10); two("ind#1",X.ind_rank==1); two("pts5 & breadth65",(X.pts>=5)&(X.lead_above50>=65)); R["pts5+breadth65 pts"]=np.array([.002,.0035,.005])[((X.pts>=5).astype(int)+(X.lead_above50>=65).astype(int)).to_numpy()]
for f in ("ent_mR10","ent_mR20","ent_win20","ent_mR50","r10_mR10","r10_mR20","r10_mR50","r10_win20","d5_win","wk_win","str_mR10","str_mR20"):
    c=cond(X[f],trail_med(X[f])); two(f+" hot",c); two(f+" cold",1-c)
rng=np.random.default_rng(7); P=[]
for z in range(150):
    keep=rng.random(len(X))<.8; o=np.lexsort((rng.random(len(X)),X.k.to_numpy())); P.append((o,keep[o]))
res={}
for nm,r in R.items():
    q=[go(X.iloc[o],r[o],use=k) for o,k in P]; res[nm]=pd.DataFrame(q)
F=res["flat .5"]; grid={a:res["flat "+a] for a in (".5",".3",".2")}
rows=[]
for nm,d in res.items():
    av=R[nm].mean()*100
    f=grid[min(grid,key=lambda a:abs(float(a)-av))]
    rows.append(dict(rule=nm,avgr=av,CAGR=d.CAGR.median(),DD=d.DD.median(),MAR=d.MAR.median(),M1=d.M1.median(),M2=d.M2.median(),C1=d.C1.median(),C2=d.C2.median(),
      beat=(d.MAR>F.MAR).mean()*100,beat1=(d.M1>F.M1).mean()*100,beat2=(d.M2>F.M2).mean()*100,beatC=(d.CAGR>F.CAGR).mean()*100,m_beat=(d.MAR>f.MAR).mean()*100,m1=(d.M1>f.M1).mean()*100,m2=(d.M2>f.M2).mean()*100))
import pickle; pickle.dump(res,open(W/"s4c.pkl","wb"))
tab(rows)
