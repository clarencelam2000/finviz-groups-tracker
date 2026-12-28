"""group_use.py (step 15): does the VARS % industry rank help where he uses groups? Industry rank tonight = rank of the median VARS % (126) of its
liquid members, industries with 5+ of them. Against the app's 200-day slope rank (`grs`).
 a. RS 90+ and RS Top 30 names by their industry's rank (top / middle / bottom third of names' industry ranks)
 b. the early-leaders washout basket with this rank as its group filter (published filter: slope rank in the top 40%)
 c. Top 30 names with the VARS line's 126-session reading under 0 ("RS without VARS") by year
Rerun: python3 -I group_use.py  (~1 min) -> $VOUT/group_use.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "early_leaders_hold"))
from ev import *  # noqa: F403


def group_rank(k="fin_pct126"):
    liq, X = np.asarray(feat("liq")), np.asarray(w(k))
    G = len(labels)
    m = np.full((T, G), np.nan, np.float32)
    for g in range(G):
        y = np.where(liq[:, codes == g], X[:, codes == g], np.nan)
        ok = np.isfinite(y).sum(1) >= 5
        if ok.any():
            m[ok, g] = np.nanmedian(y[ok], 1)
    r = pct_rank(m, np.isfinite(m))
    return np.where(codes[None, :] >= 0, r[:, np.maximum(codes, 0)], np.nan).astype(np.float32)


if __name__ == "__main__":
    gv = group_rank()
    np.save(WK / "grp_pct126.npy", gv)
    grs = np.asarray(feat("grs"))
    lead, top = np.asarray(w("lead")).copy(), np.asarray(w("top_rs")).copy()
    lead[:t0] = False
    top[:t0] = False
    o = []
    for nm, m in (("RS 90+", lead), ("RS Top 30", top)):
        d = rows(*np.nonzero(m & np.isfinite(gv) & np.isfinite(grs)))
        d["vars"], d["slope"] = gv[d.t, d.j], grs[d.t, d.j]
        for k in ("vars", "slope"):
            for lab, z in (("group in the top 20%", d[k] > .8), ("20-40%", (d[k] > .6) & (d[k] <= .8)), ("lower 60%", d[k] <= .6)):
                o.append(dict(list=nm, rank=k, part=lab, n=int(z.sum()), **d[z][OUT].mean(), **{f"x126_{e}": g.x126.mean() for e, g in d[z].groupby("era", observed=True)}))
            print(nm, k, "top 20% vs the rest, years ahead:", ahead(d, d[k] > .8, OUT))
    tab(o)
    pd.DataFrame(o).to_csv(VOUT / "group_use.csv", index=False)
    v126 = np.asarray(w("fin_v126"))
    d = rows(*np.nonzero(top & np.isfinite(v126)))
    d["neg"] = v126[d.t, d.j] < 0
    print("\nRS Top 30 with VARS 126 under 0, against the rest")
    tab(d.groupby("neg")[OUT].mean().assign(n=d.groupby("neg").size()))
    tab(d.groupby(["era", "neg"], observed=True)[OUT].mean())
    print("years the under-0 names did worse:", ahead(d, ~d.neg, OUT))
    import account as ac
    from episodes import switch
    W = ac.World("wide")
    gate = switch(W)
    base = W.pts >= 5
    R = []
    for lab, s in (("slope top 40% (published)", grs >= .6), ("VARS % top 40%", gv >= .6), ("VARS % top 20%", gv >= .8), ("either", (gv >= .6) | (grs >= .6)), ("both", (gv >= .6) & (grs >= .6)), ("no group filter", np.ones_like(base))):
        for n, sp in ((20, 0.), (60, .2)):
            r = W.run(sig=base & s, gate=gate, nmax=n, hold=252, park=1, stop=sp)
            q = {k: ac.stats(r[0], W.dates, r[5], r[6], W.rf, W.q, *ab)["cagr"] for k, ab in (("all", (None, None)), ("2003-17", ("2003-01-02", "2018-01-01")), ("2018-26", ("2018-01-02", None)))}
            R.append(dict(filter=lab, slots=n, stop=sp, names=len(r[4]), **q, dd=ac.stats(r[0], W.dates, r[5], r[6], W.rf, W.q)["dd"]))
    tab(R)
    pd.DataFrame(R).to_csv(VOUT / "group_washout.csv", index=False)
