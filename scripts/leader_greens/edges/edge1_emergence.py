"""edge1_emergence.py — EARLY-EMERGENCE list made live (next/edges, 2026-12-24). Every choice here is OURS.

Takes option 2's sample (opt2/events.parquet: every 5th session 2018-2026, liquid, RS 40-89, RS < 90 on each of the last
63 sessions; 248,996 stock-weeks) and its walk-forward LightGBM scores (opt2/preds.parquet, wf_all_lbl_big, 347 features),
and asks: can a transparent score the nightly job computes from daily bars keep most of the lift?

Scores compared, all walk-forward by year 2020-2026 (fit on years < Y, scored on Y; same years as the LightGBM):
  LGBM  = option 2's full model (score wf_all_lbl_big)
  RAWRS = the raw RS rating
  PTS   = points score, 6 inputs, one point each when the input passes its threshold; threshold per input = the quantile
          (of 0.5/0.6/0.7/0.8 for "higher is better", 0.5/0.4/0.3/0.2 for "lower is better") with the best
          RS-bucket-controlled lbl_big rate in the training years (ours)
  LOGIT = logistic regression on the same 6 inputs (transformed, standardised on training years), frozen coefficients
Inputs (ours, from daily bars + Finviz industry): RS rating; 63-session stdev of daily log returns (vol63, %);
  % above the 252-session closing low; RS line (close/SPY) % below its 252-session high; RS minus its 63-session min;
  number of industry peers with RS >= 90.
Honest entries only (common.py): buy the flag-day close; U&R of the prior-day low filled AT THE CLOSE; prior-day-high break
  filled at max(open, prior high); first close above the 21EMA — all within 20 sessions; trades deduplicated per (ticker,
  entry bar) inside each group. Main R: owner stop 0.1 ATR under the entry-day low, exit on a close under the 50SMA.
Writes edge1_*.csv / edge1_*.json and emergence_model.json (frozen live thresholds + logistic coefficients, fit on all years).
Rerun:  python3 -I scripts/leader_greens/edges/edge1_emergence.py     (~4 min; needs numba)
"""

# Repo copy (2026-12-24, LEADER-EDGES): paths go through LG_ROOT (default /mnt/project-files/leader-greens, the study's
# folder); the repo's scripts/leader_greens (lg_core.py) and this folder are on sys.path, so the scripts run from a checkout
# once LG_ROOT holds the panel (panel/*.parquet) and the opt2 / opt3 / opt4 outputs. Outputs go to $LG_ROOT/next/edges.
import os as _os, sys as _sys  # noqa: E401,E402
LG_ROOT = _os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")
_sys.path[:0] = [_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."),
                 LG_ROOT + "/code"]

import json, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, LG_ROOT + "/next/edges")
import common as c
import lg_core as g
from sklearn.linear_model import LogisticRegression

T0 = time.time()
OPT2 = LG_ROOT + "/opt2/"
OUT = c.HERE
INPUTS = {  # name: (column in opt2 events, direction +1 higher better / -1 lower better)
    "rs": ("rs", 1), "vol63": ("vol63", 1), "off_low252": ("pct_from_lo252", 1), "rsl_dd252": ("rsl_dd252", -1),
    "rs_rise63": ("em_rs_rise_from_min63", 1), "peers_rs90": ("g_peer_n_rs90", 1)}
RCOLS = [c.MAIN, "R_st_prior_low_x_s50", "R_st_1atr_x_s50", "R_st_7pct_x_s50", "R_st_01atr_daylow_x_tr3",
         "R_st_01atr_daylow_x_t60", "R_st_01atr_daylow_x_s50_be1", "stop_atr_main"]
RES = {}


def log(*a):
    print(round(time.time() - T0), *a, flush=True)


