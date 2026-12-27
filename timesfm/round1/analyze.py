"""Local analysis of results.csv.gz. Rerun: python3 analyze.py (needs pandas/numpy/scipy or fallback)."""
import json, math
import numpy as np, pandas as pd
df = pd.read_csv("results.csv.gz", parse_dates=["origin"])
df["year"] = df.origin.dt.year
df["post"] = df.origin >= "2026-09-01"
df["half"] = np.where(df.origin < "2023-01-01", "2020-22", "2023-26")
rng = np.random.default_rng(7)
out = {}
def spear(a, b):
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 20: return np.nan
    return pd.Series(a[m]).corr(pd.Series(b[m]), method="spearman")
def ic_by_origin(d, sig, tgt="fwd_excess20"):
    vals = [spear(g[sig].values, g[tgt].values) for _, g in d.groupby("origin")]
    vals = np.array([v for v in vals if np.isfinite(v)])
    if len(vals) == 0: return dict(n_origins=0)
    t = vals.mean() / (vals.std(ddof=1) / math.sqrt(len(vals))) if len(vals) > 2 else np.nan
    return dict(mean_ic=round(float(vals.mean()), 4), t=round(float(t), 2),
                n_origins=int(len(vals)), pct_origins_pos=round(float((vals > 0).mean()), 3))
SIGNALS = ["tf_rs_fc20", "tf_q50_ret20", "rs21", "rs63", "rs126"]
# combo rank: tf + rs63 within origin
df["combo_tf_rs63"] = df.groupby("origin")[["tf_rs_fc20", "rs63"]].rank(pct=True).mean(axis=1)
SIGNALS.append("combo_tf_rs63")
for label, d in [("all_monthly", df[df.origin_kind == "monthly"]),
                 ("pre_aug2026", df[(df.origin_kind == "monthly") & (df.origin < "2026-08-01")]),
                 ("post_sep2026", df[df.post]),
                 ("half_2020_22", df[df.half == "2020-22"]),
                 ("half_2023_26", df[(df.half == "2023-26") & (df.origin_kind == "monthly")])]:
    out[f"ic_{label}"] = {s: ic_by_origin(d, s) for s in SIGNALS}
out["ic_by_year_tf"] = {int(y): ic_by_origin(g, "tf_rs_fc20") for y, g in df[df.origin_kind == "monthly"].groupby("year")}
out["ic_by_year_rs63"] = {int(y): ic_by_origin(g, "rs63") for y, g in df[df.origin_kind == "monthly"].groupby("year")}
for h in (5, 10):
    out[f"ic_tf_rs_h{h}"] = ic_by_origin(df[df.origin_kind == "monthly"], f"tf_rs_fc{h}", f"fwd_excess{h}")
# incremental IC: residualize tf rank on rs21/63/126 ranks per origin (pooled OLS on ranks)
d = df[df.origin_kind == "monthly"].copy()
for c in ["tf_rs_fc20", "rs21", "rs63", "rs126"]:
    d[c + "_rk"] = d.groupby("origin")[c].rank(pct=True)
X = np.column_stack([np.ones(len(d)), d.rs21_rk, d.rs63_rk, d.rs126_rk])
beta, *_ = np.linalg.lstsq(X, d.tf_rs_fc20_rk.values, rcond=None)
d["tf_resid"] = d.tf_rs_fc20_rk.values - X @ beta
out["incremental_ic_tf_resid"] = ic_by_origin(d, "tf_resid")
# canary
dc = df[df.tf_negrs_fc20.notna() & (df.origin_kind == "monthly")]
out["canary"] = dict(n=int(len(dc)),
                     ic_plus=ic_by_origin(dc, "tf_rs_fc20"),
                     ic_neg_as_signal=ic_by_origin(dc.assign(neg=-dc.tf_negrs_fc20), "neg"))
