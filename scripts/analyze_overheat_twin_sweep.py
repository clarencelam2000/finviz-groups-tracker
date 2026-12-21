"""analyze_overheat_twin_sweep.py — dose curves for the QQQ "price twin" of late overheat (TWIN-SWEEP, 2026-12-21).

Research only. Follow-up to BREADTH-LATE-OVERHEAT-CHECK (knowledge/market-breadth-study-2026-12.md § 4b). The
twin, from a review of the breadth study: QQQ RSI(14) > 70 at the prior close and no QQQ close 8%+ under its
252-session closing high in the last 120 sessions. § 4b tested it one setting at a time. Owner ask (2026-12-21):
"should we try monotonical testing or other values for the Top X and RSI and the days with no drawdown?"

Grid (every cell read at the PRIOR session's close; RSI_LEVELS x CALM_SESSIONS x DD_LEVELS, crossed with lists):
  RSI_LEVELS     (None, 55, 60, 65, 70, 75, 80)   QQQ Wilder RSI(14) above this (None = no RSI condition)
  CALM_SESSIONS  (0, 30, 60, 90, 120, 180, 250)   sessions since the last close DD under the 252-session closing
                                                   high must exceed this (0 = no calm condition)
  DD_LEVELS      (0.06, 0.08, 0.10, 0.12)          the drawdown that resets the calm count
  TOP_NS         (10, 20, 30, 50)                  radar Top N by the prior day's RS rating (deployment replica
                                                   of the Picks top_rs bucket; 30 = selector v9)
Setups uar_pdl and pdh, exits r_sma50 and r_ema21, trades 2017-01 -> 2026-12 (halves 2017-21 / 2022-26).

Per cell: n, R, edge vs the list's own R (same setup and exit), halves of the edge, years where the cell's R is
under the list's, number of separate runs (episodes) of on-sessions, share of sessions on. Noise line per cell:
the edge's 5th / 95th percentile over NOISE_SHIFTS circular shifts of the on-session mask along the calendar
(same number and length of runs, random place in time; NOISE_MIN_SHIFT sessions minimum, NOISE_SEED). A cell
"clears noise" when its edge is below the 5th percentile. This is a fair yardstick for a market-wide gate: any
condition on ~6% of sessions in a few runs picks up whatever those weeks did.

How to read: look for curves that move one way as a setting tightens, and at the worse half, not at the single
best cell (owner-question pattern; working agreement rule on tuning). About 24 runs of on-sessions since 2017
at the review's setting; tighter cells have fewer.

Inputs: the bar cache of scripts/breadth_bars.py (radar names, QQQ, SPY) and BREADTH_DIR (breadth_ndx.csv,
breadth_spx.csv, stock_trades.pkl, only to reuse agm.load_inputs). Trades are cached as OUT/radar_trades_topn.pkl.

Rested leg (--rested PKL): the rested-leg label's trades (knowledge/rested-leg-features-2026-12.md; built by
scripts/analyze_rested_leg_features.py into OUT/rl_trades.pkl from its own 10-year bar cache) split by the twin,
QQQ above its 200-day (the label's current market switch), plain QQQ RSI > 70 and late overheat, all read at
the prior close; Top 20 RS (rank_rs <= 20) and every RS rank; exits r_s50 and r_e21. Writes OUT/rested_twin.md.

Rerun (~6 min the first time, then ~1 min):
    python3 scripts/analyze_overheat_twin_sweep.py --breadth-dir /mnt/project-files/breadth-study \
        --cache /tmp/bcache --out /mnt/project-files/breadth-study/twin_sweep
    python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out /tmp/rl_out   # ~7 min
    python3 scripts/analyze_overheat_twin_sweep.py --breadth-dir /mnt/project-files/breadth-study \
        --cache /tmp/bcache --out /mnt/project-files/breadth-study/twin_sweep --rested /tmp/rl_out/rl_trades.pkl
Check figure: top 30, pdh, r_sma50, RSI 70 / calm 120 / dd 8% -> n 1,112, R -0.571 (same as § 4b's twin).
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_late_overheat as alo  # noqa: E402
import analyze_market_breadth_gates as agm  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
from theme_radar import trend_template  # noqa: E402

RSI_LEVELS = (None, 55, 60, 65, 70, 75, 80)
CALM_SESSIONS = (0, 30, 60, 90, 120, 180, 250)
DD_LEVELS = (0.06, 0.08, 0.10, 0.12)
TOP_NS = (10, 20, 30, 50)
NOISE_SHIFTS = 200
NOISE_MIN_SHIFT = 60
NOISE_SEED = 11
MIN_CELL_TRADES = 30
HALF_SPLIT = 2022


# ── pure pieces ──────────────────────────────────────────────────────────────────────────────────────────
def twin_mask(rsi: np.ndarray, dd: np.ndarray, rsi_level, calm: int, dd_level: float) -> np.ndarray:
    """PURE. Session mask: RSI above rsi_level (None = any) and > calm sessions since the last close dd_level+
    under the closing high (calm 0 = no calm condition). NaN inputs read False."""
    m = np.ones(len(rsi), bool)
    if rsi_level is not None:
        m &= np.nan_to_num(rsi, nan=-1) > rsi_level
    if calm > 0:
        since = agm.sessions_since(np.nan_to_num(dd, nan=0.0) <= -dd_level)
        m &= since > calm
        m &= np.isfinite(dd)
    return m


def runs(mask: np.ndarray) -> int:
    """PURE. Number of separate runs of True."""
    m = np.asarray(mask, bool)
    return int(m[0]) + int(((~m[:-1]) & m[1:]).sum()) if len(m) else 0


def session_sums(prior_idx: np.ndarray, r: np.ndarray, n_sessions: int) -> tuple[np.ndarray, np.ndarray]:
    """PURE. Per prior session: sum of R and count of trades (finite R only)."""
    ok = np.isfinite(r) & (prior_idx >= 0)
    s = np.bincount(prior_idx[ok], weights=r[ok], minlength=n_sessions)
    c = np.bincount(prior_idx[ok], minlength=n_sessions).astype(float)
    return s, c


def gated_mean(mask: np.ndarray, s: np.ndarray, c: np.ndarray) -> tuple[float, int]:
    n = c[mask].sum()
    return (float(s[mask].sum() / n) if n else np.nan), int(n)


def noise_band(mask: np.ndarray, s: np.ndarray, c: np.ndarray, base: float, valid: np.ndarray,
               shifts=NOISE_SHIFTS, min_shift=NOISE_MIN_SHIFT, seed=NOISE_SEED) -> tuple[float, float]:
    """PURE-ish. 5th / 95th percentile of the edge when the on-session mask is rolled by a random offset inside
    the scored span (`valid`), so the runs keep their number and length but land elsewhere in time."""
    idx = np.nonzero(valid)[0]
    if len(idx) < 2 * min_shift or not mask[idx].any():
        return np.nan, np.nan
    m = mask[idx]
    ss, cc = s[idx], c[idx]
    rng = np.random.default_rng(seed)
    out = []
    for k in rng.integers(min_shift, len(idx) - min_shift, size=shifts):
        mm = np.roll(m, int(k))
        n = cc[mm].sum()
        if n:
            out.append(ss[mm].sum() / n - base)
    return (float(np.percentile(out, 5)), float(np.percentile(out, 95))) if out else (np.nan, np.nan)


def prior_index(cal, dates) -> np.ndarray:
    """PURE. Position in `cal` of the session before each trade date (-1 for the first session; -2 when a date
    is not in the calendar). Same reading as agm.prior_values (F.shift(1) at the trade date)."""
    pos = {d: i for i, d in enumerate(cal)}
    return np.array([pos.get(d, -1) - 1 for d in dates], int)


def scored_priors(cal, trades_from: str) -> np.ndarray:
    """PURE. Prior sessions whose NEXT session (the entry day) is on or after `trades_from`, so the first
    trading day of the period (prior session in the year before) stays in the base and the cells."""
    return np.r_[np.asarray(pd.Index(cal) >= trades_from)[1:], True]


# ── assembly ─────────────────────────────────────────────────────────────────────────────────────────────
def radar_trades_topn(cache: Path, out: Path, rebuild=False) -> pd.DataFrame:
    tp = out / "radar_trades_topn.pkl"
    if tp.exists() and not rebuild:
        return pd.read_pickle(tp)
    names = list(json.loads((Path(__file__).resolve().parent.parent / "data/themes/radar_recent.json").read_text())["names"])
    bars = alo.load_bars(cache, names)
    spy = pd.read_csv(cache / "SPY.csv.gz", index_col="date")
    cal = spy.index[spy.index >= alo.BARS_FROM]
    F = {k: pd.DataFrame({s: b[k] for s, b in bars.items()}).reindex(cal) for k in ("open", "high", "low", "close", "volume")}
    C = F["close"]
    sel = pd.DataFrame(True, index=C.index, columns=["ALL"])
    S, A = aps.build_sets(F, {s: "ALL" for s in C.columns}, sel, None)
    # Top N for other N: the same deployment replica as build_sets' live_rs_top20/30 (rank on yesterday's RS
    # among names above their 50 SMA, $15M+/day, within 20% of the high; Focus gate at the entry's prior close).
    s50 = C.rolling(50, min_periods=50).mean()
    dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
    tt = trend_template(C)
    pre = ((C > s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT)).shift(1, fill_value=False)
    rs_lag = tt["rs"].shift(1)
    sets = {"base": S["base"]}
    for n in TOP_NS:
        sets[f"top{n}"] = (aps.top_n_per_row(rs_lag, pre.astype(bool), n) & S["base"]).fillna(False).astype(bool)
    start = int(np.searchsorted(cal, alo.TRADES_FROM))
    T = aps.build_trades(F, sets, A, start)
    T = T[T[[f"top{n}" for n in TOP_NS]].any(axis=1) & T["setup"].isin(agm.SETUPS)].reset_index(drop=True)
    T["date"] = [cal[j] for j in T["j"]]
    T = T.drop(columns=["j"])
    T.to_pickle(tp)
    return T


def rested_split(T: pd.DataFrame, Fm: pd.DataFrame) -> str:
    """Markdown: the rested-leg label's trades with and without each market reading at the prior close."""
    D = alo.overheat_conditions(Fm)
    rsi, dd = Fm["qqq_rsi"].to_numpy(float), Fm["qqq_dd"].to_numpy(float)
    extra = {f"twin RSI>{lvl} & no 8% dd 120": twin_mask(rsi, dd, lvl, 120, 0.08) for lvl in (60, 65, 75)}
    D = D.assign(**{k: v for k, v in extra.items()}, **{"QQQ > 200SMA": Fm["ctrl QQQ > 200SMA"].to_numpy(bool)})
    T = T.copy()
    T["date"] = T["date"].astype(str).str[:10]
    P = agm.prior_values(D, T["date"]).fillna(False).astype(bool)
    P.index = T.index
    conds = ["twin QQQ RSI>70 & no 8% dd 120", "QQQ RSI>70 alone", "twin RSI>60 & no 8% dd 120",
             "twin RSI>65 & no 8% dd 120", "twin RSI>75 & no 8% dd 120", alo.LATE, "QQQ > 200SMA"]
    md = ["# Rested leg by QQQ reading at the prior close (TWIN-SWEEP)", "",
          "Trades: the rested-leg label (analyze_rested_leg_features.py), every trigger its own trade. "
          "Rows show trades with the reading on, then off. h1 / h2 = 2018-21 / 2022-26.", ""]
    for name, sub in (("Top 20 RS (rank_rs <= 20)", T[T["rank_rs"] <= 20]), ("any RS rank", T),
                      ("Top 20 RS and QQQ > 200SMA (the card's on state)",
                       T[(T["rank_rs"] <= 20) & P["QQQ > 200SMA"]])):
        for ex in ("r_s50", "r_e21"):
            md += [f"## {name}, exit {ex}", "",
                   "| reading | on: n | R | win | 10R+ | h1 / h2 | years + | off: n | R |", "|---" * 9 + "|"]
            base = agm.ev_row(sub[ex], sub["year"], sub["date"], HALF_SPLIT)
            md.append(f"| all | {base['n']} | {_fmt(base['mean'])} | {base['win'] * 100:.0f}% | "
                      f"{base['share_10r'] * 100:.1f}% | {_fmt(base['h1'])} / {_fmt(base['h2'])} | {base['years_pos']} | | |")
            for c in conds:
                m = P.loc[sub.index, c].to_numpy(bool)
                on = agm.ev_row(sub[ex][m], sub["year"][m], sub["date"][m], HALF_SPLIT)
                off = sub[ex][~m]
                if not on.get("n"):
                    md.append(f"| {c} | 0 | | | | | | {len(off)} | {_fmt(off.mean())} |")
                    continue
                md.append(f"| {c} | {on['n']} | {_fmt(on['mean'])} | {on['win'] * 100:.0f}% | "
                          f"{on['share_10r'] * 100:.1f}% | {_fmt(on['h1'])} / {_fmt(on['h2'])} | {on['years_pos']} | "
                          f"{len(off)} | {_fmt(off.mean())} |")
            md.append("")
    return "\n".join(md)


