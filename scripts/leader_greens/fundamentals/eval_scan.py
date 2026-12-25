"""eval_scan.py - every fundamental, ownership and insider feature scored as LIFT OVER PRICE (FUND-EARLY, 2026-12-25). OURS.

Sample: base.parquet (early-leaders stock-weeks) + features_filed.parquet. For each feature, 2020-2026 (the years the price
model is walk-forward) unless said otherwise:
  auc_rs     ranks the 2x-leader label inside 5-point RS buckets, by era (2018-21 / 2022-26);
  add_*      the lift over price: top fifth minus bottom fifth inside date x fifth-of-the-price-model-score cells: 2x-leader rate,
             doubled within a year, RS 90 at a high within 63 sessions, 126-session return against QQQ, and R of the next
             prior-day-high break and of buying the close (prior-low stop, 50-day exit), each by era and by years ahead;
  ic, ic_res rank correlation per date with the 126-session return against the universe, raw and after the price score;
  noise      the feature shuffled among stocks inside the same cells (100 times): share of shuffles that beat the real gap.
Output: scan.csv.      Rerun: python3 -I scripts/leader_greens/fundamentals/eval_scan.py     (~3 min)
"""
import multiprocessing as mp
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np
import pandas as pd

OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))
PL = "R_st_prior_low_x_s50"
YS = ["lbl_big", "lbl_2x252", "lbl_leader63", "y_xs_qqq126", f"pdh_{PL}", f"close_{PL}"]
SHORT = dict(zip(YS, ["big", "x2", "lead63", "xs126", "pdhR", "closeR"]))
G = {}


def auc(y, x):
    ok = np.isfinite(y) & np.isfinite(x)
    y, x = y[ok], x[ok]
    n1 = y.sum()
    if n1 < 20 or n1 == len(y):
        return np.nan
    r = pd.Series(x).rank().to_numpy()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1))


def cell_gap(cell, top, bot, y, w_by="bot"):
    """sum over cells of (mean top - mean bottom), weighted by the smaller side."""
    ok = np.isfinite(y)
    n = G["nc"]
    a = ok & top
    b = ok & bot
    na, nb = np.bincount(cell[a], minlength=n), np.bincount(cell[b], minlength=n)
    sa, sb = np.bincount(cell[a], y[a], minlength=n), np.bincount(cell[b], y[b], minlength=n)
    u = (na > 0) & (nb > 0)
    if not u.any():
        return np.nan, 0
    w = np.minimum(na[u], nb[u])
    return float(((sa[u] / na[u] - sb[u] / nb[u]) * w).sum() / w.sum()), int(w.sum())


