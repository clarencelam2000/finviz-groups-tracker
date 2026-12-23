"""analyze_divergence.py — price/indicator divergences (RSI, MACD, ...) and whether RS cancels them.

Research only (DIVERGENCE, 2026-12-22). Study doc: knowledge/divergence-study-2026-12.md.

Owner ask (2026-12-22): "divergence studies / experiments (such as RSI, MACD, etc)", "test ... divergence as a
feature amongst other studies too", and his hypothesis: "even with bearish divergence, if we have good relative
strength, or if it's making RS new highs, or if it's maybe above the RS moving average, different moving averages
maybe, or if it's still moving up ... the bearish divergence doesn't matter as much, or ... won't even play out";
optionally "if bad relative strength can nullify bullish divergences".

Every definition, window and threshold below is OURS (he set none); the study doc lists them.

Indicators (daily bars): RSI 14 (Wilder), MACD line (EMA12 - EMA26), MACD histogram (line - EMA9 of line),
stochastic %K 14, on-balance volume. RS line = close / SPY close (the radar's RS line).

Two detectors, both causal (known at the close of the signal day d):
- piv (chart reading): swing highs / lows with a W-bar window (W = 5 main, 3 check); a pivot at i is confirmed at
  d = i + W. Bearish: the newest swing high i is higher than the previous swing high k (5 <= i - k <= 60 sessions)
  and the indicator at i is below the indicator at k. Bullish: lower swing low, indicator higher.
  CONTROL = the same higher high (lower low) where that indicator confirmed it (no divergence).
- nh (at the high, no lag): d is a 60-session closing high (low); q = the highest (lowest) close in [d-60, d-5];
  bearish if the indicator at d is below the indicator at q. 10-session cool-off per stock and side.
  CONTROL = 60-session closing highs where the indicator is at or above its value at q.

Event outcomes from the close of d: excess log return vs SPY at 5/10/20/40 sessions; 20-session first passage
(-2 ATR before +2 ATR = "played out" for a bearish one); a close under the 50SMA within 20 sessions; MAE/MFE
in ATR. Context at d: liquidity floor, close > SMA50, the radar pre-list, RS rating and rank, RS-line states.

RS-line states at d (ours): rs_nh10 = RS line set a 252-session high within the last 10 sessions; rs_hh = RS line
higher at the new price pivot i than at the old one k (piv) / at d than at q (nh), i.e. RS confirmed the price high;
rs_e10 / rs_e21 / rs_s50 = RS line above its EMA10 / EMA21 / SMA50; rs_up10 / rs_up20 = RS line above its value
10 / 20 sessions back; rating >= 90 / >= 80.

Trades (feature study, rule 8: managed R): the momrank trade table (Top 20 RS U&R, ledger condition, close < SMA50
exit; Top 20 RS prior-day-high breaks) and the rested-leg label (ledger row 111, triage table). Each trade gets,
at its prior close p, the age of the newest bearish / bullish divergence per indicator and detector, and the RS
states. Bullish divergence is also tested as an entry (section E).

Rerun (bars from the cache; nothing is fetched):
    tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp        # -> /tmp/bars10y
    python3 scripts/analyze_divergence.py build --bars-cache /tmp/bars10y --out /tmp/div      # ~6 min, 4 cores
    python3 scripts/analyze_divergence.py report --in /tmp/div \
        --momrank /mnt/project-files/stockbee/momrank/momrank_trades.pkl \
        --triage /mnt/project-files/stockbee/momrank/triage_trades.pkl \
        --json knowledge/divergence/results.json > knowledge/divergence/report_out.txt
The momrank / triage pickles are rebuilt by analyze_momentum_rank.py and analyze_momentum_rank_triage.py
(their docstrings). Check figure: the rested-leg base row reads n 522, +3.27R (ledger row 111).
"""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank as amr  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
import eval_harness as eh  # noqa: E402
import robustness_cuts as rc  # noqa: E402
from analyze_radar_stages import SLIPPAGE_ATR, exit_trade, next_below  # noqa: E402
from analyze_radar_tails import ohlc_from_chart  # noqa: E402
from theme_radar import fetch_one  # noqa: E402

INDS = ("rsi", "macd", "hist", "stoch", "obv", "rsl")   # rsl = the RS line itself (price vs SPY)
RSI_N, STOCH_N = 14, 14
MACD_FAST, MACD_SLOW, MACD_SIG = 12, 26, 9
PIV_W = (5, 3)                 # swing window; 5 = main read (ours)
PIV_GAP = (5, 60)              # sessions between the two pivots (ours)
NH_N, NH_SKIP, NH_COOL = 60, 5, 10   # nh detector: 60-session closing high, q in [d-60, d-5], 10-session cool-off
HORIZ = (5, 10, 20, 40)
RACE_K, RACE_ATR = 20, 2.0
PATH_K = 20                    # path outcomes: look this many sessions ahead for a new high (low) (ours)
RS_HI_N, RS_NH_WITHIN = 252, 10
ACTIVE_K = (10, 20)            # a divergence is "active" on a trade if signalled within K sessions of p (ours)
WARM = 260
ENTRY_WITHIN = 5               # section E: buy the first prior-day-high break within 5 sessions of the signal
MAX_HOLD = 120

G: dict = {}


# ── Pure pieces ─────────────────────────────────────────────────────────────
def rsi(C: pd.DataFrame, n: int = RSI_N) -> pd.DataFrame:
    """PURE. Wilder RSI."""
    d = C.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.where(dn > 0))


def indicators(F: dict) -> dict[str, pd.DataFrame]:
    """PURE. The five indicator frames (date x symbol)."""
    C, H, L, V = F["close"], F["high"], F["low"], F["volume"]
    ema = lambda x, s: x.ewm(span=s, adjust=False, min_periods=s).mean()  # noqa: E731
    macd = ema(C, MACD_FAST) - ema(C, MACD_SLOW)
    hist = macd - macd.ewm(span=MACD_SIG, adjust=False, min_periods=MACD_SIG).mean()
    ll, hh = L.rolling(STOCH_N).min(), H.rolling(STOCH_N).max()
    stoch = (C - ll) / (hh - ll).where(hh > ll) * 100
    obv = (np.sign(C.diff()).fillna(0) * V.fillna(0)).cumsum().where(C.notna())
    r = rsi(C)
    r = r.where(r.notna() | C.isna(), 100.0)   # a run with no down day: RSI 100
    return {"rsi": r, "macd": macd, "hist": hist, "stoch": stoch, "obv": obv}


def pivots(x: np.ndarray, w: int, kind: str) -> np.ndarray:
    """PURE. Indices i of swing highs (kind 'h': x[i] > the w bars before and >= the w bars after) or swing
    lows ('l'). A pivot at i is only known at i + w."""
    s = pd.Series(x if kind == "h" else -x)
    left = s.shift(1).rolling(w, min_periods=w).max()
    right = s[::-1].shift(1).rolling(w, min_periods=w).max()[::-1]
    m = (s > left) & (s >= right)
    return np.nonzero(m.to_numpy())[0]


def pair_events(x: np.ndarray, piv: np.ndarray, gap=PIV_GAP, kind: str = "h"):
    """PURE. (i, k) pairs: pivot i and the previous pivot k with gap[0] <= i - k <= gap[1], where the price made a
    higher high (kind 'h') or a lower low ('l')."""
    out = []
    for a in range(1, len(piv)):
        i, k = piv[a], piv[a - 1]
        if not (gap[0] <= i - k <= gap[1]):
            continue
        if (kind == "h" and x[i] > x[k]) or (kind == "l" and x[i] < x[k]):
            out.append((i, k))
    return out


def nh_events(c: np.ndarray, kind: str, n=NH_N, skip=NH_SKIP, cool=NH_COOL):
    """PURE. (d, q) pairs for the nh detector: d a closing n-session high (low), q the extreme close in
    [d - n, d - skip]; a cool-off of `cool` sessions after each event."""
    s = pd.Series(c if kind == "h" else -c)
    ext = s.rolling(n, min_periods=n).max()
    hit = np.nonzero((s >= ext).to_numpy() & s.notna().to_numpy())[0]
    out, last = [], -10 ** 9
    v = s.to_numpy()
    for d in hit:
        if d - last < cool or d - n < 0:
            continue
        seg = v[d - n:d - skip + 1]
        if not np.isfinite(seg).any():
            continue
        q = d - n + int(np.nanargmax(seg))
        out.append((d, q))
        last = d
    return out


def race(h, l, c0, a, k=RACE_K, up=RACE_ATR, dn=RACE_ATR) -> int:
    """PURE. +1 if the high reaches c0 + up*a before the low reaches c0 - dn*a within k bars, -1 the other way
    (a bar touching both counts as down), 0 neither."""
    for t in range(len(h[:k])):
        if l[t] <= c0 - dn * a:
            return -1
        if h[t] >= c0 + up * a:
            return 1
    return 0


# ── Build ───────────────────────────────────────────────────────────────────
def bench(cache: Path, sym: str, idx) -> pd.DataFrame:
    return ohlc_from_chart(fetch_one(sym, rng="10y", cache_dir=cache) or {}).reindex(idx).ffill()


