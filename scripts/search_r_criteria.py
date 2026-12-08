"""Criteria search over the R-expectancy trades (issue #404, R-EXP-SEARCH).

Reads the trades file analyze_r_expectancy.py writes (exports/r_expectancy/r_trades.csv)
and scores every single filter and every pair of filters, per (setup, exit), on the
owner's question: which picky subsets of picks make money per trade?

Filters are thresholds on facts known at the pick-day close (plus the entry-session open
gap and, for intraday setups, the fill time). Numeric thresholds are the quintile cuts of
that feature over all eligible picks, fixed before scoring.

Guard against finding noise: dates are split in half chronologically and every rule is
scored in each half separately on real (uncapped) R. Rules are ranked by their WORSE half
(`floor`), so a rule only ranks high if it made money in both halves (one monster winner
lands in one half only, so it can't lift the floor by itself); `tail_n` / `tail_dates` show
how many 10R+ trades a rule caught and on how many dates. `noise_floor` is the
best floor the same search reaches after the outcomes are shuffled against the filters:
with tens of thousands of rules tried, some look good by chance, and a rule that does not
clear that line is indistinguishable from luck. Per-date averaging (each date counts
once) as in the main study. R is real, uncapped R after slippage (SLIPPAGE_ATR). No trades are
removed or capped (owner, 2026-12-06: the long tail is the point).

Usage: python3 scripts/search_r_criteria.py [--top 25] [--min-trades 60] [--min-dates 15]
Research only. Results: knowledge/r-expectancy-2026-12.md.
"""
from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_r_expectancy import CACHE_DIR, TRADES_CSV, focus_members, tape_labels  # noqa: E402

# Numeric features scored with quintile thresholds (x <= cut and x >= cut).
NUM_FEATURES = ["rsi3", "ext21", "ext20", "ext50", "clv", "range_atr", "ret5_atr", "ret20_pct",
                "relvol", "sma50_slope", "atrp", "gap_atr", "risk_atr", "streak", "fill_min"]
QUANTILES = [0.2, 0.4, 0.6, 0.8]
# App features (r_features.join_app_features) added with --app.
APP_NUM_FEATURES = ["app_focus_score", "app_focus_rank", "app_m_atr_from_lod", "app_m_change",
                    "app_grp_momentum_score", "app_grp_regime_short_long", "app_grp_rs_score",
                    "app_ind_rs_month", "app_ind_rank_month_delta_5d", "app_Inst Own", "app_Perf Month",
                    "app_SMA20", "app_SMA50", "app_Rel Volume", "app_ma_bunch_atr", "app_vol_w_over_m",
                    "app_atr_pct", "app_days_to_earnings", "app_52W High", "app_dollar_vol_m", "app_EPS Q/Q",
                    "app_Sales Q/Q", "burst3_atr"]
APP_BOOL_FEATURES = ["app_ariel_any", "app_stage2", "app_b_emerging", "app_b_accel", "app_b_rs_new_high",
                     "app_in_focus100", "three_up"]
# Boolean features scored as true / false.
BOOL_FEATURES = ["red_prior", "tight", "focus", "trend_tape", "b_rotation", "b_leaders",
                 "b_all_green", "multi_bucket"]
# MIN_TRADES / MIN_DATES — smallest subset a rule may select to be ranked. Picky is fine;
# below this a rule's number is a handful of trades.
MIN_TRADES, MIN_DATES = 60, 15
BIG_WIN_R = 3.0   # a "big winner" for the big_win share column (and analyze_r_winners.py)
# TAIL_R — a "tail" trade (the 10R+ kind the owner hunts). `tail_n` counts them under a rule and
# `tail_dates` counts distinct pick dates with at least one: a rule whose tail comes from many
# dates is repeatable; one whose tail is 1-2 dates was luck.
TAIL_R = 10.0
# NOISE_SHUFFLES / NOISE_PCTILE — the noise line is the NOISE_PCTILE percentile, over
# NOISE_SHUFFLES shuffled runs, of the best rule floor each run reaches. A single shuffle (the
# pre-2026-12-07 default) gives one draw of a noisy maximum, so "beats noise" could be luck
# either way. Runtime scales linearly with NOISE_SHUFFLES; lower it with --noise-runs for a
# quick look. Same idea as analyze_r_winners.py (5 seeds, 95th percentile).
NOISE_SHUFFLES = 20
NOISE_PCTILE = 95


