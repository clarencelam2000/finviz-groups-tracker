import numpy as np,pandas as pd,pickle,sys
m=pickle.load(open('/tmp/el/wide_meta.pkl','rb'));names=np.array(m['names']);d=m['dates'];T,N=6534,4020;ix={n:i for i,n in enumerate(names)}
C=np.load('/tmp/el/wide_C.npy').astype(float);O=np.load('/tmp/el/wide_O.npy').astype(float);TR=np.load('/tmp/el/wide_TR.npy').astype(float)
C[C<=0]=np.nan;O[O<=0]=np.nan
O=np.where(np.isfinite(O),O,np.nan);TC=C*TR;TO=O*TR
FC=pd.DataFrame(TC).ffill().to_numpy()
z=np.load('/tmp/rev1/sig_l.npz');LST=z['LST'];on=z['on'];Q=ix['QQQ'];qo,qc=TO[:,Q],TC[:,Q]
t0=np.searchsorted(d,pd.Timestamp('2003-01-02'))
def run(seed=0,LST=LST,on=on,slots=20,cost=.0015,hold=252,excl=(),start=t0,log=None):
  rng=np.random.default_rng(seed);qsh=1.0/qc[start-1];pos={};last={};eq=np.full(T,np.nan);n=0
  for t in range(start,T):
    e_open=qsh*qo[t]+sum(p[0]*(TO[t,i] if np.isfinite(TO[t,i]) else FC[t-1,i]) for i,p in pos.items());cash=0.
    for i in list(pos):
      if t-pos[i][1]>=hold or not np.isfinite(C[t:t+6,i]).any():
        px=TO[t,i] if np.isfinite(TO[t,i]) else FC[t-1,i]
        sh,b,bp=pos.pop(i);cash+=sh*px*(1-cost);last[i]=t
        if log is not None:log.append((names[i],d[b],d[t],px/bp-1,sh*px*(1-cost)-sh*bp))
    cash_q=qsh*qo[t]+cash
    if on[t-1] and len(pos)<slots:
      c=[i for i in np.where(LST[t-1])[0] if i not in pos and i not in excl and t-last.get(i,-999)>21 and np.isfinite(TO[t,i])]
      rng.shuffle(c)
      for i in c[:slots-len(pos)]:
        a=min(e_open/slots,cash_q)
        if a<=0.001*e_open:break
        pos[i]=(a*(1-cost)/TO[t,i],t,TO[t,i]);cash_q-=a;n+=1
    qsh=cash_q/qo[t]
    eq[t]=qsh*qc[t]+sum(p[0]*FC[t,i] for i,p in pos.items())
  return eq,n,pos
def st(e,a,b):
  i=np.where((d>=a)&(d<=b))[0];i0=max(i[0]-1,0);x=e[i];b0=e[i0] if np.isfinite(e[i0]) else 1.0
  x=np.r_[b0,x];y=(d[i[-1]]-d[i0]).days/365.25
  return round(100*((x[-1]/x[0])**(1/y)-1),2),round(100*(x/np.maximum.accumulate(x)-1).min(),1)
PER=[('2003-01-02','2026-12-31'),('2003-01-02','2017-12-31'),('2018-01-01','2026-12-31')]
def eps():
  f=np.where(on)[0];f=f[f>=t0-1];E=[];p=-999
  for t in f:
    if t-p>126:E.append([])
    E[-1].append(t);p=t
  out=[]
  for e in E:
    r=[];qr=[];seen=set();nm=[]
    for t in e:
      if t+1>=T:continue
      for i in np.where(LST[t])[0]:
        if i in seen:continue
        seen.add(i)
        if not np.isfinite(TO[t+1,i]):continue
        x=t+1+252
        if x<T: s=TO[x,i] if np.isfinite(TO[x,i]) else FC[x,i];qs=qo[x];full=1
        else: s=FC[T-1,i];qs=qc[-1];full=0
        r.append(s/TO[t+1,i]-1);qr.append(qs/qo[t+1]-1);nm.append((names[i],str(d[t+1].date()),full))
    out.append((d[e[0]].date(),d[e[-1]].date(),len(e),r,qr,nm))
  return out
if __name__=='__main__':
  print('QQQ',[st(qc/qc[t0-1],*p) for p in PER])
  R=[]
  for s in range(12):
    e,n,pos=run(s);R.append([n]+[v for p in PER for v in st(e,*p)])
    if s<3:print(n,[st(e,*p) for p in PER])
  R=np.array(R);print('mean',R.mean(0).round(2));print('min',R.min(0));print('max',R.max(0))
  a=[];b=[]
  for x in eps():
    if x[3]:print(x[0],x[1],x[2],len(x[3]),round(100*np.mean(x[3]),1),round(100*np.mean(x[4]),1),'med',round(100*np.median(np.array(x[3])-np.array(x[4])),1),'partial',sum(1-k[2] for k in x[5]));a+=x[3];b+=x[4]
    else:print(x[0],x[1],x[2],'none')
  print('pooled',len(a),np.mean(a),np.mean(b),'beat',np.mean(np.array(a)>np.array(b)),'med',np.median(a),np.median(b))