def prepare(cache: Path) -> None:
    amr.build(cache)
    g = amr.G
    F, C = g["F"], g["C"]
    spy, qqq = bench(cache, "SPY", C.index), bench(cache, "QQQ", C.index)
    I = indicators(F)
    rsl = C.div(spy["close"], axis=0)
    I["rsl"] = rsl
    hi = rsl.rolling(RS_HI_N, min_periods=126).max()
    rs_nh10 = (rsl.rolling(RS_NH_WITHIN, min_periods=1).max() >= hi * (1 - 1e-9))
    rsd = {"rs_nh10": rs_nh10, "rs_nh0": rsl >= hi * (1 - 1e-9),
           "rs_e10": rsl > rsl.ewm(span=10, adjust=False, min_periods=10).mean(),
           "rs_e21": rsl > rsl.ewm(span=21, adjust=False, min_periods=21).mean(),
           "rs_s50": rsl > rsl.rolling(50, min_periods=50).mean(),
           "rs_up10": rsl > rsl.shift(10), "rs_up20": rsl > rsl.shift(20)}
    qc = qqq["close"]
    G.update(F={k: v.to_numpy() for k, v in F.items()}, cols=list(C.columns), index=C.index,
             A=g["A"].to_numpy(), S50=g["S50"].to_numpy(), E21=g["E21"].to_numpy(), dv=g["dv"].to_numpy(),
             pre=g["pre"].to_numpy(), rs=g["rs"].to_numpy(), rank_rs=g["rank_rs"].to_numpy(),
             I={k: v.to_numpy() for k, v in I.items()}, rsl=rsl.to_numpy(),
             RSD={k: v.fillna(False).to_numpy() for k, v in rsd.items()},
             spy=spy["close"].to_numpy(), qqq200=(qc > qc.rolling(200, min_periods=200).mean()).to_numpy(),
             mkt=g["mkt"])


def _fwd(c, spy, d, h):
    n = len(c)
    if d + h >= n or not (c[d] > 0) or not (c[d + h] > 0):
        return np.nan
    return float(np.log(c[d + h] / c[d]) - np.log(spy[d + h] / spy[d]))


def _ctx(ci, d, out):
    g = G
    c = g["F"]["close"][:, ci]
    out.update(atrp=g["A"][d, ci] / c[d] * 100 if c[d] > 0 else np.nan, dv=g["dv"][d, ci], pre=bool(g["pre"][d, ci]), rs=g["rs"][d, ci], rank_rs=g["rank_rs"][d, ci],
               up50=bool(c[d] > g["S50"][d, ci]), qqq200=bool(g["qqq200"][d]),
               my_up=bool(g["mkt"]["my_up"][d]))
    for k, v in g["RSD"].items():
        out[k] = bool(v[d, ci])


def work_events(sym: str) -> list[dict]:
    """All divergence-or-control events of one symbol."""
    g = G
    ci = g["cols"].index(sym)
    o, h, l, c = (g["F"][k][:, ci] for k in ("open", "high", "low", "close"))
    a, s50, spy, rsl = g["A"][:, ci], g["S50"][:, ci], g["spy"], g["rsl"][:, ci]
    I = {k: v[:, ci] for k, v in g["I"].items()}
    n = len(c)
    rows = []

    def outcome(d, row):
        for hh in HORIZ:
            row[f"x{hh}"] = _fwd(c, spy, d, hh)
        e = min(n, d + 1 + RACE_K)
        if d + 1 < n and a[d] > 0:
            hw, lw = h[d + 1:e], l[d + 1:e]
            row["race"] = race(hw, lw, c[d], a[d])
            row["mae"] = float((np.nanmin(lw) - c[d]) / a[d]) if len(lw) else np.nan
            row["mfe"] = float((np.nanmax(hw) - c[d]) / a[d]) if len(hw) else np.nan
            cw, sw = c[d + 1:e], s50[d + 1:e]
            row["brk50"] = bool(np.any(cw < sw)) if len(cw) == RACE_K else np.nan
            if len(hw) == RACE_K:
                row["race21"] = race(hw, lw, c[d], a[d], up=2.0, dn=1.0)
                row["race31"] = race(hw, lw, c[d], a[d], up=3.0, dn=1.0)
                row["t_mfe"] = int(np.nanargmax(hw)) + 1
                row["t_mae"] = int(np.nanargmin(lw)) + 1
                row["sx20"] = float(c[d + RACE_K] / c[d] - spy[d + RACE_K] / spy[d]) if c[d] > 0 else np.nan
            path(d, row)
        else:
            row.update(race=np.nan, mae=np.nan, mfe=np.nan, brk50=np.nan)

    def path(d, row):
        """PATH outcomes (methodology review 2026-12-22): for a bearish event, sessions until a high above the new
        price high (x at i for piv, the close high at d for nh) within PATH_K, the deepest low before that (or within
        PATH_K if none) in % of that high and in ATR; mirror for a bullish event (a low under the new low first, the
        highest high before it)."""
        ref = row.get("_ref")
        e = min(n, d + 1 + PATH_K)
        if ref is None or e - d - 1 < PATH_K:
            return
        if row["side"] == "bear":
            hit = np.nonzero(h[d + 1:e] > ref)[0]
            t = int(hit[0]) + 1 if len(hit) else None
            seg = l[d + 1:d + 1 + (t if t else PATH_K)]
            ext = np.nanmin(seg) if len(seg) else ref
            row["new_ext"] = t is not None
            row["t_new"] = t if t else np.nan
            row["pb_pct"] = float(ext / ref - 1)
            row["pb_atr"] = float((ext - ref) / a[d])
        else:
            hit = np.nonzero(l[d + 1:e] < ref)[0]
            t = int(hit[0]) + 1 if len(hit) else None
            seg = h[d + 1:d + 1 + (t if t else PATH_K)]
            ext = np.nanmax(seg) if len(seg) else ref
            row["new_ext"] = t is not None
            row["t_new"] = t if t else np.nan
            row["pb_pct"] = float(ext / ref - 1)
            row["pb_atr"] = float((ext - ref) / a[d])

    for kind, side in (("h", "bear"), ("l", "bull")):
        x = h if kind == "h" else l
        for w in PIV_W:
            for i, k in pair_events(x, pivots(x, w, kind), kind=kind):
                d = i + w
                if d < WARM or d >= n or not (a[d] > 0):
                    continue
                row = {"sym": sym, "d": d, "det": f"piv{w}", "side": side, "i": i, "k": k, "_ref": x[i],
                       "px_move": float(x[i] / x[k] - 1), "gap": int(i - k),
                       "rs_hh": bool(rsl[i] > rsl[k]) if kind == "h" else bool(rsl[i] < rsl[k])}
                for nm, v in I.items():
                    vi, vk = v[i], v[k]
                    row[f"v_{nm}"] = vi - vk if np.isfinite(vi) and np.isfinite(vk) else np.nan
                    row[f"k_{nm}"] = vk
                _ctx(ci, d, row)
                outcome(d, row)
                row.pop("_ref", None)
                rows.append(row)
        for d, q in nh_events(c, kind):
            if d < WARM or not (a[d] > 0):
                continue
            row = {"sym": sym, "d": d, "det": "nh", "side": side, "i": d, "k": q, "_ref": h[d] if kind == "h" else l[d], "px_move": float(c[d] / c[q] - 1),
                   "gap": int(d - q), "rs_hh": bool(rsl[d] > rsl[q]) if kind == "h" else bool(rsl[d] < rsl[q])}
            for nm, v in I.items():
                vi, vk = v[d], v[q]
                row[f"v_{nm}"] = vi - vk if np.isfinite(vi) and np.isfinite(vk) else np.nan
                row[f"k_{nm}"] = vk
            _ctx(ci, d, row)
            outcome(d, row)
            row.pop("_ref", None)
            rows.append(row)
    return rows


def armed_exit(j: int, stop: float, o, l, c, ma, max_hold: int) -> tuple[float, int]:
    """PURE. Long from bar j (intraday entry, so a low through the stop on bar j counts): stopped at `stop`
    (at the open if it gapped under), or the first close under `ma` AFTER the first close above it (a bounce
    entry starts under its EMA21, so a plain close-under rule would exit at once), or the close max_hold later."""
    n = len(c)
    if l[j] <= stop:
        return stop, j
    armed = c[j] > ma[j]
    end = min(n - 1, j + max_hold)
    if end <= j:
        return np.nan, j
    for k in range(j + 1, end + 1):
        if l[k] <= stop:
            return (stop if np.isnan(o[k]) else min(o[k], stop)), k
        if armed and c[k] < ma[k]:
            return c[k], k
        if c[k] > ma[k]:
            armed = True
    return c[end], end


def bull_entries(sym: str, E: pd.DataFrame) -> list[dict]:
    """Section E: lower-low pivot events (piv5) of one symbol traded long: the first prior-day-high break within
    ENTRY_WITHIN sessions after d, if no low under the pivot low first; stop = the pivot low (main) or the
    prior-day low; exits: e21a = first close under the EMA21 after a close above it (main), s50 = first close
    under the SMA50 after a close above it, h20 = the close 20 sessions later; slippage 0.02 ATR a side."""
    g = G
    ci = g["cols"].index(sym)
    o, h, l, c = (g["F"][k][:, ci] for k in ("open", "high", "low", "close"))
    a = g["A"][:, ci]
    mas = {"e21a": (g["E21"][:, ci], MAX_HOLD), "s50a": (g["S50"][:, ci], MAX_HOLD),
           "h20": (np.full(len(c), -np.inf), 20)}
    n = len(c)
    out = []
    for ev in E.itertuples(index=False):
        d, piv_low = ev.d, l[ev.i]
        j = None
        for t in range(d + 1, min(n, d + 1 + ENTRY_WITHIN)):
            if l[t] < piv_low:
                break
            if h[t] > h[t - 1]:
                j = t
                break
        if j is None or not (a[d] > 0):
            continue
        en = max(o[j], h[j - 1]) if np.isfinite(o[j]) else h[j - 1]
        slip = SLIPPAGE_ATR * a[d]
        row = {"sym": sym, "d": d, "j": j, "eid": ev.eid}
        for sname, sp in (("piv", piv_low), ("pdl", l[j - 1])):
            risk = en + slip - sp
            row[f"stop_{sname}"] = (en - sp) / a[d]
            for ex, (ma, mh) in mas.items():
                if not (risk > 0):
                    row[f"r_{sname}_{ex}"] = np.nan
                    continue
                px, kk = armed_exit(j, sp, o, l, c, ma, mh)
                row[f"r_{sname}_{ex}"] = (px - slip - (en + slip)) / risk if np.isfinite(px) else np.nan
        out.append(row)
    return out