def load():
    cols = ["t", "j", "date", "ticker", "corr60", "qqq_d200", "lbl_big", "lbl_leader63", "lbl_2x252", "y_mfe252",
            "y_xs_univ126", "y_rs90_at63"] + [v[0] for v in INPUTS.values() if v[0] not in ("rs",)] + ["rs"]
    df = pd.read_parquet(OPT2 + "events.parquet", columns=list(dict.fromkeys(cols)))
    p = pd.read_parquet(OPT2 + "preds.parquet", columns=["wf_all_lbl_big"])
    df["LGBM"] = p["wf_all_lbl_big"].values
    df["date"] = pd.to_datetime(df.date)
    df["year"] = df.date.dt.year
    df["half"] = np.where(df.year <= 2021, 1, 2)
    df["bucket"] = pd.cut(df.rs, [39, 59, 74, 89], labels=["40-59", "60-74", "75-89"]).astype(str)
    df["rs5"] = (df.rs // 5 * 5).astype(int)
    df["tape"] = np.where(df.qqq_d200 > 0, "up", "down")
    return df


def xform(df):
    X = pd.DataFrame({"rs": df.rs / 100, "vol63": np.log(df.vol63.clip(0.3, 30)),
                      "off_low252": np.log1p(df.pct_from_lo252.clip(0, 500) / 100), "rsl_dd252": df.rsl_dd252.clip(-90, 0) / 100,
                      "rs_rise63": df.em_rs_rise_from_min63.clip(0, 99) / 100, "peers_rs90": np.log1p(df.g_peer_n_rs90.fillna(0).clip(0, 50))})
    return X


def fit_points(tr):
    """per-input threshold with the best RS-bucket-controlled lbl_big rate in the training rows (ours)."""
    th = {}
    y = tr.lbl_big
    for k, (col, d) in INPUTS.items():
        x = tr[col].fillna(0) if k == "peers_rs90" else tr[col]
        qs = (0.5, 0.6, 0.7, 0.8) if d > 0 else (0.5, 0.4, 0.3, 0.2)
        best = None
        for q in qs:
            cut = float(np.nanquantile(x, q))
            hit = (x >= cut) if d > 0 else (x <= cut)
            # bucket-controlled lift: mean over RS buckets of rate(hit)/rate(all), weighted by bucket positives
            lifts, w = 0.0, 0
            for b, ix in tr.groupby("bucket").groups.items():
                yb = y.loc[ix]; hb = hit.loc[ix]
                if hb.sum() < 50 or yb.mean() == 0:
                    continue
                lifts += yb[hb].mean() / yb.mean() * yb.sum(); w += yb.sum()
            score = lifts / w if w else 0
            # prefer coverage: penalise very rare cuts a little (ours)
            if best is None or score > best[0]:
                best = (score, cut, q)
        th[k] = dict(col=col, dir=d, cut=round(best[1], 4), q=best[2], lift_train=round(best[0], 2))
    return th


def score_points(df, th):
    s = np.zeros(len(df))
    for k, v in th.items():
        x = df[v["col"]].fillna(0) if k == "peers_rs90" else df[v["col"]]
        s += ((x >= v["cut"]) if v["dir"] > 0 else (x <= v["cut"])).to_numpy(float)
    return s


def walk_forward(df):
    df["PTS"] = np.nan; df["LOGIT"] = np.nan
    X = xform(df)
    ths = {}
    for Y in range(2020, 2027):
        tr = df[(df.year < Y - 1) & df.lbl_big.notna()]  # purge the year before (labels look 252 ahead)
        te = df.year == Y
        th = fit_points(tr); ths[Y] = th
        df.loc[te, "PTS"] = score_points(df[te], th)
        mu, sd = X.loc[tr.index].mean(), X.loc[tr.index].std()
        Z = ((X - mu) / sd).fillna(0)
        m = LogisticRegression(C=1.0, max_iter=500).fit(Z.loc[tr.index], tr.lbl_big.astype(int))
        df.loc[te, "LOGIT"] = m.decision_function(Z[te])
        log("wf", Y, {k: v["cut"] for k, v in th.items()})
    RES["wf_thresholds"] = {str(k): {kk: vv["cut"] for kk, vv in v.items()} for k, v in ths.items()}
    df["RAWRS"] = df.rs.astype(float)
    # ties in PTS: break by LOGIT/1000 for top-k reads only (PTS itself is integer)
    df["PTSt"] = df.PTS + df.LOGIT.rank(pct=True) * 0.001


def auc_within(y, s, grp):
    tot, w = 0.0, 0
    for _, ix in pd.Series(np.arange(len(y))).groupby(grp.values).groups.items():
        ix = np.asarray(ix); a = g.auc(y[ix], s[ix])
        if np.isfinite(a):
            k = np.nansum(y[ix] == 1); tot += a * k; w += k
    return tot / w if w else np.nan


def ranking(df):
    w = df[(df.year >= 2020) & df.LGBM.notna() & df.PTS.notna()].copy()
    out = []
    for lab in ("lbl_big", "lbl_leader63", "lbl_2x252"):
        v = w[w[lab].notna()]
        y = v[lab].to_numpy(float)
        base = y.mean()
        for s in ("LGBM", "LOGIT", "PTSt", "RAWRS"):
            x = v[s].to_numpy(float)
            r = dict(label=lab, score=s, n=len(v), base=round(base * 100, 2), auc=round(g.auc(y, x), 3),
                     auc_in_rs5=round(auc_within(y, x, v.rs5), 3))
            for h in (1, 2):
                vh = v.half.to_numpy() == h
                r[f"auc_h{h}"] = round(g.auc(y[vh], x[vh]), 3) if vh.any() else np.nan
            for k in (10, 20, 50):
                top = v.assign(_s=x).sort_values("_s", ascending=False).groupby("date").head(k)
                r[f"p@{k}"] = round(top[lab].mean() * 100, 1)
            r["lift@20"] = round(r["p@20"] / (base * 100), 1)
            dec = v.assign(_s=x).groupby("date")["_s"].rank(pct=True, ascending=False) <= 0.1
            r["top10pct_rate"] = round(v[lab][dec.values].mean() * 100, 1)
            out.append(r)
    t = pd.DataFrame(out)
    t.to_csv(OUT / "edge1_ranking.csv", index=False)
    log("\n" + t.to_string())
    # points dose curve (WF points, 2020-26)
    dose = w.groupby("PTS").agg(n=("lbl_big", "size"), big=("lbl_big", "mean"), leader63=("lbl_leader63", "mean"),
                                x2=("lbl_2x252", "mean"), mfe=("y_mfe252", "median"), xs126=("y_xs_univ126", "mean"))
    dose.to_csv(OUT / "edge1_points_dose.csv")
    log("\n" + dose.to_string())
    RES["points_dose"] = dose.reset_index().round(4).to_dict("records")


def flags(df):
    """flag definitions: per-date top 10% (as option 2) for each score, plus the live fixed threshold PTS >= k."""
    for s in ("LGBM", "LOGIT", "PTSt", "RAWRS"):
        df[f"F_{s}"] = (df.groupby("date")[s].rank(pct=True, ascending=False) <= 0.10) & df[s].notna()
    for k in (4, 5, 6):
        df[f"F_PTS{k}"] = df.PTS >= k
    # within-bucket RS-only comparison: top 10% of RAWRS inside bucket is not meaningful; keep F_RAWRS as is.


def matched_diff(d, flag, rcol):
    """same date x RS bucket: mean(flag) - mean(rest), weighted by flagged n (ours)."""
    g2 = d.groupby(["date", "bucket", flag])[rcol].agg(["mean", "size"]).unstack(flag)
    g2 = g2.dropna()
    if len(g2) == 0:
        return np.nan
    diff = g2[("mean", True)] - g2[("mean", False)]
    return float(np.average(diff, weights=g2[("size", True)]))


def through_entries(df, E):
    rows = []
    w = df[df.year >= 2020].copy()
    for en in ("pdh", "close", "urc", "e21"):
        bar = f"{en}_bar"
        for fl in ("F_LGBM", "F_LOGIT", "F_PTSt", "F_RAWRS", "F_PTS4", "F_PTS5", "F_PTS6"):
            for side in (True, False):
                d = w[w[fl] == side]
                d = d.join(E[[bar] + [f"{en}_{r}" for r in RCOLS]])
                d = c.dedup(d, bar)
                r = d[f"{en}_{c.MAIN}"]
                e = c.ev(r)
                e.update(entry=en, flag=fl, side="flag" if side else "rest")
                for h in (1, 2):
                    e[f"h{h}"] = round(r[d.half == h].mean(), 3)
                for tp in ("up", "down"):
                    e[f"tape_{tp}"] = round(r[d.tape == tp].mean(), 3)
                for rc in RCOLS[1:-1]:
                    e[rc.replace("R_st_", "")] = round(d[f"{en}_{rc}"].mean(), 3)
                rows.append(e)
            # same date x bucket matched difference
            d = w.join(E[[bar, f"{en}_{c.MAIN}"]])
            d = d[d[bar] >= 0]
            rows[-2]["matched_diff"] = round(matched_diff(d, fl, f"{en}_{c.MAIN}"), 3)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "edge1_entries.csv", index=False)
    log("\n" + t[["entry", "flag", "side", "n", "mean", "median", "win", "avg_win", "avg_loss", "r10", "max", "pf", "drop1", "drop3", "h1", "h2",
                  "tape_up", "tape_down", "prior_low_x_s50", "1atr_x_s50", "7pct_x_s50", "matched_diff"]].to_string())
    return t


