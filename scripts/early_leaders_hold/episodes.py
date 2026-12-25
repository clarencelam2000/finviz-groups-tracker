"""episodes.py — each washout since 2003 on its own: the names the playbook bought, against random gate names bought the same days, QQQ and IWM (ours).
One buy a name an episode, at the next open after its first night on the list with its industry in the top 40% by 200-day slope; held 252 sessions.
Rerun: python3 -I episodes.py -> $OUT/episodes.csv, episode_trades.csv"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from account import *
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)


def switch(W, th=.35, w=126):
    m = W.mk; return (m.uni200.rolling(w).min() <= th).to_numpy() & (m.qqq > m.q200).to_numpy()


def episodes(gt, t0, gap=126):
    on = [t for t in np.where(gt)[0] if t >= t0]; ep = []
    for t in on:
        if not ep or t - ep[-1][-1] > gap: ep.append([t, t])
        ep[-1][-1] = t
    return ep


if __name__ == "__main__":
    OUT = Path(os.environ.get("OUT", "/mnt/project-files/early-leaders/out")); W = World("wide"); gt = switch(W); grs = W.F("grs"); names = W.m["names"]; iwm = W.C[:, names.index("IWM")].astype(float)
    uniC = np.where(W.F("uni"), 1, np.nan); rng = np.random.default_rng(0); H = 252; rows, tr = [], []
    for a, b in episodes(gt, W.t("2003-01-02")):
        sig = np.zeros(W.N, bool); T_, J_ = [], []
        for t in range(a, b + 1):
            if not gt[t] or t + 1 >= W.T: continue
            js = np.where((W.pts[t] >= 5) & (grs[t] >= .6) & ~sig)[0]; sig[js] = True; T_ += [t] * len(js); J_ += list(js)
        if not J_: continue
        T_, J_ = np.array(T_), np.array(J_); e = T_ + 1; x = np.minimum(e + H, W.T - 1); full = (e + H < W.T)
        r = W.C[x, J_] / W.O[e, J_] - 1; q = W.q[x] / W.q[e] - 1; i = iwm[x] / iwm[e] - 1
        mx = np.array([W.C[p:y + 1, j].max() / W.O[p, j] - 1 for p, y, j in zip(e, x, J_)]); mn = np.array([W.C[p:y + 1, j].min() / W.O[p, j] - 1 for p, y, j in zip(e, x, J_)])
        rr = []; r5 = []
        for t, p, y in zip(T_, e, x):
            js = np.where((W.pts[t] >= 0) & (W.pts[t] < 5))[0]; rr.append((W.C[y, js] / W.O[p, js] - 1).mean()); 
            j5 = np.where((W.pts[t] >= 5) & (grs[t] < .6))[0]; r5.append((W.C[y, j5] / W.O[p, j5] - 1).mean() if len(j5) else np.nan)
        rows.append(dict(on=W.dates[a].date(), last_on=W.dates[b].date(), names=len(J_), first10=r[np.argsort(T_, kind="stable")[:10]].mean() * 100, list=r.mean() * 100, median=np.median(r) * 100, rest_gate=np.nanmean(rr) * 100, flag_weak_group=np.nanmean(r5) * 100, qqq=q.mean() * 100, iwm=i.mean() * 100,
                         beat_qqq=(r > q).mean() * 100, doubled=(mx >= 1).mean() * 100, half=(r < -.5).mean() * 100, complete=full.mean() * 100))
        for t, j, a1, a2, a3, a4, fl in zip(T_, J_, r, q, mx, mn, full): tr.append(dict(episode=str(W.dates[a].date()), flagged=W.dates[t].date(), ticker=names[j], industry=W.m["ind"][j], buy=round(float(W.O[t + 1, j]), 2), ret252=a1, qqq252=a2, best=a3, worst=a4, complete=fl))
    d = pd.DataFrame(rows); d.to_csv(OUT / "episodes.csv", index=False); print(d.round(0).to_string()); tr = pd.DataFrame(tr); tr.to_csv(OUT / "episode_trades.csv", index=False)
    print("avg of episodes, complete:", d[d.complete == 100][["first10", "list", "rest_gate", "flag_weak_group", "qqq", "iwm", "doubled", "half"]].mean().round(1).to_dict(), "beat QQQ in", int((d.list > d.qqq).sum()), "of", len(d), "| beat rest", int((d.list > d.rest_gate).sum()))
    for ep, g in tr.groupby("episode"): print(ep, len(g), "best:", ", ".join(f"{x.ticker} {x.ret252 * 100:+.0f}%" for x in g.nlargest(8, "ret252").itertuples()), "| worst:", ", ".join(f"{x.ticker} {x.ret252 * 100:+.0f}%" for x in g.nsmallest(4, "ret252").itertuples()))
