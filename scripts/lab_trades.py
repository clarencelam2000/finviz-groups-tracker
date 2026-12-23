#!/usr/bin/env python3
"""lab_trades.py — the trades behind the Lab tab's findings, one row each, plus tonight's list (LAB-LIVE, LAB-LIVE-2).

The Lab studies published averages. This writes the trades themselves, so the PWA can show for each
finding: which stocks meet it now, every past trade (winners, losers, a random draw) on its own chart,
and what the numbers become when a cutoff moves.

One row = one undercut and rally (U&R) of a Top RS name that passed the base rule:
  list     Top 30 by the RS rating of the session before (`rk1`, how Picks reads it) or Top 20 by the same
           day's rating (`rk0`, how the Stockbee studies read it), inside the pre-filter (close > SMA50,
           $15M+/day, within 20% of the 52-week closing high), then the gate (0 to 4 ATR above SMA50, in an
           industry with 5+ priced names). Read at the close BEFORE the entry (bar p = j - 1).
  entry    the day's low undercut the prior low, 9/10/21EMA or 50SMA (their values at p) and the close is
           back above it: bought at that close, stop at that day's low, stop at most 1 ATR.
  trend    EMA9 and EMA21 above their values 5 sessions earlier, at p.
  exit     the stop (at the open when it gaps under), else a close under a line, at most 120 sessions, 0.02 ATR
           slippage a side. Three are kept, each with its R, days held and reason: the 50SMA (`r`), the 21EMA
           (`r21`), and the 50SMA or QQQ closing under its own 50SMA (`rq`).
Every fact in a row is known at the prior close, except `stp`, `sta`, `su`, `gap`, `chg` (the entry day itself).

The second entry (lab_pdh*.json): the prior-day-high break. Same list, no trend filter (`up` says whether both EMAs
were rising) and no cap on the stop, as the breadth, overheat and divergence studies had it. Bought at the prior
high, or the open when it gaps over; stop at the prior day's low; a low through the stop on the entry day counts as
stopped (a daily bar can't order the two). `rdv` = R when sold at the close of the first string of 2+ falling-RSI-and-
PPO highs 3+ ATR above the 50SMA, blank when none came first (knowledge/divergence-followup-2026-12.md).
No prices are stored: R, percent and ATR facts don't change when a stock later splits. The app fetches the
bars of a trade's dates from the ticker worker (`/bars?t=X&from=…&to=…`) and draws entry, stop and exit on them.

Files (both DERIVED, columnar: {"cols": {name: [...]}, "dates": [...], ...}):
  data/research/lab_trades.json   closed history, 10 years, up to `cut` (exclusive)
  data/research/lab_live.json     every row from `cut` on, rewritten each night, + `now` (tonight's list)
  data/research/lab_pdh.json, lab_pdh_live.json   the same two for the prior-day-high break (no `now`)

Rerun (repo root; ~2,300 Yahoo requests, ~7 min; then ~4 min of computing on 4 cores):
  python3 knowledge/picks-sources/fetch10y.py /tmp/bars10y
  python3 scripts/lab_trades.py build --bars-cache /tmp/bars10y        # writes both files, prints the checks
  python3 scripts/lab_trades.py live  --bars-cache /tmp/bars2y         # nightly job (theme_breadth.yml)
  python3 scripts/lab_trades.py check | compare      # published vs rebuilt per finding | entry x exit table
Check figures (published → printed by `build`): headline 6/6 + 2 tiebreaks 217 positions +3.40R; rested leg
522 trades +3.27R; tested gap, Top 30 751 trades +1.13R. The published runs used the member lists of
2026-12-16..20; the lists refresh weekly, so a rebuild moves a little (the study doc records by how much).
Limits: today's members (stocks that were delisted are missing, which flatters the early years); the
cutoffs were read off these same years.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank as amr  # noqa: E402
import analyze_divergence_followup as adf  # noqa: E402
import analyze_divergence_streaks as ads  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
import drendel_gaps as dg  # noqa: E402
from analyze_radar_stages import MAX_HOLD, SLIPPAGE_ATR, exit_trade, next_below  # noqa: E402
from analyze_radar_tails import ohlc_from_chart  # noqa: E402
import market_state as mst  # noqa: E402
import radar_measures as rm  # noqa: E402
from price_history import yahoo_symbol  # noqa: E402
from theme_radar import Throttle, _now_et, drop_unsettled, fetch_one, load_baskets, trend_template  # noqa: E402
from yahoo_splits import clean_chart  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TRADES_JSON = ROOT / "data" / "research" / "lab_trades.json"
LAB_JSON = ROOT / "data" / "research" / "lab.json"
LIVE_JSON = ROOT / "data" / "research" / "lab_live.json"
PDH_JSON = ROOT / "data" / "research" / "lab_pdh.json"
PDH_LIVE_JSON = ROOT / "data" / "research" / "lab_pdh_live.json"
SCHEMA = 2

# ── Constants ──────────────────────────────────────────────────────────────
LIST_N = 30              # rows and tonight's list: Top N by the prior session's RS rating (TOP_RS_SLOTS)
LIST_N0 = 20             # rows: also Top N by the same day's rating (the Stockbee studies' list)
STOP_CAP_ATR = 1.0       # base rule: stop at most this many ATR under the entry
LIVE_KEEP_SESSIONS = 130  # rows younger than this stay in lab_live.json: > MAX_HOLD, so a row that moves to
                          # the history file is always closed
LIVE_FOLD_SESSIONS = 170  # lab_live.json longer than this → its closed rows move into lab_trades.json
LIVE_RANGE = "2y"        # Yahoo range of the nightly run (WARMUP 280 + LIVE_FOLD_SESSIONS must fit)
MIN_SYMBOL_SHARE = 0.9   # nightly run: fewer symbols loaded than this → keep the old file, exit 1
# the checklist and tiebreaks as studied (knowledge/rs-lab-round4-2026-12.md; PWA TOP_RS_CHECK / TOP_RS_TB_*)
CK = {"rs": 98, "dv": 175, "adr": 3, "stp": 1, "e21": 0.45, "peak": 2, "clus": 2, "days": 17}
TB = {"rs": 99, "stp": 3.4, "tts": 47, "brt": 0.5}
STRING_N, STRING_ATR = 2, 3.0   # rdv: a string of this many diverging highs, this many ATR above the 50SMA
TWIN_RSI, TWIN_DD, TWIN_CALM = 70, 0.08, 120   # QQQ price twin (knowledge/market-breadth-study-2026-12.md)

# setups in the studies' order (one trade per stock and day; the first name is the one kept)
SETUPS = (("uar_ema10", 4), ("uar_ema21", 8), ("uar_ema9", 2), ("uar_pdl", 1), ("uar_sma50", 16))
SEGS = ("both", "ftd", "up", "above50", "none")          # market segment codes, index = `mkt`
GAPS = ("none", "test", "near", "ur", "inside", "lost")  # how the entry day's low met an open up gap
WHYS = ("stop", "ma", "max", "open", "string")                  # why the trade ended
# decimals per stored column (None = integer)
DEC = {"sta": 2, "stp": 1, "adr": 1, "e21": 2, "leg": 2, "spk": 2, "vdu": 2, "brt": 1, "r": 2, "r21": 2,
       "rq": 2, "rdv": 2, "gp": 0, "best": 1, "mv": 1, "pk": 1, "chg": 1, "h52": 0}

G: dict = {}


# ── Pure pieces ────────────────────────────────────────────────────────────
def streak(x: pd.DataFrame) -> pd.DataFrame:
    """PURE. Consecutive True rows ending at each row, per column."""
    x = x.astype(int)
    cs = x.cumsum()
    return cs - cs.where(x == 0).ffill().fillna(0)


def rsi_wilder(c: pd.Series, n: int = 14) -> pd.Series:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def segment(my_up, own, ftd) -> np.ndarray:
    """PURE. Market segment code per session (index into SEGS)."""
    my_up, own, ftd = (np.asarray(x, bool) for x in (my_up, own, ftd))
    return np.select([my_up & (own | ftd), ~my_up & own, ~my_up & ftd, my_up], [0, 2, 1, 3], 4)


def webster_bits(spy: list, qqq: list) -> np.ndarray:
    """PURE. Webster states of both indexes → bit flags per session: 1 = up or follow-through in either,
    2 = follow-through in either, 4 = in trouble in both, 8 = out or in a rally try in both."""
    s, q = np.asarray(spy), np.asarray(qqq)
    a = lambda x, names: np.isin(x, names)  # noqa: E731
    return (1 * (a(s, ("up", "ftd")) | a(q, ("up", "ftd"))) + 2 * ((s == "ftd") | (q == "ftd"))
            + 4 * ((s == "trouble") & (q == "trouble")) + 8 * (a(s, ("out", "rally")) & a(q, ("out", "rally"))))


def twin_on(c: pd.Series) -> pd.Series:
    """PURE. QQQ RSI(14) > 70 with no close 8%+ under its 252-session closing high in 120 sessions."""
    dd = c / c.rolling(252, min_periods=60).max() - 1
    calm = ~(dd <= -TWIN_DD).rolling(TWIN_CALM + 1, min_periods=1).max().astype(bool) & dd.notna()
    return (rsi_wilder(c) > TWIN_RSI) & calm


def gap_kind(gaps: list[dict], h, l, c, atr_p: float, j: int) -> tuple[int, int]:
    """PURE. (index into GAPS, earlier tests of that gap) for bar j, from close-model gap_zones() of the whole
    series: only gaps open at the prior close count, each with its zone as of the prior close. Same classes as
    analyze_gap_zones.work (its "ur_above" and "ur" are one class here)."""
    best = None
    for g in gaps:
        if g["dir"] != "up" or g["i"] >= j or (g["filled"] is not None and g["filled"] < j) \
                or j > g["i"] + dg.GAP_LOOKBACK_SESSIONS:
            continue
        top = min([g["top0"]] + [c[k] for k in g["shrinks"] if k < j])
        bot = g["bottom0"]
        d = 0.0 if bot <= l[j] <= top else min(abs(l[j] - bot), abs(l[j] - top))
        if c[j] < bot and l[j] <= top:
            k_ = 5
        elif l[j] < bot and c[j] >= bot:
            k_ = 3
        elif bot <= c[j] < top and l[j] <= top:
            k_ = 4
        elif bot <= l[j] <= top and c[j] >= top:
            k_ = 1
        elif bot - dg.GAP_NEAR_ATR * atr_p <= l[j] <= top + dg.GAP_NEAR_ATR * atr_p:
            k_ = 2
        else:
            continue
        if best is None or d < best[0]:
            best = (d, k_, sum(1 for t in g["touches"] if t < j))
    return (best[1], best[2]) if best else (0, 0)


def checklist(f: dict, stp, first21) -> tuple[int, int]:
    """PURE. (points 0-6, tiebreaks 0-4) from a row's facts, as the round-4 study scored them."""
    pts = [f["rs"] >= CK["rs"], f["dv"] >= CK["dv"], f["adr"] >= CK["adr"], stp >= CK["stp"],
           f["e21"] >= CK["e21"] or first21, f["clus"] <= CK["clus"] and f["days"] < CK["days"]]
    tb = [f["rs"] >= TB["rs"], stp >= TB["stp"], f["tts"] < TB["tts"], f["brt"] > TB["brt"]]
    return int(sum(bool(x) for x in pts)), int(sum(bool(x) for x in tb))


