"""Divergence pivot study on 10 years of daily bars (DP-STUDY, 2026-12-16). Research only.

Reuses the RMVP-TUNE harness (`analyze_rmvp_params`: same ~2,100 tickers, Yahoo bars cleaned by
`yahoo_splits`, same `manage` exits and slippage) so results line up with that study's baselines.
Survivorship-biased like it: today's $1B+ members only. Compare setups with each other, not
with zero.

Setups (all in the same sell-off context unless named `rand_all`):
  dp          divergence -> convergence -> buy stop on the diagonal line (divergence_pivot.detect)
  price_only  same structure with the MACD conditions dropped (lower low, higher low, same line):
              does MACD add anything?
  dp_noline   DP, but buy the first prior-day-high break in the 10 sessions after convergence
              instead of waiting for the line: does the line add anything?
  rand_ctx    random RAND_SHARE of bars below the 200SMA and >= DD_MIN_PCT off the high,
              prior-day-high break next session: the plain "buy a bounce" baseline
  rand_all    random RAND_SHARE of all tradeable bars, prior-day-high break
  cont10      continuation after a DP fill: the first bar 3-40 sessions later whose low tags the
              10SMA and closes above it; buy that bar's high next session, stop its low
  rand_tag10  same 10SMA-tag rule on random bars with close > 50SMA (baseline for cont10)
Stops: conv = convergence low (his "that's your risk"); pdl = prior bar's low (tight, known at
entry); bar = signal bar low (baselines). Exits: ariel (trim 1/3 on the 3rd close, trail the
10SMA: closest to his "trailed the 10, sold 50% day 3-5"), engine, sma10 (trail the 10 only).

Usage
  python scripts/analyze_divergence_pivot.py run [--limit N] [--pairing any]
  python scripts/analyze_divergence_pivot.py report
  python scripts/analyze_divergence_pivot.py scan            # live setups as of the last bar
  python scripts/analyze_divergence_pivot.py examples META NVDA CVNA
Trades go to exports/dp_study/trades_<pairing>.csv.gz (gitignored).
"""
from __future__ import annotations

import argparse
import sys
import zlib
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_r_expectancy as A  # noqa: E402
import analyze_rmvp_params as R  # noqa: E402
import divergence_pivot as DP  # noqa: E402

OUT_DIR = R.ROOT / "exports" / "dp_study"
EXITS = ("ariel", "engine", "sma10")
MIN_DOLLAR_VOL_M = 10.0    # liquidity gate: 20-session median close x volume, $M (replaces
                           # the RMVP study's $3 price floor, which drops sell-off lows on
                           # split-adjusted prices, e.g. CVNA's Dec 2022 low is $0.71 after
                           # its 2026 5:1 split)
RAND_SHARE = 0.03          # share of eligible bars sampled for the random baselines
RAND_SEED = 11
NOLINE_BARS = 10           # dp_noline: sessions after convergence to wait for a PDH break
CONT_MIN, CONT_MAX = 3, 40  # cont10: sessions after the DP fill to look for the first 10SMA tag


def tradeable(b, t) -> bool:
    a = b["atr14"].iat[t]
    return bool(np.isfinite(a) and a > 0 and b["volume"].iat[t] > 0 and b["dvol20"].iat[t] >= MIN_DOLLAR_VOL_M * 1e6)


def load(sym):
    b = R.load(sym)
    if b is not None:
        b["dvol20"] = (b["close"] * b["volume"]).rolling(20).median()
    return b


def _base(sym, b, t, setup, stop_kind, regime, extra=None):
    return {"ticker": sym, "date": str(b["date"].iat[t]), "year": int(str(b["date"].iat[t])[:4]),
            "setup": setup, "stop_kind": stop_kind, "regime": regime.get(b["date"].iat[t], np.nan),
            "below200": bool(b["close"].iat[t] < b["sma200"].iat[t]) if np.isfinite(b["sma200"].iat[t]) else None,
            **(extra or {})}


def _trade(sym, b, t, entry, setup, stop_kind, regime, extra=None):
    if entry is None:
        return []
    atr = b["atr14"].iat[t - 1]
    rows = []
    for res in R._run(b, entry, t, atr, EXITS):
        rows.append({**_base(sym, b, t, setup, stop_kind, regime, extra), **res})
    return rows


def _pdh_entry(b, t, trigger, stop):
    return A.entry_pdh_daily(b.iloc[t], trigger, stop)


