"""analyze_theme_radar.py — does the theme radar find groups that keep moving? (research only)

Measures the scans in scripts/theme_radar.py on our own baskets (Finviz industries and Finviz
themes, today's members) over ~2 years of Yahoo daily bars. Results:
knowledge/theme-radar-study-2026-12.md. Nothing here feeds the app.

Outcome: equal-weight basket return (log, compounded) over H sessions, entered at the close of
the session AFTER the signal (you see it after the close, act the next day), minus the mean of
every basket of the same type over the same window (the "excess"). Per rule, events are averaged
per date first (a day with 12 firing baskets doesn't outvote a day with 1), then across dates.
Industries are also scored on Finviz's own industry perf_day (data/industries/snapshots.csv,
point-in-time, full membership, 2026-06 on) to check the member-basket numbers aren't a
survivorship artefact.

Rules (all known at the signal close):
  burst_day       3+ names in the burst scan that day
  fresh_burst     burst_day with no burst_day in the prior QUIET sessions
  slow_trigger    leading share (above 50 & 150 EMA) reaches SLOW_SHARE% for the first time in QUIET sessions
  bonde3          3+ names up 15% in 10 sessions
  surge3          3+ names with volume >= 2x average on an up day
  top5_r3/top5_r10  baseline: the 5 baskets with the best 3- / 10-session return
  random5         control: 5 random baskets per date (seeded)
  crowd_<a>-<b>   leading share in [a, b)% (crowding curve)

Picks mode (--picks): every (date, ticker) in our picks history, its forward return from the
close of the session after the pick, minus the mean of that day's picks (per-date first, then
across dates), split by its industry's radar counts that day and by the stock's own flags.

Usage:
    python scripts/analyze_theme_radar.py --bars-cache DIR [--json OUT] [--since YYYY-MM-DD]
    python scripts/analyze_theme_radar.py --bars-cache DIR --picks
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from price_history import yahoo_symbol  # noqa: E402
from theme_radar import (  # noqa: E402
    LEAD_SLOW_SPAN, bars_from_chart, fetch_one, load_baskets, name_flags,
)

ROOT = Path(__file__).resolve().parent.parent
HORIZONS = (5, 10, 20)
QUIET = 20            # sessions without a burst day before a burst counts as fresh
MIN_NAMES = 3         # names needed for burst_day / bonde3 / surge3
SLOW_SHARE = 50.0     # slow trigger: leading share crosses this %
CROWD_EDGES = (0, 20, 40, 60, 80, 101)
TOPN = 5
SEED = 7
WARMUP = LEAD_SLOW_SPAN + 10   # sessions dropped at the start (150 EMA not settled)


def basket_returns(C: pd.DataFrame, members: dict[str, list[str]]) -> pd.DataFrame:
    """Equal-weight daily simple return per basket (dates x baskets)."""
    R = C.pct_change(fill_method=None)
    return pd.DataFrame({b: R[cols].mean(axis=1) for b, cols in members.items()})


def forward_excess(R: pd.DataFrame, h: int) -> pd.DataFrame:
    """Excess log return over sessions t+2 .. t+1+h (entry at the close of t+1)."""
    L = np.log1p(R)
    fwd = L.rolling(h).sum().shift(-(h + 1))
    return fwd.sub(fwd.mean(axis=1), axis=0)


def events_by_rule(counts: dict[str, pd.DataFrame], R: pd.DataFrame, rng) -> dict[str, pd.DataFrame]:
    """rule → boolean dates x baskets."""
    burst, lead, n_lead = counts["burst"], counts["lead"], counts["lead_n"]
    out = {}
    bd = burst >= MIN_NAMES
    out["burst_day"] = bd
    prior = bd.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)
    out["fresh_burst"] = bd & ~prior
    share = (lead / n_lead.where(n_lead >= 5)) * 100
    above = share >= SLOW_SHARE
    prior_above = above.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)
    out["slow_trigger"] = above & ~prior_above
    out["bonde3"] = counts["bonde"] >= MIN_NAMES
    out["surge3"] = counts["surge"] >= MIN_NAMES
    for n in (5, 8):
        out[f"burst{n}"] = burst >= n
        out[f"surge{n}"] = counts["surge"] >= n
    bshare = burst / counts["n"].where(counts["n"] >= 5) * 100
    out["burst_share20"] = bshare >= 20
    out["burst_and_surge"] = bd & (counts["surge"] >= MIN_NAMES)
    for k, w in (("top5_r3", 3), ("top5_r10", 10)):
        trail = np.log1p(R).rolling(w).sum()
        rank = trail.rank(axis=1, ascending=False)
        out[k] = rank <= TOPN
    rnd = pd.DataFrame(rng.random(R.shape), index=R.index, columns=R.columns)
    out["random5"] = rnd.rank(axis=1) <= TOPN
    for a, b in zip(CROWD_EDGES[:-1], CROWD_EDGES[1:]):
        out[f"crowd_{a}-{min(b, 100)}"] = (share >= a) & (share < b)
    return out


def score(ev: pd.DataFrame, fx: pd.DataFrame, regime: pd.Series | None = None) -> dict:
    """Per-date mean of event excess, then the mean over dates (pp) + share of dates > 0."""
    m = fx.where(ev)
    per_date = m.mean(axis=1).dropna()
    vals = m.to_numpy()[~np.isnan(m.to_numpy())]
    n_ev = int(len(vals))
    res = {"events": n_ev, "dates": int(len(per_date)),
           "mean_pp": round(float(np.expm1(per_date.mean()) * 100), 2) if len(per_date) else None,
           "pos_dates": round(float((per_date > 0).mean() * 100)) if len(per_date) else None,
           "event_pos": round(float((vals > 0).mean() * 100)) if n_ev else None}
    if regime is not None and len(per_date):
        for lab, mask in (("up", regime), ("down", ~regime)):
            pdx = per_date[mask.reindex(per_date.index).fillna(False).astype(bool)]
            res[f"{lab}_pp"] = round(float(np.expm1(pdx.mean()) * 100), 2) if len(pdx) else None
            res[f"{lab}_dates"] = int(len(pdx))
    return res


def how_early(C: pd.DataFrame, members: dict[str, list[str]], bd: pd.DataFrame, top=8) -> list[dict]:
    """Biggest trough→peak runs of each basket RELATIVE to the average basket, and where the
    first burst day landed inside them (relative, so a market-wide bottom doesn't count)."""
    R = basket_returns(C, members).iloc[1:]
    L = np.log1p(R.fillna(0))
    idx = np.exp(L.sub(L.mean(axis=1), axis=0).cumsum())
    rows = []
    for b in idx.columns:
        s = idx[b]
        best = (1.0, None, None)
        run_min, run_min_d = np.inf, None
        for d, v in s.items():
            if v < run_min:
                run_min, run_min_d = v, d
            if v / run_min > best[0]:
                best = (v / run_min, run_min_d, d)
        mult, trough, peak = best
        if trough is None:
            continue
        window = bd[b].loc[trough:peak]
        first = window[window].index.min() if window.any() else None
        rec = {"basket": b, "trough": str(trough.date()), "peak": str(peak.date()),
               "multiple": round(float(mult), 2), "first_burst": None}
        if first is not None and not pd.isna(first):
            at = s.loc[first]
            moved = (at / s.loc[trough] - 1) / (mult - 1) * 100 if mult > 1 else None
            rec.update({"first_burst": str(first.date()), "moved_pct": round(float(moved), 1),
                        "left_x": round(float(s.loc[peak] / at), 2)})
        rows.append(rec)
    rows.sort(key=lambda r: -r["multiple"])
    return rows[:top]


def finviz_industry_excess(h: int) -> pd.DataFrame:
    snap = pd.read_csv(ROOT / "data/industries/snapshots.csv", usecols=["date", "name", "perf_day"])
    snap["perf_day"] = pd.to_numeric(snap.perf_day, errors="coerce")
    P = snap.drop_duplicates(["date", "name"], keep="last").pivot(index="date", columns="name", values="perf_day")
    P.index = pd.to_datetime(P.index)
    return forward_excess(P.sort_index() / 100, h)


def picks_study(C, V, flags, baskets, cache_dir, regime=None, horizons=(5, 10)) -> dict:
    """Picks split by their industry's radar state and their own flags (see module doc)."""
    import picks_store
    df = picks_store.load_history_df(ROOT / "data/picks/history", usecols=["date", "ticker", "group"])
    df = df.drop_duplicates(["date", "ticker"])
    extra = sorted({yahoo_symbol(t) for t in df.ticker.unique()} - set(C.columns))
    add = {}
    for s_ in extra:
        pl = fetch_one(s_, cache_dir=cache_dir)
        b = bars_from_chart(pl) if pl else None
        if b is not None:
            add[s_] = b
    if add:
        C = C.join(pd.DataFrame({k: b["close"] for k, b in add.items()}), how="left")
        V = V.join(pd.DataFrame({k: b["volume"] for k, b in add.items()}), how="left")
        flags = name_flags(C, V, template=False)  # no trend template: unused here, and slow
    ind = baskets["industry"]
    mem = {b: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for b, v in ind.items()}
    cnt = {k: pd.DataFrame({b: flags[k][c].sum(axis=1) for b, c in mem.items() if c}) for k in ("burst", "surge")}
    bd = cnt["burst"] >= MIN_NAMES
    wave_start = bd & ~bd.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)
    new_wave = wave_start.rolling(5, min_periods=1).max().fillna(0).astype(bool)
    L = np.log1p(C.pct_change(fill_method=None))
    out = {}
    rows = []
    for d, t, g in zip(pd.to_datetime(df.date), df.ticker, df.group):
        sym = yahoo_symbol(t)
        if sym not in C.columns or d not in C.index or g not in cnt["burst"].columns:
            continue
        i = C.index.get_loc(d)
        rec = {"date": d, "sym": sym,
               "g_surge": int(cnt["surge"].at[d, g]), "g_burst": int(cnt["burst"].at[d, g]),
               "g_new_wave": bool(new_wave.at[d, g]),
               "s_burst": bool(flags["burst"].at[d, sym]), "s_surge": bool(flags["surge"].at[d, sym]),
               "s_lead": bool(flags["lead"].at[d, sym]), "s_lag": bool(flags["lag"].at[d, sym])}
        for h in horizons:
            w = L[sym].iloc[i + 2:i + 2 + h]
            rec[f"f{h}"] = float(w.sum()) if len(w) == h and w.notna().all() else np.nan
        rows.append(rec)
    R = pd.DataFrame(rows)
    buckets = {
        "all": R.index == R.index,
        "group surge 3+": R.g_surge >= 3, "group surge 5+": R.g_surge >= 5, "group surge 0": R.g_surge == 0,
        "group burst day": R.g_burst >= MIN_NAMES, "group no burst": R.g_burst < MIN_NAMES,
        "group new wave (5d)": R.g_new_wave,
        "stock burst": R.s_burst, "stock surge": R.s_surge,
        "stock Leading": R.s_lead, "stock Lagging": R.s_lag, "stock Mediocre": ~R.s_lead & ~R.s_lag,
        "stock burst + group burst day": R.s_burst & (R.g_burst >= MIN_NAMES),
        "stock surge + group surge 3+": R.s_surge & (R.g_surge >= 3),
    }
    for h in horizons:
        col = f"f{h}"
        ex = R[col] - R.groupby("date")[col].transform("mean")
        res = {}
        for name, m in buckets.items():
            sub = pd.DataFrame({"date": R.date[m], "ex": ex[m]}).dropna()
            pdm = sub.groupby("date").ex.mean()
            r_ = {"rows": int(len(sub)), "dates": int(len(pdm)),
                  "mean_pp": round(float(np.expm1(pdm.mean()) * 100), 2) if len(pdm) else None,
                  "pos_dates": round(float((pdm > 0).mean() * 100)) if len(pdm) else None}
            if regime is not None and len(pdm):
                up = regime.reindex(pdm.index).fillna(False).astype(bool)
                for lab, mk in (("up", up), ("down", ~up)):
                    r_[lab] = (round(float(np.expm1(pdm[mk].mean()) * 100), 2) if mk.any() else None, int(mk.sum()))
            res[name] = r_
        out[h] = res
    out["span"] = [str(R.date.min().date()), str(R.date.max().date())]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--since", default=None, help="score only signal dates on/after this date")
    ap.add_argument("--picks", action="store_true", help="split our picks by their group's radar state")
    args = ap.parse_args(argv)

    baskets = load_baskets()
    syms = sorted({yahoo_symbol(t) for b in baskets.values() for v in b.values() for t in v} | {"SPY"})
    bars = {}
    for s in syms:
        p = fetch_one(s, cache_dir=args.bars_cache)
        b = bars_from_chart(p) if p else None
        if b is not None:
            bars[s] = b
    C = pd.DataFrame({s: b["close"] for s, b in bars.items()}).sort_index()
    V = pd.DataFrame({s: b["volume"] for s, b in bars.items()}).reindex(index=C.index, columns=C.columns)
    spy = C.pop("SPY")
    V = V.drop(columns="SPY")
    regime = (spy > spy.rolling(50).mean())
    flags = name_flags(C, V, template=False)  # no trend template: unused here, and slow
    if args.picks:
        res = picks_study(C, V, flags, baskets, args.bars_cache, regime)
        print(f"picks {res['span']}: forward return minus the mean of that day's picks (pp)")
        for h in (5, 10):
            print(f"-- {h} sessions")
            for k, r in res[h].items():
                print(f"  {k:32s} rows {r['rows']:6d} dates {r['dates']:4d}  mean {r['mean_pp']!s:>6}pp  pos-dates {r['pos_dates']}%  up {r.get('up')} down {r.get('down')}")
        if args.json:
            args.json.write_text(json.dumps(res, indent=1, default=str))
        return 0
    dates = C.index[WARMUP:]
    if args.since:
        dates = dates[dates >= pd.Timestamp(args.since)]
    rng = np.random.default_rng(SEED)
    out = {"span": [str(dates[0].date()), str(dates[-1].date())], "types": {}}
    for btype, members in baskets.items():
        mem = {b: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns]
               for b, v in members.items()}
        mem = {b: c for b, c in mem.items() if len(c) >= MIN_NAMES}
        counts = {k: pd.DataFrame({b: flags[k][c].sum(axis=1) for b, c in mem.items()})
                  for k in ("burst", "lead", "bonde", "surge", "lead_ok", "priced")}
        counts["n"] = counts.pop("priced")
        counts["lead_n"] = counts.pop("lead_ok")
        R = basket_returns(C, mem)
        ev = {k: v.loc[dates] for k, v in events_by_rule(counts, R, rng).items()}
        res = {}
        for h in HORIZONS:
            fx = forward_excess(R, h).loc[dates]
            res[h] = {k: score(e, fx, regime) for k, e in ev.items()}
        tdata = {"baskets": len(mem), "results": res,
                 "how_early": how_early(C, mem, counts["burst"] >= MIN_NAMES),
                 "burst_days_per_session": round(float(ev["burst_day"].sum(axis=1).mean()), 2),
                 "fresh_per_session": round(float(ev["fresh_burst"].sum(axis=1).mean()), 2)}
        if btype == "industry":
            fv = {}
            for h in HORIZONS:
                fx = finviz_industry_excess(h)
                common = [c for c in fx.columns if c in R.columns]
                fxd = fx.reindex(index=dates)[common]
                fv[h] = {k: score(e[common], fxd, regime) for k, e in ev.items()
                         if not k.startswith("crowd")}
            tdata["finviz_outcome"] = fv
        out["types"][btype] = tdata
    txt = json.dumps(out, indent=1, default=str)
    if args.json:
        args.json.write_text(txt)
    for btype, t in out["types"].items():
        print(f"\n=== {btype}: {t['baskets']} baskets, {out['span']} — burst-day baskets/session "
              f"{t['burst_days_per_session']}, fresh {t['fresh_per_session']}")
        for h in HORIZONS:
            print(f"-- {h} sessions (member baskets)")
            for k, r in t["results"][h].items():
                print(f"  {k:14s} ev {r['events']:6d} dates {r['dates']:4d}  mean {r['mean_pp']!s:>6}pp  "
                      f"pos-dates {r['pos_dates']!s:>3}%  ev-pos {r['event_pos']!s:>3}%  "
                      f"up {r.get('up_pp')!s:>6} ({r.get('up_dates')})  down {r.get('down_pp')!s:>6} ({r.get('down_dates')})")
            if "finviz_outcome" in t:
                print(f"-- {h} sessions (Finviz industry perf, point-in-time)")
                for k, r in t["finviz_outcome"][h].items():
                    print(f"  {k:14s} ev {r['events']:6d} dates {r['dates']:4d}  mean {r['mean_pp']!s:>6}pp  "
                          f"pos-dates {r['pos_dates']!s:>3}%  ev-pos {r['event_pos']!s:>3}%")
        print("-- how early (biggest runs):")
        for r in t["how_early"]:
            print("  ", r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
