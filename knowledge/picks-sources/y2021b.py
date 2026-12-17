import numpy as np, pandas as pd
FT=pd.read_pickle('feat_trades.pkl'); R="r_close_s50"
b=FT.setup.str.startswith("uar")&FT.e9_up&FT.e21_up&(FT.stop_atr<=1)
d=FT[b].copy()
def s(x):
    w=x[x[R]>0]; l=x[x[R]<=0]
    return pd.Series({"n":len(x),"exp":x[R].mean(),"win":len(w)/max(len(x),1),"avgW":w[R].mean(),"avgL":l[R].mean(),"r3":(x[R]>=3).mean(),"r10":(x[R]>=10).mean()})
print(d.groupby("year").apply(s).round(2).to_string())
gates={"all":d.index==d.index,"dvol>=125":d.dollar_vol_m>=125,"rs>=98":d.rs>=98,"t20fwd>0":d.top20_recent_fwd10>0,"br_chg10>0":d.br_above50_chg10>0,"ret120<100":d.ret120<100,"ret120>=100":d.ret120>=100}
rows=[]
for k,m in gates.items():
    x=d[m]; g=x.groupby("year")[R].mean()
    rows.append(dict(gate=k,n=len(x),exp=x[R].mean(),y2021=g.get(2021),n2021=(x.year==2021).sum(),h1=x[x.year<=2021][R].mean(),h2=x[x.year>=2022][R].mean(),pos_yrs=(g>0).sum()))
print(pd.DataFrame(rows).round(2).to_string())
d21=d[d.year==2021]
print("2021 share by dvol>=125:",(d21.dollar_vol_m>=125).mean().round(2),"2020:",(d[d.year==2020].dollar_vol_m>=125).mean().round(2))
print(d21.groupby(d21.dollar_vol_m>=125)[R].agg(["mean","size"]).round(2))
print("energy/shipping 2021 share:", d21.industry.isin(["Oil & Gas E&P","Marine Shipping","Uranium","Oil & Gas Midstream","Oil & Gas Integrated","Coal"]).mean().round(2))
