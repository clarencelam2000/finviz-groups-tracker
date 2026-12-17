"""RMVP + MA tag parameter study on 10 years of daily bars (RMVP-TUNE, 2026-12-15). Research only.

The picks-only R study (`analyze_r_expectancy.py`, 96 dates) can't tune anything: one market
period, few trades. This study runs the owner's two daily reads over ~2,000 liquid US stocks
(today's Finviz industry members, so survivorship-biased: delisted losers are missing) from
2016-12 to now, as managed trades in R (agreement #8: stop, trailing exit, slippage), with
everything decided at the close of the signal bar (no look-ahead).

Setups
  rmvp      buy stop at the nearest live RMVP level above the close (rmvp_causal, the locked
            spec unless a parameter set says otherwise), resting while the level stays live
            and above the close; one trade per coil. Stops: `coil` = coil low (spec),
            `tdl` = the signal bar's low (if below the level).
  pdh_pair  on each rmvp trade's signal bar, the prior-day-high break instead (trigger = that
            bar's high, stop its low): same name, same day, simpler trigger.
  pdh_rand  a random `PDH_RAND_SHARE` of all trend days, prior-day-high break: the plain
            breakout baseline.
  ma_*      21EMA / 50SMA events. `spec` = ma_tags.ma_tag_events(rule="locked") (the reclaim
            bar's Low must sit in [MA, MA + band x ATR]); `app` = rule="app" (what the chart
            draws: the Low may be under the MA); `close` = any close back above the MA after
            >= 1 close below (the owner's intraday reclaim rule); `dip` = any bar with Low under
            the MA and Close above it. Entries:
            `close` = buy that close, `brk` = buy stop over that bar's high next session.
            Stop = pierce low - 0.1 ATR (U&R) or the bar's low - 0.1 ATR (plain tag).
Exits: `ariel` and `engine` from analyze_r_expectancy.manage (same code, same slippage).

Usage
  python scripts/analyze_rmvp_params.py rmvp [--config NAME ...] [--limit N]
  python scripts/analyze_rmvp_params.py ma [--band 0.25 ...]
  python scripts/analyze_rmvp_params.py report rmvp|ma
Trades go to exports/rmvp_study/<part>_<config>.csv.gz (gitignored).
"""
from __future__ import annotations

import argparse
import json
import sys
import zlib
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_r_expectancy as A  # noqa: E402
import ma_tags  # noqa: E402
import rmvp  # noqa: E402
import rmvp_causal  # noqa: E402
import yahoo_splits  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STUDY_DIR = ROOT / "exports" / "rmvp_study"
BARS_DIR = STUDY_DIR / "bars10y"
WARMUP_BARS = 220          # SMA200 + slack before any signal
MAX_HOLD = 252             # sessions a trade may run before it is marked open
MIN_PRICE = 3.0            # no signal below this close (penny history, bad ticks)
PDH_RAND_SHARE = 0.03      # share of trend days sampled for the plain PDH baseline
RAND_SEED = 7
SPY = "SPY"

# Parameter sets for the sweep. "locked" = the owner's spec. Each other set changes one or
# two things, so a difference can be traced to the change.
RMVP_CONFIGS = {
    "locked": {},
    "tight2.5": {"tight": 2.5},
    "tight2.0": {"tight": 2.0},
    "tight3.5": {"tight": 3.5},
    "min4": {"min_bars": 4},
    "min5": {"min_bars": 5},
    "min2": {"min_bars": 2},
    "barmax1.5": {"bar_max": 1.5},
    "upfreeze1.0": {"up_freeze": 1.0},
    "upfreeze2.5": {"up_freeze": 2.5},
    "downfreeze0.5": {"down_freeze": 0.5},
    "downfreeze2.0": {"down_freeze": 2.0},
    "nowidthcap": {"width_k": 1e9},
    "maxbars20": {"max_bars": 20},
    "levels1": {"max_levels": 1},
    "levels4": {"max_levels": 4},
}


