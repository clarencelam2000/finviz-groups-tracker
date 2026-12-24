"""analyze_opt4.py — tables for option 4, second-wave leaders (leader-greens, 2026-12-24). All choices OURS.

Reads opt4/events.parquet (+ lib.parquet) from build_opt4.py and writes opt4/tables/*.csv|json:
  base_rates.csv       per trigger x group (strict ex-leader / broad ex-leader / never-leader) x depth: every outcome family
  matched.csv          ex-leader minus never-leader on the same trigger, same calendar month (date-matched)
  r_grid.csv           every trigger x entry x stop x exit (strict ex-leaders, depth >= 35): full EV notes + halves + years
  r_main.csv           main read (owner stop 0.1 ATR under day low, 50SMA exit) per trigger x entry x depth, all + stop>=0.1ATR
  stop_width.csv       main R by stop-width bucket (ATR)
  checks.csv           halves / years / tape (QQQ vs 200SMA) for the main reads
  trader_side.json     false alarm vs miss cost in R, entries available after the flag
  examples.csv         named examples: when each trigger fired and what followed
  grid_hc.csv          grid over trigger x depth x tape x RS-at-trigger x entry for mean R (n >= 80), with halves
  pooled.parquet       analyzer-ready table (ex-broad leaders, trigger dummies, index/price-level keys dropped)
Rerun: cd /mnt/project-files/leader-greens/opt4 && python3 -I analyze_opt4.py
"""
import json
import sys
import warnings
from pathlib import Path

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
import numpy as np
import pandas as pd

import lg_core as g

warnings.filterwarnings("ignore")
OUT = Path("/mnt/project-files/leader-greens/opt4")
TB = OUT / "tables"
TB.mkdir(exist_ok=True)
TRIG = ["T200", "Trs70", "Trs80", "Thi63", "Thalf", "Tbase", "Ttt", "Trsl", "Tq"]
MAINR = "R_st_01atr_daylow_x_s50"
FAM_OUT = ["y_sw126", "y_sw252", "y_peak252", "nh120", "half_back126", "race_3_1.5", "fwd126", "fwd252", "xs_qqq126",
           "xs_qqq252", "xs_univ252", "xs_leaders252", "mfe252_pct", "mae63_pct", "leg2x_252", "y_rs90_at63", "y_rs90_at126",
           "y_rs90_at252", "y_rs90_share252", "ret_per_day252", "days_to_sw", "dd_before_sw_pct"]


def load():
    df = pd.read_parquet(OUT / "events.parquet")
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df.date.dt.year
    df["half"] = np.where(df.year <= 2021, 1, 2)
    df["tape"] = np.where(df.qqq_d200 > 0, "up", "down")
    # censor (ours): a hit-or-miss label within h sessions is NaN unless h sessions of future exist (else hits-only bias)
    for c in [c for c in df.columns if c.startswith(("y_sw", "y_peak", "nh"))]:
        h = int("".join(ch for ch in c if ch.isdigit()))
        df.loc[df.fwd_avail < h, c] = np.nan
    df["grp"] = np.where(df.ex_leader == 1, "exl_strict", np.where(df.ex_broad == 1, "exl_broad_only", "never"))
    return df


def summarize(d):
    r = {"n": len(d), "episodes": d.groupby(["j", "pk_i"]).ngroups}
    for c in FAM_OUT:
        if c in d:
            r[c] = d[c].mean() if not c.startswith(("fwd", "xs_", "mfe", "days_to", "dd_before")) else d[c].median()
    for c in ("fwd252", "xs_qqq252"):
        r[c + "_mean"] = d[c].mean()
    return r


def base_rates(df):
    rows = []
    for trg in TRIG:
        for grp in ("exl_strict", "exl_broad_only", "never"):
            for dep in (25, 35, 50):
                d = df[(df.trig == trg) & (df.grp == grp) & (df.ep_depth >= dep)]
                if len(d) < 20:
                    continue
                rows.append(dict(trig=trg, grp=grp, depth_min=dep, **summarize(d)))
    t = pd.DataFrame(rows)
    t.to_csv(TB / "base_rates.csv", index=False)
    return t


