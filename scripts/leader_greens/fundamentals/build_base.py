"""build_base.py - the early-leaders sample with outcomes, price scores and honest entries (FUND-EARLY, 2026-12-25). OURS.

Sample = option 2's 248,996 stock-weeks (liquid, RS 40-89, RS < 90 for 63 sessions, every 5th session 2018-2026) with its
labels, the walk-forward price-only LightGBM (347 inputs) and the live six-point score, plus:
  * honest entries from edges/common.py (close, prior-day-high break, undercut and rally at the close, 21EMA reclaim;
    owner stop, prior-low stop, 1 ATR, 7%; 50-day exit, 60-session hold);
  * the stock's industry 200-day trend rank that day (edges/group_slope_rules definition, whole history at once).
Output: $FUND_ROOT/base.parquet.   Rerun: python3 -I scripts/leader_greens/fundamentals/build_base.py   (~2 min; needs numba)
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "edges")]
import numpy as np
import pandas as pd

import common as c

LG = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))
RC = [c.MAIN, "R_st_prior_low_x_s50", "R_st_1atr_x_s50", "R_st_7pct_x_s50", "R_st_01atr_daylow_x_t60", "R_st_1atr_x_t60", "stop_atr_main", "hold_main"]


def group_ranks(D):
    """sessions x industries: percentile rank of the 21-session change of the basket index's 200-day average."""
    ind = json.load(open(LG / "panel/industry_members.json"))["industries"]
    C = D["C"]
    r = C.pct_change(fill_method=None)
    idx = {}
    for k, ms in ind.items():
        ms = [t for t in dict.fromkeys(ms) if t in C.columns and t not in ("SPY", "QQQ")]
        if len(ms) >= 5:
            m = r[ms]
            idx[k] = (1 + m.median(axis=1).where(m.notna().sum(axis=1) >= 5).fillna(0)).cumprod()
    I = pd.DataFrame(idx)
    s200 = I.rolling(200, min_periods=200).mean()
    return (s200 / s200.shift(21) - 1).rank(axis=1, pct=True), ind


def main():
    cols = ["t", "j", "date", "ticker", "rs", "qqq_d200", "lbl_big", "lbl_big50", "lbl_leader63", "lbl_leader126", "lbl_rs90_63", "lbl_2x252", "y_mfe252",
            "y_xs_qqq63", "y_xs_qqq126", "y_xs_qqq252", "y_xs_univ126", "y_fwd126", "y_rs90_at63", "y_rs90_at126", "y_nh120", "y_days_to_rs90", "vol63",
            "pct_from_lo252", "rsl_dd252", "em_rs_rise_from_min63", "g_peer_n_rs90"]
    e = pd.read_parquet(LG / "opt2/events.parquet", columns=cols)
    p = pd.read_parquet(LG / "opt2/preds.parquet", columns=["wf_all_lbl_big", "wf_all_lbl_leader63"])
    s = pd.read_parquet(LG / "next/edges/edge1_scores.parquet", columns=["PTS", "LOGIT"])
    e["LGBM"], e["LGBM63"] = p.wf_all_lbl_big.values, p.wf_all_lbl_leader63.values
    e["PTS"], e["LOGIT"] = s.PTS.values, s.LOGIT.values
    e["date"] = pd.to_datetime(e.date).astype("datetime64[ns]")
    e["year"] = e.date.dt.year
    D = c.load_D()
    E = c.entries_R(D, e.t.values, e.j.values, look=20, cols=set(RC))
    e = pd.concat([e, E], axis=1)
    R, ind = group_ranks(D)
    t2i = {}
    for k, ms in ind.items():
        for m in ms:
            t2i.setdefault(m, k)
    e["industry"] = e.ticker.map(t2i)
    ci = {k: i for i, k in enumerate(R.columns)}
    j = e.industry.map(ci)
    a = R.to_numpy()
    e["grp_rank"] = np.where(j.notna(), a[e.t.values, j.fillna(0).astype(int).values], np.nan)
    e.to_parquet(OUT / "base.parquet")
    print(e.shape, e.lbl_big.mean(), e.grp_rank.notna().mean())
    w = e[(e.year >= 2020) & (e.PTS >= 5)]
    x = c.dedup(w, "pdh_bar")
    print("check: 5+ points, prior-day-high break should read n 7,352 +0.99R ->", len(x), round(x["pdh_" + c.MAIN].mean(), 3))


if __name__ == "__main__":
    main()