def _bull_worker(args):
    sym, E = args
    return bull_entries(sym, E)


def build(cache: Path, out: Path, procs: int = 4) -> None:
    out.mkdir(parents=True, exist_ok=True)
    prepare(cache)
    syms = G["cols"]
    with Pool(procs) as pool:
        rows = [r for part in pool.imap_unordered(work_events, syms, chunksize=16) for r in part]
    E = pd.DataFrame(rows)
    E["date"] = G["index"][E["d"].to_numpy()]
    E["year"] = E["date"].dt.year
    E["eid"] = np.arange(len(E))
    E.to_pickle(out / "events.pkl")
    print("events", len(E), flush=True)
    B = E[(E["side"] == "bull") & (E["det"] == "piv5")]
    jobs = [(s, g[["d", "i", "eid"]]) for s, g in B.groupby("sym")]
    with Pool(procs) as pool:
        rows = [r for part in pool.imap_unordered(_bull_worker, jobs, chunksize=8) for r in part]
    BT = pd.DataFrame(rows)
    BT.to_pickle(out / "bull_trades.pkl")
    print("bull trades", len(BT), flush=True)
    # divergence ages per (date, symbol), for the trade join: newest bearish/bullish divergence signal day <= p
    ages = {}
    nd, ns = len(G["index"]), len(syms)
    col = {s: i for i, s in enumerate(syms)}
    for (det, side), g in E.groupby(["det", "side"]):
        for nm in INDS:
            dvg = g[f"v_{nm}"] < 0 if side == "bear" else g[f"v_{nm}"] > 0
            for tag, m in ((side, dvg), (side + "ctl", ~dvg & g[f"v_{nm}"].notna())):
                sel = g[m.to_numpy()]
                M = np.full((nd, ns), -1, np.int32)
                M[sel["d"].to_numpy(), sel["sym"].map(col).to_numpy()] = sel["d"].to_numpy()
                ages[f"{tag}_{det}_{nm}"] = np.maximum.accumulate(M, axis=0)
    np.savez_compressed(out / "last_div.npz", **ages)
    with open(out / "meta.json", "w") as f:
        json.dump({"cols": syms, "dates": [str(x.date()) for x in G["index"]]}, f)
    RS = {k: v for k, v in G["RSD"].items()}
    np.savez_compressed(out / "rs_states.npz", **RS, rs=G["rs"], qqq200=G["qqq200"])


# ── Exits: divergence as a sell signal on an open trade (methodology review, 2026-12-22) ────────────────────
EXIT_RULES = ("sell", "tighten")   # sell at the signal day's close / move the stop to the signal day's low (ours)


def exits(cache: Path, inp: Path, momrank: Path, out_txt: Path | None) -> None:
    """Top 20 / Top 30 RS U&R trades (ledger condition, close < SMA50 exit): when a bearish divergence (piv5 or nh,
    per indicator) or, as the control, a higher high the indicator CONFIRMED, is signalled on a day d strictly
    after the entry and before the trade's own exit, either sell at the close of d or tighten the stop to d's low and
    let the trade run on. Every other trade is unchanged. R uses the trade's own risk and slippage."""
    prepare(cache)
    E = pd.read_pickle(inp / "events.pkl")
    E = E[(E["side"] == "bear") & E["det"].isin(["piv5", "nh"])]
    T0 = pd.read_pickle(momrank)
    U = amr.uar_trades(T0)
    lines = []
    P = lambda *x: (print(*x, flush=True), lines.append(" ".join(str(y) for y in x)))  # noqa: E731
    P("=== X. Bearish divergence as a sell signal on open trades (managed R, close < SMA50 base exit) ===")
    cols = {s_: i for i, s_ in enumerate(G["cols"])}
    for lst in ("rs20", "rs30"):
        T = U[U[f"in_{lst}"]].dropna(subset=["r_s50"]).reset_index(drop=True)
        base = T["r_s50"].to_numpy()
        P(f"\n  -- Top {lst[2:]} RS U&R: {len(T)} trades, base {base.mean():+.2f}R --")
        sig = {}
        for (det, sym), g in E.groupby(["det", "sym"]):
            for nm in INDS:
                v = g[f"v_{nm}"].to_numpy()
                sig[(det, sym, nm, "div")] = np.sort(g["d"].to_numpy()[v < 0])
                sig[(det, sym, nm, "ctl")] = np.sort(g["d"].to_numpy()[v >= 0])
        for det in ("piv5", "nh"):
            for nm in INDS:
                for kind in ("div", "ctl"):
                    newr = {rule: base.copy() for rule in EXIT_RULES}
                    hit = np.zeros(len(T), bool)
                    cut10 = 0
                    for t, row in enumerate(T.itertuples(index=False)):
                        ds = sig.get((det, row.sym, nm, kind))
                        if ds is None or row.sym not in cols:
                            continue
                        j, k = row.j, row.j + row.hold_s50
                        cand = ds[(ds > j) & (ds < k)]
                        if not len(cand):
                            continue
                        d = int(cand[0])
                        ci = cols[row.sym]
                        o, h, l, c = (G["F"][x_][:, ci] for x_ in ("open", "high", "low", "close"))
                        a = G["A"][j - 1, ci]
                        en, sp = c[j], l[j]
                        slip = SLIPPAGE_ATR * a
                        risk = en + slip - sp
                        if not (risk > 0):
                            continue
                        hit[t] = True
                        newr["sell"][t] = (c[d] - slip - (en + slip)) / risk
                        nb = next_below(c, G["S50"][:, ci])
                        px, _ = exit_trade(d, en, max(sp, l[d]), o, l, c, nb, max_hold=MAX_HOLD - (d - j))
                        if np.isfinite(px):
                            newr["tighten"][t] = (px - slip - (en + slip)) / risk
                        cut10 += base[t] >= 10
                    if hit.sum() < 30:
                        continue
                    b = base[hit]
                    msg = (f"    {det:4s} {nm:5s} {kind}: signal in {hit.sum():5d} trades ({hit.mean()*100:4.1f}%), their base "
                           f"{b.mean():+.2f}R (10R+ {int((b >= 10).sum())})")
                    for rule in EXIT_RULES:
                        e_all = eh.distribution(newr[rule], years=T["year"].to_numpy(), dates=T["date"].to_numpy())
                        msg += (f" | {rule}: hit trades {newr[rule][hit].mean():+.2f}R, all {e_all['mean']:+.2f}R "
                                f"(h1 {e_all['h1']:+.2f} h2 {e_all['h2']:+.2f}, 10R+ {e_all['share_10r']*100:.1f}%)")
                    P(msg)
    if out_txt:
        out_txt.write_text("\n".join(lines) + "\n")


# ── Report helpers ─────────────────────────────────────────────────────────
def diverges(E: pd.DataFrame, nm: str) -> pd.Series:
    """True where indicator nm diverged (bear: lower; bull: higher), False where it confirmed, NaN if unknown."""
    v = E[f"v_{nm}"]
    d = np.where(E["side"] == "bear", v < 0, v > 0)
    return pd.Series(np.where(v.notna(), d, np.nan), index=E.index)


def month_boot(df: pd.DataFrame, y: str, grp: str, n=1000, seed=7) -> tuple[float, float, float]:
    """5/50/95th percentile of mean(y | grp) - mean(y | ~grp), resampling calendar months."""
    df = df[[y, grp, "date"]].dropna()
    mo = df["date"].dt.to_period("M")
    s = df.groupby([mo, df[grp].astype(bool)])[y].agg(["sum", "count"]).unstack(fill_value=0)
    S1, N1 = s[("sum", True)].to_numpy(), s[("count", True)].to_numpy()
    S0, N0 = s[("sum", False)].to_numpy(), s[("count", False)].to_numpy()
    rng = np.random.default_rng(seed)
    k = len(S1)
    vals = []
    for _ in range(n):
        ix = rng.integers(0, k, k)
        a1, b1, a0, b0 = S1[ix].sum(), N1[ix].sum(), S0[ix].sum(), N0[ix].sum()
        if b1 and b0:
            vals.append(a1 / b1 - a0 / b0)
    q = np.percentile(vals, [5, 50, 95])
    return float(q[0]), float(q[1]), float(q[2])


def did_boot(df: pd.DataFrame, y: str, div: str, cond: str, n=1000, seed=7) -> tuple[float, float, float]:
    """Difference in differences, month bootstrap: (div - ctl | cond) - (div - ctl | ~cond)."""
    df = df[[y, div, cond, "date"]].dropna()
    mo = df["date"].dt.to_period("M").astype(str)
    key = mo + "|" + df[div].astype(bool).astype(str) + "|" + df[cond].astype(bool).astype(str)
    agg = df.groupby(key)[y].agg(["sum", "count"])
    months = sorted(set(mo))
    mi = {m: i for i, m in enumerate(months)}
    T = np.zeros((len(months), 2, 2, 2))
    for kk, r in agg.iterrows():
        m, dv_, cd = kk.split("|")
        T[mi[m], int(dv_ == "True"), int(cd == "True")] = (r["sum"], r["count"])
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n):
        S = T[rng.integers(0, len(months), len(months))].sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            mu = S[..., 0] / S[..., 1]
        v = (mu[1, 1] - mu[0, 1]) - (mu[1, 0] - mu[0, 0])
        if np.isfinite(v):
            vals.append(v)
    q = np.percentile(vals, [5, 50, 95])
    return float(q[0]), float(q[1]), float(q[2])


