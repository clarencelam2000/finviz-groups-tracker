import numpy as np, pandas as pd
FT=pd.read_pickle('feat_trades.pkl'); R="r_close_s50"
FT["uar"]=FT.setup.str.startswith("uar"); FT["trend"]=FT.e9_up&FT.e21_up
b=FT.uar&FT.trend&(FT.stop_atr<=1)
d=FT[b].copy()
d["stop3"]=(d.w_close_s50=="stop")&(d.h_close_s50<=3)
d["big"]=d[R]>=5
g=d.groupby("year").agg(n=(R,"size"),exp=(R,"mean"),stop_in3=("stop3","mean"),big=("big","mean"),hold=("h_close_s50","median"),
  stop_pct=("stop_pct","median"),ext50=("ext50_atr","median"),ret20=("ret20","median"),ret120=("ret120","median"),dvol=("dollar_vol_m","median"),
  price=("price","median"),adr=("adr_pct","median"),rs=("rs","median"),br50=("br_above50","median"),br_tt=("br_tt","median"),brnh=("br_newhigh","median"),
  t20below21=("top20_share_below21","median"),t20fwd=("top20_recent_fwd10","median"),cluster=("cluster_n","mean"),stale=("top20_days_of_20","median"),
  qqqext=("qqq_ext50_pct","median"),spyext=("spy_ext50_pct","median"))
pd.set_option('display.width',260)
print(g.round(2).T.to_string())
d21=d[d.year==2021]
print("2021 by month"); print(d21.groupby(d21.date.dt.month).agg(n=(R,"size"),exp=(R,"mean"),stop_in3=("stop3","mean"),br50=("br_above50","median"),t20fwd=("top20_recent_fwd10","median")).round(2).T.to_string())
print("2021 top industries (trades)"); print(d21.industry.value_counts().head(10).to_string())
print("2020 top industries"); print(d[d.year==2020].industry.value_counts().head(8).to_string())
print("2021 by industry exp (n>=10)"); x=d21.groupby("industry")[R].agg(["mean","size"]); print(x[x["size"]>=10].sort_values("mean").round(2).to_string())
