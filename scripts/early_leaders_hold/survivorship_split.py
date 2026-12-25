"""survivorship_split.py — where the radar panel's edge came from (ours): flags on names that weren't $1B+ that day, and flags on names that are
gone from today's radar. Needs events_* and entries_* parquets. Rerun: python3 -I survivorship_split.py"""
import os, numpy as np, pandas as pd
EL=os.environ.get('EL','/tmp/el')+'/'
mr=pd.read_pickle(EL+'sigmeta_radar.pkl'); mw=pd.read_pickle(EL+'sigmeta_wide.pkl'); jw={n:i for i,n in enumerate(mw['names'])}; tw=pd.DatetimeIndex(mw['dates'])
uni=np.load(EL+'feat_wide/uni.npy'); pts=np.load(EL+'feat_wide/pts.npy')
ev=lambda p: pd.read_parquet(EL+f'entries_{p}.parquet').merge(pd.read_parquet(EL+f'events_{p}.parquet')[['t','j','f126','f252','q252','dbl']],on=['t','j'])
R=ev('radar'); R['tk']=[mr['names'][j] for j in R.j]; R['tw']=tw.get_indexer(pd.DatetimeIndex(mr['dates'])[R.t]); R['jw']=R.tk.map(jw)
print('radar rows with no match in wide',R.jw.isna().mean().round(3)); R=R[R.jw.notna()&(R.tw>=0)].copy(); R['jw']=R.jw.astype(int)
R['big']=uni[R.tw,R.jw]; R['also_flagged_dated']=pts[R.tw,R.jw]>=5
c=['f126','f252','dbl','pdh_st_01atr_daylow_x_s50','pdh_st_prior_low_x_s50']; pd.set_option('display.width',220)
def tab(D,by): return D.groupby(by)[c].mean().round(3).assign(n=D.groupby(by).size())
F=R[R.pts>=5]; print('RADAR flags 2020-26 by: was it $1B+ that day'); print(tab(F,'big')); print(tab(R[R.pts<5],'big'))
W=ev('wide'); W=W[W.yr>=2020].copy(); rad=set(mr['names']); W['in_radar_today']=[mw['names'][j] in rad for j in W.j]
print('DATED flags 2020-26 by: in the radar today'); print(tab(W[W.pts>=5],'in_radar_today')); print(tab(W[W.pts<5],'in_radar_today')); print(tab(W[W.pts>=5],['yr','in_radar_today']))
x=W[(~W.in_radar_today)&(W.pts>=5)]; print(x.assign(tk=[mw['names'][j] for j in x.j]).tk.value_counts().head(50).to_dict())
