"""analyze_rested_leg_features.py — what separates winners from losers inside the rested-leg label.

Research only (STOCKBEE-RESTED-LEG, 2026-12-20). Study doc: knowledge/rested-leg-features-2026-12.md.

Owner ask (2026-12-20): "bifurcate between winners and losers and look for features that separate
winners from losers ... a huge matrix or a bevy of different features that we can tune on ... within
this already pretty good set of labeled data ... see if we can make it even better ... hill climb ...
use relative strength, how the overall market is doing, how its group / themes / industries are
doing, moving averages, tightness to moving averages, tightness in ATR ... don't waste data pulls."

The label (analyze_momentum_rank_triage.py § Tuned, STOCKBEE-TRIAGE): at the prior close p, the stock
is in the ledger gate and has a big leg (40-day high >= 1.9x 40-day low), has rested (>= 3 sessions
since the 10-day high) and no event gap (no single day >= 60% of the 40-day log move). Here the label
is taken over EVERY gated name (any RS rank) so there are enough trades to mine; the RS rank is one of
the features, and "Top 20 RS" is checked as a cut like any other.

Trades: the setup ledger's entry and exit, unchanged: any U&R (prior low / EMA9 / EMA10 / EMA21 /
SMA50, buy the close, stop the day's low), EMA9 and EMA21 rising, stop <= 1 ATR, exit on a close under
the 50SMA (r_s50; the 21EMA exit r_e21 is kept too), 0.02 ATR slippage a side, one trade per (stock,
day), re-entries are trades (working agreement rule 6). Every feature is read at p = j - 1.

Features (one column each, ~70): the stock (RS, RS rank and its 20-day change, returns, the leg's size
and length, rest, depth, tightness in ATR, range, volume dry-up, ATR %, ADR, distance to EMA9/21/SMA50/
SMA200 in ATR and %, MA slopes, 52-week high distance, template count, $ volume, price, C/SMA40/120 and
ranks), its industry (median-member basket returns 1w/1m/3m and their rank among industries, share of
members above the 50SMA, the Picks v6 proxy selection), its best theme (same reads), the market (SPY /
QQQ vs EMA21 / SMA50 / SMA200, stage 2, the owner's market states, universe breadth above the 50SMA and
the 200SMA, SPY 1-month return) and the trade (setup type, stop in ATR and %). Added 2026-12-20 from the second handoff (Gemini's addendum,
its Part 2 candidates): close location value (CLV, and its 5-day mean), range contraction ATR5/ATR20, its
volume dry-up mean V[t-4..t] / mean V[t-19..t-5], up-day / down-day volume over 20 sessions, relative
volume, ATR-scaled momentum (C - SMA_n) / ATR for n = 10/20/40/120, median 20-day $ volume, the open gap,
and percentile versions of the volume and tightness reads inside the day's top-100-by-RS cohort. r_open is
the same trade bought at the next session's open instead of the trigger day's close.

Method (owner question pattern 17; working agreement § 9 and § 13):
  a. winners (>= 10R) vs stop-outs, median of every feature;
  b. every feature in quintiles with EV notes, sorted by the spread between the best and worst fifth;
  c. greedy hill climb: add the one threshold (feature >= or <= a decile edge) that most raises R/trade,
     keeping n >= MIN_N and both halves positive; up to CLIMB_STEPS steps; reported step by step;
  d. leave-one-out on the climbed rule, by year, by market, stop >= 0.1 ATR, one position per stock;
  e. walk-forward check: for each test year Y (2021-2026) climb on the years before Y only and score Y.
     A check, not a veto (agreement § 9): it says how much of the climb is fitting.

Rerun (bars from the cache analyze_momentum_rank.py builds; nothing is fetched):
    python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg
    # ~3 min build + ~4 min trades on 4 cores -> OUT/rl_trades.pkl; tables -> stdout (saved as rl_out.txt)
    python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg --trades-in knowledge/rested_leg/rl_trades.pkl
Check figure: the "label & RS rank <= 20" row must match analyze_momentum_rank_triage.py's
"big leg & rested, no event gap" (rs20) row up to the label's universe: n 522, +3.27R.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank as amr  # noqa: E402
import analyze_momentum_rank_triage as tri  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
from analyze_radar_stages import SLIPPAGE_ATR, exit_trade, next_below  # noqa: E402
from analyze_radar_tails import ohlc_from_chart  # noqa: E402
from price_history import yahoo_symbol  # noqa: E402
from theme_radar import fetch_one, load_baskets  # noqa: E402

LEG_MIN, REST_MIN, GAP_MAX = 1.9, 3, 0.6     # the label (STOCKBEE-TRIAGE row 111)
WIN_R = 10.0                                  # "winner" for the medians table (owner's 10R+ convention)
MIN_N = 200                                   # hill climb: keep at least this many trades
CLIMB_STEPS = 4
QS = np.arange(0.1, 1.0, 0.1)                 # candidate thresholds: deciles of each feature
WF_YEARS = range(2021, 2027)

G: dict = {}


def _pct_rank(X: pd.DataFrame) -> pd.DataFrame:
    return X.rank(axis=1, pct=True)


def group_reads(C: pd.DataFrame, s50: pd.DataFrame, mem: dict[str, list[str]], prefix: str):
    """PURE-ish. Per stock and session, its group's basket returns (and their rank among groups) and
    the share of its members above the 50SMA. A stock in several groups takes the group with the best
    1-month return that session (themes); industries are one each."""
    R = aps.basket_returns(C, mem)
    above = (C > s50).astype(float).where(C.notna() & s50.notna())
    br = pd.DataFrame({g: above[c].mean(axis=1) for g, c in mem.items()})
    reads = {"ret_w": R["w"], "ret_m": R["m"], "ret_q": R["q"], "rk_m": _pct_rank(R["m"]), "rk_q": _pct_rank(R["q"]), "breadth50": br}
    groups_of: dict[str, list[str]] = {}
    for g, cs in mem.items():
        for s in cs:
            groups_of.setdefault(s, []).append(g)
    out = {f"{prefix}_{k}": pd.DataFrame(np.nan, index=C.index, columns=C.columns) for k in reads}
    out[f"{prefix}_n"] = pd.DataFrame(0.0, index=C.index, columns=C.columns)
    for s, gs in groups_of.items():
        if s not in C.columns:
            continue
        best = R["m"][gs].fillna(-np.inf).idxmax(axis=1) if len(gs) > 1 else pd.Series(gs[0], index=C.index)
        for k, X in reads.items():
            if len(gs) == 1:
                out[f"{prefix}_{k}"][s] = X[gs[0]]
            else:
                vals = X[gs].to_numpy()
                pos = {g: i for i, g in enumerate(gs)}
                ix = best.map(pos).fillna(0).astype(int).to_numpy()
                out[f"{prefix}_{k}"][s] = vals[np.arange(len(vals)), ix]
        out[f"{prefix}_n"][s] = float(len(gs))
    return out, R


def build(cache: Path) -> None:
    tri.build(cache)
    g, a = tri.G, amr.G
    F, C, A = g["F"], g["C"], g["A"]
    H, L, V = F["high"], F["low"], F["volume"]
    Fe = g["Fe"]
    s50, s200 = C.rolling(50, min_periods=50).mean(), C.rolling(200, min_periods=200).mean()
    e9, e21 = a["E9"], a["E21"]
    gate = g["gate"]
    label = (gate & (Fe["leg40"] >= LEG_MIN) & (Fe["since_hi10"] >= REST_MIN) & ~(Fe["spike40"] >= GAP_MAX)).fillna(False).astype(bool)
    with np.errstate(invalid="ignore", divide="ignore"):
        X = {
            "rs": a["rs"], "rank_rs": a["rank_rs"], "rs_chg20": a["rs"] - a["rs"].shift(20),
            "ret_m": C / C.shift(21) - 1, "ret_q": C / C.shift(63) - 1, "ret_h": C / C.shift(126) - 1,
            "atr_pct": A / C * 100, "adr": a["adr"], "dv": a["dv"], "price": C, "h52": a["h52"], "tt": a["met"].astype(float),
            "ext9_atr": (C - e9) / A, "ext21_atr": (C - e21) / A, "ext50_atr": (C - s50) / A, "ext200_pct": (C / s200 - 1) * 100,
            "ext21_pct": (C / e21 - 1) * 100, "ext50_pct": (C / s50 - 1) * 100,
            "slope21": e21 / e21.shift(5) - 1, "slope50": s50 / s50.shift(10) - 1, "s50_over_s200": s50 / s200 - 1,
            "ma20": a["MA"][20], "ma40": a["MA"][40], "ma120": a["MA"][120], "rank40": a["rank_sb"][40], "rank120": a["rank_sb"][120],
            "tight3": (H.rolling(3).max() - L.rolling(3).min()) / A, "tight10": (H.rolling(10).max() - L.rolling(10).min()) / A,
            "vol_dry3": V.rolling(3).mean() / V.rolling(50).mean(), "vol_trend": V.rolling(10).mean() / V.rolling(50).mean(),
        }
    for k in tri.FEATURES:
        X[k] = Fe[k]
    # Gemini addendum (2026-12-20), Part 2 candidates, each as the addendum defines it
    O = F["open"]
    with np.errstate(invalid="ignore", divide="ignore"):
        rng = (H - L).where(H > L)
        X["clv"] = ((C - L) - (H - C)) / rng                                   # close location value, -1..+1
        X["clv5"] = X["clv"].rolling(5, min_periods=3).mean()
        tr = pd.concat([H - L, (H - C.shift(1)).abs(), (L - C.shift(1)).abs()]).groupby(level=0).max().reindex(C.index)
        X["contr5_20"] = tr.rolling(5).mean() / tr.rolling(20).mean()          # range contraction ratio
        X["vdu_add"] = V.rolling(5).mean() / V.shift(5).rolling(15).mean()     # mean V[t-4..t] / mean V[t-19..t-5]
        up_v = V.where(C > C.shift(1), 0.0).rolling(20).sum()
        dn_v = V.where(C < C.shift(1), 0.0).rolling(20).sum()
        X["updn_vol20"] = up_v / dn_v.where(dn_v > 0)                          # up-day / down-day volume, 20 sessions
        X["rvol"] = V / V.rolling(20).mean()                                   # relative volume on the bar
        for n in (10, 20, 40, 120):
            X[f"vnm{n}"] = (C - C.rolling(n).mean()) / A                       # ATR-scaled momentum
        X["mdv20"] = (C * V).rolling(20).median() / 1e6
        X["gap_open"] = O / C.shift(1) - 1
    # the addendum's "cross-sectional percentile within the top-100 momentum cohort" versions
    cohort = aps.top_n_per_row(a["rs"], a["pre"], 100).fillna(False)
    for k in ("vol_dry3", "vdu_add", "contr5_20", "clv", "vol_dry", "tight5"):
        X[f"pct_{k}"] = X[k].where(cohort).rank(axis=1, pct=True)
    # industry and theme reads (RESTED_LEAN: skip on small hosts; trades unchanged, features unused by rested_numbers)
    if os.environ.get("RESTED_LEAN") == "1":
        X = {k: X[k] for k in ("rank_rs", "vdu_add", "leg40", "since_hi10", "spike40") if k in X}
        mk = {}
        for s in ("SPY", "QQQ"):
            c = ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=cache) or {})["close"].reindex(C.index).ffill()
            mk[f"{s.lower()}_s200"] = (c > c.rolling(200).mean()).astype(float)
        G.update(F=F, C=C, A=A, X=X, MK=mk, label=label, lab=label.to_numpy(), cols=list(C.columns),
                 E9=e9, E10=a["E10"], E21=e21, S50=s50, rs20=g["Lf"]["rs20"])
        return
    mem_ind: dict[str, list[str]] = {}
    for s, gname in a["mem_of"].items():
        mem_ind.setdefault(gname, []).append(s)
    ind, _ = group_reads(C, s50, mem_ind, "ind")
    X.update(ind)
    sel = aps.proxy_selection(aps.basket_returns(C, mem_ind))
    X["ind_selected"] = pd.DataFrame({s: sel[gname] if gname in sel.columns else False for s, gname in a["mem_of"].items()},
                                     index=C.index).reindex(columns=C.columns).astype(float)
    th = load_baskets().get("theme", {})
    mem_th = {t_: [c for c in dict.fromkeys(yahoo_symbol(x) for x in v) if c in C.columns] for t_, v in th.items()}
    mem_th = {t_: c for t_, c in mem_th.items() if len(c) >= aps.MIN_GROUP_NAMES}
    thr, _ = group_reads(C, s50, mem_th, "theme")
    X.update(thr)
    # market
    mk = {}
    for s in ("SPY", "QQQ"):
        c = ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=cache) or {})["close"].reindex(C.index).ffill()
        ce21, c50, c200 = c.ewm(span=21, adjust=False).mean(), c.rolling(50).mean(), c.rolling(200).mean()
        mk[f"{s.lower()}_e21"] = (c > ce21).astype(float); mk[f"{s.lower()}_s50"] = (c > c50).astype(float)
        mk[f"{s.lower()}_s200"] = (c > c200).astype(float)
        mk[f"{s.lower()}_stage2"] = ((c > c200) & (c200 > c200.shift(20))).astype(float)
        mk[f"{s.lower()}_ret_m"] = c / c.shift(21) - 1
        mk[f"{s.lower()}_ext50_pct"] = (c / c50 - 1) * 100
    ab50 = (C > s50).astype(float).where(C.notna() & s50.notna()).mean(axis=1)
    ab200 = (C > s200).astype(float).where(C.notna() & s200.notna()).mean(axis=1)
    mk["breadth50"], mk["breadth200"] = ab50, ab200
    mk["breadth50_chg10"] = ab50 - ab50.shift(10)
    for k, v in a["mkt"].items():
        mk[f"mkt_{k}"] = pd.Series(v.astype(float), index=C.index)
    G.update(F=F, C=C, A=A, X=X, MK=mk, label=label, lab=label.to_numpy(), cols=list(C.columns),
             E9=e9, E10=a["E10"], E21=e21, S50=s50, rs20=g["Lf"]["rs20"])


def work(sym: str) -> list[dict]:
    F, A, cols = G["F"], G["A"], G["cols"]
    ci = cols.index(sym)
    lab = G["lab"][:, ci]
    if not lab.any():
        return []
    o, h, l, c = (F[x][sym].to_numpy() for x in ("open", "high", "low", "close"))
    a = A[sym].to_numpy()
    e9, e10, e21, s50 = (G[k][sym].to_numpy() for k in ("E9", "E10", "E21", "S50"))
    nb = {"s50": next_below(c, s50), "e21": next_below(c, e21)}
    xs = {k: v[sym].to_numpy() for k, v in G["X"].items()}
    rs20 = G["rs20"][sym].to_numpy()
    out = []
    with np.errstate(invalid="ignore"):
        pl = np.r_[np.nan, l[:-1]]
        for name, lev in (("uar_pdl", pl), ("uar_ema9", np.r_[np.nan, e9[:-1]]), ("uar_ema10", np.r_[np.nan, e10[:-1]]),
                          ("uar_ema21", np.r_[np.nan, e21[:-1]]), ("uar_sma50", np.r_[np.nan, s50[:-1]])):
            m = (l < lev) & (c > lev) & ~np.isnan(lev)
            for j in np.nonzero(m)[0]:
                p = j - 1
                if j < aps.WARMUP or not lab[p] or not (a[p] > 0) or not (e9[p] > e9[p - 5] and e21[p] > e21[p - 5]):
                    continue
                en, sp = c[j], l[j]
                if (en - sp) / a[p] > amr.STOP_CAP_ATR:
                    continue
                slip = SLIPPAGE_ATR * a[p]; risk = en + slip - sp
                if not (risk > 0):
                    continue
                row = {"sym": sym, "j": int(j), "setup": name, "stop_atr": (en - sp) / a[p], "stop_pct": (en - sp) / en * 100,
                       "in_rs20": bool(rs20[p])}
                for ex in ("s50", "e21"):
                    px, k = exit_trade(j, en, sp, o, l, c, nb[ex])
                    row[f"r_{ex}"] = (px - slip - (en + slip)) / risk if not np.isnan(px) else np.nan
                    row[f"hold_{ex}"] = int(k - j)
                    row[f"why_{ex}"] = "stop" if px <= sp else "other"
                # next-open fill (addendum guardrail): buy the open of j+1, same stop; skip if it opens through the stop
                if j + 1 < len(c) and o[j + 1] > sp and not np.isnan(o[j + 1]):
                    en2 = o[j + 1]; risk2 = en2 + slip - sp
                    px, k = exit_trade(j + 1, en2, sp, o, l, c, nb["s50"], check_entry_day=True)
                    row["r_open"] = (px - slip - (en2 + slip)) / risk2 if not np.isnan(px) else np.nan
                else:
                    row["r_open"] = np.nan
                lo40 = max(0, p - 39)
                ilo, ihi = lo40 + int(np.nanargmin(l[lo40:p + 1])), lo40 + int(np.nanargmax(h[lo40:p + 1]))
                row["leg_days"] = ihi - ilo
                row["leg_low_age"] = p - ilo
                row["leg_pct_per_day"] = (h[ihi] / l[ilo] - 1) * 100 / max(1, ihi - ilo)
                for k, v in xs.items():
                    row[k] = v[p]
                out.append(row)
    return out


def trade_table(procs: int = 4) -> pd.DataFrame:
    todo = [s for i, s in enumerate(G["cols"]) if G["lab"][:, i].any()]
    with Pool(procs) as pool:
        res = [r for part in pool.imap_unordered(work, todo, chunksize=8) for r in part]
    T = pd.DataFrame(res).sort_values(["sym", "j", "setup"]).drop_duplicates(["sym", "j"])
    T["date"] = G["C"].index[T["j"].to_numpy()]
    T["year"] = T["date"].dt.year
    pj = T["j"].to_numpy() - 1
    for k, v in G["MK"].items():
        T[k] = v.to_numpy()[pj]
    T["setup_pdl"] = (T["setup"] == "uar_pdl").astype(float)
    T["setup_ema"] = T["setup"].isin(["uar_ema9", "uar_ema10", "uar_ema21"]).astype(float)
    return T.reset_index(drop=True)


# ── Analysis ───────────────────────────────────────────────────────────────
NOT_FEATURES = {"sym", "j", "setup", "date", "year", "r_s50", "r_e21", "r_open", "hold_s50", "hold_e21", "why_s50", "why_e21", "in_rs20"}


def feats(T: pd.DataFrame) -> list[str]:
    return [c for c in T.columns if c not in NOT_FEATURES and pd.api.types.is_numeric_dtype(T[c]) and T[c].nunique() > 1]


def line(lab: str, d: pd.DataFrame, col: str = "r_s50") -> str:
    return tri.line(lab, d, col)


# Legacy: use scripts/eval_harness.py:distribution() for new studies
def ev(d: pd.DataFrame, col: str = "r_s50") -> dict:
    return amr.ev(d[col].to_numpy(float), d["year"].to_numpy())


def quintiles(d: pd.DataFrame, f: str) -> list[tuple[str, pd.DataFrame]]:
    x = d[f]
    ok = x.notna()
    if ok.sum() < 100 or x[ok].nunique() < 2:
        return []
    if x[ok].nunique() <= 3:
        return [(f"= {v:g}", d[ok & (x == v)]) for v in sorted(x[ok].unique())]
    b = pd.qcut(x[ok], 5, duplicates="drop")
    return [(f"{iv.left:.3g}..{iv.right:.3g}", g) for iv, g in d[ok].groupby(b, observed=True)]


def feature_table(d: pd.DataFrame, out: list[str]) -> list[dict]:
    rows = []
    for f in feats(d):
        q = quintiles(d, f)
        if len(q) < 2:
            continue
        means = [g["r_s50"].mean() for _, g in q]
        ns = [len(g) for _, g in q]
        mono = np.sign(np.diff(means))
        rows.append({"f": f, "spread": max(means) - min(means), "hi_minus_lo": means[-1] - means[0],
                     "monotone": int(abs(mono.sum())) == len(mono), "means": [round(m, 2) for m in means], "ns": ns,
                     "edges": [lab for lab, _ in q]})
    rows.sort(key=lambda r: -abs(r["hi_minus_lo"]))
    out.append(f"{'feature':<18} {'top-bottom fifth':>16}  monotone  R/trade by fifth (low → high)")
    for r in rows:
        out.append(f"{r['f']:<18} {r['hi_minus_lo']:>+16.2f}  {'yes' if r['monotone'] else '   '}       "
                   + "  ".join(f"{m:+.2f}" for m in r["means"]) + f"   (n {r['ns'][0]}..{r['ns'][-1]}; {r['edges'][0]} … {r['edges'][-1]})")
    return rows


def winners_losers(d: pd.DataFrame, out: list[str]) -> None:
    w, s = d[d["r_s50"] >= WIN_R], d[(d["why_s50"] == "stop") & (d["r_s50"] <= -0.9)]
    out.append(f"{'feature':<18} {'10R+ (n %d)' % len(w):>13} {'stop-outs (n %d)' % len(s):>17} {'all':>9}  gap in all-trades SDs")
    rows = []
    for f in feats(d):
        sd = d[f].std()
        gap = (w[f].median() - s[f].median()) / sd if sd and sd == sd else 0
        rows.append((abs(gap), f, w[f].median(), s[f].median(), d[f].median(), gap))
    for _, f, a, b, c, gap in sorted(rows, reverse=True):
        out.append(f"{f:<18} {a:>13.3f} {b:>17.3f} {c:>9.3f}  {gap:+.2f}")


def candidates(d: pd.DataFrame, fl: list[str]) -> list[tuple[str, str, float]]:
    out = []
    for f in fl:
        x = d[f].dropna()
        if x.nunique() < 2:
            continue
        cuts = sorted(set(np.round(np.quantile(x, QS), 6)))
        for cval in cuts:
            out.append((f, ">=", float(cval))); out.append((f, "<=", float(cval)))
    return out


def apply(d: pd.DataFrame, rule: list[tuple[str, str, float]]) -> pd.Series:
    m = pd.Series(True, index=d.index)
    for f, op, v in rule:
        m &= (d[f] >= v) if op == ">=" else (d[f] <= v)
    return m


def climb(d: pd.DataFrame, fl: list[str], steps: int = CLIMB_STEPS, min_n: int = MIN_N, log: list[str] | None = None):
    rule: list[tuple[str, str, float]] = []
    cur = d
    h1 = d["year"] <= 2021
    for step in range(steps):
        best = None
        for f, op, v in candidates(cur, fl):
            m = apply(cur, [(f, op, v)])
            n = int(m.sum())
            if n < min_n or n == len(cur):
                continue
            r = cur.loc[m, "r_s50"]
            a_, b_ = r[h1.loc[m.index][m]], r[~h1.loc[m.index][m]]
            if len(a_) < 30 or len(b_) < 30 or a_.mean() <= 0 or b_.mean() <= 0:
                continue
            score = r.mean()
            if best is None or score > best[0]:
                best = (score, f, op, v, n)
        if best is None or best[0] <= cur["r_s50"].mean():
            break
        rule.append((best[1], best[2], best[3]))
        cur = d[apply(d, rule)]
        if log is not None:
            log.append(line(f"  step {step + 1}: + {best[1]} {best[2]} {best[3]:.4g}", cur))
    return rule


def report(T: pd.DataFrame, out: list[str]) -> dict:
    P = out.append
    res: dict = {}
    base = T
    P(f"trades {len(T):,} (label over every gated name)  span {T['date'].min().date()}..{T['date'].max().date()}")
    P(line("label, any RS rank", base))
    for k in (10, 20, 50, 100):
        P(line(f"label & RS rank <= {k}", base[base["rank_rs"] <= k]))
    P(line("label & in Top 20 RS (selector list)", base[base["in_rs20"]]))
    P(line("label, exit close < 21EMA", base, "r_e21"))
    P("\n== a. Winners (>= 10R) vs stop-outs, medians (label, any RS) ==")
    winners_losers(base, out)
    P("\n== b. Every feature in fifths (label, any RS; R/trade, 50SMA exit) ==")
    ft = feature_table(base, out)
    res["features"] = ft
    P("\n== b2. Same, label & RS rank <= 20 ==")
    feature_table(base[base["rank_rs"] <= 20], out)
    fl = feats(base)
    P(f"\n== c. Hill climb (greedy, deciles, n >= {MIN_N}, both halves > 0), label any RS ==")
    log: list[str] = []
    rule = climb(base, fl, log=log)
    out.extend(log)
    res["rule_any"] = rule
    P("\n== c2. Hill climb starting from label & RS rank <= 20 (n >= 120) ==")
    d20 = base[base["rank_rs"] <= 20]
    log = []
    rule20 = climb(d20, fl, min_n=120, log=log)
    out.extend(log)
    res["rule_rs20"] = rule20
    for nm, rl, d in (("any RS", rule, base), ("RS <= 20", rule20, d20)):
        if not rl:
            continue
        P(f"\n== d. Checks on the climbed rule ({nm}): {' & '.join(f'{f} {op} {v:.4g}' for f, op, v in rl)} ==")
        m = apply(d, rl)
        k = d[m]
        P(line("  rule", k)); P(line("  label without the rule", d[~m]))
        for i in range(len(rl)):
            rest = rl[:i] + rl[i + 1:]
            P(line(f"  leave out {rl[i][0]}", d[apply(d, rest)]))
        P(line("  rule, stop >= 0.1 ATR", k[k["stop_atr"] >= 0.1]))
        P(line("  rule, exit close < 21EMA", k, "r_e21"))
        for mk in ("mkt_my_up", "mkt_both", "qqq_stage2"):
            P(line(f"  rule [{mk}]", k[k[mk] > 0])); P(line(f"  rule [not {mk}]", k[k[mk] == 0]))
        y = k.groupby("year")["r_s50"].agg(["mean", "size"])
        P("  by year: " + " ".join(f"{int(i)}:{r['mean']:+.2f}({int(r['size'])})" for i, r in y.iterrows()))
        gsum = k.groupby("sym")["r_s50"].sum().sort_values(ascending=False)
        P(f"  best stocks: {', '.join(f'{s} {gsum[s]:+.0f}' for s in gsum.index[:6])}")
    P("\n== e. Walk-forward: climb on years before Y, score Y (label any RS, and RS <= 20) ==")
    wf = {}
    for nm, d, mn in (("any RS", base, MIN_N), ("RS <= 20", d20, 120)):
        oos, oos_base = [], []
        for Y in WF_YEARS:
            tr, te = d[d["year"] < Y], d[d["year"] == Y]
            if len(te) == 0:
                continue
            rl = climb(tr, fl, min_n=max(60, int(mn * len(tr) / len(d))))
            sel = te[apply(te, rl)] if rl else te
            oos.append(sel); oos_base.append(te)
            P(f"  {nm} {Y}: rule from {tr['year'].min()}-{Y - 1}: {' & '.join(f'{f} {op} {v:.3g}' for f, op, v in rl) or '(none)'}"
              f" -> n {len(sel)} {sel['r_s50'].mean():+.2f}R vs label {len(te)} {te['r_s50'].mean():+.2f}R")
        if oos:
            a_, b_ = pd.concat(oos), pd.concat(oos_base)
            P(line(f"  {nm}: walk-forward rule, all test years", a_)); P(line(f"  {nm}: label, same years", b_))
            wf[nm] = {"rule": ev(a_), "label": ev(b_)}
    res["walk_forward"] = wf
    P("\n== f. Simple cuts with natural thresholds, label & RS rank <= 20 (by year, and without AXTI, NIO, RIOT) ==")
    big3 = d20["sym"].isin(["AXTI", "NIO", "RIOT"])
    P(line("label & RS <= 20", d20)); P(line("  without AXTI, NIO, RIOT", d20[~big3]))
    simple = {"volume dry (3-day / 50-day avg <= 0.7)": d20["vol_dry3"] <= 0.7, "QQQ above its 200-day": d20["qqq_s200"] > 0,
              "RS rank <= 10": d20["rank_rs"] <= 10, "price <= $20": d20["price"] <= 20, "3-month gain >= 100%": d20["ret_q"] >= 1.0,
              "leg made in <= 25 sessions": d20["leg_days"] <= 25, "theme's 1-month rank below median": d20["theme_rk_m"] <= 0.5}
    for k, m in simple.items():
        P(line(k, d20[m])); P(line("   not", d20[~m])); P(line("   without AXTI, NIO, RIOT", d20[m & ~big3]))
        y = d20[m].groupby("year")["r_s50"].agg(["mean", "size"])
        P("   by year: " + " ".join(f"{int(i)}:{r['mean']:+.2f}({int(r['size'])})" for i, r in y.iterrows()))
    P("\n== g. Volume dry-up dose curve (3-day / 50-day average volume at the prior close) ==")
    for nm, d in (("label any RS", base), ("label & RS <= 20", d20)):
        for k in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            P(line(f"{nm}, <= {k}", d[d["vol_dry3"] <= k]))
        P(line(f"{nm}, > 0.7", d[d["vol_dry3"] > 0.7]))
    m = (d20["vol_dry3"] <= 0.7) & (d20["qqq_s200"] > 0)
    P(line("label & RS <= 20 & volume dry & QQQ above its 200-day", d20[m]))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, default=Path("/tmp/bars10y"))
    ap.add_argument("--out", type=Path, default=Path("knowledge/rested_leg"))
    ap.add_argument("--trades-in", type=Path)
    ap.add_argument("--procs", type=int, default=4)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.trades_in:
        T = pd.read_pickle(args.trades_in)
    else:
        build(args.bars_cache)
        T = trade_table(args.procs)
        T.to_pickle(args.out / "rl_trades.pkl")
    out: list[str] = []
    res = report(T, out)
    print("\n".join(out))
    (args.out / "rl_results.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
