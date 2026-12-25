"""ev.py: small helpers shared by the head-to-head steps: read outcomes at (session, name) rows, era/year tables, AUC."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403

PCT = ("x21", "x63", "x126", "x252", "dbl", "dn30")
OUT = ["R_pl_s50", "R_1a_s50", "R_ur_s50", "x63", "x126", "x252", "dbl", "dn30"]


def rows(t, j, keys=OUT):
    d = pd.DataFrame(dict(t=np.asarray(t), j=np.asarray(j)))
    d["yr"] = yrs[d.t]
    d["era"] = pd.cut(d.yr, [2000, 2012, 2017, 2021, 2026], labels=list(ERAS))
    for k in keys:
        y = np.asarray(w(k)[d.t, d.j]).astype(float)
        d[k] = np.where(np.isfinite(y) & (np.abs(y) < 1e4), y, np.nan) * (100 if k in PCT else 1)
    return d


def add(d, **src):
    """add(d, days='fin_days126') -> d.days"""
    for k, f in src.items():
        d[k] = np.asarray(w(f)[d.t, d.j]).astype(float)
    return d


def first_entry(d, key, look):
    """R of the first `key` trigger in the `look` sessions after each row (the row's own night included as the first list night)"""
    X = w(key)
    out = np.full(len(d), np.nan)
    for i, (t, j) in enumerate(zip(d.t, d.j)):
        x = np.asarray(X[t:t + look, j])
        k = np.flatnonzero(np.isfinite(x))
        if len(k):
            out[i] = x[k[0]]
    return out


def auc(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = np.isfinite(x) & np.isfinite(y)
    r = pd.Series(x[k]).rank().to_numpy()
    p = y[k] > 0
    n1, n0 = p.sum(), (~p).sum()
    return (r[p].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan


def ahead(d, m, cols, flip=("dn30",)):
    """years in which the marked rows did better"""
    o = {}
    for c in cols:
        a, b = d[m].groupby("yr")[c].mean(), d[~m].groupby("yr")[c].mean()
        g = (a - b).dropna()
        o[c] = f"{int(((g < 0) if c in flip else (g > 0)).sum())}/{len(g)}"
    return o
