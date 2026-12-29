#!/usr/bin/env python3
"""narrow_net/evaluate.py — named cuts, walk-forward cut search, ranking a day's triggers, and an account read (NARROW-NET, 2026-12-29).

Research only. Input: build_features.py's table. Every R is the frozen R of its own study (no trade is re-simulated), plain means,
winners never capped (rule 7). Every threshold below is ours unless the docstring of CUTS says "owner".
  cuts      named cuts (CUTS): kept vs dropped vs the whole list; EV notes; halves; years where kept beat dropped; same-day gap.
  wf        every feature, both sides, threshold picked on 2018-21 only (best kept R keeping >= 60% of trades), read on 2022-26.
  rank      days with 3+ triggers on a list: take the top K by a feature (K = 1, 2, 3) against all of that day's triggers.
  account   lab_uar only (it carries hold times): 10 slots at 0.5% risk, compounding, triggers filled in rank order; random order = 50 shuffles.
Rerun:  python3 -I scripts/narrow_net/evaluate.py --trades /path/nn_trades.parquet --out knowledge/narrow_net
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

# (name, lists, keep-mask) — owner = his rule as he wrote it; the bands and windows are ours
CUTS = [
    ("owner: above a rising 9EMA above a rising 21EMA", "all", lambda d: d.stack1 == 1),
    ("21EMA distance 0-2 ATR (owner's bands; sweet spot ours)", "und", lambda d: d.ext_e21.between(0, 2, inclusive="left")),
    ("21EMA distance under 3 ATR", "pdh", lambda d: d.ext_e21 < 3),
    ("above the 21EMA", "all", lambda d: d.ext_e21 >= 0),
    ("9EMA distance under 1 ATR", "all", lambda d: d.ext_e9 < 1),
    ("50-day distance 2 ATR or more", "all", lambda d: d.ext_s50 >= 2),
    ("5-session move under 2 ATR (owner: ATR move in X sessions)", "all", lambda d: d.atrmv5 < 2),
    ("10-session move under 3 ATR", "all", lambda d: d.atrmv10 < 3),
    ("RSI(14) under 70 (owner: RSI)", "all", lambda d: d.rsi14 < 70),
    ("RSI(2) under 90", "all", lambda d: d.rsi2 < 90),
    ("RSI(21) 55 or more", "all", lambda d: d.rsi21 >= 55),
    ("under 4 up closes in a row", "all", lambda d: d.upstreak < 4),
    ("owner: no entry 0-2 sessions before earnings", "all", lambda d: ~(d.to_earn < 3)),
    ("no entry 0-10 sessions before earnings", "all", lambda d: ~(d.to_earn < 11)),
    ("fresh quarter: 41+ sessions to the next report", "all", lambda d: d.to_earn >= 41),
    ("$100M+ a day (20-session)", "all", lambda d: d.dvol20 >= 100),
]
LISTS = ("t30_pdh", "t30_und", "lab_uar")
RANK_FEATS = {"ret20": 1, "rsi21": 1, "rsi14": 1, "e9_e21": 1, "ext_s50": 1, "dvol20": 1, "atr_pct": 1, "to_earn": 1, "atrmv5": -1,
              "ext_e9": -1, "off_hi20": -1, "since_earn": -1, "e21_slope5": 1, "sweet21": -1, "rk1": -1, "pts": 1, "c60": 1, "place": -1,
              "stop_atr": -1, "lab_stp": 1}


def evn(r: pd.Series) -> dict:
    r = r.dropna()
    w, l = r[r > 0], r[r <= 0]
    return dict(n=len(r), R=r.mean(), win=(r > 0).mean() * 100 if len(r) else np.nan, avg_w=w.mean(), avg_l=l.mean(),
                big10=(r >= 10).mean() * 100 if len(r) else np.nan, med=r.median(), mn=r.min(), mx=r.max())


def same_day(d: pd.DataFrame) -> pd.Series:
    g = d.groupby("date").R
    cnt, tot = g.transform("size"), g.transform("sum")
    return pd.Series(np.where(cnt >= 2, d.R - (tot - d.R) / (cnt - 1).clip(lower=1), np.nan), index=d.index)


def cut_table(T: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for L in LISTS:
        d = T[T.list == L].copy()
        d["sd"] = same_day(d)
        base = d.R.mean()
        kind = "pdh" if L == "t30_pdh" else "und"
        for nm, where, f in CUTS:
            if where not in ("all", kind):
                continue
            m = f(d).fillna(True).astype(bool)
            k, x = d[m], d[~m]
            by = pd.DataFrame({"k": k.groupby("yr").R.mean(), "x": x.groupby("yr").R.mean()})
            dd = lambda s: s.R.cumsum().pipe(lambda c: (c - c.cummax()).min())  # worst run of R in date order
            rows.append(dict(list=L, cut=nm, base=base, n_keep=len(k), share_keep=len(k) / len(d), **{f"keep_{a}": b for a, b in evn(k.R).items() if a != "n"},
                             n_drop=len(x), R_drop=x.R.mean(), drop_avg_l=x[x.R <= 0].R.mean(), lift=k.R.mean() - base,
                             h1_keep=k[k.yr <= 2021].R.mean(), h1_drop=x[x.yr <= 2021].R.mean(), h2_keep=k[k.yr >= 2022].R.mean(),
                             h2_drop=x[x.yr >= 2022].R.mean(), yrs_ahead=int((by.k > by.x).sum()), yrs=int(by.notna().all(axis=1).sum()),
                             sd_keep=k.sd.mean(), sd_drop=x.sd.mean(), totR_kept=k.R.sum() / d.R.sum(),
                             runR_keep=dd(k.sort_values("date")), runR_all=dd(d.sort_values("date")),
                             alt_keep=k.alt.mean(), alt_drop=x.alt.mean()))
    return pd.DataFrame(rows)


def walk_forward(T: pd.DataFrame, feats: list[str]) -> pd.DataFrame:
    rows = []
    for L in LISTS:
        d = T[T.list == L]
        a, b = d[d.yr <= 2021], d[d.yr >= 2022]
        for f in feats:
            if f not in d or d[f].nunique() < 5:
                continue
            best = None
            for t in np.nanquantile(a[f], np.arange(0.05, 1.0, 0.05)):
                for side in ("le", "ge"):
                    m = (a[f] <= t) if side == "le" else (a[f] >= t)
                    m = m | a[f].isna()
                    if m.mean() < 0.6:
                        continue
                    if best is None or a[m].R.mean() > best[0]:
                        best = (a[m].R.mean(), t, side)
            if best is None:
                continue
            _, t, side = best
            mb = ((b[f] <= t) if side == "le" else (b[f] >= t)) | b[f].isna()
            ma = ((a[f] <= t) if side == "le" else (a[f] >= t)) | a[f].isna()
            rows.append(dict(list=L, feat=f, keep=f"{side} {t:.3g}", is_keep=a[ma].R.mean(), is_drop=a[~ma].R.mean(), is_base=a.R.mean(),
                             oos_keep=b[mb].R.mean(), oos_drop=b[~mb].R.mean(), oos_base=b.R.mean(), oos_share=mb.mean(),
                             oos_lift=b[mb].R.mean() - b.R.mean()))
    return pd.DataFrame(rows).sort_values("oos_lift", ascending=False)


def rank_days(T: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for L in LISTS:
        d = T[T.list == L].copy()
        d["sweet21"] = (d.ext_e21 - 1.5).abs()
        cnt = d.groupby("date").R.transform("size")
        d = d[cnt >= 3]
        for f, sgn in RANK_FEATS.items():
            if f not in d or d[f].notna().mean() < 0.9:
                continue
            x = d.assign(s=sgn * d[f].astype(float)).dropna(subset=["s"])
            x["rk"] = x.groupby("date").s.rank(ascending=False, method="first")
            x["n_day"] = x.groupby("date").s.transform("size")
            ic = x.groupby("date").apply(lambda g: g.s.rank().corr(g.R.rank()) if len(g) >= 3 else np.nan, include_groups=False)
            r = dict(list=L, feat=f, sign=sgn, days=x.date.nunique(), all_R=x.R.mean(), ic=ic.mean(),
                     ic_h1=ic[ic.index.year <= 2021].mean(), ic_h2=ic[ic.index.year >= 2022].mean())
            for K in (1, 2, 3):
                top, bot = x[x.rk <= K], x[x.rk > x.n_day - K]
                r[f"top{K}"] = top.R.mean()
                r[f"bot{K}"] = bot.R.mean()
            r["top1_h1"] = x[(x.rk <= 1) & (x.yr <= 2021)].R.mean()
            r["top1_h2"] = x[(x.rk <= 1) & (x.yr >= 2022)].R.mean()
            r["all_h1"], r["all_h2"] = x[x.yr <= 2021].R.mean(), x[x.yr >= 2022].R.mean()
            rows.append(r)
    return pd.DataFrame(rows)


def account(d: pd.DataFrame, order: pd.Series | None, slots=10, risk=0.005, cap=0.20, seed=None) -> dict:
    """Close-bought trades, exits after `hold` sessions (frozen). Fill each day's triggers in `order` (high first) while slots last.
    Size: 0.5% of equity at risk to the stop (lab `stp`, % under the entry), position at most `cap` of equity (ours, 20%): a gap
    through a tight stop then costs what the capped position loses, not R x 0.5%."""
    d = d.assign(o=order if order is not None else np.random.default_rng(seed).random(len(d)))
    eq, open_, curve = 1.0, [], []
    by = {k: g.sort_values("o", ascending=False) for k, g in d.groupby("j_day")}
    taken = 0
    for t in range(int(d.j_day.min()), int((d.j_day + d.hold).max()) + 1):
        keep = []
        for ex, r, stake in open_:
            if ex <= t:
                eq += stake * r
            else:
                keep.append((ex, r, stake))
        open_ = keep
        if t in by:
            for _, row in by[t].iterrows():
                if len(open_) >= slots:
                    break
                stp = max(float(row.lab_stp), 0.05) / 100
                frac = min(risk / stp, cap)
                open_.append((t + row.hold, row.R * stp, eq * frac))
                taken += 1
        curve.append(eq)
    c = pd.Series(curve)
    yrs = len(c) / 252
    return dict(cagr=(c.iloc[-1] ** (1 / yrs) - 1) * 100, maxdd=((c / c.cummax()) - 1).min() * 100, trades=taken)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shuffles", type=int, default=50)
    ap.add_argument("--only-account", action="store_true")
    a = ap.parse_args(argv)
    T = pd.read_parquet(a.trades)
    T["yr"] = T.date.dt.year
    T["alt"] = np.where(T.list == "lab_uar", T.r21, T.r50)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if not a.only_account:
        run_tables(T, out)
    run_account(T, out, a.shuffles)
    return 0


def run_tables(T: pd.DataFrame, out: Path) -> None:
    C = cut_table(T)
    C.to_csv(out / "cuts.csv", index=False, float_format="%.4g")
    feats = [c for c in T.columns if c not in {"date", "sym", "kind", "lag", "R", "r50", "r21", "hold", "hold21", "why", "list", "j_entry",
                                               "yr", "alt", "has_earn", "sd", "ten", "drug", "sign", "u9"} and T[c].dtype.kind in "fi"]
    W = walk_forward(T, feats)
    W.to_csv(out / "walk_forward.csv", index=False, float_format="%.4g")
    Rk = rank_days(T)
    Rk.to_csv(out / "rank_days.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 260)
    print(C[["list", "cut", "base", "n_keep", "share_keep", "keep_R", "R_drop", "lift", "h1_keep", "h1_drop", "h2_keep", "h2_drop", "yrs_ahead",
             "yrs", "sd_keep", "sd_drop", "totR_kept", "keep_avg_l", "drop_avg_l", "alt_keep", "alt_drop"]].round(2).to_string(index=False))
    print(W.head(25).round(2).to_string(index=False))
    print(Rk[["list", "feat", "days", "all_R", "ic", "ic_h1", "ic_h2", "top1", "top2", "top3", "bot1", "top1_h1", "top1_h2", "all_h1", "all_h2"]].round(2).to_string(index=False))


def run_account(T: pd.DataFrame, out: Path, shuffles: int) -> None:
    # account on lab_uar: one session index per date
    d = T[T.list == "lab_uar"].copy()
    cal = {x: i for i, x in enumerate(np.sort(d.date.unique()))}
    d["j_day"] = d.date.map(cal)
    d["sweet21"] = -(d.ext_e21 - 1.5).abs()
    acc = []
    rnd = pd.DataFrame([account(d, None, seed=s) for s in range(shuffles)])
    acc.append(dict(order="random (mean of shuffles)", **rnd.mean().to_dict(), p10_cagr=rnd.cagr.quantile(.1), p90_cagr=rnd.cagr.quantile(.9)))
    for nm, o in (("RS rank (rk1, best first)", -d.rk1), ("6 checks (pts)", d.pts + d.tb / 10), ("21EMA distance nearest 1.5 ATR", d.sweet21),
                  ("RSI(21)", d.rsi21), ("20-session % move", d.ret20), ("9EMA-21EMA spread", d.e9_e21), ("$ volume", d.dvol20),
                  ("5-session ATR move, smallest first", -d.atrmv5), ("sessions to earnings", d.to_earn.fillna(60))):
        acc.append(dict(order=nm, **account(d, o)))
    A = pd.DataFrame(acc)
    A.to_csv(out / "account.csv", index=False, float_format="%.4g")
    print(A.round(2).to_string(index=False))


if __name__ == "__main__":
    raise SystemExit(main())
