"""eval_harness.py — the standard evaluation metrics for any setup, list or feature study.

Methodology: knowledge/eval-metrics-harness.md (owner ask 2026-12-20: "the eval metrics harness metrics and
info must be added into and committed and saved into our codebase so we apply and use these in future").
The metric list came from a handoff the owner shared ("Trading Strategy Evaluation Metrics Harness &
Research Rules"); the definitions below are ours where it left a choice open, and each says which.

Pure numpy / pandas, no I/O. Five pillars, plus the feature-testing tools:
  1. distribution(r)                 return distribution & payoff asymmetry
  2. excursions(...)                 MFE / MAE in % and ATR, E-ratio by day, time to MFE / MAE
  3. barrier_races(...), squat(...)  first-passage ATR races, failure rate right after entry
  4. relative(...), risk_ratios(r), ulcer(equity)   market-relative and risk-adjusted
  5. operations(...)                 signal count, zero-signal days, concentration, turnover, overlap
  quintile_table / double_sort / rank_ic / newey_west_t   feature tests

Windows: `fwd_window(X, rows, cols, k)` gathers bars t+1..t+k for each event (NaN past the data's end).
Event arrays are (row, col) positions into date × symbol panels, read at the close of row t.
Conventions where the handoff left a choice open:
- A bar that touches both barriers counts as the stop first (we can't see the order inside a daily bar).
- MFE / MAE are measured from the entry price over bars t+1..t+k (the entry bar's own range is not
  counted: the fill is at its close). MAE is reported as a negative number.
- E-ratio(k) = mean(MFE_k / ATR) / mean(|MAE_k| / ATR), events with a full k-bar window only.
- Trade-level Sharpe / Sortino are per trade (mean / std), not annualised: trades overlap and have
  different lengths, so an annual figure would be made up.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

PCTS = (10, 25, 50, 75, 90, 95)
E_RATIO_DAYS = (1, 3, 5, 10, 20)
HALF_SPLIT_YEAR = 2022   # the repo's halves: 2017–21 / 2022–26
RACES = ((1.0, 1.0), (2.0, 1.0), (3.0, 1.0), (2.0, 1.5), (3.0, 1.5))   # (up ATR, down ATR)


# ── pillar 1 ─────────────────────────────────────────────────────────────
def distribution(r, years=None, dates=None, tail_r=(5, 10), half_split: int = HALF_SPLIT_YEAR, min_half: int = 30) -> dict:
    """Pillar 1 for per-trade results `r` (R or returns). This is the repo's EV notes (owner-question pattern
    18, `knowledge/picks-sources/evlib.ev()`) plus the harness's percentiles: new studies use this one; the
    older ev() copies stay as they are.

    Always: n, mean (= expectancy), median, p10..p95, max, min, win share, average win and loss, payoff,
    profit factor, tail ratio.
    tail_r (R thresholds, default 5 and 10): share of trades at or above each (`share_5r`, `share_10r`) and the
    share of the winners' R that came from trades at or above the lowest one (`big_share`, evlib's "big").
    Pass tail_r=() for % returns.
    years: per-trade year → halves (`h1` ≤ half_split − 1, `h2` from half_split; NaN under min_half trades,
    as evlib; the gap-zones copy used 20, pass min_half=20 to match it), `years_pos` ("k/n" years with a
    positive mean), `worst_year` (lowest yearly mean) and `by_year` (each year's mean).
    Not covered: evlib's per-trade weights (`w=`), used by its weighted EV runs; keep evlib for those.
    dates: entry order for `streak` (longest run of trades ≤ 0); without it, the order given."""
    r = np.asarray(r, float)
    ok = np.isfinite(r)
    y = None if years is None else np.asarray(years)[ok]
    dt = None if dates is None else np.asarray(dates)[ok]
    r = r[ok]
    n = len(r)
    if n == 0:
        return {"n": 0}
    w, lo = r[r > 0], r[r <= 0]
    p = np.percentile(r, PCTS)
    gw, gl = w.sum(), -lo.sum()
    avg_w = float(w.mean()) if len(w) else 0.0
    avg_l = float(lo.mean()) if len(lo) else 0.0
    win = len(w) / n
    p10 = p[0]
    out = {
        "n": n, "mean": float(r.mean()), "median": float(np.median(r)),
        **{f"p{k}": float(v) for k, v in zip(PCTS, p)},
        "max": float(r.max()), "min": float(r.min()),
        "win": win, "avg_win": avg_w, "avg_loss": avg_l,
        "payoff": avg_w / abs(avg_l) if avg_l < 0 else math.inf,
        "profit_factor": gw / gl if gl > 0 else math.inf,
        "expectancy": win * avg_w - (1 - win) * abs(avg_l),
        "tail_ratio": float(p[4] / abs(p10)) if p10 < 0 else math.inf,
    }
    if tail_r:
        for t in tail_r:
            out[f"share_{t:g}r"] = float((r >= t).mean())
        lo_t = min(tail_r)
        out["big_share"] = float(r[r >= lo_t].sum() / gw) if gw > 0 else math.nan
    if y is not None:
        h1 = y < half_split
        half = lambda m: float(r[m].mean()) if m.sum() >= min_half else math.nan  # noqa: E731
        ys = pd.Series(r).groupby(y).mean()
        out.update({"h1": half(h1), "h2": half(~h1), "years_pos": f"{int((ys > 0).sum())}/{len(ys)}",
                    "by_year": {(k.item() if hasattr(k, "item") else k): float(v) for k, v in ys.items()},
                    "worst_year": float(ys.min()), "worst_year_at": ys.idxmin().item() if hasattr(ys.idxmin(), "item") else ys.idxmin()})
    order = np.argsort(dt, kind="stable") if dt is not None else np.arange(n)
    run = best = 0
    for x in r[order]:
        run = run + 1 if x <= 0 else 0
        best = max(best, run)
    out["streak"] = int(best)
    return out


# ── windows ──────────────────────────────────────────────────────────────
def fwd_window(X: np.ndarray, rows: np.ndarray, cols: np.ndarray, k: int) -> np.ndarray:
    """X[t+1..t+k, col] for each event, shape (n, k); NaN where t+i runs past the end."""
    rows = np.asarray(rows, int)
    cols = np.asarray(cols, int)
    idx = rows[:, None] + np.arange(1, k + 1)[None, :]
    ok = idx < X.shape[0]
    out = np.full(idx.shape, np.nan)
    out[ok] = X[np.where(ok, idx, 0), np.broadcast_to(cols[:, None], idx.shape)][ok]
    return out


# ── pillar 2 ─────────────────────────────────────────────────────────────
def excursions(Hw: np.ndarray, Lw: np.ndarray, entry, atr, days=E_RATIO_DAYS) -> dict:
    """Hw / Lw: forward highs and lows (n, K) from fwd_window; entry, atr: (n,).
    Returns per-day MFE / MAE (% and ATR, means and medians), E-ratio by day, time to MFE / MAE over K."""
    entry = np.asarray(entry, float)[:, None]
    atr = np.asarray(atr, float)[:, None]
    K = Hw.shape[1]
    up = np.fmax.accumulate(np.where(np.isnan(Hw), -np.inf, Hw), axis=1) - entry
    dn = np.fmin.accumulate(np.where(np.isnan(Lw), np.inf, Lw), axis=1) - entry
    full = ~np.isnan(Hw) & ~np.isnan(Lw)
    out: dict = {"by_day": {}}
    for d in days:
        if d > K:
            continue
        m = full[:, :d].all(axis=1) & (atr[:, 0] > 0)
        if not m.any():
            continue
        mfe, mae = np.maximum(up[m, d - 1], 0), np.minimum(dn[m, d - 1], 0)
        a, e = atr[m, 0], entry[m, 0]
        mfe_a, mae_a = mfe / a, mae / a
        den = np.mean(np.abs(mae_a))
        out["by_day"][d] = {
            "n": int(m.sum()), "mfe_atr": float(mfe_a.mean()), "mae_atr": float(mae_a.mean()),
            "mfe_pct": float((mfe / e).mean() * 100), "mae_pct": float((mae / e).mean() * 100),
            "mfe_atr_med": float(np.median(mfe_a)), "mae_atr_med": float(np.median(mae_a)),
            "e_ratio": float(mfe_a.mean() / den) if den > 0 else math.inf,
        }
    m = full.all(axis=1)
    if m.any():
        t_mfe = np.argmax(Hw[m], axis=1) + 1
        t_mae = np.argmin(Lw[m], axis=1) + 1
        out["time_to_mfe"] = {"median": float(np.median(t_mfe)), "mean": float(t_mfe.mean())}
        out["time_to_mae"] = {"median": float(np.median(t_mae)), "mean": float(t_mae.mean())}
        out["window"] = K
    return out


# ── pillar 3 ─────────────────────────────────────────────────────────────
def barrier_race(Hw: np.ndarray, Lw: np.ndarray, entry, atr, up: float, down: float) -> np.ndarray:
    """+1 if the high reaches entry + up·ATR before the low reaches entry − down·ATR, −1 for the reverse,
    0 for neither inside the window (timeout). Both on one bar: −1 (stop first)."""
    entry = np.asarray(entry, float)[:, None]
    atr = np.asarray(atr, float)[:, None]
    hit_u = np.nan_to_num(Hw, nan=-np.inf) >= entry + up * atr
    hit_d = np.nan_to_num(Lw, nan=np.inf) <= entry - down * atr
    K = Hw.shape[1]
    first_u = np.where(hit_u.any(axis=1), hit_u.argmax(axis=1), K)
    first_d = np.where(hit_d.any(axis=1), hit_d.argmax(axis=1), K)
    res = np.zeros(len(entry), int)
    res[first_u < first_d] = 1
    res[(first_d <= first_u) & (first_d < K)] = -1
    return res


def barrier_races(Hw, Lw, entry, atr, races=RACES) -> dict:
    """Hit / stop / timeout shares and the bracket's R (win = up/down R, loss = −1R, timeout = 0R).
    Events whose window runs past the end of the data, or with no ATR, are left out (a cut-off window
    would count as a timeout)."""
    entry, atr = np.asarray(entry, float), np.asarray(atr, float)
    ok = ~np.isnan(Hw).any(axis=1) & ~np.isnan(Lw).any(axis=1) & np.isfinite(atr) & (atr > 0)
    Hw, Lw, entry, atr = Hw[ok], Lw[ok], entry[ok], atr[ok]
    out = {}
    for u, d in races:
        r = barrier_race(Hw, Lw, entry, atr, u, d)
        n = len(r)
        out[f"+{u:g}/-{d:g}"] = {"n": n, "hit": float((r == 1).mean()) if n else math.nan,
                                 "stop": float((r == -1).mean()) if n else math.nan,
                                 "timeout": float((r == 0).mean()) if n else math.nan,
                                 "bracket_r_timeout_0": float(((r == 1) * (u / d) - (r == -1)).mean()) if n else math.nan}
    return out


def squat(Cw: np.ndarray, entry_low, entry, days=(3, 5)) -> dict:
    """Failure right after entry: share closing below the entry bar's low within `days` sessions, and
    the share green on day +1 (close above the entry price)."""
    entry_low = np.asarray(entry_low, float)[:, None]
    out = {}
    for d in days:
        w = Cw[:, :d]
        m = ~np.isnan(w).any(axis=1)
        out[f"below_low_{d}d"] = float((w[m] < entry_low[m]).any(axis=1).mean()) if m.any() else math.nan
    m = ~np.isnan(Cw[:, 0])
    out["green_d1"] = float((Cw[m, 0] > np.asarray(entry, float)[m]).mean()) if m.any() else math.nan
    return out


# ── pillar 4 ─────────────────────────────────────────────────────────────
def relative(ret, bench_ret, beta=None, atr_pct=None) -> dict:
    """Excess over a benchmark over the same holding period, beta-adjusted alpha, vol-adjusted return."""
    ret = np.asarray(ret, float)
    b = np.asarray(bench_ret, float)
    m = np.isfinite(ret) & np.isfinite(b)
    out = {"excess": distribution(ret[m] - b[m])}
    if beta is not None:
        be = np.asarray(beta, float)
        mm = m & np.isfinite(be)
        out["alpha_beta_adj"] = distribution(ret[mm] - be[mm] * b[mm])
    if atr_pct is not None:
        ap = np.asarray(atr_pct, float)
        mm = m & np.isfinite(ap) & (ap > 0)
        out["vol_adj"] = distribution(ret[mm] / ap[mm])
    return out


def risk_ratios(r) -> dict:
    """Per-trade Sharpe (mean/std) and Sortino (mean / downside deviation, target 0)."""
    r = np.asarray(r, float)
    r = r[np.isfinite(r)]
    if len(r) < 2:
        return {"sharpe": math.nan, "sortino": math.nan}
    dd = np.sqrt(np.mean(np.minimum(r, 0) ** 2))
    return {"sharpe": float(r.mean() / r.std(ddof=1)) if r.std(ddof=1) > 0 else math.nan,
            "sortino": float(r.mean() / dd) if dd > 0 else math.inf}


def ulcer(equity, kind: str = "r") -> dict:
    """Max drawdown and Ulcer index (root mean square of the drawdown) of an equity curve.
    kind "r": a running sum of R, drawdown in R below the peak (the curve starts from 0).
    kind "price": a value curve (> 0), drawdown in % of the peak."""
    e = np.asarray(equity, float)
    if len(e) == 0:
        return {"max_dd": math.nan, "ulcer": math.nan, "longest_underwater": 0}
    if kind == "r":
        e = np.concatenate([[0.0], e])
        peak = np.maximum.accumulate(e)
        dd = e - peak
    else:
        peak = np.maximum.accumulate(e)
        dd = (e / peak - 1) * 100
    under = dd < 0
    run = best = 0
    for u in under:
        run = run + 1 if u else 0
        best = max(best, run)
    return {"max_dd": float(dd.min()), "ulcer": float(np.sqrt(np.mean(dd ** 2))), "longest_underwater": int(best)}


# ── pillar 5 ─────────────────────────────────────────────────────────────
def operations(sig: pd.DataFrame, group_of: dict | None = None, hold: int | None = None) -> dict:
    """sig: date × symbol booleans (a name is signalled that day). Signals per day, zero-signal days,
    the largest one-group share of a day's names (days with 3+ names), daily turnover of the list
    (names new since yesterday ÷ today's count) and, with `hold`, the average number of names held at
    once if each signal is held `hold` sessions."""
    s = sig.fillna(False).astype(bool)
    cnt = s.sum(axis=1)
    out = {"days": int(len(cnt)), "per_day_mean": float(cnt.mean()), "per_day_median": float(cnt.median()),
           "zero_days": float((cnt == 0).mean())}
    prev = s.shift(1, fill_value=False)
    new = (s & ~prev).sum(axis=1)
    m = cnt > 0
    out["turnover"] = float((new[m] / cnt[m]).iloc[1:].mean()) if m.sum() > 1 else math.nan
    if group_of:
        g = pd.Series({c: group_of.get(c) for c in s.columns})
        shares = []
        for _, row in s[cnt >= 3].iterrows():
            gs = g[row.to_numpy()].dropna()
            if len(gs):
                shares.append(gs.value_counts().iloc[0] / row.sum())
        out["max_group_share_mean"] = float(np.mean(shares)) if shares else math.nan
        out["max_group_share_max"] = float(np.max(shares)) if shares else math.nan
    if hold:
        held = s.rolling(hold, min_periods=1).sum().clip(upper=1).sum(axis=1)
        out["concurrent_mean"] = float(held.mean())
    return out


# ── feature tests ────────────────────────────────────────────────────────
def newey_west_t(x, lag: int) -> float:
    """t-statistic of the mean of series x with Newey–West (Bartlett) standard errors, `lag` lags.
    Use lag ≥ H − 1 for overlapping H-day returns."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 3:
        return math.nan
    e = x - x.mean()
    s = e @ e / n
    for k in range(1, min(lag, n - 1) + 1):
        s += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return float(x.mean() / math.sqrt(s / n)) if s > 0 else math.nan


def rank_ic(df: pd.DataFrame, feature: str, target: str, date: str = "date", min_n: int = 10) -> pd.Series:
    """Daily Spearman rank correlation between a feature and a forward return across that day's cohort."""
    def one(g):
        g = g[[feature, target]].dropna()
        if len(g) < min_n:
            return np.nan
        return g[feature].rank().corr(g[target].rank())
    return df.groupby(date).apply(one, include_groups=False).dropna()


def ic_summary(ic: pd.Series, lag: int) -> dict:
    n = len(ic)
    if n < 3:
        return {"days": n}
    sd = ic.std()
    return {"days": n, "mean_ic": float(ic.mean()), "ic_ir": float(ic.mean() / sd) if sd > 0 else math.nan,
            "nw_t": newey_west_t(ic.to_numpy(), lag), "pos_days": float((ic > 0).mean())}


def bucket_by_day(df: pd.DataFrame, feature: str, q: int = 5, date: str = "date") -> pd.Series:
    """1..q bucket of each row by the feature, ranked within its own day (1 = lowest values)."""
    pct = df.groupby(date)[feature].rank(pct=True, method="average")
    return np.ceil(pct * q).clip(1, q).astype("Int64")


def quintile_table(df: pd.DataFrame, feature: str, cols: dict, q: int = 5, date: str = "date") -> pd.DataFrame:
    """Per-day quintiles of `feature`; for each bucket the aggregates in `cols` ({name: fn(sub_df)})."""
    b = bucket_by_day(df, feature, q, date)
    rows = []
    for k in range(1, q + 1):
        sub = df[b == k]
        rows.append({"bucket": f"Q{k}", "n": len(sub), **{nm: fn(sub) for nm, fn in cols.items()}})
    return pd.DataFrame(rows)


def double_sort(df: pd.DataFrame, f1: str, f2: str, fn, q: int = 3, date: str = "date") -> pd.DataFrame:
    """q × q grid of fn(sub_df) by per-day terciles of f1 (rows) and f2 (columns)."""
    b1, b2 = bucket_by_day(df, f1, q, date), bucket_by_day(df, f2, q, date)
    grid = pd.DataFrame(index=[f"{f1} T{i}" for i in range(1, q + 1)], columns=[f"{f2} T{j}" for j in range(1, q + 1)], dtype=object)
    for i in range(1, q + 1):
        for j in range(1, q + 1):
            grid.iloc[i - 1, j - 1] = fn(df[(b1 == i) & (b2 == j)])
    return grid


def monotonic(vals) -> str:
    """'up' if strictly rising Q1→Qn, 'down' if strictly falling, 'peak Qk' if an inner bucket is the
    best (the handoff's inverted U), else 'mixed'."""
    v = [x for x in vals]
    if all(a < b for a, b in zip(v, v[1:])):
        return "up"
    if all(a > b for a, b in zip(v, v[1:])):
        return "down"
    k = int(np.nanargmax(v))
    return f"peak Q{k + 1}" if 0 < k < len(v) - 1 else "mixed"
