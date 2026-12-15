import json, sys, glob, os
import pandas as pd, numpy as np
sys.path.insert(0, "/home/user/finviz-groups-tracker/scripts")
import theme_radar as tr
B = "/tmp/claude-0/s/338637571372/scratchpad/bars5y"
def load(p):
    r = json.load(open(p))["chart"]["result"]
    if not r: return None
    r = r[0]; ts = r.get("timestamp")
    if not ts: return None
    c = r["indicators"]["quote"][0].get("close")
    if not c: return None
    idx = pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    s = pd.Series(c, index=idx, dtype=float); return s[~s.index.duplicated(keep="last")]
mem = json.load(open("/home/user/finviz-groups-tracker/data/themes/industry_members.json"))["industries"]
tick = sorted({t for v in mem.values() for t in (v["tickers"] if isinstance(v, dict) else v)})
cols = {}
for t in tick:
    p = f"{B}/{t}.json"
    if os.path.exists(p):
        s = load(p)
        if s is not None: cols[t] = s
spy = load(f"{B}/SPY.json"); qqq = load(f"{B}/QQQ.json"); iwm = load(f"{B}/IWM.json")
C = pd.DataFrame(cols).reindex(spy.index)
C = C.dropna(how="all")
print("names", C.shape, C.index.min(), C.index.max())
out = tr.trend_template(C)
tt = out["tt"]; ok = out["tt_ok"]; nh = out["nh"]
res = pd.DataFrame({"pass": tt.sum(axis=1), "eligible": ok.sum(axis=1),
                    "nh": nh.sum(axis=1),
                    "spy": spy, "qqq": qqq, "iwm": iwm})
res = res[res["eligible"] > 0]
res["share"] = res["pass"] / res["eligible"] * 100
res.to_csv("/tmp/claude-0/s/338637571372/scratchpad/hist/daily.csv")
print(res.iloc[::21].round(1).to_string())
