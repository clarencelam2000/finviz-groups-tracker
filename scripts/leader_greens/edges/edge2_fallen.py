"""edge2_fallen.py — FALLEN-LEADER / second-wave edge: floors, checklist and the live rule (next/edges, 2026-12-24).
Every choice OURS. Survivorship: today's 2,308 radar names (comebacks biased up).

Part A — option 4's own events (opt4/events.parquet + addon_e6.parquet): strict ex-leaders vs never-leaders, fall >= 35%,
  triggers T200 (first close back above the 200SMA) and Trs80 (RS crosses up through 80), with / without QQQ above its
  200SMA. Honest entries only: E0 buy the trigger close; E5 first prior-day-high break within 20 (fill max(open, PDH));
  E6 first U&R of the prior-day low within 20 FILLED AT THE CLOSE. (E1, the hindsight fill, is never used.)
Part B — the live rule (fallen_leader_rules.py: 252-session peak window = the RS history the app holds) scanned on every
  bar 2018-2026, entries simulated with common.py (close / urc / pdh / e21), ex-leader vs never-leader (no leader day in
  the last 252 sessions) on the same rule; overlap with option 4's events.
Floors (rule 15): both halves same way; noise test (shuffle the ex-leader / never-leader label inside trigger x calendar
  month, 500 reps); drop the top 1 / top 3 trades. Checklist: dose (fall depth), neighbour thresholds (depth 30/35/40/50,
  RS cross 75/80/85 in Part B), years, more than one entry, pieces (ex-leader alone, trigger alone, tape alone).
Rerun: python3 -I scripts/leader_greens/edges/edge2_fallen.py   (~3 min)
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
import fallen_leader_rules as fr

T0 = time.time()
OPT4 = LG_ROOT + "/opt4/"
OUT = c.HERE
RES = {}
MAIN = "R_st_01atr_daylow_x_s50"


def log(*a):
    print(round(time.time() - T0), *a, flush=True)


def part_a():
    cols = ["t", "j", "date", "ticker", "trig", "ex_leader", "ex_broad", "ep_depth", "qqq_d200", "rs", "ep_rs_at_pk", "ep_qual_days_pre_pk"]
    rc = [f"{e}_{MAIN}" for e in ("E0", "E5")] + ["E5_R_st_prior_low_x_s50", "E0_R_st_8pct_x_s50", "E0_R_st_1atr_x_s50", "E5_R_st_8pct_x_s50", "E0_bar", "E5_bar"]
    import pyarrow.parquet as pq
    have = set(pq.read_schema(OPT4 + "events.parquet").names)
    rc = [x for x in rc if x in have]
    e = pd.read_parquet(OPT4 + "events.parquet", columns=cols + rc)
    e6 = pd.read_parquet(OPT4 + "addon_e6.parquet")
    e6c = [x for x in e6.columns if x in (f"E6_{MAIN}", "E6_R_st_8pct_x_s50", "E6_lag")]
    e = pd.concat([e.reset_index(drop=True), e6[e6c].reset_index(drop=True)], axis=1)
    e["date"] = pd.to_datetime(e.date); e["year"] = e.date.dt.year; e["half"] = np.where(e.year <= 2021, 1, 2)
    e["grp"] = np.where(e.ex_leader == 1, "exl", np.where(e.ex_broad == 1, "broad", "never"))
    e["up"] = e.qqq_d200 > 0
    e = e[e.grp != "broad"]
    rows, yrs = [], []  # noqa: F841  (study code kept as run)
    for trig in ("T200", "Trs80", "ANY"):
        for depth in (25, 30, 35, 40, 50, 70):
            for tape in ("all", "up", "down"):
                d = e[(e.ep_depth >= depth)]
                d = d[d.trig.isin(["T200", "Trs80"])] if trig == "ANY" else d[d.trig == trig]
                if trig == "ANY":  # first of the two per episode-ish: dedup ticker + 30-session window
                    d = d.sort_values("t").assign(k=lambda x: x.t // 30).drop_duplicates(["j", "k", "grp"])
                if tape != "all":
                    d = d[d.up == (tape == "up")]
                for en, col in (("close", f"E0_{MAIN}"), ("pdh", f"E5_{MAIN}"), ("pdh_priorlow", "E5_R_st_prior_low_x_s50"),
                                ("urc", f"E6_{MAIN}"), ("close_8pct", "E0_R_st_8pct_x_s50"), ("close_1atr", "E0_R_st_1atr_x_s50")):
                    if col not in d:
                        continue
                    for grp in ("exl", "never"):
                        r = d.loc[d.grp == grp, col]
                        ev = c.ev(r)
                        ev.update(trig=trig, depth=depth, tape=tape, entry=en, grp=grp,
                                  h1=round(r[d.half == 1].mean(), 3), h2=round(r[d.half == 2].mean(), 3),
                                  yrs_pos=int((d[d.grp == grp].groupby("year")[col].mean() > 0).sum()),
                                  yrs=int(d[d.grp == grp].groupby("year")[col].mean().notna().sum()))
                        rows.append(ev)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "edge2_study_grid.csv", index=False)
    show = t[(t.depth == 35) & t.entry.isin(["close", "pdh", "pdh_priorlow", "urc"])]
    log("\n" + show[["trig", "tape", "entry", "grp", "n", "mean", "median", "win", "avg_win", "r10", "max", "pf", "drop1", "drop3", "h1", "h2", "yrs_pos", "yrs"]].to_string())
    # noise test: shuffle grp label within trig x month (35%+, both triggers separately, all tapes and up tape)
    nz = {}
    for trig in ("T200", "Trs80"):
        for tape in ("all", "up"):
            for en, col in (("close", f"E0_{MAIN}"), ("pdh", f"E5_{MAIN}"), ("pdh_priorlow", "E5_R_st_prior_low_x_s50"), ("urc", f"E6_{MAIN}")):
                d = e[(e.ep_depth >= 35) & (e.trig == trig)]
                if tape == "up":
                    d = d[d.up]
                d = d[d[col].notna()]
                lab = (d.grp == "exl").to_numpy(); r = d[col].to_numpy(float)
                real = r[lab].mean() - r[~lab].mean()
                key = pd.factorize(d.date.dt.to_period("M"))[0]
                rng = np.random.default_rng(11)
                sims = []
                order = np.argsort(key, kind="stable"); segs = np.split(order, np.flatnonzero(np.diff(key[order])) + 1)
                for _ in range(500):
                    l2 = np.empty_like(lab)
                    for s in segs:
                        l2[s] = rng.permutation(lab[s])
                    sims.append(r[l2].mean() - r[~l2].mean())
                sims = np.array(sims)
                nz[f"{trig}_{tape}_{en}"] = dict(real=round(real, 3), p95=round(np.quantile(sims, 0.95), 3), p=round(((sims >= real).sum() + 1) / 501, 4))
    RES["study_noise"] = nz
    log(json.dumps(nz, indent=0))
    # years for the two triggers, pdh and close, 35%+, all tape
    for trig in ("T200", "Trs80"):
        d = e[(e.ep_depth >= 35) & (e.trig == trig)]
        y = d.pivot_table(index="year", columns="grp", values=[f"E0_{MAIN}", f"E5_{MAIN}", "E5_R_st_prior_low_x_s50"], aggfunc="mean").round(2)
        n = d[d.grp == "exl"].groupby("year").size().rename("n_exl")
        y = pd.concat([y, n], axis=1)
        y.to_csv(OUT / f"edge2_study_years_{trig}.csv")
        log(trig, "\n", y.to_string())
    # dose: RS at peak / qualifying days before the peak (how much of a leader it was)
    d = e[(e.ep_depth >= 35) & e.trig.isin(["T200", "Trs80"]) & (e.grp == "exl")]
    dose = d.groupby(pd.cut(d.ep_qual_days_pre_pk, [0, 3, 10, 30, 999]))[[f"E0_{MAIN}", f"E5_{MAIN}", "E5_R_st_prior_low_x_s50"]].agg(["size", "mean"]).round(3)
    dose.to_csv(OUT / "edge2_study_dose_leaderdays.csv"); log(dose)
    return e


def part_b(D):
    code, dep = fr.scan(D, t0=260)
    m, n = code.shape
    jj, tt = np.nonzero(code)
    ev = pd.DataFrame(dict(j=jj, t=tt, code=code[jj, tt], depth=dep[jj, tt]))
    ev["trig"] = np.where(ev.code & 1, "rs80", "ma200")
    ev["exl"] = (ev.code & 4) > 0
    ev["never"] = (ev.code & 8) > 0
    ev = ev[ev.exl | ev.never]
    idx = D["C"].index
    ev["date"] = idx[ev.t.values]; ev["year"] = ev.date.dt.year; ev["half"] = np.where(ev.year <= 2021, 1, 2)
    ev["ticker"] = D["C"].columns[ev.j.values]
    q = D["qqq"].to_numpy(float); qs = pd.Series(q).rolling(200).mean().to_numpy()
    ev["up"] = q[ev.t.values] > qs[ev.t.values]
    ev = ev[ev.year >= 2018].reset_index(drop=True)
    E = c.entries_R(D, ev.t.values, ev.j.values, look=20, cols={MAIN, "R_st_prior_low_x_s50", "R_st_8pct_x_s50", "R_st_1atr_x_s50", "R_st_01atr_daylow_x_tr3"})
    ev = pd.concat([ev, E], axis=1)
    ev.to_parquet(OUT / "edge2_live_events.parquet")
    log("live events", len(ev), ev.groupby(["trig", "exl"]).size().to_dict())
    rows = []
    for trig in ("rs80", "ma200", "either"):
        for tape in ("all", "up", "down"):
            d = ev if trig == "either" else ev[ev.trig == trig]
            if tape != "all":
                d = d[d.up == (tape == "up")]
            for en in ("close", "pdh", "urc", "e21"):
                for col in (f"{en}_{MAIN}", f"{en}_R_st_prior_low_x_s50", f"{en}_R_st_8pct_x_s50", f"{en}_R_st_1atr_x_s50"):
                    for grp in ("exl", "never"):
                        dd = d[d[grp] & (d[f"{en}_bar"] >= 0)]
                        r = dd[col]
                        e_ = c.ev(r)
                        e_.update(trig=trig, tape=tape, entry=en, stop=col.split("R_st_")[1], grp=grp, h1=round(r[dd.half == 1].mean(), 3),
                                  h2=round(r[dd.half == 2].mean(), 3), yrs_pos=int((dd.groupby("year")[col].mean() > 0).sum()),
                                  yrs=int(dd.groupby("year")[col].mean().notna().sum()))
                        rows.append(e_)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "edge2_live_grid.csv", index=False)
    s = t[t.stop.isin(["01atr_daylow_x_s50", "prior_low_x_s50"])]
    log("\n" + s[["trig", "tape", "entry", "stop", "grp", "n", "mean", "median", "win", "avg_win", "r10", "max", "pf", "drop1", "drop3", "h1", "h2", "yrs_pos", "yrs"]].to_string())
    # years, live rs80 up-tape and all
    for trig in ("rs80", "ma200"):
        d = ev[ev.trig == trig]
        y = d.assign(g=np.where(d.exl, "exl", "never")).pivot_table(index="year", columns=["g"], values=[f"close_{MAIN}", f"pdh_{MAIN}", "pdh_R_st_prior_low_x_s50"], aggfunc="mean").round(2)
        y["n_exl"] = d[d.exl].groupby("year").size()
        y["n_exl_up"] = d[d.exl & d.up].groupby("year").size()
        y.to_csv(OUT / f"edge2_live_years_{trig}.csv"); log(trig, "\n", y.to_string())
    # noise on the live set
    nz = {}
    for trig in ("rs80", "ma200"):
        for tape in ("all", "up"):
            for en, col in (("close", f"close_{MAIN}"), ("pdh", f"pdh_{MAIN}"), ("pdh_priorlow", "pdh_R_st_prior_low_x_s50"), ("urc", f"urc_{MAIN}")):
                d = ev[(ev.trig == trig) & ev[col].notna()]
                if tape == "up":
                    d = d[d.up]
                lab = d.exl.to_numpy(); r = d[col].to_numpy(float)
                real = r[lab].mean() - r[~lab].mean()
                key = pd.factorize(d.date.dt.to_period("M"))[0]
                order = np.argsort(key, kind="stable"); segs = np.split(order, np.flatnonzero(np.diff(key[order])) + 1)
                rng = np.random.default_rng(5); sims = []
                for _ in range(500):
                    l2 = np.empty_like(lab)
                    for sg in segs:
                        l2[sg] = rng.permutation(lab[sg])
                    sims.append(r[l2].mean() - r[~l2].mean())
                sims = np.array(sims)
                nz[f"{trig}_{tape}_{en}"] = dict(real=round(real, 3), p95=round(np.quantile(sims, 0.95), 3), p=round(((sims >= real).sum() + 1) / 501, 4))
    RES["live_noise"] = nz; log(json.dumps(nz, indent=0))
    # dose: depth bins for the live ex-leader set
    d = ev[ev.exl]
    dose = d.groupby([d.trig, pd.cut(d.depth, [0.35, 0.45, 0.55, 0.7, 1.0])])[[f"close_{MAIN}", f"pdh_{MAIN}", "pdh_R_st_prior_low_x_s50"]].agg(["size", "mean"]).round(3)
    dose.to_csv(OUT / "edge2_live_dose_depth.csv"); log(dose)
    # list size: how many fire per week
    wk = ev[ev.exl].groupby(ev.date.dt.to_period("W")).size()
    RES["live_per_week"] = dict(mean=round(wk.reindex(pd.period_range(ev.date.min(), ev.date.max(), freq="W"), fill_value=0).mean(), 2),
                                weeks_with_any=round((wk > 0).mean(), 2))
    return ev


def neighbours_b(D):
    """neighbour thresholds on the live rule: depth 30/40/50 and RS cross 75/85 (rerun the scan with patched constants)."""
    out = []
    base = (fr.DEPTH, fr.RS_TRIG)
    for depth, rt in ((0.30, 80), (0.40, 80), (0.50, 80), (0.35, 75), (0.35, 85)):
        fr.DEPTH, fr.RS_TRIG = depth, rt
        # numba captured globals at compile: re-jit by calling the python function of _scan
        code, dep = _scan_py(D, depth, rt)
        jj, tt = np.nonzero(code)
        ev = pd.DataFrame(dict(j=jj, t=tt, code=code[jj, tt]))
        ev = ev[((ev.code & 4) > 0) | ((ev.code & 8) > 0)]
        ev = ev[ev.t >= np.searchsorted(D["C"].index, pd.Timestamp("2018-01-01"))]
        E = c.entries_R(D, ev.t.values, ev.j.values, look=20, cols={MAIN, "R_st_prior_low_x_s50"})
        ev = pd.concat([ev.reset_index(drop=True), E], axis=1)
        q = D["qqq"].to_numpy(float); qs = pd.Series(q).rolling(200).mean().to_numpy()
        ev["up"] = q[ev.t.values] > qs[ev.t.values]
        for trig, bit in (("rs80", 1), ("ma200", 2)):
            for tape in ("all", "up"):
                d = ev[(ev.code & bit) > 0]
                if tape == "up":
                    d = d[d.up]
                for col in (f"pdh_{MAIN}", "pdh_R_st_prior_low_x_s50", f"close_{MAIN}"):
                    a = d.loc[(d.code & 4) > 0, col]; b = d.loc[(d.code & 8) > 0, col]
                    out.append(dict(depth=depth, rs_cross=rt, trig=trig, tape=tape, col=col, n_exl=int(a.notna().sum()), exl=round(a.mean(), 3),
                                    n_never=int(b.notna().sum()), never=round(b.mean(), 3)))
    fr.DEPTH, fr.RS_TRIG = base
    t = pd.DataFrame(out); t.to_csv(OUT / "edge2_live_neighbours.csv", index=False); log("\n" + t.to_string())


_scan_cache = {}


def _scan_py(D, depth, rt):
    """numba-compiled copy of fr._scan with depth / RS-cross as arguments (for the neighbour check)."""
    from numba import njit
    if "f" not in _scan_cache:
        import inspect, textwrap
        src = textwrap.dedent(inspect.getsource(fr._scan.py_func)).replace("@njit(cache=True)\n", "")
        src = src.replace("def _scan(C, RS, liq, hi252, s200, t0):", "def _scan2(C, RS, liq, hi252, s200, t0, DEPTH, RS_TRIG):")
        ns = dict(np=np, LOOK=fr.LOOK, LEAD_PRE=fr.LEAD_PRE, RS_LEADER=fr.RS_LEADER, RS_LOST=fr.RS_LOST)
        exec(src, ns)
        _scan_cache["f"] = njit(ns["_scan2"])
    C = np.ascontiguousarray(D["C"].to_numpy(float).T); RS = np.ascontiguousarray(D["RS"].to_numpy(float).T)
    liq = np.ascontiguousarray(D["liq"].to_numpy(bool).T); hi = np.ascontiguousarray(D["hi252"].to_numpy(float).T)
    s200 = np.ascontiguousarray(D["s200"].to_numpy(float).T)
    return _scan_cache["f"](C, RS, liq, hi, s200, 260, depth, rt)


def overlap(e, ev):
    """share of option 4's strict 35%+ T200 / Trs80 events the live rule fires on the same session (and R of caught vs missed)."""
    out = {}
    live = set(zip(ev[ev.exl].j, ev[ev.exl].t))
    for trig in ("T200", "Trs80"):
        d = e[(e.grp == "exl") & (e.ep_depth >= 35) & (e.trig == trig)]
        hit = np.array([(a, b) in live for a, b in zip(d.j, d.t)])
        out[trig] = dict(n=len(d), caught=round(hit.mean() * 100, 1), R_pdh_caught=round(d[f"E5_{MAIN}"][hit].mean(), 3), R_pdh_missed=round(d[f"E5_{MAIN}"][~hit].mean(), 3),
                         R_close_caught=round(d[f"E0_{MAIN}"][hit].mean(), 3), R_close_missed=round(d[f"E0_{MAIN}"][~hit].mean(), 3))
    RES["overlap_with_study"] = out; log(out)


def main():
    e = part_a()
    D = c.load_D()
    ev = part_b(D)
    overlap(e, ev)
    neighbours_b(D)
    json.dump(RES, open(OUT / "edge2_results.json", "w"), indent=1, default=str)
    log("done")


if __name__ == "__main__":
    main()
