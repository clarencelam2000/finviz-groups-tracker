"""analyze_opt5.py — tables for option 5 (best long entry inside a leader). All choices OURS unless marked owner.

Reads events.parquet (build_opt5.py) and writes:
  ev_all.csv        every entry x list x stop/exit variant: full EV notes, main read (every stop) and check run (stop >= 0.1 ATR),
                    halves 2018-21 / 2022-26, years positive, tape (QQQ above / below its 200SMA)
  rank_top30.csv    entries ranked on the Top 30 list by their best variant, with the leader-minus-baseline lift
  stopwidth.csv     stop-width bins for each entry's best variant and for the owner stop x 50SMA exit
  shape.csv         hold time, exit reasons, E-ratio, excess vs QQQ over the hold, per entry (best variant, Top 30)
  families.csv      path / distribution / opportunity / leadership families per entry x list
  years.csv         by-year mean R for each entry's best variant on Top 30
Rerun: python3 -I /mnt/project-files/leader-greens/opt5/analyze_opt5.py
"""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/opt5")
LISTS = ["top20", "top30", "rs90", "base"]
MIN_N = 150


def load():
    E = pd.read_parquet(OUT / "events.parquet")
    E["half"] = np.where(E.year <= 2021, "h1", "h2")
    return E


def rcols(E):
    return [c for c in E.columns if c.startswith("R_")]


def stop_of(v):
    for s in g.STOPS:
        if v.startswith("R_" + s + "_"):
            return s
    raise KeyError(v)


def ev_row(sub, v):
    r = sub[v].to_numpy(float)
    d = g.dist(r)
    out = {k: d.get(k, np.nan) for k in ("n", "mean", "median", "win", "avg_win", "avg_loss", "share_5r", "share_10r", "max", "min", "pf", "skew")}
    sa = sub["stopatr_" + stop_of(v)].to_numpy(float)
    m = np.isfinite(r) & (sa >= 0.1)
    dc = g.dist(r[m])
    out.update(chk_n=dc.get("n", 0), chk_mean=dc.get("mean", np.nan), chk_10r=dc.get("share_10r", np.nan))
    for h in ("h1", "h2"):
        rr = sub.loc[sub.half == h, v].to_numpy(float)
        rr = rr[np.isfinite(rr)]
        out[f"{h}_n"], out[f"{h}_mean"] = len(rr), (rr.mean() if len(rr) else np.nan)
    ym = sub.groupby("year")[v].agg(["mean", "count"])
    ym = ym[ym["count"] >= 20]
    out["years_pos"] = int((ym["mean"] > 0).sum())
    out["years_n"] = len(ym)
    for tp, lab in ((True, "tape_up"), (False, "tape_dn")):
        rr = sub.loc[sub.tape_up == tp, v].to_numpy(float)
        rr = rr[np.isfinite(rr)]
        out[f"{lab}_n"], out[f"{lab}_mean"] = len(rr), (rr.mean() if len(rr) else np.nan)
    rk = np.isfinite(r) & np.isfinite(sa)
    out["atr_capt_mean"] = np.mean(r[rk] * (sa[rk] + 2 * g.SLIP_ATR)) if rk.any() else np.nan  # move captured, in ATR
    out["stop_atr_med"] = np.nanmedian(sa[np.isfinite(r)]) if np.isfinite(r).any() else np.nan
    out["stop_pct_med"] = np.nanmedian(sub["stoppct_" + stop_of(v)].to_numpy(float)[np.isfinite(r)]) if np.isfinite(r).any() else np.nan
    hold = sub["hold_" + v[2:]].to_numpy(float)[np.isfinite(r)]
    out["hold_med"] = np.median(hold) if len(hold) else np.nan
    big = np.isfinite(r) & (r >= 10)
    out["hold_med_10r"] = np.median(sub["hold_" + v[2:]].to_numpy(float)[big]) if big.any() else np.nan
    out["tail_tickers_10r"] = sub.loc[big, "ticker"].nunique()
    return out


