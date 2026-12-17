import numpy as np, pandas as pd
exec(open('tune.py').read().split('rows = []')[0])
def show(name, m, rc="r_sma50"):
    r=T[rc].to_numpy()[m]; y=year_v[m]; d=dates[T['j'].to_numpy()[m]]; ok=~np.isnan(r); r,y,d=r[ok],y[ok],d[ok]
    by=pd.Series(r).groupby(y).mean().round(2).to_dict()
    mon=pd.Series(r).groupby(pd.Series(d).dt.to_period('M').values).sum()
    best5=mon.nlargest(5).sum()/r.sum()*100 if r.sum()>0 else float('nan')
    w=r[r>0]
    print(f"{name:58s} n {len(r):5d} exp {r.mean():+.2f} win {100*(r>0).mean():4.1f} avgW {w.mean():5.2f} avgL {r[r<=0].mean():5.2f} 10R+ {100*(r>=10).mean():.1f}% best5mo {best5:.0f}% days {len(set(d))} | {by}")
top=T.live_rs_top20.to_numpy(); pdl=setup_v=="uar_pdl"; uar=np.isin(setup_v,["uar_pdl","uar_ema10","uar_ema21","uar_sma50"])
cap1=stop_v<=1.0
for tn in ["all","up_SPY","up_QQQ","up_both","up_any","ftd_SPY","ftd_any","up_or_ftd","my_up","not_up_or_ftd"]:
    show(f"top20 U&R prior low, 9/21 rising, stop<=1ATR | {tn}", top&pdl&trend_v&cap1&TP[tn])
print()
for tn in ["all","up_both","up_or_ftd","my_up"]:
    show(f"top20 any U&R, 9/21 rising, stop<=1ATR | {tn}", top&uar&trend_v&cap1&TP[tn])
print()
rp=T.rsl_before_price.to_numpy(); rl=T.rsl.to_numpy()
for tn in ["all","up_QQQ","up_both","up_or_ftd","my_up","not_up_or_ftd"]:
    show(f"RSNH-before-price any U&R, 9/21 rising, stop<=1 | {tn}", rp&uar&trend_v&cap1&TP[tn])
for tn in ["all","up_both","up_or_ftd","my_up"]:
    show(f"RSNH any U&R, 9/21 rising, stop<=1 | {tn}", rl&uar&trend_v&cap1&TP[tn])
print()
show("base (all gated) all trades", T.base.to_numpy())
show("base U&R prior low, 9/21 rising, stop<=1 | my_up", T.base.to_numpy()&pdl&trend_v&cap1&TP['my_up'])
show("top20 all trades (shipped)", top)