def ev_line(lab: str, r, years=None, dates=None) -> tuple[str, dict]:
    e = eh.distribution(r, years=years, dates=dates)
    if e["n"] == 0:
        return f"  {lab:46s} n 0", e
    s = (f"  {lab:46s} n {e['n']:6d}  R {e['mean']:+.2f}  win {e['win']*100:4.0f}%  avgW {e['avg_win']:+.2f}"
         f"  avgL {e['avg_loss']:+.2f}  10R+ {e.get('share_10r', 0)*100:4.1f}%")
    if years is not None:
        s += f"  h1 {e['h1']:+.2f} h2 {e['h2']:+.2f}  yrs+ {e['years_pos']}"
    return s, e


def pct(x) -> str:
    return "  nan " if not np.isfinite(x) else f"{x*100:+5.2f}%"


# ── Report ─────────────────────────────────────────────────────────────────
def section_events(E: pd.DataFrame, side: str, out: dict, P) -> None:
    """Section A/B: each indicator's divergence vs the control (same price structure, indicator confirmed)."""
    P(f"\n=== {'A' if side == 'bear' else 'B'}. {side.upper()} divergence events vs control (liquid, d >= warm-up) ===")
    P("  x20 = 20-session excess log return vs SPY; race- = share hitting -2 ATR before +2 ATR in 20 sessions;"
      " brk50 = share closing under the SMA50 within 20 sessions.")
    res = out.setdefault(f"events_{side}", {})
    liquid = E["dv"] >= aps.MIN_DOLLAR_VOL_M
    subsets = {"liquid": liquid, "liquid & close>SMA50": liquid & E["up50"], "pre list": E["pre"],
               "top 30 RS (pre)": E["pre"] & (E["rank_rs"] <= 30)}
    for det in ("piv5", "piv3", "nh"):
        for sub, sm in subsets.items():
            if det == "piv3" and sub != "liquid & close>SMA50":
                continue
            D = E[(E["det"] == det) & (E["side"] == side) & sm]
            if len(D) == 0:
                continue
            P(f"\n  [{det}] {sub}: events {len(D)}")
            P(f"  {'indicator':8s} {'n div':>7s} {'n ctl':>7s} {'x20 div':>8s} {'x20 ctl':>8s} {'diff':>7s} "
              f"{'5-95% (months)':>17s} {'x40 diff':>8s} {'race- div':>9s} {'ctl':>6s} {'brk50 div':>9s} {'ctl':>6s} "
              f"{'h1 diff':>8s} {'h2 diff':>8s} {'yrs':>5s}")
            for nm in INDS:
                dvg = diverges(D, nm)
                X = D.assign(div=dvg).dropna(subset=["div"])
                X["div"] = X["div"].astype(bool)
                a, b = X[X["div"]], X[~X["div"]]
                if len(a) < 30 or len(b) < 30:
                    continue
                d20 = a["x20"].mean() - b["x20"].mean()
                d40 = a["x40"].mean() - b["x40"].mean()
                lo, _, hi = month_boot(X, "x20", "div")
                rneg = lambda z: float((z["race"] == -1).mean())  # noqa: E731
                yr = X.groupby("year").apply(lambda z: z.loc[z["div"], "x20"].mean() - z.loc[~z["div"], "x20"].mean())
                same = int((np.sign(yr) == np.sign(d20)).sum())
                h1 = X[X["year"] <= 2021]; h2 = X[X["year"] >= 2022]
                hd = lambda z: z.loc[z["div"], "x20"].mean() - z.loc[~z["div"], "x20"].mean()  # noqa: E731
                P(f"  {nm:8s} {len(a):7d} {len(b):7d} {pct(a['x20'].mean()):>8s} {pct(b['x20'].mean()):>8s} {pct(d20):>7s} "
                  f"{pct(lo):>8s}..{pct(hi):<8s} {pct(d40):>8s} {rneg(a)*100:8.1f}% {rneg(b)*100:5.1f}% "
                  f"{a['brk50'].mean()*100:8.1f}% {b['brk50'].mean()*100:5.1f}% {pct(hd(h1)):>8s} {pct(hd(h2)):>8s} "
                  f"{same:2d}/{len(yr)}")
                res[f"{det}|{sub}|{nm}"] = {"n_div": len(a), "n_ctl": len(b), "x20_div": a["x20"].mean(),
                                            "x20_ctl": b["x20"].mean(), "diff20": d20, "ci90": [lo, hi], "diff40": d40,
                                            "race_neg_div": rneg(a), "race_neg_ctl": rneg(b),
                                            "brk50_div": a["brk50"].mean(), "brk50_ctl": b["brk50"].mean(),
                                            "h1": hd(h1), "h2": hd(h2), "years_same_sign": f"{same}/{len(yr)}"}


def cem_diff(X: pd.DataFrame, y: str, nm: str) -> tuple[float, float, int]:
    """Matched (coarsened exact matching) div - control difference in y: strata = year x quintile of the price
    move between the two points x RS rating band x ATR% tercile (x first-point indicator quintile for RSI and
    stochastic, whose scale is the same across stocks). Each stratum's difference is weighted by its divergence
    count; the SE is from the spread of the monthly weighted differences (month-clustered). Returns (diff, se, n_div)."""
    Z = X.dropna(subset=[y, "div"]).copy()
    if len(Z) < 200:
        return np.nan, np.nan, 0
    Z["q_move"] = pd.qcut(Z["px_move"].rank(method="first"), 5, labels=False)
    Z["q_rs"] = pd.cut(Z["rs"], [-1, 50, 80, 90, 100], labels=False)
    Z["q_atr"] = pd.qcut(Z["atrp"].rank(method="first"), 3, labels=False)
    keys = ["year", "q_move", "q_rs", "q_atr"]
    if nm in ("rsi", "stoch"):
        Z["q_k"] = pd.qcut(Z[f"k_{nm}"].rank(method="first"), 5, labels=False)
        keys.append("q_k")
    Z["mo"] = Z["date"].dt.to_period("M")
    g = Z.groupby(keys + ["div"])[y].agg(["mean", "count"]).unstack("div")
    g = g.dropna()
    g = g[(g[("count", True)] >= 3) & (g[("count", False)] >= 3)]
    if g.empty:
        return np.nan, np.nan, 0
    w = g[("count", True)]
    diff = float(((g[("mean", True)] - g[("mean", False)]) * w).sum() / w.sum())
    # month-clustered SE: the same matched difference inside each month, spread across months
    Z = Z.merge(g.index.to_frame(index=False), on=keys)
    m = Z.groupby(keys + ["mo", "div"])[y].mean().unstack("div").dropna()
    m["d"] = m[True] - m[False]
    by_mo = m.groupby("mo")["d"].mean()
    se = float(by_mo.std() / np.sqrt(len(by_mo))) if len(by_mo) > 5 else np.nan
    return diff, se, int(w.sum())


