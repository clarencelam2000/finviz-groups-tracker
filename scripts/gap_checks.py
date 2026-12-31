#!/usr/bin/env python3
"""gap_checks.py — tonight's three checks on the Top 30 stocks up to 4 ATR above their 50-day, for the gap trade (GAP-CHECKS, 2026-12-30).

The trade: a Top 30 by RS stock opens over the prior day's high; buy the open, stop at the prior day's low, out at the first close under the 50-day. Three facts known the evening before
sorted its results in 2002-07, 2008-17 and 2018-26 (scripts/analyze_gap_filters.py, knowledge/gap-filters-2026-12.md):
  zone   QQQ closed ZONE_LOW to ZONE_HIGH % below its 52-week closing high
  near   the stock closed up to NEAR_ATR above its 50-day, in ATRs
  etf    the ETF it moved with most over CORR_SESSIONS closed no more than ETF_MAX % above its own 50-day
Two more facts, from the follow-up (scripts/analyze_gap_trend_width.py, knowledge/gap-trend-width-2026-12.md), beside the checks and not counted in them:
  trend  the Nasdaq's averages: "turn" = back over a 50-day that still falls (this trade's best market in all three periods), "up" / "down" = averages in order and all rising / falling
  a      the stock's 14-day ATR as % of its close; CALM_ATR_PCT or less = "calm"
Reads    data/themes/radar_recent.json (`stack`: the Top 30), the radar's cached charts (--bars-cache), data/themes/etf_board.json (ETF closes); one Yahoo request, QQQ.
Writes   data/themes/gap_checks.json (DERIVED, read by Watchlist -> Picks live and the Billboard) and one row per stock and night in data/themes/gap_checks.csv (append-only).
Run      python3 scripts/gap_checks.py --bars-cache /tmp/bars2y [--dry-run]       (theme_breadth.yml, after the ETF step)
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
RADAR, BOARD = ROOT / "data/themes/radar_recent.json", ROOT / "data/themes/etf_board.json"
OUT_JSON, OUT_CSV = ROOT / "data/themes/gap_checks.json", ROOT / "data/themes/gap_checks.csv"

# The study's cut-offs. Changing one means rerunning the study: the results the app shows (GAP_CHECKS_TESTED in docs/index.html) belong to these.
ZONE_LOW, ZONE_HIGH = 4.0, 15.0     # % QQQ is below its 52-week closing high: under 4 = near the highs, over 15 = deep decline
NEAR_ATR = 2.0                      # ATRs over the 50-day (edge_board.GAP_NEAR_ATR)
EXT_MAX = 4.0                       # stocks further above the 50-day than this were not in the study's trades: left out (scripts/analyze_live_labels.py EXT_MAX)
ETF_MAX = 7.0                       # % the stock's ETF is above its own 50-day
CORR_SESSIONS = 60                  # daily moves used to find that ETF
CALM_ATR_PCT = 4.0                  # ATR as % of price: at or under it a stock is "calm" (the study's CALM; the app reads it from `rules`)
TREND_BACK = {21: 5, 50: 10, 200: 20}      # average -> sessions its direction is read over (21 is an EMA), as in the study
WORST_SESSIONS = 60                 # "climbing out" = was more than ZONE_HIGH % down within this many sessions
ETFS = "XLK XLF XLE XLV XLI XLY XLP XLU XLB SMH IGV IBB XBI KRE KIE ITA XOP OIH GDX XME XHB ITB XRT IYT IYR IYZ IHI FXI EEM TAN".split()   # the study's: all trade since 2008
SCHEMA = 1
COLS = ["date", "ticker", "n", "zone", "near", "etf_ok", "qqq_below_high", "ext_atr", "etf", "etf_ext50"]


def qqq_read(close: pd.Series) -> dict:
    """PURE. How far below its 52-week closing high QQQ closed, the deepest of the last WORST_SESSIONS, whether that is in the zone, for how long, and when the zone was last on."""
    c = close.dropna()
    below = -((c / c.rolling(252, min_periods=60).max() - 1) * 100)
    on = ((below >= ZONE_LOW) & (below <= ZONE_HIGH)).to_numpy()
    run = 0
    while run < len(on) and on[-1 - run]:
        run += 1
    d = [str(x)[:10] for x in c.index]
    last_on = None
    if not on[-1] and on.any():
        e = int(np.nonzero(on)[0][-1])
        s = e
        while s > 0 and on[s - 1]:
            s -= 1
        last_on = {"start": d[s], "end": d[e]}
    worst = float(below.iloc[-WORST_SESSIONS:].max())
    return {"date": d[-1], "below": round(float(below.iloc[-1]), 1), "worst": round(worst, 1), "zone": bool(on[-1]), "out": bool(on[-1] and worst > ZONE_HIGH), "on_sessions": run, "last_on": last_on}


def trend_read(close: pd.Series) -> dict | None:
    """PURE. The Nasdaq's trend by its averages at the last close: state turn / up / down / "" (none of them), for how many closes in a row, % over the 50-day and which averages rise;
    when "turn" was last on. None without enough history for the 200-day's direction."""
    c = close.dropna()
    if len(c) < 200 + TREND_BACK[200]:
        return None
    M = {n: c.ewm(span=n, adjust=False, min_periods=n).mean() if n == 21 else c.rolling(n).mean() for n in TREND_BACK}
    up = {n: M[n] > M[n].shift(b) for n, b in TREND_BACK.items()}
    known = M[200].shift(TREND_BACK[200]).notna()
    st = pd.Series("", c.index)
    st[(c > M[50]) & ~up[50] & known] = "turn"
    st[(c > M[21]) & (M[21] > M[50]) & (M[50] > M[200]) & up[21] & up[50] & up[200] & known] = "up"
    st[(c < M[21]) & (M[21] < M[50]) & (M[50] < M[200]) & ~up[21] & ~up[50] & ~up[200] & known] = "down"
    s, d = st.to_numpy(), [str(x)[:10] for x in c.index]
    run = 1
    while run < len(s) and s[-1 - run] == s[-1]:
        run += 1
    last_on = None
    on = np.nonzero(s == "turn")[0]
    if s[-1] != "turn" and len(on):
        a = e = int(on[-1])
        while a > 0 and s[a - 1] == "turn":
            a -= 1
        last_on = {"start": d[a], "end": d[e]}
    return {"date": d[-1], "state": str(s[-1]), "run": run, "over50": round(float((c.iloc[-1] / M[50].iloc[-1] - 1) * 100), 1), "rising": [int(up[n].iloc[-1]) for n in TREND_BACK], "last_on": last_on}


