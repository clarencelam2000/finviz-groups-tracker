import sys
sys.argv = ['x', sys.argv[1], '10']
src = open('probe.py').read().split("res = []")[0]
# include all symbols in cache so picks tickers are priced
src = src.replace("syms = sorted({yahoo_symbol(t) for b in baskets.values() for v in b.values() for t in v})",
                  "syms = sorted(p.stem for p in CACHE.glob('*.json'))")
exec(src)
import picks_store
df = picks_store.load_history_df('/home/user/finviz-groups-tracker/data/picks/history', usecols=['date','ticker','group'])
df = df.drop_duplicates(['date','ticker'])
ind = baskets['industry']
mem = {b: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for b, v in ind.items()}
bc = pd.DataFrame({b: burst[c].sum(axis=1) for b, c in mem.items() if c})
sc = pd.DataFrame({b: surge[c].sum(axis=1) for b, c in mem.items() if c})
bd = bc >= 3
start = bd & ~bd.shift(1).rolling(20, min_periods=1).max().fillna(0).astype(bool)
neww = start.rolling(5, min_periods=1).max().fillna(0).astype(bool)
pos = {d: i for i, d in enumerate(dates)}
rows = []
for d, t, g in zip(pd.to_datetime(df.date), df.ticker, df.group):
    s = yahoo_symbol(t)
    if s not in C.columns or d not in pos or g not in bc.columns: continue
    x = trade(s, pos[d])
    if not x: continue
    x.update(new_wave=bool(neww.at[d, g]), g_surge=int(sc.at[d, g]), g_burst=int(bc.at[d, g]), s_burst=bool(burst.at[d, s]))
    rows.append(x)
R = pd.DataFrame(rows)
def line(lab, m):
    r = R[m]
    pd_ = r.groupby('date').R.mean()
    print(f"{lab:28s} n {len(r):6d} dates {len(pd_):3d} win {100*(r.R>0).mean():3.0f}% avgW {r.R[r.R>0].mean():5.2f} avgL {r.R[r.R<=0].mean():5.2f} "
          f"expR {r.R.mean():6.3f} per-date expR {pd_.mean():6.3f} >=5R {100*(r.R>=5).mean():4.1f}% max {r.R.max():5.1f}")
line("all picks", R.R == R.R)
line("group new wave (5d)", R.new_wave)
line("group surge 5+", R.g_surge >= 5)
line("group surge 3+", R.g_surge >= 3)
line("group burst day", R.g_burst >= 3)
line("group no burst", R.g_burst < 3)
line("stock's own burst", R.s_burst)
line("not stock burst", ~R.s_burst)
