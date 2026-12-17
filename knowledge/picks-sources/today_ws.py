import json, urllib.request, numpy as np, pandas as pd
src = open("lab.py").read()
ns = {"np": np, "pd": pd}
exec(src[src.index("UP, OUT_, RALLY"):src.index("M = {}")], ns)
def yf(sym):
    req = urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d", headers={"User-Agent": "Mozilla/5.0"})
    j = json.load(urllib.request.urlopen(req))["chart"]["result"][0]; q = j["indicators"]["quote"][0]
    return pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(j["timestamp"], unit="s").normalize())
for s in ("SPY", "QQQ"):
    b = yf(s).dropna()
    for cfg, kw in (("w", {}), ("w_noupd", dict(update=False)), ("w_novol", dict(vol=False))):
        st, day, fd = ns["webster"](b, **kw)
        names = ns["NAMES"]
        print(s, cfg, "last bars:", [(str(b.index[k].date()), names[st[k]], int(day[k])) for k in range(len(b) - 4, len(b))], "recent FTDs:", [str(b.index[k].date()) for k in fd[-4:]])
    e21 = b.close.ewm(span=21, adjust=False).mean().to_numpy(); s50 = b.close.rolling(50).mean().to_numpy()
    print(s, "webby21", ns["webby"](b, e21)[-4:], "webby50", ns["webby"](b, s50)[-4:], "close", b.close.iloc[-1], "e21", round(e21[-1], 2), "s50", round(s50[-1], 2))
