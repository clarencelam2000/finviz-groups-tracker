exec(open('cuts.py').read().split('res = {}')[0])
T["t_both"] = T["t_my_up"] & T["t_up_or_ftd"]
be = T["in_top20"] & T["trend"] & (T["stop_atr"] <= 1.0)
rows=[]
for su in ["uar_pdl","uar_ema9","uar_ema10","uar_ema21","uar_sma50","pdh"]:
    for tp in ["all","up_or_ftd","my_up","both","ftd_SPY"]:
        for rc in ["r_close_s50","r_eng_no20","r_engine","r_own_5R_10_stop_s50","r_own_3R_20_stop_e9"]:
            s=st(be&(T.setup==su)&T[f"t_{tp}"],rc)
            if s: rows.append({"setup":su,"tape":tp,"exit":rc[2:],**s})
X=pd.DataFrame(rows); X.to_csv(OUT/"grid_both.csv",index=False)
pd.set_option('display.width',250)
print(X[X.exit=="close_s50"].to_string())
# by year for best rule on both tape
m=be&(T.setup=="uar_pdl")&T.t_both
print(T[m].groupby("year")["r_close_s50"].agg(["mean","size"]).round(2).T.to_string())
m=be&(T.setup=="uar_ema9")&T.t_both
print(T[m].groupby("year")["r_close_s50"].agg(["mean","size"]).round(2).T.to_string())
