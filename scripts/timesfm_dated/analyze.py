"""analyze.py — TimesFM dated retest: doses, head-to-heads, slices, top-K, walk-forward, mid-trade (TFM-DATED). Ours.
Input $OUT/ev_tf.parquet. Output $OUT/results/*.csv and $OUT/results/summary.md.
Main trade read: R with the stop 0.1 ATR under the entry-day low (his) and the 3-ATR chandelier exit (ours), 120-session cap.
Fifths are ranked within each calendar month (what a live list can do) unless a table says pooled. Shuffle share = 200
permutations within month, seed 7 (footnote only, working agreement rule 17).
"""
import os, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
OUT = Path(os.environ.get("OUT", "/tmp/tfmdated/out")); RES = OUT / "results"; RES.mkdir(exist_ok=True)
E = pd.read_parquet(OUT / "ev_tf.parquet")
E["month"] = E.date.dt.to_period("M"); E["week"] = E.date.dt.to_period("W")
vix = pd.read_csv(os.environ.get("VIX", "/tmp/tfmdated/vix_only.csv"), index_col=0, parse_dates=True).iloc[:, 0]
E["vix"] = vix.reindex(E.date).to_numpy()
ERA = [(2003, 2007), (2008, 2009), (2010, 2014), (2015, 2019), (2020, 2022), (2023, 2026)]
E["era"] = pd.cut(E.year, [2002, 2007, 2009, 2014, 2019, 2022, 2026], labels=[f"{a}-{b % 100:02d}" for a, b in ERA])
MAIN = "r_a_chand3"
LOG = []
def say(*a):
    s = " ".join(str(x) for x in a); LOG.append(s); print(s)

def stats(d, r=MAIN):
    x = d[r].dropna(); dd = d.loc[x.index, r.replace("r_", "days_")]
    if len(x) < 20: return {}
    w = x[x > 0]; l = x[x <= 0]
    return dict(n=len(x), R=x.mean(), med=x.median(), win=(x > 0).mean(), avgW=w.mean(), avgL=l.mean(),
                pf=w.sum() / max(-l.sum(), 1e-9), s5=(x >= 5).mean(), s10=(x >= 10).mean(), cap10=x.clip(upper=10).mean(),
                cap5=x.clip(upper=5).mean(), top10=x.nlargest(10).sum() / max(w.sum(), 1e-9), days=dd.mean(),
                Rpm=x.sum() / max(dd.sum(), 1) * 21, d120=d.loc[x.index, "r_a_d120"].mean(), a50=d.loc[x.index, "r_a_a50"].mean(),
                old50=d.loc[x.index, "r_a_old50"].mean(), xs60=d.xs_qqq60.mean(), xs126=d.xs_qqq126.mean(),
                dbl=d.double252.mean(), fell30=d.fell30_252.mean(), sq3=d.squat3.mean(), race=d.race1.mean())

def fifth(d, col, within="month"):
    x = d[col]
    if within:
        rk = x.groupby(d[within]).rank(pct=True, method="first")
    else:
        rk = x.rank(pct=True, method="first")
    return np.ceil(rk * 5).clip(1, 5)

def dose(d, col, within="month", r=MAIN):
    d = d[d[col].notna()]
    f = fifth(d, col, within)
    rows = {int(k): stats(g, r) for k, g in d.groupby(f)}
    return pd.DataFrame(rows).T

def spread(T, m="cap10"):
    return T.loc[5, m] - T.loc[1, m] if (1 in T.index and 5 in T.index and m in T) else np.nan

def shuffle_share(d, col, m=MAIN, B=200):
    d = d[d[col].notna() & d[m].notna()]
    y = d[m].clip(upper=10).to_numpy(); f = fifth(d, col).to_numpy(); obs = y[f == 5].mean() - y[f == 1].mean()
    rng = np.random.default_rng(7); grp = d.month.astype(str).to_numpy(); cnt = 0
    idx = pd.Series(np.arange(len(d))).groupby(grp).apply(list).tolist()
    for _ in range(B):
        perm = np.empty(len(d), int)
        for ix in idx: perm[ix] = rng.permutation(ix)
        fp = f[perm]; s = y[fp == 5].mean() - y[fp == 1].mean()
        cnt += abs(s) >= abs(obs)
    return cnt / B

