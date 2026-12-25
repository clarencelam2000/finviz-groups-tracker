"""sizing_caps.py: does the 25% position cap (ours) hide anything? 15 / 25 / 35 / 50%.
"""
from sizing_lib import *
P=paths(60); p5=(X.pts>=5).to_numpy(); d5=z0(cond(X.d5_win))>=.75; rows=[]
for cap in (.15,.25,.35,.5):
    F=ev(np.full(len(X),.005),P,cap=cap)
    for n,r in (("flat .5",np.full(len(X),.005)),("flat .3",np.full(len(X),.003)),("pts .5/.1",np.where(p5,.005,.001)),("d5 hot .5/.2",np.where(d5,.005,.002)),("breadth65",np.where(X.lead_above50>=65,.005,.002))): rows.append(dict(cap=cap,**summ(n,ev(r,P,cap=cap),F,r.mean())))
tab(rows)
