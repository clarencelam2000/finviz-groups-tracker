"""analyze_score.py — one calibrated leader-health score (leader-greens next/score, 2026-12-24).

Score (OURS, thresholds round numbers; picked on the full 2018-26 sample from a short list of candidates, see REPORT):
  LH = +1 close >= 10% above the 200SMA        (G1, quant-2 threshold flipped)
       +1 industry peers' median RS >= 75       (G4, quant-2 threshold flipped)
       +1 close above the 50SMA
       -1 close below the 200SMA
       -1 RS rating below 80
  range -2..+3; every input read at that session's close. The same rules at the break and on every later session.
Comparator: the 4-green-flag count at the break (G1-G4), carried unchanged through the pullback.
Inputs: states_{15,10}.parquet from build_states.py, opt1/events_15b.parquet (for the LightGBM ceiling at the break).
Writes: card_table.json, inputs_onoff.csv, levels_*.csv, calibration.json, lgbm.json, regimes.csv, robustness.json,
  score_at_break.parquet (for ../portfolio).
Rerun: python3 -I analyze_score.py   (about 5-10 min)

Repo copy (2026-12-24): scripts/leader_greens/score/ holds this study's three scripts as run; their paths point at the
study's folder (/mnt/project-files/leader-greens/next/score) like the other leader-greens scripts. Outputs kept in the
repo: knowledge/leader_greens/lh_score_card_table.json, lh_score_regimes.csv and score/ (REPORT, summary, calibration,
robustness). The app's nightly port is scripts/leader_health.py (lh_score; parity: tests/test_leader_health.py).
"""
import json
import warnings
warnings.filterwarnings("ignore")
import sys
from pathlib import Path

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
import numpy as np
import pandas as pd

import lg_core as g

HERE = Path("/mnt/project-files/leader-greens/next/score")
O1 = g.PANEL.parent / "opt1"
LABELS = ["nh120", "nh250", "final250", "q2final", "leg2x", "rs90_at63"]
HZ = dict(nh120=120, nh250=250, final250=250, q2final=252, leg2x=250, rs90_at63=63)
INPUTS = {
    "lh_200_far": dict(points=+1, rule="close >= 1.10 * SMA200(close)", note="G1, quant-2 red flag flipped"),
    "lh_peers": dict(points=+1, rule="median RS rating of the other members of the stock's Finviz industry >= 75 (needs 3+ peers; else 0 points)", note="G4"),
    "lh_above50": dict(points=+1, rule="close > SMA50(close)", note="ours"),
    "lh_below200": dict(points=-1, rule="close < SMA200(close)", note="quant-2 post-break red confirmation"),
    "lh_rs_weak": dict(points=-1, rule="RS rating (app rs_rating, 1-99) < 80", note="quant-2 post-break red confirmation"),
}


def add_score(S, g1=10.0, peer=75.0, ma50=0.0, ma200=0.0, rsc=80.0):
    """LH with optional notches (percent offsets for the MA tests). Returns a Series."""
    s50_pct = S.d_s50_atr * S.atrp  # % from the 50SMA (approx: ATR-distance x ATR%)
    s = ((S.d_s200_pct >= g1).astype(int) + (S.peer_med_rs.fillna(0) >= peer).astype(int)
         + (s50_pct > ma50).astype(int) - (S.d_s200_pct < ma200).astype(int) - (S.rs < rsc).astype(int))
    return s


_N = []


def panel_sessions():
    """Sessions in the study's panel (build_states indexes rows by d into it)."""
    if not _N:
        _N.append(len(g.load()["C"].index))
    return _N[0]


def full_window(S):
    """Each label only on rows with its whole window of bars after them, hit or miss (FULL-WINDOW, review 2026-12-24).
    States built before the fix set a hit as soon as it came but a miss only once the window had passed, so rows near the
    end of the data counted their hits and dropped their misses (new-high rates read high, final-top rates low). Same
    rule as card_numbers.py (fwd_avail >= horizon). Uses build_states' `rem` when present, else the panel's length."""
    rem = S["rem"].to_numpy(float) if "rem" in S else (panel_sessions() - 1 - S.d).to_numpy(float)
    for lb, hz in HZ.items():
        S.loc[rem < hz, lb] = np.nan
    return S


