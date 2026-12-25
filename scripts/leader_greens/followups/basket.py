# First-pass basket / DCA / accumulation test on the early-leaders flag (ours, 2026-12-25).
import json
import numpy as np, pandas as pd
P = "/mnt/project-files/leader-greens/"
d = pd.read_parquet(P + "next/edges/edge1_scores.parquet")
ac = pd.read_parquet(P + "panel/ac.parquet")
dates = ac.index
A = ac.to_numpy(dtype=float)
col = {c: i for i, c in enumerate(ac.columns)}
T = len(dates)
d = d[d.PTS.notna()].copy()
d["flag"] = d.F_PTS5
d["c"] = d.ticker.map(col)
d = d[d.c.notna()]
d["c"] = d.c.astype(int)
weeks = sorted(d.t.unique())
print("weeks", len(weeks), dates[weeks[0]].date(), dates[weeks[-1]].date(), "rows", len(d), "flag rows", int(d.flag.sum()))
q = A[:, col["QQQ"]]

def fwd(c, t0, t1):
    if t1 >= T: return np.nan
    a, b = A[t0, c], A[t1, c]
    if not (a > 0 and b > 0): return np.nan
    return b / a - 1

out = {}
# A) event baskets: enter next close, hold H
for H in (63, 126, 252):
    rows = []
    for t in weeks:
        e = t + 1
        if e + H >= T: continue
        g = d[d.t == t]
        rf = [fwd(c, e, e + H) for c in g[g.flag].c]
        ru = [fwd(c, e, e + H) for c in g.c]
        rf = [x for x in rf if x == x]; ru = [x for x in ru if x == x]
        if not rf or not ru: continue
        rows.append(dict(t=t, yr=dates[t].year, nf=len(rf), bf=np.mean(rf), bu=np.mean(ru), q=q[e + H] / q[e] - 1,
                         f2x=np.mean(np.array(rf) >= 1.0), u2x=np.mean(np.array(ru) >= 1.0),
                         fmed=np.median(rf), umed=np.median(ru)))
    r = pd.DataFrame(rows)
    yr = r.groupby("yr").apply(lambda x: pd.Series(dict(bf=x.bf.mean(), bu=x.bu.mean(), q=x.q.mean(), n=len(x))), include_groups=False)
    out[f"event_H{H}"] = dict(weeks=len(r), basket_mean=r.bf.mean(), universe_mean=r.bu.mean(), qqq_mean=r.q.mean(),
        basket_median_week=r.bf.median(), member_median=r.fmed.mean(), universe_member_median=r.umed.mean(),
        beat_universe_pct=(r.bf > r.bu).mean(), beat_qqq_pct=(r.bf > r.q).mean(), member_double_pct=r.f2x.mean(), universe_double_pct=r.u2x.mean(),
        by_year={int(k): {kk: round(float(vv), 4) for kk, vv in v.items()} for k, v in yr.iterrows()})

# B) rolling accumulation portfolio: weekly cohorts, equal weight within cohort, held H sessions; cohorts equal-weighted (J-T style)
def portfolio(H, which, dca=1, trend_exit=False):
    t0 = weeks[0] + 1  # noqa: F841
    daily = np.zeros(T); cnt = np.zeros(T)
    s50 = None
    if trend_exit:
        s50 = pd.DataFrame(A).rolling(50, min_periods=50).mean().to_numpy()
    for t in weeks:
        g = d[d.t == t]
        cs = list(g[g.flag].c) if which == "flag" else list(g.c)
        if not cs: continue
        e = t + 1
        end = min(e + H, T - 1)
        if end <= e: continue
        # member value paths
        paths = []
        for c in cs:
            seg = A[e:end + 1, c]
            if not (seg[0] > 0) or np.isnan(seg).all(): continue
            seg = pd.Series(seg).ffill().to_numpy()
            if dca > 1:
                # buy in dca tranches, one a week (5 sessions apart); cash waits at 0 return
                v = np.zeros(len(seg)); 
                for k in range(dca):
                    s = 5 * k
                    if s >= len(seg): break
                    part = np.ones(len(seg)) / dca
                    part[s:] = seg[s:] / seg[s] / dca
                    v += part
                seg = v
            else:
                seg = seg / seg[0]
            if trend_exit:
                m = s50[e:end + 1, c]; px = A[e:end + 1, c]
                below = np.where((px < m) & (np.arange(len(px)) >= 5))[0]
                if len(below):
                    k = below[0]
                    seg[k + 1:] = seg[k]
            paths.append(seg)
        if not paths: continue
        V = np.mean(paths, axis=0)
        r = V[1:] / V[:-1] - 1
        daily[e + 1:end + 1] += r
        cnt[e + 1:end + 1] += 1
    m = cnt > 0
    ret = np.where(m, daily / np.maximum(cnt, 1), 0.0)
    s, eidx = np.argmax(m), len(m) - 1 - np.argmax(m[::-1])
    ret = ret[s:eidx + 1]
    eq = np.cumprod(1 + ret)
    yrs = len(ret) / 252
    cagr = eq[-1] ** (1 / yrs) - 1
    dd = (eq / np.maximum.accumulate(eq) - 1).min()
    sh = ret.mean() / ret.std() * np.sqrt(252)
    yr = pd.Series(ret, index=dates[s:eidx + 1]).groupby(lambda x: x.year).apply(lambda x: np.prod(1 + x) - 1)
    return dict(start=str(dates[s].date()), end=str(dates[eidx].date()), cagr=cagr, maxdd=dd, sharpe=sh, mar=cagr / -dd,
                by_year={int(k): round(float(v), 4) for k, v in yr.items()}), (s, eidx)

for H in (63, 126, 252):
    for which in ("flag", "universe"):
        res, span = portfolio(H, which)
        out[f"rolling_H{H}_{which}"] = res
s, eidx = span
qr = q[s:eidx + 1]; qret = qr[1:] / qr[:-1] - 1; qeq = qr / qr[0]
out["qqq"] = dict(cagr=qeq[-1] ** (252 / len(qret)) - 1, maxdd=(qeq / np.maximum.accumulate(qeq) - 1).min(), sharpe=qret.mean() / qret.std() * np.sqrt(252))
out["rolling_H126_flag_dca4"] = portfolio(126, "flag", dca=4)[0]
out["rolling_H252_flag_trend50"] = portfolio(252, "flag", trend_exit=True)[0]
out["rolling_H252_universe_trend50"] = portfolio(252, "universe", trend_exit=True)[0]
json.dump(out, open("/tmp/basketwork/basket_results.json", "w"), indent=1, default=float)
for k, v in out.items():
    print(k, {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != "by_year"})