def add_flags(t: pd.DataFrame, tape: dict, focus: set | None) -> pd.DataFrame:
    t = t.copy()
    t["focus"] = [k in focus for k in zip(t["date"], t["ticker"])] if focus else False
    t["trend_tape"] = t["date"].map(tape) == "trend"
    b = t["buckets"].astype(str)
    for name in ("rotation", "leaders", "all_green"):
        t[f"b_{name}"] = b.str.contains(name)
    t["multi_bucket"] = b.str.contains(r"\|")
    ft = t["fill_time"].fillna("").astype(str)
    t["fill_min"] = [int(x[:2]) * 60 + int(x[3:5]) - 570 if len(x) == 5 else np.nan for x in ft]
    return t


def conditions(t: pd.DataFrame, cuts: dict) -> list[tuple[str, str, np.ndarray]]:
    """[(feature, label, mask)] for every threshold/boolean condition."""
    out = []
    for f in NUM_FEATURES:
        if f not in t or t[f].notna().sum() == 0:
            continue
        x = t[f].to_numpy(dtype=float)
        for q, c in cuts.get(f, {}).items():
            out.append((f, f"{f}<={c:.3g}", x <= c))
            out.append((f, f"{f}>={c:.3g}", x >= c))
    for f in BOOL_FEATURES:
        if f in t:
            x = t[f].fillna(False).to_numpy(dtype=bool)
            out.append((f, f, x))
            out.append((f, f"not {f}", ~x))
    return out


def score(mask, r, atr, dcode, half, n_dates):
    """Per-date-averaged stats for one mask (numpy only, it runs ~10^5 times).
    Real, uncapped R throughout: long winners are the point."""
    n = int(mask.sum())
    if n == 0:
        return None
    idx = np.flatnonzero(mask)
    d = dcode[idx]
    cnt = np.bincount(d, minlength=n_dates)
    have = cnt > 0

    def dated(v):
        s = np.bincount(d, weights=v[idx], minlength=n_dates)
        return s[have] / cnt[have]

    per = dated(r)
    h = half[have]
    rr = r[idx]
    out = {"n": n, "dates": int(have.sum()), "exp": per.mean(), "atr": dated(atr).mean(),
           "days_pos": (per > 0).mean(),
           "h1": per[~h].mean() if (~h).any() else np.nan, "h2": per[h].mean() if h.any() else np.nan,
           "win": float((rr > 0).mean()), "big_win": float((rr >= BIG_WIN_R).mean()),
           "tail_n": int((rr >= TAIL_R).sum()), "tail_dates": int(np.unique(d[rr >= TAIL_R]).size)}
    out["floor"] = np.nanmin([out["h1"], out["h2"]]) if (~h).any() and h.any() else np.nan
    return out


def search(t: pd.DataFrame, cuts: dict, min_trades=MIN_TRADES, min_dates=MIN_DATES,
           shuffle_seed: int | None = None) -> pd.DataFrame:
    """Score every rule per (setup, exit). `shuffle_seed` scrambles outcomes against the
    filters (within each date, so the date mix is kept): the best rule found then is what
    pure chance reaches with this many rules tried — the noise line."""
    rng = np.random.default_rng(shuffle_seed) if shuffle_seed is not None else None
    rows = []
    for (setup, ex), g in t.groupby(["setup", "exit"]):
        g = g.reset_index(drop=True)
        r = g["r"].to_numpy(dtype=float)
        ok = np.isfinite(r)
        g, r = g[ok].reset_index(drop=True), r[ok]
        if rng is not None and len(g):
            idx = np.arange(len(g))
            for _, gi in g.groupby("date").indices.items():
                idx[gi] = rng.permutation(gi)
            g = g.assign(r=g["r"].to_numpy()[idx], atr_ret=g["atr_ret"].to_numpy()[idx])
            r = g["r"].to_numpy(dtype=float)
        if len(g) < min_trades:
            continue
        atr = g["atr_ret"].to_numpy(dtype=float)
        dates = np.array(sorted(g["date"].unique()))
        dcode = np.searchsorted(dates, g["date"].to_numpy())
        half = np.arange(len(dates)) >= len(dates) // 2
        base = score(np.ones(len(g), bool), r, atr, dcode, half, len(dates))
        rows.append({"setup": setup, "exit": ex, "rule": "(all)", **base})
        conds = conditions(g, cuts)
        singles = []
        for f, lab, m in conds:
            s = score(m, r, atr, dcode, half, len(dates))
            if s and s["n"] >= min_trades and s["dates"] >= min_dates:
                rows.append({"setup": setup, "exit": ex, "rule": lab, **s})
                singles.append((f, lab, m))
        for (f1, l1, m1), (f2, l2, m2) in itertools.combinations(singles, 2):
            if f1 == f2:
                continue
            m = m1 & m2
            if m.sum() < min_trades:
                continue
            s = score(m, r, atr, dcode, half, len(dates))
            if s["dates"] >= min_dates:
                rows.append({"setup": setup, "exit": ex, "rule": f"{l1} & {l2}", **s})
    return pd.DataFrame(rows)


