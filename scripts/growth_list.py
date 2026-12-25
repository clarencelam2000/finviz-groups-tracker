#!/usr/bin/env python3
"""growth_list.py — tonight's growth watch list and its live record (GROWTH-LIST, 2026-12-25).

The list: quiet stocks whose sales grow fast without new shares. Study: knowledge/leader-fundamentals-2026-12.md (FUND-EARLY): on companies
worth $1B+ on the day, 2011-2026, such names doubled within a year 4.6% of the time, other quiet names 1.8%. Every cut-off is OURS.

  fast growth   sales up MIN_GROWTH (25) % or more on the year in each of the last two reported quarters
  few new shares   diluted share count up less than MAX_NEW_SHARES (10) % in the year
  quiet         the early-leaders universe (scripts/leader_edges.py em_eligible: $20M+ a day, $5+, RS 40-89, no RS 90 in 63 sessions)
                with 0-3 of its six points (4+ is on the early-leaders card already)
  strong industry   200-day trend rank 0.7 up to 0.9 (radar `group_slope`): shown first; the study's trade was bought there

Two logs, written the evening a name is first seen and never rewritten:
  data/themes/growth_names.csv     every name that comes on the list; growth_year.csv gets its result a year later
  data/themes/growth_signals.csv / growth_trades.csv   the tested trade of strong-industry names (next break of a prior day's high within 20
                                   sessions, stop 0.1 ATR under that day's low, out on a close under the 50-day), scored by edge_board.py's engine
Writes data/themes/growth_list.json (DERIVED): tonight's names, both live records.

  python3 scripts/growth_list.py --bars-cache /tmp/bars2y            # nightly (theme_breadth.yml, after the radar)
  python3 scripts/growth_list.py --bars-cache /tmp/bars2y --dry-run  # print, write nothing
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_board as eb  # noqa: E402
import leader_edges as le  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "data" / "themes"
FACTS_JSON = THEMES / "growth_facts.json"
LIST_JSON = THEMES / "growth_list.json"
NAMES_CSV = THEMES / "growth_names.csv"
YEAR_CSV = THEMES / "growth_year.csv"
SIGNALS_CSV = THEMES / "growth_signals.csv"
TRADES_CSV = THEMES / "growth_trades.csv"
SCHEMA = 1

# ── Constants (ours; the study's) ──────────────────────────────────────────
MIN_GROWTH = 25.0
MAX_NEW_SHARES = 10.0
MAX_POINTS = 3
STRONG = (0.7, 0.9)
STALE_DAYS = 200           # a report older than this is not used
YEAR = 252                 # sessions a name is followed; it can be logged again after that
EDGE = "gr"
TRADE = dict(name="Growth list, strong industry", entry="over", look=20, stop="day01", exit="s50", study="leader-fundamentals-2026-12.md")
NAME_COLS = ["date", "ticker", "close", "rs", "points", "g0", "g1", "sh", "industry", "rank", "logged_at"]
YEAR_COLS = ["date", "ticker", "ret", "high", "middle", "spy", "settled_at"]


def is_grower(f: list, today: str) -> bool:
    """PURE. f = a growth_facts row [end, filed, g0, g1, sh, first]: the tested rule on a report that isn't stale."""
    _, filed, g0, g1, sh, _ = f
    if None in (g0, g1, sh) or (date.fromisoformat(today) - date.fromisoformat(filed)).days > STALE_DAYS or filed > today:
        return False
    return g0 >= MIN_GROWTH and g1 >= MIN_GROWTH and sh < MAX_NEW_SHARES


def tonight(C, V, H, RS, spy, industry_of: dict, ranks: dict, facts: dict, today: str) -> tuple[list[dict], dict]:
    """PURE. (the list, strongest industries first; counts). Frames are sessions x Yahoo symbols, last row = tonight."""
    groups = le._groups(list(C.columns), industry_of)
    R, last_rs = RS.to_numpy(float), RS.iloc[-1].to_numpy(float)
    out, n = [], {"growers": 0, "early": 0}
    for t, f in facts.items():
        if t not in C.columns or not is_grower(f, today):
            continue
        j = C.columns.get_loc(t)
        c, v = C.iloc[:, j].to_numpy(float), V.iloc[:, j].to_numpy(float)
        if not np.isfinite(c[-1]):
            continue
        n["growers"] += 1
        if not np.isfinite(last_rs[j]) or not le.em_eligible(c, v, R[:, j]):
            continue
        peers = [p for p in groups.get(industry_of.get(t), []) if p != j]
        s = le.em_signal(c, v, R[:, j], spy, last_rs[peers] if peers else [])
        if s["points"] > MAX_POINTS:
            n["early"] += 1
            continue
        ind = industry_of.get(t)
        rank = (ranks.get(ind) or [None, None])[1]
        h = H.iloc[-1, j]
        out.append({"t": t, "c": eb._px(c[-1]), "h": eb._px(h) if np.isfinite(h) else None, "rs": int(last_rs[j]), "p": s["points"], "ind": ind, "rk": rank,
                    "s": int(rank is not None and STRONG[0] <= rank < STRONG[1]), "g0": f[2], "g1": f[3], "sh": f[4], "end": f[0], "filed": f[1], "first": f[5]})
    out.sort(key=lambda r: (-r["s"], -(r["rk"] or 0) if r["s"] else 0, -r["rs"], r["t"]))
    return out, n