# list reads: top quintile / decile / top20 by signal, fwd excess20 distribution (tail kept)
def list_read(d, sig, frac=None, topk=None):
    picks = []
    for _, g in d.groupby("origin"):
        k = topk if topk else max(1, int(round(len(g) * frac)))
        picks.append(g.nlargest(k, sig))
    p = pd.concat(picks); r = p.fwd_excess20.values
    return dict(n=int(len(p)), mean_excess20_pct=round(float(r.mean() * 100), 3),
                median_pct=round(float(np.median(r) * 100), 3),
                win_pct=round(float((r > 0).mean() * 100), 1),
                avg_win_pct=round(float(r[r > 0].mean() * 100), 2),
                avg_loss_pct=round(float(r[r <= 0].mean() * 100), 2),
                p90_pct=round(float(np.percentile(r, 90) * 100), 2),
                p10_pct=round(float(np.percentile(r, 10) * 100), 2),
                mae10_mean_pct=round(float(p.mae10.mean() * 100), 2),
                mfe10_mean_pct=round(float(p.mfe10.mean() * 100), 2))
dm = df[df.origin_kind == "monthly"]
out["list_top_quintile"] = {s: list_read(dm, s, frac=0.2) for s in SIGNALS}
out["list_top20"] = {s: list_read(dm, s, topk=20) for s in SIGNALS}
out["list_universe_mean_excess20_pct"] = round(float(dm.fwd_excess20.mean() * 100), 3)
# dose curve quintiles tf
dm2 = dm.copy(); dm2["q"] = dm2.groupby("origin").tf_rs_fc20.transform(
    lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
out["dose_quintiles_tf"] = {int(q): round(float(g.fwd_excess20.mean() * 100), 3)
                            for q, g in dm2.groupby("q")}
# shuffle noise: top-quintile mean gap tf vs rs63, permute tf within origin
obs = out["list_top_quintile"]["tf_rs_fc20"]["mean_excess20_pct"] - out["list_top_quintile"]["rs63"]["mean_excess20_pct"]
gaps = []
groups = [g for _, g in dm.groupby("origin")]
for _ in range(200):
    vals = []
    for g in groups:
        k = int(round(len(g) * 0.2))
        vals.append(g.fwd_excess20.values[rng.permutation(len(g))[:k]].mean())
    gaps.append(np.mean(vals) * 100 - out["list_top_quintile"]["rs63"]["mean_excess20_pct"])
out["shuffle_topq_gap_tf_minus_rs63"] = dict(obs_pp=round(obs, 3),
    share_shuffles_ge_obs=round(float((np.array(gaps) >= obs).mean()), 3))
# leader cohort: top quintile rs126 within origin
dl = dm.copy(); dl["rs126_pct"] = dl.groupby("origin").rs126.rank(pct=True)
dl = dl[dl.rs126_pct >= 0.8]
out["leader_cohort"] = dict(n=int(len(dl)),
    ic={s: ic_by_origin(dl, s) for s in ["tf_rs_fc20", "rs21", "rs63", "combo_tf_rs63"]},
    top_quintile={s: list_read(dl, s, frac=0.2) for s in ["tf_rs_fc20", "rs63"]},
    cohort_mean_excess20_pct=round(float(dl.fwd_excess20.mean() * 100), 3))
# corr60 cut
out["corr60_cut"] = {lab: ic_by_origin(g, "tf_rs_fc20") for lab, g in
                     [("corr60>=0.5", dm[dm.corr60 >= 0.5]), ("corr60<0.2", dm[dm.corr60 < 0.2])]}
# ---- volatility / calibration ----
for h in (5, 10, 20):
    cov = ((dm[f"fwd_ret{h}"] >= dm[f"tf_q10_ret{h}"]) & (dm[f"fwd_ret{h}"] <= dm[f"tf_q90_ret{h}"])).mean()
    rising = dm.rv20 > dm.rv60
    cov_r = ((dm.loc[rising, f"fwd_ret{h}"] >= dm.loc[rising, f"tf_q10_ret{h}"]) &
             (dm.loc[rising, f"fwd_ret{h}"] <= dm.loc[rising, f"tf_q90_ret{h}"])).mean()
    cov_c = ((dm.loc[~rising, f"fwd_ret{h}"] >= dm.loc[~rising, f"tf_q10_ret{h}"]) &
             (dm.loc[~rising, f"fwd_ret{h}"] <= dm.loc[~rising, f"tf_q90_ret{h}"])).mean()
    out[f"coverage80_h{h}"] = dict(overall=round(float(cov), 3), rising_vol=round(float(cov_r), 3),
                                   calm=round(float(cov_c), 3))
dm = dm.copy()
dm["tf_vol20"] = (dm.tf_q90_ret20 - dm.tf_q10_ret20) / (2 * 1.2816) / math.sqrt(20 / 252)
# HAR pooled in-sample OLS on log rv (favours baseline; labelled)
Xh = np.column_stack([np.ones(len(dm)), np.log(dm.rv5), np.log(dm.rv20), np.log(dm.rv60)])
bh, *_ = np.linalg.lstsq(Xh, np.log(dm.fwd_rv20.clip(lower=1e-4)), rcond=None)
dm["har_vol20"] = np.exp(Xh @ bh)
def qlike(pred, actual):
    p = np.clip(pred, 1e-4, None) ** 2; a = np.clip(actual, 1e-4, None) ** 2
    return float(np.mean(a / p - np.log(a / p) - 1))
out["vol20_qlike"] = {k: round(qlike(dm[c].values, dm.fwd_rv20.values), 4) for k, c in
                      [("timesfm_width", "tf_vol20"), ("har_insample", "har_vol20"),
                       ("ewma94", "ewma_vol"), ("rv20", "rv20"), ("rv60", "rv60")]}
out["vol20_corr"] = {k: round(float(dm[c].corr(dm.fwd_rv20, method="spearman")), 3) for k, c in
                     [("timesfm_width", "tf_vol20"), ("har_insample", "har_vol20"),
                      ("ewma94", "ewma_vol"), ("rv20", "rv20")]}
out["vol20_levels"] = dict(tf_median=round(float(dm.tf_vol20.median()), 3),
                           fwd_median=round(float(dm.fwd_rv20.median()), 3),
                           rv20_median=round(float(dm.rv20.median()), 3))
# MAE q10 pinball
def pinball(q, y, tau=0.1):
    u = y - q; return float(np.mean(np.where(u >= 0, tau * u, (tau - 1) * u)))
for h in (5, 10, 20):
    out[f"mae_pinball_h{h}"] = dict(
        timesfm_q10=round(pinball(dm[f"tf_q10_ret{h}"].values, dm[f"mae{h}"].values), 5),
        rv20_gauss=round(pinball((-1.2816 * dm.rv20 / math.sqrt(252) * math.sqrt(h)).values, dm[f"mae{h}"].values), 5),
        atr14=round(pinball((-1.0 * dm.atr14pct * math.sqrt(h)).values, dm[f"mae{h}"].values), 5),
        share_mae_below_tf_q10=round(float((dm[f"mae{h}"] < dm[f"tf_q10_ret{h}"]).mean()), 3))
# stop-width dose: tf implied 10d downside width quintile vs MAE10 / stop hit at 0.5 ATR
dm["tf_width10"] = dm.tf_q50_ret10 - dm.tf_q10_ret10
dm["wq"] = dm.groupby("origin").tf_width10.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
out["width_dose"] = {int(q): dict(mae10_pct=round(float(g.mae10.mean() * 100), 2),
                                  mfe10_pct=round(float(g.mfe10.mean() * 100), 2),
                                  excess20_pct=round(float(g.fwd_excess20.mean() * 100), 2),
                                  atr14pct=round(float(g.atr14pct.mean() * 100), 2))
                     for q, g in dm.groupby("wq")}
out["n_rows"] = int(len(df)); out["n_monthly_origins"] = int(dm.origin.nunique())
json.dump(out, open("summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
