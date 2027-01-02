#!/usr/bin/env python3
"""narrow_net/batch.py — NARROW-NET round 2 (2026-12-29): every feature, every list, every cut, in one batch. Research only.

Owner (2026-12-29): "Testing is cheap … Missing and never looking back and coming into bad conclusions and false statements is expensive …
Taking a bad trade or low EV trade is losing from the start." Every threshold, band and pass rule below is ours.

Lists
  dated (stocks as they were, rule 20; dated_lists.py): pdh, uar (and by level: pdl, e9, e21), lb15ur, lb15pdh, bo52, each at market-cap
        floors $1B / $5B / $7B / $10B at the decision bar. Eras 2003-14 / 2015-26.
  today's names (build_features.py + library.py): t30_pdh, t30_und, lab_uar, and the best earlier setups inside them: lab 5-6 checks,
        lab rested leg (the Lab section's own rule), Top 30 #1-in-industry breaks and undercuts. Eras 2018-21 / 2022-26.
Cuts per (list, feature): keep each fifth alone; keep above / below each tenth (18 sweeps); keep the middle 60%; fixed bands where the
unit is natural (ATRs 1 and 2 wide, RSI 10 points, earnings sessions), keep each alone. Every R is the frozen R (plain mean, no caps).
Columns per cut: n kept, share kept, R kept, R dropped, lift, share of total R kept, both eras kept and dropped, years where kept beat
dropped, the dropped trades' same-day gap, kept win %, kept avg loss.
Pass (ours, set before reading results): lift >= +0.05R; kept beat dropped in both eras; keeps >= 30% of trades; dropped trades' same-day
gap < 0; (dated) the same sign of lift at 3+ of the 4 cap floors.
Rerun:  python3 -I scripts/narrow_net/batch.py --dated /p/dated_trades.parquet --surv /p/nn_trades.parquet --lib /p/nn_lib.parquet --out knowledge/narrow_net/r2
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

FLOORS = (1, 5, 7, 10)
SKIP = {"kind", "j", "c", "fill", "stop", "intraday", "lvl", "R", "r21", "r50", "hold", "why", "date", "sym", "industry", "list", "j_entry",
        "yr", "alt", "has_earn", "sd", "lag", "row", "col", "hold21", "era", "ten", "drug", "sign", "u9"}
ATRISH = ("ext_", "atrmv", "e9_e21", "e21_s50", "slope", "range_atr", "stop_atr", "gap_open", "tight10")


def lists(dated: pd.DataFrame, surv: pd.DataFrame) -> dict[str, pd.DataFrame]:
    out = {}
    d = dated.assign(era=(dated.date.dt.year >= 2015).astype(int), alt=dated.r21)
    base = {"pdh": d.kind == "pdh", "uar": d.kind == "uar", "uar_pdl": (d.kind == "uar") & (d.lvl == "pdl"),
            "uar_e9": (d.kind == "uar") & (d.lvl == "e9"), "uar_e21": (d.kind == "uar") & (d.lvl == "e21"),
            "lb15ur": d.kind == "lb15ur", "lb15pdh": d.kind == "lb15pdh", "bo52": d.kind == "bo52",
            "rested_uar": (d.kind == "uar") & (d.leg40 >= 1.9) & (d.rest >= 3), "rested_pdh": (d.kind == "pdh") & (d.leg40 >= 1.9) & (d.rest >= 3)}
    for nm, m in base.items():
        for f in FLOORS:
            x = d[m & ((d.mcap_b >= f) if f > 1 else True)]
            out[f"D_{nm}_{f}B"] = x.reset_index(drop=True)
    s = surv.assign(era=(surv.date.dt.year >= 2022).astype(int))
    sub = {"S_t30_pdh": s.list == "t30_pdh", "S_t30_und": s.list == "t30_und", "S_lab_uar": s.list == "lab_uar",
           "S_lab_6chk": (s.list == "lab_uar") & (s.pts >= 5), "S_lab_rested": (s.list == "lab_uar") & (s.rk0 <= 20) & (s.leg >= 1.9) & (s.rest >= 3),
           "S_t30_pdh_first": (s.list == "t30_pdh") & (s.place == 1), "S_t30_und_first": (s.list == "t30_und") & (s.place == 1)}
    for nm, m in sub.items():
        out[nm] = s[m].reset_index(drop=True)
    for k, x in out.items():
        cnt = x.groupby("date").R.transform("size")
        tot = x.groupby("date").R.transform("sum")
        x["sd"] = np.where(cnt >= 2, x.R - (tot - x.R) / (cnt - 1).clip(lower=1), np.nan)
        x["n_day"] = cnt.astype(float)
        if "industry" in x:
            x["n_ind_day"] = x.groupby(["date", "industry"]).R.transform("size").astype(float)
        x["yr"] = x.date.dt.year
    return out


def masks(f: str, v: np.ndarray):
    ok = np.isfinite(v)
    if ok.sum() < 50 or np.unique(v[ok]).size < 2:
        return
    q = np.nanquantile(v, np.arange(0.1, 1.0, 0.1))
    q5 = np.nanquantile(v, [0.2, 0.4, 0.6, 0.8])
    edges = np.r_[-np.inf, q5, np.inf]
    for i in range(5):
        yield f"fifth {i + 1}", (v >= edges[i]) & (v < edges[i + 1]) | ~ok
    for i, t in enumerate(q):
        yield f">= p{(i + 1) * 10} ({t:.3g})", (v >= t) | ~ok
        yield f"<= p{(i + 1) * 10} ({t:.3g})", (v <= t) | ~ok
    yield "middle 60%", ((v >= q[1]) & (v <= q[7])) | ~ok
    if f.startswith(ATRISH):
        for w in (1, 2):
            for lo in np.arange(-2, 6, w):
                m = (v >= lo) & (v < lo + w)
                if 30 <= m.sum():
                    yield f"band {lo:g} to {lo + w:g} ATR", m | ~ok
    if f.startswith("rsi") or f in ("q_rsi14",):
        for lo in range(30, 100, 10):
            m = (v >= lo) & (v < lo + 10)
            if m.sum() >= 30:
                yield f"band {lo}-{lo + 10}", m | ~ok
    if f in ("to_earn", "since_earn"):
        for lo, hi in ((0, 3), (3, 6), (6, 11), (11, 21), (21, 41), (41, 999)):
            m = (v >= lo) & (v < hi)
            if m.sum() >= 30:
                yield f"sessions {lo}-{hi}", m | ~ok
        yield "drop 0-2 sessions", ~((v >= 0) & (v < 3))
        yield "drop 0-5 sessions", ~((v >= 0) & (v < 6))
        yield "drop 0-10 sessions", ~((v >= 0) & (v < 11))


def evaluate(L: str, x: pd.DataFrame) -> list[dict]:
    R = x.R.to_numpy(float)
    era = x.era.to_numpy()
    yr = x.yr.to_numpy()
    sd = x.sd.to_numpy(float)
    yi, yrs = pd.factorize(yr)
    base = R.mean()
    tot = R.sum()
    rows = []
    feats = [c for c in x.columns if c not in SKIP and x[c].dtype.kind in "fib" and not c.startswith("Unnamed")]
    for f in feats:
        v = x[f].to_numpy(float)
        for nm, m in masks(f, v):
            k = m.sum()
            if k < 30 or k == len(R):
                continue
            dm = ~m
            rk, rd = R[m].mean(), R[dm].mean()
            e = [(R[m & (era == z)].mean(), R[dm & (era == z)].mean()) for z in (0, 1)]
            yk = np.bincount(yi[m], R[m], len(yrs)) / np.maximum(np.bincount(yi[m], None, len(yrs)), 1)
            yd = np.bincount(yi[dm], R[dm], len(yrs)) / np.maximum(np.bincount(yi[dm], None, len(yrs)), 1)
            both = (np.bincount(yi[m], None, len(yrs)) > 0) & (np.bincount(yi[dm], None, len(yrs)) > 0)
            rows.append(dict(list=L, feat=f, cut=nm, n=len(R), base=base, n_keep=int(k), share=k / len(R), R_keep=rk, R_drop=rd,
                             lift=rk - base, totR=R[m].sum() / tot if tot else np.nan, e0_keep=e[0][0], e0_drop=e[0][1],
                             e1_keep=e[1][0], e1_drop=e[1][1], yrs_ahead=int((yk > yd)[both].sum()), yrs=int(both.sum()),
                             sd_drop=np.nanmean(sd[dm]) if dm.any() else np.nan, win_keep=(R[m] > 0).mean() * 100,
                             avgl_keep=R[m][R[m] <= 0].mean()))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dated", required=True)
    ap.add_argument("--surv", required=True)
    ap.add_argument("--lib", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    D = pd.read_parquet(a.dated)
    S = pd.read_parquet(a.surv)
    lib = pd.read_parquet(a.lib).drop(columns=["row", "col"])
    S = pd.concat([S.reset_index(drop=True), lib.reset_index(drop=True)], axis=1)
    S = S.loc[:, ~S.columns.duplicated()]
    Ls = lists(D, S)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for L, x in Ls.items():
        rows += evaluate(L, x)
        print(L, len(x), round(x.R.mean(), 3), len(rows), flush=True)
    B = pd.DataFrame(rows)
    B["pass"] = (B.lift >= 0.05) & (B.e0_keep > B.e0_drop) & (B.e1_keep > B.e1_drop) & (B.share >= 0.3) & (B.sd_drop < 0)
    # dated: same sign at 3+ of 4 floors, by (setup, feature, cut)
    dz = B[B.list.str.startswith("D_")].copy()
    dz["setup"] = dz.list.str.replace(r"_\d+B$", "", regex=True)
    agree = dz.groupby(["setup", "feat", "cut"]).lift.apply(lambda s: int((s > 0).sum())).rename("floors_up")
    B = B.merge(dz[["list", "feat", "cut", "setup"]].merge(agree.reset_index(), on=["setup", "feat", "cut"]), on=["list", "feat", "cut"], how="left")
    B["pass_all"] = B["pass"] & ((B.floors_up >= 3) | B.setup.isna())
    B.to_parquet(out / "all_cuts.parquet", index=False)
    summ = dict(lists=len(Ls), trades={k: len(v) for k, v in Ls.items()}, cuts_tested=len(B), features=int(B.feat.nunique()),
                passed=int(B.pass_all.sum()), passed_by_list=B[B.pass_all].groupby("list").size().to_dict())
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=int))
    print(json.dumps({k: v for k, v in summ.items() if k != "trades"}, default=int)[:1500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
