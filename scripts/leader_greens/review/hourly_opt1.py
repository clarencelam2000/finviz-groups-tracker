"""Hourly check of option 1's E5 'p' fills (2024-02+), using opt5's hourly cache and opt5's walk() (undercut first,
then reclaim; stop 0.1 ATR under the low so far; same-day stop-out). Compares daily-p R with hourly R on the same events."""
import sys
sys.path.insert(0, "/mnt/project-files/leader-greens/review/replication/code")
sys.path.insert(0, "/home/claude/finviz-groups-tracker/scripts/leader_greens/opt5")
import pandas as pd, lg_core as g
from hourly_fill import walk
E = pd.read_parquet("e15b_checked.parquet")
M = "E5_R_st_01atr_daylow_x_s50"
D = g.base(g.load())
C, H, L, O, A = (D[k].to_numpy(float) for k in "CHLOA"); s50 = D["s50"].to_numpy(float)
idx = D["C"].index
Hh = pd.read_parquet("/mnt/project-files/leader-greens/opt5/hourly/hourly.parquet").sort_values(["ticker", "ts"])
grp = {k: v[["o", "h", "l", "c"]].to_numpy(float) for k, v in Hh.groupby(["ticker", "date"])}
rows = []
for _, e in E[E[M].notna()].iterrows():
    j, k = int(e.j), int(e.t + e.E5_lag)
    d = idx[k]
    if d < pd.Timestamp("2024-02-01"):
        continue
    b = grp.get((e.ticker, d.normalize()))
    if b is None or len(b) < 4 or abs(b[-1, 3] / C[k, j] - 1) > 0.02:
        continue
    lvl, a = L[k - 1, j], A[k, j]
    f, st, sd = walk(b, lvl, "ur", a)
    r = dict(i=e.name, g4=e.g4, dailyR=e[M], daily_w=e.E5_stop_atr_main, filled=f, opened_above=O[k, j] >= lvl)
    if f:
        risk = lvl - st + 2 * g.SLIP_ATR * a
        r["h_w"] = (lvl - st) / a
        if sd:
            r["hR"] = (st - lvl - 2 * g.SLIP_ATR * a) / risk
        else:
            r["hR"] = g.sim2(k, lvl, st, H[:, j], L[:, j], C[:, j], O[:, j], A[:, j], exit_ma=s50[:, j])[0]
        r["sameday"] = sd
    rows.append(r)
X = pd.DataFrame(rows)
F = X[X.filled == True]
out = [f"option-1 E5 fills 2024-02+ with hourly bars: {len(X)}; hourly fill rate {X.filled.mean():.1%}; same-day stop {F.sameday.mean():.1%}",
       f"same events, daily-p R {X.dailyR.mean():+.3f} (all {len(X)}) vs hourly R {F.hR.sum()/len(X):+.3f} per event / {F.hR.mean():+.3f} per fill",
       ]
for name, s in [("3+ flags", X.g4 >= 3), ("3+ flags & daily stop<=0.5", (X.g4 >= 3) & (X.daily_w <= 0.5))]:
    xs = X[s]; fs = xs[xs.filled == True]
    out.append(f"{name}: n {len(xs)} daily-p {xs.dailyR.mean():+.3f}; hourly per event {fs.hR.sum()/max(len(xs),1):+.3f}, per fill {fs.hR.mean():+.3f} (fills {len(fs)})")
xs = X[(X.g4 >= 3) & X.filled]; fs = xs[xs.h_w <= 0.5]
out.append(f"3+ flags & HOURLY stop<=0.5 (implementable filter): n {len(fs)} hourly R {fs.hR.mean():+.3f}")
out.append("by opened_above, daily-p vs hourly per event: " + X.assign(hRe=X.hR.fillna(0)).groupby("opened_above")[["dailyR", "hRe"]].mean().round(3).to_string().replace("\n", " | "))
txt = "\n".join(out); print(txt); open("hourly_opt1.txt", "w").write(txt)
