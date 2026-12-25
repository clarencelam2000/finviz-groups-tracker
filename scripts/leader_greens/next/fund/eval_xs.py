"""Walk-forward regression on forward excess return (126 sessions vs QQQ), price-only vs price + fundamentals. OURS.

Why: the classification tests target 2x leaders (a tail label that volatility drives); fundamentals may instead move
the average excess return. Target = per-date percentile rank of y_xs_qqq126 (robust to outliers). LightGBM regressor,
walk-forward by year 2020-2026, train capped at 30k rows (same rows for both sets), purge 200 calendar days.
Metrics: per-date IC (Spearman) of the score with the raw excess return, top-decile vs bottom-decile mean excess,
E1 R (owner stop, 50SMA exit) for the per-date top decile vs the rest.

Rerun:
    python3 -I scripts/leader_greens/next/fund/eval_xs.py opt2|top
Output: fund/<sample>/xs_wf.csv
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/eval_xs.py ...`; data is
read from and written to $LG_ROOT/next/fund/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch files
under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order and
inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import sys
import numpy as np
import pandas as pd

sys.argv.append("--sample=top" if sys.argv[1] == "top" else "--sample=opt2")
sys.path.insert(0, str(_HERE))
import eval_opt2 as ev  # noqa
import fundlib as fl  # noqa


def main():
    import lightgbm as lgb
    e, pf = ev.load()
    fd = [c for c in fl.FD if c in e.columns]
    fe = [c for c in fl.FE if c in e.columns]
    e["yr"] = e.groupby("date").y_xs_qqq126.rank(pct=True)
    sets = {"price": pf, "price+fund+react": pf + fd + fe}
    rng = np.random.default_rng(11)
    preds = {k: np.full(len(e), np.nan) for k in sets}
    for Y in range(2020, 2027):
        start = pd.Timestamp(f"{Y}-01-01")
        tr = np.flatnonzero(((e.date < start - pd.Timedelta(days=200)) & e.yr.notna()).to_numpy())
        if len(tr) > 30000:
            tr = np.sort(rng.choice(tr, 30000, replace=False))
        te = ((e.year == Y) & e.y_xs_qqq126.notna()).to_numpy()
        if te.sum() == 0:
            continue
        for k, feats in sets.items():
            m = lgb.LGBMRegressor(n_jobs=2, n_estimators=250, learning_rate=0.03, num_leaves=15, min_child_samples=100,
                                  subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1)
            m.fit(e.iloc[tr][feats], e.yr.iloc[tr])
            preds[k][te] = m.predict(e.loc[te, feats])
        print(Y, flush=True)
    first = e[ev.MAINR].notna() & e.E1_bar.notna() & ~e.duplicated(["ticker", "E1_bar"])
    rows = []
    for k, p in preds.items():
        p = pd.Series(p, index=e.index)
        m = p.notna()
        ic, t, nd = fl.ic_by_date(e.date[m], p[m], e.y_xs_qqq126[m])
        pr = p.where(m).groupby(e.date).rank(pct=True)
        r = dict(set=k, n=int(m.sum()), ic=ic, ic_t=t, dates=nd,
                 xs_top10=e.loc[pr > 0.9, "y_xs_qqq126"].mean(), xs_bot10=e.loc[pr <= 0.1, "y_xs_qqq126"].mean(),
                 xs_top10_med=e.loc[pr > 0.9, "y_xs_qqq126"].median(), xs_bot10_med=e.loc[pr <= 0.1, "y_xs_qqq126"].median())
        for nm, msk in (("top10", pr > 0.9), ("rest", pr <= 0.9), ("bot10", pr <= 0.1)):
            rr = e.loc[msk & first, ev.MAINR]
            r[f"E1_{nm}_n"], r[f"E1_{nm}_mean"], r[f"E1_{nm}_win"] = len(rr), rr.mean(), (rr > 0).mean()
        for h, hm in (("17-21", e.year <= 2021), ("22-26", e.year >= 2022)):
            ic_h, t_h, _ = fl.ic_by_date(e.date[m & hm], p[m & hm], e.y_xs_qqq126[m & hm])
            r[f"ic_{h}"], r[f"ic_t_{h}"] = ic_h, t_h
            r[f"E1_top10_{h}"] = e.loc[(pr > 0.9) & first & hm, ev.MAINR].mean()
        for y_ in range(2020, 2027):
            icy, _, _ = fl.ic_by_date(e.date[m & (e.year == y_)], p[m & (e.year == y_)], e.y_xs_qqq126[m & (e.year == y_)])
            r[f"ic_{y_}"] = icy
        rows.append(r)
    # IC of the difference: does the fundamentals model's extra ranking add? (ic of p_full - p_price)
    d = pd.Series(preds["price+fund+react"] - preds["price"], index=e.index)
    ic, t, nd = fl.ic_by_date(e.date[d.notna()], d[d.notna()], e.y_xs_qqq126[d.notna()])
    rows.append(dict(set="difference (full - price)", ic=ic, ic_t=t, dates=nd))
    out = pd.DataFrame(rows)
    out.to_csv(f"{ev.OUT}/xs_wf.csv", index=False)
    pd.set_option("display.width", 250)
    print(out.round(4).T.to_string())


if __name__ == "__main__":
    main()