def new_names(items: list[dict], logged: list[dict], cal: list[str], stamp: str | None) -> list[dict]:
    """PURE. Rows for names seen on the list for the first time in YEAR sessions. cal = the sessions we have, oldest first."""
    last = {}
    for r in logged:
        last[r["ticker"]] = max(last.get(r["ticker"], ""), r["date"])
    since = cal[-YEAR] if len(cal) > YEAR else ""
    return [{"date": cal[-1], "ticker": r["t"], "close": r["c"], "rs": r["rs"], "points": r["p"], "g0": r["g0"], "g1": r["g1"], "sh": r["sh"], "industry": r["ind"], "rank": r["rk"], "logged_at": stamp or ""}
            for r in items if r["t"] not in last or last[r["t"]] <= since]


def follow(logged: list[dict], done: set, C, H, spy, liquid) -> tuple[dict, list[dict]]:
    """PURE. (the live record of every logged name; year results to file). Each name's change since its evening is set against the middle
    liquid stock's over the same days and SPY's. Prices are read from tonight's split-adjusted bars, never from the log."""
    days = [d.strftime("%Y-%m-%d") for d in C.index]
    at = {d: i for i, d in enumerate(days)}
    X, HI = C.ffill().to_numpy(float), H.to_numpy(float)
    S = np.asarray(spy, float)
    mid, rows, settled = {}, [], []
    for r in logged:
        i = at.get(r["date"])
        if i is None or r["ticker"] not in C.columns or i == len(days) - 1:
            continue
        j = C.columns.get_loc(r["ticker"])
        k = min(i + YEAR, len(days) - 1)
        if (i, k) not in mid:
            ok = liquid.iloc[i].to_numpy(bool) & np.isfinite(X[i]) & np.isfinite(X[k])
            mid[i, k] = float(np.median(X[k, ok] / X[i, ok] - 1)) if ok.any() else np.nan
        p = X[i, j]
        ret, top = X[k, j] / p - 1, np.nanmax(HI[i + 1:k + 1, j]) / p - 1
        row = {"date": r["date"], "ticker": r["ticker"], "ret": ret, "high": top, "middle": mid[i, k], "spy": S[k] / S[i] - 1}
        if not np.isfinite(ret):
            continue
        rows.append(row)
        if i + YEAR < len(days) and (r["date"], r["ticker"]) not in done:
            settled.append({a: round(float(b), 4) if isinstance(b, float) else b for a, b in row.items()})
    if not rows:
        return {"n": 0}, settled
    d = pd.DataFrame(rows)
    return {"n": len(d), "avg": round(d.ret.mean() * 100, 1), "mid": round(d.middle.mean() * 100, 1), "spy": round(d.spy.mean() * 100, 1),
            "ahead": round((d.ret > d.middle).mean() * 100), "doubled": int((d.high >= 1).sum()), "best": d.nlargest(1, "ret").ticker.iloc[0], "best_ret": round(d.ret.max() * 100)}, settled


def trade_log(items: list[dict], signals: list[dict], results: list[dict], bars: dict, last: str, stamp: str | None) -> tuple[dict, list[dict], list[dict], list[dict]]:
    """PURE. (scores, newest trades, signals to append, results to append) for the tested trade of the strong-industry names, run by
    edge_board.py's engine with our edge added for the time of the call (its own list, and Today's Live edges, stay as they are)."""
    eb.EDGES[EDGE] = TRADE
    try:
        book = eb.Book(bars, last)
        settled = {(r["edge"], r["ticker"], r["date"]): r for r in results}
        sig = eb.new_signals([(EDGE, r["t"], last, str(r["rk"])) for r in items if r["s"]], signals, settled, book, stamp, last)
        signals = signals + sig
        closed = eb.settle(signals, settled, book, stamp)
        board, trades = eb.scoreboard(signals, settled | {(r["edge"], r["ticker"], r["date"]): r for r in closed}, book, {})
        return {k: board[EDGE][k] for k in ("sig", "wait", "none", "open", "closed", "n", "r", "win")}, trades[:12], sig, closed
    finally:
        del eb.EDGES[EDGE]