def years_and_noise(df, E, flag="F_PTS5", en="pdh", reps=300):
    w = df[df.year >= 2020].join(E[[f"{en}_bar", f"{en}_{c.MAIN}"]])
    w = w[w[f"{en}_bar"] >= 0]
    rc = f"{en}_{c.MAIN}"
    yr = []
    for Y, d in w.groupby("year"):
        a = c.dedup(d[d[flag]], f"{en}_bar")[rc]; b = c.dedup(d[~d[flag]], f"{en}_bar")[rc]
        yr.append(dict(year=Y, n_flag=len(a), flag=round(a.mean(), 3), rest=round(b.mean(), 3), diff=round(a.mean() - b.mean(), 3)))
    yr = pd.DataFrame(yr)
    # noise: shuffle the flag inside date x RS bucket, keep counts; diff of deduped means
    a = c.dedup(w[w[flag]], f"{en}_bar")[rc].mean(); b = c.dedup(w[~w[flag]], f"{en}_bar")[rc].mean()
    real = a - b
    rng = np.random.default_rng(7)
    keys = (w.date.astype("int64") // 10**9).astype(str) + w.bucket
    codes = pd.factorize(keys)[0]
    fl = w[flag].to_numpy()
    order = np.argsort(codes, kind="stable")
    cs = codes[order]
    bounds = np.flatnonzero(np.diff(cs)) + 1
    segs = np.split(order, bounds)
    sims = []
    for _ in range(reps):
        f2 = np.empty_like(fl)
        for s in segs:
            f2[s] = rng.permutation(fl[s])
        a2 = c.dedup(w[f2], f"{en}_bar")[rc].mean(); b2 = c.dedup(w[~f2], f"{en}_bar")[rc].mean()
        sims.append(a2 - b2)
    sims = np.array(sims)
    return yr, dict(flag=flag, entry=en, real_diff=round(real, 3), shuffle_mean=round(sims.mean(), 3), shuffle_p95=round(np.quantile(sims, 0.95), 3),
                    shuffle_max=round(sims.max(), 3), p_value=round(((sims >= real).sum() + 1) / (reps + 1), 4), reps=reps)


def pieces(df, E, en="pdh"):
    """each input alone (live cut fit on all years), both halves: lbl_big lift and pdh R flag vs rest."""
    th = fit_points(df[df.lbl_big.notna()])
    w = df.join(E[[f"{en}_bar", f"{en}_{c.MAIN}"]])
    w = w[w[f"{en}_bar"] >= 0]
    out = []
    for k, v in th.items():
        x = w[v["col"]].fillna(0) if k == "peers_rs90" else w[v["col"]]
        hit = (x >= v["cut"]) if v["dir"] > 0 else (x <= v["cut"])
        for h in (1, 2):
            m = w.half == h
            a = c.dedup(w[m & hit], f"{en}_bar")[f"{en}_{c.MAIN}"]; b = c.dedup(w[m & ~hit], f"{en}_bar")[f"{en}_{c.MAIN}"]
            yb = w.loc[m & w.lbl_big.notna()]
            hb = hit[yb.index]
            out.append(dict(input=k, cut=v["cut"], dir=v["dir"], half=h, share=round(hit[m].mean() * 100, 1), big_hit=round(yb.lbl_big[hb].mean() * 100, 2),
                            big_rest=round(yb.lbl_big[~hb].mean() * 100, 2), R_hit=round(a.mean(), 3), R_rest=round(b.mean(), 3), n_hit=len(a)))
    t = pd.DataFrame(out)
    t.to_csv(OUT / "edge1_pieces.csv", index=False)
    log("\n" + t.to_string())
    return th


def neighbours(df, E, th, en="pdh"):
    """shift each live threshold one quantile step either way; does the PTS>=5 flag keep the sign (R and big)?"""
    w = df.join(E[[f"{en}_bar", f"{en}_{c.MAIN}"]])
    w = w[(w[f"{en}_bar"] >= 0)]
    out = []
    for k, v in th.items():
        for dq in (-0.1, 0.1):
            th2 = json.loads(json.dumps(th))
            col = v["col"]
            x = w[col].fillna(0) if k == "peers_rs90" else w[col]
            q = min(max(v["q"] + dq, 0.05), 0.95)
            th2[k]["cut"] = float(np.nanquantile(x, q))
            s = score_points(w, th2)
            for kk in (4, 5):
                f = s >= kk
                a = c.dedup(w[f], f"{en}_bar")[f"{en}_{c.MAIN}"]; b = c.dedup(w[~f], f"{en}_bar")[f"{en}_{c.MAIN}"]
                yb = w.lbl_big.notna()
                out.append(dict(input=k, q=round(q, 2), cut=round(th2[k]["cut"], 3), k=kk, n=len(a), R_flag=round(a.mean(), 3), R_rest=round(b.mean(), 3),
                                big_flag=round(w.lbl_big[f & yb].mean() * 100, 2), big_rest=round(w.lbl_big[~f & yb].mean() * 100, 2)))
    t = pd.DataFrame(out)
    t.to_csv(OUT / "edge1_neighbours.csv", index=False)
    log("\n" + t.to_string())


def early_share(df, flag):
    """share of lbl_big==1 rows flagged at that row or within the 12 prior weekly rows of the same ticker (<= 65 sessions),
    vs the same for lbl_big==0 rows (ours; mirrors option 2's '78% vs 23%' read)."""
    w = df[(df.year >= 2020) & df.lbl_big.notna()].sort_values(["j", "t"])
    res = []  # noqa: F841  (study code kept as run)
    f = w[flag].to_numpy(); t = w.t.to_numpy(); j = w.j.to_numpy()
    prior = np.zeros(len(w), bool)
    start = 0  # noqa: F841  (study code kept as run)
    last_flag_t = {}
    for i in range(len(w)):
        if f[i]:
            last_flag_t[j[i]] = t[i]
        lt = last_flag_t.get(j[i], -10**9)
        prior[i] = (t[i] - lt) <= 65
    w = w.assign(prior=prior)
    return round(w.prior[w.lbl_big == 1].mean() * 100, 1), round(w.prior[w.lbl_big == 0].mean() * 100, 1)


def list_size(df):
    out = {}
    w = df[df.year >= 2020]
    for fl in ("F_LGBM", "F_PTSt", "F_PTS4", "F_PTS5", "F_PTS6"):
        per = w.groupby("date")[fl].sum()
        lab = w[w[fl] & w.lbl_big.notna()]
        out[fl] = dict(median_per_night=float(per.median()), p10=float(per.quantile(0.1)), p90=float(per.quantile(0.9)),
                       big_rate=round(lab.lbl_big.mean() * 100, 2), leader63_rate=round(w[w[fl] & w.lbl_leader63.notna()].lbl_leader63.mean() * 100, 1),
                       x2_rate=round(w[w[fl] & w.lbl_2x252.notna()].lbl_2x252.mean() * 100, 1),
                       distinct_big_tickers=int(lab[lab.lbl_big == 1].ticker.nunique()), distinct_flag_tickers=int(w[w[fl]].ticker.nunique()),
                       early13w_big_vs_rest=early_share(df, fl))
    out["base"] = dict(big_rate=round(w.lbl_big.mean() * 100, 2), leader63=round(w.lbl_leader63.mean() * 100, 1), x2=round(w.lbl_2x252.mean() * 100, 1),
                       names_per_night=float(w.groupby("date").size().median()))
    RES["list_size"] = out
    log(json.dumps(out, indent=1))


def frozen(df):
    """live model: thresholds and logistic fit on ALL labelled years 2018-2025 (ours), saved to emergence_model.json."""
    tr = df[df.lbl_big.notna()]
    th = fit_points(tr)
    X = xform(df)
    mu, sd = X.loc[tr.index].mean(), X.loc[tr.index].std()
    m = LogisticRegression(C=1.0, max_iter=500).fit(((X.loc[tr.index] - mu) / sd).fillna(0), tr.lbl_big.astype(int))
    model = dict(version="2026-12-24", fit_rows=int(len(tr)), fit_years="2018-2025 labelled rows", label="lbl_big: RS>=90 at a 252-session closing high within 63 sessions AND a 100%+ rise within 252",
                 universe="liquid (50d $vol >= $20M, price >= $5), RS 40-89, RS < 90 on each of the last 63 sessions",
                 points={k: dict(col=v["col"], dir=v["dir"], cut=v["cut"]) for k, v in th.items()}, flag_points=5,
                 logit=dict(intercept=float(m.intercept_[0]), coef={k: float(b) for k, b in zip(X.columns, m.coef_[0])},
                            mean={k: float(v) for k, v in mu.items()}, sd={k: float(v) for k, v in sd.items()}))
    json.dump(model, open(OUT / "emergence_model.json", "w"), indent=1)
    log("frozen", json.dumps(model["points"]), model["logit"]["coef"])
    return th


def main():
    df = load()
    log("rows", len(df))
    walk_forward(df)
    ranking(df)
    flags(df)
    D = c.load_D()
    E = c.entries_R(D, df.t.values, df.j.values, look=20, cols=set(RCOLS))
    E.index = df.index
    log("entries done")
    ent = through_entries(df, E)
    RES["entries"] = ent.to_dict("records")
    for fl in ("F_PTS5", "F_LGBM", "F_LOGIT"):
        for en in ("pdh", "close"):
            yr, nz = years_and_noise(df, E, fl, en)
            yr.to_csv(OUT / f"edge1_years_{fl}_{en}.csv", index=False)
            RES[f"years_{fl}_{en}"] = yr.to_dict("records"); RES[f"noise_{fl}_{en}"] = nz
            log(fl, en, "\n" + yr.to_string(), nz)
    list_size(df)
    th = frozen(df)
    pieces(df, E)
    neighbours(df, E, th)
    # stop width for the live flag, pdh entry
    w = df[df.year >= 2020].join(E[["pdh_bar", f"pdh_{c.MAIN}", "pdh_stop_atr_main"]])
    w = c.dedup(w[w.F_PTS5], "pdh_bar")
    sw = w.groupby(pd.cut(w.pdh_stop_atr_main, [0, 0.25, 0.5, 1, 99]))[f"pdh_{c.MAIN}"].agg(["size", "mean"]).round(3)
    RES["stop_width_PTS5_pdh"] = sw.reset_index().astype(str).to_dict("records")
    log(sw)
    json.dump(RES, open(OUT / "edge1_results.json", "w"), indent=1, default=str)
    df[["date", "ticker", "t", "j", "rs", "PTS", "LOGIT", "LGBM", "F_PTS5", "F_LGBM"]].to_parquet(OUT / "edge1_scores.parquet")
    log("done")


if __name__ == "__main__":
    main()
