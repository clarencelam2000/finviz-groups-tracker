"""early_list.py - where fundamentals help the early-leaders list, and where they don't (FUND-EARLY, 2026-12-25). All choices OURS.

Sample: base.parquet (the live list's own sample, 2020-2026, six-point score walk-forward) + features_filed.parquet.
  tiers     clean growth against the rest at each point count: 2x-leader rate, doubled, RS 90 at a high in 63 sessions, 126-session return, R
  splits    the 5+ list and the 4+ list cut by dilution, sales growth, profit, margins, backlog, fund buying, insiders, group rank
  clock     the same reads with the numbers dated by the results press release instead of the 10-Q / 10-K
  ranks     per-night ranking: price model, points, fundamentals-only model, and blends of their nightly ranks
Rerun: python3 -I scripts/leader_greens/fundamentals/early_list.py      (~1 min)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "edges")]
import numpy as np
import pandas as pd

import clean_growth as cg
import eval_scan as es

OUT, OWN, PL = cg.OUT, cg.OWN, cg.PL


def row(b, m, **k):
    d = b[m]
    r = dict(k, n=len(d), a_night=round(len(d) / max(1, b.date.nunique()), 1), big=d.lbl_big.mean() * 100, x2=d.lbl_2x252.mean() * 100, lead63=d.lbl_leader63.mean() * 100,
             xs126=d.y_xs_qqq126.mean(), xs126_med=d.y_xs_qqq126.median(), xs126_e1=d.y_xs_qqq126[d.year <= 2021].mean(), xs126_e2=d.y_xs_qqq126[d.year >= 2022].mean(),
             xs252=d.y_xs_qqq252.mean(), xs252_med=d.y_xs_qqq252.median())
    for e, s, nm in (("pdh", OWN, "pdh_own"), ("pdh", PL, "pdh_prl"), ("close", PL, "close_prl")):
        x = d[d[e + "_bar"] >= 0].drop_duplicates(["j", e + "_bar"])
        v = x[f"{e}_{s}"]
        r[nm], r[nm + "_e1"], r[nm + "_e2"], r["n_" + e] = v.mean(), v[x.year <= 2021].mean(), v[x.year >= 2022].mean(), len(x)
    return r


def main():
    b = pd.read_parquet(OUT / "base.parquet")
    out = {}
    for clock in ("filed", "rel"):
        a = pd.read_parquet(OUT / f"features_{clock}.parquet")
        k = (b.year >= 2020).to_numpy()
        B, A = b[k].reset_index(drop=True), a[k].reset_index(drop=True)
        C, ok = cg.clean(A)
        T = {"0-1": (0, 1), "2": (2, 2), "3": (3, 3), "4": (4, 4), "5-6": (5, 6)}
        out[f"tiers_{clock}"] = pd.DataFrame([row(B, B.PTS.between(*p) & m, points=t, side=nm) for t, p in T.items() for nm, m in (("clean growth", C), ("rest", ok & ~C))])
        if clock == "filed":
            S = {"all": pd.Series(True, B.index), "shares up under 3%": A.fs_sh_g < 3, "shares up 3-10%": A.fs_sh_g.between(3, 10), "shares up 10%+": A.fs_sh_g >= 10, "shares up 20%+": A.fs_sh_g >= 20,
                 "clean growth": C, "rest": ok & ~C, "sales up 25-40%": A.fs_rev_g0.between(25, 40), "sales up 40%+": A.fs_rev_g0 > 40, "sales falling": A.fs_rev_g0 < 0, "losing money": A.fs_loss == 1, "profitable": A.fs_loss == 0,
                 "operating margin up": A.fs_om_chg > 0, "operating margin down": A.fs_om_chg <= 0, "backlog faster than sales": A.fs_rpo_lead > 0, "backlog slower": A.fs_rpo_lead <= 0,
                 "net new holders 10%+": A.fh_net_new >= 10, "net holders falling": A.fh_net_new < 0, "leader-finder funds buying": A.fh_finder_new > 0.2, "three insiders buying": A.fi_cluster == 1, "any insider buying": A.fi_buyers90 >= 1,
                 "group rank 0.7-0.9": B.grp_rank.between(*cg.GRP), "group rank other": ~B.grp_rank.between(*cg.GRP), "group rank 0.7-0.9, shares under 10%": B.grp_rank.between(*cg.GRP) & (A.fs_sh_g < 10),
                 "group rank 0.7-0.9 + clean growth": B.grp_rank.between(*cg.GRP) & C}
            out["splits"] = pd.DataFrame([row(B, (B.PTS >= p) & m, list=f"{p}+ points", cut=nm) for p in (5, 4) for nm, m in S.items()])
            P = {n: pd.read_parquet(OUT / f"model_preds_{n}.parquet")[k].reset_index(drop=True) for n in ("price", "price_fs", "price_own", "all", "fund")}
            rk = lambda s, d=B.date: s.groupby(d).rank(pct=True)  # noqa: E731
            rows = []
            for lab in ("lbl_big", "lbl_2x252"):
                q = {n: rk(p[lab]) for n, p in P.items()}
                q["points"] = rk(B.PTS + B.LOGIT.rank(pct=True) * 1e-3)
                q["price + fundamentals ranks"] = rk(q["price"] + q["fund"])
                q["points + fundamentals ranks"] = rk(q["points"] + q["fund"])
                q["points + 0.25 fundamentals"] = rk(q["points"] + 0.25 * q["fund"])
                q["points + clean growth 0.05"] = rk(q["points"] + 0.05 * C)
                v = B[lab].notna().to_numpy()
                y = B[lab].to_numpy(float)
                blk = ((B.date - B.date.min()).dt.days // 91).to_numpy()
                rng = np.random.default_rng(3)
                ub = np.unique(blk[v])
                ix = {u: np.flatnonzero(v & (blk == u)) for u in ub}
                bt = [np.concatenate([ix[u] for u in rng.choice(ub, len(ub))]) for _ in range(100)]
                ref = np.array([es.auc(y[i], q["points"].to_numpy()[i]) for i in bt])
                for n, s in q.items():
                    s = s.to_numpy(float)
                    d = np.array([es.auc(y[i], s[i]) for i in bt]) - ref
                    top = B.assign(_s=s)[v].sort_values("_s", ascending=False).groupby("date")
                    r = dict(label=lab, ranking=n, auc=es.auc(y[v], s[v]), auc_e1=es.auc(y[v & (B.year <= 2021)], s[v & (B.year <= 2021)]), auc_e2=es.auc(y[v & (B.year >= 2022)], s[v & (B.year >= 2022)]),
                             d_vs_points_lo=np.quantile(d, 0.05), d_vs_points_hi=np.quantile(d, 0.95))
                    r.update({f"p@{h}": top.head(h)[lab].mean() * 100 for h in (10, 20, 50)})
                    rows.append(r)
            out["ranks"] = pd.DataFrame(rows)
    pd.set_option("display.width", 320)
    pd.set_option("display.max_columns", 60)
    for k, t in out.items():
        t.round(4).to_csv(OUT / f"early_{k}.csv", index=False)
        print("==", k, "\n", t.round(3 if k == "ranks" else 2).to_string())


if __name__ == "__main__":
    main()
