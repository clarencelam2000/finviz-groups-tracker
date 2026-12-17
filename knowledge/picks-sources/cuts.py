"""Cuts over exits_trades.pkl (owner round 2026-12-17)."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path("/tmp/claude-0/s/157379002292/scratchpad")
sys.path.insert(0, "/home/user/finviz-groups-tracker/scripts")
src = open(OUT / "tune.py").read()
pre_part = src.split("pj = T[\"j\"]")[0].replace('T = pd.read_pickle(OUT / "trades_engine.pkl")', "")
exec(pre_part)  # defines dates, tape, ftd/own_up/rebound, spy/qqq
T = pd.read_pickle(OUT / "exits_trades.pkl")
pj = T["j"].to_numpy() - 1
for k, v in tape.items():
    T[f"t_{k}"] = v[pj]
T["year"] = T["date"].dt.year
T["trend"] = T["e9_up"] & T["e21_up"]
RC = [c for c in T.columns if c.startswith("r_")]


def st(m, rc):
    r = T.loc[m, rc].to_numpy(); y = T.loc[m, "year"].to_numpy(); ok = ~np.isnan(r); r, y = r[ok], y[ok]
    if len(r) < 100:
        return None
    w, l = r[r > 0], r[r <= 0]
    pos = w.sum()
    return {"n": int(len(r)), "exp": round(float(r.mean()), 3), "win": round(float((r > 0).mean() * 100), 1),
            "avgW": round(float(w.mean()), 2) if len(w) else None, "avgL": round(float(l.mean()), 2) if len(l) else None,
            "ge5": round(float((r >= 5).mean() * 100), 1), "ge10": round(float((r >= 10).mean() * 100), 2),
            "big_share": round(float(r[r >= 5].sum() / pos * 100), 0) if pos > 0 else None,
            "h1": round(float(r[y <= 2021].mean()), 3) if (y <= 2021).sum() >= 30 else None,
            "h2": round(float(r[y >= 2022].mean()), 3) if (y >= 2022).sum() >= 30 else None}


res = {}
SETUPS = ["uar_pdl", "uar_ema9", "uar_ema10", "uar_ema21", "uar_sma50", "pdh"]
TAPES = ["all", "up_SPY", "ftd_SPY", "up_or_ftd", "my_up"]
best_entry = (T["in_top20"] & T["trend"] & (T["stop_atr"] <= 1.0))
# 1. entries x exits x tape (top20, trend, cap 1 ATR)
EX = ["r_close_s50", "r_close_e21", "r_close_e9", "r_engine", "r_eng_no20", "r_own_3R_20_stop_e9", "r_own_3R_20_s50_e9",
      "r_own_3R_10_s50_e9", "r_own_5R_20_s50_e9", "r_own_3R_20_s50_e21"]
grid = []
for su in SETUPS + ["uar_any"]:
    ms = T["setup"].str.startswith("uar") if su == "uar_any" else (T["setup"] == su)
    for tp in TAPES:
        for rc in EX:
            s = st(best_entry & ms & T[f"t_{tp}"], rc)
            if s:
                grid.append({"setup": su, "tape": tp, "exit": rc[2:], **s})
G = pd.DataFrame(grid); G.to_csv(OUT / "grid_entry_exit.csv", index=False)
# 2. full owner-exit grid on uar_pdl / up_or_ftd and on all-setups top20 any tape
own = [c for c in RC if c.startswith("r_own_")]
og = []
for lab, m in (("pdl_trend_cap1_upftd", best_entry & (T["setup"] == "uar_pdl") & T["t_up_or_ftd"]),
               ("pdl_trend_cap1_all", best_entry & (T["setup"] == "uar_pdl")),
               ("top20_any_setup", T["in_top20"])):
    for rc in own + ["r_close_s50", "r_engine", "r_eng_no20"]:
        s = st(m, rc)
        if s:
            og.append({"cut": lab, "exit": rc[2:], **s})
OG = pd.DataFrame(og); OG.to_csv(OUT / "grid_owner_exit.csv", index=False)
# 3. stop caps (ATR and %), uar_pdl + trend, top20
caps = []
for su in ["uar_pdl", "uar_ema9", "uar_ema21"]:
    base = T["in_top20"] & T["trend"] & (T["setup"] == su)
    for tp in ["all", "up_or_ftd", "my_up"]:
        for lab, cm in (("none", True), ("atr<=0.5", T["stop_atr"] <= 0.5), ("atr<=1", T["stop_atr"] <= 1), ("pct<3", T["stop_pct"] < 3),
                        ("pct<2", T["stop_pct"] < 2), ("pct<5", T["stop_pct"] < 5), ("pct<3&atr<=1", (T["stop_pct"] < 3) & (T["stop_atr"] <= 1))):
            for rc in ["r_close_s50", "r_own_3R_20_s50_e9", "r_eng_no20"]:
                s = st(base & T[f"t_{tp}"] & cm, rc)
                if s:
                    caps.append({"setup": su, "tape": tp, "cap": lab, "exit": rc[2:], **s})
CP = pd.DataFrame(caps); CP.to_csv(OUT / "grid_caps.csv", index=False)
# 4. engine detail on top20 (all setups) and on best entry
eng = {}
for lab, m in (("top20_all_setups", T["in_top20"]), ("best_entry_upftd", best_entry & (T["setup"] == "uar_pdl") & T["t_up_or_ftd"])):
    d = {"risk": {"stop_atr_mean": round(float(T.loc[m, "stop_atr"].mean()), 2), "stop_atr_median": round(float(T.loc[m, "stop_atr"].median()), 2),
                  "stop_pct_mean": round(float(T.loc[m, "stop_pct"].mean()), 2), "stop_pct_median": round(float(T.loc[m, "stop_pct"].median()), 2)}}
    for v in ["engine", "eng_no_be", "eng_no_two", "eng_no_trail20", "eng_no20", "eng_no20_no_be", "close_s50"]:
        s = st(m, f"r_{v}")
        hc = f"h_{v}"; wc = f"w_{v}"
        if hc in T:
            s["hold_median"] = float(T.loc[m, hc].median()); s["hold_mean"] = round(float(T.loc[m, hc].mean()), 1)
            s["why"] = (T.loc[m, wc].value_counts(normalize=True) * 100).round(1).to_dict()
            # avg R by exit reason
            s["r_by_why"] = T.loc[m].groupby(wc)[f"r_{v}"].mean().round(2).to_dict()
            # hold of winners >=5R
            big = m & (T[f"r_{v}"] >= 5)
            s["hold_median_5R+"] = float(T.loc[big, hc].median()) if big.any() else None
        d[v] = s
    # trades that are 5R+ under eng_no20: what did engine do to them?
    big = m & (T["r_eng_no20"] >= 5)
    d["eng_no20_5R+_under_engine"] = {"n": int(big.sum()), "engine_mean_r": round(float(T.loc[big, "r_engine"].mean()), 2),
                                      "engine_hold_median": float(T.loc[big, "h_engine"].median()), "no20_hold_median": float(T.loc[big, "h_eng_no20"].median()),
                                      "engine_why": (T.loc[big, "w_engine"].value_counts(normalize=True) * 100).round(1).to_dict()}
    eng[lab] = d
res["engine"] = eng
# 5. sets x best entry rule
sets = {}
for s_ in ["top20", "top50", "rsnh", "rsnhbp", "base3pct"]:
    for tp in TAPES:
        for rc in ["r_close_s50", "r_eng_no20", "r_close_e21"]:
            m = T[f"in_{s_}"] & T["trend"] & (T["stop_atr"] <= 1) & T["setup"].str.startswith("uar") & T[f"t_{tp}"]
            sets[f"{s_}|{tp}|{rc[2:]}"] = st(m, rc)
res["sets_uar_any"] = sets
# 6. my_up vs up_or_ftd
a, b_ = tape["my_up"][280:], tape["up_or_ftd"][280:]
res["tape_overlap"] = {"my_up_share": round(float(a.mean()), 3), "upftd_share": round(float(b_.mean()), 3),
                       "both": round(float((a & b_).mean()), 3), "my_up_only": round(float((a & ~b_).mean()), 3),
                       "upftd_only": round(float((~a & b_).mean()), 3), "neither": round(float((~a & ~b_).mean()), 3)}
m0 = best_entry & (T["setup"] == "uar_pdl")
for lab, m in (("both", T["t_my_up"] & T["t_up_or_ftd"]), ("my_up_only", T["t_my_up"] & ~T["t_up_or_ftd"]),
               ("upftd_only", ~T["t_my_up"] & T["t_up_or_ftd"]), ("neither", ~T["t_my_up"] & ~T["t_up_or_ftd"])):
    res["tape_overlap"][f"best_{lab}"] = st(m0 & m, "r_close_s50")
# 7. 2021
spyc = spy["close"]
yr = {}
for y in range(2017, 2027):
    ix = spyc.index.year == y
    s = spyc[ix]
    yr[y] = {"spy_ret": round(float(s.iloc[-1] / spyc[spyc.index.year < y].iloc[-1] - 1) * 100, 1) if (spyc.index.year < y).any() else None,
             "up_SPY_share": round(float(tape["up_SPY"][ix].mean()), 2), "my_up_share": round(float(tape["my_up"][ix].mean()), 2),
             "upftd_share": round(float(tape["up_or_ftd"][ix].mean()), 2)}
    for lab, m in (("best_my_up", m0 & T["t_my_up"]), ("best_upftd", m0 & T["t_up_or_ftd"]), ("top20_all", T["in_top20"])):
        mm = m & (T["year"] == y)
        r = T.loc[mm, "r_close_s50"]
        yr[y][lab] = [round(float(r.mean()), 2), int(len(r))] if len(r) else None
res["years"] = yr
m21 = m0 & T["t_up_or_ftd"] & (T["year"] == 2021)
res["2021_months"] = T.loc[m21].groupby(T.loc[m21, "date"].dt.month)["r_close_s50"].agg(["mean", "size"]).round(2).to_dict("index")
qqqc = qqq["close"]
res["2021_qqq_ret"] = round(float(qqqc[qqqc.index.year == 2021].iloc[-1] / qqqc[qqqc.index.year == 2020].iloc[-1] - 1) * 100, 1)
# base breadth 2021: share of gate names that are top20 trades winning
(OUT / "cuts.json").write_text(json.dumps(res, indent=1, default=str))
print("ok")
