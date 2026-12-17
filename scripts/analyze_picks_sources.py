"""analyze_picks_sources.py — which stocks should reach Picks? (research only, PICKS-SOURCES)

Owner ask (2026-12-16): bring Picks up to date with what the app now finds elsewhere (Themes →
Leaders, RS rating, RS line, radar bursts), think bottom-up as well as top-down, and say what to
add and what to trim.

Picks today is top-down only: ~27 industries chosen from Finviz group data (selector v6: rotation
14 by regime_short_long, sustained leaders 6+1, emerging/accel 1 each, all_green 4), then every
$2B+ / 100K-share stock in them within 20% of its 52-week high. A leader in an unselected
industry never reaches Picks. On 2026-12-15, 209 of 248 stocks passing the full trend template
with RS >= 80 were not in Picks.

This study scores stock SETS on the same managed trades, 10 years of Yahoo daily bars for the
radar universe (~2,300 $1B+ names, today's member lists = survivorship):

- trades: every setup trigger from analyze_radar_stages.setup_triggers (prior-day-high break,
  undercut & rally of the prior low / 10 EMA / 21 EMA / 50 SMA), stop on, exit on a close below
  the 21 EMA or the 50 SMA (both scored), uncapped R after SLIPPAGE_ATR per side. Every trigger
  is its own trade (working agreement rules 6-7).
- set membership is decided at the close BEFORE the entry day (no look-ahead).
- every set gets the same Focus-style gate at that close: 0 < (close - SMA50) / ATR <= 4
  (the app's R1/R5), $15M+/day, within 20% of the 52-week closing high (the screener's
  ta_highlow52w_a20h, on closes).
- group selection is a PROXY of selector v6 built from the same bars, because Finviz group data
  starts mid-2026: per industry, a median-member basket index; regime = mean percentile of the
  1W/1M returns minus mean percentile of 3M/6M/1Y (regime_short_long's buckets); top
  ROTATION_N by regime ∪ top LEADERS_N by sustained 1M/3M/6M percentile ∪ top ALL_GREEN_N among
  groups up over 1W/1M/3M/6M.

Sets (all after the gate): base (every gated stock = control), picks (in a proxy-selected
group), outside (not), leaders = trend template 8/8 and RS >= LEADER_RS, leaders_out (the
bottom-up additions), leaders_out_top (the LEADER_CAP highest-RS of those per day: what a
scrape budget could carry), rsl / rsl_out (RS line vs SPY at a 252-session high), picks_tt_weak
(picks with <= WEAK_TT_MAX template criteria: trim candidates), picks_tt8, picks_rs_low (picks
with RS < LOW_RS).

Output per set: trades, expectancy, win %, avg win/loss, 5R+/10R+ share, expectancy by year and
the number of years it beat base that year; also a per-date mean (each date counts once) and the
real 2026 Picks history check (--picks).

Usage:
    python scripts/analyze_picks_sources.py --bars-cache DIR [--range 10y] [--json OUT] [--picks]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from price_history import yahoo_symbol  # noqa: E402
from theme_radar import fetch_one, load_baskets, rs_line_flags, trend_template  # noqa: E402
from analyze_radar_tails import atr, ohlc_from_chart  # noqa: E402
from analyze_radar_stages import (SLIPPAGE_ATR, exit_trade, load_bars, next_below,  # noqa: E402
                                  r_stats, setup_triggers)

# ── Research constants (README § Picks sources study; change and re-run) ───
WARMUP = 280            # sessions before the first scored entry (template needs 253 + 21)
MIN_DOLLAR_VOL_M = 15.0  # gate: 20-day average $ volume ($M/day), same floor as the stages study
NEAR_HIGH_PCT = 20.0    # gate: within this % of the 52-week closing high (screener a20h)
EXT_MAX_ATR = 4.0       # gate: (close - SMA50) / ATR at most this (Focus ATR_EXT_ACTIONABLE)
ROTATION_N = 14         # proxy selector: ROTATION_SLOTS
LEADERS_N = 7           # proxy selector: LEADER_SS_SLOTS + LEADER_MC_SLOTS
ALL_GREEN_N = 4         # proxy selector: ALL_GREEN_SLOTS
MIN_GROUP_NAMES = 5     # industries with fewer priced members are skipped in the proxy
LEADER_RS = 80          # leaders: template 8/8 and RS rating at least this
LEADER_CAP = 20         # leaders_out_top: this many outside leaders per day, highest RS first
WEAK_TT_MAX = 5         # picks_tt_weak: at most this many of the 8 template criteria met
LOW_RS = 50             # picks_rs_low: RS rating under this
EXITS = ("ema21", "sma50")
RET_WINDOWS = {"w": 5, "m": 21, "q": 63, "h": 126, "y": 252}


# ── Pure pieces ────────────────────────────────────────────────────────────
def basket_returns(C: pd.DataFrame, mem: dict[str, list[str]]) -> dict[str, pd.DataFrame]:
    """PURE. Median-member basket index per group → {window key: % return over the window}."""
    dr = C.pct_change(fill_method=None)
    idx = pd.DataFrame({g: (1 + dr[c].median(axis=1).fillna(0)).cumprod() for g, c in mem.items()})
    return {k: (idx / idx.shift(n) - 1) * 100 for k, n in RET_WINDOWS.items()}


def proxy_selection(R: dict[str, pd.DataFrame], rotation_n=ROTATION_N, leaders_n=LEADERS_N,
                    all_green_n=ALL_GREEN_N) -> pd.DataFrame:
    """PURE. Boolean frame (sessions x groups): selected by the v6 proxy that session."""
    P = {k: v.rank(axis=1, pct=True) for k, v in R.items()}
    regime = (P["w"] + P["m"]) / 2 - (P["q"] + P["h"] + P["y"]) / 3
    sustained = (P["m"] + P["q"] + P["h"]) / 3
    momentum = (P["w"] + P["m"] + P["q"] + P["h"] + P["y"]) / 5
    green = (R["w"] > 0) & (R["m"] > 0) & (R["q"] > 0) & (R["h"] > 0)
    rot = regime.rank(axis=1, ascending=False, method="first") <= rotation_n
    lead = sustained.rank(axis=1, ascending=False, method="first") <= leaders_n
    ag = momentum.where(green & ~rot & ~lead).rank(axis=1, ascending=False, method="first") <= all_green_n
    return (rot | lead | ag) & regime.notna()


def top_n_per_row(score: pd.DataFrame, mask: pd.DataFrame, n: int) -> pd.DataFrame:
    """PURE. Within `mask`, the n highest `score` per session (ties by column order)."""
    return score.where(mask).rank(axis=1, ascending=False, method="first") <= n


def build_sets(F, mem_of: dict[str, str], sel: pd.DataFrame, spy_close: pd.Series | None):
    """Stock sets per session (sessions x tickers, bool), all after the gate."""
    C, H, L, V = F["close"], F["high"], F["low"], F["volume"]
    A = atr(H, L, C)
    s50 = C.rolling(50, min_periods=50).mean()
    dv = (C * V).rolling(20, min_periods=20).mean() / 1e6
    tt = trend_template(C)
    ext = (C - s50) / A
    gate = (ext > 0) & (ext <= EXT_MAX_ATR) & (dv >= MIN_DOLLAR_VOL_M) & (tt["h52"] >= -NEAR_HIGH_PCT)
    cols = [s for s in C.columns if s in mem_of]
    in_sel = pd.DataFrame({s: sel[mem_of[s]] if mem_of[s] in sel.columns else False for s in cols},
                          index=C.index).reindex(columns=C.columns).fillna(False).astype(bool)
    has_group = pd.Series({s: s in mem_of and mem_of[s] in sel.columns for s in C.columns})
    gate = gate & has_group.reindex(C.columns).values
    rs, met = tt["rs"], tt["met"]
    leaders = gate & tt["tt"] & (rs >= LEADER_RS)
    picks, outside = gate & in_sel, gate & ~in_sel
    S = {"base": gate, "picks": picks, "outside": outside, "leaders": leaders,
         "leaders_in": leaders & in_sel, "leaders_out": leaders & ~in_sel,
         "leaders_out_top": top_n_per_row(rs, leaders & ~in_sel, LEADER_CAP),
         "picks_tt8": picks & tt["tt"], "picks_tt_weak": picks & (met <= WEAK_TT_MAX),
         "picks_rs_low": picks & (rs < LOW_RS)}
    S["picks_plus_top"] = S["picks"] | S["leaders_out_top"]
    # controls: is it the high RS or being outside the selected groups?
    S["leaders_top"] = top_n_per_row(rs, leaders, LEADER_CAP)
    S["leaders_in_top"] = top_n_per_row(rs, leaders & in_sel, LEADER_CAP)
    S["base_rs_top"] = top_n_per_row(rs, gate, LEADER_CAP)
    S["picks_rs_top"] = top_n_per_row(rs, picks, LEADER_CAP)
    S["leaders_out_top10"] = top_n_per_row(rs, leaders & ~in_sel, LEADER_CAP // 2)
    S["leaders_out_top40"] = top_n_per_row(rs, leaders & ~in_sel, LEADER_CAP * 2)
    S["leaders_out_rs95"] = leaders & ~in_sel & (rs >= 95)
    # Deployment replica: the picks run reads the radar file from the session before (the radar
    # runs after picks), pre-filters only on what that file carries (52-week distance, $ volume,
    # close above the 50 SMA), takes the top N by RS, and the extension gate applies afterwards
    # (Focus). So: rank on yesterday's facts, score with today's gate.
    pre = ((C > s50) & (dv >= MIN_DOLLAR_VOL_M) & (tt["h52"] >= -NEAR_HIGH_PCT)).shift(1, fill_value=False)
    rs_lag = rs.shift(1)
    for n in (LEADER_CAP, LEADER_CAP + 10):
        S[f"live_rs_top{n}"] = top_n_per_row(rs_lag, pre.astype(bool), n) & gate
    rl = rs_line_flags(C, spy_close, tt["nh"], tt["tt_ok"])
    if rl:
        S["rsl"] = gate & rl["rsl"]
        S["rsl_out"] = S["rsl"] & ~in_sel
        S["rsl_before_price"] = gate & rl["rslp"]
    return {k: v.fillna(False).astype(bool) for k, v in S.items()}, A


def build_trades(F, S: dict[str, pd.DataFrame], A: pd.DataFrame, start: int) -> pd.DataFrame:
    """One row per setup trigger whose prior close is in `base`; a bool column per set."""
    C = F["close"]
    e10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
    e21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
    s50 = C.rolling(50, min_periods=50).mean()
    names = list(S)
    Sv = {k: v.to_numpy() for k, v in S.items()}
    out = {k: [] for k in ["sym", "j", "setup", "stop_atr", *(f"r_{x}" for x in EXITS), *names]}
    for ci, s in enumerate(C.columns):
        base = Sv["base"][:, ci]
        if not base.any():
            continue
        o, h, l, c = (F[k][s].to_numpy() for k in ("open", "high", "low", "close"))
        a = A[s].to_numpy()
        mas = {"ema21": e21[s].to_numpy(), "sma50": s50[s].to_numpy()}
        nbs = {k: next_below(c, v) for k, v in mas.items()}
        trig = setup_triggers(o, h, l, c, e10[s].to_numpy(), mas["ema21"], mas["sma50"])
        for setup, (idx, ent, stp) in trig.items():
            for j, en, st in zip(idx, ent, stp):
                p = j - 1
                if j < start or p < 0 or not base[p] or not (a[p] > 0):
                    continue
                slip = SLIPPAGE_ATR * a[p]
                risk = en + slip - st
                if not (risk > 0):
                    continue
                out["sym"].append(s); out["j"].append(j); out["setup"].append(setup)  # noqa: E702
                out["stop_atr"].append((en - st) / a[p])
                for ex in EXITS:
                    px, _ = exit_trade(j, en, st, o, l, c, nbs[ex], check_entry_day=(setup == "pdh"))
                    out[f"r_{ex}"].append((px - slip - (en + slip)) / risk if not np.isnan(px) else np.nan)
                for k in names:
                    out[k].append(bool(Sv[k][p, ci]))
    return pd.DataFrame(out)


def summarize(T: pd.DataFrame, dates: pd.DatetimeIndex, names, rcol="r_ema21") -> dict:
    """PURE-ish. Per set: pooled R stats, per-date mean, by year, years beating base."""
    T = T.assign(year=[dates[j].year for j in T["j"]], date=[dates[j] for j in T["j"]])
    base_year = T.groupby("year")[rcol].mean()
    res = {}
    for k in names:
        sub = T[T[k]]
        if not len(sub):
            res[k] = {"trades": 0}
            continue
        st = r_stats(sub[rcol].to_numpy(), sub["date"].to_numpy())
        per_date = sub.groupby("date")[rcol].mean()
        by_year = sub.groupby("year")[rcol].agg(["mean", "size"])
        st["per_date_mean"] = round(float(per_date.mean()), 3)
        st["dates"] = int(len(per_date))
        st["trades_per_date"] = round(len(sub) / max(1, len(per_date)), 1)
        st["by_year"] = {int(y): [round(float(r["mean"]), 3), int(r["size"])] for y, r in by_year.iterrows()}
        st["years_beat_base"] = int(sum(by_year["mean"][y] > base_year[y] for y in by_year.index))
        st["years"] = int(len(by_year))
        st["ge10R_by_year"] = {int(y): round(float((g[rcol] >= 10).mean() * 100), 2)
                               for y, g in sub.groupby("year")}
        res[k] = st
    return res


def set_sizes(S: dict[str, pd.DataFrame], start: int) -> dict:
    """PURE. Median stocks per session in each set (scored span)."""
    return {k: float(v.iloc[start:].sum(axis=1).median()) for k, v in S.items()}


# ── Real 2026 Picks check ──────────────────────────────────────────────────
def real_picks_mask(C: pd.DataFrame) -> pd.DataFrame:
    """Sessions x tickers: the ticker was in that date's real Picks (history files)."""
    from picks_config import PICKS_HISTORY_DIR
    from picks_store import load_history_df
    h = load_history_df(PICKS_HISTORY_DIR, usecols=["date", "ticker"]).dropna()
    h["sym"] = h["ticker"].map(yahoo_symbol)
    M = pd.DataFrame(False, index=C.index, columns=C.columns)
    for d, g in h.groupby("date"):
        ts = pd.Timestamp(d)
        if ts in M.index:
            cols = [s for s in g["sym"].unique() if s in M.columns]
            M.loc[ts, cols] = True
    return M


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--range", default="10y")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--trades-out", type=Path)
    ap.add_argument("--trades-in", type=Path)
    ap.add_argument("--picks", action="store_true", help="add the real 2026 Picks history as sets")
    args = ap.parse_args(argv)

    b = load_baskets()
    ind = b["industry"]
    syms = sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v})
    F = load_bars(args.bars_cache, syms, args.range)
    C = F["close"]
    mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in ind.items()}
    mem = {g: c for g, c in mem.items() if len(c) >= MIN_GROUP_NAMES}
    mem_of = {s: g for g, ss in mem.items() for s in ss}
    spy = ohlc_from_chart(fetch_one("SPY", rng=args.range, cache_dir=args.bars_cache) or {})
    spy_close = None if spy is None else spy["close"].reindex(C.index)
    sel = proxy_selection(basket_returns(C, mem))
    S, A = build_sets(F, mem_of, sel, spy_close)
    if args.picks:
        M = real_picks_mask(C)
        RP = M & S["base"]
        S["real_picks"] = RP
        S["real_leaders_out"] = S["leaders"] & ~M
        live = RP.any(axis=1)
        S["real_leaders_out"] = S["real_leaders_out"] & live.values[:, None]
        S["base_live"] = S["base"] & live.values[:, None]
    out = {"span": [str(C.index[WARMUP].date()), str(C.index[-1].date())],
           "groups": len(mem), "names": len(mem_of), "set_size_median": set_sizes(S, WARMUP)}
    if args.trades_in:
        T = pd.read_pickle(args.trades_in)
    else:
        T = build_trades(F, S, A, WARMUP)
        if args.trades_out:
            T.to_pickle(args.trades_out)
    print(f"trades {len(T):,}", flush=True)
    names = [k for k in S if k in T.columns]
    for ex in EXITS:
        out[f"sets_{ex}"] = summarize(T, C.index, names, rcol=f"r_{ex}")
    # Tape split at the prior close: SPY above its 50 SMA, and the share of names passing the
    # trend template above/below its own median over the scored span (Minervini's breadth read).
    pj = T["j"].to_numpy() - 1
    tape = {}
    if spy_close is not None:
        sp = spy_close.ffill()
        tape["spy_above_50"] = (sp > sp.rolling(50, min_periods=50).mean()).to_numpy()
    share = S["leaders"].sum(axis=1) / S["base"].sum(axis=1).replace(0, np.nan)
    tt_all = trend_template(C)["tt"].sum(axis=1)
    tape["tt_count_above_median"] = (tt_all > tt_all.iloc[WARMUP:].median()).to_numpy()
    out["tape"] = {}
    for tname, flag in tape.items():
        f = flag[pj]
        out["tape"][tname] = {side: {k: r_stats(T.loc[T[k].to_numpy() & (f == want), "r_sma50"].to_numpy())
                                     for k in ("base", "picks", "base_rs_top", "live_rs_top20", "live_rs_top30", "leaders_top", "leaders_out_top",
                                               "leaders_out_top10", "picks_rs_top")}
                              for side, want in (("on", True), ("off", False))}
    del share
    by_setup = {}
    for setup, g in T.groupby("setup"):
        by_setup[setup] = {k: r_stats(g.loc[g[k], "r_ema21"].to_numpy()) for k in
                           ("base", "picks", "leaders_out", "leaders_out_top", "picks_tt_weak")}
    out["by_setup_ema21"] = by_setup
    txt = json.dumps(out, indent=1, default=str)
    if args.json:
        args.json.write_text(txt)
    for ex in EXITS:
        print(f"\n== exit {ex}")
        print(f"{'set':22s} {'trades':>8s} {'exp':>7s} {'perdate':>7s} {'win%':>5s} {'5R+':>5s} {'10R+':>5s} {'yrs>base':>8s} {'n/day':>6s}")
        for k, v in out[f"sets_{ex}"].items():
            if not v.get("trades"):
                continue
            print(f"{k:22s} {v['trades']:8d} {v['exp_r']:7.3f} {v['per_date_mean']:7.3f} {v['win_pct']:5.1f} "
                  f"{v['ge5R']:5.2f} {v['ge10R']:5.2f} {v['years_beat_base']:>3d}/{v['years']:<4d} "
                  f"{out['set_size_median'].get(k, 0):6.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
