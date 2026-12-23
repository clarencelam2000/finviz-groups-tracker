"""market_breadth_live.py — daily Nasdaq-100 and S&P 500 breadth for the Today tab (MARKET-BREADTH, 2026-12-21).

Writes the DERIVED file data/market/breadth.json (rebuilt from scratch every run; no CSV, no append).
Owner ask (2026-12-21): use DeanFi's advance-decline data, starting with "constituents of the QQQ
under their 50 moving average … under 20, in the teens, under 10". DeanFi only covers the S&P 500 and
rewrites its own past each run, so this script computes both indices itself from Yahoo daily bars with
the same definitions (scripts/market_breadth.py) and today's members, and keeps DeanFi's latest S&P 500
reading beside ours as a cross-check. The PWA reads DeanFi's file directly for the intraday S&P 500 line.

Members: data/market/ndx_membership.csv (jmccarrell/n100tickers, rebuilt 2026-12-21) and
data/market/sp500_membership.csv (fja05680/sp500 sp500_ticker_start_end.csv). `--refresh-members`
re-downloads the S&P 500 table and replays this year's Nasdaq-100 changes; a failed refresh keeps the
committed files. Rows with an empty end_date are today's members.

The app shows facts only (owner directive): readings, dates, sessions since. Backtest results live in the
Lab tab and knowledge/market-breadth-study-2026-12.md.

Constants (3-places rule: here, README § Configurable parameters, CLAUDE.md):
  (history per member = theme_radar.RANGE, "2y": the 200-day average + ~300 sessions of output)
  BREADTH_SESSIONS     252     sessions of each series written to the JSON
  WASHOUT_LEVEL        20      % above the 50-day under which a session counts as a washout (the owner's
                               starting number, 2026-12-21; he also named the teens and 10)
  THRUST_FROM          20      thrust: % above the 50-day from under THRUST_FROM …
  THRUST_TO            60      … to over THRUST_TO …
  THRUST_WITHIN        15      … within this many sessions (our definition, study § Thrust)
  OVERHEAT_LEVEL       80      % above the 50-day at or over which a session counts as broad (study:
                               Top RS undercut & rally lost −0.12R a trade there, 6 of 21 years positive;
                               −0.44R with no washout in the prior 120 sessions)
  MIN_PRICED_SHARE     0.9     write nothing (keep the old file, exit 1) if fewer members than this share load
  MARKET_SETTLED_ET    16:15   a Yahoo bar dated today is dropped before this ET time (partial session)
  DEANFI_URL           DeanFi's daily_breadth.json on raw.githubusercontent.com (MIT licence)
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_breadth as mb  # noqa: E402
from theme_radar import Throttle, fetch_bars  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "market" / "breadth.json"
NDX_MEMBERS = ROOT / "data" / "market" / "ndx_membership.csv"
SPX_MEMBERS = ROOT / "data" / "market" / "sp500_membership.csv"
BREADTH_SESSIONS = 252
WASHOUT_LEVEL = 20
THRUST_FROM = 20
THRUST_TO = 60
THRUST_WITHIN = 15
OVERHEAT_LEVEL = 80
MIN_PRICED_SHARE = 0.9
MARKET_SETTLED_ET = (16, 15)
DEANFI_URL = "https://raw.githubusercontent.com/DeanFinancials/deanfi-data/main/advance-decline/daily_breadth.json"
# NOTE (BREADTH-CRASH, issue #690): this file 404s since ~2026-12-21 (fja05680 renamed it to
# "S&P 500 Ticker Intervals.csv", same columns), so the refresh warns and keeps the committed list.
# Not switched yet: the renamed file revises ~117 start dates, and overwriting the committed list would
# silently change the point-in-time S&P 500 study's reruns (rule 13). Tracked in SPRINT SPX-MEMBERS-URL.
SPX_MEMBERS_URL = "https://raw.githubusercontent.com/fja05680/sp500/master/sp500_ticker_start_end.csv"
NDX_CHANGES_URL = ("https://raw.githubusercontent.com/jmccarrell/n100tickers/{branch}/src/nasdaq_100_ticker_history/"
                   "n100-ticker-changes-{year}.yaml")
NDX_BRANCH = "main"
INDICES = (("ndx", "Nasdaq-100", NDX_MEMBERS), ("spx", "S&P 500", SPX_MEMBERS))
SERIES = (("p20", "pct_above_20"), ("p50", "pct_above_50"), ("p200", "pct_above_200"), ("adv_pct", "adv_pct"),
          ("near_high", "pct_near_high"), ("new_low", "pct_new_low"), ("mcclellan", "mcclellan"))


def current_members(path: Path) -> list[str]:
    """PURE-ish. Tickers with an empty end_date, Yahoo form (BRK.B → BRK-B)."""
    d = pd.read_csv(path, dtype=str).fillna("")
    return sorted({t.replace(".", "-") for t in d.loc[d["end_date"] == "", "ticker"]})


def episode_facts(p50: pd.Series, level=WASHOUT_LEVEL) -> dict:
    """PURE. The latest washout episode in a % above 50-day series (oldest first): the last session under
    `level`, sessions since it (0 = today), the episode's lowest reading and its date."""
    below = p50 < level
    window = {"window_start": p50.index[0] if len(p50) else None, "window_sessions": int(len(p50))}
    if not below.any():
        return {"level": level, "last_date": None, "sessions_since": None, "low": None, "low_date": None, **window}
    last = int(np.nonzero(below.to_numpy())[0][-1])
    first = last
    while first > 0 and below.iat[first - 1]:
        first -= 1
    ep = p50.iloc[first:last + 1]
    return {"level": level, "last_date": p50.index[last], "sessions_since": len(p50) - 1 - last,
            "low": round(float(ep.min()), 1), "low_date": ep.idxmin(), "start_date": p50.index[first], **window}