def positions(d: pd.DataFrame) -> pd.DataFrame:
    """PURE. One open position per stock: an entry while an earlier kept one is still open is dropped."""
    d = d.sort_values(["sym", "j"])
    keep, last = [], {}
    for i, s, j, x in zip(d.index, d["sym"], d["j"], d["j"] + d["hold"]):
        if j > last.get(s, -1):
            keep.append(i)
            last[s] = x
    return d.loc[keep]


def pack(T: pd.DataFrame, columns: list[str]) -> dict:
    """PURE. DataFrame → {col: list}, rounded per DEC, NaN → null, bools → 0/1."""
    out = {}
    for k in columns:
        v = T[k]
        if v.dtype == object or str(v.dtype).startswith("str"):
            out[k] = v.tolist()
        else:
            d = DEC.get(k, 0)
            out[k] = [None if not np.isfinite(x) else int(round(x)) if d == 0 else round(float(x), d)
                      for x in v.astype(float)]
    return out


COLS = ["sym", "j", "su", "rk1", "rk0", "rs", "dv", "adr", "sta", "stp", "e21", "pk", "tch", "clus", "days", "tts",
        "brt", "m40", "leg", "rest", "spk", "vdu", "h52", "mkt", "q200", "twin", "br50", "gap", "gpt", "pts", "tb",
        "chg", "web", "tape", "grk", "gp", "r", "hold", "why", "r21", "hold21", "why21", "rq", "holdq", "whyq", "best", "mv"]
