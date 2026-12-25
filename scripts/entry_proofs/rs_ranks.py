"""rs_ranks.py (step 4b): RS rank among liquid names at each close (ties by 63-day return) -> W/RK.npy.
"""
from core import *
# rank by RS among liquid names at the prior close (ties by 63-day return)
r63=C/np.concatenate([np.full((C.shape[0],63),np.nan),C[:,:-63]],1)
key=np.where(LIQ&np.isfinite(RS),RS+np.clip(np.nan_to_num(r63),0,50)/1000,np.nan)
for t in ("QQQ","SPY"): key[tix[t]]=np.nan
RK=pd.DataFrame(-key).rank(axis=0,method="first").to_numpy(); np.save(W/"RK.npy",RK)
print("top30 on last day:",[tick[i] for i in np.argsort(RK[:,-1])[:30]])
