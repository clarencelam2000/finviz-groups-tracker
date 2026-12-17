import numpy as np, pandas as pd
FT = pd.read_pickle("lab_trades.pkl"); MK = pd.read_pickle("lab_market.pkl")
p = FT["j"].to_numpy() - 1
FT["both"] = FT.t_my_up & FT.t_up_or_ftd
FT["trouble_both"] = (MK["w_noupd_SPY"].to_numpy()[p] == 4) & (MK["w_noupd_QQQ"].to_numpy()[p] == 4)
base = FT.setup.str.startswith("uar") & FT.e9_up & FT.e21_up & (FT.stop_atr <= 1)
R = "r_close_s50"

def sim(d, rule, **kw):
    """Chronological: a trade's size is set at entry from trades that closed BEFORE its entry day
    (exit_j < j), in exit order. Returns size array."""
    d = d.sort_values(["j", "sym"]).reset_index(drop=True)
    ex_order = np.argsort(d["exit_j"].to_numpy(), kind="stable")
    exj = d["exit_j"].to_numpy()[ex_order]; rr = d[R].to_numpy()[ex_order]
    size = np.ones(len(d)); k = 0; closed = []
    streak = 0; reduced = False; eq = 0.0; eq_hist = []
    for i, (j, r_) in enumerate(zip(d["j"].to_numpy(), d[R].to_numpy())):
        while k < len(exj) and exj[k] < j:
            x = rr[k]; closed.append(x); k += 1
            streak = streak + 1 if x <= -0.5 else 0
            eq += x; eq_hist.append(eq)
            if rule == "streak":
                if streak >= kw["n"]: reduced = True
                if x >= kw.get("reset", 0.5): reduced = False
        if rule == "streak":
            size[i] = kw["cut"] if reduced else 1.0
        elif rule == "last_n":
            last = closed[-kw["n"]:]
            size[i] = kw["cut"] if len(last) == kw["n"] and np.mean(last) < kw.get("thr", 0) else 1.0
        elif rule == "eq_ma":
            h = eq_hist[-kw["n"]:]
            size[i] = kw["cut"] if len(h) == kw["n"] and eq < np.mean(h) else 1.0
        elif rule == "trouble":
            size[i] = kw["cut"] if d["trouble_both"].iat[i] else 1.0
    return d, size

def report(lab, d, size):
    r = d[R].to_numpy(); w = size
    o = np.argsort(d["exit_j"].to_numpy(), kind="stable")
    cum = np.cumsum((r * w)[o]); dd = (np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max()
    yr = pd.Series(r * w).groupby(d["year"].to_numpy()).sum()
    tot = (r * w).sum()
    print(f"{lab:44s} trades {len(d):5d} totalR {tot:7.0f} R/unit {tot / w.sum():+.2f} maxDD {dd:6.0f} tot/DD {tot / dd:4.1f} "
          f"reduced {100 * (w < 1).mean():4.1f}%  yrs: " + " ".join(f"{y % 100}:{v:+.0f}" for y, v in yr.items()))
    return dict(lab=lab, trades=len(d), totalR=tot, r_unit=tot / w.sum(), maxDD=dd, ratio=tot / dd, reduced=(w < 1).mean(), **{f"y{y}": v for y, v in yr.items()})

out = []
for mk, mm in (("both", FT.both), ("any", np.ones(len(FT), bool))):
    d0 = FT[base & mm].copy()
    print(f"===== market {mk}")
    d, s = sim(d0, "none"); out.append({"mkt": mk, **report("baseline (size 1)", d, s)})
    for n in (5, 10, 20, 40):
        for cut in (0.5, 0.25, 0.0):
            d, s = sim(d0, "streak", n=n, cut=cut); out.append({"mkt": mk, **report(f"{n} stops in a row -> {cut} until a 0.5R+ win", d, s)})
    for n in (20, 50, 100):
        for cut in (0.5, 0.0):
            d, s = sim(d0, "last_n", n=n, cut=cut); out.append({"mkt": mk, **report(f"last {n} closed avg R < 0 -> {cut}", d, s)})
    for n in (20, 50, 100):
        d, s = sim(d0, "eq_ma", n=n, cut=0.5); out.append({"mkt": mk, **report(f"equity < its {n}-trade avg -> 0.5", d, s)})
    for cut in (0.5, 0.0):
        d, s = sim(d0, "trouble", cut=cut); out.append({"mkt": mk, **report(f"Webster trouble (both) -> {cut}", d, s)})
pd.DataFrame(out).to_csv("throttle.csv", index=False)
