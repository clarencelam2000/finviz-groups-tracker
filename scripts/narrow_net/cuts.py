#!/usr/bin/env python3
"""narrow_net/cuts.py — one cut at a time on the frozen lists (NARROW-NET, 2026-12-29). Research only.

For every feature built by build_features.py, on each frozen list, with every other rule and every R held as its study left it:
  bands    fixed bands where the unit is natural (ATRs: 1-ATR and 2-ATR steps; RSI: 10 points; earnings: sessions) and
           fifths of the list for everything; per band n, mean R (plain mean, winners never capped, rule 7), median, win %,
           avg win, avg loss, 10R+ share, sum R, 2018-21 / 2022-26 means, years with a positive mean.
  same-day the band's R minus the mean R of the same list's other trades that day (days with 2+ trades): does the feature
           sort tonight's triggers, or only the market?
  sweep    keep-above and keep-below at each tenth of the feature: kept n, kept R, removed R, share of the list's total R kept.
Rerun:  python3 -I scripts/narrow_net/cuts.py --trades /path/nn_trades.parquet --out knowledge/narrow_net
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

LISTS = {"t30_pdh": "R", "t30_und": "R", "lab_uar": "R"}
ALT = {"t30_pdh": "r50", "t30_und": "r50", "lab_uar": "r21"}
ATR_FEATS = ["ext_e9", "ext_e21", "ext_s50", "ext_s200", "e9_e21", "e21_s50", "atrmv3", "atrmv5", "atrmv7", "atrmv10", "atrmv20",
             "e9_slope5", "e21_slope5", "range_atr"]
RSI_FEATS = [f"rsi{n}" for n in (2, 3, 5, 7, 9, 14, 21)]
OTHER = ["ret3", "ret5", "ret7", "ret10", "ret20", "ret7_lo", "upstreak", "up_of10", "off_hi20", "off_hi252", "vol_ratio",
         "dvol20", "atr_pct", "clv", "to_earn", "since_earn"]
FLAGS = ["stack1", "stack5", "e9_up1", "e9_up5", "e21_up1", "e21_up5"]


def ev(r: pd.Series, yr: pd.Series) -> dict:
    """PURE. The EV notes for one set of trades."""
    r = r.dropna()
    if not len(r):
        return dict(n=0)
    w, l = r[r > 0], r[r <= 0]
    by = r.groupby(yr.loc[r.index]).mean()
    return dict(n=len(r), R=r.mean(), med=r.median(), win=(r > 0).mean() * 100, avg_w=w.mean() if len(w) else np.nan,
                avg_l=l.mean() if len(l) else np.nan, big10=(r >= 10).mean() * 100, sumR=r.sum(),
                h1=r[yr.loc[r.index] <= 2021].mean(), h2=r[yr.loc[r.index] >= 2022].mean(),
                yrs_pos=int((by > 0).sum()), yrs=len(by), mn=r.min(), mx=r.max())


def bands_for(f: str, x: pd.Series) -> list[tuple[str, pd.Series]]:
    out = []
    if f in ATR_FEATS:
        for step in (1, 2):
            e = [-np.inf] + list(np.arange(-2, 8 + step, step)) + [np.inf]
            c = pd.cut(x, e, right=False)
            out.append((f"{step}atr", c.astype(str).where(x.notna())))
    if f in RSI_FEATS:
        c = pd.cut(x, [0, 30, 40, 50, 60, 70, 80, 90, 101], right=False)
        out.append(("10pt", c.astype(str).where(x.notna())))
    if f == "to_earn":
        c = pd.cut(x, [0, 1, 3, 6, 11, 21, 41, 400], right=False)
        out.append(("sess", c.astype(str).where(x.notna())))
    if f == "since_earn":
        c = pd.cut(x, [0, 1, 3, 6, 11, 21, 41, 400], right=False)
        out.append(("sess", c.astype(str).where(x.notna())))
    if f in ("upstreak",):
        out.append(("count", x.clip(upper=6).where(x.notna()).astype("Int64").astype(str).where(x.notna())))
    if f in FLAGS:
        out.append(("flag", x.astype("Int64").astype(str).where(x.notna())))
    if f not in FLAGS:
        q = pd.qcut(x.rank(method="first"), 5, labels=[f"Q{i}" for i in range(1, 6)])
        out.append(("fifths", q.astype(str).where(x.notna())))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    T = pd.read_parquet(a.trades)
    T["yr"] = T.date.dt.year
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, sweep = [], []
    feats = ATR_FEATS + RSI_FEATS + OTHER + FLAGS
    for L, rc in LISTS.items():
        D = T[T.list == L].copy()
        # same-day: R minus the mean of the day's other trades on this list
        g = D.groupby("date")[rc]
        cnt, tot = g.transform("size"), g.transform("sum")
        D["sd"] = np.where(cnt >= 2, D[rc] - (tot - D[rc]) / (cnt - 1).clip(lower=1), np.nan)
        base = ev(D[rc], D.yr)
        rows.append(dict(list=L, feat="ALL", kind="base", band="all", **base, sd=np.nan, alt=D[ALT[L]].mean()))
        for f in feats:
            if f not in D:
                continue
            x = D[f].astype(float)
            for kind, b in bands_for(f, x):
                for lab, idx in D.groupby(b).groups.items():
                    s = D.loc[idx]
                    lo, hi = x.loc[idx].min(), x.loc[idx].max()
                    rows.append(dict(list=L, feat=f, kind=kind, band=lab, lo=lo, hi=hi, **ev(s[rc], s.yr),
                                     sd=s.sd.mean(), alt=s[ALT[L]].mean()))
            if f in FLAGS:
                continue
            qs = np.nanquantile(x, np.arange(0.1, 1.0, 0.1))
            tot_r = D[rc].sum()
            for t in qs:
                for side, m in (("keep_le", x <= t), ("keep_ge", x >= t)):
                    k, r_ = D[m & x.notna()], D[~m & x.notna()]
                    sweep.append(dict(list=L, feat=f, side=side, thr=t, n_keep=len(k), R_keep=k[rc].mean(),
                                      n_drop=len(r_), R_drop=r_[rc].mean(), share_R_kept=k[rc].sum() / tot_r,
                                      h1_keep=k[k.yr <= 2021][rc].mean(), h2_keep=k[k.yr >= 2022][rc].mean(),
                                      h1_drop=r_[r_.yr <= 2021][rc].mean(), h2_drop=r_[r_.yr >= 2022][rc].mean(),
                                      sd_keep=k.sd.mean(), sd_drop=r_.sd.mean()))
    B = pd.DataFrame(rows)
    S = pd.DataFrame(sweep)
    B.to_csv(out / "bands.csv", index=False, float_format="%.4g")
    S.to_csv(out / "sweeps.csv", index=False, float_format="%.4g")
    # summary: fifths per feature per list
    F = B[B.kind == "fifths"].pivot_table(index=["list", "feat"], columns="band", values="R")
    SD = B[B.kind == "fifths"].pivot_table(index=["list", "feat"], columns="band", values="sd")
    H1 = B[B.kind == "fifths"].pivot_table(index=["list", "feat"], columns="band", values="h1")
    H2 = B[B.kind == "fifths"].pivot_table(index=["list", "feat"], columns="band", values="h2")
    summ = F.copy()
    summ["Q5_Q1"] = F["Q5"] - F["Q1"]
    summ["rho"] = F[[f"Q{i}" for i in range(1, 6)]].apply(lambda r: pd.Series(r.values).rank().corr(pd.Series(range(5)).astype(float)), axis=1)
    summ["sd_Q5_Q1"] = SD["Q5"] - SD["Q1"]
    summ["h1_gap"] = H1["Q5"] - H1["Q1"]
    summ["h2_gap"] = H2["Q5"] - H2["Q1"]
    summ.round(2).to_csv(out / "fifths_summary.csv")
    print(B[B.kind == "base"][["list", "n", "R", "med", "win", "avg_w", "avg_l", "big10", "h1", "h2", "yrs_pos", "alt"]].round(2).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
