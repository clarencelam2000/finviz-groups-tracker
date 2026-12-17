exec(open('cuts.py').read().split('res = {}')[0])
m = T["in_top20"] & T["trend"] & (T["stop_atr"] <= 1.0) & (T.setup=="uar_pdl") & T.t_up_or_ftd
for v in ["own_3R_20_stop_e9","own_5R_20_s50_e9","close_s50"]:
    print(v, "hold median", T.loc[m,f"h_{v}"].median(), "mean", round(T.loc[m,f"h_{v}"].mean(),1))
    print((T.loc[m,f"w_{v}"].value_counts(normalize=True)*100).round(1).to_dict())
    print(T.loc[m].groupby(f"w_{v}")[f"r_{v}"].mean().round(2).to_dict())
big = m & (T.r_close_s50>=10)
print("10R+ under s50:", int(big.sum()), "same trades under own 3R/20/e9 mean", round(T.loc[big,"r_own_3R_20_stop_e9"].mean(),2), "hold", T.loc[big,"h_own_3R_20_stop_e9"].median(), "vs", T.loc[big,"h_close_s50"].median())
print("share trimmed at 3R", round(float((T.loc[m,'r_own_3R_20_stop_e9']>0).mean()),3))
print("10R+ under s50 mean", round(T.loc[big,"r_close_s50"].mean(),2), "median", round(T.loc[big,"r_close_s50"].median(),2), "under eng_no20", round(T.loc[big,"r_eng_no20"].mean(),2), "engine", round(T.loc[big,"r_engine"].mean(),2))
