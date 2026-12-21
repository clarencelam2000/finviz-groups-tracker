"""analyze_late_overheat.py — does "late overheat" hurt entries on the list the app actually picks from?
(BREADTH-LATE-OVERHEAT-CHECK, 2026-12-21; follow-up to BREADTH-STUDY / PR #634)

Research only. PR #634's headline: with 80%+ of Nasdaq-100 members above their 50-day and no washout (a close
under 20%) for 120+ sessions, Top 20 RS undercut & rally entries on INDEX MEMBERS lost -0.44R a trade. A
review (relayed by the owner, 2026-12-21) asked for:
  1. the same cut on the radar Top RS list the app picks from (top N by the prior day's RS among the ~2,300
     radar names, Focus gate), both setups (uar_pdl, pdh) and both exits (50 SMA, 21 EMA), with full EV notes,
     years, the 2017-21 / 2022-26 halves, the robustness suite and each list's base R next to the result;
  2. a price-only twin ("QQQ RSI(14) > 70 (or >= 3 ATR over its 50 SMA) and no 8% QQQ drawdown in 120
     sessions"), because the study said the cut is "what breadth adds" without testing a price version;
  3. harness pillars on the headline rules: MAE and E-ratio, summed-R drawdown, trades a month, halves
     (knowledge/eval-metrics-harness.md § 4, market-wide gate row).

Lists (all after the same Focus-style gate at the entry's prior close: 0 < (close - SMA50)/ATR <= 4,
$15M+/day, within 20% of the 52-week closing high):
  radar_top20 / radar_top30  analyze_picks_sources.build_sets "live_rs_top20/30": the deployment replica of
                             selector v7-v9's top_rs bucket (rank on the PRIOR day's RS rating among radar
                             names above their 50 SMA, $15M+/day, within 20% of the high; then the gate).
                             The app takes 30 since v9 (2026-12-17); the review named 20. Today's radar
                             members (survivorship). No market-cap history, so the app's $2B floor is not
                             applied; $15M/day is the proxy every earlier study used.
  index_top20                PR #634's list: top 20 by raw RS among S&P 500 / Nasdaq-100 members on each date
                             (scripts/analyze_market_breadth.stock_trades, BREADTH_DIR/stock_trades.pkl).
                             Reported 2017+ (same span as the radar lists) and 2005+ (PR #634's span).

Market conditions (agm.market_frame, read at the PRIOR session's close; no look-ahead):
  late overheat        NDX % above 50-day >= 80 and no close under 20 in the last 120 sessions (PR #634)
  dose rows            the same with 70 / 90, and with 60 / 250 sessions; twin with RSI 65 / 75, calm 60 / 250
                       sessions, 10% drawdown; QQQ RSI > 70 alone (dose rows are ours)
  breadth halves       NDX p50 >= 80 alone; "no washout in 120" alone
  price twins (ours)   QQQ RSI(14) > 70 & no 8% drawdown (close vs 252-session closing high, ms.PEAK_WINDOW)
                       in 120 sessions; QQQ >= 3 ATR over its 50 SMA & the same; the no-drawdown cut alone
                       NO_DD_SESSIONS 120, DD_LEVEL 0.08, RSI_HOT 70, EXT_HOT_ATR 3 (reviewer's numbers)

Pillars per headline row: EV notes (eval_harness.distribution via agm.ev_row, halves at 2022), MAE over the
managed hold (worst low after the entry bar up to the exit, in R and ATR), pillar-2 MFE/MAE and E-ratio over
the 20 sessions after entry (eval_harness.excursions; entry bar not counted), the summed-R drawdown in entry
order (eval_harness.ulcer), trades a month (trades / months with at least one such trade, and / all months of
the span), robustness_cuts.suite on r_sma50 and r_ema21. Every trade's R is recomputed from the bars by
path_facts and checked against the list builder's own R (the run stops if more than 0.1% differ by > 1e-6).

Inputs: the bar cache of scripts/breadth_bars.py (2,415 symbols: index members, QQQ, SPY, radar names;
tarball /mnt/project-files/breadth-study/cache/bars_daily_2000_2026-12-18.tar.gz) and BREADTH_DIR with
breadth_ndx.csv, breadth_spx.csv, stock_trades.pkl (built by scripts/analyze_market_breadth.py --build/--trades).

Rerun (repo root, ~6 min; radar trades are cached in --out as radar_trades_late.pkl, --rebuild redoes them):
    python3 scripts/analyze_late_overheat.py --breadth-dir /mnt/project-files/breadth-study \
        --cache /tmp/bcache --out /mnt/project-files/breadth-study/overheat
Check figure (bar cache of 2026-12-18, 2,415 symbols): radar_top30 uar_pdl r_sma50 base n 10,821 +0.225R;
late overheat n 451 +0.229R; "twin QQQ RSI>70 & no 8% dd 120" n 555 -0.192R; recompute check share_off 0.0
on every list. Study: knowledge/market-breadth-study-2026-12.md § 4b.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_market_breadth_gates as agm  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
import robustness_cuts as rc  # noqa: E402
from analyze_radar_stages import MAX_HOLD, SLIPPAGE_ATR, exit_trade, next_below  # noqa: E402
from analyze_radar_tails import atr as atr_frame  # noqa: E402
from eval_harness import excursions, fwd_window, ulcer  # noqa: E402

# ── Research constants (3-places rule: here and the study doc; research only, no app effect) ─────────────
BARS_FROM = "2015-01-02"     # radar bars start: aps.WARMUP (280) sessions before TRADES_FROM
TRADES_FROM = "2017-01-01"   # first scored entry for the radar lists (halves 2017-21 / 2022-26)
INDEX_MAX_HOLD = 120         # analyze_market_breadth.stock_trades held at most 120 sessions
RADAR_LISTS = ("live_rs_top20", "live_rs_top30")
NO_DD_SESSIONS = 120         # price twin: no QQQ close 8%+ under its 252-session closing high in this many
DD_LEVEL = 0.08
RSI_HOT = 70                 # price twin: QQQ RSI(14) above this
EXT_HOT_ATR = 3.0            # price twin: QQQ (close - SMA50) / ATR at least this
MAE_WINDOW = 20              # pillar-2 window (sessions after the entry bar)
HALF_SPLIT = 2022
LATE = "late overheat (NDX p50>=80, no washout 120)"
HEADLINES = (LATE, "NDX p50 >= 80", "no washout in 120",
             "twin QQQ RSI>70 & no 8% dd 120", "twin QQQ >=3 ATR & no 8% dd 120", "twin no 8% dd 120")


# ── pure pieces ──────────────────────────────────────────────────────────────────────────────────────────
def overheat_conditions(F: pd.DataFrame) -> pd.DataFrame:
    """PURE. Boolean late-overheat, dose and price-twin columns from agm.market_frame's numeric reads."""
    p50, since = F["ndx_p50"], F["ndx_since"]
    def calm(level=DD_LEVEL, n=NO_DD_SESSIONS):
        x = pd.Series(agm.sessions_since((F["qqq_dd"] <= -level).to_numpy()) > n, index=F.index)
        x[F["qqq_dd"].isna()] = False
        return x
    no_dd = calm()
    rsi = F["qqq_rsi"]
    c = {
        LATE: (p50 >= 80) & (since > 120),
        "NDX p50 >= 80": p50 >= 80,
        "no washout in 120": since > 120,
        "dose p50>=70, no washout 120": (p50 >= 70) & (since > 120),
        "dose p50>=90, no washout 120": (p50 >= 90) & (since > 120),
        "dose p50>=80, no washout 60": (p50 >= 80) & (since > 60),
        "dose p50>=80, no washout 250": (p50 >= 80) & (since > 250),
        "twin QQQ RSI>70 & no 8% dd 120": (F["qqq_rsi"] > RSI_HOT) & no_dd,
        "twin QQQ >=3 ATR & no 8% dd 120": (F["qqq_ext_atr"] >= EXT_HOT_ATR) & no_dd,
        "twin no 8% dd 120": no_dd,
        "QQQ RSI>70 alone": rsi > RSI_HOT,
        "dose twin RSI>65 & no 8% dd 120": (rsi > 65) & no_dd,
        "dose twin RSI>75 & no 8% dd 120": (rsi > 75) & no_dd,
        "dose twin RSI>70 & no 8% dd 60": (rsi > RSI_HOT) & calm(n=60),
        "dose twin RSI>70 & no 8% dd 250": (rsi > RSI_HOT) & calm(n=250),
        "dose twin RSI>70 & no 10% dd 120": (rsi > RSI_HOT) & calm(level=0.10),
        "late overheat AND twin RSI": (p50 >= 80) & (since > 120) & (F["qqq_rsi"] > RSI_HOT) & no_dd,
        "late overheat, NOT twin RSI": (p50 >= 80) & (since > 120) & ~((F["qqq_rsi"] > RSI_HOT) & no_dd),
        "twin RSI, NOT late overheat": ((F["qqq_rsi"] > RSI_HOT) & no_dd) & ~((p50 >= 80) & (since > 120)),
    }
    return pd.DataFrame({k: v.fillna(False).astype(bool) for k, v in c.items()}, index=F.index)


