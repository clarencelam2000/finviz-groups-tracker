"""enhanced_volume_page_data.py — bars for the Enhanced Volume demo page (ENHANCED-VOLUME, 2026-12-22).

Writes one JSON: for each ticker, the last OHLC_SESSIONS daily bars (date, open, high, low, close) and up to
VOL_SESSIONS daily volumes (so the page can find highest-volume-in-a-year and in ~10 years). Tickers: the radar's
top RS names with dv >= MIN_DV_M $M/day (ours, stricter than the app's $15M floor) within NEAR_HIGH_PCT of the
52-week high (no 50-SMA gate: a demo list, not the app's Top RS bucket), TOP_N of them, plus EXTRA.
Yahoo's range=10y returns a little under VOL_SESSIONS bars. Yahoo daily chart, split-adjusted. Public market data only.

    python3 scripts/dev/enhanced_volume_page_data.py --out /tmp/evpage/bars.json
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

OHLC_SESSIONS = 504     # two years drawn on the page
VOL_SESSIONS = 2520     # ~10 years of volume for HVE
TOP_N = 22
MIN_DV_M = 50
NEAR_HIGH_PCT = 20
EXTRA = ["SPY", "QQQ", "NVDA", "PLTR", "TSLA", "AAPL", "META", "AMD"]


def fetch(sym: str) -> dict | None:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=10y&interval=1d&events=split"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=30).read())["chart"]["result"][0]
    except Exception:
        return None
    q = r["indicators"]["quote"][0]
    ts = r["timestamp"]
    rows = [(time.strftime("%Y-%m-%d", time.gmtime(t + r["meta"].get("gmtoffset", 0))), o, h, l, c, v)
            for t, o, h, l, c, v in zip(ts, q["open"], q["high"], q["low"], q["close"], q["volume"])
            if None not in (o, h, l, c, v)]
    if len(rows) < 60:
        return None
    sig = lambda x: float(f"{x:.5g}")  # noqa: E731
    o = rows[-OHLC_SESSIONS:]
    return {"d": [r[0] for r in o], "o": [sig(r[1]) for r in o], "h": [sig(r[2]) for r in o],
            "l": [sig(r[3]) for r in o], "c": [sig(r[4]) for r in o],
            "v": [int(r[5]) for r in rows[-VOL_SESSIONS:]], "first": rows[0][0], "nall": len(rows)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    d = json.loads((Path(__file__).resolve().parents[2] / "data/themes/radar_recent.json").read_text())
    f = d["name_fields"]
    rs, dv, h52 = f.index("rs"), f.index("dv"), f.index("h52")
    cand = [(v[rs], k) for k, v in d["names"].items()
            if v[rs] is not None and (v[dv] or 0) >= MIN_DV_M and (v[h52] if v[h52] is not None else -99) >= -NEAR_HIGH_PCT]
    top = [k for _, k in sorted(cand, reverse=True)[:TOP_N]]
    out = {"as_of": d["dates"][-1], "top_rs": top, "bars": {}}
    for s in top + [x for x in EXTRA if x not in top]:
        b = fetch(s)
        if b:
            out["bars"][s] = b
        time.sleep(0.6)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, separators=(",", ":")))
    print(len(out["bars"]), "tickers,", args.out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
