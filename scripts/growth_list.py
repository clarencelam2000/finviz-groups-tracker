#!/usr/bin/env python3
"""growth_list.py — tonight's sales growers and their live record (GROWTH-LIST, 2026-12-25).

Stocks whose sales grow fast without new shares, in two groups. Study: knowledge/leader-fundamentals-2026-12.md (FUND-EARLY), on companies
worth $1B+ on the day, 2011-2026. Every cut-off is OURS.

  fast growth      sales up MIN_GROWTH (25) % or more on the year in each of the last two reported quarters
  few new shares   diluted share count up less than MAX_NEW_SHARES (10) % in the year
  k = "lead"       RS 90+. The next break of a prior day's high made +0.64R a trade, other RS 90+ stocks +0.41R
  k = "quiet"      the early-leaders universe (scripts/leader_edges.py em_eligible: $20M+ a day, $5+, RS 40-89, no RS 90 in 63 sessions)
                   with 0-3 of its six points. Doubled within a year 4.6% of the time, other quiet stocks 1.8%; breaks bought while still
                   quiet did no better than other quiet stocks' (+0.24R, +0.31R), so this group is watched, not traded
  s = 1            its industry's 200-day trend ranks 0.7 up to 0.9 (radar `group_slope`): with RS 90+ the break made +1.38R

  `diluted`        the same sales growth with MAX_NEW_SHARES (10) % or more new shares in the year (DILUTION-FLAG), any stock of the radar: shown as a
                   fact with its tested results on Lookup, Picks and Today. RS 90+ breaks of these made +0.05R a trade, others +0.41R

Two logs, written the evening a name is first seen and never rewritten:
  data/themes/growth_names.csv     every quiet name; growth_year.csv gets its result a year later
  data/themes/growth_signals.csv / growth_trades.csv   the tested trade of the RS 90+ names (next break of a prior day's high within 20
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
COMPANIES_JSON = THEMES / "sec_companies.json"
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
LEAD_RS = 90
STALE_DAYS = 200           # a report older than this is not used
YEAR = 252                 # sessions a name is followed; it can be logged again after that
EDGE = "gr"
TRADE = dict(name="Sales growers at RS 90+", entry="over", look=20, stop="day01", exit="s50", study="leader-fundamentals-2026-12.md")
NAME_COLS = ["date", "ticker", "close", "rs", "points", "g0", "g1", "sh", "industry", "rank", "logged_at"]
YEAR_COLS = ["date", "ticker", "ret", "high", "middle", "spy", "settled_at"]


def sales_up(f: list, today: str) -> bool:
    """PURE. f = a growth_facts row [end, filed, g0, g1, sh, first]: fast sales growth on a report that isn't stale, with a share count to
    judge it by. A report SEC took in after its close carries the next business day's date, so `filed` can be after `today`; the reader only
    ever sees public ones."""
    _, filed, g0, g1, sh, _ = f
    if None in (g0, g1, sh) or (date.fromisoformat(today) - date.fromisoformat(filed)).days > STALE_DAYS:
        return False
    return g0 >= MIN_GROWTH and g1 >= MIN_GROWTH


def is_grower(f: list, today: str) -> bool:
    """PURE. Fast sales growth with few new shares."""
    return sales_up(f, today) and f[4] < MAX_NEW_SHARES


def diluted(C, V, RS, facts: dict, today: str) -> dict:
    """PURE. {ticker: its numbers} for every radar stock whose fast sales growth came with new shares. rs = tonight's rating; liq = 1 when it
    trades enough for the lists here."""
    out = {}
    dv = (C * V).tail(50).mean()
    for t in sorted(facts):
        f = facts[t]
        if t in C.columns and sales_up(f, today) and f[4] >= MAX_NEW_SHARES:
            c, rs = C[t].iloc[-1], RS[t].iloc[-1]
            out[t] = {"g0": f[2], "g1": f[3], "sh": f[4], "end": f[0], "filed": f[1], "rs": int(rs) if np.isfinite(rs) else None, "liq": int(dv[t] >= le.EM_LIQ_DV and c >= le.EM_LIQ_PX)}
    return out


def tonight(C, V, H, RS, spy, industry_of: dict, ranks: dict, facts: dict, ciks: dict, today: str) -> tuple[list[dict], dict]:
    """PURE. (the list: RS 90+ names in strong industries, the other RS 90+ names, then the quiet ones; counts). Frames are sessions x Yahoo
    symbols, last row = tonight. Two share classes of one company count once: the one that trades more."""
    groups = le._groups(list(C.columns), industry_of)
    R, last_rs = RS.to_numpy(float), RS.iloc[-1].to_numpy(float)
    dv = (C * V).tail(50).mean().where(C.iloc[-1] >= le.EM_LIQ_PX)
    grow = [t for t, f in facts.items() if t in C.columns and is_grower(f, today) and np.isfinite(C[t].iloc[-1]) and np.isfinite(last_rs[C.columns.get_loc(t)])]
    grow.sort(key=lambda t: -np.nan_to_num(dv[t]))
    out, seen, n = [], set(), {"growers": 0, "early": 0}
    for t in grow:
        if ciks.get(t, t) in seen:
            continue
        seen.add(ciks.get(t, t))
        n["growers"] += 1
        j, f, ind = C.columns.get_loc(t), facts[t], industry_of.get(t)
        c, v, k, pts = C.iloc[:, j].to_numpy(float), V.iloc[:, j].to_numpy(float), None, None
        if last_rs[j] >= LEAD_RS and dv[t] >= le.EM_LIQ_DV:
            k = "lead"
        elif le.em_eligible(c, v, R[:, j]):
            peers = [p for p in groups.get(ind, []) if p != j]
            pts = le.em_signal(c, v, R[:, j], spy, last_rs[peers] if peers else [])["points"]
            if pts <= MAX_POINTS:
                k = "quiet"
            else:
                n["early"] += 1
        if k is None:
            continue
        rank, h = (ranks.get(ind) or [None, None])[1], H.iloc[-1, j]
        out.append({"t": t, "k": k, "c": eb._px(c[-1]), "h": eb._px(h) if np.isfinite(h) else None, "rs": int(last_rs[j]), "p": pts, "ind": ind, "rk": rank,
                    "s": int(rank is not None and STRONG[0] <= rank < STRONG[1]), "g0": f[2], "g1": f[3], "sh": f[4], "end": f[0], "filed": f[1], "first": f[5]})
    out.sort(key=lambda r: (r["k"] != "lead", -r["s"] if r["k"] == "lead" else 0, -r["rs"], r["t"]))
    return out, n


def new_names(items: list[dict], logged: list[dict], cal: list[str], stamp: str | None) -> list[dict]:
    """PURE. Rows for names seen on the list for the first time in YEAR sessions. cal = the sessions we have, oldest first."""
    last = {}
    for r in logged:
        last[r["ticker"]] = max(last.get(r["ticker"], ""), r["date"])
    since = cal[-YEAR - 1] if len(cal) > YEAR else ""
    return [{"date": cal[-1], "ticker": r["t"], "close": r["c"], "rs": r["rs"], "points": r["p"], "g0": r["g0"], "g1": r["g1"], "sh": r["sh"], "industry": r["ind"], "rank": r["rk"], "logged_at": stamp or ""}
            for r in items if r["t"] not in last or last[r["t"]] <= since]


def follow(logged: list[dict], done: dict, C, H, spy, liquid) -> tuple[dict, list[dict]]:
    """PURE. (the live record of every logged name; year results to file). Each name's change since its evening is set against the middle
    liquid stock's over the same days and SPY's; after a year its filed result stands. done = {(date, ticker): growth_year row}. Prices are
    read from tonight's split-adjusted bars, never from the log. A name with no bars any more is counted in `gone`, not hidden."""
    days = [d.strftime("%Y-%m-%d") for d in C.index]
    at = {d: i for i, d in enumerate(days)}
    X, HI = C.ffill().to_numpy(float), H.to_numpy(float)
    S = np.asarray(spy, float)
    ok = liquid.reindex(columns=C.columns, fill_value=False).to_numpy(bool)
    mid, rows, settled, gone = {}, [], [], 0
    for r in logged:
        key = (r["date"], r["ticker"])
        if key in done:
            rows.append({"date": key[0], "ticker": key[1], **{c: float(done[key][c]) if done[key][c] not in ("", None) else np.nan for c in ("ret", "high", "middle", "spy")}})
            continue
        i = at.get(r["date"])
        if i is not None and i == len(days) - 1:
            continue
        j = C.columns.get_loc(r["ticker"]) if r["ticker"] in C.columns else None
        if i is None or j is None or not np.isfinite(X[i, j]):
            gone += 1
            continue
        k = min(i + YEAR, len(days) - 1)
        if (i, k) not in mid:
            g = ok[i] & np.isfinite(X[i]) & np.isfinite(X[k])
            mid[i, k] = float(np.median(X[k, g] / X[i, g] - 1)) if g.any() else np.nan
        row = {"date": key[0], "ticker": key[1], "ret": X[k, j] / X[i, j] - 1, "high": np.nanmax(np.append(HI[i + 1:k + 1, j], X[i, j])) / X[i, j] - 1, "middle": mid[i, k], "spy": S[k] / S[i] - 1}
        rows.append(row)
        if i + YEAR < len(days):
            settled.append({a: (round(float(b), 4) if np.isfinite(b) else None) if a not in ("date", "ticker") else b for a, b in row.items()})
    if not rows:
        return {"n": 0, "gone": gone}, settled
    d = pd.DataFrame(rows)
    pct = lambda x, nd=1: round(float(x) * 100, nd) if np.isfinite(x) else None  # noqa: E731
    return {"n": len(d), "gone": gone, "avg": pct(d.ret.mean()), "mid": pct(d.middle.mean()), "spy": pct(d.spy.mean()), "ahead": pct((d.ret > d.middle).mean(), 0),
            "doubled": int((d.high >= 1).sum())}, settled


