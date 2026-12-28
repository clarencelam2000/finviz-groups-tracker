"""early.py (step 7): does VARS find leaders earlier or better than RS? Weekly rows that pass the live early-leaders gate (RS 40-89, no RS 90
in 63 sessions, liquid; scripts/early_leaders_hold/signals.py) on the dated universe.
 1. each measure alone: AUC and top-tenth lift for "doubles within a year" and "reaches RS 90 within 63 sessions", and next-year excess
 2. inside the live list (5-6 of six points): thirds by each VARS measure
 3. added to the six inputs in a yearly walk-forward model: does the AUC / top-tenth lift move?
 4. how early: for RS 90+ starts that doubled, sessions from the first top-tenth reading to the first RS 90 day; and how often such a first
    reading was right
Rerun: python3 -I early.py  (~2 min) -> $VOUT/early_*.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ev import *  # noqa: F403

MS = dict(RS="rk_rs", js50="rk_js50", v126="rk_v126", v189="rk_v189", pct126="rk_pct126", days126="fin_days126", plain126="fin_plain126", js_slope="rk_js_slope", chg21="rk_chg21", roc126="rk_roc126", atrp="rk_atrp")

if __name__ == "__main__":
    pts, RS = np.asarray(feat("pts")), np.asarray(feat("RS"))
    g = np.arange(t0, T - 2, 5)
    a, j = np.nonzero(pts[g] >= 0)
    d = add(rows(g[a], j), **MS)
    d["pts"] = pts[d.t, d.j]
    for k in ("RS", "vol", "off", "rsl", "rise", "peers", "grs"):
        d["i_" + k] = np.asarray(feat(k)[d.t, d.j]).astype(float)
    r90 = pd.DataFrame((RS >= 90)[::-1]).rolling(63, min_periods=1).max().to_numpy()[::-1]
    d["to90"] = np.where(d.t + 64 < T, r90[np.minimum(d.t + 1, T - 1), d.j], np.nan) * 100
    d["dt"] = (d.dbl > 0).where(d.dbl.notna())
    res = []
    for k in MS:
        x = d[k]
        q = d.groupby("t")[k].rank(pct=True)
        r = dict(measure=k, auc_double=auc(x, d.dbl), auc_to90=auc(x, d.to90))
        for c in ("dbl", "to90", "x126", "x252", "R_pl_s50", "R_ur_s50", "dn30"):
            r["top10_" + c] = d[q > .9][c].mean()
            r["all_" + c] = d[c].mean()
        for e, f in d.groupby("era", observed=True):
            r[f"auc_{e}"] = auc(f[k], f.dbl)
        res.append(r)
    R = pd.DataFrame(res)
    tab(R[["measure", "auc_double", "auc_to90"] + [f"auc_{e}" for e in ERAS] + [c for c in R if c.startswith("top10_")]])
    print("everyone in the gate:", R.iloc[0][[c for c in R if c.startswith("all_")]].astype(float).round(2).to_dict(), "n", len(d))
    R.to_csv(VOUT / "early_measures.csv", index=False)
    print("\nthe live list (5-6 points), thirds by each measure: high minus low")
    f = d[d.pts >= 5]
    o = []
    for k in MS:
        q = f.groupby("t")[k].rank(pct=True)
        n = f.groupby("t")[k].transform("size") >= 6
        h, lo = f[n & (q > 2 / 3)], f[n & (q <= 1 / 3)]
        o.append(dict(measure=k, n=len(h), **(h[OUT].mean() - lo[OUT].mean()), hi_x252=h.x252.mean(), lo_x252=lo.x252.mean(), hi_dbl=h.dbl.mean(), lo_dbl=lo.dbl.mean(), **{f"x126_{e}": h[h.era == e].x126.mean() - lo[lo.era == e].x126.mean() for e in ERAS}))
    tab(o)
    pd.DataFrame(o).to_csv(VOUT / "early_in_list.csv", index=False)
    print("\nwalk-forward model (LightGBM, trained on years before, 252-session gap), label = doubles within a year")
    import lightgbm as lgb
    base = ["i_RS", "i_vol", "i_off", "i_rsl", "i_rise", "i_peers"]
    sets = {"six live inputs": base, "RS inputs swapped for VARS": ["i_vol", "i_off", "i_peers", "v126", "days126", "chg21"], "six + VARS": base + ["v126", "v189", "days126", "pct126", "js50", "chg21"], "six + unadjusted twins": base + ["roc126", "plain126"]}
    P = {k: np.full(len(d), np.nan) for k in sets}
    y = d.dbl.to_numpy() / 100
    for yr in range(2008, 2026):
        cut = dates.searchsorted(pd.Timestamp(f"{yr}-01-01")) - 253
        tr = ((d.t < cut) & np.isfinite(y)).to_numpy()
        te = ((d.yr == yr) & np.isfinite(y)).to_numpy()
        for k, c in sets.items():
            m = lgb.LGBMClassifier(n_estimators=150, num_leaves=15, learning_rate=.05, min_child_samples=400, subsample=.7, subsample_freq=1, colsample_bytree=.7, n_jobs=4, verbose=-1, random_state=1)
            P[k][te] = m.fit(d.loc[tr, c], y[tr]).predict_proba(d.loc[te, c])[:, 1]
    o = []
    for k in sets:
        d["p"] = P[k]
        z = d[d.p.notna()]
        q = z.groupby("t").p.rank(pct=True)
        by = [auc(f.p, f.dbl) for _, f in z.groupby("yr")]
        o.append(dict(inputs=k, auc=auc(z.p, z.dbl), auc_by_year=np.nanmean(by), top10_dbl=z[q > .9].dbl.mean(), all_dbl=z.dbl.mean(), top10_x252=z[q > .9].x252.mean(), all_x252=z.x252.mean(), top10_dn30=z[q > .9].dn30.mean()))
        P[k + "_y"] = by
    tab(o, 3)
    print("years six + VARS beats six on AUC:", int(np.sum(np.array(P["six + VARS_y"]) > np.array(P["six live inputs_y"]))), "of", len(P["six live inputs_y"]))
    pd.DataFrame(o).to_csv(VOUT / "early_model.csv", index=False)
    print("\nhow early")
    liq = np.asarray(feat("liq"))
    L = np.where(liq, RS >= 90, False)
    prev = np.vstack([np.zeros((1, N)), pd.DataFrame(np.where(np.isfinite(RS), RS >= 90, 0).astype(np.float32)).rolling(63, min_periods=1).max().to_numpy()[:-1]])
    st = L & (prev < 1)
    st[:t0] = False
    s = rows(*np.nonzero(st))
    o = []
    for k, fk in (("RS (first top-tenth night)", "rk_rs"), ("VARS 50 (JS)", "rk_js50"), ("VARS 126", "rk_v126"), ("VARS 189", "rk_v189"), ("VARS % 126", "rk_pct126"), ("plain 50-session return", None), ("plain 126-session return", "rk_roc126")):
        X = np.asarray(w(fk)) if fk else pct_rank(__import__("variants").get("roc_50"), liq)
        z = X >= .9
        lead_ = np.array([(b - (b - 126 + np.flatnonzero(z[b - 126:b + 1, jj])[0])) if z[b - 126:b + 1, jj].any() else np.nan for b, jj in zip(s.t, s.j)])
        big = s.dbl.to_numpy() > 0
        p2 = np.vstack([np.zeros((1, N)), pd.DataFrame(z.astype(np.float32)).rolling(63, min_periods=1).max().to_numpy()[:-1]])
        fresh = z & (p2 < 1) & (prev < 1) & liq & (RS < 90)
        fresh[:t0] = False
        f = rows(*np.nonzero(fresh))
        f["to90"] = np.where(f.t + 127 < T, np.array([(RS[a:a + 127, b] >= 90).any() for a, b in zip(f.t, f.j)]), np.nan) * 100
        o.append(dict(measure=k, starts_that_doubled=int(big.sum()), seen_before=np.isfinite(lead_[big]).mean() * 100, median_sessions_early=np.nanmedian(lead_[big]), first_signals=len(f), reached_RS90=f.to90.mean(), dbl=f.dbl.mean(), x126=f.x126.mean(), R_pl=f.R_pl_s50.mean(), dn30=f.dn30.mean()))
    tab(o)
    pd.DataFrame(o).to_csv(VOUT / "early_lead_time.csv", index=False)
