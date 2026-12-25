"""entries_wide.py — the published entry test (edge1: next prior-day-high break within 20 sessions, 50-day exit, R menu) rerun on both panels with the
study's own simulator (fastsim.menu) and entry finder (edges/common.py _find), so only the universe changes. Weekly flags as published.
A delisted name sits at its last price until the 50-day exit fires. Rerun: python3 -I entries_wide.py wide 2020-01-01"""
import sys, warnings
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[1] / "leader_greens" / "edges")]   # the study's own entry finder and simulator
from account import *
import fastsim as fs
warnings.simplefilter("ignore")
from common import _find
p, start = sys.argv[1], sys.argv[2]
W = World(p); t = lambda X: np.ascontiguousarray(X.astype(float).T)
H, L, C, O, A = map(t, (W.H, W.L, W.C, W.O, W.atr())); s50 = t(W.ma(50)); e21 = t(pd.DataFrame(W.C).ewm(span=21, adjust=False, min_periods=21).mean().to_numpy())
grid = np.arange(252, W.T - 2, 5); grid = grid[grid >= W.t(start)]   # same weekly grid as events.py
T, J = np.where(W.pts[grid] >= 0); T = grid[T].astype(np.int64); J = J.astype(np.int64)
K, P = _find(T, J, H, L, C, O, e21, 20); nm = fs.col_names(); E = pd.DataFrame(dict(t=T, j=J, pts=W.pts[T, J]))
for x, en in ((2, "pdh"), (0, "close"), (1, "urc")):
    ok = K[:, x] >= 0; M = np.full((len(T), len(nm)), np.nan, np.float32); M[ok] = fs.menu(K[ok, x], J[ok], P[ok, x], H, L, C, O, A, e21, s50, 250)
    E[en + "_bar"] = K[:, x]
    for c in ("R_st_01atr_daylow_x_s50", "R_st_prior_low_x_s50", "R_st_1atr_x_s50", "R_st_7pct_x_s50", "R_st_1atr_x_t60"): E[f"{en}_{c[2:]}"] = M[:, nm.index(c)]
E["yr"] = W.dates[E.t].year; E.to_parquet(EL / f"entries_{p}.parquet")
for en in ("pdh", "close", "urc"):
    d = E[E[en + "_bar"] >= 0]; f = d[d.pts >= 5].drop_duplicates(["j", en + "_bar"]); r = d[d.pts < 5].drop_duplicates(["j", en + "_bar"])
    for c in [c for c in E if c.startswith(en + "_st")]: print(p, c, "flag", len(f), round(f[c].mean(), 3), "rest", round(r[c].mean(), 3), "| win", round((f[c] > 0).mean() * 100, 1), "10R+", round((f[c] >= 10).mean() * 100, 2))
d = E[E.pdh_bar >= 0]; f = d[d.pts >= 5].drop_duplicates(["j", "pdh_bar"]); r = d[d.pts < 5].drop_duplicates(["j", "pdh_bar"])
print(pd.DataFrame({(a, c[7:]): x.groupby("yr")[c].mean() for a, x in (("flag", f), ("rest", r)) for c in ("pdh_st_01atr_daylow_x_s50", "pdh_st_prior_low_x_s50")}).round(2).T.to_string())
