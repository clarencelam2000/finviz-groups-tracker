#!/usr/bin/env python3
"""GROUP-EV: how group-level measures (where to look) relate to managed-trade outcomes (entries) in R.

Research only. Reuses the 10-year Yahoo bar cache (exports/bars_10y) and the pickled trades
(exports/bars_10y_trades.pkl: every scanned stock x 5 setups, R after slippage with 21EMA / 50SMA exits).
Never caps or trims winners: judge on expectancy incl. the 5R+/10R+ tail, not win rate.

Definitions
  trade universe  dv >= MIN_DOLLAR_VOL_M ($M/day, 20-day) -- same floor as analyze_radar_stages.
  group measure   radar_measures.group_measures(...) panel value at session j-1 (day before entry; no look-ahead),
                  taken for the trade's industry. Quintile Q1..Q5 = per-date cross-sectional rank across industries
                  (Q5 = highest measure value), cut into fifths per date, then attached.
  tape            SPY close at j-1 vs its 21EMA / 50SMA / 200SMA; "up tape" = SPY > 50SMA and EMA21 > EMA21 5 sessions ago.
  dose rank       rank of the trade's group among industries that date by the measure (1 = highest).
  primary R       r_ema21 (also r_sma50 where noted).
Outputs: exports/group_ev/results.json and summary.md (sections 1-13).

Rerun from nothing (REPLICATION, working agreement rule 13):
  1. bars + trade table (~10 min; fetches 10y Yahoo daily bars on a cache miss, ~2,300 symbols):
       python3 scripts/analyze_radar_stages.py --bars-cache exports/bars_10y --range 10y \
           --trades-out exports/bars_10y_trades.pkl
  2. main read, every stop width (~90 s):   python3 scripts/analyze_group_ev.py
  3. stop check (stops >= MIN_STOP_CHECK_ATR): python3 scripts/analyze_group_ev.py --min-stop-atr 0.1 \
           --out exports/group_ev_stop01
  Check: section 11 top10_up_uar sma50 should read n 55,913, exp +0.174 (run of 2026-12-18; bars change
  as Yahoo revises history and members change weekly, so expect small drift).

Stops: the main read keeps every stop, however tight (working agreement rule 7: a stop at the entry day's
low is known at entry). Section 12 shows each example's move in ATR (gain_atr), section 13 the result by
stop width. The 0.1-ATR run is a check, not a filter.
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import analyze_radar_measures as arm  # noqa: E402
import radar_measures as rm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BARS = ROOT / "exports" / "bars_10y"
TRADES = ROOT / "exports" / "bars_10y_trades.pkl"
OUT = ROOT / "exports" / "group_ev"
MEASURES = ["p21", "p50", "g_ext21", "flow_up20", "g_ret20", "p21_chg10", "g_rank_chg5", "g_rank_chg10", "p_rs20", "dvol_ratio"]  # section 1 measures
KEY4 = ["p21", "g_ext21", "g_ret20", "g_rank_chg10"]   # section 2/3 measures
DOSE_MEASURES = ["p21", "g_ext21", "g_ret20", "g_rank_chg10", "flow_up20"]
DOSE_SLICES = [(1, 5), (6, 10), (11, 20), (21, 30), (31, 999)]   # marginal rank slices
DOSE_TOP = [5, 10, 20, 30]
RC, RC2 = "r_ema21", "r_sma50"
WIN_BIG, LOSS_STOP = 10.0, -0.9    # section 7 definitions: 10R+ winners vs stop-outs
TOP_FEATURES = 8
MIN_N = 30
SLIP_RT_ATR = 0.04       # round-trip slippage in ATR baked into the pickled R (2 × SLIPPAGE_ATR 0.02)
MIN_STOP_CHECK_ATR = 0.1  # stop width used for the "does it rest on tight stops?" check run (see main)
STOP_BINS = [0.0, 0.05, 0.1, 0.25, 0.5, 1.0, 99.0]   # s13 stop-width bins, in ATR
SETUPS = ["pdh", "uar_pdl", "uar_ema10", "uar_ema21", "uar_sma50"]
FEATS = ["stop_atr", "x10", "x10s", "x21", "contract", "range5", "adr", "dv", "grank", "rs20_gap", "ret20",
         "off_high", "lin20", "er20", "worst5", "gbursts20", "nhnl", "spy_up"]


# Legacy: use scripts/eval_harness.py:distribution() for new studies
def ev(r, y, jj=None):
    """EV notes. r float array (NaN dropped), y year array, jj entry order (arrays already sorted by j)."""
    ok = np.isfinite(r); r = r[ok]; y = y[ok]
    n = len(r)
    if n == 0:
        return {"n": 0}
    win = r > 0; W, L = r[win], r[~win]
    yrs = np.unique(y); ysum = {k: r[y == k].mean() for k in yrs}
    h1 = y <= 2021
    f = lambda m: float(r[m].mean()) if m.sum() >= MIN_N else None  # noqa: E731
    b = np.r_[False, (r <= 0), False]
    # longest losing streak: longest run of True in b
    d = np.diff(b.astype(np.int8)); s = np.where(d == 1)[0]; e = np.where(d == -1)[0]
    streak = int((e - s).max()) if len(s) else 0
    o = {"n": int(n), "exp": float(r.mean()), "win": float(win.mean() * 100),
         "avgW": float(W.mean()) if len(W) else None, "avgL": float(L.mean()) if len(L) else None,
         "payoff": float(W.mean() / -L.mean()) if len(W) and len(L) else None,
         "ge5": float((r >= 5).mean() * 100), "ge10": float((r >= 10).mean() * 100),
         "big_share": float(r[r >= 5].sum() / W.sum() * 100) if W.sum() > 0 else None,
         "h1": f(h1), "h2": f(~h1), "yrs_pos": f"{sum(v > 0 for v in ysum.values())}/{len(ysum)}",
         "worst_yr": float(min(ysum.values())), "streak": streak}
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items()}


def E(T, mask=None, rc=RC):
    if mask is None:
        return ev(T[rc].to_numpy(float), T["year"].to_numpy())
    return ev(T[rc].to_numpy(float)[mask], T["year"].to_numpy()[mask])


def exp_by_year(r, y):
    return {int(k): round(float(np.nanmean(r[y == k])), 3) for k in np.unique(y) if (y == k).sum() >= MIN_N}


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


T0 = time.time()


def main():
    import argparse
    ap = argparse.ArgumentParser()
    # --min-stop-atr: check run keeping only trades whose stop is at least this many ATR wide.
    # The main read keeps every stop (owner 2026-12-06 / 12-14: a tight stop known at entry is a real
    # trade). Use 0.1 (= MIN_STOP_CHECK_ATR) for the check: below it the 0.04-ATR round-trip slippage
    # charge is 30%+ of the risk, so R there leans on the slippage assumption.
    ap.add_argument("--min-stop-atr", type=float, default=0.0)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    out_dir = args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    F, mem, gflags, spy = arm.load_all(BARS, "10y")
    idx = F["close"].index
    log("bars loaded", F["close"].shape, "groups", len(mem), "dv floor", arm.MIN_DOLLAR_VOL_M)
    G = rm.group_measures(F["close"], F["volume"], mem, spy)
    log("group measures", [k for k in G])
    T = pd.read_pickle(TRADES)
    T = T[(T["dv"] >= arm.MIN_DOLLAR_VOL_M) & (T["stop_atr"] >= args.min_stop_atr)].reset_index(drop=True)
    T = T.sort_values("j", kind="stable").reset_index(drop=True)
    T["year"] = idx.year.to_numpy()[T["j"].to_numpy()]
    T["month"] = (idx.year * 100 + idx.month).to_numpy()[T["j"].to_numpy()]
    log("liquid trades", len(T))
    gcols = G["p21"].columns
    panels, qpan, rpan = {}, {}, {}
    for m in set(MEASURES + DOSE_MEASURES):
        M = G[m]
        panels[m] = M
        qpan[m + "_q"] = np.ceil(M.rank(axis=1, pct=True) * 5).clip(1, 5)
        rpan[m + "_rk"] = M.rank(axis=1, ascending=False, method="first")
    T = arm.attach(T, panels, gcols, by="group")
    T = arm.attach(T, qpan, gcols, by="group")
    T = arm.attach(T, rpan, gcols, by="group")
    # tape at j-1
    sc = spy.reindex(idx)
    e21 = sc.ewm(span=21, adjust=False).mean()
    tape = {"spy50": sc > sc.rolling(50).mean(), "spy200": sc > sc.rolling(200).mean(), "spy21": sc > e21,
            "up": (sc > sc.rolling(50).mean()) & (e21 > e21.shift(5))}
    ok_t = {"spy50": sc.rolling(50).mean().notna(), "spy200": sc.rolling(200).mean().notna(), "spy21": e21.notna(),
            "up": e21.shift(5).notna() & sc.rolling(50).mean().notna()}
    p = T["j"].to_numpy() - 1
    for k, s in tape.items():
        v = s.to_numpy()[p].astype(float)
        v[~ok_t[k].to_numpy()[p]] = np.nan
        T["t_" + k] = v
    log("attached")
    R, Y = T[RC].to_numpy(float), T["year"].to_numpy()
    res = {"meta": {"trades_liquid": int(len(T)), "dv_floor": float(arm.MIN_DOLLAR_VOL_M), "min_stop_atr": args.min_stop_atr,
                    "sessions": [str(idx[0].date()), str(idx[-1].date())]}}
    res["base"] = {RC: E(T), RC2: E(T, rc=RC2)}
    log("base", res["base"][RC])

    # 1. measure x quintile
    s1 = {}
    for m in MEASURES:
        q = T[m + "_q"].to_numpy()
        row = {}
        for k in range(1, 6):
            mk = q == k
            row[f"Q{k}"] = {"ema21": E(T, mk), "sma50": E(T, mk, RC2)}
        d = {}
        for yv in range(2017, 2027):
            a = R[(q == 5) & (Y == yv)]; b = R[(q == 1) & (Y == yv)]
            if len(a) >= MIN_N and len(b) >= MIN_N:
                d[yv] = round(float(a.mean() - b.mean()), 3)
        row["Q5_minus_Q1_by_year"] = d
        row["years_Q5_better"] = f"{sum(v > 0 for v in d.values())}/{len(d)}"
        s1[m] = row
    res["s1_quintiles"] = s1; log("s1 done")

    # 2. per setup
    s2 = {}
    for st in SETUPS:
        ms = (T["setup"] == st).to_numpy()
        s2[st] = {"all": E(T, ms)}
        for m in KEY4:
            q = T[m + "_q"].to_numpy()
            s2[st][m] = {"Q1": E(T, ms & (q == 1)), "Q5": E(T, ms & (q == 5))}
    res["s2_setups"] = s2; log("s2 done")

    # 3. market split
    s3 = {}
    for tk in ["spy50", "spy200", "spy21"]:
        tv = T["t_" + tk].to_numpy()
        s3[tk] = {}
        for ts, tl in [(1.0, "above"), (0.0, "below")]:
            tm = tv == ts
            s3[tk][tl] = {"all": E(T, tm)}
            for m in MEASURES:
                q = T[m + "_q"].to_numpy()
                s3[tk][tl][m] = {"Q1": E(T, tm & (q == 1)), "Q5": E(T, tm & (q == 5))}
    s3["conditional_rank_climbers"] = {}
    tv = T["t_up"].to_numpy(); q = T["g_rank_chg10_q"].to_numpy()
    for ts, tl in [(1.0, "up_tape"), (0.0, "not_up_tape")]:
        tm = tv == ts
        s3["conditional_rank_climbers"][tl] = {"all": E(T, tm), "Q5": E(T, tm & (q == 5)), "Q1": E(T, tm & (q == 1)),
                                               "Q5_r_sma50": E(T, tm & (q == 5), RC2)}
    res["s3_market"] = s3; log("s3 done")

    # 4. dose curve
    s4 = {}
    spy50 = T["t_spy50"].to_numpy()
    for m in DOSE_MEASURES:
        rk = T[m + "_rk"].to_numpy()
        ng = G[m].notna().sum(axis=1).to_numpy()[p]   # groups ranked that day
        row = {"top": {}, "slice": {}}
        for n in DOSE_TOP:
            row["top"][f"top{n}"] = E(T, rk <= n)
        for a, b in DOSE_SLICES:
            row["slice"][f"{a}-{b if b < 999 else '+'}"] = E(T, (rk >= a) & (rk <= b))
        row["bottom20"] = E(T, (ng - rk) < 20)
        s4[m] = row
    res["s4_dose"] = s4; log("s4 done")

    # 5. 2-D grid
    qa, qb = T["g_ret20_q"].to_numpy(), T["g_rank_chg10_q"].to_numpy()
    s5 = {}
    for a in range(1, 6):
        for b in range(1, 6):
            mk = (qa == a) & (qb == b)
            e = E(T, mk)
            s5[f"ret{a}_chg{b}"] = {k: e.get(k) for k in ("n", "exp", "win", "ge5", "ge10", "avgW", "avgL")}
    res["s5_grid"] = s5; log("s5 done")

    # 6. weak market
    weak = spy50 == 0.0
    s6 = {"weak_all": E(T, weak)}
    for m in ["g_ret20", "p21", "g_ext21", "g_rank_chg10"]:
        rk = T[m + "_rk"].to_numpy()
        s6[f"weak_top10_by_{m}"] = E(T, weak & (rk <= 10))
        s6[f"weak_top5_by_{m}"] = E(T, weak & (rk <= 5))
    strong = spy50 == 1.0
    s6["strong_all"] = E(T, strong)
    for m in ["g_ret20", "p21"]:
        s6[f"strong_top10_by_{m}"] = E(T, strong & (T[m + "_rk"].to_numpy() <= 10))
    res["s6_weak_market"] = s6; log("s6 done")

    # 7. winners vs losers
    gm = [m for m in MEASURES]
    cols = FEATS + gm
    win = R >= WIN_BIG; los = R <= LOSS_STOP
    rows = []
    for c in cols:
        x = T[c].to_numpy(float)
        a, b = x[win & np.isfinite(x)], x[los & np.isfinite(x)]
        if len(a) < MIN_N or len(b) < MIN_N:
            continue
        pooled = np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)
        rows.append({"feature": c, "med_win": round(float(np.median(a)), 3), "med_loss": round(float(np.median(b)), 3),
                     "mean_win": round(float(a.mean()), 3), "mean_loss": round(float(b.mean()), 3),
                     "std_diff": round(float((a.mean() - b.mean()) / pooled), 3) if pooled > 0 else None})
    rows.sort(key=lambda r_: -abs(r_["std_diff"] or 0))
    bins = {}
    for r_ in rows[:TOP_FEATURES]:
        x = T[r_["feature"]].to_numpy(float)
        okx = np.isfinite(x)
        edges = np.unique(np.nanquantile(x[okx], [0, .2, .4, .6, .8, 1]))
        if len(edges) < 3:
            continue
        bi = np.clip(np.searchsorted(edges, x, side="right") - 1, 0, len(edges) - 2)
        out = []
        for k in range(len(edges) - 1):
            mk = okx & (bi == k)
            e = E(T, mk)
            out.append({"lo": round(float(edges[k]), 3), "hi": round(float(edges[k + 1]), 3), "n": e["n"], "exp": e["exp"], "ge10": e["ge10"]})
        ex = [o["exp"] for o in out]
        mono = "up" if all(b2 > a2 for a2, b2 in zip(ex, ex[1:])) else "down" if all(b2 < a2 for a2, b2 in zip(ex, ex[1:])) else "no"
        bins[r_["feature"]] = {"bins": out, "monotonic": mono}
    res["s7_winners_losers"] = {"n_win10": int(win.sum()), "n_stop": int(los.sum()), "features": rows, "bins": bins}
    log("s7 done")

    # 8. examples
    def ex_rows(mask, label):
        d = T[mask].nlargest(15, RC)
        out = []
        for _, r_ in d.iterrows():
            j = int(r_["j"])
            out.append({"date": str(idx[j].date()), "sym": r_["sym"], "group": r_["group"], "setup": r_["setup"],
                        "r_ema21": round(float(r_[RC]), 2), "r_sma50": round(float(r_[RC2]), 2),
                        "p21": round(float(r_["p21"]), 1), "g_ret20": round(float(r_["g_ret20"]), 1),
                        "g_rank_chg10": round(float(r_["g_rank_chg10"]), 1)})
        return {label: out}
    res["s8_examples"] = {**ex_rows(T["p21_q"].to_numpy() == 5, "top15_Q5_p21"),
                          **ex_rows(T["g_rank_chg10_q"].to_numpy() == 5, "top15_Q5_g_rank_chg10")}
    log("s8 done")

    # 9. monthly concentration
    s9 = {}
    mo = T["month"].to_numpy()
    for m in ["p21", "g_rank_chg10"]:
        q = T[m + "_q"].to_numpy()
        diffs = {}
        for mv in np.unique(mo):
            a = R[(mo == mv) & (q == 5)]; b = R[(mo == mv) & (q == 1)]
            a, b = a[np.isfinite(a)], b[np.isfinite(b)]
            if len(a) >= 10 and len(b) >= 10:
                diffs[int(mv)] = float(a.mean() - b.mean())
        v = np.array(list(diffs.values()))
        pos = v[v > 0].sum()
        top5 = np.sort(v)[::-1][:5]
        s9[m] = {"months": len(v), "months_Q5_better": int((v > 0).sum()),
                 "mean_diff": round(float(v.mean()), 3), "median_diff": round(float(np.median(v)), 3),
                 "best5_share_of_positive": round(float(top5[top5 > 0].sum() / pos), 3) if pos > 0 else None,
                 "best5_months": [k for k, _ in sorted(diffs.items(), key=lambda kv: -kv[1])[:5]]}
    res["s9_monthly"] = s9

    # 10. the 50SMA exit (longer hold) by year, by tape and by setup: Q5 vs Q1 vs all
    s10 = {}
    for m in ["p21", "g_ext21", "g_ret20", "g_rank_chg10"]:
        q = T[m + "_q"].to_numpy()
        yrs = {}
        for yv in range(2017, 2027):
            my = Y == yv
            yrs[yv] = {"Q5": E(T, (q == 5) & my, RC2), "Q1": E(T, (q == 1) & my, RC2), "all": E(T, my, RC2)}
        tp = {}
        for k in ["spy50", "spy200", "up"]:
            for side, val in (("above", 1.0), ("below", 0.0)):
                mk = T["t_" + k].to_numpy() == val
                tp[f"{k}_{side}"] = {"Q5": E(T, (q == 5) & mk, RC2), "Q1": E(T, (q == 1) & mk, RC2), "all": E(T, mk, RC2)}
        sp = {st: {"Q5": E(T, (q == 5) & (T["setup"] == st).to_numpy(), RC2),
                   "Q1": E(T, (q == 1) & (T["setup"] == st).to_numpy(), RC2)} for st in SETUPS}
        s10[m] = {"years": yrs, "tape": tp, "setups": sp}
    res["s10_sma50"] = s10
    log("s10 done")

    # 11. combo: strong group (Q5 of the measure, or its top-N by rank) x up tape x U&R entries, 50SMA exit
    s11 = {}
    uar = T["setup"].isin(["uar_pdl", "uar_ema10", "uar_ema21", "uar_sma50"]).to_numpy()
    up = T["t_up"].to_numpy() == 1.0
    for m in ["g_ext21", "g_ret20", "p21"]:
        q = T[m + "_q"].to_numpy(); rk = T[m + "_rk"].to_numpy()
        cells = {
            "Q5_up_uar": (q == 5) & up & uar, "Q1_up_uar": (q == 1) & up & uar, "all_up_uar": up & uar,
            "Q5_notup_uar": (q == 5) & ~up & uar, "all_uar": uar,
            "top10_up_uar": (rk <= 10) & up & uar, "top20_up_uar": (rk <= 20) & up & uar,
            "Q5_up_uar_ema21_sma50": (q == 5) & up & T["setup"].isin(["uar_ema21", "uar_sma50"]).to_numpy(),
        }
        s11[m] = {k: {"sma50": E(T, v, RC2), "ema21": E(T, v)} for k, v in cells.items()}
        yr = {}
        for yv in range(2017, 2027):
            yr[yv] = E(T, cells["Q5_up_uar"] & (Y == yv), RC2)
        s11[m]["Q5_up_uar_years"] = yr
    res["s11_combo"] = s11
    # 12. examples from the strongest cell (top 10 groups by basket vs 21EMA, up tape, U&R), every
    # stop width. gain_atr = the move captured in ATR after slippage = R × (stop_atr + SLIP_RT_ATR/2),
    # i.e. roughly the R the same exit would show with a 1-ATR stop. Listed both by R and by gain_atr.
    rk = T["g_ext21_rk"].to_numpy()
    st = T["stop_atr"].to_numpy()
    cell = (rk <= 10) & up & uar
    C = T[cell].copy()
    C["date"] = [str(idx[j].date()) for j in C["j"]]
    C["gain_atr"] = C[RC2] * (C["stop_atr"] + SLIP_RT_ATR / 2)
    cols = ["date", "sym", "group", "setup", "stop_atr", RC2, "gain_atr", RC, "g_ext21", "p21", "g_ret20"]
    C = C[cols]
    res["s12_examples"] = {
        "top_by_r_sma50": C.sort_values(RC2, ascending=False).head(12).round(2).to_dict("records"),
        "top_by_gain_atr": C.sort_values("gain_atr", ascending=False).head(12).round(2).to_dict("records"),
        "median_trade_sma50": float(np.nanmedian(C[RC2])),
        "share_stopped_sma50": float((C[RC2] <= -0.9).mean()),
        "stop_atr_median": float(np.nanmedian(C["stop_atr"])),
        "stop_atr_quartiles": [round(float(x), 3) for x in np.nanpercentile(C["stop_atr"], [25, 50, 75])],
    }
    # 13. where the R comes from by stop width (owner 2026-12-18): the combo cell vs the same entries in
    # any group (up tape, U&R), per stop-width bin: EV notes on r_sma50 + mean gain in ATR + share of
    # the cell's total R. Answers "does the edge rest on near-zero stops?" without dropping them.
    base = up & uar
    r2 = T[RC2].to_numpy(float)
    s13 = {}
    for name, msk in (("top10_up_uar", cell), ("all_up_uar", base)):
        tot = np.nansum(r2[msk])
        rows = {}
        for lo, hi in zip(STOP_BINS[:-1], STOP_BINS[1:]):
            b = msk & (st >= lo) & (st < hi)
            e = E(T, b, RC2)
            g = r2[b] * (st[b] + SLIP_RT_ATR / 2)
            e["gain_atr"] = round(float(np.nanmean(g)), 3) if b.sum() else None
            e["share_of_total_r"] = round(float(np.nansum(r2[b]) / tot * 100), 1) if tot else None
            rows[f"{lo:g}-{hi:g}"] = e
        s13[name] = rows
        s13[name + "_min_stop_check"] = E(T, msk & (st >= MIN_STOP_CHECK_ATR), RC2)
    res["s13_stop_width"] = s13
    log("s11/s12 done")
    json.dump(res, open(out_dir / "results.json", "w"), indent=1, default=str)
    write_md(res, out_dir)
    log("done")


def fm(e):
    if not e or e.get("n", 0) == 0:
        return "n 0"
    g = lambda k: "na" if e.get(k) is None else f"{e[k]:.2f}"  # noqa: E731
    return (f"n {e['n']:>8,} | exp {e['exp']:+.3f} | win {e['win']:.1f}% | avgW {g('avgW')} | avgL {g('avgL')} | "
            f"5R+ {e['ge5']:.2f}% | 10R+ {e['ge10']:.2f}% | h {g('h1')}/{g('h2')} | yrs+ {e['yrs_pos']}")


def write_md(res, out_dir=OUT):
    L = ["# Group EV study", "", f"Liquid trades: {res['meta']['trades_liquid']:,}  sessions {res['meta']['sessions']}", "",
         "BASE r_ema21: " + fm(res["base"][RC]), "BASE r_sma50: " + fm(res["base"][RC2]), "", "## 1. Measure x quintile (r_ema21; sma50 exp/10R+)"]
    for m, row in res["s1_quintiles"].items():
        L.append(f"### {m}")
        for k in range(1, 6):
            c = row[f"Q{k}"]
            L.append(f"- Q{k}: {fm(c['ema21'])} || sma50 exp {c['sma50'].get('exp')} 10R+ {c['sma50'].get('ge10')}%")
        L.append(f"- Q5-Q1 exp by year: {row['Q5_minus_Q1_by_year']} (Q5 better {row['years_Q5_better']})")
    L += ["", "## 2. Per setup (Q1 vs Q5)"]
    for st, d in res["s2_setups"].items():
        L.append(f"### {st}: all {fm(d['all'])}")
        for m in KEY4:
            L.append(f"- {m} Q1: {fm(d[m]['Q1'])}"); L.append(f"- {m} Q5: {fm(d[m]['Q5'])}")
    L += ["", "## 3. Market split (Q1 vs Q5 within tape)"]
    for tk in ["spy50", "spy200", "spy21"]:
        for tl in ["above", "below"]:
            d = res["s3_market"][tk][tl]
            L.append(f"### SPY {tl} {tk}: all {fm(d['all'])}")
            for m in MEASURES:
                L.append(f"- {m} Q1 {fm(d[m]['Q1'])}"); L.append(f"- {m} Q5 {fm(d[m]['Q5'])}")
    L.append("### Rank climbers (g_rank_chg10) x up tape (SPY>50SMA & EMA21 rising)")
    for tl, d in res["s3_market"]["conditional_rank_climbers"].items():
        for k, v in d.items():
            L.append(f"- {tl} {k}: {fm(v)}")
    L += ["", "## 4. Dose curve"]
    for m, d in res["s4_dose"].items():
        L.append(f"### {m}")
        for k, v in d["top"].items(): L.append(f"- {k}: {fm(v)}")
        for k, v in d["slice"].items(): L.append(f"- rank {k}: {fm(v)}")
        L.append(f"- bottom20: {fm(d['bottom20'])}")
    L += ["", "## 5. g_ret20 quintile x g_rank_chg10 quintile (rows ret Q1..5, cols chg Q1..5): exp / 10R+% / n"]
    for a in range(1, 6):
        L.append(f"- ret Q{a}: " + " | ".join(
            f"chg{b}: {res['s5_grid'][f'ret{a}_chg{b}'].get('exp')} / {res['s5_grid'][f'ret{a}_chg{b}'].get('ge10')} / {res['s5_grid'][f'ret{a}_chg{b}'].get('n')}" for b in range(1, 6)))
    L += ["", "## 6. Weak market (SPY < 50SMA)"]
    for k, v in res["s6_weak_market"].items(): L.append(f"- {k}: {fm(v)}")
    s7 = res["s7_winners_losers"]
    L += ["", f"## 7. Winners (r_ema21>=10, n={s7['n_win10']:,}) vs stop-outs (<= -0.9, n={s7['n_stop']:,})", "",
          "| feature | med win | med loss | mean win | mean loss | std diff |", "|---|---|---|---|---|---|"]
    for r_ in s7["features"]:
        L.append(f"| {r_['feature']} | {r_['med_win']} | {r_['med_loss']} | {r_['mean_win']} | {r_['mean_loss']} | {r_['std_diff']} |")
    for f_, b in s7["bins"].items():
        L.append(f"- {f_} (monotonic: {b['monotonic']}): " + "; ".join(f"[{o['lo']},{o['hi']}] n{o['n']} exp {o['exp']:+.3f} 10R+ {o['ge10']}%" for o in b["bins"]))
    L += ["", "## 8. Examples"]
    for k, rows in res["s8_examples"].items():
        L.append(f"### {k}")
        for r_ in rows: L.append("- " + ", ".join(f"{a}={b}" for a, b in r_.items()))
    L += ["", "## 9. Monthly concentration (Q5-Q1 exp per month)"]
    for m, d in res["s9_monthly"].items(): L.append(f"- {m}: {d}")
    if "s11_combo" in res:
        L += ["", "## 11. Combos (strong group x up tape x U&R), 50SMA exit / 21EMA exit"]
        for m, cells in res["s11_combo"].items():
            L.append(f"### {m}")
            for k, d in cells.items():
                if isinstance(d, dict) and "sma50" in d:
                    L.append(f"- {k}: sma50 {fm(d['sma50'])}")
                    L.append(f"  {'':{len(k)}}  ema21 {fm(d['ema21'])}")
    if "s12_examples" in res:
        e = res["s12_examples"]
        L += ["", "## 12. Examples: top 10 g_ext21 x up x U&R, 50SMA exit (gain_atr = move in ATR after slippage)",
              f"median trade {e['median_trade_sma50']:+.2f}R, stopped {e['share_stopped_sma50']:.0%}, "
              f"stop ATR quartiles {e['stop_atr_quartiles']}"]
        for key in ("top_by_r_sma50", "top_by_gain_atr"):
            L.append(f"### {key}")
            for x in e[key]:
                L.append(f"- {x['date']} {x['sym']} ({x['group']}, {x['setup']}): stop {x['stop_atr']:.2f} ATR, "
                         f"{x[RC2]:+.1f}R, {x['gain_atr']:+.1f} ATR")
    if "s13_stop_width" in res:
        L += ["", "## 13. By stop width (ATR), 50SMA exit: EV notes + mean gain in ATR + share of the cell's total R"]
        for name, rows in res["s13_stop_width"].items():
            L.append(f"### {name}")
            if "n" in rows:
                L.append(f"- {fm(rows)}"); continue
            for b, d in rows.items():
                if d.get("n"):
                    L.append(f"- stop {b}: {fm(d)} | gain {d['gain_atr']:+.2f} ATR | {d['share_of_total_r']}% of R")
    (out_dir / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