def prep(depth):
    S = full_window(pd.read_parquet(HERE / f"states_{depth}.parquet"))
    S["year"] = pd.to_datetime(S.date).dt.year
    S["half"] = np.where(S.year <= 2021, "2017-21", "2022-26")
    S["LH"] = add_score(S)
    S["G4f"] = S.G4
    # break-moment R = E5 first fill within 40 sessions (same as opt1's E5); pullback R = the fill on the next session
    S["R"] = np.where(S.day == 0, S.Rw_s50, S.Rn_s50)
    S["R_t60"] = np.where(S.day == 0, S.Rw_t60, S.Rn_t60)
    return S


def rdist(r, years=None, halves=None):
    r = pd.Series(r, dtype=float)
    d = g.dist(r.dropna())
    out = {k: (None if (isinstance(v, float) and not np.isfinite(v)) else float(v)) for k, v in d.items()}
    srt = np.sort(r.dropna().to_numpy())[::-1]
    out["mean_drop_top1"] = float(srt[1:].mean()) if len(srt) > 2 else None
    out["mean_drop_top3"] = float(srt[3:].mean()) if len(srt) > 4 else None
    if years is not None:
        yy = r.groupby(years).mean()
        out["years_positive"] = f"{int((yy > 0).sum())}/{int(yy.notna().sum())}"
        out["by_year"] = {str(k): round(float(v), 3) for k, v in yy.items() if np.isfinite(v)}
    if halves is not None:
        out["halves"] = {str(k): round(float(v), 3) for k, v in r.groupby(halves).mean().items()}
    return out


def level_table(X, key):
    rows = []
    for lv, grp in X.groupby(key):
        r = dict(level=int(lv), n_rows=len(grp), n_events=int(grp.ev.nunique()))
        for lb in LABELS:
            r[lb] = grp[lb].mean()
        for h, gh in grp.groupby("half"):
            r[f"nh120_{h}"] = gh.nh120.mean()
            r[f"R_{h}"] = gh.R.mean()
        d = g.dist(grp.R.dropna())
        r.update({f"R_{k}": v for k, v in d.items() if k in ("n", "mean", "median", "win", "avg_win", "avg_loss", "share_10r", "max")})
        r["R_t60_mean"] = grp.R_t60.mean()
        yy = grp.groupby("year").R.mean()
        r["R_years_pos"] = f"{int((yy > 0).sum())}/{int(yy.notna().sum())}"
        rows.append(r)
    return pd.DataFrame(rows)


def calib(X, key, label, years=range(2019, 2027)):
    """Walk-forward binned+isotonic calibration of P(label | score level). Train rows: label window closed before the
    test year starts (purged by the label horizon in sessions)."""
    from sklearn.isotonic import IsotonicRegression
    from sklearn.linear_model import LogisticRegression
    X = X[X[label].notna()]
    preds, ys, yrs, lvls, base = [], [], [], [], []
    hz = HZ[label]
    for Y in years:
        te = X[X.year == Y]
        if len(te) < 50:
            continue
        start_d = te.d.min()
        tr = X[X.d + hz < start_d]
        if len(tr) < 200:
            continue
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0.001, y_max=0.999, increasing="auto").fit(tr[key], tr[label])
        p = iso.predict(te[key])
        preds.append(p); ys.append(te[label].to_numpy()); yrs.append(np.full(len(te), Y)); lvls.append(te[key].to_numpy())
        base.append(np.full(len(te), tr[label].mean()))
    p, y, yr, lv, b = (np.concatenate(a) for a in (preds, ys, yrs, lvls, base))
    brier = float(np.mean((p - y) ** 2))
    brier_base = float(np.mean((b - y) ** 2))
    lp = np.log(p / (1 - p)).reshape(-1, 1)
    lr = LogisticRegression(C=1e6).fit(lp, y)
    rel = pd.DataFrame(dict(p=p, y=y, lv=lv)).groupby("lv").agg(n=("y", "size"), predicted=("p", "mean"), observed=("y", "mean"))
    by_year = {int(Y): dict(brier=float(np.mean((p[yr == Y] - y[yr == Y]) ** 2)), auc=float(g.auc(y[yr == Y], p[yr == Y])),
                            pred=float(p[yr == Y].mean()), obs=float(y[yr == Y].mean())) for Y in np.unique(yr)}
    return dict(label=label, score=key, n=int(len(y)), brier=brier, brier_base_rate=brier_base,
                brier_skill=1 - brier / brier_base, calibration_slope=float(lr.coef_[0][0]),
                calibration_intercept=float(lr.intercept_[0]), auc=float(g.auc(y, p)),
                reliability={str(int(k)): {kk: float(vv) for kk, vv in v.items()} for k, v in rel.iterrows()}, by_year=by_year)