GROUPS = {"leader U&R (15%)": E.setup == "lb15_ur", "leader PDH (15%)": E.setup == "lb15_pdh", "leader PDH (10%)": E.setup == "lb10_pdh",
          "all leader breaks": E.setup.str.startswith("lb"), "breakout 52w": E.setup == "bo52", "21EMA U&R": E.setup == "e21ur",
          "21EMA tag": E.setup == "tag21", "early leaders": E.setup == "early"}
TF = [c for c in E.columns if c.startswith(("e_", "d2_", "d3_"))]
PLAIN = ["atrpct", "rs21", "rs63", "rs126", "rs", "depth", "ext21", "ext50", "beta60", "corr60", "relvol", "vars126", "risk_atr_a",
         "mcap", "dv50", "peer_rs", "greens", "ret5", "ret20", "vix", "breadth200"]

# ---------- 1. plain baselines ----------
rows = []
for gname, m in GROUPS.items():
    for sl, mm in [("2003-26", True), ("2016-26", E.year >= 2016), ("2021-26", E.year >= 2021), ("2003-15", E.year <= 2015)]:
        s = stats(E[m & mm]); s.update(group=gname, years=sl); rows.append(s)
    for r in ["r_a_old50", "r_a_a50", "r_a_a21", "r_a_d20", "r_a_d60", "r_a_d120", "r_b_chand3"]:
        s = stats(E[m], r); rows.append(dict(group=gname, years="2003-26 exit " + r, R=s.get("R"), cap10=s.get("cap10"), days=s.get("days"), Rpm=s.get("Rpm")))
B = pd.DataFrame(rows); B.to_csv(RES / "baselines.csv", index=False)

# ---------- 2. doses for every read, TF and plain, per group ----------
recs = []
def add_dose(gname, d, col, tag, sl):
    T = dose(d, col)
    if len(T) < 5: return None
    rec = dict(group=gname, read=col, kind=tag, years=sl, n=int(T.n.sum()))
    for m in ["R", "cap10", "s5", "win", "med", "d120", "a50", "old50", "xs60", "xs126", "dbl", "fell30", "days", "Rpm", "sq3"]:
        for k in range(1, 6): rec[f"{m}_{k}"] = T.loc[k, m] if k in T.index else np.nan
    rec["spread_cap10"] = spread(T, "cap10"); rec["spread_d120"] = spread(T, "d120")
    rec["mono_cap10"] = int(np.all(np.diff(T.cap10.values) >= 0) or np.all(np.diff(T.cap10.values) <= 0))
    recs.append(rec); return T
for gname, m in GROUPS.items():
    for sl, mm in [("2003-26", True), ("2016-26", E.year >= 2016), ("2003-15", E.year <= 2015), ("2021-26", E.year >= 2021)]:
        d = E[m & mm]
        for col in TF + PLAIN:
            if d[col].notna().sum() >= 500: add_dose(gname, d, col, "tf" if col in TF else "plain", sl)
D = pd.DataFrame(recs); D.to_csv(RES / "doses.csv", index=False)
say("doses", len(D))

# ---------- 3. era / universe / regime slices for key reads ----------
KEY = ["e_logrs256_q10", "e_logrs256_fc20", "e_logrs256_width", "e_logrs256_skew", "e_logrs256_emin10", "e_logrs256_v25_skew", "e_logatr128_fc20", "e_logatr128_width", "e_logrs256_v25_q10",
       "e_logrs256_v25_width", "e_relvol128_fc20", "e_ext128_fc20", "e_logrs512h60_fc60", "e_logrs512h60_width60", "d3_logrs256_fc20",
       "d3_logrs256_q10", "atrpct", "rs21", "depth", "ext50"]
SL = {**{f"era {a}-{b}": E.year.between(a, b) for a, b in ERA},
      "cap 5B+": E.mcap >= 5e9, "cap 10B+": E.mcap >= 10e9, "cap 25B+": E.mcap >= 25e9, "dv 50M+": E.dv50 >= 50e6, "dv 100M+": E.dv50 >= 100e6,
      "price 10+": E.price >= 10, "cap 10B+ 2016-26": (E.mcap >= 10e9) & (E.year >= 2016), "QQQ above 200": E.qqq_above200,
      "QQQ below 200": ~E.qqq_above200, "washout on": E.washout, "VIX < 16": E.vix < 16, "VIX 16-22": E.vix.between(16, 22), "VIX > 22": E.vix > 22,
      "above 50SMA": E.above50, "below 50SMA": ~E.above50}
