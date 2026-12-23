"""analyze_market_breadth.py — do index breadth washouts and thrusts time QQQ / SPY? (BREADTH-STUDY, 2026-12-21)

Research only. Owner ask (2026-12-21): mine DeanFi's advance-decline data set; starting idea =
"constituents of the QQQ under their 50 moving average … under 20, in the teens, under 10 … everything
is washed out". DeanFi publishes S&P 500 breadth only, ~1–2 years, rebuilt and revised every run, so the
test runs on our own rebuild (scripts/market_breadth.py) with point-in-time members:

  * Nasdaq-100: jmccarrell/n100tickers (2003 → today), see knowledge/market-breadth-study-2026-12.md
  * S&P 500:    fja05680/sp500 sp500_ticker_start_end.csv (renamed upstream to "S&P 500 Ticker Intervals.csv" in Dec 2026) (2000 → today)
  * bars:       scripts/breadth_bars.py (Yahoo daily, split-adjusted, not dividend-adjusted)
  Delisted members Yahoo no longer serves are missing (coverage ~50% of members in 2003–08, 90%+ since
  2019): the early years lean to survivors.

Signals are MARKET events (one per episode), read at the session's close; the trade/forward window
starts at that close (no look-ahead). Each event is scored three ways:
  1. forward % return of the index ETF (QQQ for Nasdaq-100 breadth, SPY for S&P 500) over FWD_H
     sessions, vs the all-sessions baseline over the same span, + the worst low in the next 20
     sessions (MAE) and the best high (MFE);
  2. a managed ETF trade in R: entry at the signal close + SLIPPAGE_ATR, stop = the lowest low of the
     last STOP_LOOKBACK sessions − STOP_BUFFER_ATR, exit at the first close below the 21 EMA after the
     ETF has closed above it at least once (EXIT_EMA), or MAX_HOLD sessions;
  3. pillar-1 notes (eval_harness.distribution) on the trade R, with years.

Constants (3-places rule):
  FWD_H            (5, 10, 20, 40, 60)  forward windows in sessions
  START            "2004-01-01"  first scored session (after the 200-day warm-up of the 2003 NDX list)
  SLIPPAGE_ATR     0.02          per side, in ATR(14), as every ledger row
  STOP_LOOKBACK    10            sessions of lows the stop sits under (the washout low)
  STOP_BUFFER_ATR  0.1           ATR under that low
  EXIT_EMA         21            trailing exit EMA
  MAX_HOLD         60            sessions
  REARM_GAP        10            a "below X" episode ends once the reading is back to X + REARM_GAP

Usage:
    python scripts/analyze_market_breadth.py --build  --breadth-dir DIR --bars-cache DIR   # panels
    python scripts/analyze_market_breadth.py --trades --breadth-dir DIR --bars-cache DIR   # stock trades
    python scripts/analyze_market_breadth.py --breadth-dir DIR --bars-cache DIR --out DIR  # index events
Rerun block: knowledge/market-breadth-study-2026-12.md § Rerun.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_breadth as mb  # noqa: E402
from eval_harness import distribution  # noqa: E402

FWD_H = (5, 10, 20, 40, 60)
START = "2004-01-01"
SLIPPAGE_ATR = 0.02
STOP_LOOKBACK = 10
STOP_BUFFER_ATR = 0.1
EXIT_EMA = 21
MAX_HOLD = 60
REARM_GAP = 10


def load_etf(cache: Path, sym: str) -> pd.DataFrame:
    df = pd.read_csv(cache / f"{sym}.csv.gz", index_col="date")
    pc = df["close"].shift(1)
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    df["atr"] = tr.rolling(14, min_periods=14).mean()
    df["ema21"] = df["close"].ewm(span=EXIT_EMA, adjust=False).mean()
    df["sma200"] = df["close"].rolling(200, min_periods=200).mean()
    return df


def forward(etf: pd.DataFrame, dates) -> pd.DataFrame:
    """PURE-ish. Forward close-to-close % returns, MAE/MFE over 20 sessions, per signal date."""
    c = etf["close"].to_numpy()
    lo, hi = etf["low"].to_numpy(), etf["high"].to_numpy()
    pos = {d: i for i, d in enumerate(etf.index)}
    rows = []
    for d in dates:
        i = pos.get(d)
        if i is None:
            continue
        r = {"date": d, "close": c[i], "above200": bool(c[i] > etf["sma200"].iat[i])}
        for h in FWD_H:
            r[f"f{h}"] = (c[i + h] / c[i] - 1) * 100 if i + h < len(c) else np.nan
        if i + 20 < len(c):
            r["mae20"] = (lo[i + 1:i + 21].min() / c[i] - 1) * 100
            r["mfe20"] = (hi[i + 1:i + 21].max() / c[i] - 1) * 100
        rows.append(r)
    return pd.DataFrame(rows)


def managed_trade(etf: pd.DataFrame, d) -> dict | None:
    """PURE-ish. One managed ETF trade from the close of `d` (see module docstring)."""
    idx = etf.index
    i = idx.get_loc(d)
    a = etf["atr"].iat[i]
    if not np.isfinite(a) or i < STOP_LOOKBACK:
        return None
    entry = etf["close"].iat[i] + SLIPPAGE_ATR * a
    stop = etf["low"].iloc[i - STOP_LOOKBACK + 1:i + 1].min() - STOP_BUFFER_ATR * a
    risk = entry - stop
    if risk <= 0:
        return None
    o, lo, c, e = (etf[k].to_numpy() for k in ("open", "low", "close", "ema21"))
    armed = c[i] > e[i]
    for j in range(i + 1, min(i + MAX_HOLD, len(c) - 1) + 1):
        if lo[j] <= stop:
            px = min(o[j], stop) - SLIPPAGE_ATR * a
            return {"r": (px - entry) / risk, "exit": "stop", "hold": j - i, "risk_atr": risk / a}
        if armed and c[j] < e[j]:
            return {"r": (c[j] - SLIPPAGE_ATR * a - entry) / risk, "exit": "ema21", "hold": j - i,
                    "risk_atr": risk / a}
        if c[j] > e[j]:
            armed = True
    j = min(i + MAX_HOLD, len(c) - 1)
    if j == len(c) - 1 and j < i + MAX_HOLD:
        return {"r": (c[j] - entry) / risk, "exit": "open", "hold": j - i, "risk_atr": risk / a}
    return {"r": (c[j] - SLIPPAGE_ATR * a - entry) / risk, "exit": "time", "hold": j - i, "risk_atr": risk / a}


def signals(B: pd.DataFrame) -> dict[str, pd.Series]:
    """PURE. Named boolean event series from one breadth panel."""
    s: dict[str, pd.Series] = {}
    p50, p20, p200 = B["pct_above_50"], B["pct_above_20"], B["pct_above_200"]
    for x in (25, 20, 15, 10):
        s[f"p50_below_{x}"] = mb.first_cross_below(p50, x, x + REARM_GAP)
        s[f"p50_turn_{x}_up5"] = mb.recovery_cross(p50, x, x + 5)
        s[f"p50_turn_{x}_up10"] = mb.recovery_cross(p50, x, x + 10)
    for x in (15, 10, 5):
        s[f"p20_below_{x}"] = mb.first_cross_below(p20, x, x + REARM_GAP)
        s[f"p20_turn_{x}_up15"] = mb.recovery_cross(p20, x, x + 15)
    for x in (30, 20):
        s[f"p200_below_{x}"] = mb.first_cross_below(p200, x, x + REARM_GAP)
    s["zweig_thrust"] = mb.zweig_thrust(B["zweig_ema"])
    # Thrust in the 50-day share: from under 20 to over 60 within 15 sessions (our definition).
    lowpt = (p50 < 20).rolling(15, min_periods=1).max().astype(bool)
    s["p50_thrust_20_60"] = mb.first_cross_below(-p50, -60, -50) & lowpt
    s["new_low_over_20pct"] = mb.first_cross_below(-B["pct_new_low"], -20, -10)
    if "upvol_pct" in B:
        down90 = (B["upvol_pct"] < 10) & (B["adv_pct"] < 10)
        up90 = (B["upvol_pct"] > 90) & (B["adv_pct"] > 90)
        s["down90_day"] = down90 & ~down90.shift(1, fill_value=False)
        s["up90_after_down90"] = up90 & down90.rolling(20, min_periods=1).max().shift(1, fill_value=0).astype(bool)
    mc = B["mcclellan"]
    s["mcclellan_below_-80"] = mb.first_cross_below(mc, -80, -20)
    # Tops / overheat
    for x in (85, 90):
        s[f"p50_above_{x}"] = mb.first_cross_below(-p50, -x, -(x - REARM_GAP))
    return s


def evaluate(B: pd.DataFrame, etf: pd.DataFrame, start=START) -> dict:
    B = B[B.index >= start]
    allf = forward(etf, [d for d in B.index if d in etf.index])
    base = {f"f{h}": float(allf[f"f{h}"].mean()) for h in FWD_H}
    base.update({f"up{h}": float((allf[f"f{h}"] > 0).mean() * 100) for h in FWD_H})
    base["mae20"] = float(allf["mae20"].mean())
    # Baseline managed trade: every 5th session (to keep it cheap), same rules.
    bt = [managed_trade(etf, d) for d in list(B.index)[::5] if d in etf.index]
    bt = [t for t in bt if t]
    base["managed"] = distribution(np.array([t["r"] for t in bt]))
    out = {"baseline": base, "signals": {}}
    for name, ev in signals(B).items():
        dts = [d for d in ev[ev].index if d in etf.index]
        if not dts:
            out["signals"][name] = {"n": 0}
            continue
        F = forward(etf, dts)
        tr = [(d, managed_trade(etf, d)) for d in dts]
        tr = [(d, t) for d, t in tr if t]
        r = np.array([t["r"] for _, t in tr])
        yrs = np.array([int(d[:4]) for d, _ in tr])
        res = {"n": len(dts), "dates": dts}
        for h in FWD_H:
            v = F[f"f{h}"].dropna()
            res[f"f{h}"] = float(v.mean()) if len(v) else None
            res[f"med{h}"] = float(v.median()) if len(v) else None
            res[f"up{h}"] = float((v > 0).mean() * 100) if len(v) else None
            res[f"ex{h}"] = float(v.mean() - base[f"f{h}"]) if len(v) else None
        res["mae20"] = float(F["mae20"].mean()) if F["mae20"].notna().any() else None
        res["mfe20"] = float(F["mfe20"].mean()) if F["mfe20"].notna().any() else None
        res["above200_share"] = float(F["above200"].mean() * 100)
        if len(r):
            res["managed"] = distribution(r, years=yrs, min_half=10)  # our choice: few events per half
            res["trades"] = [{"date": d, **{k: (round(v, 3) if isinstance(v, float) else v)
                                            for k, v in t.items()}} for d, t in tr]
        res["events"] = F.round(3).to_dict(orient="records")
        out["signals"][name] = res
    return out


def events_markdown(res: dict, uni: str, etf_sym: str) -> str:
    """PURE. One table per universe: every signal's forward excess % (vs all sessions), share up at 20
    sessions, MAE20, and the managed ETF trade's EV notes."""
    b = res["baseline"]
    m = b["managed"]
    lines = [f"## {uni.upper()} breadth → {etf_sym} ({START} on)", "",
             f"Baseline (all sessions): {etf_sym} +{b['f5']:.2f} / +{b['f10']:.2f} / +{b['f20']:.2f} / "
             f"+{b['f40']:.2f} / +{b['f60']:.2f}% over 5/10/20/40/60 sessions, up at 20 = {b['up20']:.0f}%, "
             f"MAE20 {b['mae20']:.2f}%; managed trade every 5th session n {m['n']}, {m['mean']:+.2f}R, "
             f"win {m['win'] * 100:.0f}%.", "",
             "| signal | events | excess 5 / 10 / 20 / 40 / 60 (pp) | up at 20 | MAE20 | MFE20 | managed n | R | win | "
             "avg win / loss | h1 / h2 | years + |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, s in res["signals"].items():
        if not s.get("n"):
            lines.append(f"| {name} | 0 | | | | | | | | | | |")
            continue
        g = s.get("managed") or {}

        def f(x, fmt="{:+.2f}"):
            return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else fmt.format(x)
        ex = " / ".join(f(s.get(f"ex{h}")) for h in FWD_H)
        lines.append(f"| {name} | {s['n']} | {ex} | {f(s.get('up20'), '{:.0f}%')} | {f(s.get('mae20'), '{:.1f}%')} | "
                     f"{f(s.get('mfe20'), '{:.1f}%')} | {g.get('n', '')} | {f(g.get('mean'))} | "
                     f"{f(g.get('win', np.nan) * 100 if g else None, '{:.0f}%')} | "
                     f"{f(g.get('avg_win'))} / {f(g.get('avg_loss'))} | {f(g.get('h1'))} / {f(g.get('h2'))} | "
                     f"{g.get('years_pos', '')} |")
    return "\n".join(lines) + "\n"


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 4)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


