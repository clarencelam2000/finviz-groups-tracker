"""analyze_opt2.py — option 2 EARLY EMERGENCE analysis (leader-greens, 2026-12-24). Every choice here is OURS.

Reads events.parquet + lib.parquet (build_opt2.py). Writes into /mnt/project-files/leader-greens/opt2/:
  base_rates.csv, feature_scan.csv (AUC overall + inside RS buckets + RS-controlled; per-date rank IC), wf_*.json
  (walk-forward LightGBM: RS-only vs all vs all-minus-RS-like), ranking.csv (precision@k by year/tape), r_*.csv
  (through-entry R, flagged vs same-bucket control, stop-width, exits), wait_cost.csv, hill_climb.json, points.json,
  modelbook.csv, portfolio.json, results.json (everything the REPORT cites).
Rerun: python3 -I /mnt/project-files/leader-greens/opt2/analyze_opt2.py   (after build_opt2.py)
"""
import json
import sys
import time
import warnings

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

warnings.filterwarnings("ignore")
OUT = Path("/mnt/project-files/leader-greens/opt2")
KEYS = {"t", "j", "date", "ticker", "fwd_avail", "year", "half", "tape", "bucket", "rs5"}
OUTP = ("lbl_", "y_", "E0_", "E1_", "E2_", "E3_", "E4_", "E5_", "wf_", "score_")
MAIN_R = "E1_R_st_01atr_daylow_x_s50"
LABELS = ["lbl_leader63", "lbl_big", "lbl_rs90_63"]
CONT = ["y_xs_univ63", "y_xs_univ126", "y_mfe252", "y_xs_leaders126"]
RS_ONLY = ["rs", "rs_chg5", "rs_chg10", "rs_chg21", "rs_chg63", "rs_max21", "rs_max63", "rs_min21", "rs_min63", "rs_rank",
           "ret63", "ret126", "ret189", "ret252"]
T0 = time.time()
RES = {}


def log(*a):
    print(round(time.time() - T0), *a, flush=True)