rows = []
for gname, m in GROUPS.items():
    for col in KEY:
        if col not in E: continue
        for sname, mm in SL.items():
            d = E[m & mm & E[col].notna()]
            if len(d) < 300: continue
            T = dose(d, col)
            if len(T) < 5: continue
            rows.append(dict(group=gname, read=col, slice=sname, n=len(d), R1=T.loc[1, "R"], R5=T.loc[5, "R"], cap1=T.loc[1, "cap10"], cap5=T.loc[5, "cap10"],
                             spread_cap10=spread(T), d120_1=T.loc[1, "d120"], d120_5=T.loc[5, "d120"], xs126_1=T.loc[1, "xs126"], xs126_5=T.loc[5, "xs126"]))
S = pd.DataFrame(rows); S.to_csv(RES / "slices.csv", index=False)
# by-year spreads
rows = []
for gname, m in GROUPS.items():
    for col in KEY:
        if col not in E: continue
        for y, d in E[m & E[col].notna()].groupby("year"):
            if len(d) < 100: continue
            T = dose(d, col)
            if len(T) == 5: rows.append(dict(group=gname, read=col, year=y, n=len(d), spread_cap10=spread(T), spread_d120=spread(T, "d120")))
Y = pd.DataFrame(rows); Y.to_csv(RES / "by_year.csv", index=False)

# ---------- 4. does TimesFM add on top of plain features? ----------
from sklearn.linear_model import LinearRegression
CTRL = ["atrpct", "rs21", "rs126", "depth", "ext50", "beta60", "relvol", "risk_atr_a"]
rows = []
for gname, m in GROUPS.items():
    d0 = E[m]
    for col in [c for c in KEY if c in TF]:
        d = d0[d0[col].notna()].copy()
        if len(d) < 1000: continue
        rk = lambda c: d[c].groupby(d.month).rank(pct=True)
        Xc = pd.concat([rk(c).fillna(0.5) for c in CTRL], axis=1).to_numpy(); y = rk(col).to_numpy()
        d["resid"] = y - LinearRegression().fit(Xc, y).predict(Xc)
        T = dose(d, "resid")
        r2 = LinearRegression().fit(Xc, y).score(Xc, y)
        rec = dict(group=gname, read=col, n=len(d), r2_plain=r2, resid_cap1=T.loc[1, "cap10"], resid_cap5=T.loc[5, "cap10"], resid_spread=spread(T),
                   resid_d120_1=T.loc[1, "d120"], resid_d120_5=T.loc[5, "d120"])
        for t_, dd in d.groupby(pd.qcut(d.atrpct.rank(method="first"), 3, labels=["calm", "mid", "wild"])):
            TT = dose(dd, col); rec[f"atr_{t_}_spread"] = spread(TT)
        for t_, dd in d.groupby(d.above50):
            TT = dose(dd, col); rec[f"above50_{t_}_spread"] = spread(TT)
        rows.append(rec)
INC = pd.DataFrame(rows); INC.to_csv(RES / "incremental.csv", index=False)

# ---------- 5. fewer, better entries: top K a week, direction learned on 2003-15 ----------
rows = []
for gname, m in GROUPS.items():
    d0 = E[m]
    for col in [c for c in KEY if c in d0 and d0[c].notna().sum() > 1000] + ["random"]:
        if col == "random":
            d = d0.copy(); d["random"] = np.random.default_rng(7).random(len(d)); sign = 1
        else:
            d = d0[d0[col].notna()]
            Ttr = dose(d[d.year <= 2015], col); sign = 1 if Ttr.loc[5, "cap10"] >= Ttr.loc[1, "cap10"] else -1
        sc = d[col] * sign
        for K in (3, 5, 10):
            pick = sc.groupby(d.week).rank(ascending=False, method="first") <= K
            for sl, mm in [("2016-26", d.year >= 2016), ("2003-15", d.year <= 2015), ("2021-26", d.year >= 2021)]:
                a = stats(d[mm]); p = stats(d[mm & pick])
                if not p: continue
                rows.append(dict(group=gname, read=col, sign=sign, K=K, years=sl, n_all=a["n"], n_pick=p["n"], R_all=a["R"], R_pick=p["R"],
                                 cap_all=a["cap10"], cap_pick=p["cap10"], s5_all=a["s5"], s5_pick=p["s5"], win_pick=p["win"], d120_all=a["d120"], d120_pick=p["d120"],
                                 xs126_all=a["xs126"], xs126_pick=p["xs126"], fell30_all=a["fell30"], fell30_pick=p["fell30"], Rpm_all=a["Rpm"], Rpm_pick=p["Rpm"]))