PDH_COLS = [c for c in COLS if c not in ("su", "gap", "gpt")] + ["up", "rdv", "holddv", "whydv"]


# ── Build ──────────────────────────────────────────────────────────────────
def load(cache: Path | None, rng: str, fetch: bool):
    b = load_baskets()
    ind = b["industry"]
    syms = sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v})
    th, now = Throttle(), _now_et()
    if fetch:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda s: fetch_one(s, rng=rng, cache_dir=cache, throttle=th), syms + ["SPY", "QQQ"]))

    def bars(s):
        p = fetch_one(s, rng=rng, cache_dir=cache, throttle=th) if fetch else _cached(cache, s)
        d = ohlc_from_chart(clean_chart(p)[0]) if p else None
        return drop_unsettled(d, now) if d is not None and len(d) else None
    B = {s: x for s in syms if (x := bars(s)) is not None and len(x)}
    spy, qqq = bars("SPY"), bars("QQQ")
    if spy is None or qqq is None:
        raise SystemExit("::error::lab_trades: no SPY / QQQ bars")
    idx = spy.index   # SPY's sessions: a stray date in one stock's file is not a session
    F = {k: pd.DataFrame({s: x[k] for s, x in B.items()}).reindex(idx) for k in ("open", "high", "low", "close", "volume")}
    return ind, F, spy, qqq.reindex(idx).ffill(), len(B) / max(1, len(syms))


def _cached(cache, s):
    p = Path(cache) / f"{s}.json"
    return json.loads(p.read_text()) if p.exists() else None


