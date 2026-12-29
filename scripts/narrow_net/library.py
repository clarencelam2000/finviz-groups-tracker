#!/usr/bin/env python3
"""narrow_net/library.py — round 2 of NARROW-NET (2026-12-29): read the whole shared feature library (scripts/feature_library.py,
165+ features) on every frozen trade of build_features.py's table, and save the bar arrays the exit re-simulation needs.

Look-ahead: every family is read at the prior close (feature_library.read), except "entry day", read at the entry close and kept only
for the close-filled lists (t30_und, lab_uar); breaks (t30_pdh) get it as NaN (rule 21).
Rerun:  python3 -I scripts/narrow_net/library.py --bars /path/bars10y --trades /path/nn_trades.parquet --out /path/nn_lib.parquet --arrays /path/nn_bars.npz
"""
from __future__ import annotations

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import feature_library as fl  # noqa: E402
from analyze_radar_tails import ohlc_from_chart  # noqa: E402
from price_history import yahoo_symbol  # noqa: E402
from theme_radar import fetch_one, load_baskets  # noqa: E402

_X = None


def _family(fam):
    x, row, col = _X
    return fam, *fl.read(x, fam, row, col)


def main(argv=None) -> int:
    global _X
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", required=True)
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--arrays", required=True)
    a = ap.parse_args(argv)
    cache = Path(a.bars)
    have = {p.stem for p in cache.glob("*.json")}
    T = pd.read_parquet(a.trades)
    ix = {s: ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=cache)) for s in ("SPY", "QQQ")}
    syms = sorted((set(T.sym) | {yahoo_symbol(t) for k in load_baskets().values() for v in k.values() for t in v}) & have - {"SPY", "QQQ"})
    bars, splits = {}, {}
    for s in syms:
        p = fetch_one(s, rng="10y", cache_dir=cache)
        b = ohlc_from_chart(p) if p else None
        if b is not None:
            bars[s] = b
            ev = p["chart"]["result"][0].get("events", {}).get("splits", {})
            splits[s] = [(pd.Timestamp(v["date"], unit="s").normalize(), v["numerator"] / v["denominator"]) for v in ev.values()]
    idx = ix["SPY"].index
    F = {k: pd.DataFrame({s: b[k] for s, b in bars.items()}).reindex(idx) for k in ("open", "high", "low", "close", "volume")}
    B = {k: {g: list(dict.fromkeys(yahoo_symbol(t) for t in v)) for g, v in b.items()} for k, b in load_baskets().items()}
    x = fl.context(F, ix["SPY"], ix["QQQ"], B["industry"], B.get("theme", {}), splits=splits)
    dates = pd.DatetimeIndex(pd.to_datetime(idx)).normalize()
    row = dates.get_indexer(T.date)
    col = x.C.columns.get_indexer(T.sym)
    ok = (row >= 1) & (col >= 0)
    print(f"trades {len(T):,}, placed on the bar grid {ok.sum():,}")
    _X = (x, np.where(ok, row, 1), np.where(ok, col, 0))
    with Pool(4) as pool:
        got = list(pool.imap_unordered(_family, list(fl.FAMILIES)))
    vals, meta = {}, []
    for fam, v, tx in got:
        for n, arr in v.items():
            arr = arr.astype("float64")
            arr[~ok] = np.nan
            if fam == "entry day":
                arr[(T.list == "t30_pdh").to_numpy()] = np.nan
            vals[f"fl_{n}"] = arr
            meta.append((fam, n, tx[n]))
    X = pd.DataFrame(vals).replace([np.inf, -np.inf], np.nan)
    X.insert(0, "row", np.where(ok, row, -1))
    X.insert(1, "col", np.where(ok, col, -1))
    X.to_parquet(a.out, index=False)
    pd.DataFrame(meta, columns=["family", "name", "text"]).to_csv(Path(a.out).with_suffix(".meta.csv"), index=False)
    np.savez_compressed(a.arrays, O=x.O.to_numpy("float32"), H=x.H.to_numpy("float32"), L=x.L.to_numpy("float32"),
                        C=x.C.to_numpy("float32"), A=x.A.to_numpy("float32"), e9=x.e9.to_numpy("float32"),
                        e21=x.e21.to_numpy("float32"), s50=x.s50.to_numpy("float32"), V=x.V.to_numpy("float32"),
                        dates=np.array(dates.strftime("%Y-%m-%d")), syms=np.array(list(x.C.columns)))
    print(f"{X.shape[1] - 2} library features; missing share median {X.isna().mean().median():.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
