#!/usr/bin/env python3
"""narrow_net/r4_eval.py — NARROW-NET round 4: the round-4 features (r4_features.py) through round 3's bars, plus two bias checks.
1) single cuts: stock reads by round 2's bar, market reads by round 3's day bar, 3 of 4 floors; luck by shuffles on the $5B lists;
2) today's names beside stocks as they were: every key rule read on all trades and on names still trading at the panel's end;
3) earnings data coverage: how trades with earnings rows differ from those without, and each earnings cut on all vs survivors.
Rerun:  python3 -I scripts/narrow_net/r4_eval.py --trades /p/r4_trades.parquet --out knowledge/narrow_net/r4 --shuffles 4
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
from r3_eval import floors_up, four_cuts, lists, market_eval, mpass, spass  # noqa: E402

STOCK4 = ["listed_age", "since_biggap", "biggap_n126", "bigdn_n126", "biggap_size", "biggap_held", "dn_capture63", "up_capture63",
          "off_hi_at_qlow", "ret_since_qlow", "first_hi_after_qlow", "pivot_vs_20hi", "atr_contract50", "week_clv", "up_weeks4",
          "uc_depth", "uc_reclaim", "own_prevR", "sec_br50", "sec_rs_rank"]
MKT4 = ["m_sessions_since_qlow_d", "m_t30_new5", "m_t30_hhi", "m_t30_up_on_qdn10", "m_nh_pct10", "m_nl_pct10", "m_nhnl20", "m_nhnl5",
        "m_nhnl10_pct756", "m_nhnl10_chg10", "m_nhnl10_5B"]
ZONE = (0.32, 10.45)


def key_rules(x: pd.DataFrame) -> dict[str, np.ndarray]:
    c4 = four_cuts(x, prior_day_for_breaks=True)
    grp = ((x.ind_rs_rank <= 1) & (x.ind_br50.isna() | (x.ind_br50 >= 63))).to_numpy()
    zone = ((x.m_nhnl10 >= ZONE[0]) & (x.m_nhnl10 <= ZONE[1])).to_numpy()
    return {"four cuts": c4, "market zone": zone, "#1 + healthy group": grp, "four + #1 + group": c4 & grp,
            "four + #1 + group + zone": c4 & grp & zone}


def summ(x, m):
    R, e = x.R.to_numpy(), x.era.to_numpy()
    return dict(n=int(m.sum()), share=m.mean(), keep=R[m].mean(), drop=R[~m].mean(), k0=R[m & (e == 0)].mean(), k1=R[m & (e == 1)].mean())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shuffles", type=int, default=4)
    a = ap.parse_args(argv)
    D = pd.read_parquet(a.trades)
    D["m_sessions_since_qlow_d"] = D["sessions_since_qlow"]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    Ls = lists(D)
    keep = ["R", "era", "yr", "sd", "date", "kind", "industry"]
    srows, mrows = [], []
    for L, x in Ls.items():
        srows += batch.evaluate(L, x[keep + STOCK4])
        mrows += market_eval(L, x, MKT4)
        print(L, len(x), len(srows), len(mrows), flush=True)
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
    # luck
    luck = []
    rng = np.random.default_rng(21)
    for L in ("D_pdh_5B", "D_uar_5B", "C_pdh_5B", "C_uar_5B"):
        x = Ls[L]
        real_m = int(mpass(pd.DataFrame(market_eval(L, x, MKT4))).sum())
        real_s = int(spass(pd.DataFrame(batch.evaluate(L, x[keep + STOCK4]))).sum())
        sm, ss = [], []
        for _ in range(a.shuffles):
            sm.append(int(mpass(pd.DataFrame(market_eval(L, x, MKT4, rng))).sum()))
            y = x[keep + STOCK4].copy()
            for z in (0, 1):
                k = (y.era == z).to_numpy()
                y.loc[k, "R"] = rng.permutation(y.loc[k, "R"].to_numpy())
            cnt = y.groupby("date").R.transform("size")
            tot = y.groupby("date").R.transform("sum")
            y["sd"] = np.where(cnt >= 2, y.R - (tot - y.R) / (cnt - 1).clip(lower=1), np.nan)
            ss.append(int(spass(pd.DataFrame(batch.evaluate(L, y))).sum()))
        luck.append(dict(list=L, market_real=real_m, market_luck=sm, stock_real=real_s, stock_luck=ss))
        print(luck[-1], flush=True)
    # today's names beside stocks as they were
    surv = []
    for setup in ("pdh", "uar"):
        for f in (1, 5, 10):
            x = Ls[f"D_{setup}_{f}B"]
            al = (x.alive_end == 1).to_numpy()
            surv.append(dict(setup=setup, floor=f, rule="every trigger", all_R=x.R.mean(), today_R=x.R[al].mean(), today_share=al.mean()))
            for nm, m in key_rules(x).items():
                s_all, s_alive = summ(x, m), summ(x[al].reset_index(drop=True), m[al])
                surv.append(dict(setup=setup, floor=f, rule=nm, all_keep=s_all["keep"], all_drop=s_all["drop"], today_keep=s_alive["keep"],
                                 today_drop=s_alive["drop"], all_share=s_all["share"]))
    Sv = pd.DataFrame(surv)
    Sv.to_csv(out / "today_vs_dated.csv", index=False, float_format="%.4g")
    # earnings coverage bias
    eb = []
    fcols = [c for c in D.columns if c.startswith("f_")]
    for setup in ("pdh", "uar"):
        x = Ls[f"D_{setup}_5B"]
        has = x.f_fd_eps_g0.notna().to_numpy()
        al = (x.alive_end == 1).to_numpy()
        eb.append(dict(setup=setup, what="has EPS rows", share=has.mean(), R_with=x.R[has].mean(), R_without=x.R[~has].mean(),
                       alive_with=al[has].mean(), alive_without=al[~has].mean()))
        for f in fcols:
            v = x[f].to_numpy(float)
            ok = np.isfinite(v)
            if ok.sum() < 500:
                continue
            q = np.nanquantile(v, [0.2, 0.8])
            hi, lo = ok & (v >= q[1]), ok & (v <= q[0])
            eb.append(dict(setup=setup, what=f, share=ok.mean(), top_fifth=x.R[hi].mean(), bottom_fifth=x.R[lo].mean(),
                           top_alive=x.R[hi & al].mean(), bottom_alive=x.R[lo & al].mean()))
    Eb = pd.DataFrame(eb)
    Eb.to_csv(out / "earnings_bias.csv", index=False, float_format="%.4g")
    summ_ = dict(lists=len(Ls), stock_features=len(STOCK4), market_features=len(MKT4), stock_cuts=len(S), market_cuts=len(M),
                 stock_pass=int(S.pass_all.sum()), market_pass=int(M.pass_all.sum()), luck=luck)
    (out / "summary.json").write_text(json.dumps(summ_, indent=1, default=int))
    pd.set_option("display.width", 250)
    print(json.dumps(summ_, default=int)[:2000])
    print(Sv.round(2).to_string(index=False))
    print(Eb.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
