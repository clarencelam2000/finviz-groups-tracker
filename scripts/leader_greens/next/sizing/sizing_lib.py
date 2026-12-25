"""sizing_lib.py — account sim with per-trade risk decided at entry, plus the eval kit (leader-greens next/sizing, 2026-12-24).

The account rules are ../portfolio/sim_portfolio.py's, unchanged (all OURS except the owner's risk cap): $100k on
2018-01-02 to 2026-12-18, risk sized on the prior close's equity, 0.02 ATR slippage a side, position <= 25% of equity,
gross <= 100%, open-risk cap 5% (sum of open positions' initial risk), trims below 1% of equity in value or 0.05% in risk
skipped, one position per ticker, same-day signals ranked by the set's base order (greens then RS for the break sets,
Lab rk1 then RS for the Lab set), capacity checked against positions open at the start of the day, 50SMA exit.
OWNER: risk less than 0.5% of the account per trade, at most, never 1% -> every rule here sizes inside [floor, 0.5%]
with floor 0.2% (main) or 0.1% (variant); 0.5% is never exceeded.

A rule gives each signal a tier in [0, 1]: risk = lo + tier * (hi - lo). Static rules give a tier per signal from facts
known at the prior close (column `tier`); dynamic rules (own recent results, drawdown) compute it inside the loop from
the account's own closed trades and equity up to the prior close.
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/sizing/sizing_lib.py ...`; data
is read from and written to $LG_ROOT/next/sizing/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch
files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order
and inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
from __future__ import annotations
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]

import sys

sys.path.insert(0, str(CODE))
import numpy as np
import pandas as pd

import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT

SLIP = g.SLIP_ATR


class Ctx:
    """What the account knows at an entry on day d: its closed trades (in close order) and its equity history."""

    def __init__(self, dates):
        self.dates = dates
        self.week = pd.DatetimeIndex(dates).isocalendar()
        self.wk = (self.week.year.to_numpy() * 100 + self.week.week.to_numpy())
        self.cR, self.cxi, self.eq = [], [], []

    def last_closed(self, n):
        return np.array(self.cR[-n:]) if len(self.cR) >= n else None

    def week_wins(self, d):
        w = self.wk[d]
        out = []
        for r, x in zip(reversed(self.cR), reversed(self.cxi)):
            if self.wk[x] != w:
                break
            out.append(r)
        return out

    def consec_losses(self):
        n = 0
        for r in reversed(self.cR):
            if r > 0:
                break
            n += 1
        return n

    def dd_from(self, n=None):
        if not self.eq:
            return 0.0
        e = self.eq if n is None else self.eq[-n:]
        return self.eq[-1] / max(e) - 1


def run(T, C, dates, lo=0.002, hi=0.005, dyn=None, gross=1.0, heat=0.05, pos_cap=0.25, start="2018-01-02",
        tier_col="tier", size_w_col=None, trim_at_close=False):
    """T: trades with k, j, entry, stop, atr, xi, xpx, why, R, rank1, rank2, tier (static, 0..1). dyn(ctx, d, i, T) -> tier
    or None (None = use the static tier); i = the signal's row label in T. Returns curve, closed trades, counts, and the
    tier assigned to every signal considered.
    size_w_col (review check, 2026-12-24): a column holding an ENTRY-KNOWABLE stop width in ATR. When given, shares are
    sized on that planned width (risk x equity / (width x ATR + 2 x slippage)) and the open-risk cap counts the planned
    risk, while the trade still exits at its real stop (0.1 ATR under the fill day's full low), so its realised risk can
    exceed the planned one (`risk_true` in the closed trades). Default None = the study's sizing on the real stop.
    trim_at_close (with size_w_col): at the fill day's close, once its low (so the owner's stop) is known, sell the shares
    above `risk` of equity at that stop, at the close less slippage; never adds. Capacity for same-day signals still counts
    the shares bought at the fill. A rule a trader can follow on daily bars."""
    d0 = int(np.searchsorted(dates, np.datetime64(start)))
    T = T[T.k >= d0].sort_values(["k", "rank1", "rank2"], ascending=[True, False, False])
    idx = T.index.to_numpy()
    K = T.k.to_numpy()
    Jc = T.j.to_numpy().astype(int)
    EN, ST, AT = (T[c].to_numpy(float) for c in ("entry", "stop", "atr"))
    XI, XP, RR = T.xi.to_numpy().astype(int), T.xpx.to_numpy(float), T.R.to_numpy(float)
    OPEN = (T.why.to_numpy() == "open")
    TK = T.ticker.to_numpy()
    TI = T[tier_col].to_numpy(float)
    SW = T[size_w_col].to_numpy(float) if size_w_col else None
    starts = {}
    for n_, k in enumerate(K):
        starts.setdefault(int(k), []).append(n_)
    cash = 100000.0
    eq_prev = cash
    pos = {}
    exits = {}
    n = len(dates)
    ctx = Ctx(dates)
    curve, closed = [], []
    taken = skipped = dup = capbound = 0
    assigned = np.full(len(T), np.nan)
    for d in range(d0, n):
        rows = starts.get(d)
        if rows:
            cp = C[d - 1]
            gross_now = sum(p["sh"] * cp[j] for j, p in pos.items())
            heat_now = sum(p["risk_d"] for p in pos.values())
            for r_ in rows:
                tier = TI[r_]
                if dyn is not None:
                    t2 = dyn(ctx, d, idx[r_], T)
                    if t2 is not None:
                        tier = t2
                tier = min(1.0, max(0.0, tier)) if np.isfinite(tier) else 0.5
                risk = lo + tier * (hi - lo)
                assigned[r_] = tier
                j = Jc[r_]
                if j in pos:
                    dup += 1
                    continue
                a = AT[r_]
                buy = EN[r_] + SLIP * a
                rps = buy - (ST[r_] - SLIP * a)
                if not (rps > 0 and np.isfinite(rps)):
                    continue
                rps_true = rps
                if SW is not None:
                    rps = SW[r_] * a + 2 * SLIP * a  # planned $ risk a share at an entry-knowable stop
                sh = risk * eq_prev / rps
                cb = False
                if sh * buy > pos_cap * eq_prev:
                    sh, cb = pos_cap * eq_prev / buy, True
                room_v = gross * eq_prev - gross_now
                if sh * buy > room_v:
                    sh = max(0.0, room_v) / buy
                room_r = heat * eq_prev - heat_now
                r_new = sh * rps
                if r_new > room_r:
                    sh = sh * (max(0.0, room_r) / r_new if r_new > 0 else 0)
                    r_new = sh * rps
                if sh * buy < 0.01 * eq_prev or sh * rps < 0.0005 * eq_prev:
                    skipped += 1
                    continue
                taken += 1
                capbound += int(cb)
                cash -= sh * buy
                gross_add, pnl_trim = sh * buy, 0.0
                if trim_at_close and sh * rps_true > risk * eq_prev:
                    keep = risk * eq_prev / rps_true
                    px = C[d, j] - SLIP * a
                    cash += (sh - keep) * px
                    pnl_trim = (sh - keep) * (px - buy)
                    sh = keep
                xi = -1 if OPEN[r_] else int(XI[r_])
                pos[j] = dict(sh=sh, buy=buy, stop=ST[r_], risk_d=r_new, xi=xi, xpx=XP[r_], a=a, k=d, ticker=TK[r_],
                              risk_frac=r_new / eq_prev, asked=risk, idx=idx[r_], Rsig=RR[r_], eq_in=eq_prev,
                              risk_true=sh * rps_true / eq_prev, pnl_trim=pnl_trim)
                if xi >= 0:
                    exits.setdefault(xi, []).append(j)
                gross_now += gross_add
                heat_now += r_new
        for j in exits.pop(d, ()):
            p = pos.pop(j)
            sell = p["xpx"] - SLIP * p["a"]
            cash += p["sh"] * sell
            R = (sell - p["buy"]) / ((p["buy"] - p["stop"]) + SLIP * p["a"])
            closed.append((p["idx"], p["ticker"], p["k"], d, p["sh"] * (sell - p["buy"]) + p["pnl_trim"], R, p["risk_frac"], p["asked"],
                           p["eq_in"], False, p["risk_true"]))
            ctx.cR.append(R)
            ctx.cxi.append(d)
        cd = C[d]
        mv = sum(p["sh"] * cd[j] for j, p in pos.items())
        eq = cash + mv
        curve.append((eq, mv / eq, len(pos)))
        ctx.eq.append(eq)
        eq_prev = eq
    for j, p in pos.items():
        closed.append((p["idx"], p["ticker"], p["k"], n - 1, p["sh"] * (C[n - 1, j] - SLIP * p["a"] - p["buy"]) + p["pnl_trim"], p["Rsig"],
                       p["risk_frac"], p["asked"], p["eq_in"], True, p["risk_true"]))
    cv = pd.DataFrame(curve, columns=["equity", "exposure", "n_pos"], index=pd.DatetimeIndex(dates[d0:n], name="date"))
    tr = pd.DataFrame(closed, columns=["idx", "ticker", "k", "xi", "pnl", "R", "risk_frac", "asked", "eq_in", "open",
                                     "risk_true"])
    return cv, tr, dict(taken=taken, skipped=skipped, dup=dup, capbound=capbound), pd.Series(assigned, index=idx)


# ---------------------------------------------------------------- metrics
def curve_stats(e):
    e = e.dropna()
    if len(e) < 30:
        return {}
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    cagr = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1
    peak = e.cummax()
    dd = e / peak - 1
    r = e.pct_change().dropna()
    m = e.resample("ME").last()
    m = pd.concat([pd.Series([e.iloc[0]], index=[e.index[0] - pd.Timedelta(days=1)]), m]).pct_change().dropna()
    roll12 = (e / e.shift(252) - 1).min()
    # longest underwater, calendar days
    uw = dd < -1e-9
    longest = 0
    start = None
    for t, u in zip(e.index, uw):
        if u and start is None:
            start = t
        if not u and start is not None:
            longest = max(longest, (t - start).days)
            start = None
    if start is not None:
        longest = max(longest, (e.index[-1] - start).days)
    down = r[r < 0]
    return dict(CAGR=cagr, maxDD=dd.min(), MAR=cagr / -dd.min() if dd.min() < 0 else np.nan,
                sharpe=r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else np.nan,
                sortino=r.mean() / down.std() * np.sqrt(252) if len(down) > 1 else np.nan,
                worst_month=m.min(), pct_months_pos=(m > 0).mean(), worst_12m=roll12, longest_underwater_days=longest,
                final_equity=e.iloc[-1] / e.iloc[0] * 1e5)


def trade_stats(tr, sig, assigned, lo, hi):
    """Expectancy and tail handling. sig = the full signal table (for the tail-weight read)."""
    out = {}
    c = tr[tr.R.notna()]
    if len(c):
        out["n_trades"] = len(c)
        out["R_count_weighted"] = c.R.mean()
        out["R_risk_weighted"] = (c.R * c.risk_frac).sum() / c.risk_frac.sum()
        out["avg_risk_taken"] = c.risk_frac.mean()
        out["avg_risk_asked"] = c.asked.mean()
        pnl = tr.pnl.to_numpy()
        tot = pnl.sum()
        srt = np.sort(pnl)[::-1]
        out["top10_share"] = srt[:10].sum() / tot if tot else np.nan
        out["pnl_ex_top10"] = tot - srt[:10].sum()
        big = c[c.R >= 10]
        out["n_10R_taken"] = len(big)
        out["risk_on_10R_vs_avg"] = big.risk_frac.mean() / c.risk_frac.mean() if len(big) else np.nan
        out["pnl_share_10R"] = big.pnl.sum() / tot if tot else np.nan
    a = assigned.reindex(sig.index)
    rk = lo + a * (hi - lo)
    t = sig.R >= 10
    out["asked_on_10R_signals_vs_all"] = rk[t].mean() / rk.mean() if t.any() else np.nan
    out["asked_on_losers_vs_all"] = rk[sig.R <= 0].mean() / rk.mean()
    return out


def mc_ruin(tr, cv, n=1000, seed=0, months_block=6):
    """(1) trade-order bootstrap: each closed trade's return on the equity it was opened with (pnl / equity at entry),
    resampled with replacement in random order and compounded one after another (ignores overlap: ours, a stress read);
    (2) block bootstrap of monthly returns (6-month blocks) over the same number of months."""
    rng = np.random.default_rng(seed)
    x = (tr.pnl / tr.eq_in).to_numpy()
    x = x[np.isfinite(x)]
    out = {}
    if len(x) > 20:
        dds = np.empty(n)
        for i in range(n):
            s = rng.choice(x, size=len(x), replace=True)
            e = np.cumprod(1 + s)
            dds[i] = (e / np.maximum.accumulate(e) - 1).min()
        out.update(mc_trade_p_dd30=(dds <= -0.30).mean(), mc_trade_p_dd50=(dds <= -0.50).mean(), mc_trade_med_dd=np.median(dds))
    m = cv.equity.resample("ME").last().pct_change().dropna().to_numpy()
    if len(m) > 24:
        nb = int(np.ceil(len(m) / months_block))
        dds = np.empty(n)
        for i in range(n):
            st = rng.integers(0, len(m) - months_block + 1, size=nb)
            s = np.concatenate([m[a:a + months_block] for a in st])[:len(m)]
            e = np.cumprod(1 + s)
            dds[i] = min(0, (e / np.maximum.accumulate(e) - 1).min())
        out.update(mc_month_p_dd30=(dds <= -0.30).mean(), mc_month_p_dd50=(dds <= -0.50).mean(), mc_month_med_dd=np.median(dds))
    return out