def matched(df):
    """ex-leader minus never-leader on the same trigger and calendar month (equal weight per month)."""
    rows = []
    df = df.assign(ym=df.date.dt.to_period("M"))
    for trg in TRIG:
        d = df[(df.trig == trg) & (df.ep_depth >= 35)]
        a = d[d.grp == "exl_strict"]
        b = d[d.grp == "never"]
        for c in ["y_sw252", "y_peak252", "xs_qqq252", "fwd252", "leg2x_252", "y_rs90_at126", "E0_" + MAINR, "E5_" + MAINR]:
            if c not in d:
                continue
            ma, mb = a.groupby("ym")[c].mean(), b.groupby("ym")[c].mean()
            both = ma.index.intersection(mb.index)
            if len(both) < 10:
                continue
            diff = ma[both] - mb[both]
            na = a[a.ym.isin(both)][c].notna().sum()
            rows.append(dict(trig=trg, outcome=c, months=len(both), n_exl=int(na), exl=ma[both].mean(), never=mb[both].mean(),
                             diff=diff.mean(), diff_se=diff.std() / np.sqrt(len(both)), months_exl_better=(diff > 0).mean()))
    t = pd.DataFrame(rows)
    t.to_csv(TB / "matched.csv", index=False)
    return t


def r_grid(df):
    d = df[(df.ex_leader == 1) & (df.ep_depth >= 35)]
    rows = []
    rcols = sorted({c.split("_", 1)[1] for c in d.columns if c.startswith(("E0_R_", "E1_R_", "E2_R_", "E5_R_"))})
    for trg in TRIG:
        dt = d[d.trig == trg]
        for en in ("E0", "E1", "E2", "E5"):
            for rc in rcols:
                c = f"{en}_{rc}"
                if c not in dt or dt[c].notna().sum() < 30:
                    continue
                x = g.dist(dt[c])
                x.update(trig=trg, entry=en, rule=rc, h1=dt.loc[dt.half == 1, c].mean(), h2=dt.loc[dt.half == 2, c].mean(),
                         up=dt.loc[dt.tape == "up", c].mean(), down=dt.loc[dt.tape == "down", c].mean(),
                         years_pos=int((dt.groupby("year")[c].mean() > 0).sum()),
                         years=int((dt.groupby("year")[c].count() >= 10).sum()))
                rows.append(x)
    t = pd.DataFrame(rows)
    t.to_csv(TB / "r_grid.csv", index=False)
    return t


def r_main(df):
    rows = []
    for grp in ("exl_strict", "exl_broad_only", "never"):
        for dep in (25, 35, 50):
            for trg in TRIG:
                d = df[(df.grp == grp) & (df.ep_depth >= dep) & (df.trig == trg)]
                for en in ("E0", "E1", "E2", "E5"):
                    c = f"{en}_{MAINR}"
                    if c not in d or d[c].notna().sum() < 30:
                        continue
                    for chk, m in (("all", d[c].notna()), ("stop>=0.1ATR", d[f"{en}_stop_atr_main"] >= 0.1)):
                        x = g.dist(d.loc[m, c])
                        x.update(grp=grp, depth_min=dep, trig=trg, entry=en, check=chk,
                                 stop_atr_med=d.loc[m, f"{en}_stop_atr_main"].median(),
                                 hold_med=d.loc[m, f"{en}_hold_main"].median() if f"{en}_hold_main" in d else np.nan)
                        rows.append(x)
    t = pd.DataFrame(rows)
    t.to_csv(TB / "r_main.csv", index=False)
    return t


def stop_width(df):
    d = df[(df.ex_leader == 1) & (df.ep_depth >= 35)]
    rows = []
    for en in ("E0", "E1", "E2", "E5"):
        c, s = f"{en}_{MAINR}", f"{en}_stop_atr_main"
        b = pd.cut(d[s], [-1, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.5, 99])
        for k, grp in d.groupby(b):
            x = g.dist(grp[c])
            x.update(entry=en, stop_bucket=str(k))
            rows.append(x)
    t = pd.DataFrame(rows)
    t.to_csv(TB / "stop_width.csv", index=False)
    return t


def checks(df, picks):
    rows = []
    for trg, en, rc, dep in picks:
        d = df[(df.ex_leader == 1) & (df.ep_depth >= dep) & (df.trig == trg)]
        c = f"{en}_{rc}"
        for key in ("half", "year", "tape"):
            for k, grp in d.groupby(key):
                x = g.dist(grp[c])
                x.update(trig=trg, entry=en, rule=rc, depth_min=dep, split=key, value=str(k),
                         y_sw252=grp.y_sw252.mean(), xs_qqq252=grp.xs_qqq252.median())
                rows.append(x)
    t = pd.DataFrame(rows)
    t.to_csv(TB / "checks.csv", index=False)
    return t