def load():
    df = pd.read_parquet(OUT / "events.parquet")
    lb = pd.read_parquet(OUT / "lib.parquet")
    df = pd.concat([df, lb], axis=1)
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df.date.dt.year
    df["half"] = np.where(df.year <= 2021, 1, 2)
    df["tape"] = np.where(df.qqq_d200 > 0, "up", "down")
    df["bucket"] = pd.cut(df.rs, [39, 59, 74, 89], labels=["40-59", "60-74", "75-89"]).astype(str)
    df["rs5"] = (df.rs // 5 * 5).astype(int)
    return df


def feats_of(df):
    return [c for c in df.columns if c not in KEYS and not c.startswith(OUTP) and pd.api.types.is_numeric_dtype(df[c])
            and df[c].notna().mean() > 0.3 and df[c].nunique() > 1]


def auc_within(y, x, grp):
    """weighted mean of AUC inside groups (RS-controlled AUC)."""
    tot, w = 0.0, 0
    for _, ix in pd.Series(np.arange(len(y))).groupby(grp).groups.items():
        ix = np.asarray(ix)
        a = g.auc(y[ix], x[ix])
        if np.isfinite(a):
            k = np.nansum(y[ix] == 1)
            tot += a * k
            w += k
    return tot / w if w else np.nan


def date_ic(df, cols, target):
    """mean per-date Spearman IC (ranks within date), its t-stat, and share of dates > 0."""
    sub = df[["date", target] + cols].dropna(subset=[target])
    R = sub.groupby("date")[cols + [target]].rank(pct=True)
    R["date"] = sub["date"].values
    out = {}
    yt = R[target]
    for c in cols:
        x = R[c]
        m = x.notna()
        d = pd.DataFrame({"d": R.date[m], "x": x[m], "y": yt[m]})
        ic = d.groupby("d").apply(lambda z: z.x.corr(z.y) if len(z) > 20 else np.nan).dropna()
        out[c] = (ic.mean(), ic.mean() / ic.std() * np.sqrt(len(ic)) if len(ic) > 2 else np.nan, (ic > 0).mean())
    return out


def feature_scan(df, feats):
    log("scan start", len(feats))
    rows = []
    grp_b = df.bucket.to_numpy()
    grp_5 = df.rs5.to_numpy()
    h1 = (df.half == 1).to_numpy()
    for c in feats:
        x = df[c].to_numpy(float)
        r = {"feature": c, "n": int(np.isfinite(x).sum())}
        for y in LABELS:
            yy = df[y].to_numpy(float)
            r[f"auc_{y}"] = g.auc(yy, x)
            r[f"aucRS_{y}"] = auc_within(yy, x, grp_5)
            r[f"aucRS_{y}_h1"] = auc_within(yy[h1], x[h1], grp_5[h1])
            r[f"aucRS_{y}_h2"] = auc_within(yy[~h1], x[~h1], grp_5[~h1])
            if y == "lbl_leader63":
                for b in ("40-59", "60-74", "75-89"):
                    m = grp_b == b
                    r[f"auc_{y}_b{b}"] = g.auc(yy[m], x[m])
        rows.append(r)
    fs = pd.DataFrame(rows)
    log("auc done")
    # per-date IC on a subsample of dates is not needed: use all
    for tg in ("y_xs_univ126", "y_mfe252"):
        ic = date_ic(df, feats, tg)
        fs[f"ic_{tg}"] = fs.feature.map(lambda c: ic[c][0])  # noqa: B023 (called within the same iteration)
        fs[f"ict_{tg}"] = fs.feature.map(lambda c: ic[c][1])  # noqa: B023 (called within the same iteration)
        log("ic done", tg)
    for y in LABELS:
        a, b = fs[f"aucRS_{y}_h1"] - 0.5, fs[f"aucRS_{y}_h2"] - 0.5
        fs[f"stable_{y}"] = (np.sign(a) == np.sign(b)) & (a.abs() >= 0.03) & (b.abs() >= 0.03)
        fs[f"edgeRS_{y}"] = (fs[f"aucRS_{y}"] - 0.5).abs()
    corr_rs = df[feats].sample(40000, random_state=0).corrwith(df["rs"].sample(40000, random_state=0), method="spearman")
    fs["corr_with_rs"] = fs.feature.map(corr_rs)
    meta = json.load(open(OUT / "feature_meta.json"))
    meta.update(json.load(open(OUT / "lib_meta.json")))
    fs["family"] = fs.feature.map(lambda c: meta.get(c, ["group" if c.startswith("g_") else "?", ""])[0])
    fs["definition"] = fs.feature.map(lambda c: meta.get(c, ["", ""])[1])
    fs.sort_values("edgeRS_lbl_leader63", ascending=False).to_csv(OUT / "feature_scan.csv", index=False)
    return fs


def per_date_prec(df, score, label, ks=(10, 20, 50)):
    d = df[["date", label, score, "tape", "year"]].dropna()
    d["rk"] = d.groupby("date")[score].rank(ascending=False, method="first")
    out = {}
    base = d.groupby("date")[label].mean()
    for k in ks:
        p = d[d.rk <= k].groupby("date")[label].mean()
        out[f"p@{k}"] = float(p.mean())
        out[f"lift@{k}"] = float((p / base.reindex(p.index)).replace(np.inf, np.nan).mean())
    out["base"] = float(base.mean())
    d["dec"] = d.groupby("date")[score].rank(pct=True)
    out["top10pct_rate"] = float(d[d.dec >= 0.9][label].mean())
    out["lift_top10pct"] = out["top10pct_rate"] / float(d[label].mean())
    return out


def walk_forward(df, feats, label, horizon, tag, years=range(2020, 2027), cap=30000, seed=0):
    import lightgbm as lgb
    cache = OUT / f"wfpred_{tag}_{label}.npy"
    preds = pd.Series(np.nan, index=df.index)
    yv = df[label]
    if cache.exists() and "--refit" not in sys.argv:
        preds[:] = np.load(cache)
        years = []
    for Y in years:
        te = (df.year == Y) & yv.notna()
        t_start = df.loc[df.year == Y, "t"].min()
        tr = (df.year < Y) & yv.notna() & (df.t < t_start - horizon)
        if tr.sum() < 1000 or te.sum() < 100:
            continue
        ix = df.index[tr]
        if len(ix) > cap:
            ix = np.random.default_rng(seed + Y).choice(ix, cap, replace=False)
        m = lgb.LGBMClassifier(n_estimators=120, learning_rate=0.07, num_leaves=31, min_child_samples=200, subsample=0.8,
                               subsample_freq=1, colsample_bytree=0.35, max_bin=63, reg_lambda=5, verbose=-1, n_jobs=2)
        m.fit(df.loc[ix, feats], yv[ix])
        preds[te] = m.predict_proba(df.loc[te, feats])[:, 1]
    np.save(cache, preds.to_numpy())
    df[f"wf_{tag}_{label}"] = preds
    ok = preds.notna() & yv.notna()
    r = dict(n=int(ok.sum()), base=float(yv[ok].mean()), auc=float(g.auc(yv[ok], preds[ok])),
             aucRS=float(auc_within(yv[ok].to_numpy(float), preds[ok].to_numpy(float), df.loc[ok, "rs5"].to_numpy())))
    for b in ("40-59", "60-74", "75-89"):
        mb = ok & (df.bucket == b)
        r[f"auc_b{b}"] = float(g.auc(yv[mb], preds[mb]))
    r.update(per_date_prec(df[ok], f"wf_{tag}_{label}", label))
    r["by_year"] = {int(Y): dict(auc=float(g.auc(yv[ok & (df.year == Y)], preds[ok & (df.year == Y)])),
                                 **per_date_prec(df[ok & (df.year == Y)], f"wf_{tag}_{label}", label, ks=(20,)))
                    for Y in sorted(df.loc[ok, "year"].unique())}
    r["by_tape"] = {tp: dict(auc=float(g.auc(yv[ok & (df.tape == tp)], preds[ok & (df.tape == tp)])),
                             **per_date_prec(df[ok & (df.tape == tp)], f"wf_{tag}_{label}", label, ks=(20,)))
                    for tp in ("up", "down")}
    # calibration
    cal = []
    dq = pd.qcut(preds[ok].rank(method="first"), 10, labels=False)
    for d_, grp in pd.DataFrame({"p": preds[ok], "y": yv[ok]}).groupby(dq.values):
        cal.append(dict(decile=int(d_) + 1, pred=float(grp.p.mean()), actual=float(grp.y.mean()), n=len(grp)))
    r["calibration"] = cal
    # date IC vs forward excess
    for tg in ("y_xs_univ63", "y_xs_univ126", "y_mfe252"):
        ic = date_ic(df[ok], [f"wf_{tag}_{label}"], tg)[f"wf_{tag}_{label}"]
        r[f"ic_{tg}"] = [float(v) for v in ic]
    log("wf", tag, label, r["auc"], r["aucRS"], r["p@20"])
    return r


def importance(df, feats, label, cap=120000):
    import lightgbm as lgb
    ok = df[label].notna()
    ix = df.index[ok]
    ix = np.random.default_rng(0).choice(ix, min(cap, len(ix)), replace=False)
    m = lgb.LGBMClassifier(n_estimators=160, learning_rate=0.06, num_leaves=31, min_child_samples=200, subsample=0.8,
                           subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1, n_jobs=2, importance_type="gain")
    m.fit(df.loc[ix, feats], df.loc[ix, label])
    s = pd.Series(m.feature_importances_, index=feats)
    return (s / s.sum()).sort_values(ascending=False).head(30).round(4).to_dict()


def dedupe(d, e):
    """one trade per (ticker, entry bar) for entry e."""
    bar = f"E{e}_bar"
    return d[d[bar] >= 0].drop_duplicates(["ticker", bar])


def ev(x):
    return {k: (float(v) if isinstance(v, (float, np.floating, int, np.integer)) else v) for k, v in g.dist(x).items()}


def r_compare(df, flag, tag):
    """through-entry R: flagged vs unflagged in the same RS bucket on the same dates; all entries, main stop/exit plus menu."""
    rows = []
    for e, nm in ((1, "E1 U&R prior-day low"), (2, "E2 21EMA reclaim"), (3, "E3 prior-day-high break"), (0, "E0 close at flag")):
        for grp_name, m in (("flagged", flag), ("control_same_bucket", ~flag)):
            d = dedupe(df[m & df["bucket"].isin(df.loc[flag, "bucket"].unique())], e)
            for stop in fs_stops():
                for x in ("x_s50", "x_e21", "x_tr3", "x_t60"):
                    col = f"E{e}_R_{stop}_{x}"
                    r = ev(d[col])
                    r.update(entry=nm, group=grp_name, stop=stop, exit=x, col=col, tag=tag,
                             h1=float(d.loc[d.half == 1, col].mean()), h2=float(d.loc[d.half == 2, col].mean()),
                             years_pos=int((d.groupby("year")[col].mean() > 0).sum()), years=int(d.year.nunique()))
                    rows.append(r)
            for col_s in ("R_st_01atr_daylow_x_s50_be1", "R_st_01atr_daylow_x_s50_ts10", "R_st_01atr_daylow_x_e21_be1"):
                col = f"E{e}_{col_s}"
                r = ev(d[col])
                r.update(entry=nm, group=grp_name, stop="st_01atr_daylow", exit=col_s.split("x_")[1], col=col, tag=tag,
                         h1=float(d.loc[d.half == 1, col].mean()), h2=float(d.loc[d.half == 2, col].mean()),
                         years_pos=int((d.groupby("year")[col].mean() > 0).sum()), years=int(d.year.nunique()))
                rows.append(r)
    return pd.DataFrame(rows)


def fs_stops():
    return ["st_01atr_daylow", "st_prior_low", "st_daylow", "st_swing10", "st_7pct", "st_8pct", "st_1atr", "st_15atr", "st_2atr"]


def stop_width(d, col, satr):
    bins = [0, 0.05, 0.1, 0.25, 0.5, 1, 99]
    out = []
    b = pd.cut(d[satr], bins)
    for k, grp in d.groupby(b):
        r = ev(grp[col])
        r["bin"] = str(k)
        out.append(r)
    return out


def hill_climb(df, feats, target, train, test, min_n=1500, quantiles=(0.1, 0.2, 0.33, 0.5, 0.67, 0.8, 0.9), restarts=8, max_terms=3):
    y = df[target].to_numpy(float)
    base = np.isfinite(y)
    cand = []
    for c in feats:
        x = df[c].to_numpy(float)
        xt = x[train & np.isfinite(x)]
        if len(xt) < min_n:
            continue
        for q in quantiles:
            th = float(np.quantile(xt, q))
            cand.append((c, ">=", th, x >= th))
            cand.append((c, "<", th, x < th))
    scored = sorted(((np.nanmean(y[m & train & base]), i) for i, (_, _, _, m) in enumerate(cand) if (m & train & base).sum() >= min_n), reverse=True)
    res = []
    seen = set()
    for _, s in scored:
        if cand[s][0] in seen:
            continue
        seen.add(cand[s][0])
        if len(seen) > restarts:
            break
        terms, mask = [s], cand[s][3]
        for _ in range(max_terms - 1):
            best = None
            used = {cand[t][0] for t in terms}
            for ci, (c, _, _, m) in enumerate(cand):
                if c in used:
                    continue
                mt = mask & m & train & base
                if mt.sum() < min_n:
                    continue
                v = np.nanmean(y[mt])
                if best is None or v > best[0]:
                    best = (v, ci)
            if best is None or best[0] <= np.nanmean(y[mask & train & base]) * 1.02:
                break
            terms.append(best[1])
            mask = mask & cand[best[1]][3]
        mtr, mte = mask & train & base, mask & test & base
        res.append(dict(rule=[f"{cand[t][0]} {cand[t][1]} {cand[t][2]:.4g}" for t in terms], train_mean=float(np.nanmean(y[mtr])),
                        train_n=int(mtr.sum()), test_mean=float(np.nanmean(y[mte])) if mte.sum() else None, test_n=int(mte.sum()),
                        base_train=float(np.nanmean(y[train & base])), base_test=float(np.nanmean(y[test & base]))))
    return res


def jsafe(o):
    if isinstance(o, dict):
        return {str(k): jsafe(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsafe(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main():
    df = load()
    feats = feats_of(df)
    log("events", len(df), "features", len(feats))
    RES["summary"] = dict(n_events=len(df), n_tickers=int(df.ticker.nunique()), n_dates=int(df.date.nunique()),
                          n_features=len(feats), years=df.groupby("year").size().to_dict(),
                          label_rates={y: float(df[y].mean()) for y in LABELS + ["lbl_rs90_126", "lbl_2x252", "lbl_big50", "lbl_leader126"]})
    br = df.groupby("bucket")[LABELS + ["lbl_rs90_126", "lbl_2x252", "y_nh60", "y_xs_univ126", "y_mfe252"]].mean()
    br["n"] = df.groupby("bucket").size()
    br.to_csv(OUT / "base_rates.csv")
    RES["base_rates_bucket"] = br.round(4).to_dict()
    RES["base_rates_rs5"] = df.groupby("rs5")[["lbl_leader63", "lbl_big"]].mean().round(4).to_dict()
    # ---- feature scan
    fsn = pd.read_csv(OUT / "feature_scan.csv") if (OUT / "feature_scan.csv").exists() and "--rescan" not in sys.argv else feature_scan(df, feats)
    RES["top_features_RS_controlled"] = fsn.sort_values("edgeRS_lbl_leader63", ascending=False).head(30)[
        ["feature", "family", "auc_lbl_leader63", "aucRS_lbl_leader63", "aucRS_lbl_leader63_h1", "aucRS_lbl_leader63_h2",
         "aucRS_lbl_big", "ic_y_xs_univ126", "ict_y_xs_univ126", "corr_with_rs"]].round(4).to_dict("records")
    RES["top_features_big"] = fsn.sort_values("edgeRS_lbl_big", ascending=False).head(20)[
        ["feature", "aucRS_lbl_big", "aucRS_lbl_big_h1", "aucRS_lbl_big_h2", "ic_y_mfe252"]].round(4).to_dict("records")
    RES["top_ic_xs126"] = fsn.reindex(fsn["ict_y_xs_univ126"].abs().sort_values(ascending=False).index).head(20)[
        ["feature", "ic_y_xs_univ126", "ict_y_xs_univ126", "ic_y_mfe252"]].round(4).to_dict("records")
    RES["n_stable"] = {y: int(fsn[f"stable_{y}"].sum()) for y in LABELS}
    # ---- walk-forward models
    rs_like = set(RS_ONLY) | set(fsn.loc[fsn.corr_with_rs.abs() >= 0.5, "feature"])
    # speed (shared 4-CPU box): models use the 160 features with the largest RS-controlled edge on either label (ours)
    edge = fsn.set_index("feature")[["edgeRS_lbl_leader63", "edgeRS_lbl_big"]].max(axis=1).sort_values(ascending=False)
    keep = set(edge.index[:160]) | set(RS_ONLY)
    feats = [c for c in feats if c in keep]
    RES["model_features"] = len(feats)
    no_rs = [c for c in feats if c not in rs_like]
    RES["rs_like_dropped"] = sorted(rs_like & set(feats))
    wf = {}
    for label, hz in (("lbl_leader63", 63), ("lbl_big", 252)):
        for tag, fl in (("rsonly", [c for c in RS_ONLY if c in feats]), ("all", feats), ("noRS", no_rs)):
            wf[f"{tag}_{label}"] = walk_forward(df, fl, label, hz, tag)
        # baseline: raw RS rating ranking
        df[f"wf_rawrs_{label}"] = df["rs"].where(df[f"wf_all_{label}"].notna()) + df["rs_chg21"].fillna(0) * 1e-3
        ok = df[f"wf_rawrs_{label}"].notna() & df[label].notna()
        wf[f"rawrs_{label}"] = dict(auc=float(g.auc(df.loc[ok, label], df.loc[ok, f"wf_rawrs_{label}"])),
                                    **per_date_prec(df[ok], f"wf_rawrs_{label}", label))
    json.dump(jsafe(wf), open(OUT / "wf.json", "w"), indent=1, default=float)
    RES["walk_forward"] = {k: {kk: vv for kk, vv in v.items() if kk not in ("by_year", "calibration")} for k, v in wf.items()}
    RES["wf_by_year_all_leader63"] = wf["all_lbl_leader63"]["by_year"]
    RES["wf_by_year_rsonly_leader63"] = wf["rsonly_lbl_leader63"]["by_year"]
    RES["wf_calibration_all_big"] = wf["all_lbl_big"]["calibration"]
    RES["importance_leader63"] = importance(df, feats, "lbl_leader63", cap=60000)
    RES["importance_big"] = importance(df, feats, "lbl_big", cap=60000)
    log("importance done")
    # ---- flags (per-date top decile of the walk-forward score, and fixed top-20 names per date)
    for label in ("lbl_leader63", "lbl_big"):
        for tag in ("all", "rsonly", "noRS"):
            s = df[f"wf_{tag}_{label}"]
            df[f"flag10_{tag}_{label}"] = s.groupby(df.date).rank(pct=True) >= 0.9
            df[f"flag20n_{tag}_{label}"] = s.groupby(df.date).rank(ascending=False, method="first") <= 20
    df.loc[df["wf_all_lbl_big"].isna(), [c for c in df.columns if c.startswith("flag")]] = False
    scored = df["wf_all_lbl_big"].notna()
    RES["scored_years"] = sorted(df.loc[scored, "year"].unique().tolist())
    # ---- through-entry R
    rt = []
    for fl in ("flag10_all_lbl_big", "flag10_rsonly_lbl_big", "flag10_noRS_lbl_big", "flag20n_all_lbl_big",
               "flag10_all_lbl_leader63", "flag20n_all_lbl_leader63"):
        rt.append(r_compare(df[scored], df.loc[scored, fl], fl))
    rt = pd.concat(rt)
    rt.to_csv(OUT / "r_compare.csv", index=False)
    main_rows = rt[(rt.stop == "st_01atr_daylow") & (rt.exit == "x_s50")]
    RES["r_main"] = main_rows[["tag", "entry", "group", "n", "mean", "median", "win", "avg_win", "avg_loss", "share_5r", "share_10r",
                               "max", "pf", "h1", "h2", "years_pos", "years"]].round(4).to_dict("records")
    # stop menu summary for the main flag, E1
    sm = rt[(rt.tag == "flag10_all_lbl_big") & (rt.entry.str.startswith("E1"))]
    RES["r_menu_E1_flag_big"] = sm[["group", "stop", "exit", "n", "mean", "median", "win", "share_10r"]].round(3).to_dict("records")
    # RS-only flag vs all-feature flag on the same entry, and incremental: all-flag minus rsonly-flag names
    d = df[scored]
    inc = d["flag10_all_lbl_big"] & ~d["flag10_rsonly_lbl_big"]
    only_rs = ~d["flag10_all_lbl_big"] & d["flag10_rsonly_lbl_big"]
    both = d["flag10_all_lbl_big"] & d["flag10_rsonly_lbl_big"]
    # within-bucket flag: top 10% by the all-feature score inside each (date, RS bucket) vs the rest of that bucket/date
    sc = d["wf_all_lbl_big"]
    fb = sc.groupby([d.date, d.bucket]).rank(pct=True) >= 0.9
    fbr = d["wf_rsonly_lbl_big"].groupby([d.date, d.bucket]).rank(pct=True) >= 0.9
    byb = {}
    for b in ("40-59", "60-74", "75-89"):
        mb_ = d.bucket == b
        byb[b] = {"flag_all_in_bucket": ev(dedupe(d[mb_ & fb], 1)[MAIN_R]), "flag_rsonly_in_bucket": ev(dedupe(d[mb_ & fbr], 1)[MAIN_R]),
                  "rest_of_bucket": ev(dedupe(d[mb_ & ~fb], 1)[MAIN_R]),
                  "labels_flag_all": {y: float(d.loc[mb_ & fb, y].mean()) for y in ("lbl_leader63", "lbl_big", "y_mfe252", "y_xs_univ126")},
                  "labels_flag_rsonly": {y: float(d.loc[mb_ & fbr, y].mean()) for y in ("lbl_leader63", "lbl_big", "y_mfe252", "y_xs_univ126")},
                  "labels_rest": {y: float(d.loc[mb_ & ~fb, y].mean()) for y in ("lbl_leader63", "lbl_big", "y_mfe252", "y_xs_univ126")}}
    RES["r_main_by_bucket"] = byb
    RES["r_incremental"] = {nm: ev(dedupe(d[m], 1)[MAIN_R]) for nm, m in (("all_not_rsonly", inc), ("rsonly_not_all", only_rs), ("both", both))}
    RES["label_incremental"] = {nm: {y: float(d.loc[m, y].mean()) for y in ("lbl_leader63", "lbl_big", "y_mfe252", "y_xs_univ126")}
                                for nm, m in (("all_not_rsonly", inc), ("rsonly_not_all", only_rs), ("both", both), ("neither", ~(inc | only_rs | both)))}
    # stop width + check run >= 0.1 ATR + exit reasons, main flag
    fl = d["flag10_all_lbl_big"]
    dd_ = dedupe(d[fl], 1)
    dc_ = dedupe(d[~fl & d.bucket.isin(d.loc[fl, "bucket"].unique())], 1)
    RES["stop_width_flag"] = stop_width(dd_, MAIN_R, "E1_stop_atr_main")
    RES["stop_width_control"] = stop_width(dc_, MAIN_R, "E1_stop_atr_main")
    RES["check_stop_ge01"] = {"flag": ev(dd_.loc[dd_.E1_stop_atr_main >= 0.1, MAIN_R]), "control": ev(dc_.loc[dc_.E1_stop_atr_main >= 0.1, MAIN_R])}
    why = {0: "stop", 1: "50SMA close", 2: "trail", 3: "time", 4: "open", 5: "maxhold"}
    RES["exit_reasons_flag"] = {why.get(int(k), str(k)): dict(share=float(len(v_) / len(dd_)), meanR=float(v_[MAIN_R].mean()), med_hold=float(v_.E1_hold_main.median()))
                                for k, v_ in dd_.groupby("E1_why_main")}
    RES["risk_flag"] = dict(stop_atr_median=float(dd_.E1_stop_atr_main.median()),
                            stop_pct_median=float(((dd_.E1_stop_atr_main) * dd_.atrp).median()),
                            hold_median=float(dd_.E1_hold_main.median()),
                            hold_median_10R=float(dd_.loc[dd_[MAIN_R] >= 10, "E1_hold_main"].median()))
    RES["r_by_tape"] = {tp: {"flag": ev(dd_.loc[dd_.tape == tp, MAIN_R]), "control": ev(dc_.loc[dc_.tape == tp, MAIN_R])} for tp in ("up", "down")}
    RES["r_by_year"] = {int(y): dict(flag=float(dd_.loc[dd_.year == y, MAIN_R].mean()), flag_n=int((dd_.year == y).sum()),
                                     control=float(dc_.loc[dc_.year == y, MAIN_R].mean())) for y in sorted(dd_.year.unique())}
    log("R done")
    json.dump(jsafe(RES), open(OUT / "results.json", "w"), indent=1, default=float)
    # ---- cost of waiting for RS >= 90 (E4 / E5) vs early (E1), for the flagged names that got there
    wc = []
    for nm, m in (("flagged", fl), ("all_events", pd.Series(True, index=d.index)), ("control", ~fl)):
        z = d[m & d.y_days_to_rs90.notna()]
        z1 = dedupe(z, 1)
        z5 = dedupe(z, 5)
        z4 = dedupe(z, 4)
        wc.append(dict(group=nm, n=len(z), early_premium_med=float(z.y_early_premium.median()), early_premium_mean=float(z.y_early_premium.mean()),
                       days_to_rs90_med=float(z.y_days_to_rs90.median()), dd_before_rs90_med=float(z.y_dd_before_rs90.median()),
                       R_early_E1=float(z1[MAIN_R].mean()), R_early_E1_med=float(z1[MAIN_R].median()), n_E1=len(z1),
                       R_wait_E4_close=float(z4["E4_R_st_01atr_daylow_x_s50"].mean()), n_E4=len(z4),
                       R_wait_E5_UR=float(z5["E5_R_st_01atr_daylow_x_s50"].mean()), R_wait_E5_med=float(z5["E5_R_st_01atr_daylow_x_s50"].median()), n_E5=len(z5),
                       R_early_E1_1atr=float(z1["E1_R_st_1atr_x_s50"].mean()), R_wait_E5_1atr=float(z5["E5_R_st_1atr_x_s50"].mean()),
                       persist90_63=float(z.y_persist90_63.mean()), share80_126=float(z.y_share80_126_after.mean())))
    # unconditional: every event that reached RS 90 vs its own wait entry
    pd.DataFrame(wc).to_csv(OUT / "wait_cost.csv", index=False)
    RES["wait_cost"] = wc
    RES["wait_E5_full"] = ev(dedupe(d[fl & d.y_days_to_rs90.notna()], 5)["E5_R_st_01atr_daylow_x_s50"])
    RES["early_E1_full_reached"] = ev(dedupe(d[fl & d.y_days_to_rs90.notna()], 1)[MAIN_R])
    # ---- outcomes by flag across families (path, distribution, time, leadership)
    fam = {}
    for nm, m in (("flag_all_big", fl), ("flag_rsonly_big", d.flag10_rsonly_lbl_big), ("control", ~fl)):
        z = d[m]
        fam[nm] = {c: float(z[c].mean()) for c in ["lbl_rs90_63", "lbl_leader63", "lbl_big", "lbl_2x252", "y_nh20", "y_nh60", "y_nh120",
                                                    "y_nh250", "y_mfe252", "y_fwd63", "y_fwd126", "y_xs_qqq126", "y_xs_univ126",
                                                    "y_xs_leaders126", "y_rs90_at63", "y_rs80_at126", "y_race_2_1", "y_race_3_1",
                                                    "y_persist90_63", "y_early_premium"]}
        fam[nm]["y_mfe252_median"] = float(z.y_mfe252.median())
        fam[nm]["y_fwd126_median"] = float(z.y_fwd126.median())
        fam[nm]["ret_per_day126"] = float(z.y_fwd126.mean() / 126)
        fam[nm]["n"] = int(len(z))
    RES["families_by_flag"] = fam
    # ---- points score (transparent): k features by RS-controlled AUC on h1, signs from h1, test h2; and reverse
    pts = {}
    for label in ("lbl_leader63", "lbl_big"):
        for trh, teh in ((1, 2), (2, 1)):
            col = f"aucRS_{label}_h{trh}"
            c2 = fsn.dropna(subset=[col]).assign(e=lambda z: (z[col] - 0.5).abs()).sort_values("e", ascending=False)  # noqa: B023 (called within the same iteration)
            tr = df[df.half == trh]
            picked = []
            for c in c2.feature:
                if c in RS_ONLY:
                    continue
                if all(abs(tr[c].corr(tr[p])) < 0.7 for p in picked):
                    picked.append(c)
                if len(picked) == 8:
                    break
            sg = {p: float(np.sign(c2.set_index("feature").loc[p, col] - 0.5)) for p in picked}
            z = sum(sg[p] * ((df[p] - tr[p].mean()) / tr[p].std()).clip(-3, 3).fillna(0) for p in picked) / len(picked)
            te = (df.half == teh) & df[label].notna()
            df[f"score_pts_{label}_h{trh}"] = z
            pts[f"{label}_train_h{trh}"] = dict(features=picked, signs=sg, auc_test=float(g.auc(df.loc[te, label], z[te])),
                                                aucRS_test=float(auc_within(df.loc[te, label].to_numpy(float), z[te].to_numpy(float), df.loc[te, "rs5"].to_numpy())),
                                                **per_date_prec(df[te], f"score_pts_{label}_h{trh}", label))
            # R of top decile in test half
            tz = df[te]
            fz = tz[f"score_pts_{label}_h{trh}"].groupby(tz.date).rank(pct=True) >= 0.9
            pts[f"{label}_train_h{trh}"]["R_top10_test"] = ev(dedupe(tz[fz], 1)[MAIN_R])
            pts[f"{label}_train_h{trh}"]["R_rest_test"] = ev(dedupe(tz[~fz], 1)[MAIN_R])
    RES["points"] = pts
    log("points done")
    # ---- hill climb (simple rules) on top-60 features by RS-controlled edge
    top = fsn.sort_values("edgeRS_lbl_big", ascending=False).feature.head(40).tolist()
    top += [c for c in fsn.sort_values("edgeRS_lbl_leader63", ascending=False).feature.head(40) if c not in top]
    top += [c for c in ("rs", "rs_chg21", "rs_chg63") if c not in top]
    hc = {}
    h1 = (df.half == 1).to_numpy()
    for tg in ("lbl_big", "lbl_leader63"):
        hc[tg] = {"train_h1": hill_climb(df, top, tg, h1, ~h1), "train_h2": hill_climb(df, top, tg, ~h1, h1)}
    # hill climb on main R (deduped trades)
    dR = dedupe(df, 1).reset_index(drop=True)
    h1r = (dR.half == 1).to_numpy()
    hc[MAIN_R] = {"train_h1": hill_climb(dR, top, MAIN_R, h1r, ~h1r, min_n=1000), "train_h2": hill_climb(dR, top, MAIN_R, ~h1r, h1r, min_n=1000)}
    hc["base_R_all"] = ev(dR[MAIN_R])
    json.dump(jsafe(hc), open(OUT / "hill_climb.json", "w"), indent=1, default=float)
    RES["hill_climb"] = hc
    log("hill climb done")
    # ---- model-book names
    names = ["NVDA", "PLTR", "APP", "HOOD", "MU", "SNDK", "ANF", "DELL", "HPE", "SMCI", "CELH", "VRT", "AVGO", "META", "TSLA",
             "ENPH", "NFLX", "ANET", "CRWD", "RDDT", "ALAB", "IONQ", "RKLB", "CVNA", "SOFI", "VST", "CEG", "WDC", "STX", "LITE"]
    big = df[(df.lbl_big == 1)].sort_values("y_mfe252", ascending=False).drop_duplicates("ticker").ticker.head(25).tolist()
    mb = []
    C = g.load()["C"]
    for tk in dict.fromkeys(names + big):
        z = df[df.ticker == tk].sort_values("t")
        if z.empty:
            continue
        # episodes: group events by their first RS>=90 day (t + y_days_to_rs90)
        z = z.assign(f90=z.t + z.y_days_to_rs90)
        for f90, ep in z[z.f90.notna()].groupby("f90"):
            if not (ep.lbl_big.max() == 1 or ep.lbl_leader63.max() == 1):
                continue
            fl_ep = ep[ep["flag10_all_lbl_big"]] if "flag10_all_lbl_big" in ep else ep.iloc[0:0]
            flr = ep[ep["flag10_rsonly_lbl_big"]]
            fld = int(f90)
            row = dict(ticker=tk, first_rs90=str(C.index[fld].date()) if fld < len(C.index) else None, episode_events=len(ep),
                       mfe252_from_first_event=float(ep.y_mfe252.iloc[0]), big=float(ep.lbl_big.max()),
                       first_flag_all=str(fl_ep.date.iloc[0].date()) if len(fl_ep) else None,
                       lead_sessions_all=int(fld - fl_ep.t.iloc[0]) if len(fl_ep) else None,
                       gain_flag_to_rs90_pct=float(fl_ep.y_early_premium.iloc[0]) if len(fl_ep) else None,
                       first_flag_rsonly=str(flr.date.iloc[0].date()) if len(flr) else None,
                       lead_sessions_rsonly=int(fld - flr.t.iloc[0]) if len(flr) else None,
                       R_E1_at_first_flag=float(fl_ep[MAIN_R].iloc[0]) if len(fl_ep) else None,
                       R_E5_wait=float(ep["E5_R_st_01atr_daylow_x_s50"].iloc[0]),
                       scored=bool(ep["wf_all_lbl_big"].notna().any()))
            mb.append(row)
    mbd = pd.DataFrame(mb)
    mbd.to_csv(OUT / "modelbook.csv", index=False)
    RES["modelbook"] = mbd[mbd.scored].to_dict("records")
    log("modelbook done")
    # ---- portfolio sim: 0.5% risk per trade (owner), at most 20 open (ours), E1 trades of the flag vs control
    def port(z, cap=20, risk=0.005):
        z = z.dropna(subset=[MAIN_R]).sort_values("E1_bar")
        eq, open_, _curve, taken = 1.0, [], [], 0
        events = []
        for _, r in z.iterrows():
            b = r.E1_bar
            open_ = [(x, rr) for x, rr in open_ if x > b]
            if len(open_) >= cap:
                continue
            open_.append((b + r.E1_hold_main, r[MAIN_R]))
            events.append((b + r.E1_hold_main, r[MAIN_R]))
            taken += 1
        # realise in exit order at fixed fraction of equity at exit (approximation)
        peak, mdd = 1.0, 0.0
        for x, rr in sorted(events):
            eq *= 1 + risk * rr
            peak = max(peak, eq)
            mdd = min(mdd, eq / peak - 1)
        yrs = (z.date.max() - z.date.min()).days / 365.25
        return dict(trades=taken, final_equity=eq, cagr=eq ** (1 / yrs) - 1 if yrs > 0 else np.nan, max_dd=mdd)
    pz = {"flag": port(dd_)}
    rng = np.random.default_rng(0)
    ctl = [port(dc_.sample(len(dd_), random_state=int(s))) for s in rng.integers(0, 1e6, 5)]
    pz["control_random_same_n_x5"] = dict(cagr_mean=float(np.mean([c["cagr"] for c in ctl])), max_dd_mean=float(np.mean([c["max_dd"] for c in ctl])))
    RES["portfolio"] = pz
    json.dump(jsafe(RES), open(OUT / "results.json", "w"), indent=1, default=float)
    df[["date", "ticker", "t", "j", "rs", "bucket"] + [c for c in df.columns if c.startswith(("wf_", "flag", "score_"))]].to_parquet(OUT / "preds.parquet")
    log("done")


if __name__ == "__main__":
    main()
