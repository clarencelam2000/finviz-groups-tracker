"""ic_followup.py — per-year IC and per-date quintile spreads for the features with the strongest forward-excess IC (ours).
Rerun: python3 -I /mnt/project-files/leader-greens/opt2/ic_followup.py  -> ic_followup.csv / ic_followup_years.csv"""
import sys
sys.path.insert(0, "/mnt/project-files/leader-greens/code"); sys.path.insert(0, "/mnt/project-files/leader-greens/opt2")
import numpy as np, pandas as pd
from analyze_opt2 import load, dedupe, MAIN_R, OUT
F = ["rsl_minus_price_dd", "g_peer_n_rs90", "g_new90_21", "g_peer_med_rs", "lib_ind_on_list", "pct_from_lo252", "lib_corr60",
     "gaps_dn_63", "em_ret21_xrank", "atrp", "em_rs_rise_from_min63", "lib_gappiness", "em_listed_days", "rs", "rs_chg21"]
df = load()
rows, yrs = [], []
for f in F:
    q = df.groupby("date")[f].rank(pct=True)
    df["_q"] = np.ceil(q * 5).clip(1, 5)
    r = dict(feature=f)
    for k in (1, 5):
        z = df[df._q == k]
        r[f"Q{k}_xs126_mean"] = z.y_xs_univ126.mean(); r[f"Q{k}_xs126_med"] = z.y_xs_univ126.median()
        r[f"Q{k}_leader63"] = z.lbl_leader63.mean(); r[f"Q{k}_big"] = z.lbl_big.mean()
        d1 = dedupe(z, 1)
        r[f"Q{k}_R"] = d1[MAIN_R].mean(); r[f"Q{k}_R_med"] = d1[MAIN_R].median(); r[f"Q{k}_R_n"] = len(d1)
        r[f"Q{k}_R10share"] = (d1[MAIN_R] >= 10).mean()
    rows.append(r)
    sub = df[["date", "year", f, "y_xs_univ126"]].dropna()
    ic = sub.groupby("date").apply(lambda z: z[f].rank().corr(z.y_xs_univ126.rank()) if len(z) > 20 else np.nan)  # noqa: B023 (called within the same iteration)
    yy = ic.groupby(pd.to_datetime(ic.index).year).mean()
    yrs.append(dict(feature=f, **{str(k): v for k, v in yy.round(3).items()}, years_pos=int((yy > 0).sum())))
pd.DataFrame(rows).round(4).to_csv(OUT / "ic_followup.csv", index=False)
pd.DataFrame(yrs).to_csv(OUT / "ic_followup_years.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print(pd.DataFrame(rows).round(3).to_string()); print(pd.DataFrame(yrs).to_string())