def trader_side(df):
    out = {}
    d = df[(df.ex_leader == 1) & (df.ep_depth >= 35)]
    for trg in TRIG:
        dt = d[d.trig == trg]
        r = {}
        for en in ("E0", "E1", "E2", "E5"):
            c = f"{en}_{MAINR}"
            r[f"{en}_avail"] = float(dt[c].notna().mean())
            r[f"{en}_R_if_sw252"] = float(dt.loc[dt.y_sw252 == 1, c].mean())
            r[f"{en}_R_if_no_sw252"] = float(dt.loc[dt.y_sw252 == 0, c].mean())
            r[f"{en}_median_R_if_no_sw252"] = float(dt.loc[dt.y_sw252 == 0, c].median())
        r["sw252_rate"] = float(dt.y_sw252.mean())
        r["n"] = len(dt)
        # break-even second-wave rate for E0 (rate p such that p*win + (1-p)*loss = 0)
        w, l_ = r["E0_R_if_sw252"], r["E0_R_if_no_sw252"]
        r["E0_breakeven_sw_rate"] = float(-l_ / (w - l_)) if w > l_ else np.nan
        out[trg] = r
    json.dump(out, open(TB / "trader_side.json", "w"), indent=1, default=float)
    return out


EXAMPLES = ["NVDA", "META", "AMD", "NFLX", "TSLA", "CRWD", "SHOP", "AVGO", "MU", "ANF", "DELL", "PLTR", "AFRM", "UBER",
            "NET", "SNOW", "ZM", "PTON", "MRNA", "DOCU", "SMCI", "ENPH", "SEDG", "TTD", "COIN", "MSTR", "XYZ", "ROKU", "NIO",
            "HPE", "SNDK"]


def examples(df):
    d = df[df.ticker.isin(EXAMPLES) & (df.ex_broad == 1)].copy()
    cols = ["ticker", "grp", "trig", "date", "attempt", "ep_depth", "rs", "y_sw126", "y_sw252", "days_to_sw", "y_peak252",
            "fwd252", "xs_qqq252", "E0_" + MAINR, "E5_" + MAINR]
    d = d[[c for c in cols if c in d]].sort_values(["ticker", "date"])
    d.to_csv(TB / "examples.csv", index=False)
    return d


def grid_hc(df):
    d = df[df.ex_broad == 1].copy()
    d["rsb"] = pd.cut(d.rs, [0, 70, 80, 90, 100], right=False).astype(str)
    rows = []
    for trg in TRIG + ["ANY"]:
        dt = d if trg == "ANY" else d[d.trig == trg]
        for grp in ("exl_strict", "any_ex"):
            dg = dt[dt.ex_leader == 1] if grp == "exl_strict" else dt
            for dep in (25, 35, 50):
                for tape in ("all", "up", "down"):
                    for rsb in ("all",) + tuple(sorted(dg.rsb.unique())):
                        m = (dg.ep_depth >= dep) & ((dg.tape == tape) if tape != "all" else True) & ((dg.rsb == rsb) if rsb != "all" else True)
                        for en in ("E0", "E1", "E2", "E5"):
                            for rc in (MAINR, "R_st_prior_low_x_s50", "R_st_01atr_daylow_x_e21", "R_st_8pct_x_s50",
                                       "R_st_15atr_x_tr3"):
                                c = f"{en}_{rc}"
                                if c not in dg:
                                    continue
                                x = dg.loc[m, c].dropna()
                                if len(x) < 80:
                                    continue
                                h = dg.loc[m & dg[c].notna(), "half"]
                                rows.append(dict(trig=trg, grp=grp, depth=dep, tape=tape, rsb=rsb, entry=en, rule=rc, n=len(x),
                                                 mean=x.mean(), median=x.median(), win=(x > 0).mean(), share_5r=(x >= 5).mean(),
                                                 h1=x[h == 1].mean(), h2=x[h == 2].mean(), n_h1=int((h == 1).sum()),
                                                 sw252=dg.loc[m, "y_sw252"].mean()))
    t = pd.DataFrame(rows).sort_values("mean", ascending=False)
    t.to_csv(TB / "grid_hc.csv", index=False)
    return t


def pooled(df):
    d = df[df.ex_broad == 1].copy()
    lib = pd.read_parquet(OUT / "lib.parquet")
    d = d.join(lib)
    for trg in TRIG:
        d[f"trig_{trg}"] = (d.trig == trg).astype(float)
    d = d.drop(columns=["arm_i", "low_i", "low", "liq_t", "grp", "tape", "year", "half"], errors="ignore")
    d.to_parquet(OUT / "pooled.parquet")
    return d


def main():
    df = load()
    print("events", len(df), df.groupby("grp").size().to_dict(), flush=True)
    base_rates(df)
    matched(df)
    r_grid(df)
    r_main(df)
    stop_width(df)
    trader_side(df)
    examples(df)
    grid_hc(df)
    picks = [(trg, "E0", MAINR, 35) for trg in TRIG] + [(trg, "E5", MAINR, 35) for trg in TRIG]
    checks(df, picks)
    pooled(df)
    print("done", flush=True)


if __name__ == "__main__":
    main()