def sessions_since(hit: np.ndarray) -> np.ndarray:
    """PURE. Sessions since the last True in `hit` (0 on a True session; NaN before the first)."""
    out = np.full(len(hit), np.nan)
    last = None
    for i, h in enumerate(hit):
        if h:
            last = i
        if last is not None:
            out[i] = i - last
    return out


def rested_overlap(T: pd.DataFrame, Fm: pd.DataFrame, dd_level=0.08, label_from="2018-07-01") -> str:
    """Markdown: why the twin barely touches the rested-leg label (Top 20 RS trades). Compares the overlap seen
    with the overlap expected if trade days and twin sessions were unrelated, and says when the trades come
    relative to QQQ's last 8% drop. All readings at the prior close."""
    cal = Fm.index
    rsi, dd = Fm["qqq_rsi"].to_numpy(float), Fm["qqq_dd"].to_numpy(float)
    twin = twin_mask(rsi, dd, 70, 120, dd_level)
    since = sessions_since(dd <= -dd_level)
    T = T[T["rank_rs"] <= 20].copy()
    T["date"] = T["date"].astype(str).str[:10]
    idx = prior_index(cal, T["date"])
    T["since"], T["rsi"], T["twin"] = since[idx], rsi[idx], twin[idx]
    span = np.asarray(cal >= label_from)
    yrs = pd.Index(cal[span]).str[:4]
    hot = T[T["rsi"] > 70]
    md = ["", "## Why the twin barely overlaps the rested leg (Top 20 RS trades)", "",
          f"- Trades {len(T)}; twin on at the prior close for {int(T['twin'].sum())}; QQQ RSI > 70 for {len(hot)}.",
          f"- Twin on {twin[span].mean() * 100:.1f}% of sessions since {label_from}: about "
          f"{len(T) * twin[span].mean():.0f} overlaps if trade days and twin sessions were unrelated.",
          f"- Trades with QQQ RSI > 70 came a median {hot['since'].median():.0f} sessions after an "
          f"{dd_level:.0%} QQQ drop ({int((hot['since'] > 120).sum())} after more than 120).",
          "- Trades by year: " + ", ".join(f"{k} {v}" for k, v in T["date"].str[:4].value_counts().sort_index().items()),
          "- Twin sessions by year: " + ", ".join(f"{k} {int(v)}" for k, v in pd.Series(twin[span]).groupby(yrs).sum().items()),
          "- Overlapping trades: " + ", ".join(f"{r.sym} {r.date}" for r in T[T["twin"]].itertuples())]
    return "\n".join(md)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--breadth-dir", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--rested", type=Path, help="rested-leg trades pickle (analyze_rested_leg_features.py)")
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    qqq, ndx, spx, _ = agm.load_inputs(args.breadth_dir, args.cache)
    Fm = agm.market_frame(qqq, ndx, spx)
    if args.rested:
        R = pd.read_pickle(args.rested)
        md = rested_split(R, Fm) + "\n" + rested_overlap(R, Fm) + "\n"
        (args.out / "rested_twin.md").write_text(md)
        print(md)
    cal = Fm.index
    rsi, dd = Fm["qqq_rsi"].to_numpy(float), Fm["qqq_dd"].to_numpy(float)
    valid = scored_priors(cal, alo.TRADES_FROM)   # keeps the 2017-01-03 trades (prior 2016-12-30)
    T = radar_trades_topn(args.cache, args.out, args.rebuild)
    T["prior"] = prior_index(cal, T["date"])
    T["year"] = T["date"].str[:4].astype(int)
    print(f"trades {len(T):,}", flush=True)

    # per (list, setup, exit): session sums, by half and by year
    keys = list(itertools.product(TOP_NS, agm.SETUPS, agm.EXITS))
    agg = {}
    for n, setup, ex in keys:
        t = T[T[f"top{n}"] & (T.setup == setup)]
        r, p, y = t[ex].to_numpy(float), t["prior"].to_numpy(int), t["year"].to_numpy(int)
        agg[(n, setup, ex)] = {
            "all": session_sums(p, r, len(cal)),
            "h1": session_sums(np.where(y < HALF_SPLIT, p, -1), r, len(cal)),
            "h2": session_sums(np.where(y >= HALF_SPLIT, p, -1), r, len(cal)),
            "years": {yy: session_sums(np.where(y == yy, p, -1), r, len(cal)) for yy in sorted(set(y))},
        }
    rows = []
    cells = [(rl, cs, d) for rl in RSI_LEVELS for cs in CALM_SESSIONS for d in DD_LEVELS
             if not (cs == 0 and d != DD_LEVELS[1])]          # dd is irrelevant without a calm condition
    for rl, cs, d in cells:
        if rl is None and cs == 0:
            continue
        mask = twin_mask(rsi, dd, rl, cs, d) & valid
        share, nruns = float(mask[valid].mean() * 100), runs(mask[valid])
        for n, setup, ex in keys:
            A = agg[(n, setup, ex)]
            s, c = A["all"]
            allmask = valid
            base, _ = gated_mean(allmask, s, c)
            rr, nn = gated_mean(mask, s, c)
            row = {"rsi": rl, "calm": cs, "dd": d, "top": n, "setup": setup, "exit": ex, "n": nn, "r": rr,
                   "base": base, "edge": rr - base if nn else np.nan, "sess_pct": share, "runs": nruns}
            for h in ("h1", "h2"):
                hs, hc = A[h]
                hb, _ = gated_mean(allmask, hs, hc)
                hr, hn = gated_mean(mask, hs, hc)
                row[f"{h}_n"], row[f"{h}_edge"] = hn, (hr - hb) if hn >= MIN_CELL_TRADES else np.nan
            below = tot = 0
            for _yy, (ys, yc) in A["years"].items():
                yr, yn = gated_mean(mask, ys, yc)
                if yn:
                    tot += 1
                    below += int(yr < gated_mean(allmask, ys, yc)[0])
            row["years_below"], row["years"] = below, tot
            if nn >= MIN_CELL_TRADES:
                row["noise_p05"], row["noise_p95"] = noise_band(mask, s, c, base, valid)
            rows.append(row)
    D = pd.DataFrame(rows)
    D.to_csv(args.out / "twin_sweep.csv", index=False, float_format="%.4f")
    md = report(D)
    (args.out / "twin_sweep.md").write_text(md)
    print(md[:6000])
    return 0