TK = pd.DataFrame(rows); TK.to_csv(RES / "topk.csv", index=False)

# ---------- 6. walk-forward: plain vs plain + TimesFM, fit 2003-15, test 2016-26 ----------
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
rows = []
PF = ["atrpct", "rs21", "rs63", "rs126", "rs", "depth", "ext21", "ext50", "beta60", "corr60", "relvol", "vars126", "risk_atr_a", "peer_rs", "greens", "ret5", "ret20", "vix", "breadth200"]
for gname, m in GROUPS.items():
    d = E[m].copy()
    tf = [c for c in ["e_logrs256_q10", "e_logrs256_fc20", "e_logrs256_width", "e_logrs256_skew", "e_logrs256_emin10", "e_logatr128_fc20", "e_logatr128_width"] if c in d]
    tr, te = d[d.year <= 2015], d[d.year >= 2016]
    if len(tr) < 2000: continue
    y = (tr[MAIN] >= 5).astype(int)
    for name, feats in [("plain", PF), ("plain+TimesFM", PF + tf), ("TimesFM only", tf)]:
        clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=100, random_state=7).fit(tr[feats], y)
        te_ = te.copy(); te_["p"] = clf.predict_proba(te[feats])[:, 1]
        from sklearn.metrics import roc_auc_score
        auc = roc_auc_score((te[MAIN] >= 5).astype(int), te_.p)
        T = dose(te_, "p")
        pick = te_.p.groupby(te_.week).rank(ascending=False, method="first") <= 5
        p5 = stats(te_[pick])
        rows.append(dict(group=gname, model=name, auc=auc, cap1=T.loc[1, "cap10"], cap5=T.loc[5, "cap10"], s5_1=T.loc[1, "s5"], s5_5=T.loc[5, "s5"],
                         R5=T.loc[5, "R"], d120_5=T.loc[5, "d120"], xs126_5=T.loc[5, "xs126"], top5wk_R=p5["R"], top5wk_cap=p5["cap10"], top5wk_s5=p5["s5"],
                         all_cap=stats(te)["cap10"], all_s5=stats(te)["s5"]))
WF = pd.DataFrame(rows); WF.to_csv(RES / "walkforward.csv", index=False)
# which plain features carry the walk-forward model (permutation on the 2016-26 test set, drop in AUC)
from sklearn.inspection import permutation_importance
from sklearn.metrics import make_scorer, roc_auc_score
rows = []
for gname in ["all leader breaks", "leader PDH (15%)", "early leaders"]:
    d = E[GROUPS[gname]]; tr, te = d[d.year <= 2015], d[d.year >= 2016]
    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=100, random_state=7).fit(tr[PF], (tr[MAIN] >= 5).astype(int))
    pi = permutation_importance(clf, te[PF], (te[MAIN] >= 5).astype(int), scoring="roc_auc", n_repeats=3, random_state=7)
    for f, v in zip(PF, pi.importances_mean): rows.append(dict(group=gname, feature=f, auc_drop=v))