ROOT = Path(__file__).resolve().parent.parent
MEMBER_FILES = {"ndx": (ROOT / "data/market/ndx_membership.csv", "2003-01-02"),
                "spx": (ROOT / "data/market/sp500_membership.csv", "2000-01-03")}


def _intervals(path: Path) -> pd.DataFrame:
    iv = pd.read_csv(path, dtype=str).fillna("")[["ticker", "start_date", "end_date"]]
    iv["ticker"] = iv["ticker"].str.replace(".", "-", regex=False)
    return iv


def _wide(cache: Path, syms) -> dict[str, pd.DataFrame]:
    fr = {s: pd.read_csv(cache / f"{s}.csv.gz", index_col="date") for s in syms if (cache / f"{s}.csv.gz").exists()}
    idx = sorted(set().union(*(f.index for f in fr.values())))
    return {k: pd.DataFrame({s: f[k] for s, f in fr.items()}).reindex(idx) for k in ("close", "high", "low", "volume")}


def build_panels(cache: Path, out_dir: Path) -> None:
    """Point-in-time breadth panels → out_dir/breadth_{ndx,spx}.csv (+ members, coverage columns)."""
    spy = pd.read_csv(cache / "SPY.csv.gz", index_col="date")
    for uni, (path, start) in MEMBER_FILES.items():
        iv = _intervals(path)
        dates = spy.index[spy.index >= start]
        W = {k: v.reindex(dates) for k, v in _wide(cache, sorted(set(iv.ticker))).items()}
        mem_all = mb.membership_mask(iv, dates, sorted(set(iv.ticker)))
        mem = mem_all.reindex(columns=W["close"].columns, fill_value=False)
        P = mb.breadth_panel(W["close"], W["high"], W["low"], W["volume"], mem)
        P["members"] = mem_all.sum(axis=1)
        P["coverage"] = P["n"] / P["members"]
        P.index.name = "date"
        P.to_csv(out_dir / f"breadth_{uni}.csv", float_format="%.4f")
        print(uni, len(P), "sessions")


