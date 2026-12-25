"""sizing_tiers.py: cut points and the owner's idea of three risk levels, 100 versions each.
"""
from sizing_lib import *
P=paths(100); F=ev(np.full(len(X),.005),P); rows=[summ("flat .5",F,F,.005)]
print("trailing medians: d5_win",np.nanmedian(X.d5_win),"ent_win20",np.nanmedian(X.ent_win20),"wk",np.nanmedian(X.wk_win))
p5=(X.pts>=5).to_numpy().astype(float); d5=z0(cond(X.d5_win)); w20=z0(cond(X.ent_win20)); wk_=z0(cond(X.wk_win)); br=(X.lead_above50>=65).to_numpy().astype(float); hot=((d5+w20+wk_)>=2).astype(float)
T={}
for f in ("d5_win","ent_win20"):
    for t in (.1,.2,.3,.4,.5): T[f"{f}>={t}"]=np.where(z0(cond(X[f],t))>=.75,.005,.002)
T["d5 hot .1"]=np.where(d5>=.75,.005,.001); T["w20 hot .1"]=np.where(w20>=.75,.005,.001); T["hot2of3 .2"]=np.where(hot==1,.005,.002); T["hot2of3 .1"]=np.where(hot==1,.005,.001)
s=p5+hot; T["pts+hot .1/.3/.5"]=tier(s,[.001,.003,.005]); T["pts+hot .2/.3/.5"]=tier(s,[.002,.003,.005]); T["pts+hot .2/.35/.5"]=tier(s,[.002,.0035,.005]); T["pts&hot .1"]=np.where(s==2,.005,.001); T["pts or hot .1"]=np.where(s>=1,.005,.001)
s=p5+hot+br; T["pts+hot+br .2/.3/.4/.5"]=tier(s,[.002,.003,.004,.005]); T["pts+hot+br .1/.2/.35/.5"]=tier(s,[.001,.002,.0035,.005])
T["2 of 3 .2"]=np.where(s>=2,.005,.002)
for n,r in T.items(): rows.append(summ(n,ev(r,P),F,r.mean()))
tab(rows)