def main():
    E = load()
    V = rcols(E)
    rows = []
    for ent, ge in E.groupby("entry"):
        for lst in LISTS:
            sub = ge[ge[lst]]
            if len(sub) < 30:
                continue
            for v in V:
                d = ev_row(sub, v)
                d.update(entry=ent, list=lst, variant=v[2:])
                rows.append(d)
    A = pd.DataFrame(rows)
    A.to_csv(OUT / "ev_all.csv", index=False)
    print("ev_all", A.shape, flush=True)

    # ranking on Top 30 (and Top 20 / RS90), best variant by mean R with n >= MIN_N
    rk = []
    for lst in ("top30", "top20", "rs90"):
        a = A[(A.list == lst) & (A.n >= MIN_N)]
        for ent, ga in a.groupby("entry"):
            b = ga.sort_values("mean", ascending=False).iloc[0]
            own = ga[ga.variant == "st_01atr_daylow_x_s50"]
            base = A[(A.list == "base") & (A.entry == ent) & (A.variant == b.variant)]
            rk.append(dict(list=lst, entry=ent, best_variant=b.variant, n=b.n, mean=b["mean"], median=b["median"],
                           win=b.win, avg_win=b.avg_win, avg_loss=b.avg_loss, share_5r=b.share_5r, share_10r=b.share_10r,
                           max=b["max"], pf=b.pf, atr_capt=b.atr_capt_mean, stop_atr_med=b.stop_atr_med, hold_med=b.hold_med, chk_mean=b.chk_mean, h1=b.h1_mean, h2=b.h2_mean,
                           years=f"{b.years_pos}/{b.years_n}", tape_up=b.tape_up_mean, tape_dn=b.tape_dn_mean,
                           base_mean=base["mean"].iloc[0] if len(base) else np.nan,
                           lift_vs_base=b["mean"] - (base["mean"].iloc[0] if len(base) else np.nan),
                           owner_stop_s50_mean=own["mean"].iloc[0] if len(own) else np.nan,
                           variants_pos=int((ga["mean"] > 0).sum()), variants=len(ga),
                           median_variant_mean=ga["mean"].median()))
    RK = pd.DataFrame(rk).sort_values(["list", "mean"], ascending=[True, False])
    RK.to_csv(OUT / "rank_top30.csv", index=False)
    print(RK[RK.list == "top30"].to_string(), flush=True)

    # stop-width table
    bins = [0, 0.05, 0.1, 0.25, 0.5, 1, 99]
    sw = []
    best = RK[RK.list == "top30"].set_index("entry")["best_variant"].to_dict()
    for ent, ge in E[E.top30].groupby("entry"):
        for v in {best.get(ent, "st_01atr_daylow_x_s50"), "st_01atr_daylow_x_s50"}:
            col = "R_" + v
            sa = ge["stopatr_" + stop_of(col)]
            cut = pd.cut(sa, bins, right=False)
            for b_, gb in ge.groupby(cut, observed=True):
                d = g.dist(gb[col])
                if d["n"] == 0:
                    continue
                sw.append(dict(entry=ent, variant=v, bin=str(b_), n=d["n"], mean=d["mean"], median=d["median"], win=d["win"],
                               avg_win=d["avg_win"], avg_loss=d["avg_loss"], share_10r=d["share_10r"], max=d["max"], min=d["min"]))
    pd.DataFrame(sw).to_csv(OUT / "stopwidth.csv", index=False)

    # shape: hold, exit reasons, E-ratio, xs QQQ over hold (Top 30, best variant)
    D = g.load()
    Q = D["C"]["QQQ"].to_numpy(float)
    nQ = len(Q)
    sh = []
    why_names = {1: "stop", 2: "ma", 3: "trail", 4: "time", 5: "maxhold", 6: "open"}
    for ent, ge in E[E.top30].groupby("entry"):
        v = best.get(ent)
        if v is None:
            continue
        r = ge["R_" + v].to_numpy(float)
        hold = ge["hold_" + v].to_numpy(int)
        why = ge["why_" + v].to_numpy(int)
        m = np.isfinite(r)
        st = ge["stopatr_" + stop_of("R_" + v)].to_numpy(float) * ge.atr.to_numpy(float)
        risk = st + 2 * g.SLIP_ATR * ge.atr.to_numpy(float)
        px = ge.fill.to_numpy(float) + 2 * g.SLIP_ATR * ge.atr.to_numpy(float) + r * risk
        ret = (px / ge.fill.to_numpy(float) - 1) * 100
        t = ge.t.to_numpy(int)
        ex = np.minimum(t + hold, nQ - 1)
        qret = (Q[ex] / Q[t] - 1) * 100
        xs = ret - qret
        d = dict(entry=ent, variant=v, n=int(m.sum()), hold_med=np.median(hold[m]), hold_mean=hold[m].mean(),
                 ret_pct_mean=np.nanmean(ret[m]), qqq_pct_mean=np.nanmean(qret[m]), xs_qqq_hold_mean=np.nanmean(xs[m]),
                 xs_qqq_hold_median=np.nanmedian(xs[m]), ret_per_day_pct=np.nanmean(ret[m]) / max(hold[m].mean(), 1),
                 E20=ge.mfe20_atr.mean() / ge.mae20_atr.mean(), E60=ge.mfe60_atr.mean() / ge.mae60_atr.mean())
        for w, nm in why_names.items():
            k = m & (why == w)
            d[f"share_{nm}"] = k.sum() / max(m.sum(), 1)
            d[f"meanR_{nm}"] = r[k].mean() if k.any() else np.nan
        sh.append(d)
    pd.DataFrame(sh).to_csv(OUT / "shape.csv", index=False)

    # other families per entry x list
    fam_cols = ["nh20", "nh60", "nh120", "nh250", "days_to_nh", "dd_before_nh_pct", "race_2_1", "race_3_1", "leg2x_250",
                "fwd20", "fwd60", "fwd120", "xs_qqq20", "xs_qqq60", "xs_qqq120", "xs_univ60", "xs_leaders60", "xs_leaders120",
                "rs90_at21", "rs90_at63", "rs90_at126", "mfe20_atr", "mae20_atr", "mfe60_atr", "mae60_atr"]
    E.groupby(["entry"] + [])
    fr = []
    for lst in LISTS:
        x = E[E[lst]].groupby("entry")[fam_cols].mean()
        x["n"] = E[E[lst]].groupby("entry").size()
        x["fwd60_median"] = E[E[lst]].groupby("entry")["fwd60"].median()
        x["E20"] = x.mfe20_atr / x.mae20_atr
        x["E60"] = x.mfe60_atr / x.mae60_atr
        x["list"] = lst
        fr.append(x.reset_index())
    pd.concat(fr).to_csv(OUT / "families.csv", index=False)

    # years
    yr = []
    for ent, ge in E[E.top30].groupby("entry"):
        v = best.get(ent)
        if v is None:
            continue
        y = ge.groupby("year")["R_" + v].agg(["mean", "count"]).reset_index()
        y["entry"], y["variant"] = ent, v
        yr.append(y)
    pd.concat(yr).to_csv(OUT / "years.csv", index=False)
    print("done", flush=True)


if __name__ == "__main__":
    main()
