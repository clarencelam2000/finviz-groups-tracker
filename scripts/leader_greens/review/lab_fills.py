#!/usr/bin/env python3
"""lab_fills.py — the Lab's trades (scripts/lab_trades.py) rerun under other entry fills, everything else identical
(list, gate, trend filter, 1 ATR stop cap, 50SMA / 21EMA exits, 120-session max, 0.02 ATR slippage a side).

Modes (one row per stock and day, first setup in the Lab's SETUPS order):
  close     the Lab as published: low < level < close, bought at the close, stop = the day's low.
  conf_lvl  same days, filled AT the level (the daily-bar hindsight fill: only days that closed back above).
  p         every day with low < level <= high is a fill at the level, stop = the day's low (opt5 "p" rule).
  p_b       p with the owner's stop, 0.1 ATR under the day's low.
  h_p       hourly walk (2024-02..2026-12, hourly-covered names) on the p days: fill at the first hourly bar back
            at the level after the undercut (or the undercut bar if it closes above), stop = the low so far,
            same-day stop if a later hourly bar trades at/under the stop.
  h_p_b     h_p with the stop 0.1 ATR under the low so far (owner).
  h_conf    hourly walk on the Lab's own days (close back above the level).
  h_conf_b  h_conf with the owner's stop.
  hc_*      the same four hourly modes with the conservative bar reading of analyze_ma_cross.py (a dip and recovery
            inside one hourly bar is bought at that bar's close; a bar opening above the level at its open).
Writes trades_<mode>.parquet here; never writes into the repo.
Run: python3 -I lab_fills.py /home/user/data/bars10y
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path("/home/claude/finviz-groups-tracker")
sys.path.insert(0, str(REPO / "scripts"))
import lab_trades as lt  # noqa: E402
import drendel_gaps as dg  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
from analyze_radar_stages import MAX_HOLD, SLIPPAGE_ATR, exit_trade, next_below  # noqa: E402

OUT = Path("/mnt/project-files/leader-greens/review/fills")
HOURLY = Path("/mnt/project-files/leader-greens/opt5/hourly/hourly.parquet")
H_FROM = "2024-02-01"
BUF = 0.1
MODES = ("close", "conf_lvl", "p", "p_b", "h_p", "h_p_b", "h_conf", "h_conf_b", "hc_p", "hc_p_b", "hc_conf", "hc_conf_b")
HB: dict = {}


def walk(bars, lvl, cons=False):
    """(filled, fill price, low_so_far, fill_bar). U&R walk as opt5/hourly_fill.py, without the stop buffer.
    cons=True (as analyze_ma_cross.py): a dip and recovery inside one bar is bought at that bar's CLOSE (the low may
    come after a cross at the level), and a later bar that opens above the level is bought at its open."""
    lo = np.inf
    under = False
    for k, (o, h, l, c) in enumerate(bars):
        if not under:
            if l < lvl:
                under = True
                lo = min(lo, l)
                if c > lvl:
                    return True, (c if cons else lvl), lo, k
            continue
        if h < lvl:
            lo = min(lo, l)
            continue
        if o < lvl:
            lo = min(lo, l)
        return True, (max(o, lvl) if cons else lvl), lo, k
    return False, np.nan, np.nan, -1


def work(ci):
    G = lt.G
    mem = G["inlist"][:, ci]
    if not mem.any():
        return {}
    o, h, l, c = (G["F"][x][:, ci] for x in ("open", "high", "low", "close"))
    a, e9, e10, e21, s50 = (G[k][:, ci] for k in ("A", "E9", "E10", "E21", "S50"))
    n = len(c)
    sym = G["cols"][ci]
    lag = lambda x: np.r_[np.nan, x[:-1]]  # noqa: E731
    lines = {"uar_pdl": lag(l), "uar_ema9": lag(e9), "uar_ema10": lag(e10), "uar_ema21": lag(e21), "uar_sma50": lag(s50)}
    with np.errstate(invalid="ignore"):
        hc = {k: (l < v) & (c > v) for k, v in lines.items()}
        hp = {k: (l < v) & (h >= v) for k, v in lines.items()}
    any_ = np.logical_or.reduce(list(hp.values()))
    nb50, nb21 = next_below(c, s50), next_below(c, e21)
    first = int(np.argmax(np.isfinite(c)))
    gaps = None
    out = {m: [] for m in MODES}
    for j in np.nonzero(any_)[0]:
        p = j - 1
        if j < aps.WARMUP or not mem[p] or not (a[p] > 0) or not (e9[p] > e9[p - 5]) or not (e21[p] > e21[p - 5]):
            continue
        date = G["dates"][j]
        hb = HB.get((sym, date)) if date >= H_FROM else None
        if hb is not None and (len(hb) < 4 or abs(hb[-1, 3] / c[j] - 1) > 0.02):
            hb = None
        conf = any(hc[k][j] for k in hc)
        f = None
        gk = gt = None
        cands = []
        if conf:
            nm = next(k for k, _ in lt.SETUPS if hc[k][j])
            su = sum(b for k, b in lt.SETUPS if hc[k][j])
            cands.append(("close", nm, su, c[j], l[j], False))
            cands.append(("conf_lvl", nm, su, lines[nm][j], l[j], False))
            if hb is not None:
                for pre, cons in (("h", False), ("hc", True)):
                    ok, en, lo, k = walk(hb, lines[nm][j], cons)
                    if ok:
                        for m, b in ((pre + "_conf", 0.0), (pre + "_conf_b", BUF)):
                            sp = lo - b * a[p]
                            sd = bool((hb[k + 1:, 2] <= sp).any())
                            cands.append((m, nm, su, en, sp, sd))
        nm = next(k for k, _ in lt.SETUPS if hp[k][j])
        su = sum(b for k, b in lt.SETUPS if hp[k][j])
        lv = lines[nm][j]
        cands.append(("p", nm, su, lv, l[j], False))
        cands.append(("p_b", nm, su, lv, l[j] - BUF * a[p], False))
        if hb is not None:
            for pre, cons in (("h", False), ("hc", True)):
                ok, en, lo, k = walk(hb, lv, cons)
                if ok:
                    for m, b in ((pre + "_p", 0.0), (pre + "_p_b", BUF)):
                        sp = lo - b * a[p]
                        sd = bool((hb[k + 1:, 2] <= sp).any())
                        cands.append((m, nm, su, en, sp, sd))
        for m, nm_, su_, en, sp, sd in cands:
            sta = (en - sp) / a[p]
            slip = SLIPPAGE_ATR * a[p]
            risk = en + slip - sp
            if sta > lt.STOP_CAP_ATR or not (risk > 0):
                continue
            if f is None:
                if gaps is None:
                    gaps = dg.gap_zones(h[first:], l[first:], c[first:], atr=a[first:])
                gk, gt = lt.gap_kind(gaps, h[first:], l[first:], c[first:], a[p], j - first)
                f = lt.facts_at(p, ci)
            stp = (en - sp) / en * 100
            first21 = nm_ == "uar_ema21" and f["pk"] >= lt.CK["peak"] and f["tch"] == 0
            pts, tb = lt.checklist(f, stp, first21)
            row = {"sym": sym, "j": int(j), "su": su_, "sta": sta, "stp": stp, "chg": (en / c[p] - 1) * 100,
                   "gap": gk, "gpt": gt, "pts": pts, "tb": tb, **f, "hcov": hb is not None, "conf": conf, "sd": sd,
                   "setup": nm_}
            for key, nbx in (("", nb50), ("21", nb21)):
                if sd:
                    px, k_ = sp, j
                else:
                    px, k_ = exit_trade(j, en, sp, o, l, c, nbx)
                row["r" + key] = (px - slip - (en + slip)) / risk
                row["hold" + key] = k_ - j
                if key == "":
                    ma = nbx[j + 1] if j + 1 < n else n
                    row["why"] = 0 if px <= sp else 1 if k_ == ma else 2 if k_ - j >= MAX_HOLD else 3
                    row["best"] = (np.nanmax(c[j:k_ + 1]) - en - 2 * slip) / risk
                    row["mv"] = row["r"] * risk / a[p]
            if j == n - 1:
                row.update(r=np.nan, r21=np.nan, hold=0, hold21=0, why=3, best=np.nan, mv=np.nan)
            out[m].append(row)
    return out


def main():
    cache = Path(sys.argv[1])
    ind, F, spy, qqq, share = lt.load(cache, "10y", fetch=False)
    lt.build(ind, F, spy, qqq)
    Hh = pd.read_parquet(HOURLY).sort_values(["ticker", "ts"])
    Hh["d"] = Hh["date"].dt.strftime("%Y-%m-%d")
    for (t, d), v in Hh.groupby(["ticker", "d"]):
        HB[(t, d)] = v[["o", "h", "l", "c"]].to_numpy(float)
    del Hh
    print(f"loaded {len(lt.G['cols'])} syms ({share:.1%}), {lt.G['dates'][0]}..{lt.G['dates'][-1]}, hourly days {len(HB)}",
          flush=True)
    todo = [i for i in range(len(lt.G["cols"])) if lt.G["inlist"][:, i].any()]
    res = {m: [] for m in MODES}
    with Pool(4) as pool:
        for part in pool.imap_unordered(work, todo, chunksize=8):
            for m, rows in part.items():
                res[m] += rows
    for m in MODES:
        T = pd.DataFrame(res[m]).sort_values(["j", "sym"]).reset_index(drop=True)
        T["date"] = [lt.G["dates"][j] for j in T["j"]]
        T.to_parquet(OUT / f"trades_{m}.parquet")
        print(m, len(T), flush=True)


if __name__ == "__main__":
    main()
