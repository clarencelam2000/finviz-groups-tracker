import sys; sys.path.insert(0,'/tmp/rev2/code')
from t1 import *
# swing worst case + same cost; and 'swing entries held a year' ; survivorship: names gone; shares split mismatch
on=np.full(W.C.shape,999,np.int16); cur=np.full(W.N,999,np.int16)
for t in range(W.T):
    cur=np.minimum(cur+1,999)
    if wash[t]: cur[sg[t]]=0
    on[t]=cur
A=W.atr()
for sk in (0,2):
    for cost in (5.,15.):
        for worst in (0,1):
            r=swing(W.O,W.H,W.L,W.C,A,on,W.z,W.last,W.g1,W.rf,W.q,W.ma(50),T0,W.T,20,sk,.005,.25,1.0,1,cost,.02,worst); pr(f'swing stop{sk} risk .5 cost{cost} worst{worst} R {r[4][:,3].mean():.2f}',(*r,T0,W.T))
# what if switch off -> list only, on 2x etc; combos missed: playbook + pts>=4, and combine with group pct .7-.9
g=lambda k:np.random.default_rng(k).random(W.C.shape).astype(np.float32)
for nm,s in (('4+ pts, grp .6',(W.pts>=4)&(grs>=.6)),('5+ pts grp .7',base&(grs>=.7)),('5+ pts grp .8',base&(grs>=.8))):
    v=[P.row('x',run2(s,wash,key=g(k))) for k in range(8)]; print(nm,{c:round(float(np.median([x[c] for x in v])),2) for c in ('cagr_all','sharpe_all','cagr_h1','sharpe_h1','cagr_h2','sharpe_h2')})
# shares vs splits: market cap jumps on split dates
S=np.load('/tmp/el/wide_SHR.npy'); C0=np.load('/tmp/el/wide_C.npy'); Cf=pd.DataFrame(C0).ffill(limit=5).to_numpy()
fl=sg&wash[:,None]; mc=S*Cf; print('flag rows on: share count missing',np.isnan(mc[fl]).mean().round(3),'by era',np.isnan(mc[:3700][fl[:3700]]).mean().round(3))
# future share look-ahead: lag shares 45 sessions
S2=np.full_like(S,np.nan); S2[45:]=S[:-45]; mc2=S2*Cf; print('flag rows that fail $1B with 45-session-lagged shares',((mc2[fl]<1e9)&(mc[fl]>=1e9)).mean().round(4))
ss=np.abs(np.log(S[1:]/S[:-1])); big=(ss>np.log(1.9)); print('share jumps >1.9x',int(big.sum()), 'in flagged names (252 before/after ignored)',int(big[:,fl.any(0)].sum()))
r=run2(sg&~(mc2<1e9),wash); pr('lagged shares',r)
# drop top names check on 2025: hist
lg=pd.DataFrame(run2(sg,wash)[4],columns='j te tx inv out why E'.split()); lg['pl']=(lg.out-lg.inv)/lg.E; lg['n']=[names[int(j)] for j in lg.j]; lg['d']=dates[lg.te.astype(int)]; lg['ret']=lg.out/lg.inv-1
print(lg.nlargest(10,'pl')[['n','d','ret','pl']].round(2).to_string()); print('mean ret trimmed by year',lg.groupby(lg.d.dt.year).ret.agg(['size','mean','median']).round(2).T.to_string())
s2=sg.copy(); k=dates.searchsorted(pd.Timestamp('2025-01-01')); g2=wash.copy(); g2[k:]=False; 
e=run2(sg,g2); x=P.stats(e[0],dates,T0,W.T,W.rf,W.q,None,'2025-05-01'); y=P.stats(W.q/W.q[T0],dates,T0,W.T,W.rf,W.q,None,'2025-05-01'); print('2003 to Apr 2025: playbook',round(x['cagr'],2),round(x['sharpe'],2),'QQQ',round(y['cagr'],2),round(y['sharpe'],2))
