"""analyze_trades.py — option 3 step 4: do member entries inside ignited groups beat the same entries outside, on
the same dates, in managed R? All choices ours except the owner's stops.

Inside(def) = an ignition event of that definition in any of the name's groups in the 63 sessions before the entry
day (event age 0..62 at k-1). Outside = no event of that definition in its groups in the last 126 sessions.
Same-date comparison: outside trades restricted to dates with >= 1 inside trade; also a per-date matched difference.
Writes trades_ign.csv (def x entry x R column), trades_best.json (full EV notes, halves, years, tape, stop-width,
age buckets, leaders-of-group, wf group rank, trader-side counts), hc_trades.json (hill climb on group state).
Rerun: python3 -I analyze_trades.py   (~5 min)
"""
import json
import sys
import warnings

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

warnings.filterwarnings("ignore")
OUT = Path("/mnt/project-files/leader-greens/opt3")
MAIN = "R_st_01atr_daylow_x_s50"
RCOLS = ["R_st_01atr_daylow_x_s50", "R_st_01atr_daylow_x_e21", "R_st_01atr_daylow_x_tr3", "R_st_01atr_daylow_x_t60",
         "R_st_01atr_daylow_x_s50_be1", "R_st_prior_low_x_s50", "R_st_prior_low_x_e21", "R_st_daylow_x_s50",
         "R_st_swing10_x_s50", "R_st_7pct_x_s50", "R_st_8pct_x_s50", "R_st_1atr_x_s50", "R_st_15atr_x_s50",
         "R_st_2atr_x_s50", "R_st_2atr_x_tr3", "R_st_1atr_x_tr3"]
INSIDE = 63
OUTSIDE = 126


def dd(x):
    d = g.dist(x)
    return {k: (float(v) if v is not None else None) for k, v in d.items()}


def matched_diff(df, y, ins, out_):
    a = df[ins].groupby("t")[y].agg(["mean", "size"])
    b = df[out_].groupby("t")[y].mean()
    j = a.join(b.rename("o"), how="inner")
    return float(np.average(j["mean"] - j["o"], weights=j["size"])), int(len(j))


