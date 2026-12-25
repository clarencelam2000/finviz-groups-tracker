from acc import *
U=z['U'];el=z['elig'];pts=z['pts'];IR=z['IR'][:,z['code']]
def rep(l,**k):
  r=[];n=0
  for s in range(5):
    e,n,_=run(s,**k);r.append([v for p in PER for v in st(e,*p)])
  print(l.ljust(38),n,np.mean(r,0).round(1),flush=True)
rep('base')
nx=np.zeros_like(LST);nx[1:]=LST[:-1];o2=np.zeros_like(on);o2[1:]=on[:-1];rep('one day later',LST=nx,on=o2)
for a in(3,4,6):rep(f'pts>={a}',LST=el&(pts>=a)&(IR>=.6))
rep('no industry rule',LST=el&(pts>=5));rep('ind>=.5',LST=el&(pts>=5)&(IR>=.5));rep('ind>=.7',LST=el&(pts>=5)&(IR>=.7));rep('ind>=.8',LST=el&(pts>=5)&(IR>=.8))
rep('any eligible (random)',LST=el);rep('any universe (random)',LST=U)
rep('always on',on=np.ones(T,bool))
b=pd.Series(z['br']).rolling(126).min().to_numpy();q200=pd.Series(C[:,Q]).rolling(200).mean().to_numpy();g=C[:,Q]>q200
for x in(.25,.30,.40,.45):rep(f'breadth<={x}',on=(b<=x)&g)
for h in(126,189,315,378):rep(f'hold {h}',hold=h)
for s in(10,30,40):rep(f'slots {s}',slots=s)
rep('cost 50bp',cost=.005)
for off in(0,): 
  pass
