"""Independent re-derivation (reviewer's own code, not the study's): count of 15% leader-break events and the
4-green-flag split of the 120-session new-high rate. Definitions read from the doc only:
  liquid = 50d avg dollar volume >= $20M and close >= $5; RS = 63/126/189/252 returns weighted 2/1/1/1 ranked 1-99;
  qualifying high = liquid, RS >= 90, close at its 252-session closing high; event = within 126 sessions of the last
  qualifying high, close <= 85% of the highest close since the qualifying high; one per run; event needs ~a year history.
  G1 close > 10% above 200SMA; G2 126-session return >= 30%; G3 volume < 2x 50d avg; G4 industry peers' median RS >= 75.
  nh120 = a close above the peak within 120 sessions; events with < 120 sessions left and no hit are dropped.
"""
import json
import numpy as np
import pandas as pd

P = "/mnt/project-files/leader-greens/panel/"
c = pd.read_parquet(P + "c.parquet").sort_index()
v = pd.read_parquet(P + "v.parquet").reindex_like(c)
# drop thin sessions (holiday / partial rows)
cnt = c.notna().sum(axis=1)
c, v = c[cnt > 0.8 * cnt.rolling(20, min_periods=1).median()], v[cnt > 0.8 * cnt.rolling(20, min_periods=1).median()]
c = c.ffill(limit=5)
v = v.fillna(0)
score = 2 * (c / c.shift(63) - 1) + (c / c.shift(126) - 1) + (c / c.shift(189) - 1) + (c / c.shift(252) - 1)
rs = (score.rank(axis=1, pct=True) * 99).clip(lower=1).round()
dv50 = (c * v).rolling(50, min_periods=50).mean()
liq = (dv50 >= 20e6) & (c >= 5)
hi = c.rolling(252, min_periods=200).max()
s200 = c.rolling(200, min_periods=200).mean()
v50 = v.rolling(50, min_periods=20).mean()
ret126 = c / c.shift(126) - 1

ind = json.load(open(P + "industry_members.json"))["industries"]
t2g = {}
for gname, ms in ind.items():
    for m in ms:
        t2g.setdefault(m, gname)
cols = list(c.columns)
gidx = {}
for j, t in enumerate(cols):
    if t in t2g:
        gidx.setdefault(t2g[t], []).append(j)

C, RS, LQ, HI = c.to_numpy(), rs.to_numpy(), liq.to_numpy(), hi.to_numpy()
n = len(C)
ev = []
for j in range(C.shape[1]):
    x = C[:, j]
    lastq, peak, armed = -10**9, np.nan, False
    for t in range(n):
        if not np.isfinite(x[t]):
            continue
        if LQ[t, j] and RS[t, j] >= 90 and np.isfinite(HI[t, j]) and x[t] >= HI[t, j]:
            lastq, armed = t, True
            peak = x[t]  # a 252-session closing high is >= every close the run could hold
        if lastq < 0:
            continue
        peak = max(peak, x[t])
        if armed and t - lastq <= 126 and x[t] <= 0.85 * peak and LQ[t, j]:
            ev.append((t, j, peak))
            armed = False
E = pd.DataFrame(ev, columns=["t", "j", "pk"])
E = E[E.t >= 260].reset_index(drop=True)
t, j = E.t.to_numpy(), E.j.to_numpy()
E["date"] = c.index[t]
E["ticker"] = [cols[k] for k in j]
E["G1"] = (C[t, j] / s200.to_numpy()[t, j] - 1) > 0.10
E["G2"] = ret126.to_numpy()[t, j] >= 0.30
E["G3"] = (v.to_numpy()[t, j] / v50.to_numpy()[t, j]) < 2
pm = []
for tt, jj in zip(t, j):
    peers = [p for p in gidx.get(t2g.get(cols[jj]), []) if p != jj]
    pm.append(np.nanmedian(RS[tt, peers]) if len(peers) >= 3 else np.nan)
E["G4"] = np.array(pm) >= 75
E["greens4"] = E[["G1", "G2", "G3", "G4"]].sum(axis=1)
nh = []
for tt, jj, pk in zip(t, j, E.pk):
    fut = C[tt + 1: tt + 121, jj]
    hit = np.nanmax(fut) > pk if len(fut) else False
    nh.append(1.0 if hit else (0.0 if n - 1 - tt >= 120 else np.nan))
E["nh120"] = nh
E.to_parquet("/mnt/project-files/leader-greens/review/replication/indep/indep_events15.parquet")
print("events", len(E), "tickers", E.ticker.nunique(), E.date.min().date(), E.date.max().date())
print("base nh120", round(E.nh120.mean(), 3))
print(E.groupby("greens4").nh120.agg(["size", "count", "mean"]).round(3))