def main():
    T = pd.read_parquet(OUT / "trades.parquet")
    T["year"] = T.date.dt.year
    T["half"] = np.where(T.year <= 2021, 1, 2)
    T["tape"] = np.where(T.gs_mk_qqq_ab200 == 1, "up", "down")
    defs = [c[4:] for c in T.columns if c.startswith("age_")]
    rows = []
    for dn in defs:
        a = T[f"age_{dn}"]
        ins, out_ = a < INSIDE, a >= OUTSIDE
        dates_in = set(T.loc[ins, "t"])
        out_s = out_ & T.t.isin(dates_in)
        for en in ("E1", "E2", "E3", "ALL"):
            m = (T.entry == en) if en != "ALL" else pd.Series(True, index=T.index)
            for rc in RCOLS:
                xi, xo = T.loc[ins & m, rc].dropna(), T.loc[out_s & m, rc].dropna()
                if len(xi) < 30:
                    continue
                md, nd = matched_diff(T[m], rc, ins[m], out_s[m])
                di, do = g.dist(xi), g.dist(xo)
                r = dict(defn=dn, entry=en, rcol=rc, n_in=len(xi), n_out=len(xo), mean_in=di["mean"], mean_out=do["mean"],
                         diff=di["mean"] - do["mean"], matched_diff=md, matched_dates=nd, win_in=di["win"], win_out=do["win"],
                         r5_in=di["share_5r"], r5_out=do["share_5r"], r10_in=di["share_10r"], r10_out=do["share_10r"],
                         med_in=di["median"], med_out=do["median"])
                for h in (1, 2):
                    r[f"h{h}_diff"] = T.loc[ins & m & (T.half == h), rc].mean() - T.loc[out_s & m & (T.half == h), rc].mean()
                for tp in ("up", "down"):
                    r[f"{tp}_diff"] = T.loc[ins & m & (T.tape == tp), rc].mean() - T.loc[out_s & m & (T.tape == tp), rc].mean()
                yi = T[ins & m].groupby("year")[rc].mean()
                yo = T[out_s & m].groupby("year")[rc].mean()
                r["years_pos"] = int(((yi - yo) > 0).sum())
                r["years"] = int((yi - yo).notna().sum())
                rows.append(r)
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "trades_ign.csv", index=False)
    show = R[(R.rcol == MAIN)].sort_values("matched_diff", ascending=False)
    print(show[["defn", "entry", "n_in", "n_out", "mean_in", "mean_out", "diff", "matched_diff", "win_in", "win_out",
                "r10_in", "r10_out", "h1_diff", "h2_diff", "up_diff", "down_diff", "years_pos", "years"]].round(3).head(40).to_string(index=False))
    # pick the best definition on ALL entries main R by matched diff with n_in >= 1000 (ours)
    cand = R[(R.rcol == MAIN) & (R.entry == "ALL") & (R.n_in >= 1000)].sort_values("matched_diff", ascending=False)
    best = cand.defn.iloc[0]
    print("BEST", best)
    out = dict(best=best, ranking=cand[["defn", "n_in", "mean_in", "mean_out", "matched_diff", "h1_diff", "h2_diff",
                                         "years_pos", "years"]].to_dict("records"))
    a = T[f"age_{best}"]
    ins, out_ = a < INSIDE, (a >= OUTSIDE) & T.t.isin(set(T.loc[a < INSIDE, "t"]))
    out["ev_notes"] = {}
    for en in ("E1", "E2", "E3", "ALL"):
        m = (T.entry == en) if en != "ALL" else pd.Series(True, index=T.index)
        for rc in RCOLS:
            out["ev_notes"][f"{en}|{rc}"] = dict(inside=dd(T.loc[ins & m, rc]), outside=dd(T.loc[out_ & m, rc]))
    # check run: stops >= 0.1 ATR
    ck = T.stop_atr_main >= 0.1
    out["check_stop_ge_0p1atr"] = {en: dict(inside=dd(T.loc[ins & ck & ((T.entry == en) if en != "ALL" else True), MAIN]),
                                            outside=dd(T.loc[out_ & ck & ((T.entry == en) if en != "ALL" else True), MAIN]))
                                   for en in ("E1", "E2", "E3", "ALL")}
    bins = [0, 0.05, 0.1, 0.25, 0.5, 1, 99]
    sw = pd.cut(T.stop_atr_main, bins)
    out["stop_width"] = {str(b): dict(inside=dd(T.loc[ins & (sw == b), MAIN]), outside=dd(T.loc[out_ & (sw == b), MAIN]))
                         for b in sw.cat.categories}
    out["stop_pct_price"] = dict(inside=float((T.stop_atr_main * T.atrp)[ins].median()), outside=float((T.stop_atr_main * T.atrp)[out_].median()))
    # age buckets (all defs main R ALL entries; best def detail)
    ab = {}
    for lo, hi in ((0, 5), (5, 21), (21, 63), (63, 126), (126, 252)):
        mm = (a >= lo) & (a < hi)
        ab[f"{lo}-{hi}"] = dd(T.loc[mm & T.t.isin(set(T.loc[ins, 't'])), MAIN])
    ab["outside"] = dd(T.loc[out_, MAIN])
    out["age_buckets_best"] = ab
    out["by_year"] = pd.DataFrame({"inside": T[ins].groupby("year")[MAIN].mean(), "outside": T[out_].groupby("year")[MAIN].mean(),
                                   "n_in": T[ins].groupby("year")[MAIN].size()}).reset_index().to_dict("records")
    out["by_tape"] = pd.DataFrame({"inside": T[ins].groupby("tape")[MAIN].mean(), "outside": T[out_].groupby("tape")[MAIN].mean(),
                                   "n_in": T[ins].groupby("tape")[MAIN].size()}).reset_index().to_dict("records")
    # how trades end (main)
    out["why_main"] = dict(inside=T[ins].groupby("why_main")[MAIN].agg(["size", "mean"]).reset_index().to_dict("records"),
                           outside=T[out_].groupby("why_main")[MAIN].agg(["size", "mean"]).reset_index().to_dict("records"))
    out["hold_main"] = dict(inside=float(T.loc[ins, "hold_main"].median()), outside=float(T.loc[out_, "hold_main"].median()),
                            inside_10r=float(T.loc[ins & (T[MAIN] >= 10), "hold_main"].median()))
    # walk-forward group ranking through entries (industry pred rank, top decile vs rest, same dates)
    if T.ind_pred_rank.notna().any():
        wf = {}
        for lo, hi in ((0.9, 1.01), (0.8, 0.9), (0.5, 0.8), (0.2, 0.5), (0, 0.2)):
            mm = (T.ind_pred_rank >= lo) & (T.ind_pred_rank < hi)
            wf[f"{lo}-{hi}"] = dd(T.loc[mm, MAIN])
        wf["top_dec_by_half"] = {h: float(T.loc[(T.ind_pred_rank >= 0.9) & (T.half == h), MAIN].mean() - T.loc[(T.ind_pred_rank < 0.9) & (T.half == h), MAIN].mean()) for h in (1, 2)}
        out["wf_group_rank"] = wf
    # momentum-rank baseline (ours): industry in top decile by 63d return
    mb = {}
    for lo, hi in ((0.9, 1.01), (0.5, 0.9), (0, 0.5)):
        mm = (T.gs_rk_g_ret63 >= lo) & (T.gs_rk_g_ret63 < hi)
        mb[f"{lo}-{hi}"] = dd(T.loc[mm, MAIN])
    out["industry_mom63_rank"] = mb
    # leaders of the leading group: top-3 by RS (and by ATR%) of the ignited group at the event, traded within 63
    LM = pd.read_parquet(OUT / "leader_members.parquet")
    lm = LM[LM.defn == best].copy()
    for p in ("p_rs", "p_atrp", "p_rs90_days63", "p_dv50"):
        lm[f"rk_{p}"] = lm.groupby(["t", "gi"])[p].rank(ascending=False, method="first")
    lm = lm.sort_values("t")
    res = {}
    Ti = T[ins].copy()
    Ti = Ti.sort_values("t")
    for p in ("p_rs", "p_atrp", "p_rs90_days63", "p_dv50"):
        top = lm[lm[f"rk_{p}"] <= 3][["t", "ticker"]].rename(columns={"t": "te"})
        mg = pd.merge_asof(Ti[["t", "ticker", MAIN]].reset_index(), top.sort_values("te"), left_on="t", right_on="te", by="ticker",
                           direction="backward", allow_exact_matches=False)
        is_top = (mg.t - mg.te) <= INSIDE
        res[p] = dict(top3=dd(mg.loc[is_top, MAIN]), rest=dd(mg.loc[~is_top, MAIN]))
    out["leaders_of_group_trades"] = res
    # trader side: entries available per event within 63 sessions; false alarms
    ev = pd.read_parquet(OUT / "gevents.parquet", columns=["def", "t", "gi", "group", "y_g_xsmed63", "y_g_topdec_at63"])
    ev = ev[ev["def"] == best]
    G = json.load(open(OUT / "groups.json"))
    cnt, rsum, fa = [], [], []
    Tg = T[["t", "ticker", MAIN, "entry"]]
    byt = {tk: d for tk, d in Tg.groupby("ticker")}
    for e in ev.itertuples():
        mem = G[e.group]
        tot, n_ = 0.0, 0
        for tk in mem:
            d = byt.get(tk)
            if d is None:
                continue
            w = d[(d.t > e.t) & (d.t <= e.t + INSIDE)]
            n_ += len(w)
            tot += w[MAIN].sum()
        cnt.append(n_)
        rsum.append(tot)
        fa.append(e.y_g_xsmed63)
    ev = ev.assign(n_trades=cnt, sum_r=rsum)
    out["trader_side"] = dict(events=len(ev), trades_per_event_median=float(np.median(cnt)), trades_per_event_mean=float(np.mean(cnt)),
                              avg_R_per_trade_good=float(ev.loc[ev.y_g_xsmed63 > 0, "sum_r"].sum() / max(ev.loc[ev.y_g_xsmed63 > 0, "n_trades"].sum(), 1)),
                              avg_R_per_trade_false_alarm=float(ev.loc[ev.y_g_xsmed63 <= 0, "sum_r"].sum() / max(ev.loc[ev.y_g_xsmed63 <= 0, "n_trades"].sum(), 1)),
                              sum_R_per_event_good=float(ev.loc[ev.y_g_xsmed63 > 0, "sum_r"].mean()),
                              sum_R_per_event_false_alarm=float(ev.loc[ev.y_g_xsmed63 <= 0, "sum_r"].mean()),
                              share_false_alarm=float((ev.y_g_xsmed63 <= 0).mean()))
    # simple portfolio view (ours): 0.4% risk per trade (under his 0.5% max), R summed per year -> % of account, no compounding
    yr = T[ins].groupby("year")[MAIN].agg(["sum", "size"])
    yo = T[out_].groupby("year")[MAIN].agg(["mean"])
    out["portfolio_0p4pct"] = dict(inside_pct_per_year=(yr["sum"] * 0.4).round(1).to_dict(), trades_per_year=yr["size"].to_dict(),
                                   note="every inside trade at 0.4% risk, no capacity cap, no compounding (ours, rough)")
    json.dump(out, open(OUT / "trades_best.json", "w"), indent=1, default=float)
    print(json.dumps({k: out[k] for k in ("best", "check_stop_ge_0p1atr", "age_buckets_best", "by_tape", "trader_side", "hold_main")}, default=float, indent=1)[:6000])
    print(json.dumps(out.get("wf_group_rank", {}), default=float)[:3000])
    print(json.dumps(out["industry_mom63_rank"], default=float)[:2000])
    print(json.dumps(out["leaders_of_group_trades"], default=float)[:3000])

    # ---- hill climb on group state (gs_*) + trade context, main R, train one half test the other ----
    sys.path.insert(0, "/mnt/project-files/leader-greens/code")
    import analyze_events as ae
    feats = [c for c in T.columns if c.startswith("gs_")] + ["rs_prev", "atrp"] + [f"age_{d}" for d in defs]
    Tm = T[T[MAIN].notna()].reset_index(drop=True)
    for c in feats:
        Tm[c] = Tm[c].astype(float).replace(10 ** 6, 999)
    hc = {}
    for en in ("ALL", "E1", "E2", "E3"):
        sub = Tm if en == "ALL" else Tm[Tm.entry == en].reset_index(drop=True)
        h1, h2 = (sub.half == 1).to_numpy(), (sub.half == 2).to_numpy()
        hc[en] = dict(train_h1=ae.hill_climb(sub, feats, MAIN, h1, h2, min_n=max(300, len(sub) // 50)),
                      train_h2=ae.hill_climb(sub, feats, MAIN, h2, h1, min_n=max(300, len(sub) // 50)))
    json.dump(hc, open(OUT / "hc_trades.json", "w"), indent=1, default=float)
    for en in hc:
        for k in hc[en]:
            for r in hc[en][k][:3]:
                print(en, k, r)
    # single-feature IC of group state vs trade R (rank corr), by half
    from scipy.stats import spearmanr
    sc = []
    for c in feats:
        x = Tm[c]
        r = dict(feature=c, ic=spearmanr(x, Tm[MAIN], nan_policy="omit")[0])
        for h in (1, 2):
            mm = Tm.half == h
            r[f"ic_h{h}"] = spearmanr(x[mm], Tm.loc[mm, MAIN], nan_policy="omit")[0]
        q = pd.qcut(x.rank(method="first"), 5, labels=False)
        mq = Tm.groupby(q)[MAIN].mean()
        r["q1"], r["q5"] = mq.iloc[0], mq.iloc[-1]
        r["r10_q5"] = (Tm.loc[q == 4, MAIN] >= 10).mean()
        r["r10_q1"] = (Tm.loc[q == 0, MAIN] >= 10).mean()
        sc.append(r)
    S = pd.DataFrame(sc).sort_values("ic")
    S.to_csv(OUT / "trade_feat_scan.csv", index=False)
    print(S.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