def trade_log(items: list[dict], signals: list[dict], results: list[dict], bars: dict, last: str, stamp: str | None) -> tuple[dict, list[dict], list[dict], list[dict]]:
    """PURE. (scores, newest trades, signals to append, results to append) for the tested trade of the RS 90+ names, run by
    edge_board.py's engine with our edge added for the time of the call (its own list, and Today's Live edges, stay as they are)."""
    eb.EDGES[EDGE] = TRADE
    try:
        book = eb.Book(bars, last)
        settled = {(r["edge"], r["ticker"], r["date"]): r for r in results}
        sig = eb.new_signals([(EDGE, r["t"], last, "strong" if r["s"] else "other") for r in items if r["k"] == "lead"], signals, settled, book, stamp, last)
        signals = signals + sig
        closed = eb.settle(signals, settled, book, stamp)
        board, trades = eb.scoreboard(signals, settled | {(r["edge"], r["ticker"], r["date"]): r for r in closed}, book, {})
        return {k: board[EDGE][k] for k in ("sig", "wait", "none", "open", "closed", "lost", "n", "r", "win")}, trades[:12], sig, closed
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
    radar_syms = {tr.yahoo_symbol(t) for b in baskets.values() for v in b.values() for t in v}
    logged, done = eb.read_csv(NAMES_CSV), {(r["date"], r["ticker"]): r for r in eb.read_csv(YEAR_CSV)}
    signals, results = eb.read_csv(SIGNALS_CSV), eb.read_csv(TRADES_CSV)
    over = {(r["date"], r["ticker"]) for r in results}
    # logged names that left the radar (under $1B, renamed groups) keep being followed: losers must not drop out of the record
    followed = {r["ticker"] for r in logged if (r["date"], r["ticker"]) not in done} | {r["ticker"] for r in signals if (r["date"], r["ticker"]) not in over}
    bars = {t: tr.drop_unsettled(b, now) for t, b in tr.fetch_bars(sorted(radar_syms | followed | {"SPY"}), cache_dir=a.bars_cache).items()}
    if "SPY" not in bars or len(radar_syms & set(bars)) < tr.MIN_SYMBOL_SHARE * len(radar_syms):
        print(f"::error::growth_list: only {len(radar_syms & set(bars))} of {len(radar_syms)} symbols loaded; keeping the stored list")
        return 1
    spy = bars.pop("SPY")
    frame = lambda k: pd.DataFrame({s: b[k] for s, b in bars.items()}).sort_index()  # noqa: E731
    Ca = frame("close")
    Ca = Ca[Ca.index <= pd.Timestamp(last)]
    Ha = frame("high").reindex(index=Ca.index, columns=Ca.columns)
    if Ca.index[-1].strftime("%Y-%m-%d") != last:
        print(f"::error::growth_list: bars end {Ca.index[-1].date()}, the radar {last}; keeping the stored list")
        return 1
    C = Ca[[t for t in Ca.columns if t in radar_syms]]              # the radar's own names: RS, peers and the middle stock are read on these
    V, H = frame("volume").reindex(index=C.index, columns=C.columns), Ha[C.columns]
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
    ciks = {tr.yahoo_symbol(t): v[0] for t, v in json.loads(COMPANIES_JSON.read_text()).items()}
    items, n = tonight(Cf, V, H, RS, sp.to_numpy(float), ind, ranks, facts, ciks, last)
    shares = diluted(Cf, V, RS, facts, last)
    liquid = ((Cf * V).rolling(50, min_periods=50).mean() >= le.EM_LIQ_DV) & (C >= le.EM_LIQ_PX)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    quiet = [r for r in items if r["k"] == "quiet"]
    fresh = new_names(quiet, logged, [d.strftime("%Y-%m-%d") for d in C.index], stamp)       # a name the late run finds is logged that night too
    logged += fresh
    path, year = follow(logged, done, Ca, Ha, sp, liquid)
    if path["gone"]:
        print(f"::warning::growth_list: {path['gone']} logged names have no prices any more; the live record counts them as gone")
    score, trades, sig, closed = trade_log(items, signals, results, {**bars, "SPY": spy}, last, stamp)
    on = {}
    for r in logged:
        on[r["ticker"]] = max(on.get(r["ticker"], ""), r["date"])
    for r in quiet:
        r["on"] = on.get(r["t"])
    lead = [r for r in items if r["k"] == "lead"]
    out = {"schema": SCHEMA, "date": last, "generated_at": stamp, "facts_at": facts_file.get("generated_at"), "from": min((r["date"] for r in logged), default=None),
           "n": {**n, "lead": len(lead), "strong": sum(r["s"] for r in lead), "quiet": len(quiet), "facts": sum(v[2] is not None for v in facts.values())},
           "items": items, "diluted": shares, "names": path, "trades": score, "newest": trades}
    print(f"growth list {last}: {n['growers']} growers, {len(lead)} at RS 90+ ({out['n']['strong']} in a strong industry), {len(quiet)} quiet, {len(shares)} with new shares; "
          f"{len(fresh)} new names, {len(sig)} new trade signals, {len(closed)} settled; live {path}, trades {out['trades']}")
    if a.dry_run:
        print(pd.DataFrame(items).head(90).to_string())
        print(pd.DataFrame(shares).T.sort_values("rs", ascending=False).head(40).to_string())
        return 0
    eb.append_csv(NAMES_CSV, NAME_COLS, fresh)
    eb.append_csv(YEAR_CSV, YEAR_COLS, [{**r, "settled_at": stamp} for r in year])
    eb.append_csv(SIGNALS_CSV, eb.SIGNAL_COLS, sig)
    eb.append_csv(TRADES_CSV, eb.TRADE_COLS, closed)
    LIST_JSON.write_text(json.dumps(out, separators=(",", ":"), allow_nan=False) + "\n")
    print(f"wrote {LIST_JSON.relative_to(ROOT)} ({LIST_JSON.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
