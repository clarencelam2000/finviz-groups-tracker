"""episodes_opt4.py — episode-level view for option 4 (ours). One row per fallen ex-leader episode.
second_wave = a qualifying leader day (liquid, RS >= 90, 252 closing high) after leadership was lost (Tq fired), or the
episode ended by recovering the old peak with RS >= 90 that day. Writes tables/episode_rates.csv, tables/episode_examples.csv.
Rerun: cd /mnt/project-files/leader-greens/opt4 && python3 -I episodes_opt4.py
"""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/opt4")
TRIG = ["T200", "Trs70", "Trs80", "Thi63", "Thalf", "Tbase", "Ttt", "Trsl", "Tq"]


def main():
    D = g.base(g.load())
    RS = D["RS"].to_numpy(float)
    C = D["C"].to_numpy(float)
    dates = D["C"].index
    n = len(C)
    EP = pd.read_parquet(OUT / "episodes.parquet")
    EP = EP[EP.pk_i >= 252].copy()
    rs_end = np.array([RS[int(e), int(j)] if e >= 0 else np.nan for e, j in zip(EP.end_i, EP.j)])
    EP["sw"] = (EP.get("Tq_first_i").notna() | ((EP.recovered == 1) & (rs_end >= 90))).astype(float)
    EP["sw_i"] = np.where(EP.Tq_first_i.notna(), EP.Tq_first_i, np.where((EP.recovered == 1) & (rs_end >= 90), EP.end_i, np.nan))
    EP["lost50"] = EP[[f"{k}_first_i" for k in TRIG if f"{k}_first_i" in EP]].notna().any(axis=1)
    EP = EP[EP.lost50].copy()  # only episodes that lost leadership (RS < 50 seen; every trigger needs it)
    # censor: episodes still open with < 252 sessions since the low get NaN
    open_ = (EP.end_i < 0) & (n - 1 - EP.low_i < 252) & (EP.sw == 0)
    EP.loc[open_, "sw"] = np.nan
    EP["low_year"] = dates[EP.low_i.values].year
    EP["depth_pct"] = EP.depth * 100
    EP["days_low_to_sw"] = EP.sw_i - EP.low_i
    q = D["qqq"].to_numpy(float)
    EP["qqq_dd_at_low"] = [q[li] / np.nanmax(q[max(0, li - 252):li + 1]) - 1 for li in EP.low_i]
    EP["bear_low"] = EP.qqq_dd_at_low <= -0.20
    rows = []
    for grp, d in (("exl_strict", EP[EP.ex_leader == 1]), ("exl_broad_only", EP[(EP.ex_broad == 1) & (EP.ex_leader == 0)]),
                   ("never", EP[EP.ex_broad == 0])):
        for dep in (25, 35, 50, 70):
            x = d[d.depth_pct >= dep]
            rows.append(dict(grp=grp, depth_min=dep, n=len(x), sw_rate=x.sw.mean(), recovered_peak=x.recovered.mean(),
                             med_days_low_to_sw=x.days_low_to_sw.median(), bear_low_share=x.bear_low.mean(),
                             sw_rate_bear_low=x[x.bear_low].sw.mean(), sw_rate_not_bear=x[~x.bear_low].sw.mean()))
    t = pd.DataFrame(rows)
    by_year = EP[EP.depth_pct >= 35].groupby(["low_year", "ex_leader"]).sw.agg(["mean", "count"]).unstack()
    t.to_csv(OUT / "tables" / "episode_rates.csv", index=False)
    by_year.to_csv(OUT / "tables" / "episode_rates_by_low_year.csv")
    print(t.round(3).to_string())
    print(by_year.round(3).to_string())
    print("META episodes (any group):")
    print(EP[EP.ticker == "META"][["pk_i", "low_i", "ex_leader", "ex_broad", "depth", "sw"]].assign(
        pk=lambda d: dates[d.pk_i.values].date, low=lambda d: dates[d.low_i.values].date).to_string())
    names = ["NVDA", "META", "AMD", "NFLX", "TSLA", "CRWD", "SHOP", "AVGO", "MU", "ANF", "PLTR", "AFRM", "UBER", "NET", "SNOW",
             "ZM", "PTON", "MRNA", "DOCU", "SMCI", "ENPH", "SEDG", "TTD", "COIN", "MSTR", "XYZ", "ROKU", "NIO", "DELL", "HPE"]
    ex = EP[EP.ticker.isin(names) & (EP.depth_pct >= 30)].copy()
    for c in ["pk_i", "low_i", "sw_i"] + [f"{k}_first_i" for k in TRIG]:
        if c in ex:
            ex[c.replace("_i", "")] = [dates[int(v)].date() if pd.notna(v) and v >= 0 else None for v in ex[c]]
    cols = ["ticker", "ex_leader", "pk", "low", "depth_pct", "sw", "sw", "days_low_to_sw", "recovered"] + \
        [f"{k}_first" for k in ("T200", "Thi63", "Trs70", "Trs80", "Trsl", "Ttt", "Tq")]
    cols = ["ticker", "ex_leader", "pk", "low", "depth_pct", "sw", "days_low_to_sw", "recovered"] + \
        [f"{k}_first" for k in ("T200", "Thi63", "Trs70", "Trs80", "Trsl", "Ttt", "Tq")]
    ex = ex.rename(columns={"pk": "pk_px", "low": "low_px"})
    ex["pk"] = [dates[int(v)].date() for v in ex.pk_i]
    ex["low"] = [dates[int(v)].date() for v in ex.low_i]
    ex = ex[[c for c in cols if c in ex]].sort_values(["ticker", "pk"])
    ex.to_csv(OUT / "tables" / "episode_examples.csv", index=False)
    pd.set_option("display.width", 250)
    print(ex.to_string())


if __name__ == "__main__":
    main()
