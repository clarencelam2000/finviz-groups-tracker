"""analyze_rested_leg_entries.py — entries that don't need a dip, on the rested-leg label.

Research only (RESTED-NO-PULLBACK, 2026-12-21). Study doc: knowledge/rested-leg-entries-2026-12.md.

Owner ask (2026-12-21): the 2026 setups that never dipped to a trigger line rose most, so "do whatever we can to
catch these". Try other entries (prior-day-high break, breaks of the 3/5/7-day high, optionally only when that high
was set 2/3/4/5+ days back, swing-high breaks, RMVP levels), filters (low RSI, red prior candle, MA slope and its
second derivative, MACD, ADX, the moaty metrics we can compute per stock), and stops (prior-day low, current-day
low, swing lows of several windows, RMVP coil lows), and their combinations.

What is fixed (so rows compare with ledger row 111):
  - the label: Top 20 RS after the gate (`build --rs-top 30` widens it to the top 30 for the `bands` check), 40-day high / 40-day low >= 1.9, >= 3 sessions since the 10-day high,
    no one-day event (spike40 < 0.6), all at the prior close p; the trade is on bar j = p + 1;
  - exits: the first close below the 50SMA (main, `s50`) or the 21EMA (`e21`), max hold 120;
  - slippage 0.02 ATR a side; ATR = 14-session mean true range at p; every trigger is its own trade (rule 6).
What varies:
  - entry: `uar` (the ledger: any U&R of prior low / EMA9 / EMA10 / EMA21 / SMA50, at the close), `open` (buy the
    next open, no trigger), `hiN_aK` (buy stop over the N-session high when that high is >= K sessions before the
    entry day; hi1_a1 = prior-day high), `swW` (buy stop over the most recent confirmed swing high above the close,
    pivot window W), `rmvp` (buy stop over the nearest live RMVP level above the close, scripts/rmvp.py). Each
    breakout also has a `_cc` form: enter at the close only if the day closes over the level;
  - stop: `dl` (entry day's low; close entries only, since an intraday fill doesn't know it), `pdl` (prior-day low),
    `lowN` (lowest low of the N sessions to p), `rest` (lowest low since the 10-day high), `swlW` (most recent
    confirmed swing low under the entry, window W), `coil` (the RMVP level's coil low; rmvp entries), `atrK`
    (entry - K ATR). An intraday fill counts as stopped the same day when that day's low reaches the stop;
  - filters: features at p (section F of the report and FILTERS below).

Evaluation (knowledge/eval-metrics-harness.md § 4, entry study; working-agreement rules 6-11):
  every cell gets eval_harness.distribution() EV notes; the catch rate of setups that never had a U&R trade; total R
  a year; a walk-forward selection over the whole grid (choose on earlier years only, score the next year) so the
  many combinations can't flatter themselves; pattern-17 stacking with leave-one-out.

Rerun (bars from the cache; nothing is fetched):
    tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp
    python3 scripts/analyze_rested_leg_entries.py build --bars-cache /tmp/bars10y --out /tmp/rle/entries.pkl
    python3 scripts/analyze_rested_leg_entries.py report --trades /tmp/rle/entries.pkl \
        --json knowledge/rested_leg/entries.json > knowledge/rested_leg/entries_out.txt
    python3 scripts/analyze_rested_leg_entries.py build --bars-cache /tmp/bars10y --rs-top 30 --out /tmp/rle/entries30.pkl
    python3 scripts/analyze_rested_leg_entries.py bands --trades /tmp/rle/entries30.pkl > knowledge/rested_leg/rs_bands_out.txt
Check figure: `uar` + `dl` + trend up + stop <= 1 ATR + s50 exit reproduces ledger row 111 (522 trades, +3.27R);
`bands` prints RS rank 1-10 as 436 breakouts, +2.01R (ledger row 145).
"""
from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank as amr  # noqa: E402
import analyze_momentum_rank_triage as tri  # noqa: E402
import eval_harness as eh  # noqa: E402
from analyze_radar_stages import SLIPPAGE_ATR, exit_trade, next_below  # noqa: E402
from rmvp import rmvp_levels  # noqa: E402

GAP = 5                       # sessions off before a new setup (episode) starts, as rested_leg_examples.GAP
HI_N = (1, 2, 3, 5, 7, 10, 20)
AGE_K = (1, 2, 3, 4, 5)
SW_W = (2, 3, 5)
LOW_N = (3, 5, 10)
ATR_K = (1.0, 1.5, 2.0)
RMVP_WIN = 320                # bars of history given to rmvp_levels at each label day
SWING_LOOK = 80               # how far back to look for a swing high / low
EXITS = ("s50", "e21")
PATH_EXITS = ("stg", "t5", "be2")   # managed exits, on PATH_STOPS only (see managed_exit)
PATH_STOPS = ("dl", "pdl", "low3", "rest", "atr1")
CAPS = (None, 1.0, 2.0)       # stop-width caps in ATR used in the grid
MIN_N = 40                    # a cell needs this many trades to be ranked
WF_MIN_TRAIN = 40
WF_YEARS = tuple(range(2019, 2027))

G: dict = {}


# ── Pure pieces ─────────────────────────────────────────────────────────────
def wilder(x: np.ndarray, n: int) -> np.ndarray:
    """PURE. Wilder smoothing (alpha 1/n), NaN-safe start."""
    return pd.Series(x).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().to_numpy()


def indicators(o, h, l, c, v) -> dict[str, np.ndarray]:
    """PURE. Per-bar indicators for one stock; value at t uses bars <= t."""
    s = pd.Series(c)
    d = s.diff()
    up, dn = d.clip(lower=0).to_numpy(), (-d).clip(lower=0).to_numpy()
    rs = wilder(up, 14) / wilder(dn, 14)
    rsi = 100 - 100 / (1 + rs)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    ph, pl = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]
    pdm = np.where((h - ph > pl - l) & (h - ph > 0), h - ph, 0.0)
    ndm = np.where((pl - l > h - ph) & (pl - l > 0), pl - l, 0.0)
    atrw = wilder(tr, 14)
    with np.errstate(invalid="ignore", divide="ignore"):
        pdi, ndi = 100 * wilder(pdm, 14) / atrw, 100 * wilder(ndm, 14) / atrw
        dx = 100 * np.abs(pdi - ndi) / (pdi + ndi)
    adx = wilder(np.nan_to_num(dx), 14)
    e12, e26 = s.ewm(span=12, adjust=False).mean(), s.ewm(span=26, adjust=False).mean()
    macd = e12 - e26
    sig = macd.ewm(span=9, adjust=False).mean()
    e21 = s.ewm(span=21, adjust=False, min_periods=21).mean()
    s50 = s.rolling(50, min_periods=50).mean()
    sl21 = (e21 / e21.shift(5) - 1)
    sl50 = (s50 / s50.shift(10) - 1)
    vv = pd.Series(v)
    rng = h - l
    nr7 = rng <= pd.Series(rng).rolling(7, min_periods=7).min().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        return {
            "rsi": rsi, "adx": adx, "pdi_gt": (pdi > ndi).astype(float),
            "macd_h": ((macd - sig) / s).to_numpy(), "macd_h_up": ((macd - sig).diff() > 0).astype(float).to_numpy(),
            "macd_pos": (macd > 0).astype(float).to_numpy(),
            "sl21": sl21.to_numpy(), "sl50": sl50.to_numpy(),
            "curv21": (sl21 - sl21.shift(5)).to_numpy(), "curv50": (sl50 - sl50.shift(10)).to_numpy(),
            "red": (c < o).astype(float), "down": (c < pc).astype(float),
            "inside": ((h <= ph) & (l >= pl)).astype(float), "nr7": nr7.astype(float),
            "clv": (c - l) / rng,
            "vdu": (vv.rolling(5, min_periods=5).mean() / vv.shift(5).rolling(15, min_periods=15).mean()).to_numpy(),
            "rvol1": (vv / vv.shift(1).rolling(50, min_periods=20).mean()).to_numpy(),
            "ext21": (c - e21.to_numpy()), "ext50": (c - s50.to_numpy()),
            "burst3": ((s > s.shift(1)) & (s.shift(1) > s.shift(2)) & (s.shift(2) > s.shift(3))).astype(float).to_numpy(),
            "atrp": pd.Series(tr).rolling(14, min_periods=14).mean().to_numpy() / c,
        }


def pivots(x: np.ndarray, w: int, kind: str) -> np.ndarray:
    """PURE. Bar indexes q where x[q] is the max (kind 'hi') or min ('lo') of x[q-w..q+w]."""
    s = pd.Series(x)
    r = s.rolling(2 * w + 1, center=True, min_periods=2 * w + 1)
    ext = r.max() if kind == "hi" else r.min()
    return np.flatnonzero((s == ext).to_numpy() & ~np.isnan(x))


def last_pivot(piv: np.ndarray, vals: np.ndarray, p: int, w: int, cond) -> float:
    """PURE. Value of the most recent pivot confirmed by p (q + w <= p) within SWING_LOOK bars that meets cond."""
    k = np.searchsorted(piv, p - w, side="right") - 1
    while k >= 0 and piv[k] >= p - SWING_LOOK:
        v = vals[piv[k]]
        if cond(v):
            return float(v)
        k -= 1
    return np.nan


def episodes(lab: np.ndarray) -> np.ndarray:
    """PURE. Episode number per True cell of one stock's label column (-1 elsewhere); a gap > GAP starts a new one."""
    ep = np.full(len(lab), -1)
    pos = np.flatnonzero(lab)
    k = 0
    for i, p in enumerate(pos):
        if i and p - pos[i - 1] > GAP:
            k += 1
        ep[p] = k
    return ep


