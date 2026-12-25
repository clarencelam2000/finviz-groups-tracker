"""leaders_checks.py (step 5): tries to break the day-count result inside RS 90+, and reads it where it should matter most (wild leaders).
 a. red flag: RS 90+ with VARS days <= 47% (ours) by era, year, name; b. wild third only; c. coin-flip null: the same count built from random
 coin flips with the same 126-session memory, 200 draws; d. what it might be a proxy for: one-day jumps, biotech, new listings, distance from high;
 (walk-forward choice of version: walkforward.py)
Rerun: python3 -I leaders_checks.py   (~2 min) -> $VOUT/checks_*.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as v
from core import *  # noqa: F403

E = pd.read_parquet(WK / "lead_rows.parquet")
OUTC = ["R_pl_s50", "R_pl_t60", "R_1a_s50", "R_ur_s50", "R_ur_t60", "x21", "x63", "x126", "x252", "dbl", "dn30"]
SH = ["R_pl_s50", "R_ur_s50", "x63", "x126", "x252", "dbl", "dn30"]
hi, lo = E.r_days126 > 2 / 3, E.r_days126 <= 1 / 3
wild = E.r_atrp > 2 / 3
g = lambda d, a, b, c=OUTC: d.loc[a.loc[d.index], c].mean() - d.loc[b.loc[d.index], c].mean()  # noqa: E731

if __name__ == "__main__":
    print("a. red flag (<= 47% of days ahead) against the other RS 90+ names")
    bad = E.v_days126 <= .47
    rows = {}
    for e, d in [("all", E)] + list(E.groupby("era", observed=True)):
        rows[(e, "flag")] = d.loc[bad.loc[d.index], OUTC].mean()
        rows[(e, "rest")] = d.loc[~bad.loc[d.index], OUTC].mean()
    A = pd.DataFrame(rows).T
    A["n"] = [int((bad if k == "flag" else ~bad)[(E.era == e) | (e == "all")].sum()) for e, k in rows]
    tab(A)
    A.to_csv(VOUT / "checks_redflag.csv")
    y = pd.DataFrame({q: g(d, ~bad, bad) for q, d in E.groupby("yr")}).T
    print("years the rest beat the flag:", {c: f"{int((y[c] > 0).sum())}/{int(y[c].notna().sum())}" for c in OUTC})
    tab(y[SH].T)
    print("\nb. wildest third of RS 90+ by ATR%: high vs low third of days126 (thirds taken inside the wild names)")
    W = E[wild].copy()
    W["r"] = W.groupby("t").r_days126.rank(pct=True)
    tab(pd.DataFrame({(z,): W[(W.r > z / 3) & (W.r <= (z + 1) / 3)][OUTC + ["v_atrp", "v_days126"]].mean() for z in range(3)}).T)
    WH, WL = W.r > 2 / 3, W.r <= 1 / 3
    tab(pd.DataFrame({e: g(d, WH, WL) for e, d in W.groupby("era", observed=True)}).T)
    y = pd.DataFrame({q: g(d, WH, WL) for q, d in W.groupby("yr")}).T
    print("years ahead:", {c: f"{int((y[c] > 0).sum())}/{int(y[c].notna().sum())}" for c in OUTC})
    y.to_csv(VOUT / "checks_wild_years.csv")
    for c in ("x126", "dbl", "R_ur_s50"):
        s = W[WH].groupby("j")[c].sum().sort_values()
        best, worst = list(s.index[-10:]), list(s.index[:10])
        print(c, "wild gap", round(g(W, WH, WL, [c])[c], 2), "without best 10 names", round(g(W[~W.j.isin(best)], WH, WL, [c])[c], 2), "without best and worst 10",
              round(g(W[~W.j.isin(best + worst)], WH, WL, [c])[c], 2), [names[j] for j in best[::-1][:8]])

    print("\nc. coin-flip null, 200 draws: share of draws with a gap at least as big")
    rng = np.random.default_rng(7)
    J = np.unique(E.j)
    pos = np.searchsorted(J, E.j)
    t = E.t.to_numpy()
    tru = g(E, hi, lo)
    truw = g(W, WH, WL)
    wix = np.flatnonzero(wild.to_numpy())
    D = {c: E[c].to_numpy() for c in SH}
    order_t = pd.factorize(t)[0]
    N1, N2 = [], []

    def split(r, tt):
        o = np.lexsort((r, tt))
        n = np.bincount(tt)
        st = np.repeat(np.cumsum(np.r_[0, n[:-1]]), n)
        q = np.empty(len(r))
        q[o] = (np.arange(len(r)) - st + 1) / np.repeat(n, n)
        return q
    for z in range(200):
        F = np.cumsum(rng.integers(0, 2, (T + 126, len(J)), dtype=np.int16), 0, dtype=np.int32)
        r = (F[t + 126, pos] - F[t, pos]) + rng.random(len(t)) * .5
        q = split(r, order_t)
        N1.append([np.nanmean(D[c][q > 2 / 3]) - np.nanmean(D[c][q <= 1 / 3]) for c in SH])
        qw = split(r[wix], pd.factorize(t[wix])[0])
        N2.append([np.nanmean(D[c][wix][qw > 2 / 3]) - np.nanmean(D[c][wix][qw <= 1 / 3]) for c in SH])
    out = []
    for nm, X, tr in (("all RS 90+", np.array(N1), tru), ("wild third", np.array(N2), truw)):
        for i, c in enumerate(SH):
            s = -1 if c == "dn30" else 1
            out.append(dict(set=nm, measure=c, gap=tr[c], null_sd=X[:, i].std(), null_p95=np.quantile(s * X[:, i], .95) * s, share_as_big=(s * X[:, i] >= s * tr[c]).mean() * 100))
    out = pd.DataFrame(out)
    tab(out)
    out.to_csv(VOUT / "checks_null.csv", index=False)

    print("\nd. is it a proxy? gap in days126 with each suspect taken out or held level")
    r = v.lr()
    big = roll(np.abs(r), 126, "max")[E.t, E.j]
    tot = np.abs(np.asarray(w("fin_roc126"))[E.t, E.j])
    ind = np.asarray(M["ind"], dtype=object)[E.j]
    first = np.array([np.argmax(np.isfinite(raw("C")[:, j])) for j in range(N)])
    age = E.t - first[E.j]
    hi252 = roll(v.C(), 252, "max", 126)
    off = (v.C()[E.t, E.j] / hi252[E.t, E.j] - 1) * 100
    rj = pd.Series(big, index=E.index).groupby(E.t).rank(pct=True)
    rs = {}
    rs["as is"] = tru
    rs["no biotech / drug makers"] = g(E[~pd.Series(ind, index=E.index).isin(["Biotechnology", "Drug Manufacturers-Specialty & Generic", "Drug Manufacturers - Specialty & Generic"])], hi, lo)
    rs["no one-day move over 15%"] = g(E[big < .15], hi, lo)
    for z in range(3):
        d = E[(rj > z / 3) & (rj <= (z + 1) / 3)]
        q = d.groupby("t").r_days126.rank(pct=True)
        rs[f"biggest-day third {z + 1}"] = d[q > 2 / 3][OUTC].mean() - d[q <= 1 / 3][OUTC].mean()
    rs["listed 2+ years"] = g(E[age > 504], hi, lo)
    rs["within 10% of the 252-day high"] = g(E[off > -10], hi, lo)
    rs["more than 10% off it"] = g(E[off <= -10], hi, lo)
    rs["biggest day itself: small minus big"] = E[rj <= 1 / 3][OUTC].mean() - E[rj > 2 / 3][OUTC].mean()
    tab(pd.DataFrame(rs).T)
    pd.DataFrame(rs).T.to_csv(VOUT / "checks_proxy.csv")
    # one regression a week: next 126 sessions' excess rank on ranks of days126, ATR%, RS, pct126
    cf = []
    for q, d in E[E.t % 5 == 0].dropna(subset=["x126"]).groupby("t"):
        if len(d) < 40:
            continue
        X = d[["r_days126", "r_atrp", "r_rs", "r_pct126"]].fillna(.5).to_numpy()
        X = np.c_[np.ones(len(X)), X - .5]
        cf.append(np.linalg.lstsq(X, d.x126.rank(pct=True).to_numpy() - .5, rcond=None)[0][1:])
    from surface import nw
    cf = np.array(cf)
    print("weekly regression of 126-session rank, coefficient (Newey-West t):", {k: f"{cf[:, i].mean():.3f} ({nw(cf[:, i], 26):.1f})" for i, k in enumerate(["days126", "ATR%", "RS", "pct126"])})
