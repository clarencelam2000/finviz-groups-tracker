"""opt1_green_flags.py — green-flag count at a leader's 15% break (leader-greens option 1, 2026-12-24). Ours.
Flags 1-4 are the quant-2 tops-study red flags flipped, at quant-2's own thresholds (not re-tuned here):
  G1 close > 10% above the 200SMA   G2 6-month return >= 30%   G3 break-day volume < 2x the 50-day average
  G4 industry peers' median RS >= 75
Flags 5-6 are new here, thresholds at round numbers near the median (ours): G5 the pullback has given back <= 30% of the
run from the 252-session low; G6 RS rating still >= 85 at the break.
Rerun: python3 -I opt1_green_flags.py  (needs events_15b.parquet and events_10b.parquet)
"""
import sys
sys.path.insert(0, "/mnt/project-files/leader-greens/review/replication/code")
import pandas as pd
from pathlib import Path
import lg_core as g
O1 = Path("/mnt/project-files/leader-greens/review/replication/opt1")
MAIN = "E5_R_st_01atr_daylow_x_s50"
for d in (15, 10):
    df = pd.read_parquet(O1 / f"events_{d}b.parquet")
    df["year"] = pd.to_datetime(df.date).dt.year
    G = pd.DataFrame({"G1": df.d_s200_pct > 10, "G2": df.ret126 >= 30, "G3": df.vol_ratio < 2,
                      "G4": df.g_peer_med_rs >= 75, "G5": df.ev_retrace_of_run <= 0.30, "G6": df.rs >= 85})
    df["greens4"] = G[["G1", "G2", "G3", "G4"]].sum(axis=1)
    df["greens6"] = G.sum(axis=1)
    rows = []
    for key in ("greens4", "greens6"):
        for k, grp in df.groupby(key):
            h1, h2 = grp[grp.year <= 2021], grp[grp.year > 2021]
            dd = g.dist(grp[MAIN])
            rows.append(dict(score=key, greens=k, n=len(grp), nh60=grp.nh60.mean(), nh120=grp.nh120.mean(), final250=grp.final250.mean(),
                             leg2x=grp.leg2x_250.mean(), rs90_at63=grp.rs90_at63.mean(), xs_qqq120_med=grp.xs_qqq120.median(),
                             xs_leaders120_med=grp.xs_leaders120.median(), mae60_atr_med=grp.mae60_atr.median(),
                             days_to_nh_med=grp.days_to_nh.median(),
                             R_E5=dd.get("mean"), R_E5_win=dd.get("win"), R_E5_10r=dd.get("share_10r"),
                             R_E5_h1=h1[MAIN].mean(), R_E5_h2=h2[MAIN].mean(), nh120_h1=h1.nh120.mean(), nh120_h2=h2.nh120.mean(),
                             R_E2=grp.E2_R_st_01atr_daylow_x_s50.mean(), R_E6=grp.E6_R_st_01atr_daylow_x_s50.mean(),
                             R_E0_1atr=grp.E0_R_st_1atr_x_s50.mean(), R_E5_t60=grp.E5_R_st_01atr_daylow_x_t60.mean()))
    t = pd.DataFrame(rows)
    t.to_csv(O1 / f"green_flags_{d}.csv", index=False)
    pd.set_option("display.width", 300); pd.set_option("display.max_columns", 30)
    print("depth", d, "events", len(df)); print(t.round(3).to_string(index=False))
    # each flag alone: rate with vs without
    one = []
    for c in G:
        a, b = df[G[c]], df[~G[c]]
        one.append(dict(flag=c, share=G[c].mean(), nh120_on=a.nh120.mean(), nh120_off=b.nh120.mean(), R_on=a[MAIN].mean(), R_off=b[MAIN].mean(),
                        xs120_on=a.xs_qqq120.median(), xs120_off=b.xs_qqq120.median()))
    print(pd.DataFrame(one).round(3).to_string(index=False))
