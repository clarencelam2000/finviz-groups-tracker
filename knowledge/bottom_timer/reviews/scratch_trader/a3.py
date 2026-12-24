import sys; sys.path.insert(0,'/mnt/project-files/bottom-timer/code')
import os; os.chdir('/mnt/project-files/bottom-timer/code')
import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
from kpis import per_signal, summarize
hi=H["^GSPC"].fillna(C["^GSPC"]).values
dd=pd.Series(f["dd252"].values); lo5=pd.Series(low).rolling(5).min().values
for ddth in (0.06,0.08,0.10):
  for rho in (0.025,0.034):
    for cd in (20,30):
        armed=(dd.rolling(10,min_periods=1).min().values<=-ddth)
        cond=armed&(spx>=lo5*(1+rho))
        out=[];last=-10**9
        for t in np.flatnonzero(cond):
            if t-last>=cd and not cond[t-1]: out.append(t); last=t
        s=np.array(out); 
        F,dt=score_truth(s,B,spx,low,TEST); Ft,_=score_truth(s,B,spx,low,TRAIN); st=s[TEST[s]]
        sm=summarize(per_signal(st,spx,low,hi))
        print(f"dd{ddth} rho{rho} cd{cd}: n={len(st)} F1={F:.2f} trainF1={Ft:.2f} ret20={sm['ret20_mean']:.3f} win20={sm['ret20_win']:.2f} mae20={sm['mae20_mean']:.3f} ret60={sm['ret60_mean']:.3f} p10_20={sm['ret20_p10']:.3f}")
