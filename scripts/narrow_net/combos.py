#!/usr/bin/env python3
"""narrow_net/combos.py — NARROW-NET round 2: cuts in pairs and stacks, picked on 2003-14 only and read on 2015-26 (dated lists), at
$1B / $5B / $10B floors. Research only; every rule ours.

Single-cut pool: for each feature, the keep-above or keep-below threshold (tenths) with the best 2003-14 R kept, keeping >= 50% of trades.
Pairs: every pair of the 25 best pool cuts by 2003-14 lift, both kept; ranked on 2003-14; read on 2015-26.
Greedy stack: add the pool cut that most raises 2003-14 R kept while the stack keeps >= 20% of trades, up to 5 cuts; each step read on 2015-26.
Rerun:  python3 -I scripts/narrow_net/combos.py --dated /p/dated_trades.parquet --out knowledge/narrow_net/r2
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

SKIP = {"kind", "j", "c", "fill", "stop", "intraday", "lvl", "R", "r21", "hold", "why", "date", "sym", "industry", "yr", "era", "sd",
        "stop_atr", "stop_pct"}   # stop width moves R by construction; tested apart


def prep(D):
    D = D.copy()
    D["yr"] = D.date.dt.year
    D["era"] = (D.yr >= 2015).astype(int)
    for k in ("pdh", "uar", "lb15ur", "lb15pdh", "bo52"):
        m = D.kind == k
        g = D[m].groupby("date")
        D.loc[m, "n_day"] = g.R.transform("size")
        D.loc[m, "n_ind_day"] = D[m].groupby(["date", "industry"]).R.transform("size")
    return D


def pool(x: pd.DataFrame, feats) -> list[tuple[str, str, float, np.ndarray]]:
    a = x[x.era == 0]
    out = []
    for f in feats:
        v = a[f].to_numpy(float)
        if np.isfinite(v).sum() < 200:
            continue
        best = None
        for t in np.nanquantile(v, np.arange(0.1, 1.0, 0.1)):
            for side in ("ge", "le"):
                m = ((v >= t) if side == "ge" else (v <= t)) | ~np.isfinite(v)
                if m.mean() < 0.5:
                    continue
                r = a.R.to_numpy()[m].mean()
                if best is None or r > best[0]:
                    best = (r, side, t)
        if best:
            vv = x[f].to_numpy(float)
            mm = ((vv >= best[2]) if best[1] == "ge" else (vv <= best[2])) | ~np.isfinite(vv)
            out.append((f, best[1], best[2], mm, best[0] - a.R.mean()))
    return sorted(out, key=lambda z: -z[4])


def read(x, m):
    R = x.R.to_numpy()
    e = x.era.to_numpy()
    k0, k1 = m & (e == 0), m & (e == 1)
    return dict(share=m.mean(), R_keep=R[m].mean(), R_drop=R[~m].mean() if (~m).any() else np.nan, is_R=R[k0].mean(), oos_R=R[k1].mean(),
                oos_drop=R[~m & (e == 1)].mean(), oos_base=R[e == 1].mean(), is_base=R[e == 0].mean(), oos_n=int(k1.sum()),
                oos_totR=R[k1].sum() / R[e == 1].sum() if R[e == 1].sum() else np.nan)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dated", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    D = prep(pd.read_parquet(a.dated))
    feats = [c for c in D.columns if c not in SKIP and D[c].dtype.kind in "fib"]
    out = Path(a.out)
    pairs, stacks = [], []
    for kind in ("pdh", "uar", "lb15ur", "lb15pdh", "bo52"):
        for floor in (1, 5, 10):
            x = D[(D.kind == kind) & ((D.mcap_b >= floor) if floor > 1 else True)].reset_index(drop=True)
            P = pool(x, feats)
            top = P[:25]
            for (f1, s1, t1, m1, _), (f2, s2, t2, m2, _) in itertools.combinations(top, 2):
                m = m1 & m2
                if m.mean() < 0.25:
                    continue
                pairs.append(dict(kind=kind, floor=floor, cut=f"{f1} {s1} {t1:.3g} & {f2} {s2} {t2:.3g}", **read(x, m)))
            m = np.ones(len(x), bool)
            used = []
            for step in range(5):
                best = None
                for f, s, t, mm, _ in P:
                    if f in used:
                        continue
                    k = m & mm
                    if k.mean() < 0.2:
                        continue
                    r = x.R.to_numpy()[k & (x.era.to_numpy() == 0)].mean()
                    if best is None or r > best[0]:
                        best = (r, f, s, t, mm)
                if best is None:
                    break
                m = m & best[4]
                used.append(best[1])
                stacks.append(dict(kind=kind, floor=floor, step=step + 1, added=f"{best[1]} {best[2]} {best[3]:.3g}", **read(x, m)))
            print(kind, floor, len(x), "pool", len(P), flush=True)
    Pp = pd.DataFrame(pairs)
    St = pd.DataFrame(stacks)
    Pp.to_csv(out / "pairs.csv.gz", index=False, float_format="%.4g")
    St.to_csv(out / "stacks.csv", index=False, float_format="%.4g")
    # how did the 2003-14 winners do afterwards?
    Pp["is_lift"] = Pp.is_R - Pp.is_base
    Pp["oos_lift"] = Pp.oos_R - Pp.oos_base
    best = Pp.sort_values("is_lift", ascending=False).groupby(["kind", "floor"]).head(10)
    summ = dict(pairs_tested=len(Pp), stacks=len(St),
                top10_is_pairs_oos_lift_mean={f"{k[0]} {k[1]}B": v for k, v in best.groupby(["kind", "floor"]).oos_lift.mean().round(3).items()},
                share_of_pairs_oos_positive=float((Pp.oos_lift > 0).mean()))
    (out / "combos_summary.json").write_text(json.dumps({str(k): v for k, v in summ.items()}, indent=1, default=str))
    pd.set_option("display.width", 250)
    print(St.round(2).to_string(index=False))
    print(best.groupby(["kind", "floor"]).head(3)[["kind", "floor", "cut", "share", "is_R", "is_base", "oos_R", "oos_base", "oos_drop"]].round(2).to_string(index=False))
    print(json.dumps({str(k): str(v) for k, v in summ.items()})[:1500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