def _ctx_mask(b):
    c = b["close"].to_numpy()
    dd = (1 - c / b["hi252"].to_numpy()) * 100
    return (c < b["sma200"].to_numpy()) & (dd >= DP.DD_MIN_PCT)


def dp_rows(sym, b, regime, pairing, need_macd, setup):
    h, l, c, o = (b[k].to_numpy() for k in ("high", "low", "close", "open"))
    s200 = b["sma200"].to_numpy()
    evs = DP.detect(h, l, c, s200, pairing=pairing, need_macd=need_macd, peak_lookback=_PEAK)
    rows = []
    for ev in evs:
        k0 = ev["known"]
        if k0 < R.WARMUP_BARS or not tradeable(b, k0):
            continue
        atr = b["atr14"].iat[k0]
        feat = {"div_date": str(b["date"].iat[ev["div"]]), "conv_date": str(b["date"].iat[ev["conv"]]),
                "known_date": str(b["date"].iat[k0]),
                "dist_atr": ((ev["line_at_known"] - c[k0]) / atr) if ev["line_at_known"] else np.nan,
                "risk_conv_atr": (c[k0] - ev["conv_low"]) / atr,
                "dd_pct": (1 - ev["div_low"] / b["hi252"].iat[ev["div"]]) * 100,
                "div_to_conv": ev["conv"] - ev["div"], "has_line": ev["slope"] is not None,
                "already": bool(ev["entry"] and ev["entry"].get("already"))}
        e = ev["entry"]
        if e and not e.get("already"):
            t = e["t"]
            feat["wait"] = t - k0
            for stop_kind, stop in (("conv", ev["conv_low"]), ("pdl", l[t - 1])):
                if stop >= e["trigger"]:
                    continue
                ent = _pdh_entry(b, t, e["trigger"], stop)
                rows += _trade(sym, b, t, ent, setup, stop_kind, regime, feat)
            if setup == "dp":
                rows += cont10_rows(sym, b, t, regime, feat)
        if setup == "dp":
            for t in range(k0 + 1, min(len(c), k0 + 1 + NOLINE_BARS)):
                if l[t] < ev["conv_low"]:
                    break
                if h[t] > h[t - 1]:
                    ent = _pdh_entry(b, t, h[t - 1], ev["conv_low"])
                    rows += _trade(sym, b, t, ent, "dp_noline", "conv", regime, feat)
                    break
    return rows


def cont10_rows(sym, b, t_fill, regime, feat):
    h, l, c = (b[k].to_numpy() for k in ("high", "low", "close"))
    s10 = b["sma10"].to_numpy()
    for j in range(t_fill + CONT_MIN, min(len(c) - 1, t_fill + CONT_MAX)):
        if l[j] <= s10[j] <= c[j]:
            ent = _pdh_entry(b, j + 1, h[j], l[j])
            return _trade(sym, b, j + 1, ent, "cont10", "bar", regime, feat)
    return []


def random_rows(sym, b, regime):
    rng = np.random.default_rng(zlib.crc32(sym.encode()) ^ RAND_SEED)
    h, l, c = (b[k].to_numpy() for k in ("high", "low", "close"))
    ctx = _ctx_mask(b)
    s10, s50 = b["sma10"].to_numpy(), b["sma50"].to_numpy()
    rows = []
    for t in range(R.WARMUP_BARS, len(c) - 1):
        if not tradeable(b, t) or rng.random() >= RAND_SHARE:
            continue
        if ctx[t]:
            rows += _trade(sym, b, t + 1, _pdh_entry(b, t + 1, h[t], l[t]), "rand_ctx", "bar", regime)
            lo10 = l[max(0, t - 9):t + 1].min()
            rows += _trade(sym, b, t + 1, _pdh_entry(b, t + 1, h[t], lo10), "rand_ctx", "low10", regime)
        rows += _trade(sym, b, t + 1, _pdh_entry(b, t + 1, h[t], l[t]), "rand_all", "bar", regime)
        if c[t] > s50[t] and l[t] <= s10[t] <= c[t]:
            rows += _trade(sym, b, t + 1, _pdh_entry(b, t + 1, h[t], l[t]), "rand_tag10", "bar", regime)
    return rows


_REGIME: dict = {}
_PAIRING = DP.PAIRING
_PEAK = DP.PEAK_LOOKBACK


def _init(regime, pairing, peak):
    global _REGIME, _PAIRING, _PEAK
    _REGIME, _PAIRING, _PEAK = regime, pairing, peak


