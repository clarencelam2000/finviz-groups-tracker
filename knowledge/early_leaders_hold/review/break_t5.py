import sys; sys.path.insert(0,'/tmp/rev2/code')
from t1 import *
from episodes import episodes
X=np.load('/tmp/rev2/sweep_eq.npy').astype(float); cfg=pd.read_pickle('/tmp/rev2/cfg.pkl'); q=W.q/W.q[T0-1]
R=np.zeros_like(X); R[:,1:]=X[:,1:]/X[:,:-1]-1; qr=np.r_[0,W.q[1:]/W.q[:-1]-1]; R[:,:T0]=0
LX=np.log1p(R)-np.log1p(qr); yrs=dates.year
ba=cfg.index((.35,126,'q200',252,.6))
full=[P.stats(X[i]/X[i][T0],dates,T0,W.T,W.rf,W.q) for i in range(len(cfg))]; ca=np.array([s['cagr'] for s in full]); sh=np.array([s['sharpe'] for s in full])
print('grid CAGR median %.1f, share>QQQ %.2f, base pct rank cagr %.3f sharpe %.3f; best'%(np.median(ca),(ca>15.56).mean(),(ca<ca[ba]).mean(),(sh<sh[ba]).mean()),cfg[ca.argmax()],ca.max())
h1=np.array([P.stats(X[i]/X[i][T0],dates,T0,W.T,W.rf,W.q,None,'2018-01-01')['cagr'] for i in range(len(cfg))]); print('grid h1 median %.1f share>QQQ %.2f base rank %.3f'%(np.median(h1),(h1>13.75).mean(),(h1<h1[ba]).mean()))
D=pd.DataFrame(cfg,columns='th w turn hold grp'.split()).assign(all=ca,h1=h1,sh=sh)
for k in ('th','w','turn','hold','grp'): print(D.groupby(k)[['all','h1','sh']].median().round(2).T.to_string())
fw=lambda idx: (idx==0)
def wf(first,crit,grp=None,avg=1):
    ok=np.array([True if grp is None else (c[2]=='q200' and c[3]==252 and (grp<0 or c[4]==grp)) for c in cfg]); out=np.zeros(W.T); pick=[]
    a0=dates.searchsorted(pd.Timestamp(f'{first}-01-01'))
    for y in range(first,2027):
        d=np.where(yrs==y)[0]; tr=slice(T0+1,d[0])
        if crit=='cagr': s=LX[:,tr].sum(1)
        else: ex=R[:,tr]-W.rf[None,tr]/252; s=ex.mean(1)/ex.std(1)
        s=np.where(ok,s,-9); b=np.argsort(-s)[:avg]; out[d]=R[b][:,d].mean(0); pick.append((y,)+cfg[b[0]])
    e=np.cumprod(1+out[a0:]); n=len(e)/252; f=lambda z:(np.prod(1+z)**(252/len(z))-1)*100
    rr=out[a0:]; sr=lambda z:(z-W.rf[a0:]/252).mean()/z.std()*252**.5
    p18=dates.searchsorted(pd.Timestamp('2018-01-01'))
    print(f'WF from {first} by {crit} top{avg}: {f(rr):.2f} | fixed base {f(R[ba,a0:]):.2f} | QQQ {f(qr[a0:]):.2f} | sharpe {sr(rr):.2f}/{sr(R[ba,a0:]):.2f}/{sr(qr[a0:]):.2f} | to 2017 {f(out[a0:p18]):.2f} vs QQQ {f(qr[a0:p18]):.2f} | 2018+ {f(out[p18:]):.2f} vs {f(qr[p18:]):.2f}')
    if avg==1: print('   picks',[(p[0],)+p[1:] for p in pick][::2])
W2=(D.turn=='q200')&(D.hold==252)
for g in (.5,.6,.7): z=D[W2&(D.grp==g)]; print('neighbourhood q200,252,grp',g,z[['all','h1','sh']].quantile([0,.25,.5,.75,1]).round(2).to_string())
for f0 in (2010,):
    for cr in ('cagr','sharpe'):
        for av in (1,20): wf(f0,cr,avg=av)
print('--- structure fixed: q200, hold 252; choose th,w,grp'); [wf(2010,c,grp=-1,avg=a) for c in ('cagr','sharpe') for a in (1,5)]; print('--- also grp fixed .6'); [wf(2010,c,grp=.6,avg=a) for c in ('cagr','sharpe') for a in (1,5)]
eps=episodes(wash,T0); bl=[T0]+[a for a,_ in eps[1:]]+[W.T]
B=np.array([[LX[i,bl[k]:bl[k+1]].sum() for k in range(len(eps))] for i in range(len(cfg))]); hold=[]
for k in range(len(eps)): i=(B.sum(1)-B[:,k]).argmax(); hold.append(B[i,k]); print('LOEO',dates[bl[k]].date(),cfg[i],round(B[i,k]*100,1),'base',round(B[ba,k]*100,1))
n=(W.T-T0)/252; print('LOEO CAGR %.2f, in-sample best %.2f, base %.2f, QQQ 15.56'%((np.exp(sum(hold)/n+np.log(1.1556))-1)*100,ca.max(),ca[ba]), 'positive',sum(np.array(hold)>0))
# swing worst-case same day + stop widths
E=pd.read_parquet('/tmp/el/entries_wide.parquet'); E=E[(E.pdh_bar>=0)&wash[E.t]&(E.pts>=5)].drop_duplicates(['j','pdh_bar']); k=E.pdh_bar.to_numpy(int); j=E.j.to_numpy(int)
p=np.maximum(W.O[k,j],W.H[k-1,j]); d=(p-W.L[k-1,j])/p*100; A=W.atr(); E['w']=d; E['watr']=(p-W.L[k-1,j])/A[k-1,j]; E['R']=E.pdh_st_prior_low_x_s50; E['n']=[names[x] for x in j]; E['d']=dates[k]
print(E.nlargest(12,'R')[['n','d','w','watr','R','pdh_st_7pct_x_s50']].round(2).to_string()); print('R winsor 20', E.R.clip(upper=20).mean().round(2),'clip50',E.R.clip(upper=50).mean().round(2))
# deflate: names 'gone' among flagged
print('ann. rate of gone names in gate 2025-01..: flagged rows ending within 252')
E2=pd.read_parquet('/tmp/el/events_wide.parquet'); print(E2.groupby([E2.yr,'flag']).gone.mean().unstack().mul(100).round(1).tail(6))