def main(argv=None) -> int:
    import theme_radar as tr

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, help="the radar's dir of {SYM}.json chart payloads; anything missing is fetched")
    ap.add_argument("--dry-run", action="store_true", help="compute and print, write nothing")
    a = ap.parse_args(argv)
    if not FACTS_JSON.exists():
        print("::error::growth_list: no growth_facts.json (scripts/sec_growth.py writes it)")
        return 1
    facts_file, radar = json.loads(FACTS_JSON.read_text()), json.loads(eb.RADAR_JSON.read_text())
    last = radar["dates"][-1]
    stored = json.loads(LIST_JSON.read_text()).get("date") if LIST_JSON.exists() else None
    if stored and stored > last:
        print(f"::warning::growth_list: the radar ends on {last}, before the stored list; keeping the stored files")
        return 0
    baskets = tr.load_baskets()
    now = tr._now_et()
    symbols = sorted({tr.yahoo_symbol(t) for b in baskets.values() for v in b.values() for t in v})
    bars = {s: tr.drop_unsettled(b, now) for s, b in tr.fetch_bars([*symbols, "SPY"], cache_dir=a.bars_cache).items()}
    if "SPY" not in bars or len(bars) < tr.MIN_SYMBOL_SHARE * len(symbols):
        print(f"::error::growth_list: only {len(bars)} of {len(symbols)} symbols loaded; keeping the stored list")
        return 1
    spy = bars.pop("SPY")
    frame = lambda k: pd.DataFrame({s: b[k] for s, b in bars.items()}).sort_index()  # noqa: E731
    C = frame("close")
    C = C[C.index <= pd.Timestamp(last)]
    V, H = (frame(k).reindex(index=C.index, columns=C.columns) for k in ("volume", "high"))
    if C.index[-1].strftime("%Y-%m-%d") != last:
        print(f"::error::growth_list: bars end {C.index[-1].date()}, the radar {last}; keeping the stored list")
        return 1
    Cf = C.ffill(limit=5)
    ind = {}
    for g, ms in baskets.get(tr.BASKET_TYPE_INDUSTRY, {}).items():
        for t in ms:
            ind.setdefault(tr.yahoo_symbol(t), g)
    sl = radar.get("group_slope") or {}
    ranks = (sl.get("kinds") or {}).get("industry") or {} if sl.get("date") == last else {}
    if not ranks:
        print("::warning::growth_list: no industry trend ranks tonight, so no name is marked as in a strong industry")
    RS, sp = tr.rs_rating(C), spy["close"].reindex(C.index).ffill(limit=5)
    facts = {tr.yahoo_symbol(t): v for t, v in facts_file["names"].items()}
    items, n = tonight(Cf, V, H, RS, sp.to_numpy(float), ind, ranks, facts, last)
    liquid = ((Cf * V).rolling(50, min_periods=50).mean() >= le.EM_LIQ_DV) & (C >= le.EM_LIQ_PX)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cal = [d.strftime("%Y-%m-%d") for d in C.index]
    logged = eb.read_csv(NAMES_CSV)
    fresh = new_names(items, logged, cal, stamp) if stored != last else []
    logged += fresh
    path, year = follow(logged, {(r["date"], r["ticker"]) for r in eb.read_csv(YEAR_CSV)}, C, H, sp, liquid)
    score, trades, sig, closed = trade_log(items, eb.read_csv(SIGNALS_CSV), eb.read_csv(TRADES_CSV), {**bars, "SPY": spy}, last, stamp)
    on = {}
    for r in logged:
        on[r["ticker"]] = max(on.get(r["ticker"], ""), r["date"])
    for r in items:
        r["on"] = on.get(r["t"])
    out = {"schema": SCHEMA, "date": last, "generated_at": stamp, "facts_at": facts_file.get("generated_at"), "from": min((r["date"] for r in logged), default=None),
           "n": {**n, "quiet": len(items), "strong": sum(r["s"] for r in items), "facts": sum(v[2] is not None for v in facts.values())},
           "items": items, "names": path, "trades": score, "newest": trades}
    print(f"growth list {last}: {len(items)} quiet growers ({out['n']['strong']} in a strong industry) of {n['growers']} growers; "
          f"{len(fresh)} new names, {len(sig)} new trade signals, {len(closed)} settled; live {path}, trades {out['trades']}")
    if a.dry_run:
        print(pd.DataFrame(items).head(60).to_string())
        return 0
    eb.append_csv(NAMES_CSV, NAME_COLS, fresh)
    eb.append_csv(YEAR_CSV, YEAR_COLS, [{**r, "settled_at": stamp} for r in year])
    eb.append_csv(SIGNALS_CSV, eb.SIGNAL_COLS, sig)
    eb.append_csv(TRADES_CSV, eb.TRADE_COLS, closed)
    LIST_JSON.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(f"wrote {LIST_JSON.relative_to(ROOT)} ({LIST_JSON.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