def build(ind, F, spy, qqq) -> None:
    """Every list, fact and market read as arrays (sessions x symbols) in G."""
    C, H, L, V = F["close"], F["high"], F["low"], F["volume"]
    mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in ind.items()}
    mem = {g: c for g, c in mem.items() if len(c) >= aps.MIN_GROUP_NAMES}
    mem_of = {s: g for g, ss in mem.items() for s in ss}
    sel = aps.proxy_selection(aps.basket_returns(C, mem))
    S, A = aps.build_sets(F, mem_of, sel, None)
    gate = S["base"]
    s50 = C.rolling(50, min_periods=50).mean()
    dv = (C * V).rolling(20, min_periods=20).mean() / 1e6
    tt = trend_template(C)
    rs = tt["rs"]
    pre = ((C > s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT)).fillna(False).astype(bool)
    pre1 = pre.shift(1, fill_value=False).astype(bool)
    rank = lambda x, m: x.where(m).rank(axis=1, ascending=False, method="first")  # noqa: E731
    rk1, rk0 = rank(rs.shift(1), pre1), rank(rs, pre)
    ema = lambda n: C.ewm(span=n, adjust=False, min_periods=n).mean()  # noqa: E731
    E9, E10, E21 = ema(9), ema(10), ema(21)
    ext21 = (C - E21) / A
    # first 21EMA pullback: peak distance above the 21EMA in the last 20 sessions, lows at/under the line since
    X = ext21.to_numpy(); LE = (L <= E21).to_numpy()
    n = len(C)
    pk = np.full(X.shape, np.nan); tch = np.full(X.shape, np.nan)
    csum = np.vstack([np.zeros((1, X.shape[1])), LE.cumsum(axis=0)])
    for t in range(20, n):
        seg = X[t - 19:t + 1]
        ok = ~np.all(np.isnan(seg), axis=0)
        k = np.nanargmax(np.where(np.isnan(seg), -np.inf, seg), axis=0)
        pk[t, ok] = seg[k, np.arange(X.shape[1])][ok]
        tch[t, ok] = (csum[t + 1] - csum[t - 19 + k + 1, np.arange(X.shape[1])])[ok]
    in20 = ((rk1 <= 20) & gate).fillna(False)
    inds = np.array([mem_of.get(s, "") for s in C.columns])
    clus = np.zeros(X.shape)
    I20 = in20.to_numpy()
    for g in mem:
        m = inds == g
        clus[:, m] = I20[:, m].sum(axis=1)[:, None]
    lr, lr40 = np.log(C / C.shift(1)), np.log(C / C.shift(40))
    h10 = H.rolling(10, min_periods=10).max()
    since = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
    for k in range(9, -1, -1):
        since = since.mask(H.shift(k) == h10, float(k))
    ok = C.notna()
    met8 = tt["met"] >= 8
    brtt = met8.sum(axis=1) / ok.sum(axis=1) * 100
    sc, qc = spy["close"], qqq["close"]
    ms = amr.market_states(spy, qqq)
    own = (amr.own_up(sc) | amr.own_up(qc)).to_numpy()
    f = {"rk1": rk1, "rk0": rk0, "rs": rs, "dv": dv, "adr": ((H - L) / C).rolling(20).mean() * 100, "e21": ext21,
         "pk": pk, "tch": tch, "clus": clus, "days": in20.astype(float).rolling(20, min_periods=1).sum(),
         "tts": streak(met8), "m40": rank(C / C.rolling(40, min_periods=40).mean(), pre),
         "leg": H.rolling(40, min_periods=40).max() / L.rolling(40, min_periods=40).min(), "rest": since,
         "spk": (lr.rolling(40, min_periods=40).max() / lr40).where(lr40 > 0.05),
         "vdu": V.rolling(5).mean() / V.shift(5).rolling(15).mean(), "h52": tt["h52"]}
    gm = rm.group_measures(C, V, mem, sc)
    grank = gm["g_ext21"].rank(axis=1, ascending=False, method="first")
    of = lambda t: np.column_stack([t[mem_of[s]].to_numpy() if s in mem_of else np.full(n, np.nan) for s in C.columns])  # noqa: E731
    f.update(grk=of(grank), gp=of(gm["p21"]))
    web = [mst.webster_states(*(b[k].ffill().fillna(0).tolist() for k in ("high", "low", "close", "volume")))["states"] for b in (spy, qqq)]
    se21 = sc.ewm(span=21, adjust=False, min_periods=21).mean()
    mk = {"web": webster_bits(*web), "tape": ((sc > sc.rolling(50).mean()) & (se21 > se21.shift(5))).to_numpy(), "mkt": segment(ms["my_up"], own, ms["up_or_ftd"] & ~own), "q200": (qc > qc.rolling(200).mean()).to_numpy(),
          "twin": twin_on(qc).to_numpy(), "br50": ((C > s50).sum(axis=1) / ok.sum(axis=1) * 100).to_numpy(),
          "brt": (brtt - brtt.shift(10)).to_numpy()}
    arr = lambda x: x.to_numpy() if hasattr(x, "to_numpy") else x  # noqa: E731
    G.update(F={k: v.to_numpy() for k, v in F.items()}, A=A.to_numpy(), E9=E9.to_numpy(), E10=E10.to_numpy(),
             E21=E21.to_numpy(), S50=s50.to_numpy(), f={k: arr(v) for k, v in f.items()}, mk=mk,
             inlist=(((rk1 <= LIST_N) | (rk0 <= LIST_N0)) & gate).fillna(False).to_numpy(),
             qoff=(qc < qc.rolling(50).mean()).to_numpy(),
             in30=((rk1 <= LIST_N) & gate).fillna(False).to_numpy(), pre30=(rk1 <= LIST_N).to_numpy(),
             cols=list(C.columns), ind=inds, dates=[d.strftime("%Y-%m-%d") for d in pd.DatetimeIndex(C.index)])


