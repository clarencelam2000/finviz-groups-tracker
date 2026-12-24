"""edge3_groups.py — GROUP 200-day slope rank: live definition, dose curves, member trades, 'top 3 when a group takes off'
(next/edges, 2026-12-24). Every choice OURS. Survivorship: today's members and today's Finviz industry lists.

Group index = option 3's / the app's basket index (opt3/gidx.parquet): compounds the MEDIAN member's daily return; Finviz
industries with >= 5 members that have bars (122). Slope_N = % change of the index's 200-day SMA over N sessions
(N = 10 / 21 / 42 / 63 compared; live N = 21, ours). Rank = percentile of the slope across industries that night.
Reads:
  1. group level, weekly dates 2018-2026: per-date rank IC of slope_N with the group's next 63 / 126-session excess over
     the median group; dose by slope decile; halves; years; tape (QQQ vs its 200SMA).
  2. member trades, honest entries only (common.py: close / U&R filled at the close / prior-day-high break / 21EMA
     reclaim, within 20 sessions of the weekly date), liquid members with RS >= 80 (and RS >= 90; and all liquid members for
     the close entry), deduplicated per (ticker, entry bar) inside each decile; dose by the member's industry decile.
  3. 'takes off': an industry's slope rank enters the top decile after >= 63 sessions out of it (daily). Its top 3 liquid
     members by RS at that close vs (a) the group's other liquid members, (b) the top 3 by RS of every industry outside the
     top decile that day, (c) the top 3 of industries already in the top decile; honest entries R + path (fwd 63/126,
     max gain 126, 2x within 252, RS >= 90 63 sessions later).
Floors: halves, noise (shuffle decile labels across groups within date, 300 reps, for the top-decile-minus-rest member R),
drop top 1/3 trades; checklist: dose, neighbour N, years, entries, pieces.
Rerun: python3 -I scripts/leader_greens/edges/edge3_groups.py   (~4 min)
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

T0 = time.time()
OUT = c.HERE
MAIN = c.MAIN
RES = {}
NS = (10, 21, 42, 63)
NLIVE = 21


def log(*a):
    print(round(time.time() - T0), *a, flush=True)


def slopes(idx):
    s200 = idx.rolling(200, min_periods=200).mean()
    return {n: (s200 / s200.shift(n) - 1) * 100 for n in NS}


def group_level(idx, S, D, dates):
    fwd = {h: idx.shift(-h) / idx - 1 for h in (63, 126)}
    xs = {h: f.sub(f.median(axis=1), axis=0) * 100 for h, f in fwd.items()}
    q = D["qqq"].reindex(idx.index); up = q > q.rolling(200).mean()
    rows = []
    for n in NS:
        rk = S[n].rank(axis=1, pct=True)
        for h in (63, 126):
            ic = []
            for d in dates:
                a = S[n].loc[d]; b = xs[h].loc[d]; m = a.notna() & b.notna()
                if m.sum() > 20:
                    ic.append((d, a[m].rank().corr(b[m].rank())))
            ic = pd.Series(dict(ic))
            rows.append(dict(N=n, h=h, ic=round(ic.mean(), 4), t=round(ic.mean() / ic.std() * np.sqrt(len(ic)), 1), pos=round((ic > 0).mean(), 2),
                             h1=round(ic[ic.index.year <= 2021].mean(), 4), h2=round(ic[ic.index.year >= 2022].mean(), 4),
                             up=round(ic[up.reindex(ic.index).values].mean(), 4), down=round(ic[~up.reindex(ic.index).values].mean(), 4),
                             yrs_pos=int((ic.groupby(ic.index.year).mean() > 0).sum()), yrs=int(ic.index.year.nunique()),
                             by_year=ic.groupby(ic.index.year).mean().round(3).to_dict()))
    t = pd.DataFrame(rows); t.to_csv(OUT / "edge3_group_ic.csv", index=False); log("\n" + t.drop(columns="by_year").to_string())
    RES["group_ic"] = rows
    # dose by decile (live N)
    rk = S[NLIVE].rank(axis=1, pct=True)
    dec = np.ceil(rk * 10).clip(1, 10)
    recs = []  # noqa: F841  (study code kept as run)
    for d in dates:
        for h in (63, 126):
            pass
    st = pd.DataFrame({"dec": dec.loc[dates].stack(), "xs63": xs[63].loc[dates].stack(), "xs126": xs[126].reindex(dates).stack()}).dropna(subset=["dec"])
    st["year"] = st.index.get_level_values(0).year
    dose = st.groupby("dec").agg(n=("xs63", "size"), xs63=("xs63", "mean"), xs63_med=("xs63", "median"), xs126=("xs126", "mean"),
                                  hit63=("xs63", lambda s: (s > 0).mean())).round(3)
    dose_h = st.groupby([np.where(st.year <= 2021, "h1", "h2"), "dec"]).xs63.mean().unstack(0).round(2)
    dose = dose.join(dose_h)
    dose.to_csv(OUT / "edge3_group_dose.csv"); log("\n" + dose.to_string())
    RES["group_dose"] = dose.reset_index().to_dict("records")
    yr = st.assign(top=st.dec == 10, bot=st.dec == 1).groupby("year").apply(lambda d: pd.Series(dict(top=d.xs63[d.top].mean(), rest=d.xs63[~d.top].mean(),
                                                                                                  top2=d.xs63[d.dec >= 9].mean()))).round(2)
    yr.to_csv(OUT / "edge3_group_years.csv"); log("\n" + yr.to_string())
    RES["group_years"] = yr.reset_index().to_dict("records")
    return dec


def member_events(D, dec, dates, t2i):
    C = D["C"]; RS = D["RS"].to_numpy(float); liq = D["liq"].to_numpy(bool)
    pos = {d: i for i, d in enumerate(C.index)}
    gcol = {gname: k for k, gname in enumerate(dec.columns)}
    jg = np.array([gcol.get("I:" + t2i[t], -1) if t in t2i else -1 for t in C.columns])
    decA = dec.to_numpy(float)
    rows = []
    for d in dates:
        t = pos[d]
        ok = liq[t] & (jg >= 0) & np.isfinite(RS[t])
        jj = np.flatnonzero(ok)
        dv = decA[dec.index.get_loc(d), jg[jj]]
        rows.append(pd.DataFrame(dict(t=t, j=jj, rs=RS[t, jj], dec=dv, gi=jg[jj])))
    ev = pd.concat(rows, ignore_index=True).dropna(subset=["dec"])
    ev["date"] = C.index[ev.t.values]; ev["year"] = ev.date.dt.year; ev["half"] = np.where(ev.year <= 2021, 1, 2)
    q = D["qqq"].to_numpy(float); qs = pd.Series(q).rolling(200).mean().to_numpy(); ev["up"] = q[ev.t.values] > qs[ev.t.values]
    return ev.reset_index(drop=True)


def member_trades(D, ev):
    cols = {MAIN, "R_st_prior_low_x_s50", "R_st_1atr_x_s50", "R_st_8pct_x_s50"}
    E = c.entries_R(D, ev.t.values, ev.j.values, look=20, cols=cols)
    ev = pd.concat([ev, E], axis=1)
    rows = []
    for uni, m in (("rs80", ev.rs >= 80), ("rs90", ev.rs >= 90), ("all", ev.rs >= 0)):
        for en in ("close", "urc", "pdh", "e21"):
            if uni == "all" and en != "close":
                continue
            for dcl in range(1, 11):
                d = c.dedup(ev[m & (ev.dec == dcl)], f"{en}_bar")
                r = d[f"{en}_{MAIN}"]
                e = c.ev(r)
                e.update(uni=uni, entry=en, dec=dcl, h1=round(r[d.half == 1].mean(), 3), h2=round(r[d.half == 2].mean(), 3),
                         up=round(r[d.up].mean(), 3), down=round(r[~d.up].mean(), 3), prior_low=round(d[f"{en}_R_st_prior_low_x_s50"].mean(), 3),
                         atr1=round(d[f"{en}_R_st_1atr_x_s50"].mean(), 3), pct8=round(d[f"{en}_R_st_8pct_x_s50"].mean(), 3))
                rows.append(e)
    t = pd.DataFrame(rows); t.to_csv(OUT / "edge3_member_dose.csv", index=False)
    log("\n" + t[["uni", "entry", "dec", "n", "mean", "median", "win", "avg_win", "r10", "max", "drop1", "drop3", "h1", "h2", "up", "down", "prior_low", "atr1", "pct8"]].to_string())
    # top decile vs rest, top-2 deciles vs rest: years + noise
    out = {}
    for en in ("pdh", "close", "urc", "e21"):
        m = ev.rs >= 80
        for lab, sel in (("top10", ev.dec == 10), ("top20", ev.dec >= 9), ("bottom10", ev.dec == 1)):
            a = c.dedup(ev[m & sel], f"{en}_bar"); b = c.dedup(ev[m & ~sel], f"{en}_bar")
            ya = a.groupby("year")[f"{en}_{MAIN}"].mean(); yb = b.groupby("year")[f"{en}_{MAIN}"].mean()
            out[f"{en}_{lab}"] = dict(sel=round(a[f"{en}_{MAIN}"].mean(), 3), rest=round(b[f"{en}_{MAIN}"].mean(), 3), n=len(a),
                                     yrs_ahead=int((ya - yb > 0).sum()), yrs=int((ya - yb).notna().sum()), by_year=(ya - yb).round(2).to_dict())
    RES["member_top_vs_rest"] = out; log(json.dumps(out, indent=0, default=str))
    # noise: shuffle group deciles across groups within date (members keep their group, groups get random deciles)
    nz = {}
    for en in ("pdh", "close"):
        m = ev[(ev.rs >= 80) & (ev[f"{en}_bar"] >= 0)]
        real = c.dedup(m[m.dec >= 9], f"{en}_bar")[f"{en}_{MAIN}"].mean() - c.dedup(m[m.dec < 9], f"{en}_bar")[f"{en}_{MAIN}"].mean()
        rng = np.random.default_rng(9); sims = []
        gd = m[["t", "gi", "dec"]].drop_duplicates(["t", "gi"])
        for _ in range(200):
            perm = gd.groupby("t").dec.transform(lambda s: rng.permutation(s.values))  # noqa: B023  (study code kept as run)
            mp = dict(zip(zip(gd.t, gd.gi), perm))
            d2 = np.array([mp[(a, b)] for a, b in zip(m.t, m.gi)])
            sims.append(c.dedup(m[d2 >= 9], f"{en}_bar")[f"{en}_{MAIN}"].mean() - c.dedup(m[d2 < 9], f"{en}_bar")[f"{en}_{MAIN}"].mean())
        sims = np.array(sims)
        nz[en] = dict(real_top20_minus_rest=round(real, 3), shuffle_mean=round(sims.mean(), 3), p95=round(np.quantile(sims, 0.95), 3),
                      p=round(((sims >= real).sum() + 1) / 201, 4))
    RES["member_noise"] = nz; log(nz)
    return ev


def takeoff(D, S, t2i):
    rk = S[NLIVE].rank(axis=1, pct=True)
    top = (rk >= 0.9)
    prev = top.shift(1).rolling(63, min_periods=63).max()
    # 2026-12-25 review fix (ours): every one of the previous 63 sessions must have a computed rank. Before it, a session with
    # no rank (slope not yet computable: the panel's warm-up, or too few members) read as "outside", so the first ranked
    # sessions could count as take-offs: 278 rule events 2018-26 -> 256 (19 of the 22 removed in Nov-Dec 2018).
    ranked = rk.shift(1).notna().rolling(63, min_periods=63).sum() == 63
    ev_mask = top & (prev == 0) & ranked
    C = D["C"]; RS = D["RS"].to_numpy(float); liq = D["liq"].to_numpy(bool); Ca = C.to_numpy(float); H = D["H"].to_numpy(float)
    pos = {d: i for i, d in enumerate(C.index)}
    col = {t: j for j, t in enumerate(C.columns)}
    mem = {}
    for t_, gname in t2i.items():
        mem.setdefault("I:" + gname, []).append(col[t_]) if t_ in col and t_ not in ("SPY", "QQQ") else None
    n = len(C)
    recs = []
    start = pos[pd.Timestamp("2018-01-02")] if pd.Timestamp("2018-01-02") in pos else 300
    days = [d for d in rk.index if pos[d] >= start]
    evd = ev_mask.loc[days]
    for d in days:
        t = pos[d]
        r = rk.loc[d]
        for gname in rk.columns:
            if not np.isfinite(r[gname]) or gname not in mem:
                continue
            is_ev = bool(evd.at[d, gname])
            in_top = r[gname] >= 0.9
            if not is_ev and d.dayofweek != 2:  # comparators sampled on Wednesdays to keep the table small (ours)
                continue
            jj = np.array([j for j in mem[gname] if liq[t, j] and np.isfinite(RS[t, j])])
            if len(jj) < 4:
                continue
            o = jj[np.argsort(-RS[t, jj], kind="stable")]
            kind = "takeoff" if is_ev else ("already_top" if in_top else "other")
            for rnk, j in enumerate(o):
                recs.append((t, j, gname, kind, rnk < 3, rnk, RS[t, j]))
    ev = pd.DataFrame(recs, columns=["t", "j", "group", "kind", "top3", "rank_in_group", "rs"])
    # path outcomes
    t_ = ev.t.values; j_ = ev.j.values
    def fwd(h):
        tt = np.minimum(t_ + h, n - 1); v = Ca[tt, j_] / Ca[t_, j_] - 1
        return np.where(t_ + h < n, v * 100, np.nan)
    ev["fwd63"] = fwd(63); ev["fwd126"] = fwd(126)
    Hmax126 = pd.DataFrame(H[::-1]).rolling(126, min_periods=1).max().to_numpy()[::-1]
    Hmax252 = pd.DataFrame(H[::-1]).rolling(252, min_periods=1).max().to_numpy()[::-1]
    ok126 = t_ + 126 < n; ok252 = t_ + 252 < n
    ev["mfe126"] = np.where(ok126, (Hmax126[np.minimum(t_ + 1, n - 1), j_] / Ca[t_, j_] - 1) * 100, np.nan)
    ev["x2_252"] = np.where(ok252, (Hmax252[np.minimum(t_ + 1, n - 1), j_] / Ca[t_, j_] >= 2).astype(float), np.nan)
    ev["rs90_63"] = np.where(t_ + 63 < n, (RS[np.minimum(t_ + 63, n - 1), j_] >= 90).astype(float), np.nan)
    E = c.entries_R(D, ev.t.values, ev.j.values, look=20, cols={MAIN, "R_st_prior_low_x_s50", "R_st_1atr_x_s50"})
    ev = pd.concat([ev, E], axis=1)
    ev["date"] = C.index[ev.t.values]; ev["year"] = ev.date.dt.year; ev["half"] = np.where(ev.year <= 2021, 1, 2)
    ev.to_parquet(OUT / "edge3_takeoff_members.parquet")
    rows = []
    for kind in ("takeoff", "already_top", "other"):
        for t3 in (True, False):
            d = ev[(ev.kind == kind) & (ev.top3 == t3)]
            r = {"kind": kind, "who": "top3" if t3 else "rest", "n_rows": len(d), "n_events": d.groupby(["t", "group"]).ngroups}
            for k in ("fwd63", "fwd126", "mfe126"):
                r[k + "_mean"] = round(d[k].mean(), 2); r[k + "_med"] = round(d[k].median(), 2)
            r["x2_252"] = round(d.x2_252.mean() * 100, 1); r["rs90_63"] = round(d.rs90_63.mean() * 100, 1)
            for en in ("close", "pdh", "urc"):
                dd = c.dedup(d, f"{en}_bar")
                e = c.ev(dd[f"{en}_{MAIN}"])
                r[f"{en}_n"] = e["n"]; r[f"{en}_R"] = e.get("mean"); r[f"{en}_win"] = e.get("win"); r[f"{en}_r10"] = e.get("r10"); r[f"{en}_drop3"] = e.get("drop3")
                r[f"{en}_h1"] = round(dd[f"{en}_{MAIN}"][dd.half == 1].mean(), 3); r[f"{en}_h2"] = round(dd[f"{en}_{MAIN}"][dd.half == 2].mean(), 3)
                r[f"{en}_priorlow"] = round(dd[f"{en}_R_st_prior_low_x_s50"].mean(), 3); r[f"{en}_1atr"] = round(dd[f"{en}_R_st_1atr_x_s50"].mean(), 3)
            rows.append(r)
    t = pd.DataFrame(rows); t.to_csv(OUT / "edge3_takeoff.csv", index=False); log("\n" + t.T.to_string())
    RES["takeoff"] = rows
    d = ev[(ev.kind == "takeoff") & ev.top3]
    yr = d.groupby("year").agg(events=("group", lambda s: s.index.size // 3), fwd126=("fwd126", "mean"), pdh_R=(f"pdh_{MAIN}", "mean"), close_R=(f"close_{MAIN}", "mean"))
    o = ev[(ev.kind == "other") & ev.top3].groupby("year").agg(o_fwd126=("fwd126", "mean"), o_pdh_R=(f"pdh_{MAIN}", "mean"), o_close_R=(f"close_{MAIN}", "mean"))
    yr = yr.join(o).round(2); yr.to_csv(OUT / "edge3_takeoff_years.csv"); log("\n" + yr.to_string())
    RES["takeoff_years"] = yr.reset_index().to_dict("records")
    ex = d.sort_values("fwd126", ascending=False)[["date", "group", "rs", "fwd126"]].copy()
    ex["ticker"] = C.columns[d.loc[ex.index, "j"].values]
    ex.head(25).to_csv(OUT / "edge3_takeoff_examples.csv", index=False)
    RES["takeoff_events_per_year"] = round(ev[ev.kind == "takeoff"].groupby(["t", "group"]).ngroups / ev.year.nunique(), 1)


def main():
    D = c.load_D()
    gi = pd.read_parquet(LG_ROOT + "/opt3/gidx.parquet")
    gi.index = pd.to_datetime(gi.index)
    idx = gi[[k for k in gi.columns if k.startswith("I:")]].reindex(D["C"].index)
    S = slopes(idx)
    dates = [d for i, d in enumerate(D["C"].index) if d >= pd.Timestamp("2018-01-02") and i % 5 == 0]
    dec = group_level(idx, S, D, dates)
    _, t2i = g.industries()
    ev = member_events(D, dec, dates, t2i)
    log("member events", len(ev))
    member_trades(D, ev)
    takeoff(D, S, t2i)
    # live snapshot: last date's ranking
    last = S[NLIVE].iloc[-1].dropna().sort_values(ascending=False)
    RES["last_date_top10"] = last.head(12).round(2).to_dict()
    json.dump(RES, open(OUT / "edge3_results.json", "w"), indent=1, default=str)
    log("done")


if __name__ == "__main__":
    main()
