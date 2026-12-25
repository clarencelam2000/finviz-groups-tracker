import sys; sys.path.insert(0,'/tmp/rev2/code')
from t1 import *
from episodes import episodes
from scipy import stats as st
eps=episodes(wash,T0)
def nw(y,X,L=21):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; u=(y-X@b)[:,None]*X; S=u.T@u
    for l in range(1,L+1): G=u[l:].T@u[:-l]; S+=(1-l/(L+1))*(G+G.T)
    A=np.linalg.inv(X.T@X); V=A@S@A; return b,b/np.sqrt(np.diag(V))
r2=run2(sg,wash); e=r2[0]; r=np.r_[0,e[1:]/e[:-1]-1]; qr=np.r_[0,W.q[1:]/W.q[:-1]-1]; f=np.r_[0,W.rf[:-1]/252]
i18=dates.searchsorted(pd.Timestamp('2018-01-01'))
for lab,a,b in (('all',T0+1,W.T),('03-17',T0+1,i18),('18-26',i18,W.T)):
    y=(r-f)[a:b]; X=np.c_[np.ones(b-a),(qr-f)[a:b]]; bb,t=nw(y,X); print(lab,'alpha %.2f%% t %.2f beta %.2f'%(bb[0]*25200,t[0],bb[1]))
# excess by episode block
xs=np.log(e)-np.log(W.q); bl=[a for a,_ in eps]+[W.T-1]
print('log excess per block', [(str(dates[bl[i]].date()),round(float(xs[bl[i+1]]-xs[bl[i]])*100,1)) for i in range(len(eps))],'total',round((xs[-1]-xs[T0])*100,1))
# episode table tests (names equal weighted)
E=pd.read_csv('/mnt/project-files/early-leaders/out/episodes.csv'); d=E.list-E.qqq; print('ep excess vs QQQ mean %.1f median %.1f t %.2f'%(d.mean(),d.median(),st.ttest_1samp(d,0)[0]),d.round(1).tolist()); d=E.list-E.rest_gate; print('vs rest',d.mean().round(1),st.ttest_1samp(d,0)[0].round(2))
dm=E['median']-E.qqq; print('median name - QQQ',dm.round(1).tolist())
# controls: no switch, placebo switch timing
on=wash[T0:].mean(); pr('list+group, no switch, park QQQ',run2(sg,np.ones(W.T)))
pr('list+group, only when switch is OFF',run2(sg,~wash)); pr('list+group, any QQQ>200d',run2(sg,P.q200)); pr('washout only, no QQQ>200d',run2(sg,(P.m.uni200.rolling(126).min()<=.35).to_numpy()))
L=W.T-T0; v=[]
for s in range(150,L-150,190):
    g=wash.copy(); g[T0:]=np.roll(wash[T0:],s); x=P.row('x',run2(sg,g)); v.append((x['cagr_all'],x['cagr_h1'],x['cagr_h2']))
v=np.array(v); print('placebo shifted switch n',len(v),'median',np.median(v,axis=0).round(2),'p90',np.quantile(v,.9,axis=0).round(2),'share >= base',(v>=np.array([21.48,16.21,30.82])).mean(0).round(2))
# failure stress: kill bought names at random with annual hazard p (delist at -100%/-70%)
key0=W.z; rng=np.random.default_rng(1); H=np.zeros(W.T)
for haz in (.01,.02,.03,.05,.08):
    v=[]
    for k in range(6):
        lg=r2[4]; C2=W.C; # approximate: post-hoc: each position before 2018 loses all with prob haz*held yrs -> reduce log
        x=pd.DataFrame(lg,columns='j te tx inv out why E'.split()); x=x[x.te<i18]
        hit=rng.random(len(x))<haz*(x.tx-x.te)/252; C3=W.C.copy(); O3=W.O.copy()
        for y in x[hit].itertuples(): 
            c=int(rng.integers(int(y.te)+5,int(y.tx)+1)) if y.tx-y.te>10 else int(y.tx); C3[c:,int(y.j)]=C3[c-1,int(y.j)]*1e-3; O3[c:,int(y.j)]=C3[c:,int(y.j)]
        # NB later re-buys blocked by pts from real panel; price scale irrelevant
        z=P.row('x',run2(sg,wash,C=C3,O=O3)); v.append(z['cagr_h1'])
    print(f'pre-2018 total-loss hazard {haz:.0%}/yr: CAGR 03-17 mean {np.mean(v):.2f} vs QQQ 13.75',flush=True)
# observed delist outcomes where the panel has ended names: flagged names 2023+
x=pd.DataFrame(r2[4],columns='j te tx inv out why E'.split()); print('exits by why',x.why.value_counts().to_dict())
