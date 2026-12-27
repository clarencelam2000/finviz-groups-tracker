"""patch.py — run the repo's own study scripts on companies as they were (DATED-UNIVERSE-RERUN, 2026-12-25). The method is OURS.

Every leader and Top RS study ranked and traded today's ~2,308 radar names ($1B+ today). A name that later sank below $1B or was bought is not among them, so
their past looks better than it was. Nothing in the studies' rules changes here: install() swaps only where prices and members come from.
  arm "dated"   every operating company in the wide panel; on each evening only those worth $1B+ that day are ranked or listed.
  arm "today"   today's radar names on the same price file, no size check: the control. It should land on the published figure.
  arm "liquid"  every name that trades $15M+ a day that evening, whatever its size: do the edges live under the app's $1B line?
  bars          the wide panel of scripts/early_leaders_hold (build_wide_panel.py, patch_ended.py), in $EL.
  industry      the app's Finviz industry where the name has one; otherwise the Finviz industry most of its Yahoo-industry peers have.
A name that stops trading has no price after its last day; checklist.py holds its open trades flat there (held_flat).
Windows: "pub" = 2016-12-21 to 2026-12-18, the published one; "early" = 2006-12 to 2018-06, trades counted to 2017-12: years no study here had seen; "first" = 2001-01 to 2008-06.
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts")]
EL = Path(os.environ.get("EL", "/tmp/el"))
WINDOWS = {"pub": ("2016-12-21", "2026-12-18"), "early": ("2006-12-01", "2018-06-29"), "first": ("2001-01-02", "2008-06-30")}
MCAP = float(os.environ.get("MCAP_GATE", 1e9))   # dose curve (MCAP-FLOOR-DOSE): $1B/$2B/$5B/$10B dated gates
STRICT = os.environ.get("MCAP_STRICT") == "1"    # strict: no $20M/day stand-in for a missing share count
ALIASES = ROOT / "knowledge" / "dated_universe" / "aliases.json"
LIQ_DV = 15e6           # the app's own $15M a day gate on the Top RS list
BENCH = ("SPY", "QQQ", "IWM")


def yahoo_to_finviz(yahoo: dict, finviz: dict) -> dict:
    """PURE. Finviz industry per name: its own, else the commonest one among names sharing its Yahoo industry."""
    votes = {}
    for s, g in finviz.items():
        if yahoo.get(s):
            votes.setdefault(yahoo[s], Counter())[g] += 1
    best = {y: c.most_common(1)[0][0] for y, c in votes.items()}
    return {**{s: best[y] for s, y in yahoo.items() if y in best}, **finviz}


def one_column_each(X, names, aliases):
    """A renamed company sits in the file under both tickers (aliases.py): the kept column takes any sessions only the other has, and the other goes blank."""
    at = {n: k for k, n in enumerate(names)}
    for old, new in aliases.items():
        i, j = at[old], at[new]
        gap = np.isfinite(X["C"][:, i]) & ~np.isfinite(X["C"][:, j])
        for m in X.values():
            m[gap, j] = m[gap, i]
            m[:, i] = np.nan


def panel(arm: str, window: str) -> dict:
    """Frames o/h/l/c/v (sessions x names), the member mask `uni`, and names -> Finviz industry."""
    import theme_radar as tr
    from price_history import yahoo_symbol
    m = pd.read_pickle(EL / "wide_meta.pkl")
    names, dates = list(m["names"]), pd.DatetimeIndex(m["dates"])
    a, b = dates.searchsorted(pd.Timestamp(WINDOWS[window][0])), dates.searchsorted(pd.Timestamp(WINDOWS[window][1]), "right")
    X = {k: np.array(np.load(EL / f"wide_{k}.npy", mmap_mode="r")[a:b]) for k in ("O", "H", "L", "C", "V", "SHR")}
    one_column_each(X, names, json.loads(ALIASES.read_text()))
    C = np.asarray(X["C"])
    dv = pd.DataFrame(C * np.nan_to_num(X["V"])).rolling(50, min_periods=20).mean().to_numpy()
    mcap = np.asarray(X["SHR"]) * C
    uni = (np.isfinite(mcap) & (mcap >= MCAP) if STRICT else np.where(np.isfinite(mcap), mcap >= MCAP, dv >= 20e6)) & np.isfinite(C)
    base = tr.load_baskets()["industry"]
    finviz = {yahoo_symbol(t): g for g, v in base.items() for t in v}
    bench = np.isin(names, BENCH)
    if arm == "today":
        keep = np.array([n in finviz for n in names]) & np.isfinite(C).any(0)
        uni = np.isfinite(C)
    else:
        if arm == "liquid":
            uni = (dv >= LIQ_DV) & np.isfinite(C)
        keep = uni.any(0)
    keep = keep & ~bench
    ind = yahoo_to_finviz(dict(zip(names, m["industry"])), finviz)
    j = np.where(keep)[0]
    cols, idx = [names[k] for k in j], dates[a:b]
    dt = np.float32 if os.environ.get("PANEL_F32") == "1" else np.float64   # f32: half the RAM on small hosts (MCAP-FLOOR-DOSE)
    F = {n: pd.DataFrame(np.asarray(X[k][:, j], dtype=dt), index=idx, columns=cols) for n, k in
         (("open", "O"), ("high", "H"), ("low", "L"), ("close", "C"), ("volume", "V"))}
    ix = {s: pd.DataFrame({n: np.asarray(X[k][:, names.index(s)], dtype=np.float64) for n, k in
                           (("open", "O"), ("high", "H"), ("low", "L"), ("close", "C"), ("volume", "V"))}, index=idx) for s in BENCH}
    return dict(F=F, uni=pd.DataFrame(uni[:, j], index=idx, columns=cols), ix=ix, ind={c: ind[c] for c in cols if c in ind})


def install(arm: str, window: str) -> dict:
    """Swap the studies' loaders for this panel. Import the study modules AFTER this call."""
    import theme_radar as tr
    P = panel(arm, window)
    F, uni, ix = P["F"], P["uni"], P["ix"]
    groups = {}
    for s, g in P["ind"].items():
        groups.setdefault(g, []).append(s)
    raw_score = tr.rs_score

    def rs_score(C):        # only that evening's members are ranked; everyone else has no rating, so no list can hold them
        return raw_score(C).where(uni.reindex(index=C.index, columns=C.columns).fillna(False))
    tr.rs_score = rs_score
    tr.load_baskets = lambda: {"industry": groups}
    real_fetch = tr.fetch_one

    def fetch_one(sym, rng=None, **k):
        if sym in ix:
            return {"_frame": ix[sym]}
        if sym in F["close"]:
            return {"_frame": pd.DataFrame({n: x[sym] for n, x in F.items()})}
        return None if k.get("cache_dir") else real_fetch(sym, rng=rng, **k)
    tr.fetch_one = fetch_one
    import analyze_radar_tails as art
    raw_ohlc = art.ohlc_from_chart
    art.ohlc_from_chart = lambda p: p["_frame"].dropna(subset=["close", "high", "low"]) if isinstance(p, dict) and "_frame" in p else raw_ohlc(p)
    import analyze_radar_stages as ars
    ars.load_bars = lambda cache, syms, rng: {k: v.copy() for k, v in F.items()}
    ars.fetch_one, ars.ohlc_from_chart = tr.fetch_one, art.ohlc_from_chart
    return P
