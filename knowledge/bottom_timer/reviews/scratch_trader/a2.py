import sys; sys.path.insert(0,'/mnt/project-files/bottom-timer/code')
import os; os.chdir('/mnt/project-files/bottom-timer/code')
import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
d=pd.read_pickle('../data/yahoo_adj.pkl')
main=ensemble(json.load(open("../results/tune_major_s6.json"))[:10],frac=0.3)[0]
on=np.zeros(n,bool)
for t in main: on[t+1:t+21]=True   # 20 trading days after signal (decided at close t, so from t+1)
dd=f["dd252"].values
tick=['XLK','XLF','XLE','XLV','XLI','XLB','XLY','XLP','XLU','IWM','RSP','KRE','SPY']
rows=[]
for tk in tick:
    c=d['Close'][tk].reindex(idx).values; h=d['High'][tk].reindex(idx).values; l=d['Low'][tk].reindex(idx).values
    pc=np.r_[np.nan,c[:-1]]; atr=pd.Series(np.nanmax(np.vstack([h-l,abs(h-pc),abs(l-pc)]),0)).rolling(14).mean().values
    for t in np.flatnonzero(TEST)[1:]:
        if t+11>=n or np.isnan(c[t]) or np.isnan(l[t-1]): continue
        if l[t]<l[t-1] and c[t]>l[t-1]:   # undercut prior-day low, close back above it
            e=c[t]; stop=l[t]-0.1*atr[t]; risk=e-stop
            if risk<=0: continue
            fl=l[t+1:t+11]; hit=np.flatnonzero(fl<=stop)
            # exit: stop, else close at day 10
            R=-1.0 if len(hit) else (c[t+10]-e)/risk
            mfe=(np.nanmax(h[t+1:t+11])-e)/risk
            reg='on' if on[t] else ('dd5_off' if dd[t]<=-0.05 else 'normal')
            rows.append(dict(t=t,tk=tk,reg=reg,R=R,stopped=len(hit)>0,mfe=mfe))
r=pd.DataFrame(rows)
g=r.groupby('reg').agg(n=('R','size'),R_mean=('R','mean'),R_med=('R','median'),stop_rate=('stopped','mean'),win=('R',lambda x:(x>0).mean()),mfeR_med=('mfe','median'),p10=('R',lambda x:x.quantile(.1)),p90=('R',lambda x:x.quantile(.9)))
print(g.round(2))
print("share of test days on:",on[TEST].mean().round(3))
# index regime: SPX daily return on vs off within dd
rr=np.r_[np.diff(spx)/spx[:-1],np.nan]
for lab,mk_ in [('on',on&TEST),('dd5_off',(~on)&TEST&(dd<=-0.05)),('normal',(~on)&TEST&(dd>-0.05))]:
    x=rr[mk_]; x=x[~np.isnan(x)]; print(lab, len(x),'mean daily %.4f sd %.4f sharpe_ann %.2f worst %.3f'%(x.mean(),x.std(),x.mean()/x.std()*np.sqrt(252),x.min()))
# cluster bootstrap: cluster = calendar month
rows2=[]
r['m']=0

r['mo']=[idx[t].year*12+idx[t].month for t in r.t]
rng=np.random.default_rng(1)
def cb(df):
    ms=df.mo.unique(); out=[]
    gb={m:x.R.values for m,x in df.groupby('mo')}
    for _ in range(2000):
        pick=rng.choice(ms,len(ms)); out.append(np.concatenate([gb[m] for m in pick]).mean())
    return np.array(out)
a=cb(r[r.reg=='on']); b=cb(r[r.reg=='dd5_off']); c_=cb(r[r.reg=='normal'])
print('on-dd5off diff 90%% CI %.2f..%.2f ; P(diff>0)=%.2f'%(np.quantile(a-b,.05),np.quantile(a-b,.95),(a-b>0).mean()))
print('on-normal diff 90%% CI %.2f..%.2f ; P>0=%.2f'%(np.quantile(a-c_,.05),np.quantile(a-c_,.95),(a-c_>0).mean()))
print('months on',r[r.reg=='on'].mo.nunique())
