"""analyze_rested_leg_robust.py — the rested-leg findings and Gemini's addendum through many cuts.

Research only (STOCKBEE-ROBUST, 2026-12-20). Study doc: knowledge/rested-leg-features-2026-12.md § Robustness.

Owner asks (2026-12-20): test the second handoff (Gemini's "Quant Handoff Addendum": CLV, range contraction,
its volume dry-up, up/down volume, RVOL, ATR-scaled momentum, cohort percentiles, next-open fills); try
other cuts than first-five-years vs last-five; hill-climb autonomously; write it up so another Claude can
rerun and review it.

Inputs (both built by the scripts named, from the cached bars; nothing is fetched here):
  --triage  knowledge/stockbee/triage_trades.pkl   (analyze_momentum_rank_triage.py: every Top 20 RS trigger)
  --label   knowledge/rested_leg/rl_trades.pkl     (analyze_rested_leg_features.py: every labelled trade, ~95 features)

Sections:
  A. the label vs all Top 20 RS trades, through every cut in robustness_cuts.py
  B. single features inside the label (Top 20 RS), each through every cut; fixed thresholds stated in
     CANDIDATES, plus the addendum's cohort-percentile versions
  C. the addendum's features in fifths (the parent script's feature table)
  D. next-open fills vs buying the trigger close
  E. a robust hill climb (objective: the WORST of the four split edges h1/h2/odd/even), each family of
     features on its own and all together, then walk-forward (expanding window and a sliding 4-year one)
  F. the volume reads up close: the addendum dry-up's dose curve through every cut, R by band with each
     band's top stocks, the reads without the three biggest stocks, and a walk-forward THRESHOLD choice
     (each test year's cut-off picked from a fixed grid on the earlier years only, >= 30 trades)
  G. market conditions: the label and the label with the dry-up, split by QQQ / SPY vs their 21EMA,
     50SMA and 200SMA and by universe breadth, with trades per year on each side

Rerun:
    python3 scripts/analyze_rested_leg_robust.py --triage knowledge/stockbee/triage_trades.pkl \
        --label knowledge/rested_leg/rl_trades.pkl > knowledge/rested_leg/robust_out.txt
Check figure: section A's first row reads n 522, rule +3.27 (the label inside Top 20 RS).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank_triage as tri  # noqa: E402
import analyze_rested_leg_features as rlf  # noqa: E402
import robustness_cuts as rc  # noqa: E402

CANDIDATES = {   # name -> (feature, op, value); values are round numbers or the addendum's own framing
    "volume dry: 3-day / 50-day avg <= 0.7": ("vol_dry3", "<=", 0.7),
    "volume dry: 5-day / 50-day avg <= 0.8": ("vol_dry", "<=", 0.8),
    "addendum dry-up: mean V[t-4..t] / V[t-19..t-5] <= 0.8": ("vdu_add", "<=", 0.8),
    "addendum dry-up, cohort pct <= 0.3": ("pct_vdu_add", "<=", 0.3),
    "volume dry (3/50), cohort pct <= 0.3": ("pct_vol_dry3", "<=", 0.3),
    "range contraction ATR5/ATR20 <= 0.8": ("contr5_20", "<=", 0.8),
    "range contraction, cohort pct <= 0.3": ("pct_contr5_20", "<=", 0.3),
    "CLV (prior close) >= 0.5": ("clv", ">=", 0.5),
    "CLV 5-day mean >= 0.2": ("clv5", ">=", 0.2),
    "up/down volume 20d >= 1.2": ("updn_vol20", ">=", 1.2),
    "RVOL (prior day) <= 0.8": ("rvol", "<=", 0.8),
    "ATR-scaled momentum (C-SMA40)/ATR >= 4": ("vnm40", ">=", 4.0),
    "median 20d $ volume >= $50M": ("mdv20", ">=", 50.0),
    "QQQ above its 200-day": ("qqq_s200", ">=", 1.0),
    "RS rank <= 10": ("rank_rs", "<=", 10),
    "price <= $20": ("price", "<=", 20),
}
FAMILIES = {
    "volume": ["vol_dry3", "vol_dry", "vdu_add", "pct_vdu_add", "pct_vol_dry3", "pct_vol_dry", "updn_vol20", "rvol", "vol_trend", "mdv20", "dv"],
    "addendum": ["clv", "clv5", "contr5_20", "pct_contr5_20", "vdu_add", "pct_vdu_add", "updn_vol20", "rvol", "vnm10", "vnm20", "vnm40", "vnm120", "mdv20", "er40", "off_hi20"],
    "tape": ["qqq_s200", "qqq_stage2", "qqq_s50", "qqq_e21", "spy_s200", "breadth50", "breadth200", "breadth50_chg10", "spy_ret_m", "qqq_ret_m"],
}
CLIMB_MIN_N = 100
WF_GRID = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2)
WF_MIN_N = 30
TOP3 = ("NIO", "AXTI", "RIOT")   # the three stocks with the most R in the label (rl_out.txt)


def walk_forward_threshold(d, feat, grid=WF_GRID, min_n=WF_MIN_N, years=range(2021, 2027)):
    """Each test year: pick `feat <= t` (t from grid) with the best R/trade on the earlier years, apply it."""
    rows, picked, every = [], [], []
    for y in years:
        tr, te = d[d["year"] < y], d[d["year"] == y]
        ok = [t for t in grid if (tr[feat] <= t).sum() >= min_n]
        if not ok:
            rows.append(f"    {y}: no threshold with >= {min_n} earlier trades"); every.append(te); continue
        t = max(ok, key=lambda t: tr.loc[tr[feat] <= t, "r"].mean())
        s = te[te[feat] <= t]
        picked.append(s); every.append(te)
        rows.append(f"    {y}: pick <= {t}  n {len(s)} {s['r'].mean():+.2f}R vs label {len(te)} {te['r'].mean():+.2f}R")
    a = pd.concat(picked) if picked else d.iloc[:0]
    b = pd.concat(every)
    rest = b[~b.index.isin(a.index)]
    rows.append(f"    all test years: picked n {len(a)} {a['r'].mean():+.2f}R vs label n {len(b)} {b['r'].mean():+.2f}R"
                f" (label without the picked: n {len(rest)} {rest['r'].mean():+.2f}R)")
    return rows


def as_r(d: pd.DataFrame, col: str = "r_s50") -> pd.DataFrame:
    d = d.copy()
    d["r"] = d[col]
    return d[d["r"].notna()]


def robust_score(d, m):
    e = [rc._edge(d[s], m[s]) for s in (d["year"] <= 2021, d["year"] > 2021, d["year"] % 2 == 1, d["year"] % 2 == 0)]
    return min(e) if all(x == x for x in e) else -np.inf


def climb_robust(d, fl, steps=3, min_n=CLIMB_MIN_N, log=None):
    rule = []
    for step in range(steps):
        cur_m = rlf.apply(d, rule) if rule else pd.Series(True, index=d.index)
        cur_score = robust_score(d, cur_m) if rule else 0.0
        best = None
        for f, op, v in rlf.candidates(d[cur_m], fl):
            m = cur_m & rlf.apply(d, [(f, op, v)]).fillna(False)
            if m.sum() < min_n or m.sum() == cur_m.sum():
                continue
            # each split needs some trades
            if min(m[d["year"] <= 2021].sum(), m[d["year"] > 2021].sum(), m[d["year"] % 2 == 1].sum(), m[d["year"] % 2 == 0].sum()) < 20:
                continue
            s = robust_score(d, m)
            if best is None or s > best[0]:
                best = (s, f, op, v)
        if best is None or best[0] <= cur_score:
            break
        rule.append(best[1:])
        if log is not None:
            m = rlf.apply(d, rule)
            log.append(f"  step {step + 1}: + {best[1]} {best[2]} {best[3]:.4g}  worst split edge {best[0]:+.2f}  "
                       f"n {int(m.sum())} {d.loc[m, 'r'].mean():+.2f}R vs base {d['r'].mean():+.2f}R")
    return rule


def walk_forward(d, fl, window=None, min_n=CLIMB_MIN_N):
    sel, base = [], []
    rows = []
    for Y in range(2021, 2027):
        tr = d[(d["year"] < Y) & ((d["year"] >= Y - window) if window else True)]
        te = d[d["year"] == Y]
        if not len(te):
            continue
        rl = climb_robust(tr, fl, min_n=max(40, int(min_n * len(tr) / len(d))))
        s = te[rlf.apply(te, rl)] if rl else te
        sel.append(s); base.append(te)
        rows.append(f"    {Y}: {' & '.join(f'{f} {op} {v:.3g}' for f, op, v in rl) or '(none)'} -> n {len(s)} "
                    f"{s['r'].mean():+.2f}R vs label {len(te)} {te['r'].mean():+.2f}R")
    a, b = pd.concat(sel), pd.concat(base)
    return rows, a, b


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--triage", type=Path, default=Path("knowledge/stockbee/triage_trades.pkl"))
    ap.add_argument("--label", type=Path, default=Path("knowledge/rested_leg/rl_trades.pkl"))
    args = ap.parse_args(argv)
    P = print
    # A. label vs Top 20 RS
    U = tri.uar(pd.read_pickle(args.triage))
    U = as_r(U[U["in_rs20"]])
    lab = tri.TUNED["big_leg"](U) & tri.TUNED["rested"](U) & ~tri.EVENT_GAP(U).fillna(False)
    P("== A. The rested-leg label inside Top 20 RS vs all Top 20 RS trades (U&R, 50SMA exit) ==")
    P(rc.fmt("label vs Top 20 RS", rc.suite(U, lab)))
    for nm, m in (("big leg alone", tri.TUNED["big_leg"](U)), ("rested alone", tri.TUNED["rested"](U)),
                  ("big leg & rested (no gap rule)", tri.TUNED["big_leg"](U) & tri.TUNED["rested"](U))):
        P(rc.fmt(nm, rc.suite(U, m.fillna(False))))
    # B. candidates inside the label
    T = pd.read_pickle(args.label)
    L20 = as_r(T[T["rank_rs"] <= 20])
    LA = as_r(T)
    P("\n== B. Single features inside the label (Top 20 RS; base = the label) ==")
    for nm, (f, op, v) in CANDIDATES.items():
        if f not in L20.columns:
            P(f"{nm}: feature missing"); continue
        m = rlf.apply(L20, [(f, op, v)]).fillna(False)
        P(rc.fmt(nm, rc.suite(L20, m)) if m.sum() >= 10 else f"{nm}: only {int(m.sum())} trades")
    P("\n== B2. Same, label over every RS rank (base = that label) ==")
    for nm, (f, op, v) in CANDIDATES.items():
        if f in LA.columns:
            m = rlf.apply(LA, [(f, op, v)]).fillna(False)
            P(rc.fmt(nm, rc.suite(LA, m)) if m.sum() >= 10 else f"{nm}: only {int(m.sum())} trades")
    # C. addendum features in fifths
    P("\n== C. Addendum features in fifths (label, Top 20 RS; R/trade) ==")
    add = [c for c in FAMILIES["addendum"] + ["pct_vol_dry3", "pct_tight5", "gap_open"] if c in L20.columns]
    out: list[str] = []
    rlf.feature_table(L20[["r_s50", "year", "date", "sym"] + add], out)
    P("\n".join(out))
    # D. fills
    P("\n== D. Next-open fills vs the trigger close (addendum guardrail) ==")
    for nm, d in (("label & Top 20 RS", T[T["rank_rs"] <= 20]), ("label, any RS", T)):
        P(tri.line(f"{nm}, buy the close", d))
        o = d[d["r_open"].notna()].assign(r_s50=lambda x: x["r_open"])   # hold column: the close entry's (a day longer)
        P(tri.line(f"{nm}, buy the next open", o))
        dry = d["vol_dry3"] <= 0.7
        P(tri.line(f"{nm} & volume dry, buy the close", d[dry]))
        P(tri.line(f"{nm} & volume dry, buy the next open", o[o["vol_dry3"] <= 0.7]))
        add = d["vdu_add"] <= 0.8
        P(tri.line(f"{nm} & addendum dry-up, buy the close", d[add]))
        P(tri.line(f"{nm} & addendum dry-up, buy the next open", o[o["vdu_add"] <= 0.8]))
    Lo = as_r(T[T["rank_rs"] <= 20], "r_open")
    P(rc.fmt("next open: volume dry inside the label", rc.suite(Lo, (Lo["vol_dry3"] <= 0.7))))
    P(rc.fmt("next open: addendum dry-up inside the label", rc.suite(Lo, (Lo["vdu_add"] <= 0.8))))
    # E. robust climb
    P("\n== E. Robust hill climb (maximise the worst of the h1/h2/odd/even edges), label & Top 20 RS ==")
    allf = rlf.feats(L20.drop(columns=["r", "r_open"], errors="ignore"))
    fams = dict(FAMILIES, all=allf)
    for fam, fl in fams.items():
        fl = [f for f in fl if f in L20.columns]
        log: list[str] = []
        rule = climb_robust(L20, fl, log=log)
        P(f"-- family {fam} ({len(fl)} features)")
        P("\n".join(log) if log else "  no step improves the worst split")
        if rule:
            P(rc.fmt("  climbed rule", rc.suite(L20, rlf.apply(L20, rule).fillna(False))))
        for w, wn in ((None, "expanding"), (4, "sliding 4y")):
            rows, a, b = walk_forward(L20, fl, window=w)
            P(f"  walk-forward ({wn}):"); P("\n".join(rows))
            P(f"    all test years: rule n {len(a)} {a['r'].mean():+.2f}R vs label n {len(b)} {b['r'].mean():+.2f}R")
    # F. the volume reads up close
    P("\n== F. Volume reads up close (label & Top 20 RS) ==")
    for t in (0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 1.0):
        P(rc.fmt(f"vdu_add <= {t}", rc.suite(L20, L20["vdu_add"] <= t)))
    for f, bands in (("vdu_add", (0, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2, 99)), ("vol_dry3", (0, 0.5, 0.6, 0.7, 0.8, 1.0, 99))):
        P(f"-- {f} by band: R/trade, and the three stocks with the most R in the band")
        for lo, hi in zip(bands[:-1], bands[1:]):
            g = L20[(L20[f] > lo) & (L20[f] <= hi)]
            top = g.groupby("sym")["r"].sum().sort_values(ascending=False).head(3)
            P(f"  ({lo}, {hi}]  n {len(g):4d} {g['r'].mean():+.2f}R  top: " + ", ".join(f"{k} {v:+.0f}R" for k, v in top.items()))
    X = L20[~L20["sym"].isin(TOP3)]
    P("-- without " + ", ".join(TOP3) + " (base = the label without them)")
    P(rc.fmt("vdu_add <= 0.8", rc.suite(X, X["vdu_add"] <= 0.8)))
    P(rc.fmt("vol_dry3 <= 0.7", rc.suite(X, X["vol_dry3"] <= 0.7)))
    P(rc.fmt("rvol <= 0.8", rc.suite(X, X["rvol"] <= 0.8)))
    P(rc.fmt("price <= 20", rc.suite(X, X["price"] <= 20)))
    P(f"-- walk-forward threshold choice (grid {WF_GRID}, >= {WF_MIN_N} earlier trades)")
    for f in ("vdu_add", "vol_dry3", "rvol", "contr5_20"):
        P(f"  {f}:"); P("\n".join(walk_forward_threshold(L20, f)))
    # G. market conditions
    P("\n== G. Market conditions (label & Top 20 RS; dry = vdu_add <= 0.8) ==")
    dry = L20["vdu_add"] <= 0.8
    for nm, col in (("QQQ above its 200SMA", "qqq_s200"), ("QQQ in stage 2", "qqq_stage2"), ("QQQ above its 50SMA", "qqq_s50"),
                    ("QQQ above its 21EMA", "qqq_e21"), ("SPY above its 200SMA", "spy_s200")):
        for side, m in (("yes", L20[col] >= 1), ("no ", L20[col] < 1)):
            g, gd = L20[m], L20[m & dry]
            P(f"  {nm} {side}: label n {len(g):3d} {g['r'].mean():+.2f}R | with dry n {len(gd):3d} {gd['r'].mean():+.2f}R"
              f" | trades by year {g.groupby('year').size().to_dict()}")
    for c in ("breadth50", "breadth200"):
        for q in (0.3, 0.5, 0.7):
            m = L20[c] >= q
            P(f"  {c} >= {q}: n {int(m.sum())} {L20.loc[m, 'r'].mean():+.2f}R vs below n {int((~m).sum())} {L20.loc[~m, 'r'].mean():+.2f}R")
    P(rc.fmt("QQQ above 200SMA, inside the label", rc.suite(L20, L20["qqq_s200"] >= 1)))
    P(rc.fmt("QQQ above 200SMA, inside label & dry", rc.suite(L20[dry], L20.loc[dry, "qqq_s200"] >= 1)))
    P(rc.fmt("dry & QQQ above 200SMA, vs the label", rc.suite(L20, dry & (L20["qqq_s200"] >= 1))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
