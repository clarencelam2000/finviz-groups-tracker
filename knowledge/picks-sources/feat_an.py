import json
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path("/tmp/claude-0/s/157379002292/scratchpad")
FT = pd.read_pickle(OUT / "feat_trades.pkl")
R = "r_close_s50"
FT["uar"] = FT["setup"].str.startswith("uar")
FT["trend"] = FT["e9_up"] & FT["e21_up"]
FT["both"] = FT["t_my_up"] & FT["t_up_or_ftd"]
FEATS = [c for c in FT.columns if c not in ("sym", "j", "setup", "date", "e9_up", "e21_up", "year", "industry", "uar", "trend", "both",
                                             "h_close_s50", "w_close_s50") and not c.startswith("r_") and not c.startswith("t_")]


def auc(x, y):
    """P(feature of a big winner > feature of a stopped loser)."""
    ok = ~np.isnan(x)
    x, y = x[ok], y[ok]
    pos, neg = x[y == 1], x[y == 0]
    if len(pos) < 30 or len(neg) < 30:
        return np.nan
    r = pd.Series(np.r_[pos, neg]).rank().to_numpy()
    return (r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def quint(df, f, q=5):
    x = df[f]
    ok = x.notna()
    if ok.sum() < 200:
        return None
    try:
        b = pd.qcut(x[ok].rank(method="first"), q, labels=False)
    except ValueError:
        return None
    d = df[ok].assign(b=b.to_numpy())
    g = d.groupby("b").agg(lo=(f, "min"), hi=(f, "max"), n=(R, "size"), exp=(R, "mean"),
                           big=(R, lambda r: (r >= 5).mean() * 100), win=(R, lambda r: (r > 0).mean() * 100))
    h1 = d[d.year <= 2021].groupby("b")[R].mean(); h2 = d[d.year >= 2022].groupby("b")[R].mean()
    g["h1"] = h1; g["h2"] = h2
    return g.round(2)


res = {}
for lab, m in (("top20_all", np.ones(len(FT), bool)), ("top20_uar", FT["uar"].to_numpy()),
               ("best_rule_any_mkt", (FT.setup == "uar_pdl") & FT.trend & (FT.stop_atr <= 1)),
               ("uar_trend_cap1_both", FT.uar & FT.trend & (FT.stop_atr <= 1) & FT.both)):
    d = FT[m]
    y = np.where(d[R] >= 5, 1, np.where(d[R] <= -0.8, 0, -1))
    sel = y >= 0
    rows = []
    for f in FEATS:
        x = d[f].to_numpy(dtype=float)
        a = auc(x[sel], y[sel])
        q = quint(d, f)
        if q is None:
            continue
        spread = q["exp"].iloc[-1] - q["exp"].iloc[0]
        same_sign = np.sign(q["h1"].iloc[-1] - q["h1"].iloc[0]) == np.sign(q["h2"].iloc[-1] - q["h2"].iloc[0])
        rows.append({"feature": f, "auc_big_vs_stop": round(a, 3), "q1_exp": q["exp"].iloc[0], "q5_exp": q["exp"].iloc[-1],
                     "spread": round(spread, 2), "halves_agree": bool(same_sign),
                     "best_q": int(q["exp"].idxmax()) + 1, "best_q_exp": q["exp"].max(),
                     "med_winners": round(float(np.nanmedian(x[y == 1])), 2), "med_stopped": round(float(np.nanmedian(x[y == 0])), 2)})
        res.setdefault("quint", {}).setdefault(lab, {})[f] = q.reset_index().to_dict("records")
    D = pd.DataFrame(rows)
    D["dist"] = (D["auc_big_vs_stop"] - 0.5).abs()
    D = D.sort_values("dist", ascending=False)
    D.to_csv(OUT / f"feat_rank_{lab}.csv", index=False)
    res.setdefault("rank", {})[lab] = D.to_dict("records")
    res.setdefault("labels", {})[lab] = {"n": int(len(d)), "big": int((y == 1).sum()), "stopped": int((y == 0).sum()), "exp": round(float(d[R].mean()), 3)}
(OUT / "feat.json").write_text(json.dumps(res, default=str))
for lab in res["rank"]:
    print("==", lab, res["labels"][lab])
    print(pd.DataFrame(res["rank"][lab])[["feature", "auc_big_vs_stop", "q1_exp", "q5_exp", "best_q", "best_q_exp", "halves_agree", "med_winners", "med_stopped"]].head(22).to_string(index=False))