def _job(sym):
    b = load(sym)
    if b is None:
        return []
    try:
        return (dp_rows(sym, b, _REGIME, _PAIRING, True, "dp")
                + dp_rows(sym, b, _REGIME, _PAIRING, False, "price_only")
                + random_rows(sym, b, _REGIME))
    except Exception as exc:  # one bad series must not kill the run
        print(f"[warn] {sym}: {exc}", flush=True)
        return []


def tag(pairing, peak):
    return f"{pairing}_p{peak}"


def run(syms, pairing, workers=4, peak=DP.PEAK_LOOKBACK):
    regime = R.spy_regime()
    with Pool(workers, initializer=_init, initargs=(regime, pairing, peak)) as pool:
        rows = [r for chunk in pool.imap_unordered(_job, syms, chunksize=8) for r in chunk]
    df = pd.DataFrame(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / f"trades_{tag(pairing, peak)}.csv.gz", index=False)
    return df


def summarize(t: pd.DataFrame) -> dict:
    s = R.summarize(t)
    if s.get("n"):
        s["tickers"] = t["ticker"].nunique()
        s["disc"] = t[~t["ticker"].map(R.holdout)]["r"].mean()
        s["hold"] = t[t["ticker"].map(R.holdout)]["r"].mean()
    return s


def report(pairing="consecutive", exit_rule="ariel", peak=DP.PEAK_LOOKBACK):
    d = pd.read_csv(OUT_DIR / f"trades_{tag(pairing, peak)}.csv.gz")
    d = d[d["exit"] == exit_rule]
    for (setup, stop), g in d.groupby(["setup", "stop_kind"]):
        s = summarize(g)
        print(R.fmt(f"{setup}/{stop}", s), f" disc {s['disc']:+.3f} hold {s['hold']:+.3f}")


def scan(syms):
    """DP setups that are live on the last bar: converged, line not yet broken, support intact."""
    rows = []
    for sym in syms:
        b = load(sym)
        if b is None:
            continue
        h, l, c = (b[k].to_numpy() for k in ("high", "low", "close"))
        n = len(c)
        for ev in DP.detect(h, l, c, b["sma200"].to_numpy()):
            if ev["slope"] is None or n - 1 - ev["known"] > DP.BREAK_MAX_BARS:
                continue
            e = ev["entry"]
            line_now = h[ev["peak"]] + ev["slope"] * (n - 1 - ev["peak"])
            state = ("broke " + str(b["date"].iat[e["t"]])) if e and not e.get("already") else \
                    ("broke before convergence" if e else
                     ("support lost" if l[ev["known"]:].min() < ev["conv_low"] else "waiting"))
            rows.append({"ticker": sym, "div": str(b["date"].iat[ev["div"]]), "conv": str(b["date"].iat[ev["conv"]]),
                         "conv_low": round(ev["conv_low"], 2), "line_now": round(line_now, 2),
                         "close": round(c[-1], 2), "dist_atr": round((line_now - c[-1]) / b["atr14"].iat[-1], 2),
                         "state": state, "last": str(b["date"].iat[-1])})
    return pd.DataFrame(rows)


def examples(syms):
    """Every DP event for the given tickers, with the Ariel-exit result of each entry."""
    regime = R.spy_regime()
    out = []
    for sym in syms:
        b = load(sym)
        if b is None:
            continue
        rows = [r for r in dp_rows(sym, b, regime, DP.PAIRING, True, "dp") if r["exit"] == "ariel"]
        out += [{k: r.get(k) for k in ("ticker", "setup", "stop_kind", "div_date", "conv_date", "known_date",
                                        "date", "dist_atr", "risk_conv_atr", "dd_pct", "r", "atr_ret", "hold",
                                        "reason")} for r in rows]
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report", "scan", "examples"])
    ap.add_argument("syms", nargs="*")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--pairing", default=DP.PAIRING)
    ap.add_argument("--exit", default="ariel")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--peak", type=int, default=DP.PEAK_LOOKBACK)
    a = ap.parse_args()
    syms = a.syms or R.universe()
    if a.limit:
        syms = syms[:a.limit]
    if a.cmd == "run":
        df = run(syms, a.pairing, a.workers, a.peak)
        print(f"{len(df)} rows")
    elif a.cmd == "report":
        report(a.pairing, a.exit, a.peak)
    elif a.cmd == "scan":
        pd.set_option("display.width", 200)
        print(scan(syms).to_string())
    else:
        pd.set_option("display.width", 250)
        print(examples(syms).to_string())


if __name__ == "__main__":
    main()
