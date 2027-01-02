"""BOTTOM-CONFIRM round 2 (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# Daily group-behaviour series from the frozen stock panel (2009+, survivor caveat), for round 2 signs.
import pandas as pd, numpy as np
p=pd.read_parquet("/mnt/project-files/data/us_daily_ohlcv_2008_2026.parquet")
C=p["Close"].unstack(0).sort_index(); H=p["High"].unstack(0).reindex(C.index); L=p["Low"].unstack(0).reindex(C.index); V=p["Volume"].unstack(0).reindex(C.index)
C.index=pd.to_datetime(C.index); H.index=L.index=V.index=C.index
ok=((C*V).rolling(20,min_periods=10).median()>=5e6)&(C>=3)
pc=C.shift(); tr=np.maximum(H-L,np.maximum((H-pc).abs(),(L-pc).abs())); atr=tr.ewm(alpha=1/14,adjust=False).mean()
mn20=C.rolling(20,min_periods=20).min(); e=ok&mn20.notna()
out=pd.DataFrame(index=C.index)
out["new20low"]=((C<=mn20)&e).sum(axis=1)/e.sum(axis=1)
out["off2atr"]=(((C-mn20)>=2*atr)&e).sum(axis=1)/e.sum(axis=1)
out["off1atr"]=(((C-mn20)>=1*atr)&e).sum(axis=1)/e.sum(axis=1)
r126=C/C.shift(126)-1; hi252=C.rolling(252,min_periods=252).max(); e2=ok&r126.notna()&hi252.notna()
rk=r126.where(e2).rank(axis=1,pct=True); top=(rk>=0.9)
out["leaders_near_hi"]=((C>=0.9*hi252)&top).sum(axis=1)/top.sum(axis=1)
r5=(C/C.shift(5)-1).where(ok); out["disp5"]=r5.std(axis=1)
out=out[out.index>="2009-01-01"]; out.to_parquet("data/panel_daily.parquet"); print(out.describe().round(3))
