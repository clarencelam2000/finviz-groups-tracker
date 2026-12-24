"""extra_opt2.py — option 2 follow-ups (ours, 2026-12-24):
 1. Volatility is the biggest single "predictor" of reaching RS 90 / a 2x leg. Is that direction or just dispersion?
    Quintiles of ATR% (atrp): label rates, mean/median forward excess, odds of a -30% drawdown, main R through E1.
 2. What is left beyond RS AND volatility: AUC inside RS (5-pt) x ATR% (quintile) strata, for every feature.
 3. Early premium on its own: for every event that later reaches RS >= 90, gain from t to that day by RS bucket.
Writes vol_quintiles.csv, feature_scan_rs_vol.csv, extra.json.
Rerun: python3 -I /mnt/project-files/leader-greens/opt2/extra_opt2.py
"""
import json
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
sys.path.insert(0, "/mnt/project-files/leader-greens/opt2")
from pathlib import Path

import numpy as np
import pandas as pd

from analyze_opt2 import MAIN_R, auc_within, dedupe, ev, feats_of, load

OUT = Path("/mnt/project-files/leader-greens/opt2")


def main():
    df = load()
    res = {}
    df["vq"] = df.groupby("date")["atrp"].rank(pct=True).mul(5).clip(upper=4.999).astype(int) + 1
    # min forward low within 126 (crash odds) from y_fwd? use mfe/fwd: approximate with forward 126 return <= -30
    rows = []
    for q, z in df.groupby("vq"):
        d1 = dedupe(z, 1)
        r = dict(atrp_quintile=int(q), n=len(z), atrp_med=float(z.atrp.median()), lbl_leader63=float(z.lbl_leader63.mean()),
                 lbl_big=float(z.lbl_big.mean()), lbl_2x252=float(z.lbl_2x252.mean()), xs_univ126_mean=float(z.y_xs_univ126.mean()),
                 xs_univ126_median=float(z.y_xs_univ126.median()), fwd126_le_m30=float((z.y_fwd126 <= -30).mean()),
                 fwd126_ge_p50=float((z.y_fwd126 >= 50).mean()), mfe252_median=float(z.y_mfe252.median()))
        e = ev(d1[MAIN_R])
        r.update({f"R_{k}": v for k, v in e.items() if k in ("n", "mean", "median", "win", "share_10r")})
        rows.append(r)
    vq = pd.DataFrame(rows)
    vq.to_csv(OUT / "vol_quintiles.csv", index=False)
    res["vol_quintiles"] = vq.round(4).to_dict("records")
    # 2. RS x vol strata
    fs = pd.read_csv(OUT / "feature_scan.csv")
    feats = [c for c in feats_of(df) if c in set(fs.feature)]
    strata = (df.rs5.astype(str) + "_" + df.vq.astype(str)).to_numpy()
    h1 = (df.half == 1).to_numpy()
    out = []
    for c in feats:
        x = df[c].to_numpy(float)
        r = dict(feature=c)
        for y in ("lbl_leader63", "lbl_big"):
            yy = df[y].to_numpy(float)
            r[f"aucRSV_{y}"] = auc_within(yy, x, strata)
            r[f"aucRSV_{y}_h1"] = auc_within(yy[h1], x[h1], strata[h1])
            r[f"aucRSV_{y}_h2"] = auc_within(yy[~h1], x[~h1], strata[~h1])
        out.append(r)
    o = pd.DataFrame(out)
    for y in ("lbl_leader63", "lbl_big"):
        a, b = o[f"aucRSV_{y}_h1"] - 0.5, o[f"aucRSV_{y}_h2"] - 0.5
        o[f"stable_{y}"] = (np.sign(a) == np.sign(b)) & (a.abs() >= 0.03) & (b.abs() >= 0.03)
        o[f"edge_{y}"] = (o[f"aucRSV_{y}"] - 0.5).abs()
    o = o.merge(fs[["feature", "family", "definition", "ic_y_xs_univ126", "ict_y_xs_univ126"]], on="feature", how="left")
    o.sort_values("edge_lbl_leader63", ascending=False).to_csv(OUT / "feature_scan_rs_vol.csv", index=False)
    res["top_rs_vol_controlled_leader63"] = o.sort_values("edge_lbl_leader63", ascending=False).head(25)[
        ["feature", "aucRSV_lbl_leader63", "aucRSV_lbl_leader63_h1", "aucRSV_lbl_leader63_h2", "aucRSV_lbl_big", "ic_y_xs_univ126", "ict_y_xs_univ126"]].round(4).to_dict("records")
    res["top_rs_vol_controlled_big"] = o.sort_values("edge_lbl_big", ascending=False).head(15)[
        ["feature", "aucRSV_lbl_big", "aucRSV_lbl_big_h1", "aucRSV_lbl_big_h2"]].round(4).to_dict("records")
    res["n_stable_rsv"] = {y: int(o[f"stable_{y}"].sum()) for y in ("lbl_leader63", "lbl_big")}
    # 3. early premium by bucket
    z = df[df.y_days_to_rs90.notna()]
    res["early_premium_by_bucket"] = z.groupby("bucket").agg(n=("y_early_premium", "size"), med=("y_early_premium", "median"),
                                                              mean=("y_early_premium", "mean"), days_med=("y_days_to_rs90", "median"),
                                                              dd_before_med=("y_dd_before_rs90", "median"),
                                                              persist90_63=("y_persist90_63", "mean")).round(3).to_dict("index")
    # conversion: of names that touch RS>=90, how many make a leader high / 2x
    res["after_touch"] = dict(share_leader63=float(z.lbl_leader63.mean()), share_2x252=float(z.lbl_2x252.mean()),
                              persist90_63=float(z.y_persist90_63.mean()))
    json.dump(res, open(OUT / "extra.json", "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float)[:6000])


if __name__ == "__main__":
    main()