def facts_at(p: int, ci: int) -> dict:
    d = {k: float(v[p, ci]) for k, v in G["f"].items()}
    d.update({k: float(v[p]) for k, v in G["mk"].items()})
    return d


def exits(row: dict, j: int, en: float, sp: float, a_p: float, bars, nbs: dict, intraday: bool) -> None:
    """Fill a row's R, days held and reason for each exit in `nbs` {suffix: next_below() indexes}, + best and mv."""
    o, l, c = bars
    n, slip = len(c), SLIPPAGE_ATR * a_p
    risk = en + slip - sp
    for key, nb in nbs.items():
        px, k = exit_trade(j, en, sp, o, l, c, nb, check_entry_day=intraday)
        ma = nb[j + 1] if j + 1 < n else n
        row["r" + key] = (px - slip - (en + slip)) / risk
        row["hold" + key] = k - j
        row["why" + key] = 3 if np.isnan(px) else 0 if px <= sp else 1 if k == ma else 2 if k - j >= MAX_HOLD else 3
        if key == "":
            row["best"] = (np.nanmax(np.r_[c[j:k + 1]]) - en - 2 * slip) / risk
            row["mv"] = row["r"] * risk / a_p
    if j == n - 1 and np.isnan(row["r"]):   # bought on the last session: nothing has happened yet
        row.update(best=np.nan, mv=np.nan)


def work(ci: int) -> tuple[list[dict], list[dict]]:
    """All rows of one symbol: (undercut and rally, prior-day-high break)."""
    mem = G["inlist"][:, ci]
    if not mem.any():
        return [], []
    o, h, l, c = (G["F"][x][:, ci] for x in ("open", "high", "low", "close"))
    a, e9, e10, e21, s50 = (G[k][:, ci] for k in ("A", "E9", "E10", "E21", "S50"))
    n = len(c)
    lag = lambda x: np.r_[np.nan, x[:-1]]  # noqa: E731
    lines = {"uar_pdl": lag(l), "uar_ema9": lag(e9), "uar_ema10": lag(e10), "uar_ema21": lag(e21), "uar_sma50": lag(s50)}
    with np.errstate(invalid="ignore"):
        hits = {k: (l < v) & (c > v) for k, v in lines.items()}
        brk = (h > lag(h)) & ~np.isnan(o)
        offq = np.where((c < s50) | (G["qoff"] & ~np.isnan(c)), 0.0, 2.0)   # under 1 = sell: next_below() reads it as a price
    any_ = np.logical_or.reduce(list(hits.values()))
    nbs = {"": next_below(c, s50), "21": next_below(c, e21), "q": next_below(offq, np.ones(n))}
    first = int(np.argmax(np.isfinite(c)))
    gaps, sold = None, None
    ur, pdh = [], []
    for j in np.nonzero(any_ | brk)[0]:
        p = j - 1
        if j < aps.WARMUP or not mem[p] or not (a[p] > 0):
            continue
        up = bool(e9[p] > e9[p - 5] and e21[p] > e21[p - 5])
        f = facts_at(p, ci)
        en, sp = c[j], l[j]
        sta = (en - sp) / a[p]
        if any_[j] and up and sta <= STOP_CAP_ATR and en + SLIPPAGE_ATR * a[p] > sp:
            if gaps is None:
                gaps = dg.gap_zones(h[first:], l[first:], c[first:], atr=a[first:])
            gk, gt = gap_kind(gaps, h[first:], l[first:], c[first:], a[p], j - first)
            stp = (en - sp) / en * 100
            name = next(k for k, _ in SETUPS if hits[k][j])
            first21 = name == "uar_ema21" and f["pk"] >= CK["peak"] and f["tch"] == 0
            pts, tb = checklist(f, stp, first21)
            row = {"sym": G["cols"][ci], "j": int(j), "su": sum(b for k, b in SETUPS if hits[k][j]), "sta": sta, "stp": stp,
                   "chg": (en / c[p] - 1) * 100, "gap": gk, "gpt": gt, "pts": pts, "tb": tb, **f}
            exits(row, j, en, sp, a[p], (o, l, c), nbs, False)
            ur.append(row)
        en, sp = max(o[j], h[p]), l[p]
        if brk[j] and en + SLIPPAGE_ATR * a[p] > sp:
            stp = (en - sp) / en * 100
            pts, tb = checklist(f, stp, False)
            row = {"sym": G["cols"][ci], "j": int(j), "sta": (en - sp) / a[p], "stp": stp, "chg": (en / c[p] - 1) * 100,
                   "pts": pts, "tb": tb, "up": int(up), **f}
            exits(row, j, en, sp, a[p], (o, l, c), nbs, True)
            if sold is None:
                sold = string_days(o, h, l, c, G["F"]["volume"][:, ci], a, s50)
            sell_at_string(row, j, en, sp, a[p], c, sold)
            pdh.append(row)
    return ur, pdh


