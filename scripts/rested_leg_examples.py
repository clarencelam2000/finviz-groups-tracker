"""rested_leg_examples.py — every rested-leg setup in Top 20 RS for given years, as chart data.

Research only (STOCKBEE-RESTED-LEG, 2026-12-20). Feeds the owner's examples page (a claude.ai page, not
the app). The label is analyze_momentum_rank_triage.py's tuned triage: Top 20 RS after the gate, 40-day
high >= 1.9x the 40-day low, >= 3 sessions since the 10-day high, no single day >= 60% of the 40-day log
move. A setup = the label's days on one stock, a new setup once the label has been off > GAP sessions.

For each setup: the first label day's close, the leg (40-day low and high and their dates), rest, the
biggest day's share, the 3-day / 50-day average volume, the close 5 / 20 / 60 sessions later, the best high and worst low of the next 20
sessions, and the ledger's U&R trades taken while the label was on (from the triage trade table).
Summary per year: the same 20-session change for every Top 20 RS name-day (control), and R/trade of
labelled vs other Top 20 RS U&R trades.

Rerun (bars from the cache; nothing is fetched):
    python3 scripts/rested_leg_examples.py --bars-cache /tmp/bars10y \
        --trades knowledge/stockbee/triage_trades.pkl --years 2024 2025 2026 --out /path/to/page
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank_triage as tri  # noqa: E402

GAP = 5          # sessions off before a new setup starts
PAD_BEFORE = 70  # sessions of bars kept before the first setup of a year (for the chart window)


def r(x):
    return None if x is None or x != x else round(float(x), 3 if abs(x) < 10 else 2)


def year_data(year: int, T: pd.DataFrame) -> tuple[dict, dict]:
    g = tri.G
    F, C, Fe = g["F"], g["C"], g["Fe"]
    H, L = F["high"], F["low"]
    rs20 = g["Lf"]["rs20"]
    lab = (rs20 & (Fe["leg40"] >= 1.9) & (Fe["since_hi10"] >= 3) & ~(Fe["spike40"] >= 0.6)).fillna(False)
    idx = C.index
    V = F["volume"]
    vol3 = V.rolling(3).mean() / V.rolling(50).mean()   # the volume dry-up read (rested-leg features study)
    U = tri.uar(T)
    U = U[U["in_rs20"]]
    lr = tri.TUNED["big_leg"](U) & tri.TUNED["rested"](U) & ~tri.EVENT_GAP(U).fillna(False)
    UT = U[lr]
    on = lab.loc[str(year)]
    eps = []
    for s in on.columns[on.any()]:
        days = on.index[on[s]]
        groups, cur = [], [days[0]]
        for d in days[1:]:
            if idx.get_loc(d) - idx.get_loc(cur[-1]) > GAP:
                groups.append(cur)
                cur = [d]
            else:
                cur.append(d)
        groups.append(cur)
        for gd in groups:
            d0 = gd[0]; i0 = idx.get_loc(d0); c0 = C[s].iloc[i0]
            w = slice(max(0, i0 - 39), i0 + 1)
            lo_i, hi_i = L[s].iloc[w].idxmin(), H[s].iloc[w].idxmax()
            fwd = lambda n, i0=i0, c0=c0, s=s: None if i0 + n >= len(idx) else round((C[s].iloc[i0 + n] / c0 - 1) * 100, 1)  # noqa: E731
            nxt = slice(i0 + 1, min(len(idx), i0 + 21))
            mx = (H[s].iloc[nxt].max() / c0 - 1) * 100 if i0 + 1 < len(idx) else np.nan
            mn = (L[s].iloc[nxt].min() / c0 - 1) * 100 if i0 + 1 < len(idx) else np.nan
            last = idx[min(len(idx) - 1, idx.get_loc(gd[-1]) + 1)]
            tr = UT[(UT["sym"] == s) & (UT["date"] >= d0) & (UT["date"] <= last)]
            eps.append({"sym": s, "start": str(d0.date()), "end": str(gd[-1].date()), "days": len(gd), "close": r(c0),
                        "leg_lo": r(L[s][lo_i]), "leg_lo_d": str(lo_i.date()), "leg_hi": r(H[s][hi_i]), "leg_hi_d": str(hi_i.date()),
                        "leg_pct": int(round((H[s][hi_i] / L[s][lo_i] - 1) * 100)), "rest": int(Fe["since_hi10"][s].iloc[i0]),
                        "gap_share": r(Fe["spike40"][s].iloc[i0]), "vol3": r(vol3[s].iloc[i0]), "f5": fwd(5), "f20": fwd(20), "f60": fwd(60),
                        "max20": r(mx), "min20": r(mn),
                        "trades": [{"date": str(x.date.date()), "setup": x.setup, "R": round(float(x.r_s50), 2), "hold": int(x.hold_s50),
                                    "stop_atr": round(float(x.stop_atr), 2), "stop_pct": round(float(x.stop_pct), 1)} for x in tr.itertuples()]})
    eps.sort(key=lambda e: (e["start"], e["sym"]))
    # chart bars for the year's stocks
    syms = sorted({e["sym"] for e in eps})
    a = max(0, idx.get_loc(on.index[0]) - PAD_BEFORE)
    b = min(len(idx) - 1, idx.get_loc(on.index[-1]) + 65)
    sl = slice(a, b + 1)
    e21 = C.ewm(span=21, adjust=False).mean(); s50 = C.rolling(50).mean()
    bars = {}
    for s in syms:
        bars[s] = {k: [r(v) for v in F[k][s].iloc[sl].to_numpy()] for k in ("open", "high", "low", "close")}
        bars[s]["e21"] = [r(v) for v in e21[s].iloc[sl].to_numpy()]
        bars[s]["s50"] = [r(v) for v in s50[s].iloc[sl].to_numpy()]
        bars[s]["lab"] = [int(bool(v)) for v in lab[s].iloc[sl].to_numpy()]
    data = {"year": year, "dates": [d.strftime("%Y-%m-%d") for d in idx[sl]], "bars": bars, "eps": eps}
    # summary
    f20 = np.array([e["f20"] for e in eps if e["f20"] is not None], float)
    ctl = (C.shift(-20) / C - 1).where(rs20).loc[str(year)].stack().dropna() * 100
    uy = U[U["year"] == year]; ly = lr[U["year"] == year]
    summ = {"year": year, "setups": len(eps), "stocks": len(syms),
            "f20_mean": round(float(f20.mean()), 1), "f20_median": round(float(np.median(f20)), 1), "f20_up": round(float((f20 > 0).mean() * 100)),
            "ctl_mean": round(float(ctl.mean()), 1), "ctl_median": round(float(ctl.median()), 1), "ctl_up": round(float((ctl > 0).mean() * 100)),
            "tr_lab_n": int(ly.sum()), "tr_lab_r": round(float(uy.loc[ly, "r_s50"].mean()), 2),
            "tr_rest_n": int((~ly).sum()), "tr_rest_r": round(float(uy.loc[~ly, "r_s50"].mean()), 2)}
    data["summary"] = summ
    return data, summ


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, default=Path("/tmp/bars10y"))
    ap.add_argument("--trades", type=Path, required=True)
    ap.add_argument("--years", type=int, nargs="+", default=[2024, 2025, 2026])
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    tri.build(args.bars_cache)
    T = pd.read_pickle(args.trades)
    for y in args.years:
        data, summ = year_data(y, T)
        (args.out / f"data-{y}.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
        print(json.dumps(summ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