def managed_exit(j: int, entry: float, stop: float, o, h, l, c, e10, s50, kind: str, intra: bool,
                 max_hold: int = 120) -> tuple[float, int]:
    """PURE. Exit price and bar for three managed exits on top of the 50SMA close exit.

    stg: breakeven stop once the high reaches +2R; from +5R also exit on a close below the EMA10; from +10R only the
         50SMA close exit (hand the big winners back to the slow trail);
    t5:  exit at the close of the 5th session if the high never reached +1R by then;
    be2: breakeven stop once the high reaches +2R.
    A low at or under the live stop fills at min(open, stop). An intraday entry with the entry day's low at the
    stop counts as stopped that day (worse case)."""
    n = len(c)
    r1 = entry - stop
    if intra and l[j] <= stop:
        return stop, j
    st = stop
    mfe = h[j] - entry if intra else 0.0   # a close entry hasn't seen its own bar's high
    end = min(n - 1, j + max_hold)
    if end <= j:
        return np.nan, j
    for k in range(j + 1, end + 1):
        if l[k] <= st:
            return (st if np.isnan(o[k]) else min(o[k], st)), k
        mfe = max(mfe, h[k] - entry)
        if kind in ("stg", "be2") and mfe >= 2 * r1:
            st = max(st, entry)
        if c[k] < s50[k]:
            return c[k], k
        if kind == "stg" and 5 * r1 <= mfe < 10 * r1 and c[k] < e10[k]:
            return c[k], k
        if kind == "t5" and k == j + 5 and mfe < r1:
            return c[k], k
    return c[end], end


def excursion_row(j, en, atr, o, h, l, c, days=(1, 5, 10, 20)) -> dict:
    """Harness pillars 2-3 for one trade, from the bars after the entry bar (j+1 ...): MFE / MAE in ATR by day,
    the +2 / -1 ATR race over 20 sessions (stop first on a tie), and the squat (a close under the entry bar's low
    within 3 / 5 sessions; green the next day). NaN where the window runs past the data."""
    n = len(c)
    out = {}
    for d in days:
        if j + d < n:
            out[f"mfe{d}"] = (h[j + 1:j + d + 1].max() - en) / atr
            out[f"mae{d}"] = (l[j + 1:j + d + 1].min() - en) / atr
    if j + 20 < n:
        up, dn = h[j + 1:j + 21] >= en + 2 * atr, l[j + 1:j + 21] <= en - atr
        iu = np.argmax(up) if up.any() else 99
        idn = np.argmax(dn) if dn.any() else 99
        out["race21"] = 0.0 if iu == idn == 99 else (1.0 if iu < idn else -1.0)
    for d in (3, 5):
        if j + d < n:
            out[f"squat{d}"] = float((c[j + 1:j + d + 1] < l[j]).any())
    if j + 1 < n:
        out["green1"] = float(c[j + 1] > en)
    return out


def shape_feats(p, o, h, l, c, v, a, ep) -> dict:
    """Shape of the leg and the rest at p (bars <= p only)."""
    lo_i = p - 39 + int(np.nanargmin(l[p - 39:p + 1]))
    hi_i = p - 39 + int(np.nanargmax(h[p - 39:p + 1]))
    lo40, hi40 = l[lo_i], h[hi_i]
    rest_lo = l[hi_i:p + 1].min()
    vol50 = np.nanmean(v[p - 49:p + 1])
    rest = np.arange(hi_i + 1, p + 1)
    dn = rest[c[rest] < c[rest - 1]] if len(rest) else rest
    w = slice(p - 49, p + 1)
    up_m = c[w] > c[p - 50:p]
    vw = v[w]
    tp = (h[lo_i:p + 1] + l[lo_i:p + 1] + c[lo_i:p + 1]) / 3
    vv = v[lo_i:p + 1]
    avwap = np.nansum(tp * vv) / np.nansum(vv) if np.nansum(vv) > 0 else np.nan
    leg = np.arange(lo_i + 1, hi_i + 1)
    drop = np.nanmax((c[leg - 1] - c[leg]) / a[leg - 1]) if len(leg) else np.nan
    vmax_i = p - 39 + int(np.nanargmax(v[p - 39:p + 1]))
    b0 = max(0, lo_i - 60)
    base = (h[b0:lo_i].max() - l[b0:lo_i].min()) / l[b0:lo_i].min() if lo_i - b0 > 20 else np.nan
    old = h[max(0, p - 250):p - 40]
    shake = 0.0
    for k in range(max(hi_i + 1, p - 4), p + 1):
        prev = l[hi_i:k].min()
        if l[k] < prev < c[k]:
            shake = 1.0
    e_now = ep[p]
    prior = len({e for e in ep[max(0, p - 120):p] if e >= 0 and e != e_now})
    with np.errstate(invalid="ignore", divide="ignore"):
        return {
            "rest_depth": (hi40 - rest_lo) / (hi40 - lo40) if hi40 > lo40 else np.nan,
            "rest_dnvol": (v[dn].max() / vol50) if len(dn) and vol50 > 0 else 0.0,
            "updn50": np.nansum(vw[up_m]) / max(1.0, np.nansum(vw[~up_m])),
            "new52": c[p] / old.max() if len(old) > 20 else np.nan,
            "leg_age": float(p - lo_i),
            "leg_days": float(hi_i - lo_i),
            "leg_maxdrop": drop,
            "bigvol_up": float(c[vmax_i] >= o[vmax_i]),
            "avwap_hold": float(rest_lo >= avwap) if avwap == avwap else np.nan,
            "base60": base,
            "shakeout": shake,
            "prior_eps": float(prior),
            "dv20": float(np.nanmean(c[p - 19:p + 1] * v[p - 19:p + 1])),
        }


def peer_feats(p: int, ci: int, win: int = 120, k: int = 10) -> dict:
    """Peers = the k stocks whose daily log returns correlated most with this one over the last `win` sessions."""
    R = G["lret"][p - win + 1:p + 1]
    x = R[:, ci]
    ok = ~np.isnan(R).any(axis=0) & ~np.isnan(x).any()
    if not ok.any() or np.isnan(x).any():
        return {"peer_rank": np.nan, "peer_ab21": np.nan, "peer_hi20": np.nan, "peer_leader": np.nan, "peer_corr": np.nan,
                "weak_day": np.nan, "idio": np.nan}
    Z = R[:, ok]
    Z = (Z - Z.mean(0)) / (Z.std(0) + 1e-12)
    xz = (x - x.mean()) / (x.std() + 1e-12)
    cor = xz @ Z / win
    idx = np.flatnonzero(ok)
    order = np.argsort(-cor)
    pe = [idx[i] for i in order if idx[i] != ci][:k]
    rr = G["rr"][p, pe]
    Hc = G["g"]["F"]["high"].to_numpy()
    hi20 = sum(any(Hc[k, q] >= np.nanmax(Hc[k - 19:k + 1, q]) for k in range(p - 4, p + 1)) for q in pe)
    q = G["qret"][p - 19:p + 1]
    s_ = G["lret"][p - 19:p + 1, ci]
    wd = q <= -0.01
    qq = G["qret"][p - 59:p + 1]
    ss = G["lret"][p - 59:p + 1, ci]
    m = ~np.isnan(qq) & ~np.isnan(ss)
    r2 = np.corrcoef(qq[m], ss[m])[0, 1] ** 2 if m.sum() > 30 else np.nan
    return {"peer_rank": float(np.nanmedian(rr)), "peer_ab21": float(np.nanmean(G["ab21"][p, pe])),
            "peer_hi20": float(hi20), "peer_leader": float(G["rr"][p, ci] < np.nanmin(rr)),
            "peer_corr": float(np.mean(cor[order[1:k + 1]])),
            "weak_day": float(np.nanmean(s_[wd] - q[wd])) if wd.sum() else np.nan, "idio": 1 - r2}


# ── Build ──────────────────────────────────────────────────────────────────
def build_globals(cache: Path, rs_top: int = 20) -> None:
    tri.build(cache)
    g = tri.G
    Fe = g["Fe"]
    rsl = g["Lf"]["rs20"] if rs_top == 20 else amr.G["Lframes"][f"rs{rs_top}"].fillna(False).astype(bool)
    lab = (rsl & (Fe["leg40"] >= 1.9) & (Fe["since_hi10"] >= 3) & ~(Fe["spike40"] >= 0.6)).fillna(False)
    q = json.loads((cache / "QQQ.json").read_text())["chart"]["result"][0]
    qc = pd.Series(q["indicators"]["quote"][0]["close"], index=pd.to_datetime(q["timestamp"], unit="s").normalize())
    qc = qc[~qc.index.duplicated(keep="last")].reindex(g["C"].index).ffill()
    C, S50, H = g["C"], g["S50"], g["F"]["high"]
    above50 = (C > S50).where(C.notna() & S50.notna())
    br50 = above50.mean(axis=1)
    rr = amr.G["rank_rs"]
    top50 = rr <= 50
    hi20 = (H >= H.rolling(20, min_periods=20).max()).where(C.notna())
    lead_br = ((hi20 & top50).sum(axis=1) - ((C < S50) & top50).sum(axis=1)).rolling(5, min_periods=1).mean()
    qr = np.log(qc).diff()
    qvol = qr.rolling(20).std()
    G.update(dates=g["C"].index, qc=qc.to_numpy(), g=g, lab=lab, qqq_on=(qc > qc.rolling(200).mean()).to_numpy(), rank_rs=rr,
             br50=br50.to_numpy(), br50_d10=(br50 - br50.shift(10)).to_numpy(), lead_br=lead_br.to_numpy(),
             qvol_low=(qvol < qvol.rolling(250, min_periods=120).median()).to_numpy(),
             qvol_fall=(qvol < qvol.shift(5)).to_numpy(), qret=qr.to_numpy(),
             lret=np.log(C).diff().to_numpy(), cols=list(C.columns), rr=rr.to_numpy(), ab21=(C > g["E21"]).to_numpy())