def overlap(a: pd.Series, b: pd.Series) -> dict:
    """PURE. Session overlap of two boolean series: counts and Jaccard."""
    a, b = a.fillna(False).astype(bool), b.fillna(False).astype(bool)
    both, either = int((a & b).sum()), int((a | b).sum())
    return {"a": int(a.sum()), "b": int(b.sum()), "both": both, "jaccard": both / either if either else np.nan}


def months_per_trade(dates: pd.Series, span_months: int) -> dict:
    """PURE. Trades a month: over the months that had at least one such trade, and over the whole span."""
    m = pd.to_datetime(dates).dt.to_period("M")
    k = int(m.nunique())
    return {"months_with": k, "per_active_month": len(m) / k if k else np.nan,
            "per_span_month": len(m) / span_months if span_months else np.nan}


def summed_r_drawdown(r: np.ndarray, dates: np.ndarray) -> dict:
    """PURE. Max drawdown and Ulcer of the running sum of R in entry order (ties keep their order)."""
    order = np.argsort(np.asarray(dates), kind="stable")
    return ulcer(np.cumsum(np.asarray(r, float)[order]), kind="r")


# ── trade paths ──────────────────────────────────────────────────────────────────────────────────────────
def path_facts(T: pd.DataFrame, bars: dict[str, pd.DataFrame], calendar: pd.Index, max_hold: int) -> pd.DataFrame:
    """Per trade (date, sym, setup): entry, stop, ATR at the prior bar, recomputed R per exit, MAE/MFE over the
    managed hold (R and ATR) and the 20-session window's highs/lows for pillar 2. Bars are reindexed to the
    calendar the list builder used, so bar positions match."""
    out = []
    pos = {d: i for i, d in enumerate(calendar)}
    for sym, g in T.groupby("sym", sort=False):
        f = bars[sym].reindex(calendar)
        o, h, lo, c = (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        a = atr_frame(f[["high"]].rename(columns={"high": sym}), f[["low"]].rename(columns={"low": sym}),
                      f[["close"]].rename(columns={"close": sym}))[sym].to_numpy()
        e21 = pd.Series(c).ewm(span=21, adjust=False, min_periods=21).mean().to_numpy()
        s50 = pd.Series(c).rolling(50, min_periods=50).mean().to_numpy()
        nbs = {"ema21": next_below(c, e21), "sma50": next_below(c, s50)}
        ph, pl = np.r_[np.nan, h[:-1]], np.r_[np.nan, lo[:-1]]
        for idx, t in zip(g.index, g.itertuples()):
            j = pos.get(t.date)
            if j is None:
                continue
            en, st = (max(o[j], ph[j]), pl[j]) if t.setup == "pdh" else (c[j], lo[j])
            aa = a[j - 1]
            ent = en + SLIPPAGE_ATR * aa
            risk = ent - st
            row = {"idx": idx, "entry": ent, "atr": aa, "risk": risk, "j": j}
            for ex in ("ema21", "sma50"):
                px, k = exit_trade(j, en, st, o, lo, c,
                                   nbs[ex], max_hold=max_hold, check_entry_day=(t.setup == "pdh"))
                row[f"rr_{ex}"] = (px - SLIPPAGE_ATR * aa - ent) / risk if np.isfinite(px) else np.nan
                if np.isfinite(px):
                    # MAE while in the trade: lows after the entry bar up to the exit. A stop fill on bar k
                    # ends the trade at px, so that bar's low (at or below the stop) is not counted; px is.
                    # The entry bar is not counted (harness pillar 2); for pdh its low after the intraday
                    # entry is unknown in order, and a stop that bar already shows as px.
                    stopped = k > j and lo[k] <= st
                    seg = lo[j + 1:k] if stopped else lo[j + 1:k + 1]
                    worst = min(np.nanmin(seg) if len(seg) and np.isfinite(seg).any() else px, px)
                    best = np.nanmax(h[j + 1:k + 1]) if k > j and np.isfinite(h[j + 1:k + 1]).any() else px
                    row[f"mae_r_{ex}"] = min(0.0, (worst - ent) / risk)
                    row[f"mae_atr_{ex}"] = min(0.0, (worst - ent) / aa)
                    row[f"mfe_r_{ex}"] = max(0.0, (best - ent) / risk)
                    row[f"held_{ex}"] = k - j
            out.append(row)
    P = pd.DataFrame(out).set_index("idx")
    return T.join(P, how="left")


def window_hl(T: pd.DataFrame, bars: dict[str, pd.DataFrame], calendar: pd.Index, k=MAE_WINDOW):
    """Forward highs / lows (n, k) after each trade's entry bar, for eval_harness.excursions."""
    syms = sorted(T["sym"].unique())
    col = {s: i for i, s in enumerate(syms)}
    H = np.column_stack([bars[s]["high"].reindex(calendar).to_numpy(float) for s in syms])
    L = np.column_stack([bars[s]["low"].reindex(calendar).to_numpy(float) for s in syms])
    cols = T["sym"].map(col).to_numpy()
    rows = T["j"].to_numpy(int)
    return fwd_window(H, rows, cols, k), fwd_window(L, rows, cols, k)


# ── assembly ─────────────────────────────────────────────────────────────────────────────────────────────
def load_bars(cache: Path, syms) -> dict[str, pd.DataFrame]:
    out = {}
    for s in syms:
        p = cache / f"{s}.csv.gz"
        if p.exists():
            out[s] = pd.read_csv(p, index_col="date")
    return out


def radar_trades(cache: Path, out: Path, names: list[str], rebuild=False):
    tp = out / "radar_trades_late.pkl"
    bars = load_bars(cache, names)
    spy = pd.read_csv(cache / "SPY.csv.gz", index_col="date")
    cal = spy.index[spy.index >= BARS_FROM]
    if tp.exists() and not rebuild:
        return pd.read_pickle(tp), bars, cal
    F = {k: pd.DataFrame({s: b[k] for s, b in bars.items()}).reindex(cal) for k in
         ("open", "high", "low", "close", "volume")}
    C = F["close"]
    sel = pd.DataFrame(True, index=C.index, columns=["ALL"])
    S, A = aps.build_sets(F, {s: "ALL" for s in C.columns}, sel, None)
    S = {k: S[k] for k in ("base", *RADAR_LISTS)}
    start = int(np.searchsorted(cal, TRADES_FROM))
    T = aps.build_trades(F, S, A, start)
    T = T[T[list(RADAR_LISTS)].any(axis=1) & T["setup"].isin(agm.SETUPS)].reset_index(drop=True)
    T["date"] = [cal[j] for j in T["j"]]
    T = T.drop(columns=["j"])
    T.to_pickle(tp)
    return T, bars, cal


def rows_for(T: pd.DataFrame, P: pd.DataFrame, conds, list_name: str, span_months: int, H=None, L=None) -> list:
    rows = []
    years = T["year"].to_numpy()
    dates = T["date"].to_numpy()
    for setup in agm.SETUPS:
        s = T["setup"].to_numpy() == setup
        for ex in agm.EXITS:
            r = T[ex].to_numpy(float)
            allm = s & np.isfinite(r)
            exn = ex[2:]
            for cname in ("ALL", *conds):
                m = allm if cname == "ALL" else allm & P[cname].to_numpy(bool)
                off = allm & ~m
                row = {"list": list_name, "setup": setup, "exit": ex, "cond": cname,
                       "on": agm.ev_row(r[m], years[m], dates[m], HALF_SPLIT),
                       "rest": None if cname == "ALL" else {
                           "n": int(off.sum()), "mean": float(r[off].mean()) if off.any() else np.nan}}
                if cname == "ALL" or cname in HEADLINES:
                    if m.sum():
                        row["dd"] = summed_r_drawdown(r[m], dates[m])
                        row["per_month"] = months_per_trade(pd.Series(dates[m]), span_months)
                        mae = T[f"mae_r_{exn}"].to_numpy(float)[m]
                        row["mae_hold"] = {"mean_r": float(np.nanmean(mae)), "median_r": float(np.nanmedian(mae)),
                                           "mean_atr": float(np.nanmean(T[f"mae_atr_{exn}"].to_numpy(float)[m])),
                                           "hold_median": float(np.nanmedian(T[f"held_{exn}"].to_numpy(float)[m]))}
                        if H is not None:
                            ex20 = excursions(H[m], L[m], T["entry"].to_numpy(float)[m], T["atr"].to_numpy(float)[m])
                            row["window20"] = {d: {k: v[k] for k in ("n", "mfe_atr", "mae_atr", "e_ratio")}
                                               for d, v in ex20["by_day"].items() if d in (5, 10, 20)}
                rows.append(row)
    return rows


def by_year_rows(T: pd.DataFrame, P: pd.DataFrame, list_name: str) -> list:
    """Per year: the rule's n and R next to the list's R that year, and the rule's R without its best trade."""
    out = []
    for setup in agm.SETUPS:
        for ex in agm.EXITS:
            d = T[(T.setup == setup) & T[ex].notna()]
            base = d.groupby("year")[ex].mean()
            for cname in HEADLINES:
                m = P.loc[d.index, cname].to_numpy(bool)
                g = d[m]
                if g.empty:
                    continue
                r = g[ex].to_numpy(float)
                top = g.loc[g[ex].idxmax()]
                yrs = {int(y): {"n": int(len(x)), "rule": float(x.mean()), "list": float(base.get(y, np.nan))}
                       for y, x in g.groupby("year")[ex]}
                out.append({"list": list_name, "setup": setup, "exit": ex, "cond": cname, "years": yrs,
                            "below_list": sum(v["rule"] < v["list"] for v in yrs.values()), "n_years": len(yrs),
                            "best": {"sym": top["sym"], "date": top["date"], "r": float(top[ex])},
                            "mean_without_best": float((r.sum() - r.max()) / (len(r) - 1)) if len(r) > 1 else np.nan})
    return out


def robust_rows(T: pd.DataFrame, P: pd.DataFrame, list_name: str) -> list:
    out = []
    for setup in agm.SETUPS:
        for ex in agm.EXITS:
            d = T[(T.setup == setup) & T[ex].notna()].copy()
            d["r"] = d[ex]
            d["date"] = pd.to_datetime(d["date"])
            Pp = P.loc[d.index]
            for cname in HEADLINES:
                m = Pp[cname]
                if m.sum() == 0:
                    continue
                s = rc.suite(d, m)
                out.append({"list": list_name, "setup": setup, "exit": ex, "cond": cname, "suite": s,
                            "line": rc.fmt(f"{list_name} {setup} {ex} {cname}", s)})
    return out


def fmt_row(row) -> str:
    on = row["on"]
    if not on or on.get("n", 0) == 0:
        return f"| {row['cond']} | 0 |" + " |" * 12
    f = agm._f
    rest = "" if not row.get("rest") else f"{f(row['rest']['mean'])} ({row['rest']['n']:,})"
    mae = row.get("mae_hold", {})
    w20 = row.get("window20", {}).get(20, {})
    dd = row.get("dd", {})
    pm = row.get("per_month", {})
    extra = (f"{f(mae.get('mean_atr'))} | {f(w20.get('e_ratio'), sign=False)} | {f(dd.get('max_dd'), 1)} | "
             f"{f(pm.get('per_active_month'), 1, sign=False)} / {f(pm.get('per_span_month'), 1, sign=False)}") if mae else " | | | "
    return (f"| {row['cond']} | {on['n']:,} | {f(on['mean'])} | {f(on['per_date'])} | {on['win'] * 100:.0f}% | "
            f"{f(on['avg_win'])} / {f(on['avg_loss'])} | {on['share_10r'] * 100:.1f}% | {f(on['h1'])} / {f(on['h2'])} | "
            f"{on['years_pos']} | {f(on['worst_year'])} ({on['worst_year_at']}) | {on['streak']} | {rest} | {extra} |")


HDR = ("| condition (prior close) | n | R/trade | per-date R | win | avg win / loss | 10R+ | 2017-21 / 2022-26 | "
       "years + | worst year | losing run | rest R (n) | MAE mean (ATR) | E-ratio 20d | summed-R max DD | "
       "trades a month (active / span) |\n|" + "---|" * 16)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    return o


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--breadth-dir", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rebuild", action="store_true")
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    qqq, ndx, spx, Ti = agm.load_inputs(args.breadth_dir, args.cache)
    Fm = agm.market_frame(qqq, ndx, spx)
    D = overheat_conditions(Fm)
    conds = list(D.columns)
    res = {"overlap_sessions_2017": {
        k: overlap(D.loc[D.index >= TRADES_FROM, LATE], D.loc[D.index >= TRADES_FROM, k])
        for k in ("twin QQQ RSI>70 & no 8% dd 120", "twin QQQ >=3 ATR & no 8% dd 120", "twin no 8% dd 120")},
        "session_share_2017": {k: float(D.loc[D.index >= TRADES_FROM, k].mean() * 100) for k in conds},
        "session_share_2005": {k: float(D.loc[D.index >= agm.START, k].mean() * 100) for k in conds}}

    names = list(json.loads((Path(__file__).resolve().parent.parent / "data/themes/radar_recent.json").read_text())["names"])
    Tr, rbars, rcal = radar_trades(args.cache, args.out, names, args.rebuild)
    print(f"radar trades {len(Tr):,}", flush=True)
    Tr = path_facts(Tr, rbars, rcal, MAX_HOLD)
    lists = {}
    for ln in RADAR_LISTS:
        t = Tr[Tr[ln]].reset_index(drop=True)
        lists[ln.replace("live_rs_", "radar_")] = (t, rbars, rcal)
    ibars = load_bars(args.cache, Ti["sym"].unique())
    ical = pd.read_csv(args.cache / "SPY.csv.gz", index_col="date").index
    ical = ical[ical >= "2000-01-01"]
    Ti = path_facts(Ti, ibars, ical, INDEX_MAX_HOLD)
    lists["index_top20_2017"] = (Ti[Ti["date"] >= TRADES_FROM].reset_index(drop=True), ibars, ical)
    lists["index_top20_2005"] = (Ti, ibars, ical)

    res["recompute_check"] = {}
    all_rows, all_robust, all_years = [], [], []
    for ln, (t, bars, cal) in lists.items():
        t = t.copy()
        t["year"] = pd.Series(t["date"]).str[:4].astype(int)
        for ex in ("ema21", "sma50"):
            diff = (t[f"rr_{ex}"] - t[f"r_{ex}"]).abs()
            bad = float((diff > 1e-6).mean())
            res["recompute_check"][f"{ln} {ex}"] = {"n": int(len(t)), "share_off": bad,
                                                     "max_abs": float(diff.max())}
            if bad > 0.001:
                raise SystemExit(f"recomputed R differs on {bad:.2%} of {ln} {ex} trades")
        P = agm.prior_values(D, t["date"]).fillna(False).astype(bool)
        P.index = t.index
        H, L = window_hl(t, bars, cal)
        span = pd.Period(t["date"].max(), "M") - pd.Period(t["date"].min(), "M")
        all_rows += rows_for(t, P, conds, ln, int(span.n) + 1, H, L)
        all_robust += robust_rows(t, P, ln)
        all_years += by_year_rows(t, P, ln)
        print(f"{ln}: {len(t):,} trades", flush=True)
    res["rows"] = all_rows
    res["by_year"] = all_years
    res["robust"] = [{k: v for k, v in r.items() if k != "line"} | {"line": r["line"]} for r in all_robust]
    (args.out / "late_overheat.json").write_text(json.dumps(_clean(res), separators=(",", ":")))

    md = ["# Late overheat on the app's list (BREADTH-LATE-OVERHEAT-CHECK)", "",
          "Generated by `scripts/analyze_late_overheat.py`. Condition read at the prior session's close. "
          "2017-21 / 2022-26 = halves (radar and index_top20_2017; index_top20_2005 splits 2005-21 / 2022-26). "
          "MAE mean = worst low after the entry bar while in the trade (a stop fill counts as the fill), in ATR; its median in R is -1.0 for nearly every row because losers stop at about -1R. E-ratio 20d = mean MFE / mean "
          "|MAE| in ATR over the 20 sessions after entry. Summed-R max DD = deepest fall of the running sum of R "
          "in entry order. Trades / active month = trades / months with at least one such trade.", "",
          "## Session overlap since 2017 (late overheat vs each twin)", "", "```",
          json.dumps(_clean(res["overlap_sessions_2017"]), indent=1), "```", "",
          "## Share of sessions on since 2017 (%)", "", "```",
          json.dumps({k: round(v, 1) for k, v in res["session_share_2017"].items()}, indent=1), "```", ""]
    for ln in lists:
        for ex in agm.EXITS:
            for setup in agm.SETUPS:
                md += [f"## {ln}: {setup}, exit {ex}", "", HDR]
                md += [fmt_row(r) for r in all_rows if r["list"] == ln and r["setup"] == setup and r["exit"] == ex]
                md.append("")
    md += ["## By year (rule R and n vs the list's R that year; best trade; rule R without it)", ""]
    for y in all_years:
        yy = "; ".join(f"{k} {v['rule']:+.2f} ({v['n']}) vs {v['list']:+.2f}" for k, v in sorted(y["years"].items()))
        md.append(f"- {y['list']} {y['setup']} {y['exit']} {y['cond']}: below the list in {y['below_list']}/{y['n_years']} "
                  f"years; best {y['best']['sym']} {y['best']['date']} {y['best']['r']:+.1f}R, without it "
                  f"{y['mean_without_best']:+.3f}R. {yy}")
    md.append("")
    md += ["## Robustness (robustness_cuts.suite; base = all trades of the list, setup and exit)", "", "```"]
    md += [r["line"] for r in all_robust]
    md += ["```", "", "## Recompute check (R rebuilt from bars vs the list builder's R)", "", "```",
           json.dumps(_clean(res["recompute_check"]), indent=1), "```", ""]
    (args.out / "late_overheat.md").write_text("\n".join(md))
    print("\n".join(md[:40]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
