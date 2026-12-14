"""Tail-aware probe test: buy the hottest stock in a group the day after a radar trigger,
tight stop, trail winners on the 10 EMA. Compare R distributions with controls."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, '/home/user/finviz-groups-tracker/scripts')
import theme_radar as tr
from price_history import yahoo_symbol
CACHE = Path(sys.argv[1]); TRAIL = int(sys.argv[2]) if len(sys.argv) > 2 else 10
MAXH = 60; SLIP_ATR = 0.02; COOLDOWN = 10; rng = np.random.default_rng(7)

def load(sym):
    p = CACHE / f"{sym}.json"
    if not p.exists(): return None
    try:
        r = json.load(open(p)); r = r['chart']['result'][0] if 'chart' in r else r
        q = r['indicators']['quote'][0]
        idx = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert('America/New_York').normalize().tz_localize(None)
        df = pd.DataFrame({k: q[k] for k in ('open','high','low','close','volume')}, index=idx)
        return df[~df.index.duplicated(keep='last')].dropna(subset=['close'])
    except Exception: return None

baskets = tr.load_baskets()
syms = sorted({yahoo_symbol(t) for b in baskets.values() for v in b.values() for t in v})
bars = {s: d for s in syms if (d := load(s)) is not None and len(d) > 200}
f = lambda k: pd.DataFrame({s: d[k] for s, d in bars.items()}).sort_index()
O, H, L, C, V = f('open'), f('high'), f('low'), f('close'), f('volume')
C = C[C.index < C.index.max()] if False else C
flags = tr.name_flags(C, V)
burst, surge, r3 = flags['burst'], flags['surge'], flags['_r3']
liq = flags['_dv'] >= tr.LIQUID_DOLLAR_VOL_M
above21 = C > tr._ema(C, 21)
tr_ = pd.concat([H - L, (H - C.shift()).abs(), (L - C.shift()).abs()]).groupby(level=0).max() if False else None
prevC = C.shift()
TR = np.maximum(H - L, np.maximum((H - prevC).abs(), (L - prevC).abs()))
ATR = TR.ewm(alpha=1/14, adjust=False).mean()
E10 = tr._ema(C, TRAIL)
dates = C.index; WARM = 160; MID = dates[WARM + (len(dates)-WARM)//2]

def trade(sym, t):
    """Signal at close of dates[t]; buy open t+1; stop = signal-day low clamped to 0.5..2 ATR."""
    if t + 2 >= len(dates): return None
    e = O[sym].iat[t+1]; a = ATR[sym].iat[t]
    if not np.isfinite(e) or not np.isfinite(a) or a <= 0: return None
    stop = min(L[sym].iat[t], e - 0.5*a); stop = max(stop, e - 2*a)
    risk = e - stop
    for k in range(t+1, min(t+1+MAXH, len(dates))):
        o, lo, c = O[sym].iat[k], L[sym].iat[k], C[sym].iat[k]
        if not np.isfinite(c): continue
        if k > t+1 and o <= stop: x = o; break
        if lo <= stop: x = stop; break
        if k > t+1 and c < E10[sym].iat[k]: x = c; break
    else:
        x = C[sym].iloc[min(t+MAXH, len(dates)-1)]
        if k == len(dates)-1: return None   # still open at the end: skip
    R = (x - e)/risk - 2*SLIP_ATR*a/risk
    return {"R": R, "ret": x/e - 1, "hold": k - t, "date": dates[t], "sym": sym}

def events(kind):
    out = []
    for bt, bs in baskets.items():
        for b, mem in bs.items():
            cols = [c for c in dict.fromkeys(yahoo_symbol(x) for x in mem) if c in C.columns]
            if len(cols) < 3: continue
            bc = burst[cols].sum(axis=1); sc = surge[cols].sum(axis=1)
            trig = {"burst": bc >= 3, "surge5": sc >= 5}[kind.split('_')[0]]
            if kind == "burst_fresh":
                prior = trig.shift(1).rolling(20, min_periods=1).max().fillna(0).astype(bool)
                trig = trig & ~prior
            last = -99
            for t in range(WARM, len(dates)):
                if not trig.iat[t] or t - last < COOLDOWN: continue
                last = t
                pool = burst[cols].iloc[t] if kind.startswith('burst') else (surge[cols].iloc[t] & liq[cols].iloc[t])
                cand = r3[cols].iloc[t][pool]
                if cand.empty: continue
                out.append((bt, b, t, cand.idxmax()))
    return out

def summ(rows, label):
    R = np.array([r["R"] for r in rows]); n = len(R)
    if n == 0: return {"label": label, "n": 0}
    pos = np.sort(R[R > 0])[::-1]; tot = R.sum()
    top = np.sort(R)[::-1][:max(1, n//10)].sum()
    return {"label": label, "n": n, "win%": round(100*(R > 0).mean()), "avgW": round(R[R>0].mean(),2) if len(pos) else None,
            "avgL": round(R[R<=0].mean(),2), "expR": round(R.mean(),3), "medR": round(float(np.median(R)),2),
            ">=5R%": round(100*(R >= 5).mean(),1), ">=10R": int((R >= 10).sum()), "maxR": round(R.max(),1),
            "top10%_sum": round(top,1), "total": round(tot,1),
            "mean_ret%": round(100*np.mean([r['ret'] for r in rows]),2), "hold": round(np.mean([r['hold'] for r in rows]),1),
            "first_half_expR": None,
            "H1/H2 expR": "%.2f / %.2f" % tuple(np.mean([r["R"] for r in rows if (r["date"] < MID) == h]) for h in (True, False))}

res = []
byyear = {}
spy_ok = True
anyburst = (burst & liq)
for kind in ("burst_fresh", "burst", "surge5"):
    ev = events(kind)
    rows = [x for bt, b, t, s in ev if (x := trade(s, t))]
    res.append(summ(rows, f"{kind}: hottest name in group"))
    # control A: random bursting liquid stock anywhere, same date
    ctrlA, ctrlB = [], []
    for bt, b, t, s in ev:
        pool = anyburst.iloc[t]; pool = list(pool[pool].index)
        if pool and (x := trade(pool[rng.integers(len(pool))], t)): ctrlA.append(x)
        pool2 = (liq.iloc[t] & above21.iloc[t]); pool2 = list(pool2[pool2].index)
        if pool2 and (x := trade(pool2[rng.integers(len(pool2))], t)): ctrlB.append(x)
    res.append(summ(ctrlA, f"  control: random bursting stock, same day"))
    res.append(summ(ctrlB, f"  control: random liquid stock above 21EMA, same day"))
    for lab, rr in ((kind, rows), (kind + " ctrlA", ctrlA), (kind + " ctrlB", ctrlB)):
        y = pd.DataFrame(rr)
        if len(y):
            g = y.groupby(y.date.dt.year).R
            byyear[lab] = g.mean().round(2).astype(str) + " (" + g.size().astype(str) + ")"
df = pd.DataFrame(res).drop(columns=["first_half_expR"])
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(f"bars {C.index[WARM].date()} → {C.index[-1].date()}, trail EMA{TRAIL}")
print(df.to_string(index=False))
print(pd.DataFrame(byyear).T.to_string())