def load(sym: str) -> pd.DataFrame | None:
    p = BARS_DIR / f"{sym}.json"
    if not p.exists():
        return None
    # Full SPLIT-ADJ clean-up (trim=True): over 10 years a few series carry unexplained price
    # breaks or junk history (IVT, BWLP, 2018 CLSK) that produced +-10^4 R trades with the
    # splits-only clean-up the picks study uses.
    payload = yahoo_splits.cleaned(json.loads(p.read_text()), trim=True)
    b = A.bars_from_chart(payload)
    b = b[(b["high"] >= b["low"]) & (b["close"] > 0)].reset_index(drop=True)
    if len(b) < WARMUP_BARS + 30:
        return None
    b = A.add_indicators(b)
    b["sma200"] = b["close"].rolling(200).mean()
    b["hi252"] = b["close"].rolling(252, min_periods=60).max()
    return b.reset_index(drop=True)


def spy_regime() -> dict:
    """date -> 1 when SPY closes above a rising 50SMA (10 sessions), else 0."""
    b = load(SPY)
    if b is None:
        return {}
    up = (b["close"] > b["sma50"]) & (b["sma50"] > b["sma50"].shift(10))
    return dict(zip(b["date"], up.astype(int)))


def _tradeable(b: pd.DataFrame, t: int) -> bool:
    c, a = b["close"].iat[t], b["atr14"].iat[t]
    return bool(c >= MIN_PRICE and np.isfinite(a) and a > 0 and b["volume"].iat[t] > 0)


def _ctx(b: pd.DataFrame, t: int) -> dict:
    c, s50, s200, atr = b["close"].iat[t], b["sma50"].iat[t], b["sma200"].iat[t], b["atr14"].iat[t]
    return {"trend": bool(c > s50 > s200) if np.isfinite(s200) else False,
            "near_high": bool(c >= 0.75 * b["hi252"].iat[t]),
            "off_high_pct": (1 - c / b["hi252"].iat[t]) * 100,
            "ext50_atr": (c - s50) / atr if atr > 0 else np.nan,
            "ext21_atr": (c - b["ema21"].iat[t]) / atr if atr > 0 else np.nan}


def _run(b, entry, t_fill, atr, exits):
    out = []
    days = b.iloc[t_fill:t_fill + MAX_HOLD]
    for ex in exits:
        res = A.manage(entry, days, None, ex)
        if res is None:
            continue
        ru = A.risk_units(entry, res, atr)
        out.append({"exit": ex, "r": ru["r"], "atr_ret": ru["atr_ret"], "risk_atr": ru["risk_atr"],
                    "hold": res["hold"], "reason": res["reason"], "open": res["open"]})
    return out


def rmvp_trades(sym: str, b: pd.DataFrame, params: dict, exits=("ariel", "engine"),
                regime: dict | None = None, pair: bool = True) -> list[dict]:
    h, l, c = (b[k].to_numpy() for k in ("high", "low", "close"))
    atr = b["atr14"].to_numpy()
    e21 = b["ema21"].to_numpy()
    cz = rmvp_causal.CausalRMVP(h, l, c, params)
    done: set = set()
    rows = []
    for t in range(WARMUP_BARS, len(c) - 1):
        if not _tradeable(b, t):
            continue
        lv = [x for x in cz.levels(t) if x["live"] and x["price"] > c[t] and x["run_start"] not in done]
        if not lv:
            continue
        L = min(lv, key=lambda x: x["price"])
        day = b.iloc[t + 1]
        re = L["run_end"]
        base = {"ticker": sym, "date": b["date"].iat[t], "year": int(b["date"].iat[t][:4]),
                **_ctx(b, t),
                "regime": (regime or {}).get(b["date"].iat[t], np.nan),
                "dist_atr": (L["price"] - c[t]) / atr[t],
                "width_atr": (L["price"] - L["coil_low"]) / atr[t],
                "n_tight": L["n_tight"], "age": t - re, "forming": re == t,
                "comp21": bool(abs(L["price"] - e21[re]) <= 0.5 * atr[re]),
                "gap_atr": (day["open"] - L["price"]) / atr[t]}
        # The PDH comparison is scored on EVERY day an RMVP order rests, whether or not the
        # level fills next session (conditioning on the fill would pick strong days in hindsight).
        if pair and h[t] > l[t]:
            ent = A.entry_pdh_daily(day, h[t], l[t])
            if ent is not None:
                for r in _run(b, ent, t + 1, atr[t], exits):
                    rows.append({**base, "setup": "pdh_pair", "stop_kind": "tdl", **r})
        stops = {"coil": L["coil_low"], "tdl": l[t] if l[t] < L["price"] else np.nan}
        fills = {k: A.entry_pdh_daily(day, L["price"], s) for k, s in stops.items() if np.isfinite(s)}
        if fills.get("coil") is None and fills.get("tdl") is None:
            continue  # level not hit next session (or opened below the stop): order rests
        done.add(L["run_start"])
        for k, ent in fills.items():
            if ent is None:
                continue
            for r in _run(b, ent, t + 1, atr[t], exits):
                rows.append({**base, "setup": "rmvp", "stop_kind": k, **r})
    return rows


