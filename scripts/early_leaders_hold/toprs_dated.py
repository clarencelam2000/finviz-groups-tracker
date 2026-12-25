"""toprs_dated.py — how much of a Top RS list's R is today's-names hindsight (ours, a first read for DATED-UNIVERSE-RERUN): the 20 and 30 highest RS names of each
week on the radar panel vs the dated $1B+ universe, same weeks 2018-26, first entry within 5 sessions, study simulator (fastsim), 50-day exit. Rerun: python3 -I toprs_dated.py"""
import os, sys, warnings
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[1] / "leader_greens" / "edges")]   # the study's own entry finder and simulator
from account import *
import fastsim as fs
warnings.simplefilter("ignore")
from common import _find
OUT = Path(os.environ.get("OUT", "/mnt/project-files/early-leaders/out")); R = []
for p in ("radar", "wide"):
    W = World(p); t = lambda X: np.ascontiguousarray(X.astype(float).T); H, L, C, O, A = map(t, (W.H, W.L, W.C, W.O, W.atr())); s50 = t(W.ma(50)); e21 = t(pd.DataFrame(W.C).ewm(span=21, adjust=False, min_periods=21).mean().to_numpy())
    S = np.zeros_like(W.C); 
    for w, k in zip((63, 126, 189, 252), (2, 1, 1, 1)): r = np.full_like(S, np.nan); r[w:] = W.C[w:] / W.C[:-w] - 1; S = S + k * r
    S = np.where(W.F("liq") & np.isfinite(S), S, -np.inf); T, J, K = [], [], []
    for d in W.dates[(W.dates >= "2018-01-02")][::5]:
        i = W.dates.get_loc(d)
        if i > W.T - 8: break
        o = np.argsort(-S[i])[:30]; T += [i] * 30; J += list(o); K += list(range(30))
    T, J, K = (np.array(x, np.int64) for x in (T, J, K)); B, P = _find(T, J, H, L, C, O, e21, 5); nm = fs.col_names(); yr = W.dates.year[T]
    for x, en in ((1, "U&R at the close"), (2, "prior-day-high break")):
        ok = B[:, x] >= 0; M = np.full((len(T), len(nm)), np.nan); M[ok] = fs.menu(B[ok, x], J[ok], P[ok, x], H, L, C, O, A, e21, s50, 250)
        for n in (20, 30):
            for c in ("R_st_prior_low_x_s50", "R_st_7pct_x_s50", "R_st_01atr_daylow_x_s50"):
                r = pd.Series(M[:, nm.index(c)]); k = ok & (K < n); R.append(dict(panel=p, entry=en, top=n, stop=c[5:-6], n=int(k.sum()), R=r[k].mean(), R_18_21=r[k & (yr <= 2021)].mean(), R_22_26=r[k & (yr > 2021)].mean()))
d = pd.DataFrame(R); d.to_csv(OUT / "toprs_dated.csv", index=False); print(d.pivot(index=["entry", "top", "stop"], columns="panel", values=["R", "R_18_21", "R_22_26", "n"]).round(2).to_string())
