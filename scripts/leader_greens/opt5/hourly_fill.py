"""hourly_fill.py — fill realism check for the intraday-fill entries, with Yahoo 60-minute bars (2024-02 .. 2026-12).

Daily bars cannot say whether a U&R day that closed back under the level ever reclaimed it, or whether the day's low
came before or after the fill. So for every Top 30 event of the pessimistic sets (URPDLp, UR21p, UR50p) and PDH / INNR
since 2024-02 we walk the hourly bars of the signal day (rules ours):
  U&R: undercut = first bar whose low < level (or the open below it); fill = the first later bar that trades at/above the
       level (or the undercut bar itself if it CLOSES above the level); stop (owner) = 0.1 ATR under the low so far at
       the fill; same-day stop-out if a later bar of that day trades under the stop.
  PDH / INNR: fill = first bar whose high >= level (at the open if it opens above); stop = 0.1 ATR under the lowest low of
       the bars up to and including the fill bar; same-day stop-out as above.
From the next session on, the trade runs on daily bars exactly as the main study (exits 50SMA / 21EMA / 60-session hold /
3-ATR chandelier). Writes hourly_fill_events.csv and hourly_fill_summary.csv, and compares each daily-bar fill variant
(confirmed / certain / pessimistic / strict) with the hourly answer on the same events.
Rerun: python3 -I /mnt/project-files/leader-greens/opt5/hourly_fill.py
"""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
sys.path.insert(0, "/mnt/project-files/leader-greens/opt5")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g
from build_opt5 import SPEC, VNAMES, sim_batch

OUT = Path("/mnt/project-files/leader-greens/opt5")


def walk(bars, lvl, kind, atr):
    """bars: array (n,4) o,h,l,c in time order. Returns (filled, stop, same_day_stopped)."""
    if len(bars) == 0:
        return False, np.nan, False
    lo_so_far = np.inf
    under = False
    fill_k = -1
    for k, (o, h, l, c) in enumerate(bars):
        if kind == "ur":
            if not under:
                if l < lvl:
                    under = True
                    lo_so_far = min(lo_so_far, l)
                    if c > lvl:          # undercut and reclaimed inside this bar
                        fill_k = k
                        break
                continue
            lo_so_far = min(lo_so_far, l) if h < lvl else lo_so_far
            if h >= lvl:
                # bar trades back to the level: fill; the bar's low counts only if it opened under the level
                if o < lvl:
                    lo_so_far = min(lo_so_far, l)
                fill_k = k
                break
        else:
            lo_so_far = min(lo_so_far, l)
            if h >= lvl:
                fill_k = k
                break
    if fill_k < 0:
        return False, np.nan, False
    stop = lo_so_far - g.STOP_BUF_ATR * atr
    rest = bars[fill_k + 1:]
    stopped = bool(len(rest) and (rest[:, 2] <= stop).any())
    return True, stop, stopped


def main():
    E = pd.read_parquet(OUT / "events.parquet")
    ents = ["URPDLp", "UR21p", "UR50p", "PDH", "INNR"]
    ev = E[(E.date >= "2024-02-01") & E.entry.isin(ents) & E.top30].copy()
    Hh = pd.read_parquet(OUT / "hourly" / "hourly.parquet")
    Hh = Hh.sort_values(["ticker", "ts"])
    grp = {k: v[["o", "h", "l", "c"]].to_numpy(float) for k, v in Hh.groupby(["ticker", "date"])}
    D = g.base(g.load())
    H, L, C, O, A = (np.ascontiguousarray(D[k].to_numpy(float)) for k in "HLCOA")
    E21, S50 = (np.ascontiguousarray(D[k].to_numpy(float)) for k in ("e21", "s50"))
    res = []
    for r in ev.itertuples():
        b = grp.get((r.ticker, pd.Timestamp(r.date).normalize()))
        if b is None or len(b) < 4:
            res.append((np.nan, np.nan, np.nan))
            continue
        # scale check: hourly vs daily close must agree (split-adjusted both); skip if off by > 2%
        if abs(b[-1, 3] / r.close - 1) > 0.02:
            res.append((np.nan, np.nan, np.nan))
            continue
        kind = "ur" if r.entry.startswith("UR") else "bo"
        f, st, sd = walk(b, r.fill, kind, r.atr)
        res.append((float(f), st, float(sd)))
    ev["h_filled"], ev["h_stop"], ev["h_sameday"] = zip(*res)
    ev = ev[ev.h_filled.notna()].copy()
    fe = ev[ev.h_filled == 1].copy()
    ii, jj = fe.t.to_numpy(np.int64), fe.j.to_numpy(np.int64)
    en = fe.fill.to_numpy(float)
    stops = np.full((len(fe), 9), np.nan)
    stops[:, 0] = fe.h_stop.to_numpy(float)
    R, HOLD, WHY = sim_batch(H, L, C, O, A, E21, S50, ii, jj, en, stops, SPEC, g.SLIP_ATR, g.MAX_HOLD)
    keep = [v for v in VNAMES if v.startswith("R_st_01atr_daylow")]
    for v in keep:
        x = R[:, VNAMES.index(v)]
        sd = fe.h_sameday.to_numpy() == 1
        x = np.where(sd & np.isfinite(x), -1.0, x)
        fe["h" + v] = x
    fe["h_stop_atr"] = (fe.fill - fe.h_stop) / fe.atr
    ev = ev.merge(fe[["entry", "t", "j", "h_stop_atr"] + ["h" + v for v in keep]], on=["entry", "t", "j"], how="left")
    ev.to_csv(OUT / "hourly_fill_events.csv", index=False)
    # summary: hourly truth vs daily variants on the same days
    rows = []
    daily_map = {"URPDLp": ["URPDL", "URPDLx", "URPDLxS", "URPDLp", "URPDLpS"], "UR21p": ["UR21", "UR21p", "UR21pS"],
                 "UR50p": ["UR50", "UR50p", "UR50pS"], "PDH": ["PDH", "PDHS"], "INNR": ["INNR", "INNRS"]}
    sub_all = E[(E.date >= "2024-02-01") & E.top30]
    for ent in ents:
        x = ev[ev.entry == ent]
        for v in ("R_st_01atr_daylow_x_s50", "R_st_01atr_daylow_x_t60", "R_st_01atr_daylow_x_e21", "R_st_01atr_daylow_x_tr3"):
            hr = x["h" + v]
            d = g.dist(hr[x.h_filled == 1])
            row = dict(entry=ent, variant=v[2:], days=len(x), fill_rate=x.h_filled.mean(),
                       sameday_stop_rate=x.loc[x.h_filled == 1, "h_sameday"].mean(),
                       h_stop_atr_med=x.loc[x.h_filled == 1, "h_stop_atr"].median(),
                       hourly_n=d["n"], hourly_mean=d.get("mean"), hourly_median=d.get("median"), hourly_win=d.get("win"),
                       hourly_avg_win=d.get("avg_win"), hourly_10r=d.get("share_10r"), hourly_max=d.get("max"))
            keyset = set(zip(x.t, x.j))
            for dv in daily_map[ent]:
                y = sub_all[sub_all.entry == dv]
                y = y[[k in keyset for k in zip(y.t, y.j)]]
                row[f"daily_{dv}_n"] = len(y)
                row[f"daily_{dv}_mean"] = y[v].mean()
            rows.append(row)
    S = pd.DataFrame(rows)
    S.to_csv(OUT / "hourly_fill_summary.csv", index=False)
    pd.set_option("display.width", 250)
    print(S.round(3).T.to_string())


if __name__ == "__main__":
    main()
