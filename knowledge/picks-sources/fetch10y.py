import sys; sys.path.insert(0,'scripts')
from pathlib import Path
from theme_radar import fetch_bars, load_baskets, fetch_one
from price_history import yahoo_symbol
b=load_baskets()
syms=sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v} | {"SPY","QQQ"})
print(len(syms),flush=True)
cache=Path(sys.argv[1])
import theme_radar
theme_radar.RANGE="10y"
import time;t=time.time()
for i,s in enumerate(syms):
    fetch_one(s, rng="10y", cache_dir=cache)
    if i%200==0: print(i, round(time.time()-t), flush=True)
print("done",flush=True)