def build_trades(cache: Path, out_dir: Path) -> None:
    spy = pd.read_csv(cache / "SPY.csv.gz", index_col="date")
    dates = spy.index[spy.index >= "2003-01-02"]
    iv = pd.concat([_intervals(p) for p, _ in MEMBER_FILES.values()])
    M = mb.membership_mask(iv, dates, sorted(set(iv.ticker)))
    T = stock_trades(cache, M)
    T.to_pickle(out_dir / "stock_trades.pkl")
    print(len(T), "trades")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--breadth-dir", type=Path, required=True)
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--build", action="store_true", help="write the breadth panels and stop")
    ap.add_argument("--trades", action="store_true", help="write stock_trades.pkl and stop")
    a = ap.parse_args(argv)
    if a.build:
        build_panels(a.bars_cache, a.breadth_dir)
        return 0
    if a.trades:
        build_trades(a.bars_cache, a.breadth_dir)
        return 0
    a.out.mkdir(parents=True, exist_ok=True)
    for uni, etf_sym in (("ndx", "QQQ"), ("spx", "SPY")):
        B = pd.read_csv(a.breadth_dir / f"breadth_{uni}.csv", index_col="date")
        etf = load_etf(a.bars_cache, etf_sym)
        res = evaluate(B, etf)
        (a.out / f"events_{uni}.json").write_text(json.dumps(_clean(res), indent=1))
        (a.out / f"events_{uni}.md").write_text(events_markdown(res, uni, etf_sym))
        print(uni, "done")
    return 0