def closest_etf(stock: np.ndarray, etfs: dict[str, np.ndarray]) -> tuple[str, float] | None:
    """PURE. (ETF, correlation) of the one whose last CORR_SESSIONS daily moves were most like the stock's; None when a price is missing."""
    moves = lambda x: np.diff(x[-CORR_SESSIONS - 1:]) / x[-CORR_SESSIONS - 1:-1]  # noqa: E731
    if len(stock) <= CORR_SESSIONS:
        return None
    a = moves(stock)
    if not np.isfinite(a).all() or a.std() == 0:
        return None
    got = {t: float(np.corrcoef(a, b)[0, 1]) for t, x in etfs.items() if len(x) > CORR_SESSIONS and np.isfinite(b := moves(x)).all() and b.std() > 0}
    best = max(got, key=got.get, default=None)
    return (best, got[best]) if best else None


def checks(zone: bool, ext: float, etf_ext: float | None) -> list[int]:
    """PURE. [zone, near, etf] as 1 / 0. No ETF read counts as passed, as in the study."""
    return [int(zone), int(ext <= NEAR_ATR), int(etf_ext is None or etf_ext <= ETF_MAX)]


def build(stack: dict, closes: dict[str, pd.Series], board: dict, qqq: pd.Series, stamp: str) -> dict:
    """PURE. The file the app reads. `stack` = the radar's Top 30 block, `closes` = each name's closes by date."""
    q = qqq_read(qqq)
    if not q["date"] == stack["date"] == board["as_of"]:
        raise ValueError(f"dates differ: QQQ {q['date']}, Top 30 {stack['date']}, ETFs {board['as_of']}")
    days = board["dates"]
    E = {t: np.array(board["etfs"][t]["c"], dtype=float) for t in ETFS if t in board["etfs"]}
    ext50 = {t: float((x[-1] / x[-50:].mean() - 1) * 100) for t, x in E.items()}
    names = {}
    for t, v in stack["names"].items():
        if v.get("ext") is None or not 0 < v["ext"] <= EXT_MAX:
            continue
        c = closes.get(t)
        s = None if c is None else c.set_axis([str(i)[:10] for i in c.index]).reindex(days).to_numpy(float)
        best = closest_etf(s, E) if s is not None else None
        x = round(ext50[best[0]], 1) if best else None
        k = checks(q["zone"], v["ext"], ext50[best[0]] if best else None)
        names[t] = {"n": sum(k), "k": k, "ext": v["ext"], "etf": best[0] if best else None, "r": round(best[1], 2) if best else None, "x": x,
                    "a": round(v["atr"] / v["c"] * 100, 2) if v.get("atr") and v.get("c") else None}
    return {"schema": SCHEMA, "generated_at": stamp, "date": q["date"], "trend": trend_read(qqq), "rules": {"calm": CALM_ATR_PCT, "zone": [ZONE_LOW, ZONE_HIGH], "near": NEAR_ATR, "etf": ETF_MAX, "corr_sessions": CORR_SESSIONS}, "qqq": q, "names": names}