def section_harness(E: pd.DataFrame, out: dict, P) -> None:
    """A3. The full harness on the bearish (and bullish) events (methodology review, 2026-12-22): pillar 1 on 20-day
    simple excess return, pillar 2 MAE / MFE / E-ratio / time to each, pillar 3 races, PATH outcomes (new high within
    20 sessions, the pullback before it), a matched control (cem_diff), Newey-West t of the daily div - control
    series, quintiles of RSI divergence size, and monthly rank IC of divergence size against the outcome."""
    P("\n=== A3. Full harness on the events (what 'predict' can mean) ===")
    P("  sx20 = 20-session simple return minus SPY's; new = high above the new price high within 20 sessions;"
      " pb10 = a 10%+ pullback from that high before it is taken out (or within 20 if it isn't); pb_atr = depth of"
      " that pullback in ATR (median); E = mean MFE / mean |MAE| over 20; race 2/1 = +2 ATR before -1 ATR;"
      " matched = coarsened exact match (year x move size x RS band x ATR% [x first-point level for RSI/stoch]),"
      " month-clustered SE; NW t = Newey-West t (lag 19) of the daily mean div - control sx20.")
    res = out.setdefault("harness", {})
    liquid = E["dv"] >= aps.MIN_DOLLAR_VOL_M
    E = E.assign(pb10=lambda z: np.where(z["pb_pct"].notna(), z["pb_pct"] <= -0.10, np.nan),
                 pb10b=lambda z: np.where(z["pb_pct"].notna(), z["pb_pct"] >= 0.10, np.nan))
    subsets = (("bear", "piv5", "liquid & close>SMA50", liquid & E["up50"]),
               ("bear", "nh", "liquid (60-day closing highs)", liquid),
               ("bear", "piv5", "top 30 RS", E["pre"] & (E["rank_rs"] <= 30)),
               ("bear", "nh", "top 30 RS", E["pre"] & (E["rank_rs"] <= 30)),
               ("bull", "piv5", "liquid, any trend", liquid))
    for side, det, sub, sm in subsets:
        D = E[(E["det"] == det) & (E["side"] == side) & sm]
        pbc = "pb10" if side == "bear" else "pb10b"
        P(f"\n  [{side} {det}] {sub}: events {len(D)}")
        P(f"  {'ind':5s} {'grp':4s} {'n':>6s} {'sx20 mean':>9s} {'p10':>6s} {'p50':>6s} {'p90':>6s} {'MAE p50':>7s} {'MFE p50':>7s}"
          f" {'E':>5s} {'tMFE':>4s} {'race2/1':>7s} {'race3/1':>7s} {'new':>5s} {'t_new':>5s} {'pb10':>5s} {'pb_atr':>6s}")
        for nm in INDS:
            X = D.assign(div=diverges(D, nm)).dropna(subset=["div"])
            X["div"] = X["div"].astype(bool)
            if X["div"].sum() < 50 or (~X["div"]).sum() < 50:
                continue
            for lab, z in (("div", X[X["div"]]), ("ctl", X[~X["div"]])):
                q = z["sx20"].dropna()
                if len(q) == 0:
                    continue
                pct_ = np.percentile(q, [10, 50, 90]) * 100
                e_ratio = z["mfe"].mean() / abs(z["mae"].mean()) if z["mae"].mean() < 0 else np.nan
                r21, r31 = (z["race21"] == 1).mean() * 100, (z["race31"] == 1).mean() * 100
                P(f"  {nm:5s} {lab:4s} {len(z):6d} {q.mean()*100:+8.2f}% {pct_[0]:+6.1f} {pct_[1]:+6.1f} {pct_[2]:+6.1f} "
                  f"{z['mae'].median():+7.2f} {z['mfe'].median():+7.2f} {e_ratio:5.2f} {z['t_mfe'].median():4.0f} "
                  f"{r21:6.1f}% {r31:6.1f}% {z['new_ext'].mean()*100:4.0f}% {z['t_new'].median():5.0f} "
                  f"{np.nanmean(z[pbc].astype(float))*100:4.0f}% {z['pb_atr'].median():+6.2f}")
                res[f"{side}|{det}|{sub}|{nm}|{lab}"] = {
                    "n": len(z), "sx20": q.mean(), "p10": pct_[0], "p50": pct_[1], "p90": pct_[2],
                    "mae_p50": z["mae"].median(), "mfe_p50": z["mfe"].median(), "e_ratio": e_ratio,
                    "race21_up": r21, "race31_up": r31, "new_ext": z["new_ext"].mean(), "pb10": np.nanmean(z[pbc].astype(float)),
                    "pb_atr_p50": z["pb_atr"].median()}
            # matched control and Newey-West
            parts = []
            Xm = X.assign(new_f=X["new_ext"].astype(float), pb_f=X[pbc].astype(float))
            for y, lab, sc in (("sx20", "sx20", 100), ("new_f", "new high", 100), ("pb_f", "pb10", 100), ("pb_atr", "pb_atr", 1)):
                dfx, se, nd = cem_diff(Xm, y, nm)
                parts.append(f"{lab} {dfx*sc:+.2f} (SE {se*sc:.2f})")
                res[f"{side}|{det}|{sub}|{nm}|matched|{lab}"] = {"diff": dfx, "se": se, "n_div": nd}
            daily = X.groupby(["date", "div"])["sx20"].mean().unstack().dropna()
            nw = eh.newey_west_t((daily[True] - daily[False]).to_numpy(), 19) if len(daily) > 60 else np.nan
            res[f"{side}|{det}|{sub}|{nm}|nw_t"] = nw
            P("        matched div - ctl: " + "; ".join(parts) + f"; NW t (sx20) {nw:+.2f}")
    # dose: quintiles of RSI divergence size inside the divergence events, and monthly rank IC
    P("\n  Dose inside bearish piv5 RSI divergences (liquid & close>SMA50): quintile of RSI points lost (Q5 = biggest)")
    D = E[(E["det"] == "piv5") & (E["side"] == "bear") & liquid & E["up50"] & (E["v_rsi"] < 0)].dropna(subset=["sx20"])
    D = D.assign(size=-D["v_rsi"], q=pd.qcut((-D["v_rsi"]).rank(method="first"), 5, labels=[1, 2, 3, 4, 5]))
    for qv, g in D.groupby("q", observed=True):
        P(f"    Q{qv}: RSI -{g['size'].min():.1f}..-{g['size'].max():.1f}  n {len(g):5d}  sx20 {g['sx20'].mean()*100:+.2f}%"
          f"  new {g['new_ext'].mean()*100:.0f}%  pb10 {np.nanmean(g['pb10'].astype(float))*100:.0f}%  pb_atr {g['pb_atr'].median():+.2f}")
        res[f"dose_rsi_q{qv}"] = {"n": len(g), "sx20": g["sx20"].mean(), "new": g["new_ext"].mean()}
    mo = D["date"].dt.to_period("M")
    ic = D.groupby(mo).apply(lambda z: z["size"].rank().corr(z["sx20"].rank()) if len(z) >= 20 else np.nan).dropna()
    P(f"    monthly rank IC (size vs sx20): mean {ic.mean():+.3f}, IC_IR {ic.mean() / ic.std():+.2f}, months > 0 "
      f"{(ic > 0).mean()*100:.0f}% ({len(ic)} months)")
    res["dose_rsi_ic"] = {"mean": ic.mean(), "ir": ic.mean() / ic.std(), "pos": (ic > 0).mean()}


def section_dose(E: pd.DataFrame, out: dict, P) -> None:
    """Size of the divergence (RSI points, MACD histogram in ATR is not comparable, so RSI only) and the
    classic 'from overbought' version."""
    P("\n=== A2. Dose: how big the RSI divergence is (piv5, liquid & close>SMA50) ===")
    D = E[(E["det"] == "piv5") & (E["dv"] >= aps.MIN_DOLLAR_VOL_M) & E["up50"]]
    res = out.setdefault("dose", {})
    for side in ("bear", "bull"):
        X = D[D["side"] == side]
        v = X["v_rsi"] * (1 if side == "bull" else -1)    # positive = diverging by that many RSI points
        bins = [(-1e9, -10), (-10, -5), (-5, 0), (0, 5), (5, 10), (10, 20), (20, 1e9)]
        P(f"  {side}: RSI points of divergence (negative = indicator confirmed by that much)")
        for lo, hi in bins:
            m = (v > lo) & (v <= hi)
            z = X[m]
            if len(z) < 50:
                continue
            P(f"    {lo:>6.0f}..{hi:<6.0f} n {len(z):6d}  x20 {pct(z['x20'].mean())}  x40 {pct(z['x40'].mean())}"
              f"  race- {float((z['race'] == -1).mean())*100:5.1f}%  brk50 {z['brk50'].mean()*100:5.1f}%")
            res[f"{side}|{lo}|{hi}"] = {"n": len(z), "x20": z["x20"].mean(), "x40": z["x40"].mean()}
        if side == "bear":
            ob = X["k_rsi"] >= 70
            for lab, m in (("first peak RSI >= 70 (classic), diverging", ob & (v > 0)),
                           ("first peak RSI >= 70, confirmed", ob & (v <= 0)),
                           ("first peak RSI < 70, diverging", ~ob & (v > 0)),
                           ("first peak RSI < 70, confirmed", ~ob & (v <= 0))):
                z = X[m]
                P(f"    {lab:44s} n {len(z):6d}  x20 {pct(z['x20'].mean())}  x40 {pct(z['x40'].mean())}"
                  f"  race- {float((z['race'] == -1).mean())*100:5.1f}%")
                res[f"classic|{lab}"] = {"n": len(z), "x20": z["x20"].mean(), "x40": z["x40"].mean()}


RS_CONDS = ("rs_nh10", "rs_hh", "rs_e10", "rs_e21", "rs_s50", "rs_up10", "rs_up20", "rs90", "rs80", "top30")


def add_rs(E: pd.DataFrame) -> pd.DataFrame:
    E = E.copy()
    E["rs90"] = E["rs"] >= 90
    E["rs80"] = E["rs"] >= 80
    E["top30"] = E["pre"] & (E["rank_rs"] <= 30)
    E["rs_strong"] = E["rs_nh10"] & E["rs_s50"]
    return E


def section_rs(E: pd.DataFrame, side: str, out: dict, P) -> None:
    """Section C/D: the divergence's effect (div - ctl) when RS is strong vs weak; DiD with a month bootstrap.
    Bearish events: liquid names closing above their SMA50 (where his longs are); bullish: every liquid name."""
    tag = "C" if side == "bear" else "D"
    where = "liquid & close>SMA50" if side == "bear" else "liquid, any trend"
    P(f"\n=== {tag}. Does RS change what a {side} divergence does? (div - control, x20; {where}) ===")
    P("  pen = x20(div) - x20(control) inside each RS state; DiD = pen(RS state true) - pen(false); 5-95% from"
      " resampling months. His hypothesis (bearish): DiD > 0 (strong RS shrinks the damage).")
    res = out.setdefault(f"rs_{side}", {})
    base = E["dv"] >= aps.MIN_DOLLAR_VOL_M
    if side == "bear":
        base &= E["up50"]
    for det in ("piv5", "nh"):
        D = E[(E["det"] == det) & (E["side"] == side) & base]
        for nm in INDS:
            X = D.assign(div=diverges(D, nm)).dropna(subset=["div"])
            X["div"] = X["div"].astype(bool)
            P(f"\n  [{det}] {nm}: n {len(X)} (div {int(X['div'].sum())})")
            P(f"  {'RS state':10s} {'share':>6s} | {'true: div':>9s} {'ctl':>7s} {'pen':>7s} | {'false: div':>10s} "
              f"{'ctl':>7s} {'pen':>7s} | {'DiD':>7s} {'5-95%':>17s} | {'h1 DiD':>7s} {'h2 DiD':>7s}")
            for cond in RS_CONDS + ("rs_strong",):
                if cond not in X or (nm == "rsl" and cond == "rs_hh"):
                    continue
                Y = X.dropna(subset=[cond])
                Y = Y.assign(cnd=Y[cond].astype(bool))
                cell = lambda z, dv_: z.loc[z["div"] == dv_, "x20"].mean()  # noqa: E731
                t, f = Y[Y["cnd"]], Y[~Y["cnd"]]
                if min((t["div"]).sum(), (~t["div"]).sum(), (f["div"]).sum(), (~f["div"]).sum()) < 30:
                    continue
                pt, pf = cell(t, True) - cell(t, False), cell(f, True) - cell(f, False)
                lo, _, hi = did_boot(Y, "x20", "div", "cnd")
                hh = []
                for half in (Y[Y["year"] <= 2021], Y[Y["year"] >= 2022]):
                    a_, b_ = half[half["cnd"]], half[~half["cnd"]]
                    hh.append((cell(a_, True) - cell(a_, False)) - (cell(b_, True) - cell(b_, False)))
                P(f"  {cond:10s} {Y['cnd'].mean()*100:5.0f}% | {pct(cell(t, True)):>9s} {pct(cell(t, False)):>7s} {pct(pt):>7s} | "
                  f"{pct(cell(f, True)):>10s} {pct(cell(f, False)):>7s} {pct(pf):>7s} | {pct(pt - pf):>7s} "
                  f"{pct(lo):>8s}..{pct(hi):<8s} | {pct(hh[0]):>7s} {pct(hh[1]):>7s}")
                res[f"{det}|{nm}|{cond}"] = {"share": Y["cnd"].mean(), "pen_true": pt, "pen_false": pf, "did": pt - pf,
                                             "ci90": [lo, hi], "div_true": cell(t, True), "ctl_true": cell(t, False),
                                             "div_false": cell(f, True), "ctl_false": cell(f, False),
                                             "did_h1": hh[0], "did_h2": hh[1],
                                             "n_true_div": int(t["div"].sum()), "n_false_div": int(f["div"].sum())}