def string_days(o, h, l, c, v, a, s50) -> np.ndarray:
    """PURE. Sorted bars closing a string of STRING_N+ diverging highs, STRING_ATR+ ATR above the 50SMA."""
    d = pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": v}).dropna()
    if len(d) < 60:
        return np.array([], int)
    E = ads.strings(adf.indicators(d))
    if not len(E):
        return np.array([], int)
    at = d.index.to_numpy()[E["d"].to_numpy()]
    with np.errstate(invalid="ignore"):
        return at[(E["n"].to_numpy() >= STRING_N) & ((c[at] - s50[at]) / a[at] >= STRING_ATR)]


def sell_at_string(row: dict, j: int, en: float, sp: float, a_p: float, c, sold: np.ndarray) -> None:
    """PURE. rdv / holddv / whydv: sold at the first string close after the entry and before the 50SMA exit; blank otherwise."""
    x = sold[(sold > j) & (sold < j + row["hold"])]
    row.update(rdv=np.nan, holddv=np.nan, whydv=np.nan)
    if len(x) and np.isfinite(row["r"]):
        slip = SLIPPAGE_ATR * a_p
        row.update(rdv=(c[x[0]] - en - 2 * slip) / (en + slip - sp), holddv=int(x[0] - j), whydv=4)


def trade_tables(procs: int = 4) -> tuple[pd.DataFrame, pd.DataFrame]:
    todo = [i for i in range(len(G["cols"])) if G["inlist"][:, i].any()]
    with Pool(procs) as pool:
        res = list(pool.imap_unordered(work, todo, chunksize=8))
    out = []
    for k, cols in enumerate((COLS, PDH_COLS)):
        T = pd.DataFrame([r for part in res for r in part[k]], columns=cols)
        out.append(T.sort_values(["j", "sym"]).reset_index(drop=True))
    return tuple(out)


def now_rows() -> dict:
    """The list at the last close, with every fact the next session's undercut and rally would be read with,
    and tomorrow's lines. Prices here are fine: the file is rewritten nightly."""
    p = len(G["dates"]) - 1
    rows = []
    sig = lambda x: None if not np.isfinite(x) else float(f"{x:.5g}")  # noqa: E731
    for ci in np.nonzero(G["inlist"][p])[0]:
        l, c, h = (G["F"][x][:, ci] for x in ("low", "close", "high"))
        a, e9, e21 = G["A"][:, ci], G["E9"][:, ci], G["E21"][:, ci]
        f = facts_at(p, ci)
        first = int(np.argmax(np.isfinite(c)))
        z = [g for g in dg.gap_zones(h[first:], l[first:], c[first:], atr=a[first:]) if g["active"] and g["dir"] == "up"
             and g["bottom"] < c[p] and c[p] - g["top"] <= STOP_CAP_ATR * 1.5 * a[p]]
        z = min(z, key=lambda g: abs(c[p] - g["top"])) if z else None
        rows.append({"sym": G["cols"][ci], "ind": str(G["ind"][ci]), "up": int(e9[p] > e9[p - 5] and e21[p] > e21[p - 5]),
                     "c": sig(c[p]), "atr": sig(a[p]), "pl": sig(l[p]), "ph": sig(h[p]), "l9": sig(e9[p]), "l10": sig(G["E10"][p, ci]),
                     "l21": sig(e21[p]), "l50": sig(G["S50"][p, ci]), "gz": [sig(z["bottom"]), sig(z["top"]), z["test_count"]] if z else None,
                     **{k: None if not np.isfinite(v) else round(v, DEC.get(k, 0)) for k, v in f.items() if k not in G["mk"]}})
    m = {k: float(v[p]) for k, v in G["mk"].items()}
    return {"date": G["dates"][p], "rows": sorted(rows, key=lambda r: (r["rk1"] or 999)), "ranked": int(G["pre30"][p].sum()),
            "mkt": {"mkt": int(m["mkt"]), "q200": int(m["q200"]), "twin": int(m["twin"]), "web": int(m["web"]), "tape": int(m["tape"]), "br50": round(m["br50"], 1), "brt": round(m["brt"], 1)}}


def payload(T: pd.DataFrame, dates: list[str], cols: list[str] = COLS, **extra) -> dict:
    # A stock that stopped trading mid-trade has no result: no row rather than a blank one. A name bought at the
    # last close has none yet either, but it belongs under "Entered in the last 10 sessions" the same night.
    T = T[T["r"].notna() | (T["j"] == len(dates) - 1)]
    syms = sorted(set(T["sym"]))
    ind = dict(zip(G["cols"], G["ind"])) if G else {}
    pos = {s: i for i, s in enumerate(syms)}
    packed = pack(T.assign(sym=T["sym"].map(pos)), cols)
    return {"schema": SCHEMA, "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "n": len(T),
            "segs": SEGS, "gaps": GAPS, "whys": WHYS, "max_hold": MAX_HOLD, "dates": dates, "syms": syms,
            "inds": [str(ind.get(s, "")) for s in syms], "cols": packed, **extra}


def unpack(P: dict) -> pd.DataFrame:
    """PURE. A stored file → DataFrame with `sym` as text and a `date` column."""
    T = pd.DataFrame(P["cols"])
    T["sym"] = [P["syms"][i] for i in T["sym"]]
    T["date"] = [P["dates"][j] for j in T["j"]]
    return T


