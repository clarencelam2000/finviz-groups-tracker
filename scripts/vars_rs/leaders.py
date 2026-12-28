"""leaders.py (step 4): inside RS 90+, does VARS pick the winners? The main read is `days126`: of the last 126 sessions, the share on which the
stock's move in its own ATRs beat SPY's move in SPY's ATRs (the owner's "RS day" example, counted). Ours: 126, thirds and fifths, RS 90.

Prints and saves ($VOUT/leaders_*.csv): fifths, eras, years, ATR%-matched, Top 30 re-sort, stacks with pct126, coin-flip nulls, name trims, walk-forward.
Rerun: python3 -I leaders.py   (~2 min)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403

Rk = ["R_pl_s50", "R_pl_t60", "R_1a_s50", "R_ur_s50", "R_ur_t60"]
Fk = ["x21", "x63", "x126", "x252", "dbl", "dn30"]
lead = np.asarray(w("lead")).copy()
lead[:t0] = False
I, J = np.nonzero(lead)
E = dict(t=I, j=J, yr=yrs[I])
for k in Rk + Fk:
    y = np.asarray(w(k))[I, J]
    E[k] = np.where(np.isfinite(y) & (np.abs(y) < 1e4), y, np.nan) * (100 if k in Fk else 1)
for k in ("js50", "v126", "v189", "pct126", "days126", "plain126", "js_slope", "atrp", "rs", "offhigh"):
    E["r_" + k] = np.asarray(w(f"r9_{k}"))[I, J]
    E["v_" + k] = np.asarray(w(f"fin_{k}"))[I, J]
E["top30"] = np.asarray(w("top_rs"))[I, J]
E = pd.DataFrame(E)
E["era"] = pd.cut(E.yr, [2000, 2012, 2017, 2021, 2026], labels=list(ERAS))
E.to_parquet(WK / "lead_rows.parquet")
OUTC = Rk + Fk


def fifths(k, d=E, q=5):
    b = np.minimum((d["r_" + k] * q).astype(float), q - 1e-6)
    b = np.floor(b)
    g = d.groupby(b)
    o = g[OUTC].mean()
    o.insert(0, "n", g.size())
    o.insert(1, "days%", g.v_days126.median() * 100)
    o.insert(2, "atr%", g.v_atrp.median())
    return o


def gap(k, d=E, cols=OUTC, th=1 / 3):
    r = d["r_" + k]
    return d.loc[r > 1 - th, cols].mean() - d.loc[r <= th, cols].mean()


if __name__ == "__main__":
    out = []
    for k in ("days126", "pct126", "plain126", "js50", "v189", "atrp"):
        f = fifths(k)
        f.insert(0, "sort", k)
        out.append(f)
        print("\nRS 90+ in fifths by", k, "(0 = weakest)")
        tab(f)
    pd.concat(out).to_csv(VOUT / "leaders_fifths.csv")
    print("\nhigh third minus low third by era")
    G = pd.DataFrame({(k, e): gap(k, d) for k in ("days126", "pct126", "plain126", "v189", "js50") for e, d in E.groupby("era", observed=True)}).T
    tab(G)
    G.to_csv(VOUT / "leaders_eras.csv")
    Y = pd.DataFrame({y: pd.concat([d.loc[d.r_days126 > 2 / 3, OUTC].mean().add_prefix("hi_"), gap("days126", d).add_prefix("gap_")]) for y, d in E.groupby("yr")}).T
    tab(Y[["gap_R_pl_s50", "gap_R_ur_s50", "gap_R_ur_t60", "gap_x63", "gap_x126", "gap_x252", "gap_dbl", "gap_dn30", "hi_R_pl_s50", "hi_R_ur_s50", "hi_x126"]])
    print("years the high third was ahead:", {c: f"{int((Y['gap_'+c] > 0).sum())}/{int(Y['gap_'+c].notna().sum())}" for c in OUTC})
    Y.to_csv(VOUT / "leaders_years.csv")
    print("\nsame ATR%: high minus low days126 inside each third of ATR% (is it only calm names?)")
    tab(pd.DataFrame({z: gap("days126", E[(E.r_atrp > z / 3) & (E.r_atrp <= (z + 1) / 3)]) for z in range(3)}).T)
    print("the reverse: calm third minus wild third inside each third of days126")
    tab(pd.DataFrame({z: -gap("atrp", E[(E.r_days126 > z / 3) & (E.r_days126 <= (z + 1) / 3)]) for z in range(3)}).T)
    print("\nRS Top 30 only, re-sorted: strongest third by each minus weakest third (ranks inside RS 90+)")
    tab(pd.DataFrame({k: gap(k, E[E.top30]) for k in ("days126", "pct126", "plain126", "js50", "v189", "rs")}).T)
    print("\nstack: both days126 and pct126 in the top half / one / neither")
    s = (E.r_days126 > .5).astype(int) + (E.r_pct126 > .5)
    tab(E.groupby(s)[OUTC].mean().assign(n=E.groupby(s).size()))
    print("\nplain level cut (known tonight, no ranking): share of days ahead")
    b = pd.cut(E.v_days126 * 100, [0, 44, 47, 50, 53, 56, 100])
    f = E.groupby(b, observed=True)[OUTC].mean().assign(n=E.groupby(b, observed=True).size())
    tab(f)
    f.to_csv(VOUT / "leaders_levels.csv")
    print("\nthree or more names out: top 10 names by summed R (and the worst 10) removed, days126 gap")
    for c in ("R_pl_s50", "R_ur_s50", "x126"):
        d = E[(E.r_days126 > 2 / 3) & E[c].notna()]
        s = d.groupby("j")[c].sum().sort_values()
        best, worst = list(s.index[-10:]), list(s.index[:10])
        print(c, "all", round(gap("days126", E, [c])[c], 3), "| without best 10 names", round(gap("days126", E[~E.j.isin(best)], [c])[c], 3), "| without best and worst 10",
              round(gap("days126", E[~E.j.isin(best + worst)], [c])[c], 3), "| best:", [names[j] for j in best[::-1][:6]])