def work(sym: str) -> list[dict]:
    g, lab_df = G["g"], G["lab"]
    lab = lab_df[sym].to_numpy()
    if not lab.any():
        return []
    F = g["F"]
    o, h, l, c, v = (F[x][sym].to_numpy(float) for x in ("open", "high", "low", "close", "volume"))
    a = g["A"][sym].to_numpy(float)
    e9, e10, e21, s50 = (g[k][sym].to_numpy(float) for k in ("E9", "E10", "E21", "S50"))
    nb = {"s50": next_below(c, s50), "e21": next_below(c, e21)}
    ind = indicators(o, h, l, c, v)
    fe = {k: g["Fe"][k][sym].to_numpy(float) for k in ("leg40", "since_hi10", "tight5", "range5", "off_hi20",
                                                          "vol_dry", "atr_ratio", "er40", "r2_40", "ext10_atr",
                                                          "flag_atr", "flag_depth", "spike40")}
    rsv = g["rs"][sym].to_numpy(float)
    rk = G["rank_rs"][sym].to_numpy(float)
    ep = episodes(lab)
    php = {w: pivots(h, w, "hi") for w in SW_W}
    plp = {w: pivots(l, w, "lo") for w in SW_W}
    n = len(c)
    ci = G["cols"].index(sym)
    vol50 = pd.Series(v).rolling(50, min_periods=50).mean().to_numpy()
    dnv = np.where(np.r_[False, c[1:] < c[:-1]], v, 0.0)
    dnmax10 = pd.Series(dnv).rolling(10, min_periods=10).max().shift(1).to_numpy()
    out = []
    lines_prev = {"pdl": np.r_[np.nan, l[:-1]], "ema9": np.r_[np.nan, e9[:-1]], "ema10": np.r_[np.nan, e10[:-1]],
                  "ema21": np.r_[np.nan, e21[:-1]], "sma50": np.r_[np.nan, s50[:-1]]}
    first_p = {}
    for p in np.flatnonzero(lab):
        j = p + 1
        if j >= n or p < 60 or not (a[p] > 0) or np.isnan(o[j]):
            continue
        first_p.setdefault(ep[p], p)
        base = {"sym": sym, "p": int(p), "j": int(j), "ep": int(ep[p]), "ep_day": int(p - first_p[ep[p]]),
                "e9_up": bool(e9[p] > e9[p - 5]), "e21_up": bool(e21[p] > e21[p - 5]), "atr": a[p], "c_p": c[p],
                "qqq_on": float(G["qqq_on"][p]), "rs": rsv[p], "rank_rs": rk[p],
                "gap_open": o[j] / c[p] - 1}
        for k, x in ind.items():
            base[k] = x[p]
        base["ext21"] /= a[p]
        base["ext50"] /= a[p]
        for k, x in fe.items():
            base[k] = x[p]
        base["rs_d5"] = rsv[p] - rsv[p - 5]
        run = 0
        while run < 10 and c[p - run] > c[p - run - 1]:
            run += 1
        base["uprun"] = float(run)                                   # consecutive up closes ending at p
        base["uprun_atr"] = (c[p] - c[p - run]) / a[p] if run else 0.0   # that run's move in ATR
        for nn in (2, 3, 4):
            base[f"mv{nn}_atr"] = (c[p] - c[p - nn]) / a[p]          # last N sessions' move in ATR
        base.update(shape_feats(p, o, h, l, c, v, a, ep))
        base.update(peer_feats(p, ci))
        for k in ("br50", "br50_d10", "lead_br", "qvol_low", "qvol_fall"):
            base[k] = float(G[k][p])
        # rest low: lowest low since the 10-day high
        since = fe["since_hi10"][p]
        rest_lo = l[int(p - since):p + 1].min() if since == since else np.nan
        stops_common = {"pdl": l[p], "rest": rest_lo}
        for nn in LOW_N:
            stops_common[f"low{nn}"] = l[p - nn + 1:p + 1].min()
        # ── triggers on bar j ──
        trig = []   # (entry name, fill, intraday, extra stops)
        # ledger U&R (close entry)
        for nm, lev in lines_prev.items():
            lv = lev[j]
            if lv == lv and l[j] < lv < c[j]:
                trig.append(("uar", c[j], False, {}))
                break
        trig.append(("open", o[j], True, {}))
        for nn in HI_N:
            seg = h[p - nn + 1:p + 1]
            lev = seg.max()
            q = p - nn + 1 + (len(seg) - 1 - int(np.argmax(seg[::-1])))
            age = j - q
            for kk in AGE_K:
                if kk > nn or age < kk:
                    continue
                nm = f"hi{nn}_a{kk}"
                if h[j] > lev:
                    trig.append((nm, max(o[j], lev), True, {}))
                if c[j] > lev:
                    trig.append((nm + "_cc", c[j], False, {}))
        for w in SW_W:
            lev = last_pivot(php[w], h, p, w, lambda vv, cp=c[p]: vv > cp)
            if lev == lev:
                if h[j] > lev:
                    trig.append((f"sw{w}", max(o[j], lev), True, {}))
                if c[j] > lev:
                    trig.append((f"sw{w}_cc", c[j], False, {}))
        s0 = max(0, p + 1 - RMVP_WIN)
        try:
            lv = rmvp_levels(h[s0:p + 1], l[s0:p + 1], c[s0:p + 1], max_levels=None)
        except Exception:  # noqa: BLE001  a malformed window just has no level
            lv = []
        live = [x for x in lv if x["live"] and x["price"] > c[p]]
        if live:
            x = min(live, key=lambda z: z["price"])
            lev, coil = x["price"], x["coil_low"]
            base["rmvp_atr"] = (lev - c[p]) / a[p]
            if h[j] > lev:
                trig.append(("rmvp", max(o[j], lev), True, {"coil": coil}))
            if c[j] > lev:
                trig.append(("rmvp_cc", c[j], False, {"coil": coil}))
        else:
            base["rmvp_atr"] = np.nan
        if c[j] > c[p] and v[j] > dnmax10[j] and c[j] > e10[j]:
            trig.append(("pp", c[j], False, {}))
        slip = SLIPPAGE_ATR * a[p]
        since_i = int(since) if since == since else 0
        rest_v = v[p - since_i:p + 1].mean() if since_i > 0 else np.nan
        jf = {"j_rvol": v[j] / vol50[p] if vol50[p] > 0 else np.nan, "j_clv": (c[j] - l[j]) / (h[j] - l[j]) if h[j] > l[j] else np.nan,
              "j_tr": (max(h[j], c[p]) - min(l[j], c[p])) / a[p], "j_vrest": v[j] / rest_v if rest_v and rest_v > 0 else np.nan,
              "j_ret": c[j] / c[p] - 1}
        for nm, en, intra, extra in trig:
            row = dict(base, entry=nm, fill=en, intra=intra, **jf)
            row.update(excursion_row(j, en, a[p], o, h, l, c))
            stops = dict(stops_common, **extra)
            if not intra:
                stops["dl"] = l[j]
            for w in SW_W:
                stops[f"swl{w}"] = last_pivot(plp[w], l, p, w, lambda vv, en=en: vv < en)
            for kk in ATR_K:
                stops[f"atr{kk:g}"] = en - kk * a[p]
            for sn, sp in stops.items():
                if not (sp == sp) or not (en + slip - sp > 0) or sp >= en:
                    continue
                risk = en + slip - sp
                row[f"sa_{sn}"] = (en - sp) / a[p]
                for ex in EXITS:
                    px, k = exit_trade(j, en, sp, o, l, c, nb[ex], check_entry_day=intra)
                    if np.isnan(px):
                        continue
                    row[f"r_{sn}_{ex}"] = (px - slip - (en + slip)) / risk
                    row[f"h_{sn}_{ex}"] = int(k - j)
                if sn in PATH_STOPS:
                    for ex in PATH_EXITS:
                        px, k = managed_exit(j, en, sp, o, h, l, c, e10, s50, ex, intra)
                        if not np.isnan(px):
                            row[f"r_{sn}_{ex}"] = (px - slip - (en + slip)) / risk
                hz = min(n - 1, j + 20)
                if sn in ("pdl", "dl"):
                    row[f"mfe20_{sn}"] = (h[j:hz + 1].max() - en) / (en - sp)
                    k = j + row.get(f"h_{sn}_s50", 0)
                    if f"r_{sn}_s50" in row and k < n:
                        qq = G["qc"]
                        row[f"ret_{sn}_s50"] = (row[f"r_{sn}_s50"] * risk + en + slip) / (en + slip) - 1
                        row[f"qret_{sn}_s50"] = qq[k] / qq[j] - 1 if qq[j] > 0 else np.nan
                        row[f"xyear_{sn}_s50"] = int(G["dates"][k].year)
            out.append(row)
    # forward move of the stock from the first label day of each episode (owner's page measure)
    for row in out:
        p0 = first_p[row["ep"]]
        row["ep_p0"] = int(p0)
        row["ep_f20"] = c[p0 + 20] / c[p0] - 1 if p0 + 20 < n else np.nan
    return out