def noise_line(t: pd.DataFrame, cuts: dict, min_trades=MIN_TRADES, min_dates=MIN_DATES,
               runs: int = NOISE_SHUFFLES, pctile: float = NOISE_PCTILE) -> pd.Series:
    """noise_floor per (setup, exit): the `pctile` percentile, over `runs` shuffles (seeds
    0..runs-1), of the best rule floor a shuffled search reaches."""
    best = []
    for seed in range(runs):
        n = search(t, cuts, min_trades, min_dates, shuffle_seed=seed)
        if len(n):
            n = n[n["rule"] != "(all)"]
            best.append(n.groupby(["setup", "exit"])["floor"].max())
    if not best:
        return pd.Series(dtype=float, name="noise_floor")
    runs_df = pd.concat(best, axis=1)
    return runs_df.apply(lambda r: np.nanpercentile(r.to_numpy(dtype=float), pctile)
                         if r.notna().any() else np.nan, axis=1).rename("noise_floor")


def feature_cuts(t: pd.DataFrame) -> dict:
    """Quintile cuts per numeric feature over one row per (date, ticker) pick (and per fill
    for fill_min), fixed before any scoring."""
    picks = t.drop_duplicates(["date", "ticker"])
    cuts = {}
    for f in NUM_FEATURES:
        src = t if f in ("fill_min", "risk_atr") else picks
        if f in src and src[f].notna().sum():
            cuts[f] = {q: float(src[f].quantile(q)) for q in QUANTILES}
    return cuts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--min-trades", type=int, default=MIN_TRADES)
    ap.add_argument("--min-dates", type=int, default=MIN_DATES)
    ap.add_argument("--out", default=str(CACHE_DIR / "r_search.csv"))
    ap.add_argument("--setups", default="", help="comma list to restrict setups (default all)")
    ap.add_argument("--exits", default="", help="comma list to restrict exits (default all)")
    ap.add_argument("--noise-runs", type=int, default=NOISE_SHUFFLES,
                    help=f"shuffled runs behind the noise line (default {NOISE_SHUFFLES})")
    ap.add_argument("--app", action="store_true", help="also score app features (r_features.py)")
    args = ap.parse_args()
    t = pd.read_csv(TRADES_CSV, dtype={"fill_time": str})
    if args.setups:
        t = t[t["setup"].isin(args.setups.split(","))]
    if args.exits:
        t = t[t["exit"].isin(args.exits.split(","))]
    if args.app:
        from r_features import join_app_features
        t = join_app_features(t)
        t["app_ariel_any"] = t["app_ariel_tier"] >= 1
        t["app_stage2"] = t["app_stage2"] == 1
        for c in ("app_b_emerging", "app_b_accel", "app_b_rs_new_high", "app_in_focus100"):
            t[c] = t[c].fillna(False).astype(bool)
        NUM_FEATURES.extend(APP_NUM_FEATURES)
        BOOL_FEATURES.extend(APP_BOOL_FEATURES)
    t = add_flags(t, tape_labels(), focus_members(t["date"].unique()))
    cuts = feature_cuts(t)
    noise = noise_line(t, cuts, args.min_trades, args.min_dates, runs=args.noise_runs)
    res = search(t, cuts, args.min_trades, args.min_dates)
    res = res.join(noise, on=["setup", "exit"])
    res.to_csv(args.out, index=False)
    print(f"rules scored: {len(res)}  -> {args.out}")
    pd.set_option("display.width", 250)
    cols = ["setup", "exit", "rule", "n", "dates", "exp", "atr", "h1", "h2", "floor",
            "noise_floor", "days_pos", "win", "big_win", "tail_n", "tail_dates"]
    print("\nBaselines (all trades):")
    print(res[res["rule"] == "(all)"][cols].sort_values("exp", ascending=False).round(2).to_string(index=False))
    print(f"\nTop {args.top} rules by the worse half (both halves must earn):")
    print(res[res["rule"] != "(all)"].sort_values("floor", ascending=False).head(args.top)[cols].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
