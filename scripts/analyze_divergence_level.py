#!/usr/bin/env python3
"""Does the MACD path effect of knowledge/divergence-study-2026-12.md § A3 survive the matching RSI got? (review of PR #655)

  python3 scripts/analyze_divergence_level.py --in /tmp/div --bars-cache /tmp/bars10y
--in: output of `analyze_divergence.py build`. Same bearish swing highs (piv5, liquid, close > SMA50) and strata as that
study's cem_diff, then also matched on the indicator's level at the first peak (MACD as a share of price) and on how far the
close already sits below the high (ATR). Check figure: MACD line, new high within 20: -4.6 -> +0.2 points with the level match.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_divergence as ad
from analyze_radar_stages import load_bars


def matched(X, y, extra=()):
    """PURE. (divergence - control in y, matched divergences): year x move x RS band x ATR% strata plus quintiles of `extra`."""
    Z = X.dropna(subset=[y, *extra]).copy(); q = lambda c, n: pd.qcut(Z[c].rank(method="first"), n, labels=False)
    Z["q0"], Z["q1"], Z["q2"] = q("px_move", 5), pd.cut(Z.rs, [-1, 50, 80, 90, 100], labels=False), q("atrp", 3); k = ["year", "q0", "q1", "q2"]
    for i, e in enumerate(extra): Z[f"x{i}"] = q(e, 5); k.append(f"x{i}")
    g = Z.groupby([*k, "div"])[y].agg(["mean", "count"]).unstack("div").dropna(); g = g[(g["count"] >= 3).all(axis=1)]; w = g[("count", True)]
    return ((g[("mean", True)] - g[("mean", False)]) * w).sum() / w.sum(), int(w.sum())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--in", dest="inp", type=Path, required=True); ap.add_argument("--bars-cache", type=Path, required=True); a = ap.parse_args()
    E = pd.read_pickle(a.inp / "events.pkl"); cols = json.loads((a.inp / "meta.json").read_text())["cols"]
    E = E[(E.side == "bear") & (E.det == "piv5") & (E.dv >= ad.aps.MIN_DOLLAR_VOL_M) & E.up50].copy()
    F = load_bars(a.bars_cache, cols, "10y"); C, H, L = (F[k][cols] for k in ("close", "high", "low")); pc = C.shift(1)
    A = np.maximum(H - L, np.maximum((H - pc).abs(), (L - pc).abs())).rolling(14, min_periods=14).mean().to_numpy(); C, H = C.to_numpy(), H.to_numpy()
    c = E.sym.map({s: i for i, s in enumerate(cols)}).to_numpy(); d, i, k = (E[x].to_numpy() for x in "dik")
    E["dist"] = (H[i, c] - C[d, c]) / A[d, c]; E["kp_macd"], E["kp_hist"] = E.k_macd / C[k, c], E.k_hist / C[k, c]
    E["pb10"] = np.where(E.pb_pct.notna(), (E.pb_pct <= -.1).astype(float), np.nan); E["new_f"] = E.new_ext.astype(float); print("events", len(E))
    for nm, lv in (("rsi", "k_rsi"), ("macd", "kp_macd"), ("hist", "kp_hist")):
        X = E[E[f"v_{nm}"].notna()].copy(); X["div"] = X[f"v_{nm}"] < 0; print(nm)
        for lab, ex in (("move, RS, ATR%, year", ()), ("+ first-peak level", (lv,)), ("+ distance below high", ("dist",)), ("+ both", (lv, "dist"))):
            r = [matched(X, y, ex) for y in ("new_f", "pb10", "sx20")]
            print(f"  {lab:24s} new high {r[0][0]*100:+5.1f} | 10% pullback first {r[1][0]*100:+5.1f} | 20d return {r[2][0]*100:+5.2f} | matched {r[0][1]}")


if __name__ == "__main__":
    main()
