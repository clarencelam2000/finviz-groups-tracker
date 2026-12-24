"""features_opt5.py — which features separate the 10R+ winners from the losers inside the owner's main entry (option 5).

Event set (ours): URPDLxS = undercut & rally of the prior-day low, every certain fill (incl. days that closed back under),
strict same-day stops; list = liquid RS >= 90 at the prior close (Top 30 is a feature: top30 / rank_prev).
Features are read at the PRIOR session (i-1), since the fill is intraday on day i; plus what is known at the fill:
the stop width (undercut depth) and the opening gap. ~135 own + 6 peer + ~160 library features.
Labels: lbl_10r_* = R >= 10 under the owner stop (0.1 ATR under the day's low) with the 50SMA exit / the 60-session hold;
lbl_win_s50 = R > 0. Then code/analyze_events.py does the scan (AUC/IC by half, quintiles), walk-forward LightGBM,
points score and hill climb.
Rerun: python3 -I /mnt/project-files/leader-greens/opt5/features_opt5.py && \
       python3 -I /mnt/project-files/leader-greens/code/analyze_events.py /mnt/project-files/leader-greens/opt5/feat_events.parquet \
         /mnt/project-files/leader-greens/opt5/feat --lib /mnt/project-files/leader-greens/opt5/feat_lib.parquet \
         --labels lbl_10r_s50,lbl_10r_t60,lbl_win_s50 --cont R_st_01atr_daylow_x_s50,R_st_01atr_daylow_x_t60,nh60 \
         --main-r R_st_01atr_daylow_x_s50
"""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import pandas as pd

import lg_core as g
import lg_features as f

OUT = Path("/mnt/project-files/leader-greens/opt5")


def main():
    E = pd.read_parquet(OUT / "events.parquet")
    E = E[(E.entry == "URPDLxS") & E.rs90].reset_index(drop=True)
    D = g.base(g.load())
    vix = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0]
    D["VIX"] = vix.reindex(D["C"].index).ffill()
    _, t2i = g.industries()
    rows = E.t.to_numpy() - 1
    cols = E.j.to_numpy()
    X1, _ = f.read(D, rows, cols)
    X2 = f.group_features(D, rows, cols, t2i)
    O, C, A = (D[k].to_numpy(float) for k in ("O", "C", "A"))
    known = pd.DataFrame(dict(
        k_stop_atr=E["stopatr_st_01atr_daylow"].to_numpy(float),       # undercut depth + 0.1 ATR (known at the fill)
        k_stop_pct=E["stoppct_st_01atr_daylow"].to_numpy(float),
        k_gap_open_atr=(O[E.t, cols] - C[rows, cols]) / A[rows, cols],
        k_open_below_pl=(O[E.t, cols] < E.fill.to_numpy(float)).astype(float),
        k_rank_prev=E.rank_prev.to_numpy(float), k_rs_prev=E.rs_prev.to_numpy(float),
        k_top30=E.top30.astype(float).to_numpy(), k_top20=E.top20.astype(float).to_numpy(),
        k_tape_up=E.tape_up.astype(float).to_numpy()))
    keep_out = ["R_st_01atr_daylow_x_s50", "R_st_01atr_daylow_x_t60", "R_st_1atr_x_t60", "R_st_swing10_x_s50",
                "nh20", "nh60", "nh120", "fwd60", "xs_qqq60", "race_2_1", "rs90_at63", "mfe60_atr", "mae60_atr"]
    Y = E[keep_out].copy()
    Y["lbl_10r_s50"] = (E["R_st_01atr_daylow_x_s50"] >= 10).astype(float)
    Y["lbl_10r_t60"] = (E["R_st_01atr_daylow_x_t60"] >= 10).astype(float)
    Y["lbl_win_s50"] = (E["R_st_01atr_daylow_x_s50"] > 0).astype(float)
    keys = E[["t", "j", "date", "ticker"]]
    df = pd.concat([keys, X1, X2, known, Y], axis=1)
    df.to_parquet(OUT / "feat_events.parquet")
    print("events", df.shape, flush=True)
    Lb, _ = f.library(D, rows, cols)
    Lb.to_parquet(OUT / "feat_lib.parquet")
    print("lib", Lb.shape, flush=True)


if __name__ == "__main__":
    main()
