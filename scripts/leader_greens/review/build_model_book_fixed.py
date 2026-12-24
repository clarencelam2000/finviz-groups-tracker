"""build_model_book.py — a model-book style list of liquid leader runs (leader-greens, 2026-12-24). All rules are ours.

A run = an up-leg between a swing low and a swing high on closes, where legs are cut by a 35% fall from a high (zigzag,
REVERSAL 0.35). Kept when: gain >= 100% low-to-high, the stock had RS >= 90 (app rating) on some day of the leg (panel
runs only), and 50-day dollar volume at the peak >= $20M ("liquid"; tier "liquid_100m" at >= $100M).
Panel runs: 2017-2026 for today's 2,308 radar names. Classic runs: 1995-2016 from Yahoo full history for a seed list of
past model-book names (no RS: there is no universe to rank against; rs columns empty).
Outputs: /mnt/project-files/leader-greens/model_book/model_book.csv and .json (one row per run), shaped for an app table:
ticker, industry, start/first_rs90/first_52w_high/peak/end dates and prices, gains from each, days, bases (15%+ pullbacks
inside the leg), deepest pullback inside, peak RS, ATR% at start, dollar volume at the peak, tier, source, ongoing.
Rerun: python3 -I build_model_book.py
"""
import json
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/review/replication/code")
import numpy as np
from pathlib import Path
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/review/replication/model_book_fixed")
OUT.mkdir(exist_ok=True)
REVERSAL = 0.35
MIN_GAIN = 1.0
CLASSICS = ["AAPL", "GOOGL", "AMZN", "NFLX", "CMG", "BKNG", "ISRG", "LULU", "FSLR", "BIDU", "CRM", "TSLA", "QCOM", "CSCO",
            "ORCL", "EBAY", "YHOO", "BBY", "HANS", "MNST", "GRMN", "RIMM", "BB", "INTU", "ILMN", "NVDA", "AMD", "MA", "V",
            "CELG", "GILD", "REGN", "UA", "DECK", "SBUX", "NKE", "COST", "HD", "DELL", "EMC", "JNPR", "BRCM", "SNDK",
            "MU", "TXN", "NTAP", "FFIV", "SWKS", "ANET", "SHOP", "TTD", "PANW", "ALGN", "ULTA", "NOW", "ADBE", "META"]


def zigzag_legs(c):
    """Up-legs (lo_i, hi_i) on a close series, cut at a REVERSAL fall from the running high."""
    legs = []
    fv = np.where(np.isfinite(c))[0]
    if not len(fv):
        return []
    f0 = int(fv[0])  # REVIEW FIX: start from the first listed session (names listed after the panel start had no legs)
    i0 = f0 + int(np.nanargmin(c[f0: f0 + 60]))
    lo_i, hi_i, mode = i0, i0, "up"
    for t in range(i0, len(c)):
        x = c[t]
        if not np.isfinite(x):
            continue
        if mode == "up":
            if x > c[hi_i]:
                hi_i = t
            elif x <= c[hi_i] * (1 - REVERSAL):
                legs.append((lo_i, hi_i, t))
                mode, lo_i = "down", t
        else:
            if x < c[lo_i]:
                lo_i = t
            elif x >= c[lo_i] * (1 + REVERSAL):
                mode, hi_i = "up", t
    if mode == "up":
        legs.append((lo_i, hi_i, None))
    return legs