def thrust_facts(p50: pd.Series, lo=THRUST_FROM, hi=THRUST_TO, within=THRUST_WITHIN) -> dict:
    """PURE. The latest thrust: the first session over `hi` within `within` sessions of a session under `lo`."""
    v = p50.to_numpy()
    last_low, armed, hits = -10 ** 9, False, []
    for i, x in enumerate(v):
        if np.isnan(x):
            continue
        if x < lo:
            last_low, armed = i, True
        if armed and x > hi:
            if i - last_low <= within:
                hits.append(i)
            armed = False
    if not hits:
        return {"from": lo, "to": hi, "within": within, "last_date": None, "sessions_since": None}
    i = hits[-1]
    return {"from": lo, "to": hi, "within": within, "last_date": p50.index[i], "sessions_since": len(v) - 1 - i}


def overheat_facts(p50: pd.Series, level=OVERHEAT_LEVEL) -> dict:
    """PURE. Sessions in a row at/over `level` ending today (0 = not over today)."""
    run = 0
    for x in p50.to_numpy()[::-1]:
        if np.isnan(x) or x < level:
            break
        run += 1
    return {"level": level, "streak": run}


def index_payload(label: str, members: list[str], bars: dict[str, pd.DataFrame], sessions=BREADTH_SESSIONS) -> dict:
    """PURE. One index's JSON block from per-member bars."""
    have = [s for s in members if s in bars]
    if not have:
        return {"label": label, "members": len(members), "priced": 0}
    idx = sorted(set().union(*(bars[s].index for s in have)))
    C = pd.DataFrame({s: bars[s]["close"] for s in have}).reindex(idx)
    H = pd.DataFrame({s: bars[s]["high"] for s in have}).reindex(idx)
    L = pd.DataFrame({s: bars[s]["low"] for s in have}).reindex(idx)
    V = pd.DataFrame({s: bars[s]["volume"] for s in have}).reindex(idx)
    P = mb.breadth_panel(C, H, L, V)
    # Warm-up: until the longest average has a full window every name reads "not above" (0%), which
    # would look like a washout. Keep only sessions after it (and with at least half the names priced).
    P = P.iloc[max(mb.MA_LENGTHS):]
    P = P[P["n"] >= 0.5 * len(have)]
    tail = P.tail(sessions)
    out = {"label": label, "members": len(members), "priced": len(have),
           "missing": sorted(set(members) - set(have)), "dates": list(tail.index)}
    for key, col in SERIES:
        out[key] = [None if not np.isfinite(x) else round(float(x), 1) for x in tail[col]]
    last = P.iloc[-1]
    out["latest"] = {"date": P.index[-1], "n": int(last["n"]), "adv": int(last["adv"]), "dec": int(last["dec"]),
                     "p20": round(float(last["pct_above_20"]), 1), "p50": round(float(last["pct_above_50"]), 1),
                     "p200": round(float(last["pct_above_200"]), 1),
                     "near_high": round(float(last["pct_near_high"]), 1),
                     "new_high": int(last["new_high"]), "new_low": int(last["new_low"]),
                     "upvol_pct": None if not np.isfinite(last.get("upvol_pct", np.nan)) else round(float(last["upvol_pct"]), 1)}
    p50 = P["pct_above_50"]
    out["washout"] = episode_facts(p50)
    out["thrust"] = thrust_facts(p50)
    out["overheat"] = overheat_facts(p50)
    return out