def write(path: Path, P: dict) -> None:
    path.write_text(json.dumps(P, separators=(",", ":"), allow_nan=False) + "\n")
    print(f"wrote {path.relative_to(ROOT)}: {P['n']} rows, {path.stat().st_size // 1024} KB")


# ── Checks ─────────────────────────────────────────────────────────────────
def match(T: pd.DataFrame, where: list) -> pd.Series:
    """PURE. Rows meeting every [column, op, value] of a Lab section's `trades.where` (data/research/lab.json).
    A blank value meets nothing, except under "!>=" (not known to be at or over). JS twin: labHit()."""
    ok = pd.Series(True, index=T.index)
    for col, op, v in where:
        x = T[col].astype(float)
        ok &= {">=": x >= v, "<=": x <= v, ">": x > v, "<": x < v, "==": x == v, "!>=": ~(x >= v),
               "&": (x.fillna(0).astype(int) & int(v)) > 0}[op]
    return ok


def doors(sec: dict) -> list[tuple]:
    """PURE. Every rule a section opens: (name, table "ur"/"pdh", where, one position per stock, exit suffix, published).
    `trades` itself, its `pdh` twin, and the rows / bars of the study's table and chart that have a rule of their own
    ({where, pdh?: true, exit?: "21"|"q"|"dv"}); the published figure of those is the printed row."""
    t = sec["trades"]
    one, sid = bool(t.get("one")), sec["id"]
    out = [(sid, "ur", t["where"], one, "", t.get("said", ""))] if not t.get("only") else []
    if t.get("pdh"):
        out.append((sid + " · break", "pdh", t["pdh"]["where"], one, "", t["pdh"].get("said", "")))
    for kind, src in (("rows", (sec.get("table") or {}).get("rows") or []), ("bars", None)):
        for i, d in enumerate(t.get(kind) or []):
            if d:
                ch = sec.get("chart") or {}
                pub = " | ".join(map(str, src[i])) if src is not None else f"{ch['labels'][i]} | {ch['values'][i]:+.2f}"
                out.append((f"{sid} {kind}[{i}]", "pdh" if d.get("pdh") else "ur", d["where"], one, d.get("exit", ""), pub))
    return out


def checks(T: pd.DataFrame, B: pd.DataFrame, lab: dict | None = None) -> list[tuple]:
    """The findings the app shows, recomputed from the tables: (name, count, R/trade, published)."""
    lab = lab or json.loads(LAB_JSON.read_text())
    out = []
    for s in lab["sections"]:
        for name, tab, where, one, ex, pub in doors(s) if s.get("trades") else []:
            X = {"ur": T, "pdh": B}[tab]
            d = X[match(X, where)]
            d = d.assign(r=d["r" + ex], hold=d["hold" + ex])
            d = d[d["r"].notna()]
            out.append((name, positions(d) if one else d, pub))
    out.append(("Top 20 RS, any market", T[T["rk0"] <= 20], "6,332, +0.48R"))
    return [(n, len(d), round(float(d["r"].mean()), 2), pub) for n, d, pub in out]


# Move ATR = average result in ATRs whatever the stop's width; Stop ATR = the median stop.
COMPARE = {   # the lists the entry x exit table is printed for (knowledge/lab-entries-exits-2026-12.md)
    "Whole list, any market": [["rk1", "<=", 30]],
    "Whole list, market both": [["rk1", "<=", 30], ["mkt", "==", 0]],
    "6/6, market both": [["rk1", "<=", 30], ["mkt", "==", 0], ["pts", ">=", 6]],
    "6/6 + 2 tiebreaks, market both": [["rk1", "<=", 30], ["mkt", "==", 0], ["pts", ">=", 6], ["tb", ">=", 2]],
    "Rested leg": [["rk0", "<=", 20], ["leg", ">=", 1.9], ["rest", ">=", 3], ["spk", "!>=", 0.6]],
    "QQQ overheated": [["rk1", "<=", 30], ["twin", "==", 1]],
    "Top 10 industry, SPY uptrend": [["rk1", "<=", 30], ["grk", "<=", 10], ["tape", "==", 1]],
    "Any industry, SPY uptrend": [["rk1", "<=", 30], ["tape", "==", 1]],
}


