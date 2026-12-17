import numpy as np, pandas as pd
from evlib import ev, fmt
FT = pd.read_pickle("lab_trades.pkl"); MK = pd.read_pickle("lab_market.pkl")
p = FT["j"].to_numpy() - 1
def at(col): return MK[col].to_numpy()[p]
UP, OUT, RALLY, CONF, TROUBLE = 0, 1, 2, 3, 4
FT["both"] = FT.t_my_up & FT.t_up_or_ftd
base = FT.setup.str.startswith("uar") & FT.e9_up & FT.e21_up & (FT.stop_atr <= 1)
rows = []
def show(lab, m, rc="r_close_s50"):
    e = ev(FT[base & m], rc); rows.append({"cut": lab, "exit": rc, **e}); print(f"{lab:58s} {fmt(e)}")
show("ANY market", np.ones(len(FT), bool))
show("old up-or-FTD", FT.t_up_or_ftd); show("old my_up", FT.t_my_up); show("old both (best)", FT.both)
for cfg in ("w", "w_novol", "w_125", "w_nopink", "w_dd", "w_true", "w_noupd", "w_novol_noupd"):
    s, q = at(f"{cfg}_SPY"), at(f"{cfg}_QQQ")
    print(f"--- {cfg}")
    for st_lab, sts in (("up|ftd", [UP, CONF]), ("ftd", [CONF]), ("up|ftd|trouble", [UP, CONF, TROUBLE]), ("trouble", [TROUBLE]), ("out|rally", [OUT, RALLY])):
        S, Q = np.isin(s, sts), np.isin(q, sts)
        show(f"{cfg} {st_lab} SPY or QQQ", S | Q); show(f"{cfg} {st_lab} both", S & Q)
        if st_lab == "up|ftd":
            show(f"{cfg} {st_lab} QQQ", Q); show(f"{cfg} {st_lab} SPY", S)
            show(f"{cfg} {st_lab} either & old my_up", (S | Q) & FT.t_my_up)
            show(f"{cfg} {st_lab} both & old my_up", (S & Q) & FT.t_my_up)
print("--- Webby MA checklist (stage >= k, bullish)")
for line in ("webby21", "webby50"):
    for k in (1, 2, 3):
        s, q = at(f"{line}_SPY") >= k, at(f"{line}_QQQ") >= k
        show(f"{line} stage>={k} SPY or QQQ", s | q); show(f"{line} stage>={k} both", s & q)
    for k in (1, 2, 3):
        s, q = at(f"{line}_SPY") <= -k, at(f"{line}_QQQ") <= -k
        show(f"{line} BEAR stage>={k} both (trade in it)", s & q)
print("--- combos")
wb = np.isin(at("w_SPY"), [UP, CONF]) | np.isin(at("w_QQQ"), [UP, CONF])
w21 = (at("webby21_SPY") >= 2) | (at("webby21_QQQ") >= 2)
show("w up|ftd either & webby21>=2 either", wb & w21)
show("w up|ftd either & webby21>=2 either & old both", wb & w21 & FT.both)
show("old both & webby21>=2 either", FT.both & w21)
show("old both & w up|ftd either", FT.both & wb)
print("--- overlay exits (sell at close when market turns), on old both and on w up|ftd either")
for gate_lab, g in (("old both", FT.both), ("w up|ftd either", wb), ("ANY", np.ones(len(FT), bool))):
    for rc in [c for c in FT.columns if c.startswith("r_ovl_")] + ["r_close_s50"]:
        show(f"{gate_lab} | exit {rc}", g, rc)
pd.DataFrame(rows).to_csv("web_an.csv", index=False)
