#!/usr/bin/env python3
"""narrow_net/build_features.py — NARROW-NET (2026-12-29): freeze the trade lists of the best past setups and read new
"cut" features on every trade, so later scripts can drop trades one rule at a time with everything else held fixed.

Owner ask (2026-12-29): "narrow the net … not take so many trades … just adjusting or removing all trades that don't fit a
certain criteria from the current trades list … freeze everything else and just try cutting something one by one, and
monotonically or band-testing". Everything below (lists, feature definitions, windows) is ours unless quoted.

Frozen lists (no trade is re-simulated; each row keeps the R its own study gave it):
  t30_pdh   knowledge/entries_exits/top30_trades.csv.gz kind == pdh: Top 30 prior-day-high breaks 2018-26, bought during the
            day over the prior high (stop_atr known before the fill). R = the app's exits (r_eng_no2c), r50 = 50-day exit.
            Features read at the PRIOR close (bar j-1), rule 21.
  t30_und   same file, kind in (uar, u21): Top 30 undercut-and-reclaim of the prior low / 9 / 21EMA / 50-day, bought at the close.
            Features read at the entry close (bar j): a close-filled entry may use that day's close (rule 21).
  lab_uar   data/research/lab_trades.json: every Top RS U&R since 2017 under lab_trades.py's base rule, bought at the close.
            R = 50-day exit (r), r21 = 21EMA exit. Carries the 6-check points (pts), rested-leg facts (leg, rest), RS rank.
Inputs: the 10-year Yahoo bar cache (bars10y/, sha256 of the tarball in the study doc) and the Yahoo earnings calendar
(leader-greens next/fund/quarters.parquet: rep_date + hour per report).
Rerun:  python3 -I scripts/narrow_net/build_features.py --bars /path/bars10y --earn /path/quarters.parquet --out /path/nn_trades.parquet
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze_radar_tails import ohlc_from_chart  # noqa: E402
from yahoo_splits import clean_chart  # noqa: E402

ROOT = HERE.parents[1]
RSI_N = (2, 3, 5, 7, 9, 14, 21)
RET_N = (3, 5, 7, 10, 20)


def rsi(c: pd.Series, n: int) -> pd.Series:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def features(b: pd.DataFrame) -> pd.DataFrame:
    """PURE. Per-session features of one stock (every value uses bars up to and including that session)."""
    c, h, lo, v = b["close"], b["high"], b["low"], b["volume"]
    pc = c.shift(1)
    tr = pd.concat([h - lo, (h - pc).abs(), (lo - pc).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14, min_periods=14).mean()
    e9 = c.ewm(span=9, adjust=False, min_periods=9).mean()
    e21 = c.ewm(span=21, adjust=False, min_periods=21).mean()
    s50 = c.rolling(50, min_periods=50).mean()
    s200 = c.rolling(200, min_periods=200).mean()
    f = pd.DataFrame(index=b.index)
    f["atr_pct"] = atr / c * 100
    for nm, m in (("e9", e9), ("e21", e21), ("s50", s50), ("s200", s200)):
        f[f"ext_{nm}"] = (c - m) / atr                       # ATRs above the average
    f["e9_e21"] = (e9 - e21) / atr
    f["e21_s50"] = (e21 - s50) / atr
    f["e9_up1"] = (e9 > e9.shift(1)).astype(float)
    f["e9_up5"] = (e9 > e9.shift(5)).astype(float)
    f["e21_up1"] = (e21 > e21.shift(1)).astype(float)
    f["e21_up5"] = (e21 > e21.shift(5)).astype(float)
    # owner's rule: above a rising 9 that is above a rising 21 (rising = above its value 1 session before; 5-session version beside it)
    f["stack1"] = ((c > e9) & (e9 > e21) & (e9 > e9.shift(1)) & (e21 > e21.shift(1))).astype(float)
    f["stack5"] = ((c > e9) & (e9 > e21) & (e9 > e9.shift(5)) & (e21 > e21.shift(5))).astype(float)
    f["e9_slope5"] = (e9 - e9.shift(5)) / atr
    f["e21_slope5"] = (e21 - e21.shift(5)) / atr
    for n in RSI_N:
        f[f"rsi{n}"] = rsi(c, n)
    for n in RET_N:
        f[f"ret{n}"] = (c / c.shift(n) - 1) * 100            # % move in n sessions
        f[f"atrmv{n}"] = (c - c.shift(n)) / atr              # the same move in ATRs
    f["ret7_lo"] = (c / lo.rolling(7).min() - 1) * 100       # % up from the 7-session low ("up 30% in 7 sessions")
    up = (c > pc).astype(int)
    f["upstreak"] = up.groupby((up == 0).cumsum()).cumsum()  # consecutive up closes ending today
    f["up_of10"] = up.rolling(10).sum()
    f["off_hi20"] = (c / h.rolling(20).max() - 1) * 100
    f["off_hi252"] = (c / c.rolling(252, min_periods=120).max() - 1) * 100
    f["vol_ratio"] = v / v.rolling(50, min_periods=20).mean()
    f["dvol20"] = (c * v).rolling(20, min_periods=20).mean() / 1e6
    f["range_atr"] = (h - lo) / atr                          # the session's own range in ATRs
    f["clv"] = (c - lo) / (h - lo).replace(0, np.nan)        # where it closed in its range
    return f


def reaction_days(q: pd.DataFrame, idx: pd.DatetimeIndex) -> np.ndarray:
    """PURE. Session (position in idx) whose bar first carries each report: the report day before the open, the next
    session after an after-close (hour >= 16) report."""
    out = []
    for d, hr in zip(q["rep_date"], q["hour"]):
        d = pd.Timestamp(d).normalize()
        pos = idx.searchsorted(d, side="left")
        if pos < len(idx) and idx[pos] == d and (hr is not None and not pd.isna(hr) and hr >= 16):
            pos += 1
        out.append(pos)
    return np.unique(np.array(out, int))


def load_lists() -> dict[str, pd.DataFrame]:
    t = pd.read_csv(ROOT / "knowledge/entries_exits/top30_trades.csv.gz", parse_dates=["date"])
    t = t.rename(columns={"r_eng_no2c": "R", "r_s50a": "r50"})
    pdh = t[t.kind == "pdh"].assign(lag=1)
    und = t[t.kind.isin(["uar", "u21"])].assign(lag=0)
    lab = json.loads((ROOT / "data/research/lab_trades.json").read_text())
    L = pd.DataFrame(lab["cols"])
    L["date"] = pd.to_datetime(np.array(lab["dates"])[L.j])
    L["sym"] = np.array(lab["syms"])[L.sym]
    L = L.rename(columns={"r": "R"}).drop(columns=["j"]).assign(lag=0, kind="lab")
    keep_lab = ["date", "sym", "kind", "lag", "R", "r21", "hold", "hold21", "why", "rk1", "rk0", "rs", "pts", "tb", "leg",
                "rest", "stp", "sta", "e21", "adr", "dv", "mkt", "q200", "twin", "gap", "su"]
    return {"t30_pdh": pdh, "t30_und": und, "lab_uar": L[keep_lab].rename(columns={"e21": "lab_e21", "stp": "lab_stp"})}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", required=True)
    ap.add_argument("--earn", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    lists = load_lists()
    syms = sorted({s for d in lists.values() for s in d.sym.unique()})
    E = pd.read_parquet(a.earn, columns=["ticker", "rep_date", "hour"])
    Eg = {k: g for k, g in E.groupby("ticker")}
    rows = []
    miss = 0
    for s in syms:
        p = Path(a.bars) / f"{s}.json"
        if not p.exists():
            miss += 1
            continue
        b = ohlc_from_chart(clean_chart(json.loads(p.read_text()))[0])
        if b is None or len(b) < 60:
            miss += 1
            continue
        b.index = pd.DatetimeIndex(pd.to_datetime(b.index)).normalize()
        F = features(b)
        R = reaction_days(Eg[s], b.index) if s in Eg else np.array([], int)
        for name, d in lists.items():
            x = d[d.sym == s]
            if not len(x):
                continue
            pos = b.index.searchsorted(x.date.values)
            ok = (pos < len(b)) & (b.index[np.minimum(pos, len(b) - 1)] == x.date.values)
            dec = pos - x["lag"].to_numpy()
            ok &= dec >= 0
            if not ok.any():
                continue
            G = F.iloc[np.where(ok, dec, 0)].reset_index(drop=True).where(np.repeat(ok[:, None], F.shape[1], 1))
            y = x.reset_index(drop=True).join(G)
            y["list"] = name
            y["j_entry"] = pos
            # earnings: sessions from the decision bar to the next reaction bar, and since the last one
            if len(R):
                k = np.searchsorted(R, dec, side="right")               # next reaction strictly after the decision bar
                nxt = np.where(k < len(R), R[np.minimum(k, len(R) - 1)] - dec, np.nan)
                lst = np.where(k > 0, dec - R[np.maximum(k - 1, 0)], np.nan)
                y["to_earn"], y["since_earn"] = np.where(ok, nxt, np.nan), np.where(ok, lst, np.nan)
            else:
                y["to_earn"] = y["since_earn"] = np.nan
            y["has_earn"] = float(len(R) > 0)
            rows.append(y[ok].copy())
    T = pd.concat(rows, ignore_index=True)
    T.to_parquet(a.out, index=False)
    print(f"symbols without bars: {miss}")
    print(T.groupby("list").agg(n=("R", "size"), R=("R", "mean"), first=("date", "min"), last=("date", "max"),
                               earn=("has_earn", "mean")).to_string())
    for name, d in lists.items():
        print(name, "frozen trades", len(d), "with features", int((T.list == name).sum()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
