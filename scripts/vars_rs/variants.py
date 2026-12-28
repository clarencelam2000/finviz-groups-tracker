"""variants.py: every way of adjusting RS for volatility that the study tried. All OURS, except the settings marked JS (swing trader Jeff
Sun's, as the owner quoted them: lookback 50, 20-session simple average, ATR 14).

The published formula (OANDA's explainer of the same indicator; the TradingView script's own code could not be opened, so this is a rebuild):
  unit(t) = (close(t) - close(t-1)) / ATR(t)            one day's move in the instrument's own average daily ranges
  VARS(t) = sum of the stock's units over the lookback - sum of SPY's units over the lookback
  above 0 = beating SPY after allowing for how much each normally moves; above / below its own average = getting stronger / fading.
Because SPY's sum is the same for every stock on a given night, SPY changes the SIGN of VARS but never the ORDER of a list.

get(name) returns a sessions x names float32 array, higher = stronger. Families:
  rs            the app's RS score (63/126/189/252-session returns weighted 2/1/1/1)       roc_L       plain return over L sessions
  sum_L_aN      VARS as published, lookback L, ATR length N                                sumlag_L    same with yesterday's ATR
  pct_L         VARS in percent: each day's excess units times the stock's own ATR%, summed (charges SPY's move by volatility, keeps size)
  ratio_L       return over L / the average ATR% over L                                     rationow_L  return over L / ATR% tonight
  sharpe_L      mean daily log return / its standard deviation over L                      resid_L     beta-adjusted excess return over L
  residsh_L     resid_L / the standard deviation of the leftover daily moves               indsum_L    units minus the industry's average units
  days_L        share of days the stock's units beat SPY's ("RS days", the owner's example)   downdays_L  same, SPY down days only
  qdays_L       days_L against QQQ              idays_L  against the industry's average units      margin_M_L  share of days ahead by M/100 ATR or more
  plaindays_L   the unadjusted twin of days_L: share of days the stock's % change beats SPY's     updays_L  share of days the stock closed up
  daysatr_L_aN  days_L with ATR length N        updaysvs_L  days_L on SPY up days only
  rate_sum / rate_sharpe / rate_residsh   the app's 2/1/1/1 windows on those measures       mix_*       average of two ranks
  slope_L       VARS minus its own 20-session average (JS smoothing)                        chgK_L      change in VARS over K sessions
  offhigh_W     the running VARS line against its W-session high, in ATRs (0 = at a new high)
  atrp / calm   ATR% alone, up or down (the controls)"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403

_c = {}
SPY = IX["SPY"]
WIN = ((63, 2), (126, 1), (189, 1), (252, 1))


def memo(k, f):
    if k not in _c:
        _c[k] = f()
    return _c[k]


def C():
    return memo("C", close)


def atr(n=14):
    return np.asarray(w(f"A{n}"))


def atrp():
    return memo("atrp", lambda: (atr(14) / C() * 100).astype(np.float32))


def lr():
    def f():
        c = C()
        x = np.full_like(c, np.nan)
        x[1:] = np.log(c[1:] / c[:-1])
        return x
    return memo("lr", f)


def units(n=14, lag=0, bench=True):
    def f():
        c, a = C(), atr(n)
        d = np.full_like(c, np.nan)
        d[1:] = c[1:] - c[:-1]
        if lag:
            a = np.vstack([np.full((1, N), np.nan, np.float32), a[:-1]])
        u = np.where(a > 0, d / a, np.nan).astype(np.float32)
        return u - u[:, [SPY]] if bench else u
    return memo(("u", n, lag, bench), f)


def rsum(X, n):
    return roll(X, n, "sum")


def roc(n):
    c = C()
    x = np.full_like(c, np.nan)
    x[n:] = c[n:] / c[:-n] - 1
    return x


def resid():
    """daily excess over beta x SPY, beta from the 126 sessions up to the day before"""
    def f():
        r = lr()
        s = r[:, [SPY]]
        m = roll(r * s, 126) - roll(r, 126) * roll(s, 126)
        v = roll(s * s, 126) - roll(s, 126) ** 2
        b = np.clip(m / v, -1, 5)
        b = np.vstack([np.full((1, N), np.nan, np.float32), b[:-1]])
        return (r - b * s).astype(np.float32)
    return memo("resid", f)


def ind_mean(u):
    ok = np.asarray(feat("liq"))
    out = np.full_like(u, np.nan)
    for g in range(len(labels)):
        js = np.where(codes == g)[0]
        x = np.where(ok[:, js], u[:, js], np.nan)
        n = np.isfinite(x).sum(1)
        out[:, js] = np.where(n >= 4, np.nansum(x, 1) / np.maximum(n, 1), np.nan)[:, None]
    return out


def rank(X):
    return pct_rank(np.asarray(X, np.float32), np.asarray(feat("liq")))


def line():
    return memo("line", lambda: np.where(np.isfinite(units()), np.nancumsum(units(), axis=0), np.nan).astype(np.float32))


def get(k):
    p = k.split("_")
    n = int(re.sub(r"\D", "", p[1])) if len(p) > 1 and re.search(r"\d", p[1]) else 0
    f = p[0]
    if f == "rs":
        return sum(q * roc(a) for a, q in WIN).astype(np.float32)
    if f == "roc":
        return roc(n)
    if f == "sum":
        return rsum(units(int(p[2][1:]) if len(p) > 2 else 14), n)
    if f == "sumlag":
        return rsum(units(14, 1), n)
    if f == "pct":
        return rsum(units() * atrp(), n)
    if f == "ratio":
        return np.log1p(roc(n)) / roll(atrp(), n)
    if f == "rationow":
        return np.log1p(roc(n)) / atrp()
    if f == "sharpe":
        return roll(lr(), n) / roll(lr(), n, "std")
    if f == "resid":
        return rsum(resid(), n)
    if f == "residsh":
        return roll(resid(), n) / roll(resid(), n, "std")
    if f == "indsum":
        u = units(14, 0, False)
        return rsum(u - memo("im", lambda: ind_mean(u)), n)
    if f == "days":
        u = units()
        return roll(np.where(np.isfinite(u), (u > 0).astype(np.float32), np.nan), n)
    if f == "downdays":
        u = units()
        dn = lr()[:, [SPY]] < 0
        return rsum(np.where(np.isfinite(u), ((u > 0) & dn).astype(np.float32), np.nan), n) / rsum(np.where(np.isfinite(u), dn.astype(np.float32), np.nan), n)
    if f in ("qdays", "idays", "plaindays", "updays", "daysatr", "margin", "updaysvs"):
        u = units(14, 0, False)
        th = 0.0
        if f == "qdays":
            u = u - u[:, [IX["QQQ"]]]
        elif f == "idays":
            u = u - memo("im", lambda: ind_mean(units(14, 0, False)))
        elif f == "plaindays":
            u = lr() - lr()[:, [SPY]]
        elif f == "updays":
            u = lr()
        elif f == "daysatr":
            u = units(int(p[2][1:]))
        else:
            u = units()
            if f == "margin":
                th, n = int(p[1]) / 100, int(p[2])
        x = np.where(np.isfinite(u), (u > th).astype(np.float32), np.nan)
        if f == "updaysvs":
            up = lr()[:, [SPY]] > 0
            return rsum(np.where(up, x, 0 * x), n) / rsum(np.where(np.isfinite(x), up.astype(np.float32), np.nan), n)
        return roll(x, n)
    if f == "rate":
        g = dict(sum=lambda a: rsum(units(), a), sharpe=lambda a: get(f"sharpe_{a}") * a ** .5, residsh=lambda a: get(f"residsh_{a}") * a ** .5)[p[1]]
        return sum(q * g(a) for a, q in WIN).astype(np.float32)
    if f == "mix":      # mix_A+B, with A and B any other key written with '-' for '_'
        a, b = p[1].split("+")
        return rank(get(a.replace("-", "_"))) + rank(get(b.replace("-", "_")))
    if f == "slope":
        s = rsum(units(), n)
        return s - roll(s, 20)
    if f.startswith("chg"):
        s = rsum(units(), n)
        k_ = int(f[3:])
        x = np.full_like(s, np.nan)
        x[k_:] = s[k_:] - s[:-k_]
        return x
    if f == "offhigh":
        return line() - roll(line(), n, "max")
    if f == "atrp":
        return atrp()
    if f == "calm":
        return -atrp()
    raise KeyError(k)
