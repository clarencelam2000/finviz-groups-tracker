import sys; sys.path.insert(0,'/tmp/rev2/code')
import playbook as P, re, time
from account import *
P.setup(); W=P.W; wash=P.wash; sg=P.sg; base=P.base; T0=P.T0; names=W.m['names']; dates=W.dates; grs=P.grs
# timing fix: QQQ parked cash earns overnight before trades, open->close after
src=open('/tmp/rev2/code/account.py').read(); a=src.index('@njit(cache=True)\ndef basket'); b=src.index('@njit(cache=True)\ndef swing'); s=src[a:b]
s=s.replace('def basket(O, C, sig, key, last, gate, rf, q, ','def basket2(O, C, sig, key, last, gate, rf, q, qo, ').replace('cash *= (q[t] / q[t - 1]) if park == 1','cash *= (qo[t] / q[t - 1]) if park == 1').replace('        # close: mark, exits for tomorrow\n','        if park == 1: cash *= q[t] / qo[t]\n        # close: mark, exits for tomorrow\n').replace('@njit(cache=True)','@njit')
exec(s)
qo=W.O[:,names.index('QQQ')].astype(float)
iw=W.C[:,names.index('IWM')].astype(float)
def run2(sig,gate,key=None,nmax=20,hold=252,park=1,cost=15.,C=None,O=None,last=None,q=None,qo_=None):
    return (*basket2(W.O if O is None else O,W.C if C is None else C,sig,W.z if key is None else key,W.last if last is None else last,gate.astype(float),W.rf,W.q if q is None else q,qo if qo_ is None else qo_,W.C,W.ones,T0,W.T,nmax,hold,1,5,0,0.,0.,-1,0.,.33,park,0,cost,21,0),T0,W.T)
def pr(tag,r): x=P.row(tag,r); print(f"{tag:58s} all {x['cagr_all']:6.2f} dd {x['dd_all']:6.1f} sh {x['sharpe_all']:.2f} beta {x['beta_all']:.2f} al {x['alpha_all']:5.2f}| h1 {x['cagr_h1']:6.2f} sh {x['sharpe_h1']:.2f} al {x['alpha_h1']:5.2f} | h2 {x['cagr_h2']:6.2f} sh {x['sharpe_h2']:.2f} al {x['alpha_h2']:5.2f} dd {x['dd_h2']:5.1f}",flush=True); return x
if __name__=='__main__':
    pr('QQQ',P.index(W.q)); t=time.time(); r=W.run(gate=wash,sig=sg,nmax=20,hold=252,park=1); pr('base',r); print(time.time()-t); r2=run2(sg,wash); pr('base, QQQ timing fixed',r2)
    for n in (10,30): pr(f'orig {n}',W.run(gate=wash,sig=sg,nmax=n,hold=252,park=1)); pr(f'fixed {n}',run2(sg,wash,nmax=n))
    g=lambda k:np.random.default_rng(k).random(W.C.shape).astype(np.float32)
    # random order among eligible (fixed)
    v=[P.row('x',run2(sg,wash,key=g(k))) for k in range(25)]; print('random order of list, fixed: all/h1/h2 median',np.median([[x['cagr_all'],x['cagr_h1'],x['cagr_h2']] for x in v],axis=0), 'ahead',np.mean([x['cagr_all']>15.56 for x in v]),np.mean([x['cagr_h1']>13.75 for x in v]))
    # simple alternatives on same switch
    vol=W.F('vol'); RS=W.F('RS'); liq=W.F('liq').astype(bool); off=W.F('off')
    for nm,sig in (('RS90+ in top40 groups, random',liq&(RS>=90)&(grs>=.6)),('RS90+ any group, random',liq&(RS>=90)),('gate names, vol>=2.49, top40 grp, random',(W.pts>=0)&(vol>=2.4889)&(grs>=.6)),('gate, vol>=2.49 & RS>=70, top40, random',(W.pts>=0)&(vol>=2.4889)&(RS>=70)&(grs>=.6)),('gate vol>=2.49 & 61% off low, top40',(W.pts>=0)&(vol>=2.4889)&(off>=60.9)&(grs>=.6)),('any liquid vol>=2.49, top40, random',liq&(vol>=2.4889)&(grs>=.6)),('any liquid RS70+ vol>=2.49 top40',liq&(RS>=70)&(vol>=2.4889)&(grs>=.6))):
        v=[P.row('x',run2(sig,wash,key=g(k))) for k in range(8)]; print(f'{nm:45s}',{c:round(np.median([x[c] for x in v]),2) for c in ('cagr_all','dd_all','sharpe_all','beta_all','alpha_all','cagr_h1','cagr_h2','sharpe_h2')},flush=True)
    # index on switch: each slot-day -> hold 252 sessions after last ON: exposure = same share invested as playbook (gross)
    gr=r2[2]; qr=np.r_[0,W.q[1:]/W.q[:-1]-1]; ir=np.r_[0,iw[1:]/iw[:-1]-1]; rfd=np.r_[0,W.rf[:-1]/252]; gl=np.r_[0,gr[:-1]]
    def ix(rr): return P.index(np.cumprod(1+rr))
    pr('IWM at the playbook exposure, rest QQQ',ix(gl*ir+(1-gl)*qr))
    for L in (1.5,2,3): pr(f'{L}x QQQ at the playbook exposure, rest QQQ',ix(gl*(L*qr-(L-1)*(rfd+.01/252))+(1-gl)*qr))
    onh=pd.Series(wash.astype(float)).rolling(252,min_periods=1).max().shift(1).fillna(0).to_numpy()
    onl=np.r_[0,wash[:-1].astype(float)]
    for L in (1.5,2,3): pr(f'{L}x QQQ for a year after ON, else 1x',ix(np.where(onh>0,L*qr-(L-1)*(rfd+.01/252),qr)))
    for L in (2,): pr(f'{L}x QQQ only while ON',ix(np.where(onl>0,L*qr-(L-1)*(rfd+.01/252),qr)))
    print('avg gross',gr[T0:].mean())
