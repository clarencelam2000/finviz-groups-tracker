"""BOTTOM-CONFIRM (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from a work folder holding
data/ (bottom_timer pickles from the research-data branch, breadth.parquet) and raw/extra_yahoo.pkl; paths are that folder's."""
# Daily breadth from the frozen 2,153-stock panel (companies listed today: survivor caveat). Output data/breadth.parquet.
import pandas as pd
p=pd.read_parquet("/mnt/project-files/data/us_daily_ohlcv_2008_2026.parquet")
C=p["Close"].unstack(0); V=p["Volume"].unstack(0); C.index=pd.to_datetime(C.index); V.index=C.index
C=C.sort_index(); V=V.reindex(C.index)
dv=(C*V).rolling(20,min_periods=10).median(); ok=(dv>=5e6)&(C>=3)&(C.notna())   # tradable that day, known that day
cnt=C.notna().cumsum()
out=pd.DataFrame(index=C.index)
for n in (10,20,50,200):
    m=C.rolling(n,min_periods=n).mean(); e=ok&(cnt>=n)
    out[f"pct_above{n}"]=((C>m)&e).sum(1)/e.sum(1)
r=C.pct_change(fill_method=None); e=ok&r.notna()
adv=((r>0)&e).sum(1); dec=((r<0)&e).sum(1); out["adv_share"]=adv/(adv+dec)
upv=(V.where((r>0)&e)).sum(1); dnv=(V.where((r<0)&e)).sum(1); out["upvol_share"]=upv/(upv+dnv)
h252=C.rolling(252,min_periods=252).max(); l252=C.rolling(252,min_periods=252).min(); e2=ok&(cnt>=252)
out["nh_share"]=((C>=h252)&e2).sum(1)/e2.sum(1); out["nl_share"]=((C<=l252)&e2).sum(1)/e2.sum(1)
ra=(adv-dec)/(adv+dec)*1000; out["mcclellan"]=ra.ewm(span=19,adjust=False).mean()-ra.ewm(span=39,adjust=False).mean()
out["n_stocks"]=e.sum(1)
out=out[out.index>="2009-01-01"]
out.to_parquet("data/breadth.parquet"); print(out.describe().T[["mean","min","max"]].round(3)); print(out.index.min(),out.index.max())
