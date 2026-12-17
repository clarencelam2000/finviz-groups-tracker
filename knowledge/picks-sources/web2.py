import numpy as np, pandas as pd
from evlib import ev, fmt
FT = pd.read_pickle("lab_trades.pkl"); MK = pd.read_pickle("lab_market.pkl")
p = FT["j"].to_numpy() - 1
at = lambda c: MK[c].to_numpy()[p]
UP, OUT, RALLY, CONF, TROUBLE = 0, 1, 2, 3, 4
FT["both"] = FT.t_my_up & FT.t_up_or_ftd
base = FT.setup.str.startswith("uar") & FT.e9_up & FT.e21_up & (FT.stop_atr <= 1)
rows = []
def show(lab, m, rc="r_close_s50"):
    e = ev(FT[base & m], rc); rows.append({"cut": lab, **e}); print(f"{lab:62s} {fmt(e)}")
one = np.ones(len(FT), bool)
show("ANY", one); show("old both", FT.both)
for cfg in ("w", "w_novol", "w_noupd", "w_novol_noupd", "w_true", "w_125"):
    s, q = at(f"{cfg}_SPY"), at(f"{cfg}_QQQ")
    tb, te = (s == TROUBLE) & (q == TROUBLE), (s == TROUBLE) | (q == TROUBLE)
    show(f"{cfg}: not trouble in both", ~tb); show(f"{cfg}: not trouble in either", ~te)
    show(f"{cfg}: QQQ not trouble", q != TROUBLE)
    show(f"{cfg}: old both & not trouble in either", FT.both & ~te)
    show(f"{cfg}: old both & not trouble both", FT.both & ~tb)
    show(f"{cfg}: (old both | out/rally both) & not trouble either", (FT.both | (np.isin(s, [OUT, RALLY]) & np.isin(q, [OUT, RALLY]))) & ~te)
# state by year for the out/rally-both bucket
s, q = at("w_SPY"), at("w_QQQ"); orb = np.isin(s, [OUT, RALLY]) & np.isin(q, [OUT, RALLY])
d = FT[base & orb]; print("out/rally both by year:", d.groupby("year")["r_close_s50"].agg(["mean", "size"]).round(2).T.to_string())
d = FT[base & FT.both]; print("old both by year:", d.groupby("year")["r_close_s50"].agg(["mean", "size"]).round(2).T.to_string())
nt = ~(((at("w_novol_noupd_SPY") == TROUBLE) | (at("w_novol_noupd_QQQ") == TROUBLE)))
d = FT[base & nt]; print("not trouble (novol_noupd) by year:", d.groupby("year")["r_close_s50"].agg(["mean", "size"]).round(2).T.to_string())
pd.DataFrame(rows).to_csv("web2.csv", index=False)