def attach_div(T: pd.DataFrame, inp: Path) -> pd.DataFrame:
    """Divergence ages and RS states at each trade's prior close p = j - 1."""
    meta = json.loads((inp / "meta.json").read_text())
    col = {s: i for i, s in enumerate(meta["cols"])}
    Z = np.load(inp / "last_div.npz")
    RS = np.load(inp / "rs_states.npz")
    T = T[T["sym"].isin(col)].copy()
    p = T["j"].to_numpy() - 1
    ci = T["sym"].map(col).to_numpy()
    for k in Z.files:
        last = Z[k][p, ci]
        T[f"age_{k}"] = np.where(last >= 0, p - last, 9999)
    for k in ("rs_nh10", "rs_nh0", "rs_e10", "rs_e21", "rs_s50", "rs_up10", "rs_up20"):
        T[k] = RS[k][p, ci]
    # the same RS states read on the day the newest divergence was signalled (d = p - age), where there is one
    for dk in ("bear_nh_rsi", "bear_nh_hist", "bear_nh_macd", "bear_piv5_rsi", "bear_piv5_hist", "bear_piv5_macd"):
        age = T[f"age_{dk}"].to_numpy()
        dd = np.clip(p - np.where(age < 9999, age, 0), 0, None)
        for k in ("rs_e10", "rs_e21", "rs_up20"):
            T[f"{k}@{dk}"] = np.where(age < 9999, RS[k][dd, ci], False)
    T["qqq200"] = RS["qqq200"][p]
    return T.copy()


def trade_sets(M: pd.DataFrame, Tr: pd.DataFrame) -> dict[str, pd.DataFrame]:
    U = amr.uar_trades(M)
    out = {"Top 20 RS U&R (ledger cond)": U[U["in_rs20"]].assign(r=lambda d: d["r_s50"]),
           "Top 30 RS U&R (ledger cond)": U[U["in_rs30"]].assign(r=lambda d: d["r_s50"])}
    P_ = M[(M["setup"] == "pdh") & M["e9_up"] & M["e21_up"] & (M["stop_atr"] <= amr.STOP_CAP_ATR) & M["in_rs20"]]
    out["Top 20 RS prior-day-high (ledger cond)"] = P_.assign(r=lambda d: d["r_s50"])
    d = Tr[Tr["setup"].isin(amr.UAR)]
    d = d[d["e9_up"] & d["e21_up"] & (d["stop_atr"] <= amr.STOP_CAP_ATR) & d["in_rs20"]]
    d = d.sort_values(["sym", "j", "setup"]).drop_duplicates(["sym", "j"])
    rl = d[(d["leg40"] >= 1.9) & (d["since_hi10"] >= 3) & ~(d["spike40"] >= 0.6)]
    out["Rested leg (ledger row 111)"] = rl.assign(r=lambda z: z["r_s50"])
    return out


def div_state(T: pd.DataFrame, side: str, det: str, nm: str, K: int) -> np.ndarray:
    """Per trade: 2 = a divergence on nm within K sessions of p, 1 = only a confirmed (no-divergence) event of
    the same price structure within K, 0 = neither. nm 'any' = a divergence on any of the six."""
    if nm == "any":
        dv_ = np.zeros(len(T), bool)
        ct = np.zeros(len(T), bool)
        for x in INDS:
            dv_ |= (T[f"age_{side}_{det}_{x}"] <= K).to_numpy()
            ct |= (T[f"age_{side}ctl_{det}_{x}"] <= K).to_numpy()
    else:
        dv_ = (T[f"age_{side}_{det}_{nm}"] <= K).to_numpy()
        ct = (T[f"age_{side}ctl_{det}_{nm}"] <= K).to_numpy()
    return np.where(dv_, 2, np.where(ct, 1, 0))


def section_trades(sets: dict, out: dict, P) -> None:
    P("\n=== F. Divergence as a feature on the trades we already take (managed R, close < SMA50 exit) ===")
    P("  At the entry's prior close p: 'div' = that indicator diverged on a price high (low) signalled within K"
      " sessions; 'confirmed' = the same kind of high (low) within K but the indicator confirmed it; 'none' = no"
      " such high (low) within K. R per trade / n, h1 | h2, years positive.")
    res = out.setdefault("trades", {})
    for name, T in sets.items():
        T = T.dropna(subset=["r"])
        r, yr, dt = T["r"].to_numpy(), T["year"].to_numpy(), T["date"].to_numpy()
        s, e = ev_line("all trades (base)", r, yr, dt)
        P(f"\n  -- {name} --\n{s}")
        res[f"{name}|base"] = e
        for side in ("bear", "bull"):
            for det in ("piv5", "nh"):
                for K in ACTIVE_K:
                    P(f"  [{side} {det} K={K}] {'':4s} {'div':>26s} {'confirmed':>26s} {'none':>26s}")
                    for nm in INDS + ("any",):
                        st = div_state(T, side, det, nm, K)
                        cells = []
                        for v in (2, 1, 0):
                            m = st == v
                            e_ = eh.distribution(r[m], years=yr[m], dates=dt[m])
                            cells.append(e_)
                            res[f"{name}|{side}|{det}|{K}|{nm}|{('div', 'ctl', 'none')[2 - v]}"] = e_
                        f = lambda e_: (f"{e_['mean']:+5.2f}R/{e_['n']:5d} {e_['h1']:+5.2f}|{e_['h2']:+5.2f} {e_['years_pos']}"  # noqa: E731
                                        if e_["n"] else f"{'-':>26s}")
                        P(f"    {nm:6s} {f(cells[0]):>26s} {f(cells[1]):>26s} {f(cells[2]):>26s}")


def section_robust(sets: dict, out: dict, P) -> None:
    """robustness_cuts suite on the headline feature results: divergence trades vs the rest of the base."""
    P("\n=== F2. Robustness of the headline trade results (robustness_cuts.suite: rule = 'div', base = all) ===")
    res = out.setdefault("robust", {})
    for name, T in sets.items():
        T = T.dropna(subset=["r"])
        d = T[["r", "date", "year", "sym"]].reset_index(drop=True)
        for side, det, nm, K in (("bear", "piv5", "any", 10), ("bear", "piv5", "macd", 10), ("bear", "piv5", "rsi", 10),
                                 ("bear", "nh", "any", 20), ("bear", "nh", "rsl", 20), ("bear", "piv5", "rsl", 10)):
            st = div_state(T, side, det, nm, K)
            for lab, m in (("div", st == 2), ("no div", st != 2)):
                su = rc.suite(d, pd.Series(m))
                P(rc.fmt(f"{name[:24]} {side} {det} {nm} K{K} {lab}", su))
                yo = su["loyo"]["by_year_out"]
                P("      edge with each year left out: " + " ".join(f"{y}:{v:+.2f}" for y, v in yo.items())
                  + "  (for a rule that lowers R, the least negative of these is the cautious read)")
                res[f"{name}|{side}|{det}|{nm}|{K}|{lab}"] = su


def section_dose_trades(sets: dict, out: dict, P) -> None:
    """F3. Dose: sessions since the bearish pivot divergence (age) and the stop-width check (stops >= 0.1 ATR)."""
    P("\n=== F3. Dose on the trades: sessions since the newest bearish divergence (piv5), and stops >= 0.1 ATR ===")
    res = out.setdefault("dose_trades", {})
    bins = ((0, 3), (4, 6), (7, 10), (11, 20), (21, 40), (41, 9998), (9999, 9999))
    for name, T in sets.items():
        T = T.dropna(subset=["r"])
        r = T["r"].to_numpy()
        P(f"  -- {name} --")
        for nm in ("any", "rsi", "macd", "hist"):
            if nm == "any":
                age = np.min(np.stack([T[f"age_bear_piv5_{x}"].to_numpy() for x in INDS]), axis=0)
            else:
                age = T[f"age_bear_piv5_{nm}"].to_numpy()
            cells = []
            for lo, hi in bins:
                m = (age >= lo) & (age <= hi)
                cells.append(f"{lo}-{hi if hi < 9998 else '+'}: {r[m].mean():+.2f}R/{int(m.sum())}" if m.sum() else f"{lo}-{hi}: -")
                res[f"{name}|{nm}|{lo}"] = {"n": int(m.sum()), "r": float(r[m].mean()) if m.sum() else None}
            P(f"    {nm:5s} " + " | ".join(c.replace("9999-9999", "never") for c in cells))
        st = T["stop_atr"].to_numpy() >= 0.1
        for nm in ("any", "macd"):
            m = div_state(T, "bear", "piv5", nm, 10) == 2
            P(f"    stops >= 0.1 ATR, {nm} K10: div {r[st & m].mean():+.2f}R/{int((st & m).sum())}  no div {r[st & ~m].mean():+.2f}R/{int((st & ~m).sum())}")