def _get(url: str, timeout=30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def deanfi_check(get=_get) -> dict | None:
    """DeanFi's latest S&P 500 reading (or None). Never fatal."""
    try:
        d = json.loads(get(DEANFI_URL))
        x = d["data"]
        ma = x["moving_averages"]
        return {"date": x["date"], "generated_at": d["metadata"]["generated_at"],
                "p20": ma["above_20_day_ma"]["percentage"], "p50": ma["above_50_day_ma"]["percentage"],
                "p200": ma["above_200_day_ma"]["percentage"],
                "adv": x["advances_declines"]["advances"], "dec": x["advances_declines"]["declines"]}
    except Exception as e:  # noqa: BLE001
        print(f"::warning::market_breadth_live: DeanFi read failed ({e})")
        return None


def parse_n100_year(text: str) -> dict:
    """PURE. The n100tickers year file (a fixed, simple YAML layout) → {"tickers_on_Jan_1": [...],
    "changes": {date: {"union": [...], "difference": [...]}}}. No YAML library needed in the workflow."""
    doc: dict = {"tickers_on_Jan_1": [], "changes": {}}
    section, day, op = None, None, None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip() or line.strip() == "---":
            continue
        ind = len(line) - len(line.lstrip())
        tok = line.strip()
        if ind == 0:
            section = tok.rstrip(":") if tok.endswith(":") else None
            day = op = None
        elif section == "tickers_on_Jan_1" and tok.startswith("- "):
            doc["tickers_on_Jan_1"].append(tok[2:].strip())
        elif section == "changes":
            if tok.endswith(":") and not tok.startswith("- "):
                key = tok[:-1].strip().strip('"').strip("'")
                if key in ("union", "difference"):
                    op = key
                    doc["changes"].setdefault(day, {}).setdefault(op, [])
                else:
                    day, op = key, None
            elif tok.startswith("- ") and day and op:
                doc["changes"][day][op].append(tok[2:].strip())
    return doc


def ndx_changes(doc: dict, today: str) -> list[tuple[str, str, str]]:
    """PURE. (date, op, ticker) for every change dated on or before `today` (YYYY-MM-DD), in date order,
    removals before additions on the same day. n100tickers often lists a reconstitution before it takes
    effect; those later-dated changes are left for the run on or after their date."""
    out = []
    for day in sorted(doc.get("changes") or {}):
        if day > today:
            continue
        ops = doc["changes"][day]
        out += [(day, "difference", t) for t in ops.get("difference", []) or []]
        out += [(day, "union", t) for t in ops.get("union", []) or []]
    return out


def replay_ndx_year(doc: dict, today: str = "9999-12-31") -> list[str]:
    """PURE. n100tickers year file (tickers_on_Jan_1 + dated union/difference changes) → the members on
    `today` (changes dated after it are not applied)."""
    cur = set(doc["tickers_on_Jan_1"])
    for _, op, t in ndx_changes(doc, today):
        (cur.discard if op == "difference" else cur.add)(t)
    return sorted(cur)


def apply_ndx_changes(d: pd.DataFrame, changes: list[tuple[str, str, str]]) -> pd.DataFrame:
    """PURE. Apply dated changes to the interval table (ticker, start_date, end_date; blank end = member),
    stamping each with ITS OWN date. Idempotent: a removal of a non-member, an addition of a current member
    or an addition already on file (same ticker and start date, e.g. one that has since left) changes
    nothing, so replaying the whole year every night leaves the file as it is."""
    d = d.copy()
    for day, op, t in changes:
        open_rows = (d["ticker"] == t) & (d["end_date"] == "")
        if op == "difference" and open_rows.any():
            d.loc[open_rows, "end_date"] = day
        elif op == "union" and not open_rows.any() and not ((d["ticker"] == t) & (d["start_date"] == day)).any():
            closed_same_day = (d["ticker"] == t) & (d["end_date"] == day)
            if closed_same_day.any():  # removed and re-added the same day: keep one open row
                d.loc[closed_same_day, "end_date"] = ""
            else:
                d.loc[len(d)] = [t, day, ""]
    return d


def refresh_members(get=_get, today=None) -> None:
    """Best effort: re-download the S&P 500 table and today's Nasdaq-100 list. Keeps the files on failure."""
    today = today or datetime.now(ZoneInfo("America/New_York")).date()
    try:
        raw = get(SPX_MEMBERS_URL)
        d = pd.read_csv(io.BytesIO(raw), dtype=str)
        if ({"ticker", "start_date", "end_date"} <= set(d.columns) and 480 <= d["end_date"].isna().sum() <= 520
                and len(d) >= 1000):
            SPX_MEMBERS.write_bytes(raw)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::market_breadth_live: S&P 500 member refresh failed ({e}); kept the file")
    try:
        iso = today.isoformat()
        doc = parse_n100_year(get(NDX_CHANGES_URL.format(branch=NDX_BRANCH, year=today.year)).decode())
        if 95 <= len(replay_ndx_year(doc, iso)) <= 110:
            d = pd.read_csv(NDX_MEMBERS, dtype=str).fillna("")
            new = apply_ndx_changes(d, ndx_changes(doc, iso))
            if 95 <= int((new["end_date"] == "").sum()) <= 110 and not new.equals(d):
                new.to_csv(NDX_MEMBERS, index=False)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::market_breadth_live: Nasdaq-100 member refresh failed ({e}); kept the file")


def session_strings(bars: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """PURE. Index every frame by 'YYYY-MM-DD' strings. theme_radar.fetch_bars returns a DatetimeIndex,
    and Timestamps in the JSON made every evening run crash at json.dumps (BREADTH-CRASH, issue #690:
    breadth.json stuck at 2026-12-18 while the step showed green). Idempotent."""
    out = {}
    for s, b in bars.items():
        if isinstance(b.index, pd.DatetimeIndex):
            b = b.set_axis(pd.Index(b.index.strftime("%Y-%m-%d")), axis=0)
        out[s] = b
    return out


def drop_unsettled(bars: dict[str, pd.DataFrame], now_utc=None) -> dict[str, pd.DataFrame]:
    """PURE. Drop a bar dated today (ET) before MARKET_SETTLED_ET: it is a partial session."""
    now = (now_utc or datetime.now(timezone.utc)).astimezone(ZoneInfo("America/New_York"))
    if (now.hour, now.minute) >= MARKET_SETTLED_ET:
        return bars
    today = now.date().isoformat()
    return {s: (b[b.index != today]) for s, b in bars.items()}


def build(bars: dict[str, pd.DataFrame], members: dict[str, list[str]], deanfi=None, now_utc=None) -> dict:
    out = {"schema": 1, "generated_at": (now_utc or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
           "source": "Yahoo daily bars of today's members; definitions in scripts/market_breadth.py",
           "constants": {"washout_level": WASHOUT_LEVEL, "thrust_from": THRUST_FROM, "thrust_to": THRUST_TO,
                         "thrust_within": THRUST_WITHIN, "overheat_level": OVERHEAT_LEVEL,
                         "near_high_ratio": mb.NEAR_HIGH_RATIO, "hl_window": mb.HL_WINDOW},
           "indices": {}}
    bars = session_strings(bars)
    for key, label, _ in INDICES:
        out["indices"][key] = index_payload(label, members[key], bars)
    dates = [v["latest"]["date"] for v in out["indices"].values() if v.get("latest")]
    out["date"] = max(dates) if dates else None
    out["deanfi"] = deanfi
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh-members", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    if a.refresh_members:
        refresh_members()
    members = {key: current_members(path) for key, _, path in INDICES}
    syms = sorted(set().union(*members.values()))
    bars = fetch_bars(syms, throttle=Throttle())
    bars = drop_unsettled(session_strings({s: b for s, b in bars.items() if b is not None and len(b)}))
    share = len(bars) / max(1, len(syms))
    if share < MIN_PRICED_SHARE:
        print(f"::error::market_breadth_live: only {len(bars)}/{len(syms)} members priced; kept the old file")
        return 1
    doc = build(bars, members, deanfi_check())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(doc, separators=(",", ":"), allow_nan=False))  # NaN would be invalid JSON
    for key in doc["indices"]:
        x = doc["indices"][key]
        print(f"{key}: {x['priced']}/{x['members']} priced, latest {x.get('latest')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
