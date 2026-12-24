"""rule_check.py — years / stops / exits check of the held-out hill-climb R rule (ours):
corr60 with QQQ >= 0.75, 21-session return >= 9%, fewer than 136 of the last 252 closes below the 200SMA; E1 entries.
Rerun: python3 -I /mnt/project-files/leader-greens/opt2/rule_check.py -> rule_check.json"""
import sys, json
sys.path.insert(0, "/mnt/project-files/leader-greens/code"); sys.path.insert(0, "/mnt/project-files/leader-greens/opt2")
from analyze_opt2 import load, dedupe, ev, MAIN_R, OUT, jsafe
df = load()
rule = (df.lib_corr60 >= 0.75) & (df.ret21 >= 9) & (df.em_days_below200_252 < 136)
res = {}
for nm, m in (("rule", rule), ("rest", ~rule), ("ret21>=9 only", df.ret21 >= 9), ("corr60>=0.75 only", df.lib_corr60 >= 0.75)):
    d = dedupe(df[m], 1)
    res[nm] = {"main": ev(d[MAIN_R]), "by_year": d.groupby("year")[MAIN_R].mean().round(3).to_dict(),
               "by_tape": d.groupby("tape")[MAIN_R].mean().round(3).to_dict(),
               "menu": {c: float(d[f"E1_R_{c}"].mean()) for c in ("st_prior_low_x_s50", "st_daylow_x_s50", "st_1atr_x_s50", "st_7pct_x_s50", "st_01atr_daylow_x_tr3", "st_01atr_daylow_x_e21", "st_01atr_daylow_x_t60", "st_swing10_x_s50")},
               "E3_main": float(dedupe(df[m], 3)["E3_R_st_01atr_daylow_x_s50"].mean()),
               "labels": {y: float(df.loc[m, y].mean()) for y in ("lbl_leader63", "lbl_big", "y_xs_univ126", "y_mfe252")},
               "n_rows": int(m.sum()), "n_tickers": int(df.loc[m, "ticker"].nunique())}
json.dump(jsafe(res), open(OUT / "rule_check.json", "w"), indent=1, default=float)
for k, v in res.items():
    print(k, round(v["main"]["mean"], 3), v["main"]["n"], round(v["main"]["win"], 3), round(v["main"]["share_10r"], 3), v["by_year"], v["by_tape"], {a: round(b, 2) for a, b in v["menu"].items()}, round(v["E3_main"], 3), v["labels"], v["n_tickers"])
