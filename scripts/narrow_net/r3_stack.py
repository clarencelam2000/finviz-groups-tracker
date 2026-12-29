#!/usr/bin/env python3
"""narrow_net/r3_stack.py — NARROW-NET round 3: walk-forward reads of the round-3 winners.
Every threshold here is re-picked on 2003-14 trades only and read on 2015-26 (the batch in r3_eval.py used all years for its quantiles).
1) each passing cut alone, on the whole dated list and on what the four round-2 cuts keep;
2) a greedy stack on the four-cut list: at each step the cut with the best 2003-14 kept R that keeps 60%+ of the step's trades;
(accounts: r3_account.py)
Rerun:  python3 -I scripts/narrow_net/r3_stack.py --trades /p/r3_trades.parquet --cuts knowledge/narrow_net/r3 --out knowledge/narrow_net/r3
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r3_eval import lists  # noqa: E402


def mask_from(cut: str, v: np.ndarray, train: np.ndarray, dayv: bool = False, di=None):
    """rebuild a batch cut with its quantiles taken from the training rows (days once each for market features)."""
    ok = np.isfinite(v)
    tv = v[train & ok]
    if dayv:
        tv = pd.Series(v[train & ok]).groupby(di[train & ok]).first().to_numpy()
    if len(tv) < 50:
        return None, None
    m = re.match(r"(>=|<=) p(\d+)", cut)
    if m:
        t = np.quantile(tv, int(m.group(2)) / 100)
        return ((v >= t) if m.group(1) == ">=" else (v <= t)) | ~ok, f"{m.group(1)} {t:.3g}"
    m = re.match(r"fifth (\d)", cut)
    if m:
        e = np.r_[-np.inf, np.quantile(tv, [0.2, 0.4, 0.6, 0.8]), np.inf]
        i = int(m.group(1)) - 1
        return ((v >= e[i]) & (v < e[i + 1])) | ~ok, f"{e[i]:.3g} to {e[i + 1]:.3g}"
    if cut == "middle 60%":
        lo, hi = np.quantile(tv, [0.2, 0.8])
        return ((v >= lo) & (v <= hi)) | ~ok, f"{lo:.3g} to {hi:.3g}"
    m = re.match(r"band (-?[\d.]+) to (-?[\d.]+)", cut) or re.match(r"band (\d+)-(\d+)", cut)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        return ((v >= lo) & (v < hi)) | ~ok, cut
    return None, None


def read(x, m):
    R, era = x.R.to_numpy(), x.era.to_numpy()
    yi = x.yr.to_numpy()
    yk = pd.Series(R[m]).groupby(yi[m]).mean()
    yd = pd.Series(R[~m]).groupby(yi[~m]).mean()
    both = yk.index.intersection(yd.index)
    return dict(share=m.mean(), keep=R[m].mean(), drop=R[~m].mean() if (~m).any() else np.nan,
                k0=R[m & (era == 0)].mean(), d0=R[~m & (era == 0)].mean(), k1=R[m & (era == 1)].mean(), d1=R[~m & (era == 1)].mean(),
                yrs=f"{int((yk[both] > yd[both]).sum())}/{len(both)}", totR=R[m].sum() / R.sum())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--cuts", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    D = pd.read_parquet(a.trades)
    Ls = lists(D)
    S = pd.read_csv(Path(a.cuts) / "stock_cuts.csv.gz")
    M = pd.read_csv(Path(a.cuts) / "market_cuts.csv.gz")
    cand = pd.concat([S[S.pass_all].assign(kind="stock"), M[M.pass_all].assign(kind="market")])
    cand["setup"] = cand.list.str.replace(r"_\d+B$", "", regex=True)
    cand = cand.drop_duplicates(["setup", "feat", "cut"])
    out = Path(a.out)
    rows = []
    for r in cand.itertuples():
        for f in (1, 5, 10):
            x = Ls[f"{r.setup}_{f}B"]
            tr = (x.era == 0).to_numpy()
            di = pd.factorize(x.date)[0]
            m, thr = mask_from(r.cut, x[r.feat].to_numpy(float), tr, r.kind == "market", di)
            if m is None:
                continue
            rows.append(dict(setup=r.setup, feat=r.feat, cut=r.cut, kind=r.kind, floor=f, thr=thr, **read(x, m)))
    W = pd.DataFrame(rows)
    W["held"] = (W.k1 > W.d1) & (W.k0 > W.d0)
    W.to_csv(out / "walkforward.csv", index=False, float_format="%.4g")
    g = W.groupby(["setup", "feat", "cut", "kind"]).agg(held=("held", "sum"), k1=("k1", "mean"), d1=("d1", "mean"), share=("share", "mean")).reset_index()
    g = g[g.held == 3].sort_values("k1", ascending=False)
    g.to_csv(out / "walkforward_held.csv", index=False, float_format="%.4g")
    print(g.groupby("setup").size())
    # greedy stack on the four-cut lists, chosen on 2003-14
    stacks = []
    for setup in ("C_pdh", "C_uar"):
        for f in (1, 5, 10):
            x = Ls[f"{setup}_{f}B"]
            tr = (x.era == 0).to_numpy()
            di = pd.factorize(x.date)[0]
            pool = g[g.setup == setup]
            cur = np.ones(len(x), bool)
            used = set()
            stacks.append(dict(setup=setup, floor=f, step=0, feat="four cuts", cut="", **read(x, cur)))
            for step in range(1, 6):
                best = None
                for r in pool.itertuples():
                    if r.feat in used:
                        continue
                    kd = r.kind == "market"
                    m, thr = mask_from(r.cut, x[r.feat].to_numpy(float), tr & cur, kd, di)
                    if m is None:
                        continue
                    nm = cur & m
                    if nm[tr].sum() < 0.6 * cur[tr].sum() or nm.sum() < 100:
                        continue
                    sc = x.R[nm & tr].mean()
                    if best is None or sc > best[0]:
                        best = (sc, r.feat, r.cut, thr, nm)
                if best is None or best[0] <= x.R[cur & tr].mean() + 0.02:
                    break
                cur = best[4]
                used.add(best[1])
                stacks.append(dict(setup=setup, floor=f, step=step, feat=best[1], cut=f"{best[2]} [{best[3]}]", **read(x, cur)))
    St = pd.DataFrame(stacks)
    St.to_csv(out / "stack3.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 250)
    print(St.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
