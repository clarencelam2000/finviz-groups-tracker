"""followups.py (VARS-FOLLOWUPS, 2026-12-28): the owner's Dec 28 doc questions, answered on the same panel and outcomes.
Every band, cut and target here is OURS. Weekly grid (every 5th session from 2003), liquid $1B+ names as they were.
 A  VARS days thirds inside other RS bands       B  inside RS 90+ at $5B / $10B floors
 C  plain count cuts inside RS 90+                D  a "steady leader" target (+30% vs QQQ in a year, no 30% fall in 126)
 E  worst fall on the way (median) by third       F  pct126 next to days126 for the steady target
Rerun: after build_outcomes.py, python3 -I followups.py  (~3 min) -> $VOUT/followups_*.csv"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403
import variants as V

grid = np.arange(t0, T - 1, 5)
RS = np.asarray(feat("RS"))
liq = np.asarray(feat("liq"))
days = V.get("days_126")
pct = V.get("pct_126")
atp = V.atrp()
c = V.C()
mcap = np.asarray(raw("SHR")) * c
# worst close over the next 126 sessions from the next open (split-adjusted), as a fall
O = np.asarray(raw("O"))
fut_min = pd.DataFrame(c[::-1]).rolling(126, min_periods=20).min().to_numpy()[::-1]
dd = np.full_like(c, np.nan)
dd[:-1] = (fut_min[1:] / O[1:] - 1) * 100
x126, x252, dn30, dbl = (np.asarray(w(k)) for k in ("x126", "x252", "dn30", "dbl"))
I, J = np.nonzero(liq[grid] & np.isfinite(RS[grid]) & np.isfinite(days[grid]))
t = grid[I]
E = pd.DataFrame(dict(t=t, j=J, yr=yrs[t], rs=RS[t, J], days=days[t, J] * 126, pct=pct[t, J], atrp=atp[t, J], mcap=mcap[t, J] / 1e9,
                      x126=x126[t, J] * 100, x252=x252[t, J] * 100, dn30=dn30[t, J] * 100, dbl=dbl[t, J] * 100, dd=dd[t, J]))
E = E[E.x126.notna()]
E["steady"] = ((E.x252 >= 30) & (E.dn30 == 0)).astype(float) * 100
E.loc[E.x252.isna(), "steady"] = np.nan
E["band"] = pd.cut(E.rs, [0, 49, 69, 79, 89, 100], labels=["1-49", "50-69", "70-79", "80-89", "90+"])
OUT = ["x126", "dn30", "dbl", "steady", "dd"]


def thirds(d, key="days"):
    r = d.groupby("t")[key].rank(pct=True)
    hi, lo = d[r > 2 / 3], d[r <= 1 / 3]
    o = {f"hi_{k}": hi[k].mean() if k != "dd" else hi[k].median() for k in OUT} | {f"lo_{k}": lo[k].mean() if k != "dd" else lo[k].median() for k in OUT}
    yg = pd.DataFrame({"h": hi.groupby("yr").x126.mean(), "l": lo.groupby("yr").x126.mean()}).dropna()
    o["years_ahead"] = f"{int((yg.h > yg.l).sum())}/{len(yg)}"
    o["n"] = len(d)
    return o


rows = []
for b, d in E.groupby("band", observed=True):
    rows.append(dict(cut="RS band " + str(b), **thirds(d)))
    for a, z in ((2003, 2012), (2013, 2021), (2022, 2026)):
        rows.append(dict(cut=f"RS band {b}, {a}-{z}", **thirds(d[d.yr.between(a, z)])))
for fl in (1, 5, 10):
    d = E[(E.rs >= 90) & (E.mcap >= fl)]
    rows.append(dict(cut=f"RS 90+, ${fl}B+ floor", **thirds(d)))
    rows.append(dict(cut=f"RS 90+, ${fl}B+ floor, 2003-17", **thirds(d[d.yr <= 2017])))
A = pd.DataFrame(rows)
A.to_csv(VOUT / "followups_bands.csv", index=False)
print(A.round(1).to_string())

L = E[E.rs >= 90].copy()
L["cnt"] = pd.cut(L.days, [0, 50, 55, 59, 63, 67, 71, 126])
C2 = L.groupby("cnt", observed=True).agg(n=("t", "size"), x126=("x126", "mean"), dn30=("dn30", "mean"), dbl=("dbl", "mean"), steady=("steady", "mean"), dd=("dd", "median"), atrp=("atrp", "median"))
C2.to_csv(VOUT / "followups_counts.csv")
print(C2.round(1).to_string())
# share of the steady target that each sort finds early, RS 40-89 names (AUC by rank inside each night)


def auc(y, s):
    ok = np.isfinite(s) & np.isfinite(y)
    y, s = y[ok] > 0, s[ok]
    r = pd.Series(s).rank().to_numpy()
    n1 = y.sum(); n0 = len(y) - n1
    return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


Q = E[E.rs.between(40, 89)]
rows = []
for tgt in ("dbl", "steady"):
    for k in ("rs", "days", "pct", "atrp"):
        rows.append(dict(target=tgt, sort=k, auc=auc(Q[tgt].to_numpy(), Q.groupby("t")[k].rank(pct=True).to_numpy()), base=Q[tgt].mean()))
D = pd.DataFrame(rows)
D.to_csv(VOUT / "followups_early.csv", index=False)
print(D.round(3).to_string())