def pdh_random(sym: str, b: pd.DataFrame, exits=("ariel", "engine"), regime=None) -> list[dict]:
    rng = np.random.default_rng(zlib.crc32(sym.encode()) + RAND_SEED)  # reproducible per ticker
    h, l = b["high"].to_numpy(), b["low"].to_numpy()
    atr = b["atr14"].to_numpy()
    rows = []
    for t in range(WARMUP_BARS, len(b) - 1):
        if rng.random() > PDH_RAND_SHARE or not _tradeable(b, t):
            continue
        ctx = _ctx(b, t)
        if not ctx["trend"]:
            continue
        base = {"ticker": sym, "date": b["date"].iat[t], "year": int(b["date"].iat[t][:4]), **ctx,
                "regime": (regime or {}).get(b["date"].iat[t], np.nan), "stop_kind": "tdl"}
        # Buy-at-the-close baseline for the MA `close` entries: same stop rule (low - 0.1 ATR).
        ent_c = {"fill": b["close"].iat[t], "stop": l[t] - ma_tags.MA_TAG_STOP_ATR * atr[t], "bar": None,
                 "ambiguous": False, "void": None}
        for r in _run(b, ent_c, t, atr[t], exits):
            rows.append({**base, "setup": "close_rand", **r})
        ent = A.entry_pdh_daily(b.iloc[t + 1], h[t], l[t])
        if ent is None:
            continue
        for r in _run(b, ent, t + 1, atr[t], exits):
            rows.append({**base, "setup": "pdh_rand", **r})
    return rows


def close_reclaims(h, l, c) -> list[dict]:
    """The owner's intraday reclaim rule on daily bars: after >= 1 close below the MA, the
    first close back at/above it, whatever the bar's low. Depth and pierce low include the
    reclaim bar (it may dip below the MA too)."""
    h, l, c = (np.asarray(x, dtype=float) for x in (h, l, c))
    atr = rmvp.wilder_atr(h, l, c)
    out = []
    for ma, m in ma_tags.ma_series(c).items():
        below, max_ex, p_low = 0, None, None
        for i in range(len(c)):
            v, a = m[i], atr[i]
            if not (np.isfinite(v) and np.isfinite(a) and a > 0):
                below, max_ex, p_low = 0, None, None
                continue
            if c[i] < v:
                below += 1
                max_ex = v - l[i] if max_ex is None else max(max_ex, v - l[i])
                p_low = l[i] if p_low is None else min(p_low, l[i])
                continue
            if below >= 1:
                ex = max(max_ex, v - l[i])
                pl = min(p_low, l[i])
                out.append({"i": i, "ma": ma, "kind": "ur", "days_below": below, "depth_atr": ex / a,
                            "pierce_low": pl, "stop": pl - ma_tags.MA_TAG_STOP_ATR * a,
                            "spec": bool(v - v * 1e-8 <= l[i] <= v + ma_tags.MA_TAG_BAND_ATR * a),
                            "close_ext_atr": (c[i] - v) / a})
            below, max_ex, p_low = 0, None, None
    return out


