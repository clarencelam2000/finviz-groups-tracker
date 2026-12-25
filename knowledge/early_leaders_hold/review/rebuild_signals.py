import numpy as np,pandas as pd,pickle,time,sys
import warnings;warnings.simplefilter("ignore")
t0=time.time()
m=pickle.load(open('/tmp/el/wide_meta.pkl','rb'));names=np.array(m['names']);ind=np.array([str(x) for x in m['industry']]);T,N=6534,4020
L=lambda k:np.load(f'/tmp/el/wide_{k}.npy')
ix={n:i for i,n in enumerate(names)}
df=lambda a:pd.DataFrame(a)
C0=L('C');print('zero closes',(C0==0).sum(),names[(C0==0).any(0)][:20]);C0[C0<=0]=np.nan;C=df(C0).ffill(limit=5).to_numpy()
V=L('V');adv=df(np.nan_to_num(C0*V,nan=0)).rolling(50).mean().to_numpy(np.float32)
adv2=df(C0*V).rolling(50,min_periods=40).mean().to_numpy(np.float32);del V
adv=np.where(np.isfinite(adv2),adv2,np.nan);del adv2
S=df(L('SHR')).shift(63).to_numpy();cap=S*C
RAW=df(L('RAW')).ffill(limit=5).to_numpy()
U=np.where(np.isfinite(cap),cap>=1e9,adv>=20e6)&np.isfinite(C)
print('share unknown frac of U',(~np.isfinite(cap)&U).sum()/U.sum())
for q in ('SPY','QQQ','IWM'):U[:,ix[q]]=False
def ret(k):
  r=np.full((T,N),np.nan,np.float32);r[k:]=C[k:]/C[:-k]-1;return r
sc=2*ret(63)+ret(126)+ret(189)+ret(252)
RS=np.full((T,N),np.nan,np.float32)
for t in range(252,T):
  k=np.isfinite(sc[t]);a=np.sort(sc[t][k&U[t]])
  if len(a)<100:continue
  l=np.searchsorted(a,sc[t][k],'left');h=np.searchsorted(a,sc[t][k],'right')
  RS[t,k]=np.clip(np.round(np.where(h>l,(l+1+h)/2,l+.5)/len(a)*99),1,99)
print('rs',time.time()-t0)
max63=df(RS).rolling(63).max().to_numpy()
min63=df(RS).rolling(63,min_periods=10).min().to_numpy()
elig=U&(adv>=20e6)&(RAW>=5)&(RS>=40)&(RS<90)&(max63<90)
lr=np.full((T,N),np.nan,np.float32);lr[1:]=np.log(C[1:]/C[:-1])
vol=df(lr).rolling(63,min_periods=60).std().to_numpy(np.float32)*100
lo=df(C).rolling(252,min_periods=200).min().to_numpy(np.float32)
rl=C/C[:,[ix['SPY']]];rlh=df(rl).rolling(252,min_periods=126).max().to_numpy(np.float32)
sma=df(C).rolling(200,min_periods=200).mean().to_numpy(np.float32)
inds=np.unique(ind);code=np.searchsorted(inds,ind)
hot=np.zeros((T,N),bool);IR=np.full((T,len(inds)),np.nan);dr=np.full((T,N),np.nan,np.float32);dr[1:]=C[1:]/C[:-1]-1
for j,nm in enumerate(inds):
  if nm in('nan','None',''):print('blank ind',(code==j).sum());continue
  c=np.where(code==j)[0];u=U[:,c];h=(RS[:,c]>=90)&u;n=u.sum(1)
  hot[:,c]=((h.sum(1)[:,None]-h)>=3)&(n[:,None]>=4)
  d=np.where(u,dr[:,c],np.nan);nn=np.isfinite(d).sum(1)
  with np.errstate(all='ignore'):
    import warnings;warnings.simplefilter('ignore')
    md=np.where(nn>=5,np.nanmedian(d,axis=1),np.nan)
  idx=np.cumprod(1+np.nan_to_num(md));idx=np.where((np.cumsum(np.isfinite(md))==0)|(nn<5),np.nan,idx);ma=pd.Series(idx).rolling(200).mean()
  s=(ma/ma.shift(21)-1).to_numpy().copy();IR[:,j]=s
IRr=df(IR).rank(axis=1,pct=True).to_numpy()
P=[RS>=70,vol>=2.4889,C>=1.609194*lo,rl<=(1-.197211)*rlh,(RS-min63)>=36,hot]
pts=sum(p.astype(np.int8) for p in P)
LST=elig&(pts>=5)&(IRr[:,code]>=.6)
have=U&np.isfinite(sma)
br=((C>sma)&have).sum(1)/np.maximum(have.sum(1),1)
q=C[:,ix['QQQ']];on=(pd.Series(br).rolling(126).min().to_numpy()<=.35)&(q>sma[:,ix['QQQ']])
np.savez('/tmp/rev1/sig_l.npz',LST=LST,on=on,br=br,pts=pts,RS=RS,IR=IRr.astype(np.float32),elig=elig,U=U,code=code)
d=m['dates'];print(on[d>='2003'].sum(),(LST&on[:,None])[d>='2003'].sum(),U.sum(1)[::500],time.time()-t0)
