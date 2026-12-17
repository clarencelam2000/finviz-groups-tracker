import sys; sys.argv=["x"]
import pandas as pd, numpy as np
exec(open("exits.py").read().split("sel = aps")[0])
spy = load_bars(CACHE, ["SPY"], "10y")["close"]["SPY"]
yrs = range(2017, 2026)
for y in yrs:
    a = C.loc[str(y)]; s = spy.loc[str(y)]
    first = a.iloc[:5].bfill().iloc[0]; last = a.iloc[-5:].ffill().iloc[-1]
    ok = first.notna() & last.notna()
    r = (last[ok] / first[ok] - 1) * 100
    print(y, "names", int(ok.sum()), f"median {r.median():+.1f}%  mean {r.clip(upper=500).mean():+.1f}%  share>SPY {(r > (s.iloc[-1]/s.iloc[0]-1)*100).mean()*100:.0f}%  SPY {(s.iloc[-1]/s.iloc[0]-1)*100:+.1f}%")
