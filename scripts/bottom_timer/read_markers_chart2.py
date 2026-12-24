import numpy as np, pandas as pd
from PIL import Image
s=pd.read_pickle("/mnt/project-files/bottom-timer/data/spy_unadj.pkl").loc[:"2026-12-01"]
c=s["Close"]; lo=s["Low"]; hi=s["High"]
im=np.array(Image.open("/mnt/user-data/uploads/10f87339-5316366A-C195-419E-ABBD-21B0156B22A7.jpeg").convert("RGB")).astype(int)
r,g,b=im[...,0],im[...,1],im[...,2]
blue=(b>150)&(b>r+60)&(g>100)&(g<200)
xs=[];ymin=[];ymax=[]
for x in range(5,1915):
    yy=np.where(blue[60:720,x])[0]
    if len(yy): xs.append(x); ymin.append(60+yy.min()); ymax.append(60+yy.max())
xs=np.array(xs);ymin=np.array(ymin);ymax=np.array(ymax)
y800=50*1.024; y100=698*1.024
p=lambda y: 800-(y-y800)/(y100-y800)*700
N=len(c)-1; xl=xs.max()
best=None
for ppb in np.arange(0.60,0.70,0.0005):
  for off in np.arange(-3,3.01,0.25):
    k=np.round(N-(xl-xs)/ppb+off).astype(int); ok=(k>=0)&(k<=N)
    e=np.median(np.abs(c.values[k[ok]]-p((ymin[ok]+ymax[ok])/2)))
    if best is None or e<best[0]: best=(e,ppb,off)
print(best); e,ppb,off=best
lines=[64,465,809,812,835,1177,1224.5,1636,1790]
tris={63.5:649.5,465:581,808:625,811:597,834.5:560,1176.5:482,1224:479.5,1525.5:332,1635.5:339,1789:226,1900.5:137}
for x,ty in tris.items():
    k=int(round(N-(xl-x)/ppb+off)); 
    tp=p(ty-10)  # triangle top
    cands=[(c.index[j].date(), round(lo.iloc[j],1)) for j in range(k-3,min(k+4,N+1))]
    print(x, c.index[k].date(), "tri-top price %.0f"%tp, cands)
