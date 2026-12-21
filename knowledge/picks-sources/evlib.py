import numpy as np, pandas as pd
R = "r_close_s50"
# Legacy: use scripts/eval_harness.py:distribution() for new studies
def ev(d, rc=R, w=None):
    """EV notes for a trade set: n, R/trade, win %, avg win, avg loss, payoff, 5R+/10R+ %, share of profit from 5R+,
    halves (2017-21 / 2022-26), positive years, worst year, longest losing streak (entry order)."""
    r = d[rc].to_numpy(float); ok = np.isfinite(r); d = d[ok]; r = r[ok]
    if w is None: w = np.ones(len(r))
    else: w = np.asarray(w, float)[ok]
    if len(r) == 0: return {"n": 0}
    win = r > 0; W, L = r[win], r[~win]
    y = d["year"].to_numpy(); ys = pd.Series(r * w).groupby(y).sum() / pd.Series(w).groupby(y).sum()
    o = np.argsort(d["date"].to_numpy(), kind="stable"); s = 0; mx = 0
    for x in r[o]:
        s = s + 1 if x <= 0 else 0; mx = max(mx, s)
    h1 = y <= 2021
    f = lambda m: (r[m] * w[m]).sum() / w[m].sum() if m.sum() >= 30 else np.nan
    return {"n": int(len(r)), "exp": (r * w).sum() / w.sum(), "win": win.mean() * 100,
            "avgW": W.mean() if len(W) else np.nan, "avgL": L.mean() if len(L) else np.nan,
            "payoff": (W.mean() / -L.mean()) if len(W) and len(L) else np.nan,
            "ge5": (r >= 5).mean() * 100, "ge10": (r >= 10).mean() * 100,
            "big_share": r[r >= 5].sum() / W.sum() * 100 if W.sum() > 0 else np.nan,
            "h1": f(h1), "h2": f(~h1), "yrs_pos": f"{int((ys > 0).sum())}/{len(ys)}", "worst_yr": ys.min(),
            "streak": mx}
def fmt(e):
    if e.get("n", 0) == 0: return "n 0"
    return (f"n {e['n']:5d} exp {e['exp']:+.2f} win {e['win']:4.1f} avgW {e['avgW']:5.1f} avgL {e['avgL']:+.2f} "
            f"pay {e['payoff']:4.1f} 5R+ {e['ge5']:4.1f}% 10R+ {e['ge10']:4.1f}% big {e['big_share']:3.0f}% "
            f"h {e['h1']:+.2f}/{e['h2']:+.2f} yrs+ {e['yrs_pos']} worst {e['worst_yr']:+.2f} streak {e['streak']}")