def section_neighbours(sets: dict, out: dict, P) -> None:
    """F5. Anti-Thaddeus-Young check for the MACD-line result: pivot window 3 vs 5, window K 5/10/15/20."""
    P("\n=== F5. Neighbours of the MACD-line bearish divergence rule (div / confirmed / none, R per trade / n) ===")
    res = out.setdefault("neighbours", {})
    for name, T in sets.items():
        T = T.dropna(subset=["r"])
        r = T["r"].to_numpy()
        P(f"  -- {name} (base {r.mean():+.2f}R) --")
        for det in ("piv5", "piv3"):
            for K in (5, 10, 15, 20):
                for nm in ("macd", "rsi", "hist"):
                    st = div_state(T, "bear", det, nm, K)
                    cells = [(r[st == v].mean() if (st == v).any() else np.nan, int((st == v).sum())) for v in (2, 1, 0)]
                    P(f"    {det} K{K:<2d} {nm:5s} div {cells[0][0]:+.2f}/{cells[0][1]:5d}  confirmed {cells[1][0]:+.2f}/{cells[1][1]:5d}"
                      f"  none {cells[2][0]:+.2f}/{cells[2][1]:5d}")
                    res[f"{name}|{det}|{K}|{nm}"] = cells


def section_strata(sets: dict, out: dict, P) -> None:
    """F4. Is the bearish-divergence penalty something else in disguise? The piv5 'any' K10 split inside strata
    of RS rank, market (QQQ above its 200-day), extension over the EMA21 (ATR terciles) and year."""
    P("\n=== F4. The piv5 bearish divergence (any indicator, within 10 sessions) inside strata: R div / R no div (n div) ===")
    res = out.setdefault("strata", {})
    for name in ("Top 20 RS U&R (ledger cond)", "Top 30 RS U&R (ledger cond)"):
        T = sets[name].dropna(subset=["r"]).copy()
        T["div"] = div_state(T, "bear", "piv5", "any", 10) == 2
        T["rank_band"] = np.where(T["rank_rs"] <= 10, "rank 1-10", "rank 11+")
        T["mkt"] = np.where(T["qqq200"], "QQQ > 200d", "QQQ < 200d")
        T["ext"] = pd.qcut(T["ext21_atr"], 3, labels=["ext21 low", "ext21 mid", "ext21 high"]).astype(str)
        P(f"  -- {name} --")
        for col in ("rank_band", "mkt", "ext", "year"):
            parts = []
            for k, g in T.groupby(col):
                a_, b_ = g.loc[g["div"], "r"], g.loc[~g["div"], "r"]
                if len(a_) < 10:
                    continue
                parts.append(f"{k}: {a_.mean():+.2f}/{b_.mean():+.2f} ({len(a_)})")
                res[f"{name}|{col}|{k}"] = {"div": a_.mean(), "nodiv": b_.mean(), "n_div": len(a_), "n_nodiv": len(b_)}
            P(f"    {col:9s} " + " | ".join(parts))


def section_trades_rs(sets: dict, out: dict, P) -> None:
    """His hypothesis on the trades: an active bearish divergence at entry, split by RS state; DiD in R."""
    P("\n=== G. On the trades: does good RS cancel an active bearish divergence? (R per trade, close < SMA50) ===")
    P("  pen = R(div) - R(no div) inside the RS state; DiD = pen(true) - pen(false), 5-95% from resampling months;"
      " his hypothesis: pen(true) near 0 and DiD > 0.")
    res = out.setdefault("trades_rs", {})
    for name, T in sets.items():
        T = T.dropna(subset=["r"]).copy()
        T["rs90"] = T["rs"] >= 90
        P(f"\n  -- {name} (base {T['r'].mean():+.2f}R, n {len(T)}) --")
        P(f"  {'bearish div within K':22s} {'RS state':9s} | {'RS true: div':>14s} {'no div':>14s} {'pen':>6s} | "
          f"{'RS false: div':>14s} {'no div':>14s} {'pen':>6s} | {'DiD':>6s} {'5-95%':>14s} | h1/h2 DiD")
        for det, K in (("piv5", 10), ("nh", 20)):
            for nm in ("rsi", "macd", "hist", "obv", "rsl", "any"):
                m = div_state(T, "bear", det, nm, K) == 2
                for cond in ("rs_nh10", "rs_nh0", "rs_e10", "rs_e21", "rs_s50", "rs_up10", "rs_up20", "rs90"):
                    if nm == "rsl" and cond in ("rs_nh10", "rs_nh0"):
                        continue
                    c = T[cond].to_numpy().astype(bool)
                    rr = T["r"].to_numpy()
                    cells = [(int((cc & dv_).sum()), rr[cc & dv_].mean() if (cc & dv_).any() else np.nan)
                             for cc in (c, ~c) for dv_ in (m, ~m)]
                    if min(x[0] for x in cells) < 15:
                        continue
                    pt, pf = cells[0][1] - cells[1][1], cells[2][1] - cells[3][1]
                    Y = pd.DataFrame({"r": rr, "div": m, "cnd": c, "date": T["date"].to_numpy(), "year": T["year"].to_numpy()})
                    lo, _, hi = did_boot(Y, "r", "div", "cnd", n=500)
                    hh = []
                    for half in (Y[Y["year"] <= 2021], Y[Y["year"] >= 2022]):
                        g_ = lambda cc, dv_, h_=half: h_.loc[(h_["cnd"] == cc) & (h_["div"] == dv_), "r"].mean()  # noqa: E731
                        hh.append((g_(True, True) - g_(True, False)) - (g_(False, True) - g_(False, False)))
                    f = lambda x: f"{x[1]:+5.2f}R/{x[0]:5d}"  # noqa: E731
                    P(f"  {('bear ' + det + ' ' + nm + ' K' + str(K)):22s} {cond:9s} | {f(cells[0]):>14s} {f(cells[1]):>14s} "
                      f"{pt:+6.2f} | {f(cells[2]):>14s} {f(cells[3]):>14s} {pf:+6.2f} | {pt - pf:+6.2f} "
                      f"{lo:+6.2f}..{hi:+6.2f} | {hh[0]:+.2f}/{hh[1]:+.2f}")
                    res[f"{name}|{det}|{nm}|{K}|{cond}"] = {"cells": cells, "pen_true": pt, "pen_false": pf,
                                                            "did": pt - pf, "ci90": [lo, hi], "did_h1": hh[0], "did_h2": hh[1]}


def section_ledger(sets: dict, out: dict, P) -> None:
    """L. The rows added to knowledge/setup-ledger.md (full EV notes)."""
    P("\n=== L. Setup-ledger rows ===")
    res = out.setdefault("ledger", {})
    t20, t30 = sets["Top 20 RS U&R (ledger cond)"].dropna(subset=["r"]), sets["Top 30 RS U&R (ledger cond)"].dropna(subset=["r"])
    rl = sets["Rested leg (ledger row 111)"].dropna(subset=["r"])

    def nh_rs(T, up):
        m = np.zeros(len(T), bool)
        for x in ("rsi", "hist"):
            m |= div_state(T, "bear", "nh", x, 20) == 2
        return m & (T["rs_up20"].to_numpy().astype(bool) == up)

    rows = {
        "164 Top 20 RS U&R, MACD-line bearish divergence (piv5) within 10": (t20, div_state(t20, "bear", "piv5", "macd", 10) == 2),
        "165 Top 20 RS U&R, higher swing high MACD confirmed within 10": (t20, div_state(t20, "bear", "piv5", "macd", 10) == 1),
        "166 Top 30 RS U&R, MACD-line bearish divergence (piv5) within 10": (t30, div_state(t30, "bear", "piv5", "macd", 10) == 2),
        "167 Top 30 RS U&R, higher swing high MACD confirmed within 10": (t30, div_state(t30, "bear", "piv5", "macd", 10) == 1),
        "168 Top 20 RS U&R, RSI/hist divergence at a 60-day closing high within 20, RS line down 20d": (t20, nh_rs(t20, False)),
        "169 Top 20 RS U&R, RSI/hist divergence at a 60-day closing high within 20, RS line up 20d": (t20, nh_rs(t20, True)),
        "170 Rested leg (row 111), MACD-line bearish divergence (piv5) within 10": (rl, div_state(rl, "bear", "piv5", "macd", 10) == 2),
        "171 Rested leg (row 111), MACD-line bearish divergence (piv3) within 10": (rl, div_state(rl, "bear", "piv3", "macd", 10) == 2),
    }
    for lab, (T, m) in rows.items():
        sline, e = ev_line(lab[:46], T["r"][m], T["year"][m], T["date"][m])
        P(sline + f"   [{lab}]")
        z = T[m]
        why = (z["why_s50"].value_counts(normalize=True) * 100).round(0).to_dict() if "why_s50" in z else {}
        big = z[z["r"] >= 10]
        P(f"      stop median {z['stop_atr'].median():.2f} ATR / {z['stop_pct'].median():.1f}%; exits {why}; "
          f"hold median {z['hold_s50'].median():.0f} sessions, 10R+ winners' median hold "
          f"{big['hold_s50'].median() if len(big) else float('nan'):.0f}")
        tot = z.groupby("sym")["r"].sum().sort_values(ascending=False)
        P("      without the top 1 / 3 / 5 stocks: " + " / ".join(
            f"{z.loc[~z['sym'].isin(tot.index[:k]), 'r'].mean():+.2f}R" for k in (1, 3, 5)))
        e = dict(e, stop_atr_med=float(z["stop_atr"].median()), stop_pct_med=float(z["stop_pct"].median()),
                 exits=why, hold_med=float(z["hold_s50"].median()))
        res[lab] = e


