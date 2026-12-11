import sys,os,json,urllib.request,pandas as pd
sys.path.insert(0,'scripts'); import picks_store
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1]
t=sorted(picks_store.load_history_df('data/picks/history',usecols=['ticker']).ticker.dropna().unique())+['SPY']
def f(sym):
    s=sym.replace('.','-');p=f"{S}/yc/{s}.json"
    if os.path.exists(p):return
    try:
        r=urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=2y&interval=1d",headers={"User-Agent":"Mozilla/5.0"}),timeout=20).read()
        open(p,'wb').write(r)
    except Exception as e: open(p,'w').write(json.dumps({"error":str(e)}))
with ThreadPoolExecutor(6) as ex: list(ex.map(f,t))
print(len(t))