def build(cache: Path, out: Path, procs: int, rs_top: int = 20) -> None:
    build_globals(cache, rs_top)
    syms = [s for s in G["lab"].columns if G["lab"][s].any()]
    with Pool(procs) as pool:
        rows = [r for part in pool.imap_unordered(work, syms, chunksize=4) for r in part]
    T = pd.DataFrame(rows)
    idx = G["g"]["C"].index
    T["date"] = idx[T["j"].to_numpy()]
    T["year"] = T["date"].dt.year
    T["ep_id"] = T["sym"] + ":" + T["ep"].astype(str)
    out.parent.mkdir(parents=True, exist_ok=True)
    T.to_pickle(out)
    print(f"wrote {out}: {len(T)} entry rows, {T['ep_id'].nunique()} setups, {T['sym'].nunique()} stocks")


# ── Report ─────────────────────────────────────────────────────────────────
FILTERS = {
    "trend up (EMA9 & EMA21 rising)": lambda d: d["e9_up"] & d["e21_up"],
    "RSI <= 50": lambda d: d["rsi"] <= 50, "RSI <= 60": lambda d: d["rsi"] <= 60, "RSI <= 70": lambda d: d["rsi"] <= 70,
    "RSI >= 60": lambda d: d["rsi"] >= 60,
    "ADX >= 20": lambda d: d["adx"] >= 20, "ADX >= 30": lambda d: d["adx"] >= 30, "ADX < 20": lambda d: d["adx"] < 20,
    "+DI > -DI": lambda d: d["pdi_gt"] > 0,
    "MACD hist > 0": lambda d: d["macd_h"] > 0, "MACD hist rising": lambda d: d["macd_h_up"] > 0,
    "MACD > 0": lambda d: d["macd_pos"] > 0,
    "EMA21 slope > 0": lambda d: d["sl21"] > 0, "EMA21 slope > 2%/5d": lambda d: d["sl21"] > 0.02,
    "SMA50 slope > 5%/10d": lambda d: d["sl50"] > 0.05,
    "EMA21 curving up": lambda d: d["curv21"] > 0, "SMA50 curving up": lambda d: d["curv50"] > 0,
    "prior day red": lambda d: d["red"] > 0, "prior day down close": lambda d: d["down"] > 0,
    "prior day green": lambda d: d["red"] == 0,
    "inside day": lambda d: d["inside"] > 0, "NR7": lambda d: d["nr7"] > 0,
    "close in top half": lambda d: d["clv"] >= 0.5, "close in bottom half": lambda d: d["clv"] < 0.5,
    "volume dry-up <= 0.8 (addendum)": lambda d: d["vdu"] <= 0.8, "5d/50d volume <= 0.7": lambda d: d["vol_dry"] <= 0.7,
    "prior day volume < 0.8x avg": lambda d: d["rvol1"] < 0.8,
    "within 1 ATR of EMA21": lambda d: d["ext21"].abs() <= 1, "within 2 ATR of EMA21": lambda d: d["ext21"].abs() <= 2,
    "under 3 ATR above SMA50": lambda d: d["ext50"] <= 3, "under 5 ATR above SMA50": lambda d: d["ext50"] <= 5,
    "RS rank <= 10": lambda d: d["rank_rs"] <= 10, "RS rising 5d": lambda d: d["rs_d5"] > 0,
    "ATR% >= 5": lambda d: d["atrp"] >= 0.05, "ATR% < 5": lambda d: d["atrp"] < 0.05,
    "3 up closes": lambda d: d["burst3"] > 0,
    "rested 5+ days": lambda d: d["since_hi10"] >= 5, "rested 3-4 days": lambda d: d["since_hi10"] <= 4,
    "5-day range <= 3 ATR": lambda d: d["tight5"] <= 3, "within 10% of 20-day high": lambda d: d["off_hi20"] >= -0.10,
    "leg >= 2.5x": lambda d: d["leg40"] >= 2.5, "ATR contracting (5/50 < 0.8)": lambda d: d["atr_ratio"] < 0.8,
    "first label day": lambda d: d["ep_day"] == 0, "label day 2+": lambda d: d["ep_day"] >= 1,
    "QQQ above 200-day": lambda d: d["qqq_on"] > 0,
    "gaps up at the open": lambda d: d["gap_open"] > 0, "opens within 2% of close": lambda d: d["gap_open"].abs() <= 0.02,
    "RMVP level within 1 ATR": lambda d: d["rmvp_atr"] <= 1,
}


def cell(T: pd.DataFrame, entry: str, stop: str, ex: str, cap) -> pd.DataFrame:
    d = T[T["entry"] == entry]
    rc = f"r_{stop}_{ex}"
    if rc not in d.columns:
        return d.iloc[0:0]
    d = d[d[rc].notna()]
    if cap is not None:
        d = d[d[f"sa_{stop}"] <= cap]
    return d.assign(R=d[rc], SA=d[f"sa_{stop}"])


def ev(d: pd.DataFrame) -> dict:
    if len(d) == 0:
        return {"n": 0}
    x = eh.distribution(d["R"].to_numpy(float), years=d["year"].to_numpy(), dates=d["date"].to_numpy())
    r = np.sort(d["R"].to_numpy(float))
    x["mean_ex_top1"] = float(r[:-1].mean()) if len(r) > 1 else np.nan
    x["mean_ex_top3"] = float(r[:-3].mean()) if len(r) > 3 else np.nan
    x["total_per_year"] = float(d.groupby("year")["R"].sum().reindex(range(d["year"].min(), d["year"].max() + 1), fill_value=0).mean())
    f = d.sort_values("j").drop_duplicates("ep_id")
    x["first_n"], x["first_mean"] = len(f), float(f["R"].mean())
    return x


def line(lab: str, x: dict) -> str:
    if not x or x.get("n", 0) == 0:
        return f"  {lab:<58} n    0"
    hv = f"{x['h1']:+5.2f}/{x['h2']:+5.2f}" if x.get("h1") == x.get("h1") and "h1" in x else "   – /  – "
    return (f"  {lab:<58} n {x['n']:>4}  {x['mean']:+5.2f}R  med {x['median']:+5.2f}  win {x['win'] * 100:4.1f}%  "
            f"avgW {x['avg_win']:5.1f}  avgL {x['avg_loss']:+5.2f}  10R+ {x.get('share_10r', 0) * 100:4.1f}%  "
            f"halves {hv}  yrs+ {x.get('years_pos', '–')}  ex-top {x['mean_ex_top1']:+5.2f}  R/yr {x['total_per_year']:+6.1f}  "
            f"1st/setup {x['first_n']:>3} {x['first_mean']:+5.2f}")


def catch(d: pd.DataFrame, nodip: set, nodip26: set) -> tuple[float, float, float]:
    eps = set(d["ep_id"])
    c_all = len(eps & nodip) / max(1, len(nodip))
    c26 = len(eps & nodip26) / max(1, len(nodip26))
    nd = d[d["ep_id"].isin(nodip)]
    return c_all, c26, (float(nd["R"].mean()) if len(nd) else np.nan)


def grid_cells(T: pd.DataFrame):
    stops = sorted({c[3:] for c in T.columns if c.startswith("sa_")})
    for entry in sorted(T["entry"].unique()):
        for stop in stops:
            for ex in EXITS:
                for cap in CAPS:
                    yield entry, stop, ex, cap


def wf_select(P: list[tuple[str, pd.DataFrame]], years=WF_YEARS, min_train=WF_MIN_TRAIN, top=1) -> dict:
    """Walk-forward: for each test year, pick the config(s) with the best mean R on earlier years only."""
    picks, oos = [], []
    for y in years:
        best = []
        for name, d in P:
            tr = d[d["year"] < y]
            if len(tr) >= min_train:
                best.append((float(tr["R"].mean()), name, d))
        if not best:
            continue
        best.sort(key=lambda z: -z[0])
        for m, name, d in best[:top]:
            te = d[d["year"] == y]
            picks.append({"year": y, "pick": name, "train_mean": m, "test_n": len(te),
                          "test_mean": float(te["R"].mean()) if len(te) else np.nan, "test_sum": float(te["R"].sum())})
            oos.append(te.assign(pick=name))
    O = pd.concat(oos) if oos else pd.DataFrame()
    return {"picks": picks, "oos": O}