def section_rs_at_d(sets: dict, out: dict, P) -> None:
    """G2. His hypothesis with RS read on the divergence day d instead of the entry's prior close p."""
    P("\n=== G2. RS read on the day the divergence printed (not at entry): R / n for divergence trades ===")
    res = out.setdefault("rs_at_d", {})
    for name in ("Top 20 RS U&R (ledger cond)", "Top 30 RS U&R (ledger cond)"):
        T = sets[name].dropna(subset=["r"])
        r = T["r"].to_numpy()
        P(f"  -- {name} (base {r.mean():+.2f}R) --")
        for det, K in (("nh", 20), ("piv5", 10)):
            for nm in ("rsi", "hist", "macd"):
                m = div_state(T, "bear", det, nm, K) == 2
                nd = r[~m].mean()
                for cond in ("rs_e10", "rs_e21", "rs_up20"):
                    c = T[f"{cond}@bear_{det}_{nm}"].to_numpy().astype(bool)
                    a_, b_ = r[m & c], r[m & ~c]
                    P(f"    {det} {nm:5s} K{K:<2d} {cond:7s} at d: true {a_.mean():+.2f}/{len(a_):5d}  false "
                      f"{b_.mean() if len(b_) else np.nan:+.2f}/{len(b_):4d}  (no divergence {nd:+.2f})")
                    res[f"{name}|{det}|{nm}|{cond}"] = {"true": [len(a_), a_.mean()], "false": [len(b_), b_.mean() if len(b_) else None],
                                                       "nodiv": nd}


def section_winners(sets: dict, out: dict, P) -> None:
    """Pattern 17(a): share of 10R+ winners vs stop-outs with an active divergence."""
    P("\n=== H. Winners vs losers: share with a divergence active (<= 20 sessions) at entry ===")
    res = out.setdefault("winners", {})
    for name, T in sets.items():
        T = T.dropna(subset=["r"])
        win, lose = T["r"] >= 10, T["why_s50"] == "stop" if "why_s50" in T else T["r"] <= -0.9
        P(f"  -- {name}: 10R+ {int(win.sum())}, stop-outs {int(lose.sum())}")
        for side in ("bear", "bull"):
            for nm in INDS:
                m = T[f"age_{side}_piv5_{nm}"] <= 20
                a, b = m[win].mean() * 100, m[lose].mean() * 100
                P(f"    {side} piv5 {nm:5s}: 10R+ {a:5.1f}%  stop-outs {b:5.1f}%  all {m.mean()*100:5.1f}%")
                res[f"{name}|{side}|{nm}"] = {"winners": a, "stopouts": b, "all": m.mean() * 100}


def section_bull_entry(E: pd.DataFrame, BT: pd.DataFrame, out: dict, P) -> None:
    P("\n=== E. Bullish divergence as an entry: lower swing low (piv5), buy the first prior-day-high break within 5"
      " sessions (no new low first), stop = the pivot low or the prior-day low ===")
    P("  exits: e21a = first close under EMA21 after a close above it (main); s50a = same with SMA50; h20 = close"
      " 20 sessions later. Control = the same lower low where the indicator confirmed it.")
    res = out.setdefault("bull_entry", {})
    X = BT.merge(E[["eid", "date", "year", "dv", "up50", "pre", "rs", "rank_rs", "qqq200", "rs_nh10", "rs_e21",
                    "rs_s50", "rs_up20", "rs_up10", "rs_hh"] + [f"v_{n}" for n in INDS]], on="eid")
    X = X[X["dv"] >= aps.MIN_DOLLAR_VOL_M]
    for ex, stop in (("e21a", "piv"), ("e21a", "pdl"), ("s50a", "piv"), ("h20", "piv")):
        col = f"r_{stop}_{ex}"
        for sub, sm in (("liquid, any trend", np.ones(len(X), bool)), ("close > SMA50 (pullback)", X["up50"].to_numpy()),
                        ("RS rating >= 80", (X["rs"] >= 80).to_numpy())):
            if (ex, stop) != ("e21a", "piv") and sub != "liquid, any trend":
                continue
            Y = X[sm]
            P(f"\n  [{ex} exit, stop {stop}] {sub}: median stop {Y[f'stop_{stop}'].median():.2f} ATR")
            for nm in INDS:
                dv_ = (Y[f"v_{nm}"] > 0).to_numpy()
                ok = Y[f"v_{nm}"].notna().to_numpy()
                s1, e1 = ev_line(f"{nm} bullish divergence", Y[col][dv_], Y["year"][dv_], Y["date"][dv_])
                s0, e0 = ev_line(f"{nm} confirmed (control)", Y[col][~dv_ & ok], Y["year"][~dv_ & ok], Y["date"][~dv_ & ok])
                P(s1); P(s0)
                res[f"{ex}|{stop}|{sub}|{nm}"] = {"div": e1, "ctl": e0}
    P("\n  Does weak RS cancel a bullish divergence? (e21a exit, pivot stop, liquid) pen = R(div) - R(control)")
    X = X.assign(rs80=X["rs"] >= 80)
    for nm in INDS:
        dv_ = (X[f"v_{nm}"] > 0)
        ctl = X[f"v_{nm}"].notna() & ~dv_
        for cond in ("rs_s50", "rs_e21", "rs_up20", "rs_up10", "rs_nh10", "rs80", "rs_hh"):
            if nm == "rsl" and cond == "rs_hh":
                continue
            c = X[cond].astype(bool)
            cells = []
            for cc in (c, ~c):
                for d_ in (dv_, ctl):
                    z = X.loc[cc & d_, "r_piv_e21a"].dropna()
                    cells.append((len(z), z.mean()))
            if min(x[0] for x in cells) < 30:
                continue
            Y = pd.DataFrame({"r": X["r_piv_e21a"], "div": dv_, "cnd": c, "date": X["date"]})[dv_ | ctl]
            lo, _, hi = did_boot(Y, "r", "div", "cnd", n=500)
            pt, pf = cells[0][1] - cells[1][1], cells[2][1] - cells[3][1]
            P(f"    {nm:5s} {cond:8s} strong: div {cells[0][1]:+.3f}R/{cells[0][0]:6d} ctl {cells[1][1]:+.3f}R/{cells[1][0]:6d}"
              f" pen {pt:+.3f} | weak: div {cells[2][1]:+.3f}R/{cells[2][0]:6d} ctl {cells[3][1]:+.3f}R/{cells[3][0]:6d}"
              f" pen {pf:+.3f} | DiD {pt - pf:+.3f} ({lo:+.3f}..{hi:+.3f})")
            res[f"weakrs|{nm}|{cond}"] = {"cells": cells, "did": pt - pf, "ci90": [lo, hi]}


EV_KEEP = ("n", "mean", "median", "win", "avg_win", "avg_loss", "share_10r", "h1", "h2", "years_pos", "worst_year")


def slim(o):
    """Results JSON without the percentile detail (the report text has the rest)."""
    if isinstance(o, dict):
        if "n" in o and "mean" in o and "p10" in o:
            return {k: o[k] for k in EV_KEEP if k in o}
        return {k: slim(v) for k, v in o.items() if k not in ("by_year_out",)}
    if isinstance(o, (list, tuple)):
        return [slim(v) for v in o]
    if isinstance(o, float):
        return round(o, 5)
    return o


def report(inp: Path, momrank: Path, triage: Path, js: Path | None) -> None:
    out: dict = {}
    P = lambda *a: print(*a, flush=True)  # noqa: E731
    E = add_rs(pd.read_pickle(inp / "events.pkl"))
    P("events", len(E), E.groupby(["det", "side"]).size().to_dict())
    for side in ("bear", "bull"):
        section_events(E, side, out, P)
    section_harness(E, out, P)
    section_dose(E, out, P)
    for side in ("bear", "bull"):
        section_rs(E, side, out, P)
    BT = pd.read_pickle(inp / "bull_trades.pkl")
    section_bull_entry(E, BT, out, P)
    M = attach_div(pd.read_pickle(momrank), inp)
    Tr = attach_div(pd.read_pickle(triage), inp)
    sets = trade_sets(M, Tr)
    section_trades(sets, out, P)
    section_robust(sets, out, P)
    section_dose_trades(sets, out, P)
    section_strata(sets, out, P)
    section_neighbours(sets, out, P)
    section_trades_rs(sets, out, P)
    section_rs_at_d(sets, out, P)
    section_winners(sets, out, P)
    section_ledger(sets, out, P)
    if js:
        js.parent.mkdir(parents=True, exist_ok=True)
        js.write_text(json.dumps(slim(out), default=lambda o: o if not isinstance(o, (np.floating, np.integer, np.bool_))
                                 else o.item(), allow_nan=True))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--bars-cache", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--procs", type=int, default=4)
    r = sub.add_parser("report")
    r.add_argument("--in", dest="inp", type=Path, required=True)
    r.add_argument("--momrank", type=Path, required=True)
    r.add_argument("--triage", type=Path, required=True)
    r.add_argument("--json", type=Path)
    x = sub.add_parser("exits")
    x.add_argument("--bars-cache", type=Path, required=True)
    x.add_argument("--in", dest="inp", type=Path, required=True)
    x.add_argument("--momrank", type=Path, required=True)
    x.add_argument("--out-txt", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        build(a.bars_cache, a.out, a.procs)
    elif a.cmd == "exits":
        exits(a.bars_cache, a.inp, a.momrank, a.out_txt)
    else:
        report(a.inp, a.momrank, a.triage, a.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