def one(f):
    d, x = G["d"], G["X"][f].to_numpy(float)
    r = dict(feature=f, cover=round(float(np.isfinite(x).mean()), 3))
    y = d.lbl_big.to_numpy(float)
    for nm, m in (("e1", d.year.to_numpy() <= 2021), ("e2", d.year.to_numpy() >= 2022)):
        num = den = 0
        for b in np.unique(d.rs5):
            k = m & (d.rs5.to_numpy() == b)
            a = auc(y[k], x[k])
            if np.isfinite(a):
                w = np.nansum(y[k])
                num += a * w
                den += w
        r[f"auc_rs_{nm}"] = round(num / den, 3) if den else np.nan
    w = d.LGBM.notna().to_numpy()
    cell = G["cell"]
    xs = pd.Series(np.where(w, x, np.nan))
    binary = xs.nunique() <= 4
    if binary:
        top, bot = (xs == xs.max()).to_numpy(), (xs == xs.min()).to_numpy()
    else:
        q = xs.groupby(G["date_i"]).rank(pct=True).to_numpy()
        top, bot = q > 0.8, q <= 0.2
    yrs = d.year.to_numpy()
    for Y in YS:
        yy = d[Y].to_numpy(float) * (100 if Y.startswith("lbl") else 1)
        g, n = cell_gap(cell, top, bot, yy)
        s = SHORT[Y]
        r[f"add_{s}"] = round(g, 3)
        r[f"add_{s}_e1"], _ = cell_gap(cell, top & (yrs <= 2021), bot, yy)
        r[f"add_{s}_e2"], _ = cell_gap(cell, top & (yrs >= 2022), bot, yy)
        by = [cell_gap(cell, top & (yrs == v), bot, yy)[0] for v in range(2020, 2027)]
        r[f"add_{s}_yrs"] = int(np.nansum(np.array(by) > 0))
        if Y in ("lbl_big", "y_xs_qqq126"):
            rng = np.random.default_rng(1)
            z, m = [], (top | bot) & np.isfinite(yy)
            ix = np.flatnonzero(m)
            order = ix[np.argsort(cell[ix], kind="stable")]
            cs = cell[order]
            for _ in range(100):
                p = order[np.lexsort((rng.random(len(order)), cs))]
                t2, b2 = np.zeros(len(x), bool), np.zeros(len(x), bool)
                t2[order], b2[order] = top[p], bot[p]
                z.append(cell_gap(cell, t2, b2, yy)[0])
            r[f"noise_{s}"] = round(float((np.abs(z) >= abs(g)).mean()), 2)
    # rank correlation per date with the return against the universe, raw and after the price score
    t = pd.DataFrame(dict(d=G["date_i"], x=x, y=d.y_xs_univ126.to_numpy(float), p=d.LGBM.to_numpy(float))).dropna()
    if len(t) > 5000:
        rk = t.groupby("d")[["x", "y", "p"]].rank(pct=True) - 0.5
        rk["d"] = t.d
        b = rk.groupby("d").apply(lambda z: pd.Series(dict(ic=z.x.corr(z.y), xp=z.x.corr(z.p), py=z.p.corr(z.y), n=len(z))), include_groups=False)
        b = b[b.n >= 40]
        part = (b.ic - b.xp * b.py) / np.sqrt((1 - b.xp ** 2) * (1 - b.py ** 2))
        r["ic"], r["ic_res"] = round(b.ic.mean(), 4), round(part.mean(), 4)
        r["ic_res_t26"] = round(part.mean() / (part.std() / np.sqrt(max(len(part) / 25, 2))), 2)  # one read per ~126 sessions
    return r


def load(clock="filed"):
    d = pd.read_parquet(OUT / "base.parquet")
    X = pd.read_parquet(OUT / f"features_{clock}.parquet")
    d["rs5"] = (d.rs // 5).astype(int)
    d["era"] = np.where(d.year <= 2021, 1, 2)
    G["d"], G["X"] = d, X
    G["date_i"] = pd.factorize(d.date)[0]
    q = d.groupby("date").LGBM.rank(pct=True)
    G["cell"] = (G["date_i"] * 5 + np.clip(np.ceil(q.fillna(1) * 5) - 1, 0, 4)).astype(int)
    G["nc"] = int(G["cell"].max() + 1)
    return d, X


def main():
    clock = sys.argv[1] if len(sys.argv) > 1 else "filed"
    d, X = load(clock)
    with mp.Pool(4) as p:
        t = pd.DataFrame(p.map(one, list(X.columns), chunksize=2))
    t = t.sort_values("add_big", ascending=False)
    t.to_csv(OUT / f"scan{'' if clock == 'filed' else '_' + clock}.csv", index=False)
    pd.set_option("display.width", 250)
    print(t[["feature", "cover", "auc_rs_e1", "auc_rs_e2", "add_big", "add_big_e1", "add_big_e2", "add_big_yrs", "noise_big", "add_x2", "add_lead63", "add_xs126",
             "add_xs126_e1", "add_xs126_e2", "add_xs126_yrs", "noise_xs126", "add_pdhR", "add_closeR", "ic", "ic_res"]].round(2).to_string())


if __name__ == "__main__":
    main()