def rows(out: dict) -> list[list]:
    """PURE. The log's rows for one night, in COLS order."""
    return [[out["date"], t, v["n"], *v["k"], out["qqq"]["below"], v["ext"], v["etf"] or "", "" if v["x"] is None else v["x"]] for t, v in sorted(out["names"].items())]


def append(path: Path, new: list[list]) -> int:
    """Adds the rows whose (date, ticker) isn't there yet: the first read of an evening stands."""
    have = set()
    if path.exists():
        with path.open(newline="") as f:
            have = {(r["date"], r["ticker"]) for r in csv.DictReader(f)}
    add = [r for r in new if (r[0], r[1]) not in have]
    fresh = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if fresh:
            w.writerow(COLS)
        w.writerows(add)
    return len(add)


def main(argv=None) -> int:
    import theme_radar as tr
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, help="the radar's dir of {SYM}.json charts; anything missing is fetched")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    stack, board = json.loads(RADAR.read_text()).get("stack") or {}, json.loads(BOARD.read_text())
    if not stack.get("names"):
        print("::error::gap_checks: the radar has no Top 30 block; keeping the old file")
        return 1
    now = tr._now_et()
    bars = {t: tr.drop_unsettled(b, now) for t, b in tr.fetch_bars(["QQQ", *stack["names"]], cache_dir=a.bars_cache).items()}
    if "QQQ" not in bars:
        print("::error::gap_checks: no QQQ bars; keeping the old file")
        return 1
    try:
        out = build(stack, {t: b["close"] for t, b in bars.items()}, board, bars["QQQ"]["close"], datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    except ValueError as e:
        print(f"::error::gap_checks: {e}; keeping the old file")
        return 1
    print(out["date"], out["qqq"], {i: sorted(t for t, v in out["names"].items() if v["n"] == i) for i in range(4)})
    if a.dry_run:
        return 0
    OUT_JSON.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(f"wrote {OUT_JSON.relative_to(ROOT)}; {append(OUT_CSV, rows(out))} rows logged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