pd.DataFrame(rows).sort_values(["group", "auc_drop"], ascending=[True, False]).to_csv(RES / "wf_importance.csv", index=False)
# distillation: can plain features copy the TimesFM rank?
rows = []
for gname in ["all leader breaks", "early leaders", "breakout 52w"]:
    d = E[GROUPS[gname]].copy()
    for col in [c for c in ["e_logrs256_q10", "e_logrs256_width", "e_logatr128_fc20"] if c in d]:
        dd = d[d[col].notna()]; tr, te = dd[dd.year <= 2015].copy(), dd[dd.year >= 2016].copy()
        yt = tr[col].groupby(tr.month).rank(pct=True);
        reg = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=7).fit(tr[PF], yt)
        te["distilled"] = reg.predict(te[PF]); ye = te[col].groupby(te.month).rank(pct=True)
        r2 = 1 - ((ye - te.distilled) ** 2).sum() / ((ye - ye.mean()) ** 2).sum()
        T1, T2 = dose(te, col), dose(te, "distilled")
        rows.append(dict(group=gname, read=col, r2_test=r2, tf_spread=spread(T1), distilled_spread=spread(T2), tf_d120_spread=spread(T1, "d120"), distilled_d120_spread=spread(T2, "d120")))
DI = pd.DataFrame(rows); DI.to_csv(RES / "distill.csv", index=False)

# ---------- 7. mid-trade, held trades only ----------
rows = []
for lv in (2, 5):
    for gname, m in GROUPS.items():
        for col in [f"m{lv}_logrs256_width", f"m{lv}_logrs256_fc20", f"m{lv}_logrs256_q10", f"m{lv}_logatr128_fc20", f"m{lv}_logatr128_width"]:
            if col not in E: continue
            for ex in ["chand3", "d120", "a50"]:
                held = m & E[col].notna() & (E[f"days_a_{ex}"] > E[f"touch{lv}"])
                d = E[held].copy(); d["rem"] = d[f"r_a_{ex}"] - lv; d["remc"] = d.rem.clip(upper=10); d["rem5"] = (d.rem >= 5).astype(float)
                if len(d) < 300: continue
                f = fifth(d, col, None)
                g = d.groupby(f)
                rows.append(dict(level=lv, group=gname, read=col, exit=ex, n=len(d), **{f"rem_{int(k)}": v for k, v in g.rem.mean().items()},
                                 **{f"capRem_{int(k)}": v for k, v in g.remc.mean().items()}, **{f"s5more_{int(k)}": v for k, v in g.rem5.mean().items()},
                                 **{f"atr_{int(k)}": v for k, v in g.atrpct.mean().items()}))
MT = pd.DataFrame(rows); MT.to_csv(RES / "midtrade.csv", index=False)

# ---------- 8. survivor names vs the rest (2018-26) ----------
try:
    surv = set(pd.read_csv("/tmp/tfm4chk/swf.csv.gz", usecols=["ticker"]).ticker.unique())
    rows = []
    for gname, m in GROUPS.items():
        for col in [c for c in ["e_logrs256_q10", "e_logrs256_width", "e_logatr128_fc20", "atrpct"] if c in E]:
            for lab, mm in [("in PR 738 list", E.ticker.isin(surv)), ("not in PR 738 list", ~E.ticker.isin(surv))]:
                d = E[m & mm & (E.year >= 2018) & E[col].notna()]
                if len(d) < 500: continue
                T = dose(d, col); s = stats(d)
                rows.append(dict(group=gname, read=col, names=lab, n=len(d), plainR=s["R"], plain_cap=s["cap10"], cap1=T.loc[1, "cap10"], cap5=T.loc[5, "cap10"], spread=spread(T),
                                 d120_1=T.loc[1, "d120"], d120_5=T.loc[5, "d120"]))
    SV = pd.DataFrame(rows); SV.to_csv(RES / "survivor_split.csv", index=False)
except Exception as e:
    say("survivor split skipped", e)

# ---------- 9. shuffle footnotes for the key reads (headline groups, 2003-26) ----------
rows = []
for gname in ["leader U&R (15%)", "leader PDH (15%)", "all leader breaks", "early leaders", "breakout 52w", "21EMA U&R"]:
    for col in [c for c in ["e_logrs256_q10", "e_logrs256_width", "e_logatr128_fc20", "atrpct"] if c in E]:
        d = E[GROUPS[gname] & E[col].notna()]
        if len(d) > 1000: rows.append(dict(group=gname, read=col, shuffle_share=shuffle_share(d, col, B=100)))
pd.DataFrame(rows).to_csv(RES / "shuffles.csv", index=False)
say("done")
