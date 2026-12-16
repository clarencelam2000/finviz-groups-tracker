"""analyze_radar_position.py — "probe, then add" as ONE position per stock per wave (research only).

THEME-RADAR-POSITION (owner yes, 2026-12-14). The article's playbook: a 3-stock burst puts a young
theme on screen; early entries are cheap probes with tight stops, cut fast when the group shows no
follow-through, and add exposure when the theme proves it has legs. Every earlier test scored each
lot as its own trade, so it never measured the playbook as a position. This does.

For each fresh burst (a group's first burst day after QUIET quiet sessions = the wave start, day t)
and each member with MIN_DOLLAR_VOL_M+ per day, one position:

- probe: the first setup trigger (U&R of the 21 EMA / 10 EMA / prior-day low / 50 SMA, or a
  prior-day-high break; same definitions and stops as analyze_radar_stages) in the PROBE_WINDOW
  sessions after t, sized PROBE_SIZE units of risk;
- cut: at t + CUT_SESSION, if the group has had fewer than FT_MIN burst days since t (counting t),
  everything open is sold at that close and the position ends;
- adds: once the group has FT_MIN burst days, each new trigger up to t + ADD_WINDOW adds a lot of
  ADD_SIZE units (up to MAX_ADDS), with that trigger's own stop;
- every lot keeps its own stop (gap through it = the open); the whole position is sold on the first
  close below the trailing average (EXITS), or after MAX_HOLD sessions from the probe.

Position R = sum over lots of (lot size × lot R). One unit = the risk of one full lot. So a probe
that loses its stop costs −0.5R; a 10R add of size 1 is +10R. Variants put on different amounts of
risk, so `r_per_unit` (total R ÷ total risk units) is the fair comparison; tail lines (10R+) are in
position units, so a half-size probe needs a 20R move to count as 10R.

Variants, same waves and members, to see what each piece adds:
  single      first trigger, size 1, no cut, no adds (the old per-trade test, as one position)
  probe_cut   probe 0.5 + the cut, no adds
  probe_add   probe 0.5 + adds, no cut
  playbook    probe 0.5 + cut + adds (the article)
  add_only    no probe; first lot only once the group has follow-through, size 1, then adds

Survivorship as in the other radar studies (today's members for every past date).

Usage: python scripts/analyze_radar_position.py --bars-cache DIR [--range 10y] [--json OUT]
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
from theme_radar import load_baskets, name_flags  # noqa: E402
from analyze_radar_tails import atr  # noqa: E402
from analyze_theme_radar import MIN_NAMES, WARMUP  # noqa: E402
from analyze_radar_stages import (MIN_DOLLAR_VOL_M, R_LINES, SLIPPAGE_ATR, group_flags, load_bars,  # noqa: E402
                                  r_stats, setup_triggers)

# ── Research constants (README § Theme radar; change and re-run) ───────────
PROBE_WINDOW = 5      # sessions after the wave day in which the probe may trigger
PROBE_SIZE = 0.5      # probe risk, in units of a full lot's risk
CUT_SESSION = 10      # sessions after the wave day when follow-through is checked
FT_MIN = 3            # burst days since the wave (wave day included) that count as follow-through
ADD_WINDOW = 30       # last session after the wave day an add may trigger
ADD_SIZE = 1.0        # each add's risk, in full-lot units
MAX_ADDS = 2
MAX_HOLD = 120        # sessions from the first lot
EXITS = ("ema21", "sma50")
# Setup priority when several trigger the same day (first wins).
TRIGGER_PRIORITY = ("uar_ema21", "uar_ema10", "uar_pdl", "uar_sma50", "pdh")
VARIANTS = {
    "single": dict(probe=1.0, cut=False, adds=0, need_ft_first=False),
    "probe_cut": dict(probe=PROBE_SIZE, cut=True, adds=0, need_ft_first=False),
    "probe_add": dict(probe=PROBE_SIZE, cut=False, adds=MAX_ADDS, need_ft_first=False),
    "playbook": dict(probe=PROBE_SIZE, cut=True, adds=MAX_ADDS, need_ft_first=False),
    "add_only": dict(probe=ADD_SIZE, cut=False, adds=MAX_ADDS, need_ft_first=True),
}


def daily_trigger(o, h, l, c, e10, e21, s50):
    """PURE. One trigger per day by TRIGGER_PRIORITY: (entry, stop, intraday) arrays; nan = none.
    intraday = the pdh break (the entry happens during the day, so that day's low can stop it)."""
    n = len(c)
    ent, stp, intra = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, bool)
    trig = setup_triggers(o, h, l, c, e10, e21, s50)
    for name in reversed(TRIGGER_PRIORITY):
        idx, e, s = trig[name]
        ent[idx], stp[idx], intra[idx] = e, s, name == "pdh"
    return ent, stp, intra