def lgbm_wf(X, feats, label, rcol, years=range(2019, 2027), sub=1):
    import lightgbm as lgb
    X = X[X[label].notna()]
    out, P = {}, []
    hz = HZ[label]
    for Y in years:
        te = X[X.year == Y]
        if len(te) < 50:
            continue
        tr = X[X.d + hz < te.d.min()]
        if sub > 1:
            tr = tr[tr.d % sub == 0]
        if len(tr) < 300:
            continue
        m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=50, subsample=0.8,
                               subsample_freq=1, colsample_bytree=0.7, verbose=-1, n_jobs=2)
        m.fit(tr[feats], tr[label])
        p = m.predict_proba(te[feats])[:, 1]
        P.append(pd.DataFrame(dict(idx=te.index, p=p)))
        out[int(Y)] = float(g.auc(te[label], p))
    P = pd.concat(P).set_index("idx")
    Z = X.loc[P.index].assign(p=P.p)
    q = Z.p.rank(pct=True)
    return dict(label=label, auc_by_year=out, auc=float(g.auc(Z[label], Z.p)), brier=float(np.mean((Z.p - Z[label]) ** 2)),
                lift10=float(g.lift_top(Z[label], Z.p, 0.1)), R_top20=float(Z[rcol][q >= 0.8].mean()),
                R_bot20=float(Z[rcol][q <= 0.2].mean()), n=int(len(Z))), Z