# ── Part 2: does breadth change the R of the owner's stock entries? ───────────────────────
# Stock universe = every S&P 500 / Nasdaq-100 member ON the entry date (point in time, so no name
# enters the test before it joined an index) with bars in the cache. Same trade rules as the
# PICKS-SOURCES / RS studies: Focus gate at the prior close (0 < (close − SMA50)/ATR ≤ 4, $15M+/day,
# within 20% of the 52-week closing high), top TOP_RS_N by the prior close's RS raw score (the
# radar's 12-month weighted return), entries uar_pdl (undercut & rally of the prior low, stop =
# the day's low) and pdh (prior-day-high break, stop = prior low), exits on a close below the
# 21 EMA or the 50 SMA, SLIPPAGE_ATR per side, every trigger its own trade (rules 6–7).
TOP_RS_N = 20
STOCK_START = "2005-01-01"
STOCK_MIN_DVOL_M = 15.0
GATE_EXT_MAX_ATR = 4.0
GATE_NEAR_HIGH_PCT = 20.0


def stock_trades(cache: Path, members: pd.DataFrame, start=STOCK_START) -> pd.DataFrame:
    from analyze_radar_stages import exit_trade, next_below, setup_triggers
    from theme_radar import RS_WEIGHTS, RS_WINDOWS
    syms = [s for s in members.columns if (cache / f"{s}.csv.gz").exists()]
    frames = {s: pd.read_csv(cache / f"{s}.csv.gz", index_col="date") for s in syms}
    dates = members.index
    C = pd.DataFrame({s: f["close"] for s, f in frames.items()}).reindex(dates)
    raw = sum(w * (C / C.shift(n) - 1) for n, w in zip(RS_WINDOWS, RS_WEIGHTS))
    mem = members.reindex(columns=C.columns, fill_value=False)
    rows = []
    feats = {}
    for s, f in frames.items():
        f = f.reindex(dates)
        o, h, l, c, v = (f[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
        pc = np.r_[np.nan, c[:-1]]
        tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
        a = pd.Series(tr).rolling(14, min_periods=14).mean().to_numpy()
        e10 = pd.Series(c).ewm(span=10, adjust=False, min_periods=10).mean().to_numpy()
        e21 = pd.Series(c).ewm(span=21, adjust=False, min_periods=21).mean().to_numpy()
        s50 = pd.Series(c).rolling(50, min_periods=50).mean().to_numpy()
        hi = pd.Series(c).rolling(252, min_periods=252).max().to_numpy()
        dv = pd.Series(c * v).rolling(20, min_periods=20).mean().to_numpy() / 1e6
        gate = ((c - s50) / a > 0) & ((c - s50) / a <= GATE_EXT_MAX_ATR) & (dv >= STOCK_MIN_DVOL_M) \
            & (c >= hi * (1 - GATE_NEAR_HIGH_PCT / 100))
        feats[s] = (o, h, l, c, a, e10, e21, s50, gate)
    G = pd.DataFrame({s: feats[s][8] for s in feats}, index=dates) & mem
    score = raw.where(G)
    top = score.rank(axis=1, ascending=False, method="first") <= TOP_RS_N
    top_prev = top.shift(1, fill_value=False)  # list set at the prior close
    dpos = {d: i for i, d in enumerate(dates)}
    s0 = dpos[next(d for d in dates if d >= start)]
    for s, (o, h, l, c, a, e10, e21, s50, gate) in feats.items():
        tp = top_prev[s].to_numpy()
        nb21, nb50 = next_below(c, e21), next_below(c, s50)
        for setup, (idx, entry, stop) in setup_triggers(o, h, l, c, e10, e21, s50).items():
            if setup not in ("uar_pdl", "pdh"):
                continue
            for j, en, st in zip(idx, entry, stop):
                if j < s0 or not tp[j] or not np.isfinite(a[j - 1]) or not np.isfinite(st):
                    continue
                aa = a[j - 1]
                ent = en + SLIPPAGE_ATR * aa
                risk = ent - st
                if risk <= 0:
                    continue
                r = {"date": dates[j], "sym": s, "setup": setup, "stop_atr": risk / aa}
                for ex, nb in (("ema21", nb21), ("sma50", nb50)):
                    px, k = exit_trade(j, ent, st, o, l, c, nb, max_hold=120, check_entry_day=(setup == "pdh"))
                    r[f"r_{ex}"] = (px - SLIPPAGE_ATR * aa - ent) / risk if np.isfinite(px) else np.nan
                    r[f"hold_{ex}"] = k - j
                rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    raise SystemExit(main())
