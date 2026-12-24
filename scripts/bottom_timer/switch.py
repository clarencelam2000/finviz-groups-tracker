"""Round 2: the timer as a regime switch for Clarence-style undercut-and-rally (U&R) setups.

Setup events (one per ETF-day), 13 liquid ETFs:
  PDL: low[t] < low[t-1] and close[t] > low[t-1]     (undercut prior-day low, close back above)
  EMA: low[t] < ema21[t] and close[t] > ema21[t]     (undercut 21EMA, close back above)
  entry = close[t]; stop = low[t] - 0.1*ATR14[t]; exit at stop (filled at min(open, stop) on a gap)
  or at close[t+10]. R = (exit - entry) / (entry - stop).
A switch is ON for the 20 trading days after (not including) each signal day.
Lift = mean R of events inside ON windows - mean R of events on drawdown days (S&P >= 5% below its
252d high) when the switch is OFF. All thresholds here are research choices, not Clarence's rules.
"""
import numpy as np, pandas as pd
from features import load, build, rz

UNIV = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLB", "XLY", "XLP", "XLU", "IWM", "RSP", "KRE", "SPY"]
DATA = "/mnt/project-files/bottom-timer/data/yahoo_adj.pkl"


def setup_events(idx, hold=10, atr_n=14, stop_atr=0.1):
    d = pd.read_pickle(DATA)
    rows = []
    for tk in UNIV:
        o, h, l, c = [d[k][tk].reindex(idx) for k in ("Open", "High", "Low", "Close")]
        ok = c.notna() & o.notna()
        tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
        atr = tr.rolling(atr_n).mean()
        ema = c.ewm(span=21, adjust=False).mean()
        O, Hh, Lw, Cc, A, E = [x.values for x in (o, h, l, c, atr, ema)]
        n = len(idx)
        pdl = (Lw < np.r_[np.nan, Lw[:-1]]) & (Cc > np.r_[np.nan, Lw[:-1]])
        em = (Lw < E) & (Cc > E)
        for kind, cond in (("PDL", pdl), ("EMA", em)):
            for t in np.flatnonzero(cond & ok.values & ~np.isnan(A)):
                if t + 1 >= n: continue
                e = Cc[t]; s = Lw[t] - stop_atr * A[t]; risk = e - s
                if not risk > 0: continue
                end = min(n - 1, t + hold); ex = None; stopped = 0
                for j in range(t + 1, end + 1):
                    if np.isnan(Lw[j]): continue
                    if Lw[j] <= s:
                        ex = min(O[j], s) if not np.isnan(O[j]) else s; stopped = 1; end = j; break
                if ex is None:
                    if np.isnan(Cc[end]): continue
                    ex = Cc[end]
                rows.append((t, tk, kind, (ex - e) / risk, stopped, risk / e, end))
    ev = pd.DataFrame(rows, columns=["t", "tk", "kind", "R", "stopped", "risk_pct", "exit_t"])
    ev["R"] = ev["R"].clip(-3, 10)   # gap-through-stop tails capped at -3R, runaway at +10R
    return ev


def on_mask(sig, n, window=20):
    m = np.zeros(n, bool)
    for t in sig:
        m[t + 1:min(n, t + 1 + window)] = True
    return m


def lift(ev, on, dd_mask, period_mask):
    e = ev[period_mask[ev.t.values]]
    o = on[e.t.values]; d = dd_mask[e.t.values]
    r_on = e.R.values[o]; r_off = e.R.values[(~o) & d]
    if len(r_on) == 0 or len(r_off) == 0: return np.nan, len(r_on), len(r_off), np.nan, np.nan
    st_on = e.stopped.values[o].mean(); st_off = e.stopped.values[(~o) & d].mean()
    return r_on.mean() - r_off.mean(), len(r_on), len(r_off), st_on - st_off, r_on.mean()


def cluster_boot(ev, on, dd_mask, period_mask, idx, B=1000, seed=0):
    """Month-clustered bootstrap of the lift."""
    e = ev[period_mask[ev.t.values]].copy()
    e["on"] = on[e.t.values]; e["dd"] = dd_mask[e.t.values]
    e = e[e.on | e.dd]
    e["m"] = idx[e.t.values].to_period("M")
    g = e.groupby("m"); months = list(g.groups)
    sums = {m: (x.R[x.on].sum(), x.on.sum(), x.R[~x.on].sum(), (~x.on).sum()) for m, x in g}
    rng = np.random.default_rng(seed); out = []
    for _ in range(B):
        pick = rng.choice(len(months), len(months), replace=True)
        a = np.array([sums[months[i]] for i in pick]).sum(0)
        if a[1] > 0 and a[3] > 0: out.append(a[0] / a[1] - a[2] / a[3])
    return np.percentile(out, [5, 25, 50, 95]) if out else [np.nan] * 4
