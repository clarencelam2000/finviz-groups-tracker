"""sizing_luck.py <rule>...: each rule's on/off pattern slid to random dates, 120 times. Rules: "d5 hot" "w20 hot" "wk hot" breadth65 "pts5 .1".
"""
from sizing_lib import *
P=paths(25,seed=11); rng=np.random.default_rng(3); F=ev(np.full(len(X),.005),P); rows=[]
RU={"d5 hot":(z0(cond(X.d5_win))>=.75,.002),"w20 hot":(z0(cond(X.ent_win20))>=.75,.002),"wk hot":(z0(cond(X.wk_win))>=.75,.002),"breadth65":((X.lead_above50>=65).to_numpy(),.002),"pts5 .1":((X.pts>=5).to_numpy(),.001)}
import sys
for n in sys.argv[1:]:
    m,lo=RU[n]; d=ev(np.where(m,.005,lo),P); a=[];b1=[];b2=[]
    for z in range(120):
        q=ev(np.where(np.roll(m,rng.integers(250,len(X)-250)),.005,lo),P); a.append(q.MAR.median()); b1.append(q.M1.median()); b2.append(q.M2.median())
    rows.append(dict(rule=n,MAR=d.MAR.median(),slid=np.median(a),share=(np.array(a)>=d.MAR.median()).mean()*100,h1=(np.array(b1)>=d.M1.median()).mean()*100,h2=(np.array(b2)>=d.M2.median()).mean()*100))
tab(rows)
