#!/usr/bin/env python3
"""narrow_net/r3_eval.py — NARROW-NET round 3: test the round-3 features (r3_features.py) on the dated lists.
Stock features: batch.py's masks and bar (lift +0.05R, both eras, 30%+ kept, dropped trades behind the same day's others, 3 of 4 floors),
on the whole list and again on what the four round-2 cuts keep (does it add on top?).
Market features (one value a day): the same-day test cannot apply (every trade that day shares the value), which is why rounds 1-2 never
passed one. Here the bar is: lift +0.05R, both eras, 30%+ kept, kept days beat dropped days with each day weighted once, 60%+ of years
ahead, 3 of 4 floors. Luck: the day-level value shuffled across days inside each era (keeps each day's trades together).
Rerun:  python3 -I scripts/narrow_net/r3_eval.py --trades /p/r3_trades.parquet --out knowledge/narrow_net/r3 --shuffles 4
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batch  # noqa: E402

FLOORS = (1, 5, 7, 10)
OLD_MKT = ["br200", "br50", "q_ext21", "q_ext50", "q_ext200", "q_rsi14", "q_ret20", "q_ret5", "list_ret20"]


def four_cuts(x: pd.DataFrame, prior_day_for_breaks=False) -> np.ndarray:
    nind = np.where((x.kind == "pdh") & prior_day_for_breaks, x.n_ind_prev, x.n_ind_day)
    return (((x.ret63 <= 27) | x.ret63.isna()) & (x.ind_top30 <= 5) & (nind <= 2) & ~((x.kind == "pdh") & (x.rsi21 > 65))).to_numpy()


def lists(D: pd.DataFrame) -> dict[str, pd.DataFrame]:
    d = D.assign(era=(D.date.dt.year >= 2015).astype(int), yr=D.date.dt.year)
    d["n_ind_day"] = d.groupby(["date", "industry", "kind"]).R.transform("size").astype(float)
    base = {"pdh": d.kind == "pdh", "uar": d.kind == "uar", "lb15ur": d.kind == "lb15ur", "lb15pdh": d.kind == "lb15pdh", "bo52": d.kind == "bo52"}
    out = {}
    for nm, m in base.items():
        for f in FLOORS:
            x = d[m & ((d.mcap_b >= f) if f > 1 else True)].reset_index(drop=True)
            out[f"D_{nm}_{f}B"] = x
            if nm in ("pdh", "uar"):
                out[f"C_{nm}_{f}B"] = x[four_cuts(x)].reset_index(drop=True)
    for x in out.values():
        cnt = x.groupby("date").R.transform("size")
        tot = x.groupby("date").R.transform("sum")
        x["sd"] = np.where(cnt >= 2, x.R - (tot - x.R) / (cnt - 1).clip(lower=1), np.nan)
    return out


def market_eval(L: str, x: pd.DataFrame, feats: list[str], shuffle_rng=None) -> list[dict]:
    R = x.R.to_numpy(float)
    era, yr = x.era.to_numpy(), x.yr.to_numpy()
    di, days = pd.factorize(x.date)
    yi, yrs = pd.factorize(yr)
    base, tot = R.mean(), R.sum()
    dayR = np.bincount(di, R, len(days)) / np.bincount(di, None, len(days))
    perm = None
    if shuffle_rng is not None:
        de = x.groupby(di).era.first().to_numpy()
        perm = np.arange(len(days))
        for z in (0, 1):
            k = np.where(de == z)[0]
            perm[k] = shuffle_rng.permutation(k)
    rows = []
    for f in feats:
        dv = x.groupby(di)[f].first().to_numpy(float)
        if perm is not None:
            dv = dv[perm]
        v = dv[di]
        for nm, m in batch.masks(f, v):
            k = m.sum()
            if k < 30 or k == len(R):
                continue
            dm = ~m
            rk, rd = R[m].mean(), R[dm].mean()
            e = [(R[m & (era == z)].mean(), R[dm & (era == z)].mean()) for z in (0, 1)]
            dk = np.zeros(len(days), bool)
            dk[di[m]] = True
            yk = np.bincount(yi[m], R[m], len(yrs)) / np.maximum(np.bincount(yi[m], None, len(yrs)), 1)
            yd = np.bincount(yi[dm], R[dm], len(yrs)) / np.maximum(np.bincount(yi[dm], None, len(yrs)), 1)
            both = (np.bincount(yi[m], None, len(yrs)) > 0) & (np.bincount(yi[dm], None, len(yrs)) > 0)
            rows.append(dict(list=L, feat=f, cut=nm, n=len(R), base=base, n_keep=int(k), share=k / len(R), R_keep=rk, R_drop=rd,
                             lift=rk - base, totR=R[m].sum() / tot if tot else np.nan, e0_keep=e[0][0], e0_drop=e[0][1],
                             e1_keep=e[1][0], e1_drop=e[1][1], dayR_keep=np.nanmean(dayR[dk]), dayR_drop=np.nanmean(dayR[~dk]),
                             days_keep=int(dk.sum()), yrs_ahead=int((yk > yd)[both].sum()), yrs=int(both.sum())))
    return rows


def mpass(B):
    return (B.lift >= 0.05) & (B.e0_keep > B.e0_drop) & (B.e1_keep > B.e1_drop) & (B.share >= 0.3) & (B.dayR_keep > B.dayR_drop) & \
        (B.yrs_ahead >= 0.6 * B.yrs)


def spass(B):
    return (B.lift >= 0.05) & (B.e0_keep > B.e0_drop) & (B.e1_keep > B.e1_drop) & (B.share >= 0.3) & (B.sd_drop < 0)


def floors_up(B, ok):
    z = B.copy()
    z["setup"] = z.list.str.replace(r"_\d+B$", "", regex=True)
    z["ok"] = ok & (z.lift > 0)
    agree = z.groupby(["setup", "feat", "cut"]).ok.sum().rename("floors_ok")
    return z.merge(agree.reset_index(), on=["setup", "feat", "cut"], how="left")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shuffles", type=int, default=4)
    a = ap.parse_args(argv)
    D = pd.read_parquet(a.trades)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    new = [c for c in D.columns if c.startswith(("tt_", "s200_", "above_low", "off_hi756", "ret252", "base_", "contract", "tight_close",
                                                    "w_tight", "s50_tests", "updn", "acc", "dist25", "pocket", "vol_ratio_prev",
                                                    "inside", "nr7", "gapups", "max_day", "min_day", "c_gt_c5", "up_share", "price_log",
                                                    "age", "dow", "month", "opex", "rs_new", "rsl_slope", "t30_days", "rk_chg5",
                                                    "m40", "dv_pct", "adr_pct", "ind_trend", "ind_ret63", "ind_br50", "ind_n", "ind_rs_rank",
                                                    "n_ind_prev", "own_trig40", "f_"))]
    mkt = [c for c in D.columns if c.startswith("m_")] + OLD_MKT
    cal = ["dow", "month", "opex_week"]
    stock = [c for c in new if c not in cal]
    mkt += cal
    Ls = lists(D)
    keepcols = ["R", "era", "yr", "sd", "date", "kind", "industry"]
    srows, mrows = [], []
    for L, x in Ls.items():
        srows += batch.evaluate(L, x[keepcols + stock])
        mrows += market_eval(L, x, mkt)
        print(L, len(x), round(x.R.mean(), 3), len(srows), len(mrows), flush=True)
    S = pd.DataFrame(srows)
    S["pass"] = spass(S)
    S = floors_up(S, S["pass"])
    S["pass_all"] = S["pass"] & (S.floors_ok >= 3)
    M = pd.DataFrame(mrows)
    M["pass"] = mpass(M)
    M = floors_up(M, M["pass"])
    M["pass_all"] = M["pass"] & (M.floors_ok >= 3)
    S.to_csv(out / "stock_cuts.csv.gz", index=False, float_format="%.4g")
    M.to_csv(out / "market_cuts.csv.gz", index=False, float_format="%.4g")
    # luck: market (day shuffle) and stock (R shuffle within era) on the $5B break and undercut lists
    luck = []
    rng = np.random.default_rng(11)
    for L in ("D_pdh_5B", "D_uar_5B", "C_pdh_5B", "C_uar_5B"):
        x = Ls[L]
        real_m = int(mpass(pd.DataFrame(market_eval(L, x, mkt))).sum())
        real_s = int(spass(pd.DataFrame(batch.evaluate(L, x[keepcols + stock]))).sum())
        sm, ss = [], []
        for s in range(a.shuffles):
            sm.append(int(mpass(pd.DataFrame(market_eval(L, x, mkt, rng))).sum()))
            y = x[keepcols + stock].copy()
            for z in (0, 1):
                k = (y.era == z).to_numpy()
                y.loc[k, "R"] = rng.permutation(y.loc[k, "R"].to_numpy())
            cnt = y.groupby("date").R.transform("size")
            tot = y.groupby("date").R.transform("sum")
            y["sd"] = np.where(cnt >= 2, y.R - (tot - y.R) / (cnt - 1).clip(lower=1), np.nan)
            ss.append(int(spass(pd.DataFrame(batch.evaluate(L, y))).sum()))
        luck.append(dict(list=L, market_real=real_m, market_luck=sm, stock_real=real_s, stock_luck=ss))
        print(luck[-1], flush=True)
    summ = dict(lists=len(Ls), stock_features=len(stock), market_features=len(mkt), stock_cuts=len(S), market_cuts=len(M),
                stock_pass=int(S.pass_all.sum()), market_pass=int(M.pass_all.sum()), luck=luck)
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=int))
    print(json.dumps(summ, default=int)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
