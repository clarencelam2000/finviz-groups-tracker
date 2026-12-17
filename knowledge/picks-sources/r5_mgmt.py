"""Round 5: trade management on the Top RS U&R trades. Re-simulates exits on 10y bars for score>=5 trades."""
import sys
import numpy as np, pandas as pd
from r4lib import T, show
import exits as X
from analyze_radar_stages import SLIPPAGE_ATR
F, A = X.F, X.A
A_ = T[T.base & (T.rs_rank <= 30) & (T.pts >= 5)].copy()
A_["tb"] = ((A_.rs>=99).astype(int)+(A_.stop_pct>=3.4)+(A_.tt_streak<47)+(A_.br_tt_chg10>0.5))

def switch_exit(j, en, sp, o, h, l, c, lines, pre, post, k, be=None, max_hold=120, trail=None):
    """pre line until the high reaches en + k*risk, then post line; optional breakeven at be R; trail = (line) after k."""
    risk = en - sp; stop = sp; on = False; n = len(c); end = min(n - 1, j + max_hold)
    for i in range(j + 1, end + 1):
        if l[i] <= stop:
            return (o[i] if o[i] < stop else stop), i - j
        if not on and h[i] >= en + k * risk: on = True
        if be is not None and h[i] >= en + be * risk: stop = max(stop, en)
        line = post if on else pre
        v = lines[line][i]
        if v == v and c[i] < v:
            return c[i], i - j
    return c[end], end - j

VARS = {"s50": dict(pre="s50", post="s50", k=1e9), "e21": dict(pre="e21", post="e21", k=1e9),
        "s50_h250": dict(pre="s50", post="s50", k=1e9, max_hold=250)}
for k in (1, 2, 3, 5, 8):
    VARS[f"e21>s50@{k}R"] = dict(pre="e21", post="s50", k=k)
    VARS[f"e21>s50@{k}R_be1"] = dict(pre="e21", post="s50", k=k, be=1)
    VARS[f"e9>s50@{k}R"] = dict(pre="e9", post="s50", k=k)
    VARS[f"e21>s50@{k}R_h250"] = dict(pre="e21", post="s50", k=k, max_hold=250)
VARS["e9>e21@2R"] = dict(pre="e9", post="e21", k=2)
cols = list(X.C.columns)
rows = {v: np.full(len(A_), np.nan) for v in VARS}
cache = {}
for idx, (sym, j) in enumerate(zip(A_.sym.to_numpy(), A_.j.to_numpy())):
    if sym not in cache:
        cache = {sym: ([F[x][sym].to_numpy() for x in ("open","high","low","close")], A[sym].to_numpy(),
                       {"e9": X.E9[sym].to_numpy(), "e21": X.E21[sym].to_numpy(), "s50": X.S50[sym].to_numpy()})}
    (o, h, l, c), a, lines = cache[sym]
    en, sp = c[j], l[j]; slip = SLIPPAGE_ATR * a[j - 1]; risk = en + slip - sp
    for v, kw in VARS.items():
        px, hold = switch_exit(j, en, sp, o, h, l, c, lines, **kw)
        rows[v][idx] = (px - slip - (en + slip)) / risk
for v in VARS: A_["m_" + v] = rows[v]
A_.to_pickle("r5_mgmt.pkl")
print("check s50 vs r:", float(np.nanmax(np.abs(A_["m_s50"] - A_.r))), "e21 vs r_e21:", float(np.nanmax(np.abs(A_["m_e21"] - A_.r_e21))))
B = A_[A_.both]
for lab, d in (("score>=5", B), ("6/6", B[B.pts == 6]), ("6/6 tb>=2", B[(B.pts == 6) & (B.tb >= 2)])):
    print("====", lab)
    for v in VARS:
        e = show(f"  {v}", d, "m_" + v)
        print(f"      ex2020 {d[d.year != 2020]['m_' + v].mean():+.2f}  cap20 {d['m_' + v].clip(upper=20).mean():+.2f}")
