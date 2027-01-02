#!/usr/bin/env python3
"""narrow_net/account2.py — NARROW-NET round 2: which of a day's Top 30 triggers to take, on stocks as they were (2003-26), in an account
at his 0.5% risk. Research only; every rule ours.

Triggers: the dated Top 30 prior-day-high breaks and undercuts (dated_lists.py), both entry types together, as the app's Focus list
would show them. Exits frozen (first close under the 50-day, stop live, 120 sessions).
Selection rules compared (all fixed before reading 2015-26; thresholds from combos.py's 2003-14 pool or round-1 doc):
  all           every trigger, random order (mean of shuffles)
  cuts          drop: 3-month move over 27%, 6+ industry peers on the Top 30, 3+ same-industry triggers that day, RSI(21) over 65 on breaks
  ml            LightGBM, retrained each January on every earlier year (expanding), predicts R (clipped to -2..20 for training only;
                every result is the plain R); take the day's best-scored triggers first
  cuts+ml       the cuts, then ml order
  one per industry per day; at most 3 new trades a day — portfolio cuts on top of each
Account: 10 slots, 0.5% of equity at risk to the stop, position at most 20% of equity, compounding; exits after the frozen hold.
Rerun:  python3 -I scripts/narrow_net/account2.py --dated /p/dated_trades.parquet --out knowledge/narrow_net/r2
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

FEATS_SKIP = {"kind", "j", "c", "fill", "stop", "intraday", "lvl", "R", "r21", "hold", "why", "date", "sym", "industry", "yr", "era", "sd", "score", "o"}


def prep(D: pd.DataFrame) -> pd.DataFrame:
    x = D[D.kind.isin(["pdh", "uar"])].copy()
    x["yr"] = x.date.dt.year
    x["is_pdh"] = (x.kind == "pdh").astype(float)
    g = x.groupby("date")
    x["n_day"] = g.R.transform("size").astype(float)
    x["n_ind_day"] = x.groupby(["date", "industry"]).R.transform("size").astype(float)
    # one trade per stock-day (a break and an undercut the same day: keep the undercut, bought at the close)
    x = x.sort_values(["date", "sym", "is_pdh"]).drop_duplicates(["date", "sym"]).reset_index(drop=True)
    return x


def cuts(x: pd.DataFrame) -> np.ndarray:
    return ((x.ret63 <= 27) | x.ret63.isna()).to_numpy() & (x.ind_top30 <= 5).to_numpy() & (x.n_ind_day <= 2).to_numpy() & \
        ~((x.is_pdh == 1) & (x.rsi21 > 65)).to_numpy()


def ml_scores(x: pd.DataFrame) -> np.ndarray:
    import lightgbm as lgb
    feats = [c for c in x.columns if c not in FEATS_SKIP and x[c].dtype.kind in "fib"]
    s = np.full(len(x), np.nan)
    for Y in range(2008, 2027):
        tr, te = (x.yr < Y).to_numpy(), (x.yr == Y).to_numpy()
        if te.sum() == 0:
            continue
        m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=31, min_child_samples=200, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.7, verbose=-1, random_state=1)
        m.fit(x.loc[tr, feats], x.loc[tr, "R"].clip(-2, 20))
        s[te] = m.predict(x.loc[te, feats])
    return s


def account(x: pd.DataFrame, order: np.ndarray, take: np.ndarray, slots=10, risk=0.005, cap=0.20, per_ind=False, per_day=None, seed=None, days=None):
    """days: the full trading calendar for the span (round 4 fix, 2026-12-30). Without it the clock runs on days that had a trigger,
    which skips 0.3-5% of sessions, mostly sharp down days, and overstates the yearly return a little."""
    o = order if order is not None else np.random.default_rng(seed).random(len(x))
    d = x.assign(o=o)[take]
    span = np.sort(x.date.unique()) if days is None else np.asarray(days)
    cal = {t: i for i, t in enumerate(span)}
    d = d.assign(t=d.date.map(cal))
    by = {k: g.sort_values("o", ascending=False) for k, g in d.groupby("t")}
    eq, opn, curve, taken, rs = 1.0, [], [], 0, []
    T = len(cal)
    for t in range(T + 130):
        still = []
        for ex, r, stake in opn:
            if ex <= t:
                eq += stake * r
            else:
                still.append((ex, r, stake))
        opn = still
        if t in by:
            inds, new = set(), 0
            for row in by[t].itertuples():
                if len(opn) >= slots or (per_day and new >= per_day):
                    break
                if per_ind and row.industry in inds:
                    continue
                stp = max(row.stop_pct, 0.05) / 100
                frac = min(risk / stp, cap)
                opn.append((t + max(int(row.hold), 1), row.R * stp, eq * frac))
                inds.add(row.industry)
                new += 1
                taken += 1
                rs.append(row.R)
        if t < T:
            curve.append(eq)
    c = pd.Series(curve)
    yrs = len(c) / 252
    return dict(cagr=(c.iloc[-1] ** (1 / yrs) - 1) * 100, maxdd=(c / c.cummax() - 1).min() * 100, trades=taken, R_taken=float(np.mean(rs)) if rs else np.nan)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dated", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shuffles", type=int, default=10)
    a = ap.parse_args(argv)
    x = prep(pd.read_parquet(a.dated))
    x["score"] = ml_scores(x)
    x.to_parquet(Path(a.out) / "account_trades.parquet", index=False)
    rows, ranks = [], []
    for floor in (1, 5, 10):
        for era, lo, hi in (("2008-14", 2008, 2014), ("2015-26", 2015, 2026)):
            y = x[(x.yr >= lo) & (x.yr <= hi) & ((x.mcap_b >= floor) if floor > 1 else True)].reset_index(drop=True)
            c = cuts(y)
            # per-trade read of the ml order within the day
            y["rk"] = y.groupby("date").score.rank(ascending=False, method="first")
            y["nd"] = y.groupby("date").score.transform("size")
            big = y.nd >= 3
            ranks.append(dict(floor=floor, era=era, all=y.R.mean(), top1=y[big & (y.rk <= 1)].R.mean(), top3=y[big & (y.rk <= 3)].R.mean(),
                              bottom1=y[big & (y.rk == y.nd)].R.mean(), cuts_keep=y[c].R.mean(), cuts_drop=y[~c].R.mean(),
                              cuts_share=c.mean(), n=len(y)))
            allm = np.ones(len(y), bool)
            for nm, order, take, kw in (("all, random", None, allm, {}), ("cuts, random", None, c, {}), ("all, ml order", y.score.to_numpy(), allm, {}),
                                        ("cuts, ml order", y.score.to_numpy(), c, {}),
                                        ("cuts, ml order, 1 per industry a day", y.score.to_numpy(), c, dict(per_ind=True)),
                                        ("cuts, ml order, at most 3 new a day", y.score.to_numpy(), c, dict(per_day=3))):
                if order is None:
                    r = pd.DataFrame([account(y, None, take, seed=s, **kw) for s in range(a.shuffles)]).mean().to_dict()
                else:
                    r = account(y, order, take, **kw)
                rows.append(dict(floor=floor, era=era, rule=nm, **r))
            print(floor, era, flush=True)
    A, Rk = pd.DataFrame(rows), pd.DataFrame(ranks)
    A.to_csv(Path(a.out) / "account2.csv", index=False, float_format="%.4g")
    Rk.to_csv(Path(a.out) / "rank2.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 250)
    print(Rk.round(2).to_string(index=False))
    print(A.round(1).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
