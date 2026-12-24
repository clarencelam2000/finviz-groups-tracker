"""tables_extra.py — report tables: main EV notes on Top 30 (owner stop), the stop <= 0.5 ATR filter, years and tape.
Rerun: python3 -I /mnt/project-files/leader-greens/opt5/tables_extra.py"""
import sys
sys.path.insert(0, "/mnt/project-files/leader-greens/code")
import numpy as np, pandas as pd
import lg_core as g
OUT = "/mnt/project-files/leader-greens/opt5/"
E = pd.read_parquet(OUT + "events.parquet")
ents = ["URPDL", "URPDLx", "URPDLp", "URPDLpS", "UR21p", "UR50p", "PDH", "INNR", "URPDLc", "UR21c", "UR50c", "TAP21",
        "RECL9", "BO20", "PBREV", "PB10", "GAP", "ANY"]
rows = []
for lst in ("top30", "top20", "rs90", "base"):
    for e in ents:
        for v in ("st_01atr_daylow_x_s50", "st_01atr_daylow_x_t60", "st_01atr_daylow_x_tr3", "st_01atr_daylow_x_e21"):
            for mx in (99, 0.5):
                s = E[(E.entry == e) & E[lst] & (E.stopatr_st_01atr_daylow <= mx)]
                d = g.dist(s["R_" + v])
                if d["n"] == 0:
                    continue
                y = s.groupby("year")["R_" + v].mean()
                rows.append(dict(list=lst, entry=e, variant=v, max_stop_atr=mx, n=d["n"], mean=d["mean"], median=d["median"],
                                 win=d["win"], avg_win=d["avg_win"], avg_loss=d["avg_loss"], share_5r=d["share_5r"],
                                 share_10r=d["share_10r"], max=d["max"], pf=d["pf"],
                                 h1=s.loc[s.year <= 2021, "R_" + v].mean(), h2=s.loc[s.year >= 2022, "R_" + v].mean(),
                                 years_pos=f"{int((y > 0).sum())}/{len(y)}",
                                 tape_up=s.loc[s.tape_up, "R_" + v].mean(), tape_dn=s.loc[~s.tape_up, "R_" + v].mean(),
                                 atr_capt=np.nanmean(s["R_" + v] * (s.stopatr_st_01atr_daylow + 0.04)),
                                 hold_med=s["hold_" + v].median(), stop_pct_med=s.stoppct_st_01atr_daylow.median()))
T = pd.DataFrame(rows)
T.to_csv(OUT + "main_ev.csv", index=False)
pd.set_option("display.width", 250)
k = T[(T.list == "top30") & (T.variant == "st_01atr_daylow_x_s50")].sort_values(["max_stop_atr", "mean"], ascending=[False, False])
print(k.drop(columns=["list", "variant"]).round(2).to_string(index=False))
Y = E[E.top30 & E.entry.isin(["URPDLp", "ANY", "URPDLc", "PDH", "UR21p"])].pivot_table(index="year", columns="entry",
        values="R_st_01atr_daylow_x_s50", aggfunc="mean")
Y.to_csv(OUT + "years_main.csv")
print(Y.round(2).to_string())
