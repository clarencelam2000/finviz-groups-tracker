import numpy as np, pandas as pd
FT=pd.read_pickle('feat_trades.pkl'); R="r_close_s50"
FT["uar"]=FT.setup.str.startswith("uar"); FT["trend"]=FT.e9_up&FT.e21_up; FT["both"]=FT.t_my_up&FT.t_up_or_ftd
base=FT.uar&FT.trend&(FT.stop_atr<=1)
def st(m,lab):
    d=FT[m]; r=d[R]
    if len(r)<50: print(lab,"n",len(r)); return
    ys=d.groupby("year")[R].mean().round(2).to_dict()
    print(f"{lab:60s} n {len(r):5d} exp {r.mean():+.2f} win {100*(r>0).mean():4.1f} avgW {r[r>0].mean():5.1f} 10R+ {100*(r>=10).mean():4.1f}% h {d[d.year<=2021][R].mean():+.2f}/{d[d.year>=2022][R].mean():+.2f} yrs+ {sum(v>0 for v in ys.values())}/{len(ys)}")
for mk,mm in (("any",True),("both",FT.both),("up_or_ftd",FT.t_up_or_ftd)):
    print("== market",mk)
    b=base&mm
    st(b,"all U&R (base)")
    st(b&(FT.setup=="uar_pdl"),"U&R prior low")
    st(b&(FT.rs>=98),"rs>=98")
    st(b&(FT.rs<98),"rs<98")
    st(b&(FT.dollar_vol_m>=125),"$vol>=125M")
    st(b&(FT.dollar_vol_m<125),"$vol<125M")
    st(b&(FT.ext21_atr>=0.45),"ext21>=0.45ATR")
    st(b&(FT.stop_pct>=1.5),"stop>=1.5%")
    st(b&(FT.ret20>=10),"ret20>=10%")
    st(b&(FT.cluster_n<=2)&(FT.top20_days_of_20<17),"not crowded & not stale")
    ref=b&(FT.rs>=98)&(FT.dollar_vol_m>=125)&(FT.ext21_atr>=0.45)&(FT.stop_pct>=1.5)
    st(ref,"REFINED rs98 & $125M & ext21>=.45 & stop>=1.5%")
    st(ref&(FT.setup=="uar_pdl"),"REFINED & prior low")
    st(b&(FT.rs>=98)&(FT.dollar_vol_m>=125),"rs98 & $125M")
    st(b&(FT.br_above50_chg10>=10),"breadth +10pp in 10d")
