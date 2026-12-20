"""robustness_cuts.py — ways to cut the history besides "first five years vs last five" (research tool).

Owner (2026-12-20): "I also want to propose if our blind testing methodology and cutting between years
might be kind of flawed or can at least try other cuts, rather than first five years and next five years?"

Every check compares a RULE (a subset of trades) with its BASE (the trades the rule is chosen from), on
the same entry, stop and exit, in R per trade. All functions are PURE: they take a trade frame with
columns `r` (R per trade), `date`, `year`, `sym` and a boolean mask `m` (the rule) on it.

The cuts, and what each one is for:
- halves:       2018-21 vs 2022-26 (the repo's existing check; one split, so one lucky stretch can sit
                on either side).
- odd_even:     odd calendar years vs even ones. Interleaves the years, so a single regime (2020, 2025)
                can't be "the first half".
- loyo:         leave one year out: the rule's edge over the base with each year removed in turn; the
                worst of these says how much one year carries.
- year_wins:    in how many years (with >= MIN_YEAR_N rule trades) the rule beat the base.
- blocks:       6-month blocks: the share of blocks (>= MIN_BLOCK_N rule trades) where the rule beat
                the base. Finer than years, still in order.
- bootstrap:    resample calendar MONTHS with replacement (trades in a month move together, so months,
                not trades, are the unit); the share of resamples where the rule's R/trade beats the
                base's, and the 5th / 50th / 95th percentile of the edge.
- random_halves: split the months at random into two halves many times; the share of splits where
                the rule beats the base in BOTH halves. A generalisation of "halves" that doesn't
                depend on where the cut falls.
- drop_top:     the edge after removing the rule's top 1 / 3 / 5 stocks by R summed from both rule and
                base. A concentration check, not a framing (working agreement rule 7: report where the
                R came from; never trim the tail out of a headline).
None of these is a veto (working agreement § 9). They say how a result depends on when and on whom.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MIN_YEAR_N = 5
MIN_BLOCK_N = 5
N_BOOT = 2000
N_SPLITS = 500
SEED = 11


def _edge(d: pd.DataFrame, m: pd.Series) -> float:
    a, b = d.loc[m, "r"], d["r"]
    return float(a.mean() - b.mean()) if len(a) else np.nan


def halves(d, m):
    h = d["year"] <= 2021
    return {"h1": _edge(d[h], m[h]), "h2": _edge(d[~h], m[~h])}


def odd_even(d, m):
    o = d["year"] % 2 == 1
    return {"odd": _edge(d[o], m[o]), "even": _edge(d[~o], m[~o])}


def loyo(d, m):
    out = {int(y): _edge(d[d["year"] != y], m[d["year"] != y]) for y in sorted(d["year"].unique())}
    return {"worst": min(out.values()), "worst_year_out": min(out, key=out.get), "by_year_out": out}


def year_wins(d, m):
    w = n = 0
    per = {}
    for y, g in d.groupby("year"):
        mm = m.loc[g.index]
        if mm.sum() < MIN_YEAR_N:
            continue
        e = _edge(g, mm); per[int(y)] = round(e, 2); n += 1; w += e > 0
    return {"wins": w, "years": n, "per_year": per}


def blocks(d, m, months: int = 6):
    key = d["date"].dt.year * 12 + (d["date"].dt.month - 1)
    blk = (key - key.min()) // months
    w = n = 0
    for _, g in d.groupby(blk):
        mm = m.loc[g.index]
        if mm.sum() < MIN_BLOCK_N:
            continue
        n += 1; w += _edge(g, mm) > 0
    return {"wins": w, "blocks": n}


def _month_sums(d, m):
    mon = d["date"].dt.to_period("M")
    g = pd.DataFrame({"mon": mon, "r": d["r"], "m": m.astype(bool)})
    all_ = g.groupby("mon")["r"].agg(["sum", "size"])
    sub = g[g["m"]].groupby("mon")["r"].agg(["sum", "size"]).reindex(all_.index, fill_value=0)
    return all_.to_numpy(float), sub.to_numpy(float)


def bootstrap(d, m, n=N_BOOT, seed=SEED):
    A, S = _month_sums(d, m)
    rng = np.random.default_rng(seed)
    k = len(A)
    idx = rng.integers(0, k, size=(n, k))
    a_s, a_n = A[idx, 0].sum(1), A[idx, 1].sum(1)
    s_s, s_n = S[idx, 0].sum(1), S[idx, 1].sum(1)
    ok = s_n > 0
    edge = s_s[ok] / s_n[ok] - a_s[ok] / a_n[ok]
    if not len(edge):
        return {"p_beats": np.nan, "p05": np.nan, "p50": np.nan, "p95": np.nan}
    return {"p_beats": float((edge > 0).mean()), "p05": float(np.percentile(edge, 5)), "p50": float(np.percentile(edge, 50)),
            "p95": float(np.percentile(edge, 95))}


def random_halves(d, m, n=N_SPLITS, seed=SEED):
    A, S = _month_sums(d, m)
    rng = np.random.default_rng(seed)
    k = len(A); both = 0; done = 0
    if S[:, 1].sum() < 2 * MIN_BLOCK_N:
        return {"both_halves": np.nan}
    for _ in range(n):
        pick = rng.random(k) < 0.5
        ok = True
        for side in (pick, ~pick):
            sn = S[side, 1].sum()
            if sn < MIN_BLOCK_N:
                ok = False; break
            if S[side, 0].sum() / sn <= A[side, 0].sum() / A[side, 1].sum():
                ok = False; break
        both += ok; done += 1
    return {"both_halves": both / done}


def drop_top(d, m, ks=(1, 3, 5)):
    g = d[m].groupby("sym")["r"].sum().sort_values(ascending=False)
    out = {}
    for k in ks:
        keep = ~d["sym"].isin(g.index[:k])
        out[f"drop{k}"] = _edge(d[keep], m[keep])
    out["top"] = list(g.index[:5])
    return out


def suite(d: pd.DataFrame, m: pd.Series) -> dict:
    m = m.reindex(d.index).fillna(False).astype(bool)
    if m.sum() == 0:
        raise ValueError("empty rule")
    return {"n": int(m.sum()), "rule_r": float(d.loc[m, "r"].mean()), "base_r": float(d["r"].mean()), "edge": _edge(d, m),
            "halves": halves(d, m), "odd_even": odd_even(d, m), "loyo": loyo(d, m), "year_wins": year_wins(d, m),
            "blocks": blocks(d, m), "bootstrap": bootstrap(d, m), "random_halves": random_halves(d, m), "drop_top": drop_top(d, m)}


def fmt(lab: str, s: dict) -> str:
    h, oe, lo, yw, bl, bs, rh, dt = (s[k] for k in ("halves", "odd_even", "loyo", "year_wins", "blocks", "bootstrap",
                                                     "random_halves", "drop_top"))
    f = lambda x: "  nan" if x != x else f"{x:+.2f}"  # noqa: E731
    return (f"{lab:<44} n {s['n']:>5} rule {s['rule_r']:+.2f} base {s['base_r']:+.2f} edge {f(s['edge'])} | "
            f"halves {f(h['h1'])}/{f(h['h2'])} odd/even {f(oe['odd'])}/{f(oe['even'])} | worst year-out {f(lo['worst'])} "
            f"({lo['worst_year_out']}) | years {yw['wins']}/{yw['years']} | 6m blocks {bl['wins']}/{bl['blocks']} | "
            f"boot P {bs['p_beats']:.2f} [{f(bs['p05'])} {f(bs['p95'])}] | rand halves {f(rh['both_halves'])} | "
            f"drop top 1/3/5 {f(dt['drop1'])}/{f(dt['drop3'])}/{f(dt['drop5'])}")