def main():
    S15 = prep(15)
    S10 = prep(10)
    res = {}
    # ---- 1. each input alone, both halves, at the break and during the pullback
    S15["i_200far"] = (S15.d_s200_pct >= 10).astype(int)
    S15["i_peers"] = (S15.peer_med_rs.fillna(0) >= 75).astype(int)
    S15["i_above50"] = (S15.d_s50_atr > 0).astype(int)
    S15["i_below200"] = (S15.d_s200_pct < 0).astype(int)
    S15["i_rsweak"] = (S15.rs < 80).astype(int)
    rows = []
    for mom, X in (("break", S15[S15.day == 0]), ("pullback", S15[S15.day >= 1])):
        for f in ["i_200far", "i_peers", "i_above50", "i_below200", "i_rsweak", "G1", "G2", "G3", "G4", "G5", "G6", "P2", "P3", "P4", "R1", "R2", "R3"]:
            for h, Xh in [("all", X)] + list(X.groupby("half")):
                on, off = Xh[Xh[f] == 1], Xh[Xh[f] == 0]
                r = dict(moment=mom, input=f, half=h, share_on=Xh[f].mean())
                for lb in LABELS + ["R"]:
                    r[f"{lb}_on"] = on[lb].mean()
                    r[f"{lb}_off"] = off[lb].mean()
                rows.append(r)
    pd.DataFrame(rows).to_csv(HERE / "inputs_onoff.csv", index=False)
    # ---- 2. level tables
    for nm, X in (("break15", S15[S15.day == 0]), ("pull15", S15[S15.day >= 1]), ("break10", S10[S10.day == 0]),
                  ("pull10", S10[S10.day >= 1])):
        level_table(X, "LH").to_csv(HERE / f"levels_LH_{nm}.csv", index=False)
        level_table(X, "greens4").to_csv(HERE / f"levels_greens4_{nm}.csv", index=False)
    # pullback by days since the break
    P2 = S15[S15.day >= 1].assign(db=lambda x: pd.cut(x.day, [0, 20, 60, 126], labels=["1-20", "21-60", "61-126"]))
    P2.pivot_table(index="LH", columns="db", values=["nh120", "final250", "R"], aggfunc="mean", observed=True).to_csv(HERE / "levels_LH_pull15_by_day.csv")
    # ---- 3. head to head: LH vs greens4
    h2h = {}
    for mom, X in (("break15", S15[S15.day == 0]), ("pull15", S15[S15.day >= 1]), ("break10", S10[S10.day == 0]), ("pull10", S10[S10.day >= 1])):
        d = {}
        for key in ("LH", "greens4"):
            e = {f"auc_{lb}": float(g.auc(X[lb], X[key])) for lb in LABELS}
            for h, Xh in X.groupby("half"):
                e[f"auc_nh120_{h}"] = float(g.auc(Xh.nh120, Xh[key]))
            top, bot = X[key].max(), X[key].min()
            e["top_level"], e["bottom_level"] = int(top), int(bot)
            e["nh120_top_minus_bottom"] = float(X[X[key] == top].nh120.mean() - X[X[key] == bot].nh120.mean())
            e["final250_bottom_minus_top"] = float(X[X[key] == bot].final250.mean() - X[X[key] == top].final250.mean())
            e["R_top"], e["R_bottom"] = float(X[X[key] == top].R.mean()), float(X[X[key] == bot].R.mean())
            e["n_top"], e["n_bottom"] = int((X[key] == top).sum()), int((X[key] == bot).sum())
            e["lift_nh120_top_level"] = float(X[X[key] == top].nh120.mean() / X.nh120.mean())
            d[key] = e
        h2h[mom] = d
    res["head_to_head"] = h2h
    # ---- 4. calibration (walk-forward by year)
    cal = {}
    for mom, X in (("break15", S15[S15.day == 0]), ("pull15", S15[S15.day >= 1])):
        for key in ("LH", "greens4"):
            for lb in ("nh120", "final250", "q2final", "leg2x", "rs90_at63"):
                cal[f"{mom}|{key}|{lb}"] = calib(X, key, lb)
    json.dump(cal, open(HERE / "calibration.json", "w"), indent=1)
    res["calibration_summary"] = {k: dict(brier=round(v["brier"], 4), brier_base=round(v["brier_base_rate"], 4),
                                          skill=round(v["brier_skill"], 3), slope=round(v["calibration_slope"], 2),
                                          auc=round(v["auc"], 3)) for k, v in cal.items()}
    # ---- 5. LightGBM ceiling
    E = pd.read_parquet(O1 / "events_15b.parquet")
    lib = pd.read_parquet(O1 / "lib_15.parquet") if (O1 / "lib_15.parquet").exists() else None
    out_pref = ("nh", "final", "leg2x", "rs90", "rs80", "days_to", "xs_", "fwd", "mfe", "mae", "ret_per_day", "half_back",
                "new_hi", "dd_before", "race_", "squat", "E0_", "E1_", "E2_", "E3_", "E4_", "E5_", "E6_")
    feats_b = [c for c in E.columns if c not in ("t", "j", "pk_i", "q_i", "pk", "date", "ticker") and not c.startswith(out_pref)
               and pd.api.types.is_numeric_dtype(E[c])]
    Bx = S15[S15.day == 0].set_index("ev")
    EB = E.copy()
    for c in ("year", "d", "LH", "greens4", "R"):
        EB[c] = Bx[c].reindex(EB.index).to_numpy()
    for lb in LABELS:
        EB[lb] = Bx[lb].reindex(EB.index).to_numpy()
    if lib is not None:
        EB = pd.concat([EB, lib.add_prefix("L_").set_index(EB.index)], axis=1)
        feats_b += [c for c in EB.columns if c.startswith("L_") and pd.api.types.is_numeric_dtype(EB[c])]
    lg = {}
    for lb in ("nh120", "final250", "leg2x", "rs90_at63"):
        r, Z = lgbm_wf(EB, feats_b, lb, "R")
        r["LH_auc_same_rows"] = float(g.auc(Z[lb], Z.LH))
        r["greens4_auc_same_rows"] = float(g.auc(Z[lb], Z.greens4))
        lg[f"break15|{lb}"] = r
        print("lgbm break", lb, round(r["auc"], 3), round(r["LH_auc_same_rows"], 3), flush=True)
    feats_p = ["day", "dd_pk", "rs", "rs_chg", "cG1", "cG2", "cG4", "peer_med_rs", "P1", "P2", "P3", "P4", "R1", "R2", "R3", "R4",
               "R5", "d_s50_atr", "d_e21_atr", "d_s200_pct", "ret126", "rsl_dist", "closes_under50", "streak50", "maxstreak50",
               "vol5", "atrp", "qqq_up", "vix", "lead_hi", "b_vol_ratio", "b_retrace", "b_d_s200", "b_ret126", "b_peer", "b_rs",
               "G1", "G2", "G3", "G4", "G5", "G6"]
    PP = S15[S15.day >= 1]
    for lb in ("nh120", "final250"):
        r, Z = lgbm_wf(PP, feats_p, lb, "R", sub=3)
        r["LH_auc_same_rows"] = float(g.auc(Z[lb], Z.LH))
        r["greens4_auc_same_rows"] = float(g.auc(Z[lb], Z.greens4))
        lg[f"pull15|{lb}"] = r
        print("lgbm pull", lb, round(r["auc"], 3), round(r["LH_auc_same_rows"], 3), flush=True)
    json.dump(lg, open(HERE / "lgbm.json", "w"), indent=1)
    res["lgbm"] = lg
    # ---- 6. regimes
    rg = []
    for mom, X in (("break15", S15[S15.day == 0]), ("pull15", S15[S15.day >= 1])):
        for reg in ("qqq_up", "vix_hi", "lead_hi"):
            for val, Xr in X.groupby(reg):
                for lv, grp in Xr.groupby("LH"):
                    rg.append(dict(moment=mom, regime=reg, value=val, LH=lv, n=len(grp), nh120=grp.nh120.mean(),
                                   final250=grp.final250.mean(), R=grp.R.mean(), nR=grp.R.notna().sum()))
                rg.append(dict(moment=mom, regime=reg, value=val, LH="auc_nh120", n=len(Xr), nh120=g.auc(Xr.nh120, Xr.LH)))
    pd.DataFrame(rg).to_csv(HERE / "regimes.csv", index=False)
    # ---- 7. robustness: notches either side, dose monotone, years
    rob = {}
    notches = dict(g1=(5.0, 10.0, 15.0), peer=(70.0, 75.0, 80.0), ma50=(-2.0, 0.0, 2.0), ma200=(-2.0, 0.0, 2.0), rsc=(75.0, 80.0, 85.0))
    for mom, X in (("break15", S15[S15.day == 0]), ("pull15", S15[S15.day >= 1])):
        rr = {}
        for par, vals in notches.items():
            for v in vals:
                s = add_score(X, **{par: v})
                top, bot = s.max(), s.min()
                lv = X.assign(s=s).groupby("s").agg(nh=("nh120", "mean"), R=("R", "mean"))
                rr[f"{par}={v}"] = dict(auc_nh120=float(g.auc(X.nh120, s)), auc_final=float(g.auc(X.final250, s)),
                                        R_top=float(X[s == top].R.mean()), R_bottom=float(X[s == bot].R.mean()),
                                        nh_monotone=bool(lv.nh.is_monotonic_increasing),
                                        R_top_minus_bottom=float(X[s == top].R.mean() - X[s == bot].R.mean()))
        # each input dropped
        lv = X.groupby("LH").agg(nh=("nh120", "mean"), fin=("final250", "mean"), R=("R", "mean"))
        rr["dose"] = dict(nh120_monotone=bool(lv.nh.is_monotonic_increasing), final_monotone=bool(lv.fin.is_monotonic_decreasing),
                          R_by_level={str(int(k)): float(v) for k, v in lv.R.items()})
        yy = X.groupby(["year", "LH"]).nh120.mean().unstack()
        rr["nh120_top_minus_bottom_by_year"] = {str(k): float(v) for k, v in (yy[yy.columns.max()] - yy[yy.columns.min()]).items()}
        ry = X.groupby(["year", "LH"]).R.mean().unstack()
        rr["R_top_minus_bottom_by_year"] = {str(k): float(v) for k, v in (ry[ry.columns.max()] - ry[ry.columns.min()]).items()}
        rob[mom] = rr
    json.dump(rob, open(HERE / "robustness.json", "w"), indent=1, default=float)
    # ---- 8. card table
    card = dict(
        name="Leader health (LH)", version="2026-12-24", built_by="next/score/analyze_score.py",
        applies_to="a stock that was a top-RS leader (liquid: 50d $vol >= $20M, price >= $5; RS >= 90 at a 252-session closing high) and has since closed 15% (or 10%) below its highest close since that high, within 126 sessions; shown from the break day until it closes above that peak or 126 sessions pass",
        all_definitions_ours=True, owner_rules_used=["U&R stop 0.1 ATR under the entry day's low (owner)"],
        inputs={k: v for k, v in INPUTS.items()},
        score_rule="LH = sum of points of the inputs that are true at today's close; range -2..+3",
        labels=dict(nh120="closes above the prior peak within 120 sessions", nh250="... within 250", final250="no close above the peak within 250",
                    q2final="quant-2 'final': no new high within 252 and a close at or below 65% of the peak within 252",
                    leg2x="a high at 2x today's close within 250 sessions", rs90_at63="RS rating >= 90 63 sessions later"),
        R_definition=("E5: U&R of the prior-day low, filled at the prior low on a day that trades under it and back up to it; stop 0.1 ATR under "
                      "that day's low (owner); exit on a close under the 50SMA; 0.02 ATR slippage a side. At the break: the first such fill "
                      "within 40 sessions. During the pullback: a fill on the next session (tonight's score, tomorrow's order)."),
        caveats=["survivorship: today's names only, rates lean high", "daily bars: the fill day cannot stop out and the stop uses the full day's low; "
                 "the study's hourly review put the daily U&R reads ~15-30% too high", "LH and its thresholds were chosen on the same 2018-26 sample "
                 "(walk-forward calibration only re-fits the level rates)"],
        moments={})
    for depth, SS in ((15, S15), (10, S10)):
        for mom, X in (("at_break", SS[SS.day == 0]), ("during_pullback", SS[SS.day >= 1])):
            base = {lb: float(X[lb].mean()) for lb in LABELS}
            base["R"] = rdist(X.R, X.year, X.half)
            lv = {}
            for k, grp in X.groupby("LH"):
                e = dict(n_rows=int(len(grp)), n_events=int(grp.ev.nunique()))
                e.update({lb: float(grp[lb].mean()) for lb in LABELS})
                e["R"] = rdist(grp.R, grp.year, grp.half)
                e["R_t60_exit_mean"] = float(grp.R_t60.mean())
                lv[str(int(k))] = e
            card["moments"][f"depth{depth}_{mom}"] = dict(base_rates=base, levels=lv,
                                                          calibrated=({lb: {k: v["predicted"] for k, v in cal[f"{'break15' if mom == 'at_break' else 'pull15'}|LH|{lb}"]["reliability"].items()}
                                                                       for lb in ("nh120", "final250", "q2final", "leg2x", "rs90_at63")} if depth == 15 else None))
    json.dump(card, open(HERE / "card_table.json", "w"), indent=1, default=float)
    json.dump(res, open(HERE / "summary.json", "w"), indent=1, default=float)
    # score at the break for the portfolio sim
    S15[S15.day == 0][["ev", "LH", "greens4"]].rename(columns={"LH": "score"}).to_parquet(HERE / "score_at_break.parquet")
    print(json.dumps(res["head_to_head"], indent=1, default=float)[:4000])
    print(json.dumps(res["calibration_summary"], indent=1)[:3000])


if __name__ == "__main__":
    main()
