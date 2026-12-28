"""fallen.py (step 9): comebacks. An ex-leader (RS 90+ at a 252-session closing high in the last 504 sessions) that closed 35%+ under that run's
peak with RS under 50 at some point, on the first close back over its 200-day. The entry-proofs study sorted these by how much of its own drop the
RS line (price / SPY) had won back (40%+ was the good half, on today's names). Here: the same on the dated universe, against the VARS line (the
running sum of the stock's ATR units minus SPY's) read the same way.
Rerun: python3 -I fallen.py  (~1 min) -> $VOUT/fallen.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as v
from ev import *  # noqa: F403

if __name__ == "__main__":
    c, RS, liq = v.C(), np.asarray(feat("RS")), np.asarray(feat("liq"))
    spy = c[:, [IX["SPY"]]]
    rl, ln, s200, hi = c / spy, v.line(), roll(c, 200), roll(c, 252, "max", 252)
    q = liq & (RS >= 90) & (c >= hi)
    ev = []
    for j in range(N):
        qi = np.flatnonzero(q[:, j])
        if not len(qi):
            continue
        k = 0
        while k < len(qi):
            a = qi[k]
            pk, pi, fell, low = c[a, j], a, False, False
            for i in range(a, min(T, qi[k] + 505)):
                x = c[i, j]
                if not np.isfinite(x):
                    continue
                if not fell and x >= pk:
                    pk, pi = x, i
                if x <= .65 * pk:
                    fell = True
                if fell and RS[i, j] < 50:
                    low = True
                if fell and low and x > s200[i, j]:
                    if liq[i, j] and i >= t0:
                        ev.append((i, j, pi))
                    break
            k = np.searchsorted(qi, i + 1)
    ev = pd.DataFrame(ev, columns=["t", "j", "pi"]).drop_duplicates(["t", "j"])
    d = add(rows(ev.t, ev.j), days="fin_days126", js="fin_js50", v126="fin_v126", pct="rk_pct126", chg21="fin_chg21", rkrs="rk_rs")

    def share(X):
        o = []
        for t, j, p in zip(ev.t, ev.j, ev.pi):
            y = X[p:t + 1, j]
            top, lo = np.nanmax(X[max(0, p - 21):p + 1, j]), np.nanmin(y)
            o.append((X[t, j] - lo) / (top - lo) if top > lo else np.nan)
        return np.array(o)
    d["price_share"], d["rs_line_share"], d["vars_line_share"] = share(c), share(rl), share(ln)
    d["vars_off_low"] = [ln[t, j] - np.nanmin(ln[p:t + 1, j]) for t, j, p in zip(ev.t, ev.j, ev.pi)]
    d["back90"] = [np.nan if t + 252 >= T else 100. * (RS[t:t + 253, j] >= 90).any() for t, j in zip(d.t, d.j)]
    for k, s in (("R_pl1", "R_pl_s50"), ("R_1a1", "R_1a_s50"), ("R_1at", "R_1a_t60"), ("R_ur1", "R_ur_s50")):
        d[k] = first_entry(d, s, 20)
    O = ["back90", "dbl", "x126", "x252", "dn30", "R_pl1", "R_1a1", "R_1at", "R_ur1"]
    print("comebacks", len(d), d[O].mean().round(2).to_dict())
    K = ["price_share", "rs_line_share", "vars_line_share", "vars_off_low", "days", "js", "v126", "pct", "chg21", "rkrs"]
    tab([dict(measure=k, auc_back90=auc(d[k], d.back90), auc_dbl=auc(d[k], d.dbl), auc_x126=auc(d[k], d.x126 > 0), **{e: auc(g[k], g.back90) for e, g in d.groupby("era", observed=True)}) for k in K], 3)
    o = []
    for k in K:
        b = d[k].rank(pct=True)
        for lab, m in (("high third", b > 2 / 3), ("low third", b <= 1 / 3)):
            o.append(dict(sort=k, part=lab, cut=round(float(d[k][m].min() if lab[0] == "h" else d[k][m].max()), 2), n=int(m.sum()), **d[m][O].mean(), **{f"R1a_{e}": g.R_1a1.mean() for e, g in d[m].groupby("era", observed=True)}))
    tab(o)
    pd.DataFrame(o).to_csv(VOUT / "fallen.csv", index=False)
    a, b = d.rs_line_share >= .4, d.vars_line_share >= d.vars_line_share.median()
    print("\nRS line 40%+ won back x VARS line above its median")
    tab(d.groupby([a, b])[O].mean().assign(n=d.groupby([a, b]).size()))
    print("\nVARS % rank, high third against low third: years, luck, names out")
    b = d.pct.rank(pct=True)
    hi, lo_ = b > 2 / 3, b <= 1 / 3
    m = hi | lo_
    print(ahead(d[m], hi[m], O))
    tab(d[m].groupby(["era", hi[m]], observed=True)[O].mean())
    rng = np.random.default_rng(5)
    qt = pd.factorize(d.t // 63)[0]
    for k in ("R_pl1", "R_1a1", "x126", "x252", "dbl"):
        y, h = d[k].to_numpy(), b.to_numpy()
        tr = np.nanmean(y[h > 2 / 3]) - np.nanmean(y[h <= 1 / 3])
        nul = []
        for _ in range(500):
            p = h.copy()
            o = np.lexsort((rng.random(len(p)), qt))
            s = np.argsort(qt, kind="stable")
            p[s] = h[o]
            nul.append(np.nanmean(y[p > 2 / 3]) - np.nanmean(y[p <= 1 / 3]))
        v1, v0 = np.sort(y[(h > 2 / 3) & np.isfinite(y)]), np.sort(y[(h <= 1 / 3) & np.isfinite(y)])
        print(k, "gap", round(tr, 2), "| shuffled within the quarter as big:", round((np.array(nul) >= tr).mean() * 100, 1), "% | best 3 of each side out", round(v1[:-3].mean() - v0[:-3].mean(), 2), "| best 10 of each side out", round(v1[:-10].mean() - v0[:-10].mean(), 2))