def _fmt(x, nd=2):
    return "–" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:+.{nd}f}"


def report(D: pd.DataFrame) -> str:
    """Markdown: the four 1-D curves through the review's cell (RSI 70 / calm 120 / dd 8% / top 30), then an RSI x
    calm grid of edges at dd 8% for each list, setup and the 50 SMA exit, with the noise line marked."""
    md = ["# QQQ twin sweep (TWIN-SWEEP)", "",
          "Edge = cell R minus the list's own R (same setup and exit), trades 2017-26. `*` = edge below the 5th "
          "percentile of the circular-shift noise line. h1 / h2 = edge in 2017-21 / 2022-26 (– under 30 trades). "
          "years = years with the cell's R under the list's / years with trades. runs = separate stretches of "
          "on-sessions.", ""]
    ref = dict(rsi=70, calm=120, dd=0.08, top=30)

    def sel(**kw):
        m = np.ones(len(D), bool)
        for k, v in kw.items():
            m &= (D[k].isna() if v is None else D[k] == v).to_numpy()
        return D[m]

    def line(r):
        star = "*" if np.isfinite(r.get("noise_p05", np.nan)) and r["edge"] < r["noise_p05"] else ""
        return (f"| {r['n']:,} | {_fmt(r['r'])} | {_fmt(r['base'])} | {_fmt(r['edge'])}{star} | "
                f"{_fmt(r.get('noise_p05'))} / {_fmt(r.get('noise_p95'))} | {_fmt(r['h1_edge'])} / {_fmt(r['h2_edge'])} | "
                f"{r['years_below']}/{r['years']} | {r['runs']} | {r['sess_pct']:.1f}% |")

    H = "| n | R | list R | edge | noise 5th / 95th | h1 / h2 edge | years under | runs | sessions on |"
    for setup in agm.SETUPS:
        for ex in agm.EXITS:
            md += [f"## {setup}, {ex}: one setting at a time through RSI 70 / calm 120 / dd 8% / top 30", ""]
            for var, vals in (("rsi", RSI_LEVELS), ("calm", CALM_SESSIONS), ("dd", DD_LEVELS), ("top", TOP_NS)):
                md += [f"### {var}", "", f"| {var} " + H, "|---" * 10 + "|"]
                for v in vals:
                    kw = {**ref, var: v, "setup": setup, "exit": ex}
                    if var == "calm" and v == 0:
                        kw["dd"] = DD_LEVELS[1]
                    g = sel(**kw)
                    if len(g):
                        md.append(f"| {v} " + line(g.iloc[0]))
                md.append("")
    md += ["## RSI x calm grid of edges (dd 8%, 50 SMA exit); n in brackets; * = below the noise line", ""]
    for n in TOP_NS:
        for setup in agm.SETUPS:
            md += [f"### top {n}, {setup}", "", "| RSI \\ calm | " + " | ".join(str(c) for c in CALM_SESSIONS) + " |",
                   "|---" * (len(CALM_SESSIONS) + 1) + "|"]
            for rl in RSI_LEVELS:
                cells = []
                for cs in CALM_SESSIONS:
                    g = sel(rsi=rl, calm=cs, dd=0.08, top=n, setup=setup, exit="r_sma50")
                    if not len(g) or g.iloc[0]["n"] == 0:
                        cells.append("")
                        continue
                    r = g.iloc[0]
                    star = "*" if np.isfinite(r.get("noise_p05", np.nan)) and r["edge"] < r["noise_p05"] else ""
                    cells.append(f"{_fmt(r['edge'])}{star} ({int(r['n'])})")
                md.append(f"| {rl if rl is not None else 'any'} | " + " | ".join(cells) + " |")
            md.append("")
    return "\n".join(md)


if __name__ == "__main__":
    raise SystemExit(main())
