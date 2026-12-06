"""What separates the big winners from the losers, inside each entry setup (issue #404).

Bottom-up companion to analyze_r_expectancy.py (per-setup averages) and
search_r_criteria.py (filter rules). For every (setup, exit) and every feature known by
the entry, it answers two questions:

1. Profile: what do the big winners (R >= BIG_WIN_R) look like next to the losers
   (R <= 0)? Reported as the winners' median percentile of the feature (50 = same as
   all fills; 70 = big winners sit high on this feature).
2. Buckets: split the fills into quintiles of the feature (or its categories) and
   report, per bucket, mean R, mean R without the bucket's 3 biggest trades, and the
   big-winner rate. `stable` = the best bucket beats the worst bucket in both
   chronological halves of the dates.

Features: the trades file's own columns (pick-day price facts) plus, when available,
app features joined by r_features.join_app_features() (picks columns, group metrics,
buckets, Focus score, Morning status).

Usage: python3 scripts/analyze_r_winners.py [--setups pdh,uar5_ema21] [--exits engine,ariel]
Writes exports/r_expectancy/r_winners_{profile,buckets}.csv and prints the top features.
Research only.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_r_expectancy import CACHE_DIR, TRADES_CSV  # noqa: E402

# BIG_WIN_R — a "big winner" is a trade that returned at least this many R (real, uncapped).
BIG_WIN_R = 3.0
N_BUCKETS = 5
MIN_BUCKET = 25          # fills per bucket below which a bucket is not reported
# Columns that are outcomes or identifiers, never features (no look-ahead).
NOT_FEATURES = {"date", "ticker", "entry_date", "setup", "exit", "fill", "stop", "ambiguous", "r", "mfe",
                "hold", "reason", "open", "r_raw", "atr_ret", "tiny", "rcap", "buckets", "has_30m", "has_5m",
                "fill_time", "big"}


def feature_columns(t: pd.DataFrame) -> tuple[list[str], list[str]]:
    num, cat = [], []
    for c in t.columns:
        if c in NOT_FEATURES:
            continue
        s = t[c]
        if s.dtype == bool or s.dropna().nunique() <= 2:
            cat.append(c)
        elif pd.api.types.is_numeric_dtype(s):
            num.append(c)
        elif s.dropna().nunique() <= 12:
            cat.append(c)
    return num, cat


def _bucket_stats(g: pd.DataFrame) -> dict:
    r = g["r"].to_numpy()
    top = np.sort(r)[:-3] if len(r) > 3 else r[:0]
    return {"n": len(g), "dates": g["date"].nunique(), "mean_r": float(r.mean()),
            "ex_top3": float(top.mean()) if len(top) else np.nan,
            "big_rate": float((r >= BIG_WIN_R).mean()), "win": float((r > 0).mean())}


def _spearman(a, b) -> float:
    a, b = pd.Series(a).rank(), pd.Series(b).rank()
    return float(a.corr(b)) if a.std() > 0 and b.std() > 0 else np.nan


def analyze_group(g: pd.DataFrame, num: list[str], cat: list[str], rng=None):
    """Profile + bucket table + per-feature summary for one (setup, exit).

    Numeric features: quintiles; `q_spread` = mean R of the top quintile minus the bottom;
    `rho_h1`/`rho_h2` = rank correlation of quintile order with mean R in each half of the
    dates; `steady` = same sign in both halves and |rho| >= 0.7 in both (R climbs or falls
    across the quintiles, not a lucky middle bucket). Categorical: each level vs the rest.
    `rng` shuffles R within each date first (the noise run)."""
    g = g[np.isfinite(g["r"])].reset_index(drop=True)
    if rng is not None:
        r = g["r"].to_numpy().copy()
        for _, ix in g.groupby("date").indices.items():
            r[ix] = r[rng.permutation(ix)]
        g = g.assign(r=r)
    dates = np.array(sorted(g["date"].unique()))
    late = (g["date"] >= dates[len(dates) // 2]).to_numpy()
    big, lose = g["r"] >= BIG_WIN_R, g["r"] <= 0
    prof, buck, summ = [], [], []
    for f in num + cat:
        x = g[f]
        if x.notna().sum() < 2 * MIN_BUCKET:
            continue
        if f in num:
            pct = x.rank(pct=True) * 100
            prof.append({"feature": f, "big_pctile": pct[big].median(), "loser_pctile": pct[lose].median(),
                         "big_median": x[big].median(), "loser_median": x[lose].median(), "n_big": int(big.sum())})
            try:
                q = pd.qcut(x, N_BUCKETS, labels=False, duplicates="drop")
            except ValueError:
                continue
            if q.nunique() < 3:
                continue
            rows = []
            for k in sorted(q.dropna().unique()):
                m = (q == k).to_numpy()
                gi = g[m]
                st = _bucket_stats(gi)
                st.update({"feature": f, "bucket": f"Q{int(k) + 1} [{x[m].min():.3g}, {x[m].max():.3g}]",
                           "h1": g.loc[m & ~late, "r"].mean(), "h2": g.loc[m & late, "r"].mean()})
                rows.append(st)
            ks = np.arange(len(rows))
            rho1 = _spearman(ks, [z["h1"] for z in rows])
            rho2 = _spearman(ks, [z["h2"] for z in rows])
            spread = rows[-1]["mean_r"] - rows[0]["mean_r"]
            steady = bool(np.sign(rho1) == np.sign(rho2) and min(abs(rho1), abs(rho2)) >= 0.7
                          and np.sign(spread) == np.sign(rho1))
            summ.append({"feature": f, "kind": "num", "q_spread": spread, "rho_h1": rho1, "rho_h2": rho2,
                         "steady": steady, "best": rows[-1]["bucket"] if spread > 0 else rows[0]["bucket"],
                         "best_r": max(rows[-1]["mean_r"], rows[0]["mean_r"]),
                         "best_ex_top3": rows[-1]["ex_top3"] if spread > 0 else rows[0]["ex_top3"],
                         "best_big_rate": rows[-1]["big_rate"] if spread > 0 else rows[0]["big_rate"],
                         "best_n": rows[-1]["n"] if spread > 0 else rows[0]["n"]})
            buck.extend(rows)
        else:
            labels = x.astype(str)
            for lv in labels.unique():
                m = (labels == lv).to_numpy()
                if lv == "nan" or m.sum() < MIN_BUCKET or (~m).sum() < MIN_BUCKET:
                    continue
                st = _bucket_stats(g[m])
                rest = g.loc[~m, "r"]
                d1 = g.loc[m & ~late, "r"].mean() - g.loc[~m & ~late, "r"].mean()
                d2 = g.loc[m & late, "r"].mean() - g.loc[~m & late, "r"].mean()
                st.update({"feature": f, "bucket": lv, "h1": d1, "h2": d2})
                buck.append(st)
                summ.append({"feature": f"{f}={lv}", "kind": "cat", "q_spread": st["mean_r"] - rest.mean(),
                             "rho_h1": d1, "rho_h2": d2, "steady": bool(np.sign(d1) == np.sign(d2)),
                             "best": lv, "best_r": st["mean_r"], "best_ex_top3": st["ex_top3"],
                             "best_big_rate": st["big_rate"], "best_n": st["n"]})
    return pd.DataFrame(prof), pd.DataFrame(buck), pd.DataFrame(summ)


def run(t: pd.DataFrame, setups=None, exits=None, noise_seed: int | None = 0):
    """(profile, buckets, summary). summary carries `noise`: the 95th percentile of |q_spread|
    over all numeric features in 5 runs with R shuffled within dates — a feature whose spread
    doesn't clear it is indistinguishable from luck for that (setup, exit)."""
    num, cat = feature_columns(t)
    out = {"p": [], "b": [], "s": []}
    for (setup, ex), g in t.groupby(["setup", "exit"]):
        if (setups and setup not in setups) or (exits and ex not in exits):
            continue
        p, b, s = analyze_group(g, num, cat)
        if noise_seed is not None and len(s):
            sh = []
            for seed in range(noise_seed, noise_seed + 5):
                _, _, ns = analyze_group(g, num, cat, rng=np.random.default_rng(seed))
                sh.extend(ns.loc[ns["kind"] == "num", "q_spread"].abs().tolist())
            s["noise"] = float(np.percentile(sh, 95)) if sh else np.nan
        for k, df in (("p", p), ("b", b), ("s", s)):
            if len(df):
                df.insert(0, "exit", ex)
                df.insert(0, "setup", setup)
            out[k].append(df)
    return tuple(pd.concat(out[k], ignore_index=True) if out[k] else pd.DataFrame() for k in "pbs")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--setups", default="")
    ap.add_argument("--exits", default="engine,ariel")
    ap.add_argument("--since", default="2026-09-11", help="entry dates on/after (30m/5m window)")
    ap.add_argument("--no-app", action="store_true", help="skip joining app features")
    ap.add_argument("--top", type=int, default=30)
    args = ap.parse_args()
    t = pd.read_csv(TRADES_CSV, dtype={"fill_time": str})
    t = t[(t["entry_date"] >= args.since) & ~t["setup"].str.endswith("_worst")]
    if not args.no_app:
        from r_features import join_app_features
        t = join_app_features(t)
    setups = set(args.setups.split(",")) if args.setups else None
    exits = set(args.exits.split(",")) if args.exits else None
    prof, buck, summ = run(t, setups, exits)
    prof.to_csv(CACHE_DIR / "r_winners_profile.csv", index=False)
    buck.to_csv(CACHE_DIR / "r_winners_buckets.csv", index=False)
    summ.to_csv(CACHE_DIR / "r_winners_summary.csv", index=False)
    pd.set_option("display.width", 250)
    num = summ[(summ["kind"] == "num") & summ["steady"] & (summ["q_spread"].abs() > summ["noise"])]
    print("Numeric features where R moves steadily across quintiles (both halves), above the noise line:")
    print(num.sort_values("q_spread", key=abs, ascending=False).head(args.top)[
        ["setup", "exit", "feature", "q_spread", "noise", "rho_h1", "rho_h2", "best", "best_n", "best_r",
         "best_ex_top3", "best_big_rate"]].round(2).to_string(index=False))
    cat = summ[(summ["kind"] == "cat") & summ["steady"] & (summ["best_n"] >= 50)]
    print("\nCategories vs the rest (same sign both halves, n >= 50):")
    print(cat.sort_values("q_spread", key=abs, ascending=False).head(args.top)[
        ["setup", "exit", "feature", "q_spread", "rho_h1", "rho_h2", "best_n", "best_r", "best_ex_top3",
         "best_big_rate"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