def compare(T: pd.DataFrame, B: pd.DataFrame) -> list[str]:
    """Markdown rows: each list bought both ways and sold three ways. Breaks need both EMAs rising, like the U&Rs."""
    out = ["| List | Entry | Sold under | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | 2018-21 / 2022 on | Years up | Move ATR | Stop ATR |",
           "|---" * 13 + "|"]
    for name, where in COMPARE.items():
        for entry, D, more in (("U&R", T, []), ("Prior-day-high break", B, [["up", "==", 1]])):
            d = D[match(D, where + more)]
            for sold, r, why in (("50SMA", "r", "why"), ("21EMA", "r21", "why21"), ("50SMA or QQQ's", "rq", "whyq")):
                e = d[(d[why] != 3) & d[r].notna()]
                x, yr = e[r], e["date"].astype(str).str[:4]
                by = x.groupby(yr).mean()
                move = f"{e['mv'].mean():+.1f}" if r == "r" else ""      # `mv` belongs to the 50SMA exit
                out.append(f"| {name} | {entry} | {sold} | {len(x):,} | {x.mean():+.2f} | {(x > 0).mean() * 100:.0f} | {x[x > 0].mean():.1f} | "
                           f"{x[x <= 0].mean():.2f} | {(x >= 10).mean() * 100:.1f}% | {x[yr < '2022'].mean():+.2f} / {x[yr >= '2022'].mean():+.2f} | "
                           f"{(by > 0).sum()}/{len(by)} | {move} | {e['sta'].median():.2f} |")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("build", "live", "check", "compare"))
    ap.add_argument("--bars-cache", type=Path, help="dir of {SYM}.json chart payloads; live reads and fills it")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    show = lambda T, B: [print("%-34s n %5d  %+.2fR   published %s" % row) for row in checks(T, B)]  # noqa: E731
    if a.mode == "check":
        show(*(unpack(json.loads(p.read_text())) for p in (TRADES_JSON, PDH_JSON)))
        return 0
    if a.mode == "compare":
        print("\n".join(compare(*(pd.concat([unpack(json.loads(p.read_text())) for p in pair], ignore_index=True)
                                  for pair in ((TRADES_JSON, LIVE_JSON), (PDH_JSON, PDH_LIVE_JSON))))))
        return 0
    live = a.mode == "live"
    ind, F, spy, qqq, share = load(a.bars_cache, LIVE_RANGE if live else "10y", fetch=live)
    if live and share < MIN_SYMBOL_SHARE:
        print(f"::error::lab_trades: only {share:.0%} of symbols loaded; keeping the old file")
        return 1
    build(ind, F, spy, qqq)
    dates = G["dates"]
    tabs = trade_tables()
    print(f"{len(tabs[0])} undercuts and rallies, {len(tabs[1])} breaks, {dates[0]} to {dates[-1]}, {share:.1%} of symbols")
    now = now_rows()
    files = ((tabs[0], COLS, TRADES_JSON, LIVE_JSON, {"now": now}), (tabs[1], PDH_COLS, PDH_JSON, PDH_LIVE_JSON, {}))
    out = []   # written together at the end, so the two pairs never disagree on `cut`
    if not live:
        show(*(T[T["r"].notna()] for T in tabs))
        cut = len(dates) - LIVE_KEEP_SESSIONS
        for T, cols, hist_p, live_p, extra in files:
            out += [(hist_p, payload(T[T["j"] < cut], dates[:cut + MAX_HOLD + 1], cols, cut=dates[cut])),
                    (live_p, trim(payload(T[T["j"] >= cut], dates, cols, cut=dates[cut], **extra), dates[cut]))]
    else:
        prev = json.loads(LIVE_JSON.read_text()) if LIVE_JSON.exists() else {}
        if prev.get("now", {}).get("date", "") > dates[-1]:
            print(f"::warning::lab_trades: this run ends on {dates[-1]}, before the stored file; keeping it")
            return 0
        for T, cols, hist_p, live_p, extra in files:
            hist = json.loads(hist_p.read_text())
            cut = hist["cut"]
            if cut not in dates or dates.index(cut) < aps.WARMUP:
                print(f"::error::lab_trades: {LIVE_RANGE} of bars no longer reaches {cut}; rerun `build`")
                return 1
            if len(dates) - dates.index(cut) > LIVE_FOLD_SESSIONS:
                hist = fold(hist, T, dates, len(dates) - LIVE_KEEP_SESSIONS)
                cut = hist["cut"]
                out.append((hist_p, hist))
            k = dates.index(cut)
            out.append((live_p, trim(payload(T[T["j"] >= k], dates, cols, cut=cut, **extra), cut)))
    if not a.dry_run:
        for path, P in out:
            write(path, P)
    return 0


def trim(P: dict, cut: str) -> dict:
    """PURE. Drop the dates before `cut` and shift `j` to match."""
    k = P["dates"].index(cut)
    P["dates"] = P["dates"][k:]
    P["cols"]["j"] = [j - k for j in P["cols"]["j"]]
    return P


def fold(hist: dict, T: pd.DataFrame, dates: list[str], new_cut: int) -> dict:
    """PURE-ish. Move the rows of [hist cut, dates[new_cut]) from this run's table into the history file."""
    H = unpack(hist)
    k = dates.index(hist["cut"])
    add = T[(T["j"] >= k) & (T["j"] < new_cut)].copy()
    alld = hist["dates"][:hist["dates"].index(hist["cut"])] + dates[k:min(len(dates), new_cut + MAX_HOLD + 1)]
    at = {d: i for i, d in enumerate(alld)}
    add["j"] = [at[dates[j]] for j in add["j"]]
    cols = list(hist["cols"])
    both = pd.concat([H[cols], add[cols]], ignore_index=True)
    P = payload(both, alld, cols, cut=dates[new_cut])
    old = dict(zip(hist["syms"], hist["inds"]))   # a stock no longer in the member files keeps its industry
    P["inds"] = [i or old.get(s, "") for s, i in zip(P["syms"], P["inds"])]
    return P


if __name__ == "__main__":
    sys.exit(main())