def simulate_position(t, o, l, c, trail, a, ent, stp, intra, ft, *, probe=PROBE_SIZE, cut=True,
                      adds=MAX_ADDS, need_ft_first=False, probe_window=PROBE_WINDOW,
                      cut_session=CUT_SESSION, ft_min=FT_MIN, add_window=ADD_WINDOW,
                      add_size=ADD_SIZE, max_hold=MAX_HOLD):
    """PURE. One position for a wave that started on bar t.

    `ft` is the follow-through gate over all bars. Either a count (group burst days in [t, k]),
    which is compared with `ft_min`, or a boolean array: ft[k] True = "the group (or stock) has
    followed through by the close of k" (radar_measures FT gates; `ft_min` is then ignored).
    The cut at t + cut_session sells unless ft[that day] holds; an add on k needs ft[k − 1].

    Returns {"r", "lots", "cut", "first", "end"} or None when no lot was ever opened.
    """
    ft = np.asarray(ft)
    ft = ft if ft.dtype == bool else ft >= ft_min
    n = len(c)
    lots = []          # [size, entry, stop, risk, slip, day, open]
    first = None
    cut_done = False
    end = min(n - 1, t + add_window + max_hold)
    k = t + 1
    while k <= end:
        # 1) stops on lots opened before today
        for lot in lots:
            if lot[6] and lot[5] < k and l[k] <= lot[2]:
                px = lot[2] if np.isnan(o[k]) else min(o[k], lot[2])
                lot.append(px)
                lot[6] = False
        # 2) cut check (at the close of t + cut_session)
        if cut and not cut_done and k == t + cut_session and not ft[k]:
            for lot in lots:
                if lot[6]:
                    lot.append(c[k])
                    lot[6] = False
            cut_done = True
            break
        # 3) a new lot
        can_open = not np.isnan(ent[k]) and a[k - 1] > 0
        if can_open:
            if first is None:
                ok = (k <= t + probe_window) if not need_ft_first else (ft[k - 1] and k <= t + add_window)
                size = probe
            else:
                n_adds = len(lots) - 1
                ok = n_adds < adds and k <= t + add_window and ft[k - 1] and lots[-1][5] < k
                size = add_size
            slip = SLIPPAGE_ATR * a[k - 1]
            risk = ent[k] + slip - stp[k]
            if ok and risk > 0:
                lot = [size, ent[k], stp[k], risk, slip, k, True]
                if intra[k] and l[k] <= stp[k]:
                    lot.append(stp[k])
                    lot[6] = False
                lots.append(lot)
                if first is None:
                    first = k
        if first is not None:
            # 4) trail exit at the close (lots opened today wait for tomorrow)
            if c[k] < trail[k]:
                for lot in lots:
                    if lot[6] and lot[5] < k:
                        lot.append(c[k])
                        lot[6] = False
                if not any(x[6] for x in lots):
                    break
            if k - first >= max_hold:
                break
            if not any(x[6] for x in lots) and (len(lots) - 1 >= adds or k >= t + add_window):
                break
        elif k > t + (add_window if need_ft_first else probe_window):
            return None
        k += 1
    if first is None:
        return None
    last = min(k, n - 1)
    total, risk = 0.0, 0.0
    for lot in lots:
        risk += lot[0]
        px = lot[7] if len(lot) > 7 else c[last]
        if np.isnan(px):
            return None
        total += lot[0] * ((px - lot[4]) - (lot[1] + lot[4])) / lot[3]
    return {"r": total, "risk": risk, "lots": len(lots), "cut": cut_done, "first": first, "end": last}