def dip_reclaims(h, l, c) -> list[dict]:
    """Undercut-and-reclaim DAY: the bar's Low trades under the MA and it closes back above
    (whatever the prior close). This is the daily footprint of the picks study's best setup
    (uar5_ema21 buys the intraday cross back over the 21EMA); neither locked rule marks it,
    because both need the bar's Low at or above the MA. Stop = that Low - 0.1 ATR."""
    h, l, c = (np.asarray(x, dtype=float) for x in (h, l, c))
    atr = rmvp.wilder_atr(h, l, c)
    out = []
    for ma, m in ma_series_cached(c).items():
        for i in range(1, len(c)):
            v, a = m[i], atr[i]
            if not (np.isfinite(v) and np.isfinite(a) and a > 0):
                continue
            if l[i] < v - v * 1e-8 and c[i] > v:
                out.append({"i": i, "ma": ma, "kind": "dip", "days_below": int(c[i - 1] < m[i - 1]),
                            "depth_atr": (v - l[i]) / a, "pierce_low": l[i],
                            "stop": l[i] - ma_tags.MA_TAG_STOP_ATR * a, "spec": False,
                            "close_ext_atr": (c[i] - v) / a})
    return out


def ma_series_cached(c):
    return ma_tags.ma_series(c)


def ma_trades(sym: str, b: pd.DataFrame, variant: str, band: float, exits=("ariel", "engine"),
              regime=None) -> list[dict]:
    h, l, c = (b[k].to_numpy() for k in ("high", "low", "close"))
    atr = b["atr14"].to_numpy()
    if variant in ("spec", "app"):
        old = ma_tags.MA_TAG_BAND_ATR
        ma_tags.MA_TAG_BAND_ATR = band
        try:
            ev = ma_tags.ma_tag_events(h, l, c, rule="locked" if variant == "spec" else "app")
        finally:
            ma_tags.MA_TAG_BAND_ATR = old
    elif variant == "dip":
        ev = dip_reclaims(h, l, c)
    else:
        ev = close_reclaims(h, l, c)
    rows = []
    w_atr = rmvp.wilder_atr(h, l, c)
    for e in ev:
        i = e["i"]
        if i < WARMUP_BARS or i >= len(c) - 1 or not _tradeable(b, i):
            continue
        stop = e["stop"] if e["kind"] == "ur" else l[i] - ma_tags.MA_TAG_STOP_ATR * w_atr[i]
        if not (np.isfinite(stop) and stop < c[i]):
            continue
        base = {"ticker": sym, "date": b["date"].iat[i], "year": int(b["date"].iat[i][:4]), **_ctx(b, i),
                "regime": (regime or {}).get(b["date"].iat[i], np.nan), "ma": e["ma"], "kind": e["kind"],
                "days_below": e["days_below"], "depth_atr": e["depth_atr"],
                "spec": e.get("spec", True), "under": e.get("under", False), "close_ext_atr": e.get("close_ext_atr", np.nan),
                "variant": variant, "band": band}
        ent_c = {"fill": c[i], "stop": stop, "bar": None, "ambiguous": False, "void": None}
        for r in _run(b, ent_c, i, atr[i], exits):
            rows.append({**base, "setup": "close", **r})
        ent_b = A.entry_pdh_daily(b.iloc[i + 1], h[i], stop)
        if ent_b is not None:
            for r in _run(b, ent_b, i + 1, atr[i], exits):
                rows.append({**base, "setup": "brk", **r})
    return rows


# ---------------------------------------------------------------------------

_REGIME: dict = {}


def _init(regime):
    global _REGIME
    _REGIME = regime


def _job(args):
    part, sym, cfg = args
    b = load(sym)
    if b is None:
        return []
    try:
        if part == "rmvp":
            return rmvp_trades(sym, b, RMVP_CONFIGS[cfg], regime=_REGIME, pair=(cfg == "locked"))
        if part == "pdh":
            return pdh_random(sym, b, regime=_REGIME)
        variant, band = cfg.split(":")
        return ma_trades(sym, b, variant, float(band), regime=_REGIME)
    except Exception as exc:  # one bad series must not kill a sweep
        print(f"[warn] {sym} {cfg}: {exc}", flush=True)
        return []


def run(part: str, cfg: str, syms: list[str], workers: int = 4) -> pd.DataFrame:
    regime = spy_regime()
    with Pool(workers, initializer=_init, initargs=(regime,)) as pool:
        rows = [r for chunk in pool.imap_unordered(_job, [(part, s, cfg) for s in syms], chunksize=8)
                for r in chunk]
    df = pd.DataFrame(rows)
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(STUDY_DIR / f"{part}_{cfg.replace(":", "_")}.csv.gz", index=False)
    return df


