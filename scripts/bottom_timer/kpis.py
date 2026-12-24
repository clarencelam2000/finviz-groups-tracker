"""Trade-outcome KPIs for entry signals (a swing trader, not DCA).

For each signal day t (entry at that day's close; next-open variant optional) and horizon H:
  ret_H   close[t+H]/entry - 1                      (gain/loss if held H days)
  mae_H   min low over (t, t+H] / entry - 1         (worst drawdown suffered while holding)
  mfe_H   max high over (t, t+H] / entry - 1        (best unrealised gain available)
  uw_H    trading days until a close >= entry again (time under water, capped at H)
Entry quality / opportunity cost:
  above_low   entry / lowest low in [t-20, t+20] - 1   (how far above the local low we bought)
  low_after   1 if the local low came AFTER entry (we were early), else 0 (we were late)
  missed_from_low  entry / lowest low in the 20 days BEFORE t - 1 (rebound already given up)
Coverage: share of hindsight bottoms with a signal within [-5,+15] bars, and the 60-day rally
  from each missed bottom (upside we never had a signal for).
Trade simulation (one position at a time, no overlap): exit after H days, or at a stop of
  -s% from entry (checked on lows), whichever first. Reports trades, win rate, expectancy,
  profit factor, worst trade, max consecutive losses, equity max drawdown, exposure.
"""
import numpy as np, pandas as pd

H_LIST = (5, 10, 20, 40, 60, 120)


def per_signal(sig, close, low, high, horizons=H_LIST, entry=None):
    n = len(close); rows = []
    for t in sig:
        e = close[t] if entry is None else entry[t]
        r = {"t": int(t)}
        for H in horizons:
            j = min(n - 1, t + H)
            if t + H >= n: r[f"ret{H}"] = r[f"mae{H}"] = r[f"mfe{H}"] = r[f"uw{H}"] = np.nan; continue
            r[f"ret{H}"] = close[j] / e - 1
            r[f"mae{H}"] = min(0.0, low[t + 1:j + 1].min() / e - 1)
            r[f"mfe{H}"] = max(0.0, high[t + 1:j + 1].max() / e - 1)
            above = np.flatnonzero(close[t + 1:j + 1] >= e)
            r[f"uw{H}"] = (above[0] + 1) if len(above) else H
        lo_w = low[max(0, t - 20):min(n, t + 21)]
        r["above_low"] = e / lo_w.min() - 1
        r["low_after"] = float(np.argmin(lo_w) > (t - max(0, t - 20)))
        r["missed_from_low"] = e / low[max(0, t - 20):t + 1].min() - 1
        rows.append(r)
    return pd.DataFrame(rows)


def summarize(df, horizons=(5, 20, 60)):
    out = {"n": len(df)}
    if len(df) == 0: return out
    for H in horizons:
        x = df[f"ret{H}"].dropna()
        if len(x) == 0: continue
        out.update({f"ret{H}_mean": x.mean(), f"ret{H}_median": x.median(), f"ret{H}_min": x.min(), f"ret{H}_max": x.max(),
                    f"ret{H}_p10": x.quantile(0.1), f"ret{H}_win": (x > 0).mean(),
                    f"ret{H}_avg_gain": x[x > 0].mean() if (x > 0).any() else 0.0,
                    f"ret{H}_avg_loss": x[x <= 0].mean() if (x <= 0).any() else 0.0})
        m = df[f"mae{H}"].dropna()
        out.update({f"mae{H}_mean": m.mean(), f"mae{H}_median": m.median(), f"mae{H}_worst": m.min(),
                    f"mfe{H}_mean": df[f"mfe{H}"].mean(), f"uw{H}_mean": df[f"uw{H}"].mean()})
    out.update({"above_low_mean": df.above_low.mean(), "above_low_median": df.above_low.median(),
                "early_share": df.low_after.mean(), "missed_from_low_mean": df.missed_from_low.mean()})
    return out


def coverage(sig, bottoms, close, mask, pre=5, post=15):
    B = bottoms[mask[bottoms]]; S = sig
    hit = np.array([np.any((S >= b - pre) & (S <= b + post)) for b in B]) if len(B) else np.array([])
    n = len(close)
    missed_rally = [close[min(n - 1, b + 60)] / close[b] - 1 for b, h in zip(B, hit) if not h]
    return {"bottoms": len(B), "caught": int(hit.sum()) if len(hit) else 0,
            "missed_rally60_mean": float(np.mean(missed_rally)) if missed_rally else 0.0}


def simulate(sig, close, low, hold=20, stop=None):
    """One position at a time; enter at signal close, exit at close after `hold` days or at stop."""
    n = len(close); trades = []; busy_until = -1; days_in = 0
    for t in sig:
        if t <= busy_until or t + 1 >= n: continue
        e = close[t]; exit_px = None; end = min(n - 1, t + hold)
        for j in range(t + 1, end + 1):
            if stop is not None and low[j] <= e * (1 - stop):
                exit_px = e * (1 - stop); end = j; break
        if exit_px is None: exit_px = close[end]
        trades.append(exit_px / e - 1); busy_until = end; days_in += end - t
    tr = np.array(trades)
    if len(tr) == 0: return {"trades": 0}
    eq = np.cumprod(1 + tr); dd = (eq / np.maximum.accumulate(np.r_[1.0, eq])[1:] - 1).min()
    losses = tr[tr <= 0]; gains = tr[tr > 0]
    streak = m = 0
    for x in tr:
        streak = streak + 1 if x <= 0 else 0; m = max(m, streak)
    return {"trades": len(tr), "win": (tr > 0).mean(), "expectancy": tr.mean(), "median": np.median(tr),
            "worst": tr.min(), "best": tr.max(), "profit_factor": gains.sum() / -losses.sum() if len(losses) and losses.sum() < 0 else np.inf,
            "max_consec_losses": m, "equity_maxdd": dd, "total": eq[-1] - 1, "days_in": days_in}