def run(F, mem, gflags, start_pos):
    C = F["close"]
    A = atr(F["high"], F["low"], C)
    e10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
    e21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
    s50 = C.rolling(50, min_periods=50).mean()
    dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
    bd = gflags["burst_day"].astype(int).cumsum()
    fresh = gflags["fresh_burst"]
    rows = []
    for g, ss in mem.items():
        waves = np.nonzero(fresh[g].to_numpy())[0]
        waves = waves[waves >= start_pos]
        if not len(waves):
            continue
        cum = bd[g].to_numpy()
        for s in ss:
            o, h, l, c = (F[k][s].to_numpy() for k in ("open", "high", "low", "close"))
            a = A[s].to_numpy()
            trig = daily_trigger(o, h, l, c, e10[s].to_numpy(), e21[s].to_numpy(), s50[s].to_numpy())
            trails = {"ema21": e21[s].to_numpy(), "sma50": s50[s].to_numpy()}
            dvs = dv[s].to_numpy()
            for t in waves:
                if not (dvs[t] >= MIN_DOLLAR_VOL_M):
                    continue
                ft = cum - (cum[t - 1] if t > 0 else 0)
                for ex, trail in trails.items():
                    for v, kw in VARIANTS.items():
                        res = simulate_position(t, o, l, c, trail, a, *trig, ft, **kw)
                        if res:
                            rows.append({"group": g, "sym": s, "t": t, "exit": ex, "variant": v, **res})
    return pd.DataFrame(rows)


def summarize(P: pd.DataFrame, dates) -> dict:
    yr = np.array([d.year for d in dates])
    P = P.assign(year=yr[P.t.to_numpy()])
    out = {}
    for (ex, v), d in P.groupby(["exit", "variant"]):
        res = r_stats(d.r.to_numpy(), d.t.to_numpy())
        res["avg_lots"] = round(float(d.lots.mean()), 2)
        res["cut_pct"] = round(float(d.cut.mean() * 100), 1)
        res["total_r"] = round(float(d.r.sum()), 1)
        # R per unit of risk put on: variants risk different amounts (a probe is 0.5, adds are 1 each)
        res["r_per_unit"] = round(float(d.r.sum() / d.risk.sum()), 3)
        res["avg_risk"] = round(float(d.risk.mean()), 2)
        res["by_year"] = {str(y): {"exp": round(float(g.r.mean()), 2), "r_per_unit": round(float(g.r.sum() / g.risk.sum()), 3),
                                   "ge10": round(float((g.r >= 10).mean() * 100), 2), "n": int(len(g))}
                          for y, g in d.groupby("year")}
        out.setdefault(ex, {})[v] = res
    # paired by position: playbook minus single, same (group, sym, wave), per year
    paired = {}
    for ex, d in P.groupby("exit"):
        w = d.pivot_table(index=["group", "sym", "t"], columns="variant", values="r")
        y = yr[w.index.get_level_values("t").to_numpy()]
        for v in ("probe_cut", "probe_add", "playbook", "add_only"):
            if v not in w or "single" not in w:
                continue
            diff = (w[v].fillna(0) - w["single"].fillna(0))
            paired.setdefault(ex, {})[v] = {
                "mean_diff": round(float(diff.mean()), 3),
                "years_positive": f"{int((diff.groupby(y).mean() > 0).sum())}/{len(np.unique(y))}",
                "by_year": {str(k): round(float(x), 2) for k, x in diff.groupby(y).mean().items()}}
    out["paired_vs_single"] = paired
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--range", default="10y")
    ap.add_argument("--json", type=Path)
    args = ap.parse_args(argv)
    ind = load_baskets()["industry"]
    syms = sorted({yahoo_symbol(t) for v in ind.values() for t in v})
    F = load_bars(args.bars_cache, syms, args.range)
    C = F["close"]
    mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in ind.items()}
    mem = {g: c for g, c in mem.items() if len(c) >= MIN_NAMES}
    gflags = group_flags(name_flags(C, F["volume"]), mem)
    P = run(F, mem, gflags, WARMUP)
    out = {"span": [str(C.index[WARMUP].date()), str(C.index[-1].date())], "positions": int(len(P)),
           "r_lines": list(R_LINES), **summarize(P, C.index)}
    txt = json.dumps(out, indent=1, default=str)
    if args.json:
        args.json.write_text(txt)
    print(txt[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
