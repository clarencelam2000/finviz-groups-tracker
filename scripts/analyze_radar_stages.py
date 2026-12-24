"""analyze_radar_stages.py — theme-radar flags as "where to look", not entry triggers (research only).

THEME-RADAR-STAGES (owner, 2026-12-14). A group flag (fresh burst, burst day, 5+ volume surges,
slow trigger, Bonde 3+) says WHERE to look. The money is made by picking the right stock inside the
group and the right time to get on. So the study has three stages, scored on the same trade table:

1. Where to look: after a group is flagged on day t, what share of its members give a trade that
   reaches 3R / 5R with an entry in (t, t + WINDOW]? Compared per date with groups that carried no
   flag in the prior WINDOW sessions.
2. Which stock: among trades taken inside a flagged window, R distribution by stock features known
   the day before entry: distance to the 10 EMA / 21 EMA in ATR (bands include up to 1 ATR UNDER the
   average), ATR(3) / ATR(14) contraction, dollar-volume tier, rank in its group by 1-month return,
   distance below the 52-week high, sessions since the flag.
3. When to get on: setup type. pdh = break of the prior day's high (entry at the break or the open
   on a gap; stop the prior day's low; a same-day trade through the stop counts as stopped); and
   undercut & rally (low below the level, close back above, bought at the close, stop the day's low)
   of the prior day's low (uar_pdl), the 10 EMA, the 21 EMA and the 50 SMA (levels as of the prior
   close); next_close = buy the close of the session after the flag (the old test, as a baseline).

Exits (each trade is scored under every one): stop (at the open on a gap through it), first close
below the 10 EMA / 21 EMA / 50 SMA, or the close after MAX_HOLD sessions. R after SLIPPAGE_ATR per
side, uncapped. Every trigger is its own trade (adding lots: no cooldown, no de-duplication;
working agreement rule 6). Tight stops are kept (rule 7).

Outputs: for each row, expectancy, win %, the share of trades reaching 1/2/3/5/10/20R (R_LINES),
the share of total R from trades at BIG_R+ and how many dates those came from, and the same by
calendar year (each year tells a different story; a 10-year average alone hides that).

Survivorship: members are TODAY's Finviz industry lists (largest $1B+ names) for every past date.

Usage:
    python scripts/analyze_radar_stages.py --bars-cache DIR [--range 10y] [--json OUT] [--trades-out F.csv.gz]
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
from theme_radar import fetch_one, load_baskets, name_flags  # noqa: E402
from analyze_radar_tails import atr, ohlc_from_chart  # noqa: E402
from analyze_theme_radar import MIN_NAMES, QUIET, WARMUP  # noqa: E402

# ── Research constants (README § Theme radar; change and re-run) ───────────
WINDOW = 20                 # sessions after a flag in which an entry counts as "inside the flag"
MAX_HOLD = 120              # sessions; themes can run for months
EXITS = ("ema10", "ema21", "sma50")
SLIPPAGE_ATR = 0.02         # per side, in ATR (matches analyze_r_expectancy.SLIPPAGE_ATR)
MIN_DOLLAR_VOL_M = 15.0     # trade universe: 20-day average $ volume at least this ($M/day);
                            # 15 = the article's low end for wide-stop, 5%+ ADR names
DV_TIERS = (15, 50, 200, 500, 1000)           # $M/day tier edges (article: 15–50 / 50–200; owner: 500 / 1B)
FOLLOW_SESSIONS = 20        # follow-through: burst days in the group over the last N sessions
MA_BANDS = (-1.0, -0.5, 0.0, 0.5, 1.0, 2.0)    # (close - MA) / ATR band edges; under-MA included
CONTRACT_BANDS = (0.6, 0.8, 1.0)               # ATR(3) / ATR(14) edges
R_LINES = (1, 2, 3, 5, 10, 20)
BIG_R = 5.0                 # "where the total R comes from": share of R from trades at BIG_R+
OPP_R = (3.0, 5.0)          # stage 1: a member "gave" a 3R / 5R trade inside the window
SETUPS = ("pdh", "uar_pdl", "uar_ema10", "uar_ema21", "uar_sma50")
RANDOM_SEED = 11
FLAGS = ("fresh_burst", "burst_day", "surge5", "slow_trigger", "bonde3")


# ── Pure pieces ────────────────────────────────────────────────────────────
def next_below(c: np.ndarray, ma: np.ndarray) -> np.ndarray:
    """PURE. For each index k, the first index >= k where close < MA (len(c) if never)."""
    n = len(c)
    out = np.full(n + 1, n, dtype=np.int64)
    below = (c < ma) & ~np.isnan(ma)
    for k in range(n - 1, -1, -1):
        out[k] = k if below[k] else out[k + 1]
    return out[:n]


def exit_trade(j: int, entry: float, stop: float, o, l, c, nb: np.ndarray, max_hold=MAX_HOLD,
               check_entry_day=False) -> tuple[float, int]:
    """PURE. (exit price, exit index) for a long entered on bar j at `entry` with `stop`.

    Exit = the first of: a low at or under the stop (filled at the open if it gapped below, else
    at the stop), the first close below the trailing average (nb = next_below() for that average),
    or the close MAX_HOLD sessions later / the last bar. check_entry_day: the entry was intraday on
    bar j (pdh), so a low through the stop that same bar counts as stopped (a daily bar can't order
    the two; the worse case is taken). (nan, j) when there is no later bar.
    """
    n = len(c)
    if check_entry_day and l[j] <= stop:
        return stop, j
    end = min(n - 1, j + max_hold)
    if end <= j:
        return np.nan, j
    e = min(int(nb[j + 1]), end)
    hit = np.nonzero(l[j + 1:e + 1] <= stop)[0]
    if len(hit):
        k = j + 1 + int(hit[0])
        return (stop if np.isnan(o[k]) else min(o[k], stop)), k
    return c[e], e


def setup_triggers(o, h, l, c, e10, e21, s50) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """PURE. Per setup: (bar index, entry price, stop) arrays. Levels from the PRIOR bar."""
    out = {}
    ph, pl = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]
    with np.errstate(invalid="ignore"):
        m = (h > ph) & ~np.isnan(ph) & ~np.isnan(o)
        idx = np.nonzero(m)[0]
        out["pdh"] = (idx, np.maximum(o[idx], ph[idx]), pl[idx])
        for name, lev in (("uar_pdl", pl), ("uar_ema10", np.r_[np.nan, e10[:-1]]),
                          ("uar_ema21", np.r_[np.nan, e21[:-1]]), ("uar_sma50", np.r_[np.nan, s50[:-1]])):
            m = (l < lev) & (c > lev) & ~np.isnan(lev)
            idx = np.nonzero(m)[0]
            out[name] = (idx, c[idx], l[idx])
    return out


def r_stats(r: np.ndarray, dates: np.ndarray | None = None) -> dict:
    """PURE. R distribution: expectancy, win %, share at >= each R_LINES, share of total R that
    came from trades at BIG_R+ (of the gross positive R), and the dates those came from."""
    ok = ~np.isnan(r)
    r = r[ok]
    if dates is not None:
        dates = np.asarray(dates)[ok]
    if not len(r):
        return {"trades": 0}
    pos = r[r > 0].sum()
    big = r >= BIG_R
    out = {"trades": int(len(r)), "exp_r": round(float(r.mean()), 3),
           "win_pct": round(float((r > 0).mean() * 100), 1),
           "avg_win": round(float(r[r > 0].mean()), 2) if (r > 0).any() else None,
           "avg_loss": round(float(r[r <= 0].mean()), 2) if (r <= 0).any() else None}
    for x in R_LINES:
        out[f"ge{x}R"] = round(float((r >= x).mean() * 100), 2)
    out["big_share_of_gains"] = round(float(r[big].sum() / pos * 100), 1) if pos > 0 else None
    if dates is not None:
        out["big_dates"] = int(len(np.unique(dates[big]))) if big.any() else 0
    return out


def band_label(x: float, edges) -> str:
    if np.isnan(x):
        return "n/a"
    if x < edges[0]:
        return f"<{edges[0]:g}"
    for a, b in zip(edges[:-1], edges[1:]):
        if a <= x < b:
            return f"{a:g}..{b:g}"
    return f">={edges[-1]:g}"


# ── Build ──────────────────────────────────────────────────────────────────
def load_bars(cache: Path, syms: list[str], rng: str):
    bars = {}
    for s in syms:
        p = fetch_one(s, rng=rng, cache_dir=cache)
        b = ohlc_from_chart(p) if p else None
        if b is not None:
            bars[s] = b
    idx = sorted(set().union(*(b.index for b in bars.values())))
    return {k: pd.DataFrame({s: b[k] for s, b in bars.items()}).reindex(idx)
            for k in ("open", "high", "low", "close", "volume")}


def group_flags(flags, mem) -> dict[str, pd.DataFrame]:
    cnt = {k: pd.DataFrame({g: flags[k][c].sum(axis=1) for g, c in mem.items()})
           for k in ("burst", "surge", "lead", "lead_ok", "bonde")}
    bd = cnt["burst"] >= MIN_NAMES
    share = cnt["lead"] / cnt["lead_ok"].where(cnt["lead_ok"] >= 5) * 100
    above = share >= 50
    quiet = lambda x: x.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)  # noqa: E731
    return {"fresh_burst": bd & ~quiet(bd), "burst_day": bd, "surge5": cnt["surge"] >= 5,
            "slow_trigger": above & ~quiet(above), "bonde3": cnt["bonde"] >= MIN_NAMES}


def last_fire(F: pd.DataFrame) -> pd.DataFrame:
    """Index (position) of the most recent fire at or before each row; -1 if none."""
    pos = np.arange(len(F))[:, None]
    A = np.where(F.to_numpy(), pos, -1)
    return pd.DataFrame(np.maximum.accumulate(A, axis=0), index=F.index, columns=F.columns)


def rolling_line_fit(C: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """PURE. Signed R² of log close against time over the last n sessions: +1 = a straight rising
    line, -1 = a straight falling one, ~0 = no line. The "linear and orderly" read, as a number."""
    y = np.log(C.where(C > 0))
    t = pd.DataFrame(np.broadcast_to(np.arange(len(C), dtype=float)[:, None], C.shape).copy(),
                     index=C.index, columns=C.columns)
    mt, my = t.rolling(n, min_periods=n).mean(), y.rolling(n, min_periods=n).mean()
    cov = (t * y).rolling(n, min_periods=n).mean() - mt * my
    vt = (n * n - 1) / 12.0
    vy = (y * y).rolling(n, min_periods=n).mean() - my * my
    r2 = (cov * cov) / (vt * vy.where(vy > 1e-12))
    return r2.clip(upper=1.0) * np.sign(cov)


def panel_features(F, mem, gflags, spy_close: pd.Series | None):
    """Stock features (DataFrame per name, index date × symbol) and market features (Series per
    name), all as of each date's close. Trades read them at the session BEFORE entry."""
    C, H, L = F["close"], F["high"], F["low"]
    A = atr(H, L, C)
    tr = pd.concat([(H - L), (H - C.shift(1)).abs(), (L - C.shift(1)).abs()]).groupby(level=0).max().reindex(C.index)
    e10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
    e21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
    s10 = C.rolling(10, min_periods=10).mean()
    r21 = C / C.shift(21) - 1
    hi252 = C.rolling(252, min_periods=60).max()
    lo252 = C.rolling(252, min_periods=60).min()
    gap = pd.DataFrame(index=C.index, columns=C.columns, dtype=float)
    rank = gap.copy()
    gb20 = gap.copy()
    bd = gflags["burst_day"].astype(float).rolling(FOLLOW_SESSIONS, min_periods=1).sum()
    for g, ss in mem.items():
        rank[ss] = r21[ss].rank(axis=1, ascending=False)
        gap[ss] = (r21[ss].sub(r21[ss].median(axis=1), axis=0) * 100).to_numpy()
        gb20[ss] = np.repeat(bd[g].to_numpy()[:, None], len(ss), axis=1)
    stock = {
        "x10": (C - e10) / A, "x10s": (C - s10) / A, "x21": (C - e21) / A,
        "contract": tr.rolling(3, min_periods=3).mean() / A,
        "range5": (H.rolling(5, min_periods=5).max() - L.rolling(5, min_periods=5).min()) / A,
        "adr": ((H / L - 1) * 100).rolling(20, min_periods=20).mean(),
        "dv": (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6,
        "grank": rank, "rs20_gap": gap, "ret20": r21 * 100,
        "off_high": (C / hi252 - 1) * 100,
        "lin20": rolling_line_fit(C, 20),
        "er20": (C - C.shift(20)).abs() / C.diff().abs().rolling(20, min_periods=20).sum(),
        "worst5": ((C / C.shift(5) - 1) * 100).rolling(16, min_periods=16).min(),
        "gbursts20": gb20,
    }
    nh = (C >= hi252).sum(axis=1) - (C <= lo252).sum(axis=1)
    market = {"nhnl": nh.astype(float)}
    if spy_close is not None:
        spy = spy_close.reindex(C.index)
        market["spy_up"] = (spy > spy.rolling(50, min_periods=50).mean()).astype(float).where(spy.notna())
    return A, stock, market


def build_trades(F, mem_of, gflags, start_pos, mem=None, spy_close=None):
    C = F["close"]
    if mem is None:
        mem = {}
        for s, g in mem_of.items():
            mem.setdefault(g, []).append(s)
    A, stock, market = panel_features(F, mem, gflags, spy_close)
    e10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
    e21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
    s50 = C.rolling(50, min_periods=50).mean()
    last = {f: last_fire(g) for f, g in gflags.items()}
    mk = {k: v.to_numpy() for k, v in market.items()}
    cols = {k: [] for k in ["sym", "group", "j", "setup", "stop_atr", *stock, *mk,
                            *(f"since_{f}" for f in FLAGS), *(f"r_{x}" for x in EXITS)]}
    for s in C.columns:
        g = mem_of.get(s)
        if g is None:
            continue
        o, h, l, c = (F[k][s].to_numpy() for k in ("open", "high", "low", "close"))
        a = A[s].to_numpy()
        mas = {"ema10": e10[s].to_numpy(), "ema21": e21[s].to_numpy(), "sma50": s50[s].to_numpy()}
        nbs = {k: next_below(c, v) for k, v in mas.items()}
        trig = setup_triggers(o, h, l, c, mas["ema10"], mas["ema21"], mas["sma50"])
        dvs = stock["dv"][s].to_numpy()
        feat = {k: v[s].to_numpy() for k, v in stock.items()}
        lf = {f: last[f][g].to_numpy() for f in FLAGS}
        for setup, (idx, ent, stp) in trig.items():
            for j, en, st in zip(idx, ent, stp):
                p = j - 1
                if j < start_pos or p < 0 or np.isnan(a[p]) or a[p] <= 0 or not (dvs[p] >= MIN_DOLLAR_VOL_M):
                    continue
                slip = SLIPPAGE_ATR * a[p]
                risk = en + slip - st
                if not (risk > 0):
                    continue
                cols["sym"].append(s); cols["group"].append(g); cols["j"].append(j)  # noqa: E702
                cols["setup"].append(setup); cols["stop_atr"].append((en - st) / a[p])  # noqa: E702
                for k, v in feat.items():
                    cols[k].append(v[p])
                for k, v in mk.items():
                    cols[k].append(v[p])
                for f in FLAGS:
                    lp = lf[f][p]  # flag seen at the close of day lp; entries from lp + 1
                    cols[f"since_{f}"].append((j - lp) if lp >= 0 and 1 <= j - lp <= WINDOW else -1)
                for ex in EXITS:
                    px, _ = exit_trade(j, en, st, o, l, c, nbs[ex], check_entry_day=(setup == "pdh"))
                    cols[f"r_{ex}"].append((px - slip - (en + slip)) / risk if not np.isnan(px) else np.nan)
    T = pd.DataFrame(cols)
    for k in ("j", *(f"since_{f}" for f in FLAGS)):
        T[k] = T[k].astype(np.int32)
    for k in T.columns:
        if T[k].dtype == np.float64:
            T[k] = T[k].astype(np.float32)
    return T


def next_close_trades(F, mem, gflags, start_pos):
    """The old test as a baseline: every member bought at the close of t+1 after a flag, stop the
    low of that session, same exits."""
    C = F["close"]
    A = atr(F["high"], F["low"], C)
    e = {"ema10": C.ewm(span=10, adjust=False, min_periods=10).mean(),
         "ema21": C.ewm(span=21, adjust=False, min_periods=21).mean(),
         "sma50": C.rolling(50, min_periods=50).mean()}
    dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
    rows = []
    for f, G in gflags.items():
        for g, ss in mem.items():
            fires = np.nonzero(G[g].to_numpy())[0]
            for s in ss:
                o, l, c = (F[k][s].to_numpy() for k in ("open", "low", "close"))
                a = A[s].to_numpy()
                for t in fires:
                    j = t + 1
                    if j < start_pos or j >= len(c) or np.isnan(c[j]) or not (dv[s].iat[t] >= MIN_DOLLAR_VOL_M):
                        continue
                    slip = SLIPPAGE_ATR * a[t]
                    risk = c[j] + slip - l[j]
                    if not (risk > 0):
                        continue
                    rec = {"flag": f, "j": j}
                    for ex in EXITS:
                        px, _ = exit_trade(j, c[j], l[j], o, l, c, next_below(c, e[ex][s].to_numpy()))
                        rec[f"r_{ex}"] = (px - slip - (c[j] + slip)) / risk if not np.isnan(px) else np.nan
                    rows.append(rec)
    return pd.DataFrame(rows)


def stage1(T: pd.DataFrame, gflags, mem, dates_idx, start_pos) -> dict:
    """Share of a flagged group's members with a 3R / 5R trade (best of all setups, 21 EMA exit)
    entered within WINDOW sessions after the flag, minus the same share for unflagged groups on
    that date; per date, then averaged; overall and per year."""
    n = len(dates_idx)
    out = {}
    best = {}
    bj = T.groupby(["sym", "j"]).r_ema21.max().dropna()
    for s, g in bj.groupby(level=0):
        arr = np.full(n, -np.inf)
        arr[g.index.get_level_values(1).to_numpy()] = g.to_numpy()
        best[s] = arr
    fwd = {}
    for s, arr in best.items():
        # max over entries in (t, t + WINDOW]
        sh = np.r_[arr[1:], [-np.inf]]
        fwd[s] = pd.Series(sh).iloc[::-1].rolling(WINDOW, min_periods=1).max().iloc[::-1].to_numpy()
    any_flag = sum(G.astype(int) for G in gflags.values()) > 0
    recent_any = any_flag.rolling(WINDOW, min_periods=1).max().fillna(0).astype(bool)
    for thr in OPP_R:
        share = pd.DataFrame({g: np.nanmean(np.vstack([(fwd[s] >= thr).astype(float) for s in ss if s in fwd]), axis=0)
                              if any(s in fwd for s in ss) else np.full(n, np.nan)
                              for g, ss in mem.items()}, index=dates_idx)
        valid = share.iloc[start_pos:n - WINDOW]
        ctl = valid.where(~recent_any.reindex(valid.index)).mean(axis=1)
        for f, G in gflags.items():
            fl = valid.where(G.reindex(valid.index)).mean(axis=1)
            diff = (fl - ctl).dropna()
            res = out.setdefault(f, {})
            res[f"ge{thr:g}R"] = {"flagged_pct": round(float(fl.dropna().mean() * 100), 1),
                                  "unflagged_pct": round(float(ctl[diff.index].mean() * 100), 1),
                                  "diff_pp": round(float(diff.mean() * 100), 1), "dates": int(len(diff)),
                                  "by_year": {str(y): round(float(v * 100), 1)
                                              for y, v in diff.groupby(diff.index.year).mean().items()}}
    return out


def summarize(T: pd.DataFrame, NC: pd.DataFrame, dates_idx) -> dict:
    yr = np.array([d.year for d in dates_idx])
    T = T.assign(year=yr[T.j.to_numpy()])
    inflag = {f: T[f"since_{f}"] > 0 for f in FLAGS}
    unflag = ~np.logical_or.reduce([m.to_numpy() for m in inflag.values()])

    def block(df, ex="r_ema21", by_year=True):
        r = df[ex].to_numpy()
        res = r_stats(r, df.j.to_numpy())
        if by_year:
            res["by_year"] = {str(y): r_stats(g[ex].to_numpy(), g.j.to_numpy()) for y, g in df.groupby("year")}
        return res

    out = {"setups": {}, "stage2": {}, "stage3_since": {}, "exits": {}, "next_close": {}}
    # stage 3: setups inside a flag vs unflagged, 21 EMA exit
    for f in FLAGS:
        out["setups"][f] = {s: block(T[inflag[f] & (T.setup == s)]) for s in SETUPS}
    out["setups"]["unflagged"] = {s: block(T[unflag & (T.setup == s)]) for s in SETUPS}
    # exits, all setups pooled, per flag
    for f in list(FLAGS) + ["unflagged"]:
        m = inflag[f] if f != "unflagged" else unflag
        out["exits"][f] = {ex: block(T[m], f"r_{ex}", by_year=False) for ex in EXITS}
    # stage 2: features, inside fresh_burst and burst_day windows (and unflagged as the reference)
    feats = {
        "x10": lambda d: d.x10.map(lambda v: band_label(v, MA_BANDS)),
        "x21": lambda d: d.x21.map(lambda v: band_label(v, MA_BANDS)),
        "contract": lambda d: d.contract.map(lambda v: band_label(v, CONTRACT_BANDS)),
        "dv_tier": lambda d: d.dv.map(lambda v: band_label(v, DV_TIERS)),
        "group_rank": lambda d: d.grank.map(lambda v: "1" if v == 1 else "2-3" if v <= 3 else "4-10" if v <= 10 else ">10"),
        "off_high": lambda d: d.off_high.map(lambda v: band_label(v, (-30, -15, -5, 0))),
        "x10s": lambda d: d.x10s.map(lambda v: band_label(v, MA_BANDS)),
        "range5": lambda d: d.range5.map(lambda v: band_label(v, (1.5, 2.5, 3.5, 5))),
        "lin20": lambda d: d.lin20.map(lambda v: band_label(v, (0, 0.5, 0.7, 0.85))),
        "er20": lambda d: d.er20.map(lambda v: band_label(v, (0.1, 0.2, 0.35, 0.5))),
        "worst5": lambda d: d.worst5.map(lambda v: band_label(v, (-15, -8, -4, 0))),
        "rs20_gap": lambda d: d.rs20_gap.map(lambda v: band_label(v, (-5, 0, 5, 15))),
        "adr": lambda d: d.adr.map(lambda v: band_label(v, (2, 3, 5, 8))),
        "breadth": lambda d: d.nhnl.map(lambda v: "on" if v > 0 else "off" if v <= 0 else "n/a"),
    }
    for f in ("fresh_burst", "burst_day", "surge5", "unflagged"):
        sub = T[inflag[f]] if f != "unflagged" else T[unflag]
        out["stage2"][f] = {k: {lab: block(g, by_year=False) for lab, g in sub.groupby(fn(sub))}
                            for k, fn in feats.items()}
    for f in FLAGS:
        sub = T[inflag[f]]
        lab = sub[f"since_{f}"].map(lambda v: "1" if v == 1 else "2-5" if v <= 5 else "6-10" if v <= 10 else "11-20")
        out["stage3_since"][f] = {k: block(g, by_year=False) for k, g in sub.groupby(lab)}
    if len(NC):
        NC = NC.assign(year=yr[NC.j.to_numpy()])
        out["next_close"] = {f: block(g) for f, g in NC.groupby("flag")}
    return out


# ── Feature cuts (single and pairs), guarded against noise ─────────────────
CUT_QUANTILES = (0.2, 0.4, 0.6, 0.8)   # numeric thresholds: <= q20/q40, >= q60/q80 of the pool
CUT_FEATURES = ("x10", "x10s", "x21", "contract", "range5", "adr", "dv", "grank", "rs20_gap", "ret20",
                "off_high", "lin20", "er20", "worst5", "gbursts20", "stop_atr")
CUT_MIN_TRADES, CUT_MIN_DATES = 2000, 200   # smallest subset a rule may select to be ranked
CUT_MIN_YEAR_TRADES = 100   # a year counts in years_beat only with this many trades under the rule
NOISE_SHUFFLES = 10         # shuffled runs behind the noise line (R shuffled within each year)
NOISE_PCTILE = 95
CUT_TOP = 30


def cut_conditions(T: pd.DataFrame) -> list[tuple[str, str, np.ndarray]]:
    """(feature, label, mask) for every single condition. Quantile cuts are fixed from the pool
    before scoring; the explicit bands are the owner's (0–1 ATR above / up to 1 ATR under an MA)
    and the article's ($15–50M, $50–200M, breadth on, leader in group)."""
    out = []
    for f in CUT_FEATURES:
        x = T[f].to_numpy(dtype=float)
        qs = np.nanquantile(x, CUT_QUANTILES)
        for q, v in zip(CUT_QUANTILES, qs):
            v = float(f"{v:.3g}")
            out.append((f, f"{f}<={v:g}" if q < 0.5 else f"{f}>={v:g}", (x <= v) if q < 0.5 else (x >= v)))
    for f in ("x10", "x10s", "x21"):
        x = T[f].to_numpy(dtype=float)
        out.append((f, f"{f} in [-1,0)", (x >= -1) & (x < 0)))
        out.append((f, f"{f} in [0,1)", (x >= 0) & (x < 1)))
        out.append((f, f"{f} in [-1,1)", (x >= -1) & (x < 1)))
    dv = T["dv"].to_numpy(dtype=float)
    out += [("dv", "dv 15-50M", (dv >= 15) & (dv < 50)), ("dv", "dv 50-200M", (dv >= 50) & (dv < 200)),
            ("dv", "dv >=1B", dv >= 1000)]
    gr = T["grank"].to_numpy(dtype=float)
    out += [("grank", "group #1", gr == 1), ("grank", "group top 3", gr <= 3)]
    out.append(("nhnl", "breadth on (NH>NL)", T["nhnl"].to_numpy(dtype=float) > 0))
    if "spy_up" in T:
        out.append(("spy_up", "SPY > 50SMA", T["spy_up"].to_numpy(dtype=float) == 1))
    for st in SETUPS:
        out.append(("setup", f"setup {st}", (T["setup"] == st).to_numpy()))
    out.append(("setup", "setup any U&R", (T["setup"] != "pdh").to_numpy()))
    sb = T["since_burst_day"].to_numpy()
    out.append(("since", "1-5 after burst day", (sb >= 1) & (sb <= 5)))
    out.append(("gb", "follow-through (3+ burst days in 20)", T["gbursts20"].to_numpy(dtype=float) >= 3))
    return out


class _Scorer:
    """Fast per-rule scoring over one pool. All per-trade arrays are fixed; a rule is a mask."""

    def __init__(self, T: pd.DataFrame, years: np.ndarray, r: np.ndarray):
        self.r = np.nan_to_num(r.astype(float), nan=0.0)
        self.ok = ~np.isnan(r)
        self.jc = T["j"].to_numpy()
        med = np.median(self.jc)
        self.h = (self.jc > med).astype(np.int64)
        yrs, self.yc = np.unique(years, return_inverse=True)
        self.years = yrs
        self.nd = int(self.jc.max()) + 1
        self.set_r(self.r)

    def set_r(self, r):
        self.r = r
        self.ge5 = (r >= 5).astype(float) * self.ok
        self.ge10 = (r >= 10).astype(float) * self.ok
        okf = self.ok.astype(float)
        self.pool_h = np.bincount(self.h, okf * r, 2) / np.maximum(np.bincount(self.h, okf, 2), 1)
        self.pool_h10 = np.bincount(self.h, self.ge10, 2) / np.maximum(np.bincount(self.h, okf, 2), 1)
        ny = len(self.years)
        self.pool_y = np.bincount(self.yc, okf * r, ny) / np.maximum(np.bincount(self.yc, okf, ny), 1)

    def score(self, m: np.ndarray, full=True) -> dict | None:
        m = m & self.ok
        n = int(m.sum())
        if n < CUT_MIN_TRADES:
            return None
        dates = int(np.count_nonzero(np.bincount(self.jc[m], minlength=self.nd)))
        if dates < CUT_MIN_DATES:
            return None
        h, r = self.h[m], self.r[m]
        cnt = np.bincount(h, minlength=2)
        if cnt.min() == 0:
            return None
        eh = np.bincount(h, r, 2) / cnt
        t10 = np.bincount(h, self.ge10[m], 2) / cnt
        lift = t10 / np.maximum(self.pool_h10, 1e-9)
        out = {"n": n, "dates": dates, "floor": round(float(eh.min()), 3),
               "tail_lift_floor": round(float(lift.min()), 2)}
        if not full:
            return out
        ny = len(self.years)
        yc = self.yc[m]
        yn = np.bincount(yc, minlength=ny)
        ye = np.bincount(yc, r, ny) / np.maximum(yn, 1)
        ok = yn >= CUT_MIN_YEAR_TRADES
        out.update({"exp": round(float(r.mean()), 3), "exp_halves": [round(float(x), 3) for x in eh],
                    "ge5": round(float(self.ge5[m].mean() * 100), 2),
                    "ge10": round(float(self.ge10[m].mean() * 100), 2),
                    "tail_dates": int(np.count_nonzero(np.bincount(self.jc[m][r >= 10], minlength=self.nd))),
                    "years_beat": f"{int((ye > self.pool_y)[ok].sum())}/{int(ok.sum())}",
                    "by_year": {str(y): round(float(e), 2) for y, e, k in zip(self.years, ye, ok) if k}})
        return out


def search_cuts(T: pd.DataFrame, years: np.ndarray, rcol="r_ema21", noise_runs=NOISE_SHUFFLES, seed=RANDOM_SEED,
                pairs=True, conds_fn=cut_conditions):
    """Score every single condition and every pair (different features) on `rcol`. Ranked by the
    WORSE chronological half (expectancy `floor`, and 10R+ rate lift `tail_lift_floor`), so a rule
    must hold in both halves; the noise lines are the NOISE_PCTILE best floors reached when R is
    shuffled against the features within each year."""
    keep = T[rcol].notna().to_numpy()
    T, years = T[keep].reset_index(drop=True), years[keep]
    conds = conds_fn(T)
    r = T[rcol].to_numpy(dtype=float)
    sc = _Scorer(T, years, r)
    pool = sc.score(np.ones(len(T), bool))
    singles = {}
    for f, lab, m in conds:
        res = sc.score(m)
        if res:
            singles[lab] = res
    if not pairs:
        return {"rcol": rcol, "pool": pool, "singles": dict(sorted(singles.items(), key=lambda x: -x[1]["floor"]))}
    pairs_idx = [(i, k) for i in range(len(conds)) for k in range(i + 1, len(conds)) if conds[i][0] != conds[k][0]]

    def best(full_scores=False):
        bf, bt, rows = -np.inf, -np.inf, []
        for i, k in pairs_idx:
            res = sc.score(conds[i][2] & conds[k][2], full=full_scores)
            if res is None:
                continue
            bf, bt = max(bf, res["floor"]), max(bt, res["tail_lift_floor"])
            if full_scores:
                rows.append((f"{conds[i][1]} & {conds[k][1]}", res))
        return bf, bt, rows

    _, _, rows = best(full_scores=True)
    rng = np.random.default_rng(seed)
    nf, nt = [], []
    for _ in range(noise_runs):
        rs = r.copy()
        for y in np.unique(years):
            ix = np.nonzero(years == y)[0]
            rs[ix] = rs[rng.permutation(ix)]
        sc.set_r(rs)
        bf, bt, _ = best()
        nf.append(bf)
        nt.append(bt)
    noise = {"floor": round(float(np.percentile(nf, NOISE_PCTILE)), 3) if nf else None,
             "tail_lift_floor": round(float(np.percentile(nt, NOISE_PCTILE)), 2) if nt else None}
    by_floor = sorted(rows, key=lambda x: -x[1]["floor"])[:CUT_TOP]
    by_tail = sorted(rows, key=lambda x: -x[1]["tail_lift_floor"])[:CUT_TOP]
    return {"rcol": rcol, "pool": pool, "noise_line": noise, "pairs_scored": len(rows),
            "singles": dict(sorted(singles.items(), key=lambda x: -x[1]["floor"])),
            "pairs_by_floor": dict(by_floor), "pairs_by_tail": dict(by_tail)}


def follow_through(T: pd.DataFrame, years: np.ndarray, rcol="r_ema21") -> dict:
    """Probe, then add: entries 6–20 sessions after a fresh burst, by how many burst days the group
    had in the last FOLLOW_SESSIONS (1 = the wave day only, no follow-through)."""
    sf = T["since_fresh_burst"].to_numpy()
    m = (sf >= 6) & (sf <= WINDOW)
    gb = T["gbursts20"].to_numpy(dtype=float)
    r = T[rcol].to_numpy(dtype=float)
    out = {}
    for lab, mm in (("1", gb <= 1), ("2-3", (gb >= 2) & (gb <= 3)), ("4-7", (gb >= 4) & (gb <= 7)), ("8+", gb >= 8)):
        sel = m & mm
        res = r_stats(r[sel], T["j"].to_numpy()[sel])
        res["by_year"] = {str(y): round(float(np.nanmean(r[sel & (years == y)])), 2)
                          for y in np.unique(years) if (sel & (years == y)).sum() >= CUT_MIN_YEAR_TRADES}
        out[lab] = res
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--range", default="10y")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--trades-out", type=Path, help="save the trade table (pickle) for reruns")
    ap.add_argument("--trades-in", type=Path, help="reuse a saved trade table; skips stage 1 and next-close")
    ap.add_argument("--noise-runs", type=int, default=NOISE_SHUFFLES)
    args = ap.parse_args(argv)

    ind = load_baskets()["industry"]
    syms = sorted({yahoo_symbol(t) for v in ind.values() for t in v})
    F = load_bars(args.bars_cache, syms, args.range)
    C = F["close"]
    out = {"span": [str(C.index[WARMUP].date()), str(C.index[-1].date())]}
    if args.trades_in:
        T = pd.read_pickle(args.trades_in)
    else:
        mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in ind.items()}
        mem = {g: c for g, c in mem.items() if len(c) >= MIN_NAMES}
        mem_of = {s: g for g, ss in mem.items() for s in ss}
        spy = ohlc_from_chart(fetch_one("SPY", rng=args.range, cache_dir=args.bars_cache) or {})
        gflags = group_flags(name_flags(C, F["volume"]), mem)
        T = build_trades(F, mem_of, gflags, WARMUP, mem=mem, spy_close=None if spy is None else spy["close"])
        print(f"trades {len(T):,} over {out['span'][0]} → {out['span'][1]}", flush=True)
        if args.trades_out:
            T.assign(year=np.array([d.year for d in C.index])[T["j"].to_numpy()]).to_pickle(args.trades_out)
        NC = next_close_trades(F, mem, gflags, WARMUP)
        out["stage1"] = stage1(T, gflags, mem, C.index, WARMUP)
        out.update(summarize(T, NC, C.index))
    out["trades"] = int(len(T))
    years = np.array([d.year for d in C.index])[T["j"].to_numpy()]
    inb = (T["since_burst_day"] > 0).to_numpy()
    out["follow_through"] = follow_through(T, years)
    out["cuts_all_singles"] = search_cuts(T, years, pairs=False)
    print("cuts: burst-day windows, pairs", flush=True)
    out["cuts_burst_day"] = search_cuts(T[inb].reset_index(drop=True), years[inb], noise_runs=args.noise_runs)
    txt = json.dumps(out, indent=1, default=str)
    if args.json:
        args.json.write_text(txt)
    print(txt[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
