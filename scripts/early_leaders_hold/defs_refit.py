"""defs_refit.py — walk-forward new pass marks for the six early-leader checks, one set per definition (EARLY-DEFS, 2026-12-28).

Question (ours, from the owner's "60% winners in 18 months"): would other pass marks win more often? For each test year
2008+ each of the six inputs gets the cut AND direction (>= or <=) with the largest gap between passing and failing
stocks, fit only on dates whose 18-month outcome was already over before that year. A stock then needs 5 of 6.
Same panel, gate, entry (flag day's close) and first-flag rule as defs_batch.py; the same-date base is every qualifying
stock. Rerun (after signals.py wide): python3 -I defs_refit.py -> $OUT_DEFS/refit.csv, refit_cuts.csv
"""
import os, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv
warnings.simplefilter("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import load, CUT      # noqa: E402

EL = Path(os.environ.get("EL", "/tmp/el"))
OUT = Path(os.environ.get("OUT_DEFS", Path(__file__).resolve().parents[2] / "knowledge" / "early_leaders_defs"))
H, EPISODE, FIRST_TEST = 378, 63, 2008       # 18 months; first-flag gap as defs_batch; first test year
QS = np.arange(.1, .91, .1)                  # candidate cuts: deciles of the training rows
INPUTS = (("RS", "rs", 1), ("vol", "vol", 1), ("off", "off", 1), ("rsl", "rsl", -1), ("rise", "rise", 1), ("peers", "peers", 1))


def main():
    D = load("wide"); C = np.where(D["C"] > 0, D["C"], np.nan); T, N = C.shape
    dates = pd.DatetimeIndex(D["dates"]); names = D["names"]
    TR = np.load(EL / "wide_TR.npy"); hi = np.load(EL / "wide_H.npy"); hi = np.where(hi > 0, hi, np.nan)
    P = pd.DataFrame(C * TR).ffill().to_numpy(); Hh = np.where(np.isfinite(hi), hi * TR, P)
    f = {k: np.load(EL / f"feat_wide/{k}.npy") for k in ("pts", "RS", "vol", "off", "rsl", "rise", "peers")}
    ok = (f["pts"] >= 0) & ~np.isin(names, ["SPY", "QQQ", "IWM"])[None, :]
    ok[:dates.searchsorted(pd.Timestamp("2003-01-01"))] = False
    ok[T - H:] = False                        # outcome not finished
    tt, jj = np.nonzero(ok); n = len(tt)
    ret = (P[np.minimum(tt + H, T - 1), jj] / P[tt, jj] - 1)   # ffill holds a stopped stock at its last price
    mx = np.empty(n)
    for j in np.unique(jj):
        s = jj == j
        ext = np.concatenate([Hh[:, j], np.full(H + 1, P[-1, j])])
        mx[s] = np.nanmax(swv(ext, H)[tt[s] + 1], axis=1) / P[tt[s], j] - 1
    med = pd.Series(ret).groupby(tt).transform("median").to_numpy()
    Y = {"ends higher": ret > 0, "beats the typical stock": ret > med, "doubles at some point": mx >= 1}
    X = {k: f[k][tt, jj] for k, _, _ in INPUTS}
    year = dates.year.to_numpy()[tt]
    start = {y: dates.searchsorted(pd.Timestamp(f"{y}-01-01")) for y in range(FIRST_TEST, dates[-1].year + 1)}
    train_week = (tt % 5) == 0

    def firsts(mask):
        ix = np.flatnonzero(mask); o = ix[np.lexsort((tt[ix], jj[ix]))]
        new = np.r_[True, (jj[o][1:] != jj[o][:-1]) | (tt[o][1:] - tt[o][:-1] > EPISODE)]
        return o[new]

    cuts_log, flags = [], {"app pass marks": sum((X[k] >= CUT[c]) if d > 0 else (X[k] <= CUT[c]) for k, c, d in INPUTS) >= 5}
    for name, y in Y.items():
        fl = np.zeros(n, bool)
        for yr, a in start.items():
            tr = np.flatnonzero(train_week & (tt + H < a)); te = year == yr
            if not te.any() or len(tr) < 1000:
                continue
            pts = np.zeros(te.sum(), int)
            for k, _, _ in INPUTS:
                v = X[k][tr]; best = (-1, None, 1)
                for c in np.unique(np.nanquantile(v, QS)):
                    for d in (1, -1):
                        p = v >= c if d > 0 else v <= c
                        if .1 <= p.mean() <= .9:
                            gap = abs(y[tr][p].mean() - y[tr][~p].mean()) if (y[tr][p].mean() > y[tr][~p].mean()) else -1
                            if gap > best[0]:
                                best = (gap, c, d)
                if best[1] is not None:
                    pts += (X[k][te] >= best[1]) if best[2] > 0 else (X[k][te] <= best[1])
                    cuts_log.append(dict(definition=name, year=yr, input=k, direction=">=" if best[2] > 0 else "<=", cut=round(float(best[1]), 2), train_gap_pts=round(best[0] * 100, 1)))
            fl[te] = pts >= 5
        flags[f"refit for: {name}"] = fl
    rows = []
    base = {name: pd.Series(y).groupby(tt).mean() for name, y in Y.items()}
    base_ret = pd.Series(ret).groupby(tt).mean()
    for fn, m in flags.items():
        sel = firsts(m); sel = sel[year[sel] >= FIRST_TEST]
        for pn, a, b in (("2008-25", 2008, 2030), ("2008-17", 2008, 2017), ("2018-25", 2018, 2030)):
            s = sel[(year[sel] >= a) & (year[sel] <= b)]
            if not len(s):
                continue
            r = dict(marks=fn, period=pn, flags=len(s), ret_mean=ret[s].mean() * 100, ret_median=np.median(ret[s]) * 100, ret_mean_all=base_ret.reindex(tt[s]).mean() * 100)
            for name, y in Y.items():
                r[name] = y[s].mean() * 100; r[name + " (all)"] = base[name].reindex(tt[s]).mean() * 100
            rows.append(r)
    pd.DataFrame(rows).round(1).to_csv(OUT / "refit.csv", index=False)
    pd.DataFrame(cuts_log).to_csv(OUT / "refit_cuts.csv", index=False)
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows).round(1).to_string(index=False))
    L = pd.DataFrame(cuts_log); print(L[L.year == L.year.max()].to_string(index=False))


if __name__ == "__main__":
    main()