def rounded(o, k: int = 4):
    """Floats to k decimals, for a smaller results file."""
    if isinstance(o, dict):
        return {kk: rounded(v, k) for kk, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [rounded(v, k) for v in o]
    if isinstance(o, (float, np.floating)):
        return None if o != o else round(float(o), k)
    return o


def report(T: pd.DataFrame, js: Path | None) -> int:
    out: list[str] = []
    P = out.append
    res: dict = {}
    led = cell(T, "uar", "dl", "s50", 1.0)
    led = led[led["e9_up"] & led["e21_up"]]
    P("== 0. Check: ledger row 111 rebuilt (uar, day's low stop <= 1 ATR, trend up, close < 50SMA exit) ==")
    P(line("uar / dl / s50 / <= 1 ATR / trend up", ev(led)))
    res["ledger"] = ev(led)
    alleps = T.groupby("ep_id").agg(year=("year", "min"), f20=("ep_f20", "first"))
    dipped = set(led["ep_id"])
    nodip = set(alleps.index) - dipped
    nodip26 = {e for e in nodip if alleps.loc[e, "year"] == 2026}
    anyuar = set(T.loc[T["entry"] == "uar", "ep_id"])
    P(f"  'never dipped' below = no row-111 trade; {len(nodip - anyuar)} of them had no U&R trigger at all, "
      f"{len(nodip & anyuar)} had one that failed the trend-up or <= 1 ATR rule")
    P(f"  setups: {len(alleps)}; with a ledger trade {len(dipped)}; no ledger trade {len(nodip)} "
      f"(2026: {len(nodip26)}); 20-day move median: never dipped {alleps.loc[list(nodip), 'f20'].median() * 100:+.1f}%, "
      f"dipped {alleps.loc[list(dipped), 'f20'].median() * 100:+.1f}%")
    by = alleps.assign(nd=alleps.index.isin(nodip)).groupby(["year", "nd"])["f20"].agg(["count", "median"]).unstack()
    P("  by year, 20-day median move (never dipped / dipped):")
    for y, r in by.iterrows():
        cnt = lambda k, r=r: int(r[("count", k)]) if r[("count", k)] == r[("count", k)] else 0  # noqa: E731
        P(f"    {y}: {r[('median', True)] * 100:+6.1f}% ({cnt(True)})  /  {r[('median', False)] * 100:+6.1f}% ({cnt(False)})")

    # ── A. grid ──
    P("\n== A. Entry x stop x exit x stop cap, no filter (cells with >= %d trades; sorted by mean R) ==" % MIN_N)
    P("   catch = share of the never-dipped setups this entry trades; c26 = same for 2026; ndR = mean R on those setups")
    rows = []
    for entry, stop, ex, cap in grid_cells(T):
        d = cell(T, entry, stop, ex, cap)
        if len(d) < MIN_N:
            continue
        x = ev(d)
        c_all, c26, ndr = catch(d, nodip, nodip26)
        rows.append({"entry": entry, "stop": stop, "exit": ex, "cap": cap if cap else "none", **{k: x.get(k) for k in (
            "n", "mean", "median", "win", "avg_win", "avg_loss", "h1", "h2", "years_pos", "mean_ex_top1", "mean_ex_top3",
            "total_per_year", "first_n", "first_mean", "share_10r", "worst_year")}, "catch": c_all, "c26": c26, "ndR": ndr,
            "stop_med": float(d["SA"].median())})
    Gd = pd.DataFrame(rows)
    res["grid"] = Gd.to_dict("records")
    Gs = Gd.sort_values("mean", ascending=False)
    fmtg = ("  {entry:<12} {stop:<6} {exit:<4} cap {cap!s:<4} n {n:>4} {mean:+5.2f}R med {median:+5.2f} win {winp:4.1f}% "
            "avgW {avg_win:5.1f} avgL {avg_loss:+5.2f} 10R+ {r10p:4.1f}% "
            "halves {h1:+5.2f}/{h2:+5.2f} yrs+ {years_pos!s:<5} ex-top {mean_ex_top1:+5.2f} R/yr {total_per_year:+6.1f} "
            "stop {stop_med:.2f}ATR catch {catchp:3.0f}% c26 {c26p:3.0f}% ndR {ndR:+5.2f}")

    def gl(r):
        rr = dict(r)
        rr["winp"], rr["catchp"], rr["c26p"] = r["win"] * 100, r["catch"] * 100, r["c26"] * 100
        rr["r10p"] = (r["share_10r"] or 0) * 100
        for k in ("h1", "h2", "ndR"):
            rr[k] = rr[k] if rr[k] == rr[k] and rr[k] is not None else float("nan")
        return fmtg.format(**rr)
    P(f"  {len(Gd)} cells. Top 40 by mean R:")
    for _, r in Gs.head(40).iterrows():
        P(gl(r))
    P("\n  Best cell per entry (s50 exit, any stop and cap):")
    for e, d in Gd[Gd["exit"] == "s50"].groupby("entry"):
        P(gl(d.sort_values("mean", ascending=False).iloc[0]))
    P("\n  Best cell per stop (s50 exit, breakout entries only):")
    bo = Gd[(Gd["exit"] == "s50") & ~Gd["entry"].isin(["uar", "open"])]
    for s, d in bo.groupby("stop"):
        P(gl(d.sort_values("mean", ascending=False).iloc[0]))
    P("\n  Prior-day low vs day's low, close-confirmed breakouts (s50, cap none):")
    for e in ("hi1_a1_cc", "hi3_a1_cc", "hi5_a1_cc", "hi5_a3_cc", "sw3_cc", "rmvp_cc"):
        for s in ("dl", "pdl", "low3", "swl2", "rest"):
            m = Gd[(Gd["entry"] == e) & (Gd["stop"] == s) & (Gd["exit"] == "s50") & (Gd["cap"] == "none")]
            if len(m):
                P(gl(m.iloc[0]))
    P("\n  N-day high, and how many days before the entry day that high was set (intraday, pdl stop, s50, cap none):")
    for nn in HI_N:
        for kk in AGE_K:
            m = Gd[(Gd["entry"] == f"hi{nn}_a{kk}") & (Gd["stop"] == "pdl") & (Gd["exit"] == "s50") & (Gd["cap"] == "none")]
            if len(m):
                P(gl(m.iloc[0]))

    # ── B. walk-forward over the whole grid ──
    P("\n== B. Walk-forward: each year, use the cell with the best mean R on earlier years only (n >= %d) ==" % WF_MIN_TRAIN)
    cells = []
    for _, r in Gd.iterrows():
        cap = None if r["cap"] == "none" else r["cap"]
        cells.append((f"{r['entry']}/{r['stop']}/{r['exit']}/{r['cap']}", cell(T, r["entry"], r["stop"], r["exit"], cap)))
    bo_cells = [c for c in cells if not c[0].startswith(("uar/", "open/"))]
    res["wf"] = {}
    for lab, pool in (("every cell", cells), ("breakout cells only", bo_cells)):
        w = wf_select(pool)
        O = w["oos"]
        P(f"  {lab}:")
        for pk in w["picks"]:
            P(f"    {pk['year']}: {pk['pick']:<34} train {pk['train_mean']:+5.2f}R  test n {pk['test_n']:>3} {pk['test_mean']:+5.2f}R  sum {pk['test_sum']:+6.1f}")
        x = ev(O) if len(O) else {"n": 0}
        P(line(f"  out-of-sample, {lab}", x))
        res["wf"][lab] = {"picks": w["picks"], "oos": x}
    lw = led[led["year"].isin(WF_YEARS)]
    P(line("  ledger row 111, same years", ev(lw)))
    allm = np.array([c[1][c[1]["year"].isin(WF_YEARS)]["R"].mean() for c in bo_cells if len(c[1])])
    P(f"  average breakout cell, same years: {np.nanmean(allm):+.2f}R (median cell {np.nanmedian(allm):+.2f}R; "
      f"{(allm > 0).mean() * 100:.0f}% of cells positive)")

    # ── C. filters on the leading breakout cells ──
    lead = (Gd[(Gd["exit"] == "s50") & ~Gd["entry"].isin(["uar", "open"]) & (Gd["n"] >= 80)]
            .sort_values("mean", ascending=False).drop_duplicates(["entry"]).head(8))
    P("\n== C. Filters (features at the prior close) on the 8 leading breakout cells, one entry each ==")
    res["filters"] = {}
    fr = []
    for _, r in lead.iterrows():
        cap = None if r["cap"] == "none" else r["cap"]
        d = cell(T, r["entry"], r["stop"], r["exit"], cap)
        nm = f"{r['entry']}/{r['stop']}/{r['exit']}/{r['cap']}"
        P(line(nm + " (no filter)", ev(d)))
        for fn, f in FILTERS.items():
            m = f(d).fillna(False).astype(bool)
            if m.sum() < 25:
                continue
            x = ev(d[m])
            fr.append({"cell": nm, "filter": fn, "n": x["n"], "mean": x["mean"], "base": float(d["R"].mean()),
                       "h1": x.get("h1"), "h2": x.get("h2"), "years_pos": x.get("years_pos"),
                       "ex_top": x["mean_ex_top1"], "out_mean": float(d[~m]["R"].mean()) if (~m).sum() else np.nan})
    Fr = pd.DataFrame(fr)
    Fr["lift"] = Fr["mean"] - Fr["base"]
    agg = Fr.groupby("filter").agg(cells=("cell", "count"), lift_med=("lift", "median"), lift_min=("lift", "min"),
                                   up=("lift", lambda s: int((s > 0).sum())), n_med=("n", "median")).sort_values("lift_med", ascending=False)
    P("  Each filter across the 8 cells: median lift in mean R, worst lift, cells it helped, median trades kept")
    for fn, r in agg.iterrows():
        P(f"    {fn:<36} lift {r['lift_med']:+5.2f}R  worst {r['lift_min']:+5.2f}  helped {r['up']}/{r['cells']}  n~{r['n_med']:.0f}")
    res["filters"] = {"summary": agg.reset_index().to_dict("records")}

    # ── D. walk-forward with filters: cell x (filter or none) chosen on earlier years ──
    P("\n== D. Walk-forward over breakout cells x (no filter, one filter, two filters) ==")
    fk = [k for k in agg.index if agg.loc[k, "up"] >= 5]
    P(f"  filters kept for pairs (helped >= 5 of 8 cells in-sample, which leaks a little): {len(fk)}")
    pool1, pool2 = [], []
    for _, r in lead.iterrows():
        cap = None if r["cap"] == "none" else r["cap"]
        d = cell(T, r["entry"], r["stop"], r["exit"], cap)
        nm = f"{r['entry']}/{r['stop']}/{r['exit']}/{r['cap']}"
        masks = {fn: FILTERS[fn](d).fillna(False).astype(bool) for fn in FILTERS}
        pool1.append((nm, d))
        for fn, m in masks.items():
            if m.sum() >= 25:
                pool1.append((f"{nm} + {fn}", d[m]))
        for f1, f2 in combinations(fk, 2):
            m = masks[f1] & masks[f2]
            if m.sum() >= 25:
                pool2.append((f"{nm} + {f1} + {f2}", d[m]))
    for lab, pool in (("cells + one filter", pool1), ("cells + up to two filters", pool1 + pool2)):
        w = wf_select(pool)
        P(f"  {lab} ({len(pool)} configs):")
        for pk in w["picks"]:
            P(f"    {pk['year']}: {pk['pick'][:90]:<90} train {pk['train_mean']:+5.2f}R test n {pk['test_n']:>3} {pk['test_mean']:+5.2f}R")
        x = ev(w["oos"]) if len(w["oos"]) else {"n": 0}
        P(line(f"  out-of-sample, {lab}", x))
        res["wf"][lab] = {"picks": w["picks"], "oos": x}

    report_more(T, led, nodip, P, res)
    if js:
        js.parent.mkdir(parents=True, exist_ok=True)
        js.write_text(json.dumps(rounded(res), separators=(",", ":"), default=lambda o: None if o != o else (o.item() if hasattr(o, "item") else str(o))))
    print("\n".join(out))
    return 0


# ── Sections E-H (managed exits, blind thresholds, stacking without the top stock, portfolios) ──
STACK = {"RS rank <= 10": lambda d: d["rank_rs"] <= 10, "volume dry-up <= 0.8": lambda d: d["vdu"] <= 0.8,
         "peer correlation < 0.45": lambda d: d["peer_corr"] < 0.45, "leg's worst day <= 1.5 ATR": lambda d: d["leg_maxdrop"] <= 1.5,
         "peers' median RS rank <= 200": lambda d: d["peer_rank"] <= 200, "QQQ above 200-day": lambda d: d["qqq_on"] > 0,
         "trend up": lambda d: d["e9_up"] & d["e21_up"], "under 3 ATR above SMA50": lambda d: d["ext50"] <= 3}
FOCUS = (("uar", "dl", 1.0, True), ("hi1_a1", "pdl", None, False), ("open", "pdl", 1.0, False),
         ("hi1_a1_cc", "dl", None, False), ("hi3_a1", "pdl", None, False), ("pp", "dl", None, False))
SKIP_FEAT = {"sym", "p", "j", "ep", "entry", "fill", "intra", "date", "year", "ep_id", "ep_p0", "ep_f20", "atr", "c_p", "ep_day",
             "uprun", "uprun_atr", "mv2_atr", "mv3_atr", "mv4_atr",
             "mfe1", "mfe5", "mfe10", "mfe20", "mae1", "mae5", "mae10", "mae20", "race21", "squat3", "squat5", "green1"}
BLIND_Q = (0.2, 0.4, 0.6, 0.8)


def focus_cell(T, e, s, cap, trend):
    d = cell(T, e, s, "s50", cap)
    return d[d["e9_up"] & d["e21_up"]] if trend else d


def better_years(a: pd.DataFrame, b: pd.DataFrame, since: int = 2020) -> str:
    w = (a.groupby("year")["R"].mean() - b.groupby("year")["R"].mean()).dropna()
    w = w[w.index >= since]
    return f"{int((w > 0).sum())}/{len(w)}"


def blind(d: pd.DataFrame, f: str, years=range(2021, 2027)) -> dict | None:
    """Threshold and side picked on earlier years only (quantiles of the train values), applied to the next year."""
    kept, allte = [], []
    for y in years:
        tr, te = d[d["year"] < y], d[d["year"] == y]
        x, xt = tr[f].astype(float), te[f].astype(float)
        if x.notna().sum() < 60 or len(te) == 0:
            continue
        best = None
        for q in BLIND_Q:
            t = x.quantile(q)
            for side in ("<=", ">="):
                mk = (x <= t) if side == "<=" else (x >= t)
                if mk.sum() < max(30, 0.3 * len(tr)):
                    continue
                v = tr["R"][mk].mean()
                if best is None or v > best[0]:
                    best = (v, t, side)
        if best is None:
            continue
        mk = (xt <= best[1]) if best[2] == "<=" else (xt >= best[1])
        kept.append(te[mk.fillna(False)])
        allte.append(te)
    if not kept:
        return None
    K, A = pd.concat(kept), pd.concat(allte)
    return {"n": len(K), "share": len(K) / len(A), "mean": float(K["R"].mean()), "base": float(A["R"].mean()),
            "lift": float(K["R"].mean() - A["R"].mean()), "years_better": better_years(K, A, 2021),
            "lift_ex_top": float(np.sort(K["R"])[:-1].mean() - np.sort(A["R"])[:-1].mean())}


def portfolio(parts: dict[str, pd.DataFrame], start: int = 2019) -> dict:
    """Trades entered from `start` on; R a year grouped by the exit's year."""
    D = pd.concat(parts.values())
    D = D[D["year"] >= start]
    y = D.groupby("xyear")["R"].sum().reindex(range(start, 2027), fill_value=0)
    ev_ = sorted([(int(r.j), 1) for r in D.itertuples()] + [(int(r.j + r.hold + 1), -1) for r in D.itertuples()])
    cur = mx = 0
    for _, k in ev_:
        cur += k
        mx = max(mx, cur)
    eq = D.assign(xj=D["j"] + D["hold"]).groupby("xj")["R"].sum().sort_index().cumsum()
    return {"trades": len(D), "mean": float(D["R"].mean()), "r_per_year": float(y.mean()), "worst_year": float(y.min()),
            "years_pos": f"{int((y > 0).sum())}/8", "max_open": int(mx), "drawdown_r": float((eq - eq.cummax()).min())}


def cool_off(d: pd.DataFrame, k: int, kind: str) -> pd.DataFrame:
    """Trades kept under a cool-off, per stock in entry order. kind "entry": skip a trigger within k sessions of
    the last taken entry; "open": skip while a taken trade is still open; "stop": skip a trigger 1..k sessions
    after a taken trade's stop-out exit (R <= -0.9). Only exits already behind the entry bar count."""
    keep = []
    for _, g in d.sort_values("j").groupby("sym"):
        last_e, open_until, stops = -10 ** 9, -1, []
        for r in g.itertuples():
            ok = not ((kind == "entry" and r.j - last_e <= k) or (kind == "open" and r.j <= open_until)
                      or (kind == "stop" and any(1 <= r.j - x <= k for x in stops)))
            if ok:
                keep.append(r.Index)
                last_e, open_until = r.j, r.j + r.hold
                if r.R <= -0.9:
                    stops.append(r.j + r.hold)
    return d.loc[keep]


def first_per_setup(d: pd.DataFrame, labp: pd.DataFrame, gap: int) -> pd.DataFrame:
    """The first trade of each setup when a setup ends after the label has been off more than `gap` sessions."""
    ep = {}
    for s_, g in labp.groupby("sym"):
        ps = np.sort(g["p"].to_numpy())
        k = 0
        for i, p in enumerate(ps):
            if i and p - ps[i - 1] > gap:
                k += 1
            ep[(s_, p)] = k
    key = [(s_, ep.get((s_, p))) for s_, p in zip(d["sym"], d["p"])]
    return d.assign(_e=key).sort_values("j").drop_duplicates("_e").drop(columns="_e")


def report_more(T: pd.DataFrame, led: pd.DataFrame, nodip: set, P, res: dict) -> None:
    P("\n== E. Managed exits vs the 50SMA close exit (stg: breakeven at +2R, EMA10 close from +5R, 50SMA from +10R; "
      "t5: out at day 5 if never +1R; be2: breakeven at +2R) ==")
    res["exits"] = {}
    for e, s, cap, trend in FOCUS:
        for ex in ("s50", "e21") + PATH_EXITS:
            d = cell(T, e, s, ex, cap)
            d = d[d["e9_up"] & d["e21_up"]] if trend else d
            if len(d) < MIN_N:
                continue
            x = ev(d)
            nd = d[d["ep_id"].isin(nodip)]
            P(line(f"{e}/{s}/{cap or 'none'} exit {ex}", x) + f"  never-dipped {nd['R'].mean():+5.2f}R ({len(nd)})")
            res["exits"][f"{e}/{s}/{cap}/{ex}"] = {"n": x["n"], "mean": x["mean"], "nodip_mean": float(nd["R"].mean())}

    P("\n== F. Every feature, threshold and side picked blind on earlier years, applied to the next (2021-26) ==")
    feats = [c for c in T.columns if c not in SKIP_FEAT and not c.startswith(("r_", "sa_", "h_", "mfe20_", "ret_", "qret_"))]
    res["blind"] = {}
    for e, s, cap, trend in FOCUS[:5]:
        d = focus_cell(T, e, s, cap, trend)
        rows = []
        for f in feats:
            if f.startswith("j_") and (e == "open" or (e.startswith("hi") and not e.endswith("_cc"))):
                continue   # the breakout day's close isn't known at an intraday fill
            b = blind(d, f)
            if b:
                rows.append({"feat": f, **b})
        R = pd.DataFrame(rows).sort_values("lift", ascending=False)
        P(f"  {e}/{s}/{cap or 'none'} ({len(d)} trades, {len(feats)} features). Top 12 by lift, then the bottom 3:")
        for r in pd.concat([R.head(12), R.tail(3)]).itertuples():
            P(f"    {r.feat:<14} kept {r.share * 100:3.0f}%  {r.mean:+5.2f}R vs {r.base:+5.2f}R  lift {r.lift:+5.2f}  "
              f"better years {r.years_better}  lift without the top trade {r.lift_ex_top:+5.2f}")
        res["blind"][f"{e}/{s}/{cap}"] = R.to_dict("records")

    P("\n== G. Plain thresholds, stacked (pattern 17): all trades, and without the cell's top stock by summed R ==")
    res["stack"] = {}
    for e, s, cap, trend in FOCUS[:5]:
        d0 = focus_cell(T, e, s, cap, trend)
        top = d0.groupby("sym")["R"].sum().idxmax()
        for lab, d in (("all", d0), (f"without {top}", d0[d0["sym"] != top])):
            P(line(f"{e}/{s}/{cap or 'none'}, {lab}", ev(d)))
            out = {}
            for k, f in STACK.items():
                mk = f(d).fillna(False)
                if mk.sum() < 25:
                    continue
                a, b = d[mk], d[~mk]
                P(f"    {k:<30} {a['R'].mean():+5.2f}R ({len(a)}) vs {b['R'].mean():+5.2f}R ({len(b)})  better years {better_years(a, b)}")
                out[k] = {"n": len(a), "mean": float(a["R"].mean()), "rest": float(b["R"].mean()), "years_better": better_years(a, b)}
            res["stack"][f"{e}/{s}/{cap}/{lab}"] = out
        cur, used = pd.Series(True, index=d0.index), []
        for _ in range(3):
            best = None
            for k, f in STACK.items():
                mk = cur & f(d0).fillna(False)
                if k in used or mk.sum() < 80:
                    continue
                if best is None or d0[mk]["R"].mean() > best[0]:
                    best = (d0[mk]["R"].mean(), k, mk)
            if best is None:
                break
            used.append(best[1])
            cur = best[2]
        x = ev(d0[cur])
        P(line("    in-sample stack: " + " + ".join(used), x))
        for k in used:
            mk = pd.Series(True, index=d0.index)
            for kk in used:
                if kk != k:
                    mk &= STACK[kk](d0).fillna(False)
            P(line(f"      leave out {k}", ev(d0[mk])))
        P("      by year: " + " ".join(f"{y}:{int(r['count'])}/{r['mean']:+.2f}" for y, r in d0[cur].groupby("year")["R"].agg(["count", "mean"]).iterrows()))
        oos = []
        for y in range(2021, 2027):
            tr, te = d0[d0["year"] < y], d0[d0["year"] == y]
            cu, us = pd.Series(True, index=tr.index), []
            for _ in range(3):
                best = None
                for k, f in STACK.items():
                    mk = cu & f(tr).fillna(False)
                    if k in us or mk.sum() < 60:
                        continue
                    if best is None or tr[mk]["R"].mean() > best[0]:
                        best = (tr[mk]["R"].mean(), k, mk)
                if best is None or (us and best[0] <= tr[cu]["R"].mean()):
                    break
                us.append(best[1])
                cu = best[2]
            mt = pd.Series(True, index=te.index)
            for k in us:
                mt &= STACK[k](te).fillna(False)
            oos.append(te[mt])
            P(f"      walk-forward {y}: {' + '.join(us):<70} {mt.sum():>3} trades {te[mt]['R'].mean():+5.2f}R vs all {te['R'].mean():+5.2f}R")
        P(line("    walk-forward stack 2021-26", ev(pd.concat(oos))))
        P(line("    no filter 2021-26", ev(d0[d0["year"] >= 2021])))

    P("\n== H. Books, 2019-26 entries: every trade risks the same, R summed by exit year; max open = most open on one day ==")
    ledh = led.assign(hold=led["h_dl_s50"], xyear=led["xyear_dl_s50"])
    pdh = cell(T, "hi1_a1", "pdl", "s50", None)
    pdh = pdh.assign(hold=pdh["h_pdl_s50"], xyear=pdh["xyear_pdl_s50"])
    first = pdh.sort_values("j").drop_duplicates("ep_id")
    combos = {"ledger row 111": {"L": ledh}, "ledger, quiet rests only (row 122)": {"L": ledh[ledh["vdu"] <= 0.8]},
              "prior-day-high buy stop alone": {"P": pdh}, "ledger + prior-day-high": {"L": ledh, "P": pdh},
              "ledger + prior-day-high, RS rank <= 10": {"L": ledh, "P": pdh[pdh["rank_rs"] <= 10]},
              "ledger + prior-day-high before the setup's first U&R trade": {"L": ledh, "P": pdh[pdh["j"] < pdh["ep_id"].map(led.groupby("ep_id")["j"].min()).fillna(1e9)]},
              "ledger + first prior-day-high per setup": {"L": ledh, "P": first}}
    res["portfolio"] = {}
    for k, parts in combos.items():
        x = portfolio(parts)
        res["portfolio"][k] = x
        P(f"  {k:<52} {x['trades']:>5} trades {x['mean']:+5.2f}R  {x['r_per_year']:+6.1f}R a year (2019-26)  worst year "
          f"{x['worst_year']:+6.1f}  {x['years_pos']} years up  max open {x['max_open']}  worst drawdown {x['drawdown_r']:+.0f}R")


    # ── I. Never-dipped detail, rows 136-142 checks, stop bins (rule 7), harness pillars 2-5 ──
    P("\n== I. Detail behind the study doc ==")
    res["detail"] = {}
    strict = nodip - set(T.loc[T["entry"] == "uar", "ep_id"])
    P("  prior-day-high buy stop on setups with no ledger trade, by stop (50SMA exit):")
    for st in ("pdl", "low3", "low5", "low10", "rest", "swl2", "swl3", "atr1", "atr1.5", "atr2"):
        d = cell(T, "hi1_a1", st, "s50", None)
        nd, n26, ns = d[d["ep_id"].isin(nodip)], None, d[d["ep_id"].isin(strict)]
        n26 = nd[nd["year"] == 2026]
        P(f"    {st:<7} every setup {d['R'].mean():+5.2f}R ({len(d)})  no ledger trade {nd['R'].mean():+5.2f}R ({len(nd)}, "
          f"{nd['ep_id'].nunique()} setups)  2026 {n26['R'].mean():+5.2f}R ({len(n26)})  no U&R trigger at all "
          f"{ns['R'].mean():+5.2f}R ({len(ns)})")
    pdh = cell(T, "hi1_a1", "pdl", "s50", None)
    alleps = T.groupby("ep_id").agg(year=("year", "min"), f20=("ep_f20", "first"), sym=("sym", "first"))
    w26 = alleps[alleps.index.isin(nodip) & (alleps["year"] == 2026)].sort_values("f20", ascending=False).head(10)
    P("  2026 setups with no ledger trade, the 10 biggest 20-day moves, and their prior-day-high trades (R):")
    for ep, r in w26.iterrows():
        tr = pdh[pdh["ep_id"] == ep].sort_values("j")["R"].round(2).tolist()
        P(f"    {r['sym']:<6} {r['f20'] * 100:+5.0f}%  {tr if tr else 'no trade'}")
    P("  Rows 136-142: without the top stock, without the top trade, stopped share, median hold (sessions):")
    rows = {"136 prior-day high": pdh, "137 + RS rank <= 10": pdh[pdh["rank_rs"] <= 10],
            "138 next open, <= 1 ATR": cell(T, "open", "pdl", "s50", 1.0), "139 close over prior-day high": cell(T, "hi1_a1_cc", "dl", "s50", None),
            "140 pocket pivot": cell(T, "pp", "dl", "s50", None), "141 RMVP, <= 2 ATR": cell(T, "rmvp", "pdl", "s50", 2.0),
            "142 136 on no-ledger-trade setups": pdh[pdh["ep_id"].isin(nodip)], "111 ledger": led}
    for k, d in rows.items():
        top = d.groupby("sym")["R"].sum().idxmax()
        hc = [c for c in d.columns if c.startswith("h_") and d[c].notna().any() and c.endswith("_s50")]
        st = d["stop_name"].iloc[0] if "stop_name" in d else None
        hold = d["hold_"] if "hold_" in d else None
        r = np.sort(d["R"].to_numpy())
        stopped = float((d["R"] <= -0.9).mean())
        P(f"    {k:<34} {d['R'].mean():+5.2f}R ({len(d)})  without {top} {d[d['sym'] != top]['R'].mean():+5.2f}R  "
          f"without the top trade {r[:-1].mean():+5.2f}R  stopped (R <= -0.9) {stopped * 100:3.0f}%")
        res["detail"][k] = {"n": len(d), "mean": float(d["R"].mean()), "top_stock": top,
                            "without_top_stock": float(d[d["sym"] != top]["R"].mean()), "without_top_trade": float(r[:-1].mean())}
        del hc, st, hold
    P("  Stop width (rule 7 bins, ATR) with EV notes, and the >= 0.1 ATR check:")
    for k in ("136 prior-day high", "137 + RS rank <= 10", "111 ledger"):
        d = rows[k]
        P(f"   {k}:")
        for lo, hi in ((0, 0.05), (0.05, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, 1.0), (1.0, 99)):
            b = d[(d["SA"] >= lo) & (d["SA"] < hi)]
            if len(b):
                P(line(f"     {lo:g}-{hi:g} ATR" if hi < 99 else f"     {lo:g}+ ATR", ev(b)))
        P(line("     check: stop >= 0.1 ATR", ev(d[d["SA"] >= 0.1])))
    P("  Harness pillars 2-5 (from the bars after the entry bar; QQQ over the same hold):")
    for k in ("111 ledger", "136 prior-day high", "137 + RS rank <= 10"):
        d = rows[k]
        st = "dl" if k.startswith("111") else "pdl"
        er = {dd: d[f"mfe{dd}"].clip(lower=0).mean() / d[f"mae{dd}"].clip(upper=0).abs().mean() for dd in (1, 5, 10, 20)}
        rc = d["race21"].dropna()
        ex = (d[f"ret_{st}_s50"] - d[f"qret_{st}_s50"]).dropna()
        rr = eh.risk_ratios(d["R"].to_numpy())
        eq = d.assign(xj=d["j"] + d[f"h_{st}_s50"]).groupby("xj")["R"].sum().sort_index().cumsum().to_numpy()
        ul = eh.ulcer(eq, kind="r")
        months = d["date"].dt.to_period("M")
        span = pd.period_range(months.min(), months.max(), freq="M")
        topshare = d.groupby("sym")["R"].sum().max() / d["R"].sum() if d["R"].sum() > 0 else np.nan
        P(f"   {k}: E-ratio d1 {er[1]:.2f} d5 {er[5]:.2f} d10 {er[10]:.2f} d20 {er[20]:.2f} | +2/-1 ATR race (20d) hit "
          f"{(rc == 1).mean() * 100:.0f}% stop {(rc == -1).mean() * 100:.0f}% | squat 3d {d['squat3'].mean() * 100:.0f}% 5d "
          f"{d['squat5'].mean() * 100:.0f}%, green day 1 {d['green1'].mean() * 100:.0f}% | excess vs QQQ over the hold median "
          f"{ex.median() * 100:+.1f}% | Sortino {rr['sortino']:.2f} | summed-R drawdown {ul.get('max_dd', np.nan):+.0f}R, "
          f"Ulcer {ul.get('ulcer', np.nan):.1f} | {len(d) / len(span):.1f} trades a month, months with none "
          f"{(~span.isin(months.unique())).mean() * 100:.0f}% | top stock {topshare * 100:.0f}% of R")
    P("  The app's rested card (PR #633): row 137 with the 9/21 EMAs rising (ledger row 145), the pullback on the same names, splits:")
    card = pdh[(pdh["rank_rs"] <= 10) & pdh["e9_up"] & pdh["e21_up"]]
    same = led[led["rank_rs"] <= 10]
    yr = card.groupby("year")["R"].sum()
    other = card[~card["year"].isin(yr.nlargest(2).index)]
    P(line("    145 breakout, top 10 RS, EMAs rising", ev(card)))
    P(line("    U&R (row 111) on the same names", ev(same)))
    for lab, d in (("quiet (vdu <= 0.8)", card[card["vdu"] <= 0.8]), ("heavy", card[card["vdu"] > 0.8]),
                   ("QQQ above 200-day", card[card["qqq_on"] > 0]), ("QQQ below 200-day", card[card["qqq_on"] == 0])):
        P(line(f"      {lab}", ev(d)))
    top = card.groupby("sym")["R"].sum().idxmax()
    P(f"    without {top} {card[card['sym'] != top]['R'].mean():+.2f}R; lost about 1R (R <= -0.9) {(card['R'] <= -0.9).mean() * 100:.0f}%; "
      f"share of R from {', '.join(map(str, yr.nlargest(2).index))}: {yr.nlargest(2).sum() / yr.sum() * 100:.0f}%; other years "
      f"{other['R'].mean():+.2f}R ({len(other)}); never-dipped setups traded by row 137: "
      f"{pdh[(pdh['rank_rs'] <= 10) & pdh['ep_id'].isin(nodip)]['ep_id'].nunique()} of {len(nodip)}")
    res["card"] = {"n": len(card), "mean": float(card["R"].mean()), "without_top": float(card[card["sym"] != top]["R"].mean()),
                   "pullback_same_names": float(same["R"].mean()), "pullback_n": len(same)}
    P("\n== J. Cool-offs and skipping entries after up days (owner ask 2026-12-21) ==")
    P("   every row: the trades kept | the trades the rule drops; rule 6's baseline counts every trigger")
    labp = T[T["entry"] == "open"][["sym", "p"]].drop_duplicates()
    res["cool"] = {}
    for k_, d in {"ledger row 111": led.assign(hold=led["h_dl_s50"]),
                  "quiet rests, row 122": led[led["vdu"] <= 0.8].assign(hold=led["h_dl_s50"]),
                  "prior-day high, row 136": pdh.assign(hold=pdh["h_pdl_s50"]),
                  "app card, row 145": card.assign(hold=card["h_pdl_s50"])}.items():
        P(f"  {k_}:")
        rules = {"every trigger": d}
        for kk in (1, 2, 3, 5, 10):
            rules[f"skip {kk}d after an entry"] = cool_off(d, kk, "entry")
        rules["skip while a trade is open"] = cool_off(d, 0, "open")
        for kk in (1, 3, 5, 10, 20):
            rules[f"skip {kk}d after a stop-out"] = cool_off(d, kk, "stop")
        for g in (1, 3, 5, 10, 20):
            rules[f"first trade per setup, gap {g}"] = first_per_setup(d, labp, g)
        for nn in (2, 3, 4):
            rules[f"skip after {nn}+ up closes"] = d[d["uprun"] < nn]
            for kk in (1, 2):
                rules[f"  ... {nn}+ up closes only when they rose >= {kk} ATR"] = d[~((d["uprun"] >= nn) & (d["uprun_atr"] >= kk))]
            rules[f"skip when the last {nn} days rose >= 2 ATR"] = d[d[f"mv{nn}_atr"] < 2]
        out = {}
        for lab, x in rules.items():
            dr = d.loc[d.index.difference(x.index)]
            top = x.groupby("sym")["R"].sum().idxmax()
            P(line(f"    {lab}", ev(x)) + f"  without {top} {x[x['sym'] != top]['R'].mean():+5.2f}R | dropped {len(dr)} "
              f"{dr['R'].mean() if len(dr) else float('nan'):+5.2f}R")
            out[lab] = {"n": len(x), "mean": float(x["R"].mean()), "dropped_n": len(dr),
                        "dropped_mean": float(dr["R"].mean()) if len(dr) else None}
        res["cool"][k_] = out
    P("  robustness_cuts.suite, RS rank <= 10 inside row 136:")
    import robustness_cuts as rcu
    dd = pdh.assign(r=pdh["R"])
    P("    " + rcu.fmt("RS rank <= 10 vs row 136", rcu.suite(dd, dd["rank_rs"] <= 10)))


RS_BANDS = ((1, 5), (6, 10), (11, 15), (16, 20), (21, 25), (26, 30), (1, 10), (11, 20), (21, 30), (1, 20), (1, 30))


def bands(T: pd.DataFrame) -> int:
    """Owner ask 2026-12-21: why top 10 RS for the breakout line, why not 20 or 30? Rerun on a table built with
    `build --rs-top 30` (the label on the top 30 by RS instead of 20; ranks 1-20 match the default table)."""
    pdh = cell(T, "hi1_a1", "pdl", "s50", None)
    led = cell(T, "uar", "dl", "s50", 1.0)
    rows = {"breakout card: prior-day-high buy stop, stop prior-day low, EMA9 & EMA21 rising (row 145's rule)":
            pdh[pdh["e9_up"] & pdh["e21_up"]],
            "breakout, no trend filter (row 136's rule)": pdh,
            "U&R pullback, row 111's rule": led[led["e9_up"] & led["e21_up"]]}
    print(f"label list: top {int(T['rank_rs'].max())} by RS; every trigger its own trade (rule 6); EV notes per band")
    print("(1st/setup differs from `report` for ranks 1-20: a wider label merges setups; the trades and R are the same)")
    for name, D in rows.items():
        print(f"\n== {name}")
        for a, b in RS_BANDS:
            d = D[D["rank_rs"].between(a, b)]
            if not len(d):
                print(f"  RS rank {a}-{b}: no trades")
                continue
            print(line(f"RS rank {a}-{b}", ev(d)))
            top = d.groupby("sym")["R"].sum().idxmax()
            yr = d.groupby("year")["R"].agg(["sum", "count", "mean"])
            t2 = yr["sum"].nlargest(2).index
            oth = d[~d["year"].isin(t2)]
            print(f"     without {top} {d[d['sym'] != top]['R'].mean():+.2f}R | other years than {', '.join(map(str, t2))} "
                  f"{oth['R'].mean():+.2f}R ({len(oth)}) | lost about 1R {(d['R'] <= -0.9).mean() * 100:.0f}% | "
                  f"QQQ above 200-day {d[d['qqq_on'] > 0]['R'].mean():+.2f}R ({int((d['qqq_on'] > 0).sum())}), below "
                  f"{d[d['qqq_on'] == 0]['R'].mean():+.2f}R ({int((d['qqq_on'] == 0).sum())}) | first trade {int(d['year'].min())}")
            print("     by year: " + " ".join(f"{y} {r['mean']:+.2f} ({int(r['count'])})" for y, r in yr.iterrows()))
        print("  cumulative cuts (top N): " + " | ".join(
            f"{n}: {int((D['rank_rs'] <= n).sum())} {D[D['rank_rs'] <= n]['R'].mean():+.2f}R" for n in (10, 12, 15, 20, 25, 30)))
        r1 = D[D["rank_rs"].between(11, 20)].groupby("rank_rs")["R"].agg(["count", "mean"])
        print("  ranks 11-20 one by one: " + " ".join(f"{int(k)}: {v['mean']:+.2f} ({int(v['count'])})" for k, v in r1.iterrows()))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--bars-cache", type=Path, default=Path("/tmp/bars10y"))
    b.add_argument("--out", type=Path, default=Path("/tmp/rle/entries.pkl"))
    b.add_argument("--procs", type=int, default=4)
    b.add_argument("--rs-top", type=int, default=20, choices=(10, 20, 30, 50),
                   help="label list: top N by RS after the gate (the label and the app use 20)")
    r = sub.add_parser("report")
    r.add_argument("--trades", type=Path, default=Path("/tmp/rle/entries.pkl"))
    r.add_argument("--json", type=Path)
    bd = sub.add_parser("bands", help="R by RS rank band (run on a --rs-top 30 table)")
    bd.add_argument("--trades", type=Path, default=Path("/tmp/rle/entries30.pkl"))
    a = ap.parse_args(argv)
    if a.cmd == "bands":
        return bands(pd.read_pickle(a.trades))
    if a.cmd == "build":
        build(a.bars_cache, a.out, a.procs, a.rs_top)
        return 0
    return report(pd.read_pickle(a.trades), a.json)


if __name__ == "__main__":
    raise SystemExit(main())
