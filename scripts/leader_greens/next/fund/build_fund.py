"""Build point-in-time quarterly EPS features from the cached Yahoo earnings-calendar pages (fund/raw/*.csv).

Every definition here is OURS (IBD/O'Neil-inspired, not his rules):
- A quarter = one row with a reported EPS. Same-EPS rows within 25 days are duplicates (keep the first).
- YoY growth g = (EPS_q - EPS_{q-4}) / max(|EPS_{q-4}|, 0.01) * 100, clipped to [-500, 1000]; only if the q-4 report is
  300-430 days earlier (no gaps). Yahoo EPS is split-adjusted and rounded to cents, so tiny bases are noisy (we keep
  a scale-free version too: (EPS_q - EPS_{q-4}) / price).
- Availability: the first panel session strictly AFTER the report's local date (conservative for pre-market reports).
- Earnings reaction (fundamental-timed price features, kept in a separate set): close of the availability session vs
  the close before the report (report day's close for after-hours reports, the prior close for pre-market), plus the
  gap and volume of the first post-report session.

Output: fund/quarters.parquet (one row per ticker-quarter with features and avail_date).

Rerun:
    python3 -I scripts/leader_greens/next/fund/build_fund.py
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/build_fund.py ...`; data is
read from and written to $LG_ROOT/next/fund/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch files
under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order and
inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import glob, os
import numpy as np
import pandas as pd

FUND = f"{LG}/next/fund"
PANEL = f"{LG}/panel"


def parse(path):
    t = os.path.basename(path)[:-4]
    d = pd.read_csv(path)
    d.columns = ["ts", "est", "eps", "sur"]
    d = d[d.eps.notna()].copy()
    if d.empty:
        return None
    ts = pd.to_datetime(d.ts.str.slice(0, 19))
    d["rep_date"] = ts.dt.normalize()
    d["hour"] = ts.dt.hour
    d = d.sort_values("rep_date").reset_index(drop=True)
    keep, last = [], None
    for i, r in d.iterrows():
        if last is not None and (r.rep_date - last.rep_date).days < 25:
            if r.eps == last.eps:
                keep.append(False)
                continue  # duplicate listing
            keep[-1] = False  # restated within the same window: keep the later one
        keep.append(True)
        last = r
    d = d[np.array(keep)].reset_index(drop=True)
    d["ticker"] = t
    return d


def seq_features(d):
    e = d.eps.to_numpy(float)
    dt = d.rep_date.to_numpy()
    n = len(d)
    g = np.full(n, np.nan)
    e4 = np.full(n, np.nan)
    for i in range(4, n):
        gap = (dt[i] - dt[i - 4]) / np.timedelta64(1, "D")
        if 300 <= gap <= 430:
            e4[i] = e[i - 4]
            g[i] = np.clip((e[i] - e[i - 4]) / max(abs(e[i - 4]), 0.01) * 100, -500, 1000)
    d["e4"] = e4
    d["fd_eps_g0"] = g
    for k in (1, 2, 3):
        d[f"fd_eps_g{k}"] = pd.Series(g).shift(k).to_numpy()
    d["fd_acc1"] = d.fd_eps_g0 - d.fd_eps_g1
    d["fd_acc2"] = d.fd_eps_g1 - d.fd_eps_g2
    acc = (d.fd_acc1 > 0).astype(float).where(d.fd_acc1.notna())
    acc2 = (d.fd_acc2 > 0).astype(float).where(d.fd_acc2.notna())
    acc3 = ((d.fd_eps_g2 - d.fd_eps_g3) > 0).astype(float).where(d.fd_eps_g3.notna())
    d["fd_acc_n"] = np.where(acc == 1, 1 + np.where(acc2 == 1, 1 + (acc3 == 1), 0), 0).astype(float)
    d.loc[acc.isna(), "fd_acc_n"] = np.nan
    d["fd_g0_ge25"] = (d.fd_eps_g0 >= 25).astype(float).where(d.fd_eps_g0.notna())
    d["fd_g01_ge25"] = ((d.fd_eps_g0 >= 25) & (d.fd_eps_g1 >= 25)).astype(float).where(d.fd_eps_g1.notna())
    d["fd_turn"] = ((d.e4 <= 0) & (d.eps > 0)).astype(float).where(d.e4.notna())
    d["fd_loss"] = (d.eps <= 0).astype(float)
    ttm = d.eps.rolling(4).sum()
    ttm4 = ttm.shift(4)
    d["ttm"] = ttm
    d["fd_ttm_g"] = np.clip((ttm - ttm4) / np.maximum(ttm4.abs(), 0.04) * 100, -500, 1000).where(d.e4.notna())
    d["fd_sur0"] = d.sur.clip(-300, 300)
    d["fd_sur1"] = d.fd_sur0.shift(1)
    d["fd_sur_avg4"] = d.fd_sur0.rolling(4, min_periods=2).mean()
    beat = (d.sur > 0).to_numpy()
    bn = np.zeros(n)
    for i in range(n):
        bn[i] = (bn[i - 1] + 1) if (beat[i] and i > 0) else (1.0 if beat[i] else 0.0)
    d["fd_beat_n"] = np.minimum(bn, 12)
    d["fd_est_g"] = np.clip((d.est - d.e4) / np.maximum(d.e4.abs(), 0.01) * 100, -500, 1000)
    d["fd_nq"] = np.arange(1, n + 1, dtype=float)
    return d


def main():
    files = sorted(glob.glob(f"{FUND}/raw/*.csv"))
    C = pd.read_parquet(f"{PANEL}/c.parquet")
    O = pd.read_parquet(f"{PANEL}/o.parquet")
    V = pd.read_parquet(f"{PANEL}/v.parquet")
    idx = C.index
    qqq = C["QQQ"]
    v50 = V.rolling(50, min_periods=20).mean().shift(1)
    out = []
    for p in files:
        d = parse(p)
        if d is None:
            continue
        d = seq_features(d)
        t = d.ticker.iloc[0]
        # availability: first session strictly after the local report date
        pos = idx.searchsorted(d.rep_date.to_numpy().astype("datetime64[ms]"), side="right")
        pre = (d.rep_date < idx[0]).to_numpy()
        ok = (pos < len(idx)) & ~pre
        d["avail_date"] = pd.NaT
        d.loc[ok, "avail_date"] = idx[pos[ok]]
        d.loc[pre, "avail_date"] = d.loc[pre, "rep_date"] + pd.Timedelta(days=1)  # before the panel: no reaction
        if t in C.columns:
            c, o, v = C[t].to_numpy(), O[t].to_numpy(), V[t].to_numpy()
            vv = v50[t].to_numpy()
            q = qqq.to_numpy()
            # base close: report-day close for after-hours (hour >= 12), prior close for pre-market
            day_pos = idx.searchsorted(d.rep_date.to_numpy().astype("datetime64[ms]"), side="left")  # first session >= rep date
            # review fix (2026-12-24): an after-hours report dated on a non-session day (weekend, holiday) has no report-day
            # close; the first run used the next session as the base and the one after it as the reaction session, one
            # session late (its volume was read a session after the feature's avail_date). Now such a report is treated
            # like a pre-market one: base = the prior session's close, reaction = the first session on or after the date.
            on_session = np.isin(d.rep_date.dt.normalize().to_numpy().astype("datetime64[ns]"),
                                 idx.normalize().to_numpy().astype("datetime64[ns]"))
            ah = (d.hour.to_numpy() >= 12) & on_session
            base = np.where(ah, day_pos, day_pos - 1)
            first_post = np.where(ah, day_pos + 1, day_pos)
            react, rxs, gap, rv = (np.full(len(d), np.nan) for _ in range(4))
            for i in range(len(d)):
                b, a, f = base[i], pos[i], first_post[i]
                if pre[i] or b < 0 or a >= len(idx) or f >= len(idx) or not np.isfinite(c[b]) or c[b] <= 0:
                    continue
                react[i] = c[a] / c[b] - 1
                rxs[i] = react[i] - (q[a] / q[b] - 1)
                gap[i] = o[f] / c[b] - 1
                rv[i] = v[f] / vv[f] if np.isfinite(vv[f]) and vv[f] > 0 else np.nan
            d["fe_react"], d["fe_react_xs"], d["fe_gap"], d["fe_react_vol"] = react * 100, rxs * 100, gap * 100, rv
            d["fe_react_prev"] = d.fe_react.shift(1)
            d["fe_react_avg4"] = d.fe_react.rolling(4, min_periods=2).mean()
        out.append(d)
    Q = pd.concat(out, ignore_index=True)
    Q = Q[Q.avail_date.notna()]
    Q.to_parquet(f"{FUND}/quarters.parquet")
    print(len(files), "tickers", Q.ticker.nunique(), "with EPS rows;", len(Q), "quarters;",
          "with YoY:", Q.fd_eps_g0.notna().sum(), "; date range", Q.rep_date.min(), Q.rep_date.max())


if __name__ == "__main__":
    main()
