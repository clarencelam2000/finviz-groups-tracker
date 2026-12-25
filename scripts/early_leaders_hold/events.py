"""events.py — the list as an event study on both panels: what a flagged name did next against the rest of the gate and QQQ (ours).
Buy = next session's open; a delisted name keeps its last traded price (buyout price or what was left). Total return (dividends in).
First flag of an episode = no flag in the prior 21 sessions. Rerun: python3 -I events.py wide|radar -> prints + $OUT/events_{panel}.csv"""
import os, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
EL = Path(os.environ.get("EL", "/tmp/el")); OUT = Path(os.environ.get("OUT", "/mnt/project-files/early-leaders/out")); OUT.mkdir(exist_ok=True)


def prices(panel):
    m = pd.read_pickle(EL / f"sigmeta_{panel}.pkl")
    if panel == "wide":
        X = {k: np.load(EL / f"wide_{k}.npy") for k in "OHLC"}; TR = np.load(EL / "wide_TR.npy")
        X = {k: v * TR for k, v in X.items()}
    else:
        LG = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
        F = {k: pd.read_parquet(LG / f"panel/{k}.parquet").reindex(m["dates"]) for k in "ohlc"}; ac = pd.read_parquet(LG / "panel/ac.parquet").reindex(m["dates"])
        f = (ac / F["c"]).to_numpy(); X = {k.upper(): (F[k].to_numpy() * f).astype(np.float32) for k in "ohlc"}
    C = pd.DataFrame(X["C"]).ffill().to_numpy(np.float32)     # ffill to the end: a delisted name sits at its last price
    lastbar = np.array([np.max(np.where(np.isfinite(X["C"][:, j]))[0], initial=-1) for j in range(C.shape[1])])
    O = np.where(np.isfinite(X["O"]), X["O"], C); H = np.where(np.isfinite(X["H"]), X["H"], C); L = np.where(np.isfinite(X["L"]), X["L"], C)
    return m, O.astype(np.float32), H.astype(np.float32), L.astype(np.float32), C, lastbar


if __name__ == "__main__":
    p = sys.argv[1]; m, O, H, L, C, last = prices(p); d = m["dates"]; T, N = C.shape
    pts = np.load(EL / f"feat_{p}/pts.npy"); q = C[:, m["names"].index("QQQ")]
    hx = lambda n: pd.DataFrame(C[::-1]).rolling(n, min_periods=1).max().to_numpy()[::-1]
    mx = hx(252)
    rows = []
    for t in range(252, T - 2, 5):
        js = np.where(pts[t] >= 0)[0]; e = t + 1
        b = O[e, js]
        r = dict(t=t, j=js, pts=pts[t, js], yr=d[t].year)
        for h in (21, 63, 126, 252):
            r[f"f{h}"] = C[e + h, js] / b - 1 if e + h < T else np.full(len(js), np.nan); r[f"q{h}"] = q[e + h] / q[e] - 1 if e + h < T else np.nan
        r["dbl"] = (mx[e, js] / b >= 2).astype(float) if e + 252 < T else np.full(len(js), np.nan)
        r["gone"] = (last[js] < min(e + 252, T - 5)).astype(float) if e + 252 < T else np.full(len(js), np.nan)
        rows.append(pd.DataFrame(r))
    E = pd.concat(rows); E["flag"] = E.pts >= 5; E.to_parquet(EL / f"events_{p}.parquet")
    E["era"] = pd.cut(E.yr, [2000, 2007, 2012, 2017, 2021, 2026], labels=["02-07", "08-12", "13-17", "18-21", "22-26"])
    def tab(g):
        a = g[g.flag]; b = g[~g.flag]
        o = dict(n=len(a), weeks=a.t.nunique())
        for h in (63, 126, 252): o |= {f"flag{h}": a[f"f{h}"].mean() * 100, f"rest{h}": b[f"f{h}"].mean() * 100, f"qqq{h}": a[f"q{h}"].mean() * 100}
        o |= dict(med126=a.f126.median() * 100, medr126=b.f126.median() * 100, dbl=a.dbl.mean() * 100, dbl_r=b.dbl.mean() * 100, half=(a.f252 < -.5).mean() * 100, half_r=(b.f252 < -.5).mean() * 100, gone=a.gone.mean() * 100)
        return pd.Series(o).round(1)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    A = pd.concat([E.groupby("era", observed=True).apply(tab), E.groupby("yr").apply(tab), pd.DataFrame(tab(E)).T.rename(index={0: "all"})])
    A.to_csv(OUT / f"events_{p}.csv"); print(p); print(A.to_string())
    print(E.groupby("pts")[["f63", "f126", "f252", "dbl"]].mean().mul(100).round(1).T.to_string())
