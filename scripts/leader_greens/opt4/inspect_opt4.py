"""inspect_opt4.py — deep read of chosen cells (ours): every entry x key stops, years, concentration (share of total R
from the top 5 / top 1% trades; reported, never trimmed). Rerun: python3 -I inspect_opt4.py > tables/inspect.txt"""
import sys
sys.path.insert(0, "/mnt/project-files/leader-greens/code")
import numpy as np, pandas as pd
import lg_core as g
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
OUT = "/mnt/project-files/leader-greens/opt4/"
df = pd.read_parquet(OUT + "events.parquet").join(pd.read_parquet(OUT + "addon_e6.parquet"))
df["date"] = pd.to_datetime(df.date); df["year"] = df.date.dt.year; df["half"] = np.where(df.year <= 2021, 1, 2)
df["up"] = df.qqq_d200 > 0
for c in [c for c in df.columns if c.startswith(("y_sw", "y_peak", "nh"))]:
    df.loc[df.fwd_avail < int("".join(ch for ch in c if ch.isdigit())), c] = np.nan
CELLS = {
    "Trs80 strict d50 up": (df.trig == "Trs80") & (df.ex_leader == 1) & (df.ep_depth >= 50) & df.up,
    "Trs80 strict d35": (df.trig == "Trs80") & (df.ex_leader == 1) & (df.ep_depth >= 35),
    "Trs80 never d35": (df.trig == "Trs80") & (df.ex_broad == 0) & (df.ep_depth >= 35),
    "Trs80 never d50 up": (df.trig == "Trs80") & (df.ex_broad == 0) & (df.ep_depth >= 50) & df.up,
    "T200 strict d35": (df.trig == "T200") & (df.ex_leader == 1) & (df.ep_depth >= 35),
    "T200 strict d50 up": (df.trig == "T200") & (df.ex_leader == 1) & (df.ep_depth >= 50) & df.up,
    "Thalf strict d35": (df.trig == "Thalf") & (df.ex_leader == 1) & (df.ep_depth >= 35),
    "ANY strict d35 up rs80-89": (df.ex_leader == 1) & (df.ep_depth >= 35) & df.up & (df.rs >= 80) & (df.rs < 90),
}
COLS = ["E0_R_st_01atr_daylow_x_s50", "E0_R_st_01atr_daylow_x_tr3", "E0_R_st_prior_low_x_s50", "E0_R_st_8pct_x_s50",
        "E0_R_st_15atr_x_tr3", "E6_R_st_01atr_daylow_x_s50", "E6_R_st_prior_low_x_s50", "E5_R_st_01atr_daylow_x_s50",
        "E5_R_st_prior_low_x_s50", "E5_R_st_8pct_x_s50", "E2_R_st_01atr_daylow_x_s50", "E2_R_st_prior_low_x_s50"]
for name, m in CELLS.items():
    d = df[m]
    print(f"\n=== {name}: n={len(d)} episodes={d.groupby(['j','pk_i']).ngroups} sw252={d.y_sw252.mean():.3f} "
          f"peak252={d.y_peak252.mean():.3f} leg2x={d.leg2x_252.mean():.3f} xs_qqq252 med={d.xs_qqq252.median():.1f} mean={d.xs_qqq252.mean():.1f}")
    rows = []
    for c in COLS:
        r = d[c].dropna()
        if len(r) < 20:
            continue
        x = g.dist(r)
        srt = np.sort(r.values)[::-1]
        tot = r.sum()
        yr = d.groupby("year")[c].mean()
        rows.append(dict(col=c, n=x["n"], mean=x["mean"], median=x["median"], win=x["win"], avg_win=x["avg_win"],
                         avg_loss=x["avg_loss"], max=x["max"], s5r=x["share_5r"], s10r=x["share_10r"], pf=x["pf"],
                         top5_share=srt[:5].sum() / tot if tot > 0 else np.nan,
                         mean_ex_top5=srt[5:].mean(), h1=d.loc[d.half == 1, c].mean(), h2=d.loc[d.half == 2, c].mean(),
                         yrs_pos=f"{int((yr > 0).sum())}/{int(yr.notna().sum())}"))
    print(pd.DataFrame(rows).round(2).to_string())
    c = "E5_R_st_01atr_daylow_x_s50"
    print("by year", c, d.groupby("year")[c].agg(["count", "mean", "median"]).round(2).T.to_string())
    top = d.nlargest(6, c)[["ticker", "date", "trig", c, "E0_R_st_01atr_daylow_x_s50", "fwd252"]]
    print("top trades:", top.assign(date=top.date.dt.date).round(1).to_string(index=False))