def leg_row(tk, idx, c, h, l, v, rs, a, lo_i, hi_i, end_i, t2i, source):
    gain = c[hi_i] / c[lo_i] - 1
    seg = c[lo_i:hi_i + 1]
    run_max = np.maximum.accumulate(seg)
    dd = seg / run_max - 1
    bases = int(((dd[1:] <= -0.15) & (dd[:-1] > -0.15)).sum())
    dv = np.nanmean((c * v)[max(0, hi_i - 49):hi_i + 1])
    r = dict(ticker=tk, industry=t2i.get(tk, ""), source=source,
             start_date=str(idx[lo_i].date()), start_price=round(float(c[lo_i]), 4),
             peak_date=str(idx[hi_i].date()), peak_price=round(float(c[hi_i]), 4),
             gain_pct=round(gain * 100, 1), days=int(hi_i - lo_i), bases_15pct=bases,
             deepest_pullback_pct=round(float(dd.min()) * 100, 1),
             dollar_vol_50d_at_peak_m=round(float(dv) / 1e6, 1),
             atrp_at_start=round(float(a[lo_i] / c[lo_i] * 100), 2) if a is not None and np.isfinite(a[lo_i]) else None,
             end_date=str(idx[end_i].date()) if end_i is not None else None, ongoing=end_i is None)
    hi52 = pd.Series(c).rolling(252, min_periods=120).max().to_numpy()
    nh = np.where(c[lo_i:hi_i + 1] >= hi52[lo_i:hi_i + 1])[0]
    if len(nh):
        k = lo_i + int(nh[0])
        r.update(first_52w_high_date=str(idx[k].date()), gain_from_first_52w_high_pct=round((c[hi_i] / c[k] - 1) * 100, 1))
    if rs is not None:
        w = np.where(rs[lo_i:hi_i + 1] >= 90)[0]
        r["peak_rs"] = float(np.nanmax(rs[lo_i:hi_i + 1])) if np.isfinite(rs[lo_i:hi_i + 1]).any() else None
        if len(w):
            k = lo_i + int(w[0])
            r.update(first_rs90_date=str(idx[k].date()), gain_from_first_rs90_pct=round((c[hi_i] / c[k] - 1) * 100, 1),
                     days_rs90_to_peak=int(hi_i - k))
    jumps = np.abs(np.diff(np.log(seg[np.isfinite(seg)]))) if len(seg) > 1 else np.array([0.0])
    r["data_jump"] = bool((jumps > np.log(2.5)).any())  # a 2.5x one-day move: likely a bad print or reorganisation
    r["tier"] = "liquid_100m" if dv >= 100e6 else ("liquid_20m" if dv >= 20e6 else "thin")
    return r


def main():
    D = g.base(g.load())
    _, t2i = g.industries()
    idx = D["C"].index
    C, H, L, V, RS, A = (D[k].to_numpy(float) for k in ("C", "H", "L", "V", "RS", "A"))
    rows = []
    for j, tk in enumerate(D["C"].columns):
        if tk in ("SPY", "QQQ"):
            continue
        c = C[:, j]
        if np.isfinite(c).sum() < 200:
            continue
        for lo_i, hi_i, end_i in zigzag_legs(c):
            if c[hi_i] / c[lo_i] - 1 < MIN_GAIN:
                continue
            if not (RS[lo_i:hi_i + 1, j] >= 90).any():
                continue
            r = leg_row(tk, idx, c, H[:, j], L[:, j], V[:, j], RS[:, j], A[:, j], lo_i, hi_i, end_i, t2i, "panel_2017_2026")
            if r["tier"] != "thin":
                rows.append(r)
    # classic cycles from Yahoo full history (pre-2017 legs only)
    try:
        raise ImportError("review: classics skipped")
        import yfinance as yf
        Y = yf.download(CLASSICS, start="1995-01-01", end="2017-01-01", progress=False, auto_adjust=False, group_by="ticker")
        for tk in CLASSICS:
            if tk not in Y.columns.get_level_values(0):
                continue
            d = Y[tk].dropna(subset=["Close"])
            if len(d) < 300:
                continue
            c = d["Close"].to_numpy(float)
            v = d["Volume"].to_numpy(float)
            for lo_i, hi_i, end_i in zigzag_legs(c):
                if c[hi_i] / c[lo_i] - 1 < MIN_GAIN or hi_i - lo_i < 40:
                    continue
                r = leg_row(tk, d.index, c, d["High"].to_numpy(float), d["Low"].to_numpy(float), v, None, None,
                            lo_i, hi_i, end_i, t2i, "classic_1995_2016")
                r["ongoing"] = False
                if r["tier"] != "thin":
                    rows.append(r)
    except Exception as e:  # the panel list stands alone
        print("classics failed", e)
    mb = pd.DataFrame(rows).sort_values(["source", "peak_date"])
    # core model book (ours): liquid at the peak ($100M/day), 100%+ from the first 52-week high, no data jump
    mb["core"] = (mb.tier == "liquid_100m") & (mb.get("gain_from_first_52w_high_pct", 0).fillna(0) >= 100) & ~mb.data_jump
    mb.to_csv(OUT / "model_book.csv", index=False)
    json.dump(dict(rules=__doc__, n=len(mb), runs=mb.where(mb.notna(), None).to_dict("records")),
              open(OUT / "model_book.json", "w"), indent=1, default=str)
    print("core", int(mb.core.sum()), mb[mb.core].source.value_counts().to_dict())
    print(len(mb), mb.source.value_counts().to_dict(), mb.tier.value_counts().to_dict())
    print(mb[mb.core].sort_values("gain_pct", ascending=False).head(25)[["ticker", "start_date", "peak_date", "gain_pct", "first_rs90_date", "tier"]].to_string())


if __name__ == "__main__":
    main()
