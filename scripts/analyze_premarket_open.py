"""Does a price over the prior high before the open mean an open over it? (GAP-PREOPEN, 2026-12-30)

The gap trade is bought at the open, so the names are only useful if they are known before it. This reads Yahoo's 5-minute bars with
pre-market (kept ~60 days) for tonight's stronger stocks (RS MIN_RS+, $MIN_DV_M a day, over their 50-day) and asks, per stock and day:
  - price over the prior day's high at READS (New York time): how often did it open over it, and how many of the opens over it were caught?
  - bought at 9:35 instead of the open: how much more or less was paid, in units of the risk to the prior low?
Each answer compares a stock with itself minutes later. It says nothing about returns: today's names, about 60 sessions.

Rerun:  python3 scripts/analyze_premarket_open.py --cache DIR     (about 1 call a second to Yahoo on an empty cache)
Check figure: see knowledge/gap-preopen-2026-12.md.
"""
import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parents[1]
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}?range=60d&interval=5m&includePrePost=true&events=split"
MIN_RS, MIN_DV_M, MIN_PRICE = 90, 20, 5   # which of tonight's stocks are read
READS = (480, 540, 555, 560, 565)          # 8:00, 9:00, 9:15, 9:20, 9:25: minutes past midnight; a read uses bars finished by then
HALF_DAYS = ("2026-11-27", "2026-12-24", "2027-11-26")   # 1 pm closes, as NYSE_EARLY_CLOSES in worker-cron/src/routing.js; extend for a later rerun
CALM = 4.0                                 # gap_checks.CALM_ATR_PCT
GAP_S = 1.0                                # seconds between Yahoo calls


def days_of(payload):
    """{date: [(minute, o, h, l, c)]} in New York time, blanks dropped."""
    r = payload["chart"]["result"][0]
    q, out = r["indicators"]["quote"][0], {}
    for i, t in enumerate(r.get("timestamp") or []):
        b = tuple(q[k][i] for k in ("open", "high", "low", "close"))
        if None in b:
            continue
        d = datetime.fromtimestamp(t, ET)
        out.setdefault(d.date().isoformat(), []).append((d.hour * 60 + d.minute, *b))
    return out


def rows_of(sym, payload):
    """One row per day: prior high and low, the open, the 9:35 price, the last pre-market price at each read, and a usual day's range."""
    if (payload["chart"]["result"][0].get("events") or {}).get("splits"):
        return []                          # levels either side of a split don't compare
    days, out, prev, tr = days_of(payload), [], None, []
    for d in sorted(days):
        end = 780 if d in HALF_DAYS else 960     # half days end at 1 pm; later bars are after-hours
        reg = [b for b in days[d] if 570 <= b[0] < end]
        if len(reg) < 30 or reg[0][0] != 570:
            prev = None
            continue
        hi, lo, c = max(b[2] for b in reg), min(b[3] for b in reg), reg[-1][4]
        if prev and len(tr) >= 14:
            pre = {r: next((b[4] for b in reversed(days[d]) if b[0] + 5 <= r), None) for r in READS}
            out.append({"t": sym, "d": d, "hi": prev[0], "lo": prev[1], "pc": prev[2], "o": reg[0][1], "p935": reg[0][4], "l935": reg[0][3],
                        "atr": sum(tr[-14:]) / 14 / prev[2] * 100, "pre": pre})
        tr.append(max(hi, prev[2]) - min(lo, prev[2]) if prev else hi - lo)
        prev = (hi, lo, c)
    return out


def reads(rows):
    """Per read: names over the prior high then, how many opened over it, and the share of all opens over it that were caught."""
    opened = [r for r in rows if r["o"] > r["hi"]]
    out = {}
    for m in READS:
        on = [r for r in rows if r["pre"][m] and r["pre"][m] > r["hi"]]
        far = [r for r in on if r["pre"][m] / r["hi"] - 1 >= 0.005]
        hit = lambda x: round(sum(r["o"] > r["hi"] for r in x) / len(x), 3) if x else None  # noqa: E731
        out[f"{m // 60}:{m % 60:02d}"] = {"over": len(on), "opened_over": hit(on), "over_by_half_pct": len(far), "opened_over_far": hit(far),
                                         "caught": round(sum(bool(r["pre"][m] and r["pre"][m] > r["hi"]) for r in opened) / len(opened), 3) if opened else None}
    return out


def later(rows):
    """Opens over the prior high: what 9:35 cost against the open, in R (risk = open to the prior low)."""
    x = [((r["p935"] - r["o"]) / (r["o"] - r["lo"]), r["l935"] <= r["lo"], r["p935"] <= r["hi"]) for r in rows if r["o"] > r["hi"] > r["lo"]]
    v = sorted(a for a, _, _ in x)
    n = len(v)
    return {"n": n, "mean_r": round(sum(v) / n, 3), "median_r": round(v[n // 2], 3), "p10": round(v[n // 10], 2), "p90": round(v[n * 9 // 10], 2),
            "stopped_by_935": round(sum(b for _, b, _ in x) / n, 3), "back_under_high_by_935": round(sum(b for *_, b in x) / n, 3)} if n else {"n": 0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", default="knowledge/gap_preopen/results.json")
    a = ap.parse_args(argv)
    rd = json.loads((ROOT / "data/themes/radar_recent.json").read_text())
    names = {s: dict(zip(rd["name_fields"], v)) for s, v in rd["names"].items()}
    syms = sorted(s for s, f in names.items() if (f.get("rs") or 0) >= MIN_RS and (f.get("dv") or 0) >= MIN_DV_M and (f.get("c") or 0) >= MIN_PRICE and (f.get("s50") or 9e9) < f["c"])
    cache = Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    rows, failed = [], []
    for s in syms:
        f = cache / f"{s}.json"
        if not f.exists():
            time.sleep(GAP_S)
            try:
                req = urllib.request.Request(URL.format(s), headers={"User-Agent": "Mozilla/5.0"})
                f.write_bytes(urllib.request.urlopen(req, timeout=20).read())
            except Exception as e:  # noqa: BLE001
                failed.append(f"{s}: {e}")
                if "429" in str(e):
                    sys.exit("Yahoo rate limit: stop, run again later (the cache keeps what is done)")
                continue
        rows += [r for r in rows_of(s, json.loads(f.read_text())) if r["d"] <= rd["dates"][-1]]     # today's unfinished session never counts
    calm, big = [r for r in rows if r["atr"] <= CALM], [r for r in rows if r["atr"] > CALM]
    days = sorted({r["d"] for r in rows})
    half = days[len(days) // 2]
    out = {"stocks": len(syms), "failed": failed, "days": [days[0], days[-1], len(days)], "rows": len(rows), "opened_over_share": round(sum(r["o"] > r["hi"] for r in rows) / len(rows), 3),
           "reads": {k: reads(v) for k, v in (("all", rows), ("calm", calm), ("bigger", big), ("first_half", [r for r in rows if r["d"] < half]), ("second_half", [r for r in rows if r["d"] >= half]))},
           "at_935": {k: later(v) for k, v in (("all", rows), ("calm", calm), ("bigger", big), ("first_half", [r for r in rows if r["d"] < half]), ("second_half", [r for r in rows if r["d"] >= half]))}}
    p = ROOT / a.out
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