def summarize(t: pd.DataFrame) -> dict:
    """Owner's columns: trades, R/trade, win %, avg win / loss, >=5R and >=10R counts, ATR
    return, and the worse of the two chronological halves (a setup that only worked in one
    half shows it)."""
    if len(t) == 0:
        return {"n": 0}
    r = t["r"]
    win = r[r > 0]
    loss = r[r <= 0]
    dates = sorted(t["date"].unique())
    mid = dates[len(dates) // 2] if dates else None
    h1, h2 = t[t["date"] < mid]["r"].mean(), t[t["date"] >= mid]["r"].mean()
    yr = t.groupby("year")["r"].mean()
    return {"n": len(t), "r": r.mean(), "win": (r > 0).mean(), "avg_win": win.mean(),
            "avg_loss": loss.mean(), "r5": int((r >= 5).sum()), "r10": int((r >= 10).sum()),
            "atr": t["atr_ret"].mean(), "worse_half": min(h1, h2),
            "yrs_pos": f"{int((yr > 0).sum())}/{len(yr)}"}


def fmt(label: str, s: dict) -> str:
    if not s.get("n"):
        return f"{label:34s} n=0"
    return (f"{label:34s} n={s['n']:6d}  R {s['r']:+.3f}  win {s['win']:.0%}  avgW {s['avg_win']:+.2f}"
            f"  avgL {s['avg_loss']:+.2f}  5R+ {s['r5']:4d}  10R+ {s['r10']:3d}  ATR {s['atr']:+.2f}"
            f"  worseHalf {s['worse_half']:+.3f}  yrs+ {s['yrs_pos']}")


def holdout(sym: str) -> bool:
    """Tickers split in two by a fixed hash: tune on `holdout == False`, confirm on True."""
    return zlib.crc32(sym.encode()) % 2 == 1


SLICES = {
    "all": lambda d: d,
    "trend (c>50>200)": lambda d: d[d["trend"]],
    "trend + within 10% of 52w high": lambda d: d[d["trend"] & (d["off_high_pct"] <= 10)],
    "trend, SPY up": lambda d: d[d["trend"] & (d["regime"] == 1)],
    "trend, SPY not up": lambda d: d[d["trend"] & (d["regime"] == 0)],
}


def load_trades(part: str, cfg: str) -> pd.DataFrame:
    d = pd.read_csv(STUDY_DIR / f"{part}_{cfg.replace(':', '_')}.csv.gz")
    d["holdout"] = d["ticker"].map(holdout)
    return d


def report(part: str, cfgs: list[str], exit_rule: str = "ariel", where=None) -> None:
    for cfg in cfgs:
        d = load_trades(part, cfg)
        d = d[d["exit"] == exit_rule]
        if where is not None:
            d = where(d)
        for keys, g in d.groupby([c for c in ("setup", "stop_kind") if c in d.columns]):
            for name, f in SLICES.items():
                x = f(g)
                print(fmt(f"{cfg} {'/'.join(map(str, keys))} {name}", summarize(x)),
                      f" disc {x[~x.holdout]['r'].mean():+.3f} hold {x[x.holdout]['r'].mean():+.3f}")


def universe() -> list[str]:
    return sorted(p.stem for p in BARS_DIR.glob("*.json") if p.stem not in ("SPY", "QQQ", "IWM"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["rmvp", "ma", "pdh", "report"])
    ap.add_argument("what", nargs="?")
    ap.add_argument("--exit", default="ariel")
    ap.add_argument("--config", nargs="*")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.part == "report":
        report(a.what, a.config or ["locked"], a.exit)
        return
    syms = universe()[:a.limit] if a.limit else universe()
    if a.part == "rmvp":
        cfgs = a.config or list(RMVP_CONFIGS)
    elif a.part == "pdh":
        cfgs = ["rand"]
    else:
        cfgs = a.config or ["spec:0.25", "close:0.25"]
    for cfg in cfgs:
        df = run(a.part, cfg, syms, a.workers)
        print(f"== {a.part} {cfg}: {len(df)} rows", flush=True)


if __name__ == "__main__":
    main()
